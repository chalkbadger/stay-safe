import json

from tests.startup_config import CHROME, IDE, KEYS, REMOTE, StartupConfigCase


class ClaudeStartupConfigTests(StartupConfigCase):
    # Why: #483
    def test_global_startup_values_are_listed_and_only_true_warns(self):
        for configured in ({key: True for key in KEYS}, {key: False for key in KEYS}, {}):
            with self.subTest(configured=configured):
                self.write_config(configured)
                run = self.scan()
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                report = json.loads(run.stdout)
                self.assertEqual({entry["name"]: entry["observations"][0] for entry in report["catalog"]
                                  if entry["source"] == "global-config"},
                                 {key: str(value).lower() for key, value in configured.items()})
                self.assertEqual(set(self.findings(report)) & set(KEYS),
                                 {key for key, value in configured.items() if value})

    # Why: #483
    def test_chrome_and_ide_are_global_only(self):
        self.write_settings({CHROME: True, IDE: True}, "user")
        self.write_settings({CHROME: True, IDE: True}, "project")
        report = json.loads(self.scan().stdout)
        self.assertFalse(set(self.findings(report)) & {CHROME, IDE})
        self.write_config({CHROME: False, IDE: False})
        report = json.loads(self.scan().stdout)
        self.assertFalse(set(self.findings(report)) & {CHROME, IDE})

    # Why: #483
    def test_remote_control_fallback_respects_scanned_settings_and_keeps_other_findings(self):
        for user, project, expected in (
            (None, None, True), (False, None, False), (True, None, False),
            (None, True, True), (None, False, False), (False, True, False),
        ):
            with self.subTest(user=user, project=project):
                self.write_config({REMOTE: True, CHROME: True, IDE: True,
                                   "mcpServers": {"sample": {"command": "npx"}}})
                self.write_settings({} if user is None else {REMOTE: user}, "user")
                self.write_settings({} if project is None else {REMOTE: project}, "project")
                run = self.scan()
                self.assertEqual(run.returncode, 2 if user is True else 0)
                report = json.loads(run.stdout)
                findings = self.findings(report)
                self.assertEqual(any(entry["name"] == REMOTE for entry in report["catalog"]), expected)
                self.assertEqual(REMOTE in findings, expected)
                self.assertTrue({CHROME, IDE, "mcpServers.sample"} <= findings.keys())

    # Why: #483
    def test_selected_settings_do_not_load_global_startup_values(self):
        self.write_config({key: True for key in KEYS})
        selected = self.home / ".claude" / "settings.json"
        for path in (selected, self.home / ".claude.json"):
            with self.subTest(path=path.name):
                report = json.loads(self.scan("json", "--config", str(path)).stdout)
                self.assertFalse(set(self.findings(report)) & set(KEYS))
                self.assertNotIn("global-config", report["sources_read"])
                if path != selected:
                    self.assertTrue(any("account" in gap.lower() for gap in report["inspection_gaps"]))
