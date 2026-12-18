import errno
import json

from tests.support import ConfigCase, agent_home, closing_line, run_home


class ClaudeLocalHookSwitchTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        self.project = self.root / "project"
        self.local = self.project / ".claude/settings.local.json"
        self.local.parent.mkdir(parents=True)

    def scan(self, format_name):
        return run_home(self.home, "--check-local-hooks", "--format", format_name, cwd=self.project)

    # Why: #909
    def test_opt_in_reports_the_switch_and_leaves_other_local_settings_unchecked(self):
        self.local.write_text(json.dumps({"disableAllHooks": True, "permissions": {"defaultMode": "auto"},
                                         "private-name-909": "private-value-909"}), encoding="utf-8")
        for format_name in ("json", "markdown", "sarif"):
            with self.subTest(format_name=format_name):
                run = self.scan(format_name)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("Other settings were not checked", run.stdout)
                self.assertIn("disableAllHooks", run.stdout)
                self.assertNotIn("private-name-909", run.stdout + run.stderr)
                self.assertNotIn("private-value-909", run.stdout + run.stderr)
                if format_name == "json":
                    self.assertEqual(run.stderr, closing_line(run.stdout))
                    result = json.loads(run.stdout)
                    self.assertEqual(result["sources_read"], ["settings-1"])
                    self.assertEqual(result["risks"], [])
                    self.assertEqual([entry["observations"] for entry in result["catalog"]
                                      if entry["name"] == "permissions.defaultMode"], [["default"]])
                    self.assertIn("disableAllHooks is true", result["inspection_gaps"][0])

    # Why: #909
    def test_unusable_or_missing_switch_states_are_distinct(self):
        for content, reason in (
                ('{"disableAllHooks":"private-invalid-909"}', "must be true or false"),
                ('{"disableAllHooks":0}', "must be true or false"),
                ('{"disableAllHooks":true,"disableAllHooks":false}', "appears more than once"),
                ('{"disableAllHooks":true', "could not be read as a JSON object"),
                ('[true]', "could not be read as a JSON object"),
                ('{}', "does not set disableAllHooks")):
            with self.subTest(content=content):
                self.local.write_text(content, encoding="utf-8")
                run = self.scan("json")
                self.assertEqual(run.returncode, 2, run.stderr)
                gap, = json.loads(run.stdout)["inspection_gaps"]
                self.assertIn(reason, gap)
                self.assertNotIn("private-invalid-909", run.stdout + run.stderr)

    # Why: #909
    def test_a_link_cannot_select_another_folders_local_settings(self):
        outside = self.root / "outside"
        outside.mkdir()
        target = outside / self.local.name
        target.write_text('{"disableAllHooks": true}', encoding="utf-8")
        for link, destination in ((self.local, target), (self.local.parent, outside)):
            with self.subTest(link=link):
                if link == self.local.parent:
                    link.rmdir()
                try:
                    link.symlink_to(destination, target_is_directory=destination.is_dir())
                except OSError as error:
                    if error.errno in (errno.EACCES, errno.EPERM, errno.ENOSYS, errno.EOPNOTSUPP) or getattr(
                            error, "winerror", None) == 1314:
                        self.skipTest(str(error))
                    raise
                try:
                    run = self.scan("json")
                    self.assertEqual(run.returncode, 2, run.stderr)
                    gap, = json.loads(run.stdout)["inspection_gaps"]
                    self.assertIn("could not be read as a JSON object", gap)
                    self.assertNotIn("disableAllHooks is true", gap)
                finally:
                    if link == self.local:
                        link.unlink()
