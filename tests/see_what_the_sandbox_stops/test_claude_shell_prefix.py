import json
import sys
from unittest.mock import patch

from stay_safe import claude
from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home

RULE = "sandbox_shell_prefix"
KEY = "CLAUDE_CODE_SHELL_PREFIX"
SETTING = f"env.{KEY}"
MARKER = "/synthetic/private-shell-prefix-marker"
REQUEST = "https://github.com/anthropics/claude-code/issues/119321"
QUIET = {"permissions": {"defaultMode": "default"}}
PROJECT_FILE = ".claude/settings.json"
USER_FILE = "~/.claude/settings.json"


class ClaudeShellPrefix(ConfigCase):
    def scan(self, env, scope="project", **extra):
        path = self.config(json.dumps({**QUIET, "env": env, **extra}), "settings.json")
        return inspect([path], scopes=[scope])

    def finding(self, report, source="settings-1"):
        risks = [risk for risk in report["risks"] if risk["rule"] == RULE]
        self.assertEqual([risk["entry"] for risk in risks], [f"{source}:{SETTING}"])
        return risks[0]

    # Why: #1096, #1345
    def test_project_finding_names_the_file_and_withholds_the_prefix_in_each_format(self):
        report = self.scan({KEY: MARKER})
        risk = self.finding(report)
        self.assertEqual(risk["title"],
                         "A program can run outside the sandbox when Claude starts command hooks or stdio MCP servers.")
        for words in ("This project", "managed", "approved MCP servers", "2.1.353", "Linux", REQUEST):
            self.assertIn(words, risk["explanation"])
        self.assertEqual(risk["incidents"], ["sandbox-faadcd"])
        self.assertIn(f"Remove `{KEY}` from `env`", risk["advice"])
        for fmt in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(fmt=fmt):
                output = render(report, fmt, {"settings-1": PROJECT_FILE})
                self.assertIn(KEY, output)
                self.assertNotIn("private-shell-prefix-marker", output)
                self.assertIn("sandbox-faadcd", output)
                self.assertIn(REQUEST, output)
                if fmt in ("markdown", "plain", "html"):
                    self.assertIn(PROJECT_FILE, output)

    # Why: #1096
    def test_discovery_attributes_a_user_prefix_to_my_own_settings(self):
        home = agent_home(self.root, claude=json.dumps({**QUIET, "env": {KEY: MARKER}}))
        run = run_home(home, "--agent", "claude", cwd=self.root)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn(f"Your user settings configure a shell prefix through `{KEY}` in `{USER_FILE}`", run.stdout)
        self.assertIn("outside the sandbox", run.stdout)
        self.assertIn("Keep it only if you chose the program", run.stdout)
        self.assertNotIn("private-shell-prefix-marker", run.stdout + run.stderr)

    # Why: #1096
    def test_a_selected_file_of_unknown_scope_gets_the_project_finding(self):
        path = self.config(json.dumps({**QUIET, "env": {KEY: MARKER}}), "custom.json")
        home = agent_home(self.root)
        run = run_home(home, "--agent", "claude", "--config", str(path), "--format", "json", cwd=self.root)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("This project", self.finding(json.loads(run.stdout))["explanation"])
        self.assertNotIn(str(path), run.stdout)

    # Why: #1096
    def test_managed_hook_lock_marks_the_hook_and_leaves_the_prefix_finding_active(self):
        settings = {**QUIET, "env": {KEY: MARKER},
                    "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "fixture-only-hook"}]}]}}
        path = self.config(json.dumps(settings), "settings.json")
        managed = claude.ManagedDocument("file", self.root / "managed-settings.json", {"allowManagedHooksOnly": True})
        with patch.object(claude, "windows_managed_paths", return_value=None), patch.dict(
                claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[managed]):
            report = inspect([path], discovered=True, scopes=["project"], discovered_files={"settings-1": PROJECT_FILE})
        hook, = [risk for risk in report["risks"] if risk["entry"] == "settings-1:hooks"]
        self.assertIn("Blocked by `allowManagedHooksOnly`", hook["state_note"])
        prefix = self.finding(report)
        self.assertNotIn("state_note", prefix)
        self.assertFalse(any("blocked" in note.lower() for note in prefix["configured_evidence"]))

    # Why: #1096
    def test_the_env_gap_remains_for_other_names_and_the_prefix_alone_has_no_gap(self):
        gap = "Not checked: other names in `env`."
        unrelated = {"PRIVATE_SETTING_NAME": "unrelated-private-value"}
        for env, warned, unchecked in (({}, False, False), (unrelated, False, True),
                                       ({KEY: MARKER}, True, False), ({KEY: MARKER, **unrelated}, True, True)):
            with self.subTest(warned=warned, unchecked=unchecked):
                report = self.scan(env)
                self.assertEqual([risk["rule"] for risk in report["risks"]], [RULE] if warned else [])
                output = render(report)
                self.assertEqual(gap in output, unchecked)
                if not warned and unchecked:
                    self.assertIn("stay-safe checked `env` only for credential names it recognizes.", output)
                self.assertNotIn("PRIVATE_SETTING_NAME", output)
