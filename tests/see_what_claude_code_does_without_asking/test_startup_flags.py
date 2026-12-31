import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tests.support import copy_checkout, fixture_pythonpath, full_scope, section, hang_guard


FLAG_RULE = "claude_startup_permission_flag"
OFF = "--dangerously-skip-permissions"
ALLOW = "--allow-dangerously-skip-permissions"
MODE = "--permission-mode"
SECRET = "private-startup-argument-1173"
LIMIT = "This report cannot see mode changes after startup or how Claude Code starts from other terminals, aliases or apps."
OTHER_OPTIONS = "Other launch options, such as `--settings`, `--allowedTools` and `--mcp-config`, go unchecked."

WRAPPER = """
import json
import subprocess
import sys

result = subprocess.run([sys.executable, "-B", "-m", "stay_safe", *json.loads(sys.argv[1])], timeout={timeout})
raise SystemExit(result.returncode)
"""

PROCESS_FIXTURE = """
import sys
from unittest.mock import patch

from stay_safe.cli import main

case = sys.argv[1]
if case == "root":
    process = patch("stay_safe.claude_startup.os.getppid", return_value=1)
else:
    error = PermissionError if case == "unreadable" else AssertionError
    process = patch("stay_safe.claude_startup.running_options", side_effect=error)
with process:
    raise SystemExit(main(sys.argv[2:]))
"""

PARENT = '"$1" -B -c "$2" "$3"; status=$?; exit "$status"'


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

    def scan(self, *args, launch=None, marker=None, remote=False, process=None):
        if "--format" not in args and "--save" not in args:
            args = ("--full", *args)
        command = [sys.executable, "-B", "-m", "stay_safe", *args]
        executable = None
        if process is not None:
            command = [sys.executable, "-B", "-c", PROCESS_FIXTURE, process, *args]
        if launch is not None:
            executable = "/bin/bash"
            command = ["claude", "-c", PARENT, "launcher", sys.executable,
                       WRAPPER.format(timeout=hang_guard()), json.dumps(args), *launch]
        env = dict(self.env)
        if marker is not None:
            env["CLAUDECODE"] = marker
        if remote:
            env["CLAUDE_CODE_REMOTE"] = "true"
        return subprocess.run(command, executable=executable, cwd=self.home, env=env, capture_output=True, text=True,
                              timeout=hang_guard(15))

    @staticmethod
    def findings(run):
        return [risk for risk in json.loads(run.stdout)["risks"] if risk["rule"] == FLAG_RULE]

    # Why: #1173, #1344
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
                scope = section(run.stdout, "What the Claude Code report can't see")
                self.assertIn("This report cannot see mode changes after startup.", scope)
                self.assertIn("`--settings`, `--permission-mode`, `--allowedTools` and `--mcp-config`", scope)
                data = self.scan("--agent", "claude", "--format", "json", launch=words, marker="1")
                for output in (" ".join(json.loads(data.stdout)["scope"]), " ".join(full_scope().split())):
                    self.assertIn(LIMIT, output)
                    self.assertIn(OTHER_OPTIONS, output)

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
        self.assertIn(OTHER_OPTIONS, sarif["properties"]["startupScope"])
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
        run = self.scan("--agent", "claude", "--format", "json", marker="1", process="unreadable")
        self.assertEqual(run.returncode, 2, run.stderr)
        report = json.loads(run.stdout)
        self.assertIn("Claude Code start-up flags: stay-safe couldn't read this session's launch options.",
                      report["inspection_gaps"])
        self.assertEqual(self.findings(run), [])
        text = self.scan("--agent", "claude", marker="1", process="unreadable")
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
                diagnostic = f"exit {run.returncode}, stderr: {run.stderr}"
                self.assertIn(run.returncode, (0, 2), diagnostic)
                self.assertTrue(run.stdout.strip(), diagnostic)
                try:
                    raw = json.loads(run.stdout)
                except json.JSONDecodeError as error:
                    self.fail(f"{diagnostic}, invalid JSON: {error}")
                reports = raw.get("reports", [raw])
                claude = [report for report in reports if report["harness"] == "Claude Code"]
                self.assertEqual(len(claude), 1)
                self.assertIn(FLAG_RULE, [risk["rule"] for risk in claude[0]["risks"]])

    # Why: #1173
    @unittest.skipUnless(sys.platform.startswith("linux") or sys.platform == "darwin", "requires Linux or macOS")
    def test_marked_terminal_without_a_claude_process_explains_the_marker(self):
        run = self.scan("--agent", "claude", marker="1", process="root")
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("stay-safe found no Claude Code process above this scan", run.stdout)
        self.assertIn("Claude Code sets the session marker in IDE terminals, too.", run.stdout)
        self.assertNotIn("Check the command you used to start this session.", run.stdout)

    # Why: #1173
    @unittest.skipUnless(sys.platform.startswith("linux") or sys.platform == "darwin", "requires Linux or macOS")
    def test_unrecognized_starting_mode_gives_an_inspection_gap(self):
        run = self.scan("--agent", "claude", launch=(MODE, SECRET), marker="1")
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("**Not checked: Claude Code start-up mode.**", run.stdout)
        self.assertIn("couldn't identify the mode supplied to `--permission-mode`", run.stdout)
        self.assertNotIn(SECRET, run.stdout)

    # Why: #1173
    def test_selected_settings_snapshot_leaves_startup_unchecked(self):
        settings = self.home / ".claude" / "settings.json"
        run = self.scan("--agent", "claude", "--config", str(settings), "--format", "json",
                        marker="1", process="forbidden")
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads(run.stdout)
        self.assertIn("A scan with --config checks the selected files. It leaves Claude Code start-up flags unchecked.",
                      report["scope"])
        self.assertEqual(self.findings(run), [])

    # Why: #1511
    @unittest.skipUnless(sys.platform.startswith("linux") or sys.platform == "darwin", "requires Linux or macOS")
    def test_removing_the_flag_clears_the_session_section_on_rescan(self):
        heading = "This session's start-up flags"
        before = self.scan("--agent", "claude", launch=(OFF,), marker="1")
        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertIn(f"Started with `{OFF}`.", section(before.stdout, heading))
        self.assertIn("0 findings,", before.stdout)
        for launch, marker in (((), "1"), ((MODE, "default"), "1"), (None, None)):
            with self.subTest(launch=launch):
                after = self.scan("--agent", "claude", launch=launch, marker=marker)
                self.assertEqual(after.returncode, 0, after.stderr)
                self.assertNotIn(heading, after.stdout)
                self.assertNotIn(OFF, after.stdout)
                self.assertIn("0 findings,", after.stdout)
