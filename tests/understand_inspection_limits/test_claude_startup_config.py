import json

from tests.startup_config import CHROME, DISABLE, IDE, KEYS, REMOTE, StartupConfigCase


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

    # Why: #483, #1674
    def test_user_remote_control_true_is_listed_and_hides_the_superseded_copy(self):
        self.write_settings({REMOTE: True}, "user")
        for global_config in ({}, {REMOTE: False}, {REMOTE: True}):
            with self.subTest(global_config=global_config):
                self.write_config(global_config)
                run = self.scan()
                shown = self.scan("markdown")
                self.assertEqual((run.returncode, shown.returncode), (0, 0))
                report = json.loads(run.stdout)
                self.assertEqual(report["inspection_gaps"], [])
                self.assertNotIn("other fields whose names were withheld", shown.stdout)
                self.assertEqual([(entry["source"], entry["observations"]) for entry in report["catalog"]
                                  if entry["name"] == REMOTE], [("settings-1", ["true"])])
                self.assertEqual([r["entry"] for r in report["risks"] if r["rule"] == "startup_connection"],
                                 [f"settings-1:{REMOTE}"])
                setup = shown.stdout.split("## Claude Code setup", 1)[1].split("## Claude Code sources", 1)[0]
                self.assertEqual(setup.count(REMOTE), 1)
                self.assertIn(f"`{REMOTE}`: true", setup)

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

    # Why: #1674
    def test_unknown_remote_control_default_shares_the_connector_limit(self):
        note = "Remote Control auto-connect default"
        selected = ("--config", str(self.home / ".claude/settings.json"))
        for value in (True, False):
            with self.subTest(fallback=value):
                self.write_config({REMOTE: value})
                report = json.loads(self.scan().stdout)
                line, = [line for line in report["scope"] if "disableClaudeAiConnectors" in line]
                self.assertNotIn(note, line)
                self.assertNotIn(note, self.scan("markdown").stdout)
                self.assertIn(note, self.scan("markdown", *selected).stdout)
        self.write_config({})
        self.write_settings({REMOTE: True}, "project")
        for settings, expected in (({}, True), ({DISABLE: False}, True), ({DISABLE: True}, False),
                                   ({REMOTE: False}, False)):
            self.write_settings(settings, "user")
            for args in ((), selected, (*selected, "--config", str(self.project / ".claude/settings.json"))):
                with self.subTest(settings=settings, args=args):
                    report = json.loads(self.scan("json", *args).stdout)
                    lines = [line for line in report["scope"] if "disableClaudeAiConnectors" in line]
                    self.assertEqual(len(lines), 1)
                    self.assertEqual(note in lines[0], expected or len(args) == 4)
                    for fmt in ("markdown", "sarif"):
                        self.assertEqual(self.scan(fmt, *args).stdout.count(note), int(expected or len(args) == 4))

    # Why: #1674
    def test_invalid_remote_control_settings_are_named_gaps(self):
        self.write_settings({REMOTE: "private-invalid-value", DISABLE: 1}, "user")
        for args in ((), ("--config", str(self.home / ".claude/settings.json"))):
            with self.subTest(args=args):
                run = self.scan("json", *args)
                self.assertEqual(run.returncode, 2)
                report = json.loads(run.stdout)
                self.assertFalse(any(e["name"] in (REMOTE, DISABLE) for e in report["catalog"]))
                self.assertIn("Remote Control auto-connect default", " ".join(report["scope"]))
                for key in (REMOTE, DISABLE):
                    self.assertTrue(any(key in gap and "true or false" in gap for gap in report["inspection_gaps"]))
                for fmt in ("markdown", "sarif"):
                    output = self.scan(fmt, *args).stdout
                    self.assertNotIn("private-invalid-value", output)
                    for key in (REMOTE, DISABLE):
                        self.assertIn(key, output)
                self.assertNotIn("private-invalid-value", run.stdout + run.stderr)
