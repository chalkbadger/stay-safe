import json

from stay_safe.report import inspect, render
from tests.support import ConfigCase, ReportRuns, closing_line


SELECT = 'default_permissions="selected"\n'
DENY = 'permissions.selected.filesystem."~/private-folder"="deny"\n'
NOTE = ("This scan covers Codex settings only. An unverified report says ChatGPT Work mode on macOS "
        "ignored read denies.")


class WorkModeTests(ConfigCase, ReportRuns):
    # Why: #1680
    def test_selected_read_denies_get_one_unverified_work_mode_note_in_the_profile_limit(self):
        folder = self.root / ".codex"
        folder.mkdir()
        inherited = ('permissions.selected.extends="base"\n'
                     'permissions.base.filesystem."~"."private-folder"="none"\n')
        for entry in (DENY, inherited, 'permissions.selected.filesystem."/private-folder/**"="deny"\n'):
            path = self.config(SELECT + entry, folder / "config.toml")
            run = self.run_cli("--agent", "codex", "--format", "json", env={"HOME": str(self.root)})
            self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
            self.assertEqual(sum(NOTE in g for g in json.loads(run.stdout)["inspection_gaps"]), 1)
            report = inspect([path])
            for fmt in ("json", "markdown", "plain", "html", "sarif"):
                output = render(report, fmt)
                self.assertEqual(output.count(NOTE), 1)
                self.assertNotIn("private-folder", output)
            self.assertTrue(any("Filesystem rules" in g and NOTE in g for g in report["inspection_gaps"]))

    # Why: #1680
    def test_unused_overridden_unresolved_and_malformed_denies_get_no_work_mode_note(self):
        for text in (DENY, SELECT + DENY.replace("deny", "read"), SELECT + DENY.replace("selected", "other"),
                     SELECT + DENY.replace('"deny"', '["deny"]'), SELECT + 'permissions.selected.network.mode="deny"',
                     SELECT + 'permissions.selected.extends="other"\n' + DENY,
                     SELECT + 'permissions.selected.extends="base"\n' + DENY.replace("selected", "base")
                     + DENY.replace("deny", "write")):
            report = inspect([self.config(text)])
            self.assertNotIn("Work mode", render(report, "json"))
            self.assertNotIn("Work mode", render(report))
