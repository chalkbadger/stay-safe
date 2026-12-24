from stay_safe.report import inspect, render
from tests.support import ConfigCase, finding_items, gap_items

RULE = "legacy_sandbox_credential_reads"
READ_DENIES = "https://learn.chatgpt.com/docs/permissions#deny-reads-with-exact-paths-or-globs"
PROFILE = """default_permissions = "restricted"

[permissions.restricted.filesystem]
":root" = "read"
"~/.ssh" = "deny"
"~/.aws" = "deny"
"""


class LegacySandboxCredentialTests(ConfigCase):
    # Why: #1133
    def test_explicit_legacy_modes_warn_at_the_setting_and_link_to_read_denies(self):
        paths = [self.config(f'sandbox_mode = "{mode}"\n', f"{mode}.toml")
                 for mode in ("read-only", "workspace-write")]
        report = inspect(paths)
        markdown = finding_items(render(report, "markdown"))
        expected = [(f"config-{number}:sandbox_mode", [mode])
                    for number, mode in enumerate(("read-only", "workspace-write"), 1)]
        warnings = [risk for risk in report["risks"] if risk["rule"] == RULE]
        self.assertEqual([(risk["entry"], risk["configured_evidence"]) for risk in warnings], expected)
        for risk, (entry, [mode]) in zip(warnings, expected):
            with self.subTest(mode=mode):
                blocks = [item for item in markdown if f"Rule `{RULE}` · setting `{entry}`" in item]
                self.assertEqual(len(blocks), 1, markdown)
                self.assertIn(f"setting `{entry}` = `{mode}`", blocks[0])
                for explanation in (risk["explanation"], blocks[0]):
                    self.assertIn("When Codex uses this mode", explanation)
                    self.assertIn("your account can read", explanation)
                    for example in ("~/.ssh", "~/.aws"):
                        self.assertIn(example, explanation)
                for advice in (risk["advice"], blocks[0]):
                    self.assertIn("permission profile", advice)
                    self.assertIn("filesystem", advice)
                    self.assertIn("deny", advice)
                    self.assertIn(READ_DENIES, advice)

    # Why: #1133, #1144
    def test_unset_and_selected_profile_modes_leave_the_legacy_warning_out(self):
        open_profile = PROFILE.split('"~/.ssh"', 1)[0]
        cases = ("", PROFILE, 'sandbox_mode = "read-only"\n' + PROFILE, open_profile)
        for config in cases:
            with self.subTest(config=config):
                report = inspect([self.config(config)])
                markdown = render(report, "markdown")
                self.assert_no_finding(report, RULE)
                self.assertNotIn(RULE, markdown)
                self.assertEqual("profile_credential_reads" in [risk["rule"] for risk in report["risks"]],
                                 config == open_profile)
                self.assertEqual("profile_credential_reads" in markdown, config == open_profile)
                if config:
                    self.assertTrue(any("Not checked: your permission profiles." in item
                                        for item in gap_items(markdown)))

    # Why: #1133
    def test_full_access_still_warns_that_the_sandbox_is_off(self):
        report = inspect([self.config('sandbox_mode = "danger-full-access"\n')])
        rules = [risk["rule"] for risk in report["risks"]]
        self.assertIn("unrestricted_filesystem", rules)
        self.assertNotIn(RULE, rules)
        markdown = render(report, "markdown")
        self.assertIn("Your config turns off Codex’s sandbox.", markdown)
        self.assertNotIn(RULE, markdown)
