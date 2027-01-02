import json
import re
import subprocess
import sys

from tests.startup_config import StartupConfigCase
from tests.support import copy_checkout, fixture_pythonpath, section, hang_guard, SUBAGENT_NOTIFICATION


FORMATS = ("markdown", "plain", "html", "json", "sarif")
SETUP = "Claude Code setup"
NOTE = ("Start Claude Code in this project to load its settings. "
        "Working here from a session started elsewhere does not load them by itself. "
        "Use ~/.claude/settings.json for guards you need across local projects.")
HOOK = {"hooks": {"PreToolUse": [{"matcher": "Read", "hooks": [{"type": "command", "command": "echo ok"}]}]}}
ALLOW = {"permissions": {"allow": ["Glob"]}}
ASK = {"permissions": {"ask": ["Read"]}}
DENY = {"permissions": {"deny": ["Bash"]}}
TERMINAL_CLI = """
import sys
from stay_safe.cli import main

sys.stdout.isatty = lambda: True
raise SystemExit(main(sys.argv[1:]))
"""


class ClaudeProjectSettingsNoteTests(StartupConfigCase):
    def setUp(self):
        super().setUp()
        self.checkout = copy_checkout(self.root / "scanner")

    def scan_format(self, fmt, *args, **env):
        if fmt == "plain":
            command = ["-c", TERMINAL_CLI]
            options = ["--full"]
        else:
            command = ["-m", "stay_safe"]
            options = ["--save"] if fmt == "html" else ["--format", fmt]
        run = subprocess.run([sys.executable, "-B", *command, "--agent", "claude", *options, *args],
                             cwd=self.project, env={"HOME": str(self.home),
                                                    "PYTHONPATH": fixture_pythonpath(self.checkout), **env},
                             text=True, capture_output=True, timeout=hang_guard())
        output = ((self.checkout / "stay-safe-report.html").read_text(encoding="utf-8")
                  if fmt == "html" else run.stdout)
        return run, output

    # Why: #1112
    def test_discovered_project_hooks_and_rules_get_one_setup_note_in_each_format(self):
        for settings, status, rules in (
            (HOOK, 0, ["configured_program"]),
            (ALLOW, 2, []),
            (ASK, 2, []),
            (DENY, 0, []),
            ({**HOOK, **DENY}, 0, ["configured_program"]),
        ):
            self.write_settings(settings, "project")
            for fmt in FORMATS:
                with self.subTest(settings=settings, format=fmt):
                    run, output = self.scan_format(fmt)
                    self.assertEqual(run.returncode, status, run.stderr)
                    if fmt == "json":
                        report = json.loads(output)
                        self.assertEqual([risk["rule"] for risk in report["risks"]], rules)
                        self.assertEqual(len(report["inspection_gaps"]), int(status != 0))
                        self.assertEqual(report.get("project_settings_note"),
                                         {"source": "settings-2", "message": NOTE})
                    elif fmt == "sarif":
                        report, = json.loads(output)["runs"]
                        invocation, = report["invocations"]
                        self.assertEqual(invocation["executionSuccessful"], status == 0)
                        self.assertEqual([risk["ruleId"] for risk in report["results"]], rules)
                        notifications = invocation["toolExecutionNotifications"]
                        self.assertEqual(notifications.count(SUBAGENT_NOTIFICATION), 1)
                        self.assertEqual([note["level"] for note in notifications
                                          if note["message"]["text"] != NOTE and note != SUBAGENT_NOTIFICATION],
                                         ["warning"] if status else [])
                        self.assertIn({"level": "note", "message": {"text": NOTE}},
                                      invocation["toolExecutionNotifications"])
                    else:
                        self.assert_setup_note(output, fmt)
                    self.assertEqual(output.count(NOTE.partition(". ")[0]), 1)

    def assert_setup_note(self, output, fmt):
        if fmt == "markdown":
            setup = section(output, SETUP)
        elif fmt == "plain":
            setup = output.split(f"\n{SETUP}\n", 1)[1].split("\nClaude Code sources\n", 1)[0]
        else:
            setup = output.split(f">{SETUP}</h2>", 1)[1].split("<h2", 1)[0]
            setup = re.sub("<[^>]+>", "", setup)
        setup = setup.replace("`", "").replace("**", "")
        header = "Settings file .claude/settings.json (settings-2)"
        self.assertIn(NOTE, setup)
        self.assertIn(header, setup)
        self.assertIn(NOTE, setup.split(header, 1)[1].split("Settings file ", 1)[0])

    # Why: #1112
    def test_notes_are_absent_for_user_settings_empty_project_guards_and_selected_snapshots(self):
        guards = {**HOOK, "permissions": {"deny": ["Bash"], "defaultMode": "default"}}
        self.write_settings(guards, "user")
        for settings, args in (
            (None, ()),
            ({"hooks": {}, "permissions": {"allow": [], "ask": [], "deny": [], "defaultMode": "plan"}}, ()),
            (guards, ("--config", str(self.project / ".claude" / "settings.json"))),
        ):
            if settings is not None:
                self.write_settings(settings, "project")
            for fmt in FORMATS:
                with self.subTest(settings=settings, selected=bool(args), format=fmt):
                    run, output = self.scan_format(fmt, *args)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertNotIn(NOTE.partition(". ")[0], output)
                    if fmt == "json":
                        self.assertNotIn("project_settings_note", json.loads(output))

    # Why: #1112
    def test_cloud_scan_keeps_the_project_hook_finding_and_omits_the_local_setup_note(self):
        self.write_settings(HOOK, "project")
        for fmt in FORMATS:
            with self.subTest(format=fmt):
                run, output = self.scan_format(fmt, CLAUDE_CODE_REMOTE="true")
                self.assertEqual(run.returncode, 0, run.stderr)
                if fmt == "json":
                    report = json.loads(output)
                    self.assertEqual([risk["rule"] for risk in report["risks"]], ["configured_program"])
                    self.assertEqual(report["inspection_gaps"], [])
                    self.assertNotIn("project_settings_note", report)
                elif fmt == "sarif":
                    report, = json.loads(output)["runs"]
                    self.assertEqual([risk["ruleId"] for risk in report["results"]], ["configured_program"])
                    invocation, = report["invocations"]
                    self.assertTrue(invocation["executionSuccessful"])
                    self.assertEqual(invocation["toolExecutionNotifications"], [])
                self.assertNotIn(NOTE.partition(". ")[0], output)
