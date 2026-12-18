import json

from tests.startup_config import CHROME, IDE, KEYS, REMOTE, StartupConfigCase


class ClaudeStartupConfigLimitsTests(StartupConfigCase):
    # Why: #483
    def test_non_boolean_startup_values_give_named_gaps_without_findings(self):
        self.write_config({CHROME: "private-invalid-value", IDE: 1, REMOTE: None})
        run = self.scan()
        self.assertEqual(run.returncode, 2)
        report = json.loads(run.stdout)
        self.assertFalse(set(self.findings(report)) & set(KEYS))
        self.assertFalse({entry["name"] for entry in report["catalog"]} & set(KEYS))
        for key in KEYS:
            self.assertTrue(any(key in gap and "true or false" in gap for gap in report["inspection_gaps"]))
        self.assertNotIn("private-invalid-value", run.stdout + run.stderr)

    # Why: #483
    def test_user_remote_control_true_keeps_the_gap_and_hides_the_superseded_copy(self):
        self.write_settings({REMOTE: True}, "user")
        for global_config in ({}, {REMOTE: False}, {REMOTE: True}):
            with self.subTest(global_config=global_config):
                self.write_config(global_config)
                run = self.scan()
                shown = self.scan("markdown")
                self.assertEqual((run.returncode, shown.returncode), (2, 2))
                report = json.loads(run.stdout)
                self.assertEqual(report["inspection_gaps"], [
                    "settings-1: Settings outside reader coverage were not evaluated: other fields whose names were withheld.",
                ])
                self.assertIn("other fields whose names were withheld", shown.stdout)
                self.assertFalse(any(entry["name"] == REMOTE for entry in report["catalog"]))
                self.assertNotIn(REMOTE, self.findings(report))
                setup = shown.stdout.split("## Claude Code setup", 1)[1].split("## Claude Code sources", 1)[0]
                self.assertNotIn(REMOTE, setup)

    # Why: #483
    def test_unread_local_true_and_false_leave_the_remote_control_fallback_conditional(self):
        self.write_config({REMOTE: True})
        for value in (True, False):
            with self.subTest(value=value):
                self.write_settings({REMOTE: value}, "local")
                run = self.scan()
                self.assertEqual(run.returncode, 2)
                report = json.loads(run.stdout)
                self.assertTrue(any("settings.local.json is present and was not inspected" in gap
                                    for gap in report["inspection_gaps"]))
                findings = self.findings(report)
                self.assertIn(REMOTE, findings)
                self.assertEqual(findings[REMOTE]["entry"], f"global-config:{REMOTE}")
                self.assertIn("unread local settings can turn it off", findings[REMOTE]["explanation"])

    # Why: #483
    def test_unread_local_settings_qualify_the_fallback_when_global_config_is_the_only_source(self):
        claude_home = self.home / ".claude"
        (claude_home / "settings.json").unlink()
        claude_home.rmdir()
        self.write_config({REMOTE: True})
        self.write_settings({REMOTE: False}, "local")
        run = self.scan()
        self.assertEqual(run.returncode, 2)
        report = json.loads(run.stdout)
        self.assertTrue(any("settings.local.json is present and was not inspected" in gap
                            for gap in report["inspection_gaps"]))
        self.assertIn("unread local settings can turn it off", self.findings(report)[REMOTE]["explanation"])

        (self.project / ".claude" / "settings.local.json").unlink()
        control = json.loads(self.scan().stdout)
        self.assertFalse(any("settings.local.json is present and was not inspected" in gap
                             for gap in control["inspection_gaps"]))
        self.assertNotIn("unread local settings can turn it off", self.findings(control)[REMOTE]["explanation"])
