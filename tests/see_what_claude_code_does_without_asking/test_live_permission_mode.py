import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from uuid import uuid4

from tests.support import copy_checkout, fixture_pythonpath, section, hang_guard


ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins/stay-safe"
RULE = "claude_startup_permission_flag"
LIMIT = "This report cannot see mode changes after startup or how Claude Code starts from other terminals, aliases or apps."
MARKDOWN_LIMIT = "This report cannot see mode changes after startup."
AGENT_LIMIT = "Other agents in this session, including the main conversation or a subagent, can run in another mode."
ARGS = ("--agent", "claude", "--format", "json")
RECORDED = 1_700_000_000
PARENT = '"$@"; status=$?; exit "$status"'


@unittest.skipUnless(sys.platform.startswith("linux"), "live permission mode is supported on Linux")
class LivePermissionModeTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.session = str(uuid4())
        self.checkout = copy_checkout(self.home / "scanner")
        with (self.checkout / "stay_safe/claude_startup.py").open("a", encoding="utf-8") as startup:
            startup.write(f"\ndef time():\n    return {RECORDED + 1}\n")
        self.env = {"HOME": str(self.home), "TMPDIR": str(self.home),
                    "PYTHONPATH": fixture_pythonpath(self.checkout), "CLAUDECODE": "1",
                    "CLAUDE_CODE_SESSION_ID": self.session}
        (self.home / ".claude").mkdir()
        (self.home / ".claude/settings.json").write_text("{}", encoding="utf-8")

    def hook(self, mode, command="stay-safe --agent claude --format json"):
        config = json.loads((PLUGIN / "hooks/hooks.json").read_text(encoding="utf-8"))
        hooks = [hook for group in config["hooks"]["PreToolUse"] if group["matcher"] == "Bash"
                 for hook in group["hooks"] if hook.get("onFailure") != "block"]
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command},
                   "permission_mode": mode, "session_id": self.session, "tool_use_id": "toolu_live_mode"}
        output = []
        for hook in hooks:
            args = [arg.replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN)) for arg in hook["args"]]
            run = subprocess.run([sys.executable, *args], input=json.dumps(payload), env=self.env,
                                 cwd=self.home, text=True, capture_output=True, timeout=hang_guard(5))
            self.assertEqual(run.returncode, 0, run.stderr)
            output.append(run.stdout)
        for record in self.home.glob("stay-safe-claude-mode-*/*"):
            os.utime(record, (RECORDED, RECORDED))
        return output

    def scan(self, *args, session=None, terminal=False, directory_entry=False):
        env = dict(self.env)
        if session is not None:
            env["CLAUDE_CODE_SESSION_ID"] = session
        entry = ["-I", "-B", str(self.checkout / "stay_safe")] if directory_entry else ["-B", "-m", "stay_safe"]
        command = ["claude", "-c", PARENT, "launcher", sys.executable, *entry, *args]
        executable = "/bin/bash"
        if terminal:
            env.pop("CLAUDECODE")
            command, executable = [sys.executable, "-B", "-m", "stay_safe", *args], None
        result = subprocess.run(command, executable=executable, env=env, cwd=self.home,
                                text=True, capture_output=True, timeout=hang_guard())
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        return json.loads(result.stdout) if "json" in args else result.stdout

    def assert_live_mode(self, report, mode):
        self.assertIn(f"Claude Code reported `{mode}` for the latest Stay Safe command in this session, just before this scan, "
                      "and this report cannot see how Claude Code starts from other terminals, aliases or apps.", report["scope"])
        self.assertIn(AGENT_LIMIT, report["scope"])
        self.assertNotIn(LIMIT, report["scope"])
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    # Why: #1175, #1344, #1734
    def test_bash_bypass_mode_names_the_risk_and_how_to_leave_it(self):
        self.hook("bypassPermissions", "python3 -I -B -m stay_safe --agent claude --full")
        text = self.scan("--agent", "claude", "--full")
        self.assertIn("Claude Code reported `bypassPermissions` for the latest Stay Safe command", text)
        self.assertIn("Commands and edits can run without asking.", text)
        self.assertIn("Leave bypass mode (in the CLI, Shift+Tab cycles modes).", text)
        self.assertIn(AGENT_LIMIT, text)
        self.assertNotIn(MARKDOWN_LIMIT, section(text, "What the Claude Code report can't see"))
        self.hook("bypassPermissions")
        findings = self.assert_live_mode(self.scan(*ARGS), "bypassPermissions")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["configured_evidence"], ["bypassPermissions"])
        self.hook("bypassPermissions", f'python3 -I -B "{self.checkout / "stay_safe"}" --agent claude --format json')
        findings = self.assert_live_mode(self.scan(*ARGS, directory_entry=True), "bypassPermissions")
        self.assertEqual([finding["configured_evidence"] for finding in findings], [["bypassPermissions"]])

    # Why: #1175
    def test_other_hook_modes_are_named_without_a_bypass_finding(self):
        for mode in ("default", "plan", "acceptEdits", "auto", "dontAsk"):
            with self.subTest(mode=mode):
                self.hook(mode)
                self.assertEqual(self.assert_live_mode(self.scan(*ARGS), mode), [])

    # Why: #1175, #1344
    def test_no_recent_record_for_this_scan_keeps_the_original_limit(self):
        baseline = self.scan(*ARGS)
        self.assertIn(LIMIT, baseline["scope"])
        self.assertNotIn(AGENT_LIMIT, baseline["scope"])
        text = self.scan("--agent", "claude", "--full")
        self.assertIn(MARKDOWN_LIMIT, section(text, "What the Claude Code report can't see"))
        self.hook("bypassPermissions", "echo stay-safe --agent claude --format json")
        self.assertEqual(self.scan(*ARGS), baseline)
        self.hook("bypassPermissions", "stay-safe --agent claude --format json --save")
        self.assertEqual(self.scan(*ARGS), baseline)
        self.hook("bypassPermissions")
        self.assertEqual(self.scan(*ARGS, session=str(uuid4())), baseline)
        self.assertIn(LIMIT, self.scan(*ARGS, terminal=True)["scope"])
        self.assertIn(LIMIT, self.scan(*ARGS, "--config", str(self.home / ".claude/settings.json"))["scope"])
        for record in self.home.glob("stay-safe-claude-mode-*/*"):
            os.utime(record, (1, 1))
        self.assertEqual(self.scan(*ARGS), baseline)
        self.hook("bypassPermissions")
        self.hook("unrecognized-private-mode")
        self.assertEqual(self.scan(*ARGS), baseline)

    # Why: #1175
    def test_bash_hook_emits_no_tool_decision_or_changed_input(self):
        self.assertEqual(self.hook("bypassPermissions"), [""])
