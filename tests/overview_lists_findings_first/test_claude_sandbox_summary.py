import json

from tests.support import ConfigCase, run_home


class SandboxSummary(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = self.root / "home"
        self.project = self.root / "project"
        for folder in (self.home, self.project):
            (folder / ".claude").mkdir(parents=True)

    def run_scan(self, user, project=None, *args):
        for folder, value in ((self.home, user), (self.project, project)):
            path = folder / ".claude" / "settings.json"
            if value is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(value, encoding="utf-8")
        return run_home(self.home, "--agent", "claude", *args, cwd=self.project)

    def test_count_is_followed_by_the_sandbox_consequence_and_edit(self):
        for user, project in (("{}", None), ('{"sandbox":{"enabled":false}}', "{}"),
                              ('{"sandbox":{"enabled":true}}', '{"sandbox":{"enabled":false}}')):
            with self.subTest(user=user, project=project):
                run = self.run_scan(user, project)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("2 findings,", run.stdout)
                opening = run.stdout.split("stay-safe read", 1)[0]
                self.assertIn("leave the Bash sandbox off", opening)
                self.assertIn("which files it can change", opening)
                self.assertIn("`sandbox.enabled` to `true`", opening)

    def test_an_override_unknown_or_project_only_omission_does_not_report_sandbox_off(self):
        for user, project in (("{}", '{"sandbox":{"enabled":true}}'), ("{}", '{"sandbox":{"enabled":null}}'),
                              ("{}", "{broken"), (None, "{}"), ("{broken", "{}"), (None, None)):
            with self.subTest(user=user, project=project):
                run = self.run_scan(user, project)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertRegex(run.stdout, r"\d+ findings?, ")
                self.assertNotIn("leave the Bash sandbox off", run.stdout)

        (self.project / ".claude" / "settings.local.json").write_text("{}", encoding="utf-8")
        run = self.run_scan("{}", "{}")
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("findings,", run.stdout)
        self.assertNotIn("leave the Bash sandbox off", run.stdout)

    def test_selected_files_identify_only_the_snapshot_with_sandbox_explicitly_off(self):
        on = self.config(json.dumps({"sandbox": {"enabled": True}}), "first.json")
        off = self.config(json.dumps({"sandbox": {"enabled": False}}), "second.json")
        omitted = self.config("{}", "third.json")
        run = self.run_scan(None, None, "--config", str(on), "--config", str(off), "--config", str(omitted))
        opening = run.stdout.split("stay-safe read", 1)[0]
        self.assertIn("`settings-2` leaves the Bash sandbox off", opening)
        self.assertNotIn("`settings-1` leaves", opening)
        self.assertNotIn("`settings-3` leaves", opening)
