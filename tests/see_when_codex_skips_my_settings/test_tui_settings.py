import json

from tests.support import TABLES_GAP, ConfigCase, closing_line, copy_checkout, run_checkout, section


BASE = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\nshell_environment_policy.inherit = "none"\n'


class TuiSettingsTests(ConfigCase):
    # Why: #787
    def test_misplaced_permission_settings_are_named_with_their_top_level_home(self):
        checkout = copy_checkout(self.root / "checkout")
        path = self.config(BASE + '[tui]\ndefault_permissions = ":danger-full-access"\n'
                           'sandbox_mode = 123\napproval_policy = "never"\n')
        message = "Codex ignores this setting in [tui]. It belongs at the top level, before the first table."
        human = run_checkout(checkout, "--config", str(path), "--format", "markdown", cwd=self.root)
        machine = run_checkout(checkout, "--config", str(path), "--format", "json", cwd=self.root)
        for run in (human, machine):
            self.assertEqual((run.returncode, run.stderr), (0, ""))
        setup = section(human.stdout, "Your setup")
        notes = {item["name"]: item["observations"] for item in json.loads(machine.stdout)["catalog"]
                 if item["name"].startswith("tui.")}
        self.assertEqual(notes, {f"tui.{key}": [message]
                                 for key in ("default_permissions", "sandbox_mode", "approval_policy")})
        for name in notes:
            self.assertIn(f"- `{name}`: " + message.replace("[tui]", "`[tui]`"), setup.splitlines())

    # Why: #787
    def test_a_tui_preference_and_other_tables_get_no_placement_note(self):
        checkout = copy_checkout(self.root / "checkout")
        tui = '[tui]\nanimations = false\n[tui.other]\nsandbox_mode = "read-only"\n'
        for profile in ('', '[profiles.work]\napproval_policy = "on-request"\n'):
            with self.subTest(profile=bool(profile)):
                path = self.config(BASE + tui + profile)
                human = run_checkout(checkout, "--config", str(path), "--format", "markdown", cwd=self.root)
                machine = run_checkout(checkout, "--config", str(path), "--format", "json", cwd=self.root)
                for run in (human, machine):
                    expected = (2, closing_line(run.stdout)) if profile else (0, "")
                    self.assertEqual((run.returncode, run.stderr), expected)
                self.assertNotIn("Codex ignores this setting in `[tui]`", human.stdout)
                report = json.loads(machine.stdout)
                self.assertEqual(report["inspection_gaps"], ["config-1: " + TABLES_GAP] if profile else [])
                self.assertFalse([item for item in report["catalog"] if item["name"].startswith(("tui.", "profiles."))
                                  or any("Codex ignores this setting" in text for text in item["observations"])])
