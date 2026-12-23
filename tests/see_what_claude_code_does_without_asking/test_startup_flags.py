import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tests.support import copy_checkout, fixture_pythonpath


FLAG_RULE = "claude_startup_permission_flag"
OFF = "--dangerously-skip-permissions"
ALLOW = "--allow-dangerously-skip-permissions"
MODE = "--permission-mode"
SECRET = "private-startup-argument-1173"
LIMIT = "This report cannot see mode changes after startup or how Claude Code starts from other terminals, aliases or apps."

WRAPPER = """
import json
import subprocess
import sys

result = subprocess.run([sys.executable, "-B", "-m", "stay_safe", *json.loads(sys.argv[1])], timeout=10)
raise SystemExit(result.returncode)
"""

PARENT = """
import subprocess
import sys

result = subprocess.run([sys.argv[1], "-B", "-c", sys.argv[2], sys.argv[3]], timeout=12)
raise SystemExit(result.returncode)
"""


class StartupFlagsTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.checkout = copy_checkout(self.home / "scanner")
        settings = self.home / ".claude"
        settings.mkdir()
        (settings / "settings.json").write_text(
            '{"permissions":{"defaultMode":"default"}}', encoding="utf-8")
        self.env = {"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath(self.checkout)}
        self.parent = self.home / "claude"

    def scan(self, *args, launch=None, marker=None, remote=False):
        command = [sys.executable, "-B", "-m", "stay_safe", *args]
        if launch is not None:
            if not self.parent.exists():
                self.parent.symlink_to(sys.executable)
            command = [str(self.parent), "-B", "-c", PARENT, sys.executable, WRAPPER, json.dumps(args), *launch]
        env = dict(self.env)
        if marker is not None:
            env["CLAUDECODE"] = marker
        if remote:
            env["CLAUDE_CODE_REMOTE"] = "true"
        return subprocess.run(command, cwd=self.home, env=env, capture_output=True, text=True, timeout=15)

    @staticmethod
    def findings(run):
        return [risk for risk in json.loads(run.stdout)["risks"] if risk["rule"] == FLAG_RULE]

    # Why: #1173
    @unittest.skipUnless(sys.platform.startswith("linux") or sys.platform == "darwin", "requires Linux or macOS")
    def test_session_launch_reports_flags_with_what_to_do(self):
        examples = (
            ((OFF,), OFF, "permission prompts off"),
            ((ALLOW,), ALLOW, "makes bypass mode available"),
            ((MODE, "bypassPermissions"), f"{MODE} bypassPermissions", "permission prompts off"),
            ((f"{MODE}=bypassPermissions",), f"{MODE} bypassPermissions", "permission prompts off"),
        )
        for words, flag, explanation in examples:
            with self.subTest(words=words):
                run = self.scan("--agent", "claude", launch=words, marker="1")
                self.assertIn("## Claude Code findings", run.stdout, run.stderr)
                self.assertIn(f"Started with `{flag}`", run.stdout)
                self.assertIn(explanation, run.stdout)
                self.assertIn(f"Restart Claude Code without `{flag}`.", run.stdout)
                self.assertIn(LIMIT, run.stdout)

    # Why: #1173
    @unittest.skipUnless(sys.platform.startswith("linux") or sys.platform == "darwin", "requires Linux or macOS")
    def test_command_line_details_stay_out_of_markdown_json_saved_report_and_sarif(self):
        launch = (OFF, SECRET, "--private-setting-name-1173", f"{MODE}={SECRET}", "--", ALLOW)
        run = self.scan("--agent", "claude", "--save", launch=launch, marker="1")
        report = (self.checkout / "stay-safe-report.html").read_text(encoding="utf-8")
        exported = self.scan("--agent", "claude", "--format", "sarif", launch=launch, marker="1")
        as_json = self.scan("--agent", "claude", "--format", "json", launch=launch, marker="1")
        sarif = json.loads(exported.stdout)["runs"][0]
        results = [item for item in sarif["results"] if item["ruleId"] == FLAG_RULE]
        self.assertEqual(len(results), 1)
        self.assertIn(OFF, results[0]["message"]["text"])
        self.assertIn(LIMIT, sarif["properties"]["startupScope"])
        self.assertEqual(len(self.findings(as_json)), 1)
        for value in (run.stdout, run.stderr, report, exported.stdout, exported.stderr, as_json.stdout, as_json.stderr):
            self.assertNotIn(SECRET, value)
            self.assertNotIn("--private-setting-name-1173", value)
            self.assertNotIn(ALLOW, value)
        self.assertIn(OFF, report)

    # Why: #1173
    @unittest.skipUnless(sys.platform.startswith("linux") or sys.platform == "darwin", "requires Linux or macOS")
    def test_manual_mode_is_visible_without_a_bypass_finding(self):
        run = self.scan("--agent", "claude", "--format", "json", launch=(MODE, "default", "--", OFF), marker="1")
        report = json.loads(run.stdout)
        self.assertEqual(self.findings(run), [])
        self.assertIn(f"Claude Code started with `{MODE} default`.", report["scope"])
        self.assertFalse(any("start-up flags" in gap for gap in report["inspection_gaps"]))

    # Why: #1173
    def test_plain_terminal_explains_why_startup_flags_are_missing_without_a_finding(self):
        run = self.scan("--agent", "claude", "--format", "json")
        report = json.loads(run.stdout)
        self.assertIn("Claude Code start-up flags weren't visible because this scan ran outside Claude Code.", report["scope"])
        self.assertIn(LIMIT, report["scope"])
        self.assertEqual(self.findings(run), [])
        self.assertFalse(any("start-up flags" in gap for gap in report["inspection_gaps"]))

    # Why: #1173
    def test_unavailable_process_makes_the_scan_incomplete(self):
        run = self.scan("--agent", "claude", "--format", "json", marker="1")
        self.assertEqual(run.returncode, 2, run.stderr)
        report = json.loads(run.stdout)
        self.assertIn("Claude Code start-up flags: stay-safe couldn't read this session's launch options.",
                      report["inspection_gaps"])
        self.assertEqual(self.findings(run), [])
        text = self.scan("--agent", "claude", marker="1")
        self.assertEqual(text.returncode, 2)
        self.assertIn("**Not checked: Claude Code start-up flags.**", text.stdout)

    # Why: #1173
    @unittest.skipUnless(sys.platform.startswith("linux") or sys.platform == "darwin", "requires Linux or macOS")
    def test_discovery_checks_startup_when_there_are_no_settings_in_local_or_hosted_session(self):
        (self.home / ".claude" / "settings.json").unlink()
        (self.home / ".claude").rmdir()
        for remote in (False, True):
            with self.subTest(remote=remote):
                run = self.scan("--format", "json", launch=(OFF,), marker="1", remote=remote)
                raw = json.loads(run.stdout)
                reports = raw.get("reports", [raw])
                claude = [report for report in reports if report["harness"] == "Claude Code"]
                self.assertEqual(len(claude), 1)
                self.assertIn(FLAG_RULE, [risk["rule"] for risk in claude[0]["risks"]])
