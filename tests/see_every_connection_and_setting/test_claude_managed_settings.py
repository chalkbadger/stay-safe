import json

from tests.managed_settings import FILE, KEY, SOURCE, ManagedSettingsCase


class ManagedSettingTests(ManagedSettingsCase):
    # Why: #490
    def test_system_boolean_and_user_hook_appear_in_both_reports(self):
        self.write_settings({"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "echo sample"}]}]}},
                            "user")
        for value in (True, False):
            with self.subTest(value=value):
                self.write_managed({KEY: value})
                expected = str(value).lower()
                run = self.scan()
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                report = json.loads(run.stdout)
                self.assertIn(SOURCE, report["sources_read"])
                managed = [entry for entry in report["catalog"] if entry["source"] == SOURCE]
                self.assertEqual([(entry["name"], entry["observations"][0]) for entry in managed], [(KEY, expected)])
                self.assertIn("settings-1:hooks.command", {risk["entry"] for risk in report["risks"]})

                markdown = self.scan("markdown").stdout
                self.assertIn(f"{FILE}` (`{SOURCE}`)", markdown)
                self.assertIn(f"`{KEY}` = `{expected}`", markdown)
                self.assertIn("`settings-1:hooks.command`", markdown)
                advice = "If this policy applies, Claude Code blocks user, project and local hooks."
                self.assertEqual(advice in markdown, value)
                self.assertEqual(any(advice in note for note in managed[0]["observations"]), value)

    # Why: #490
    def test_missing_system_file_or_absent_key_supplies_no_switch(self):
        for exists in (False, True):
            with self.subTest(exists=exists):
                if exists:
                    self.write_managed({"disableAllHooks": True})
                report = json.loads(self.scan().stdout)
                self.assertNotIn(KEY, {entry["name"] for entry in report["catalog"]})

    # Why: #490
    def test_selected_snapshots_and_codex_leave_the_system_file_unopened(self):
        self.write_managed({KEY: True})
        selected = self.home / ".claude" / "settings.json"
        codex = self.home / ".codex"
        codex.mkdir()
        (codex / "config.toml").write_text('approval_policy = "on-request"\nsandbox_mode = "read-only"\n',
                                         encoding="utf-8")
        for agent, args in (("claude", ("--config", str(selected))), ("codex", ())):
            with self.subTest(agent=agent):
                run = self.scan("json", *args, agent=agent, access="forbid")
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                self.assertNotIn(KEY, run.stdout)
                self.assertNotIn(SOURCE, run.stdout)
