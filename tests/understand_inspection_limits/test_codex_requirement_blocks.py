import json

from tests.codex_requirements import (APPROVAL, BUILT_IN_PROFILES, HOST_SANDBOX, LISTS, SANDBOX, SETTINGS, SOURCE,
                                     RequirementsCase)
from tests.support import section

MANAGED = "https://developers.openai.com/codex/enterprise/managed-configuration"
CODEX = "https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs"
FALLBACK = f"{CODEX}/core/src/config/mod.rs#L2603-L2633"
ALLOWLISTS = f"{CODEX}/config/src/config_requirements.rs#L2492-L2588"
PROFILE_SELECTION = f"{CODEX}/core/src/config/mod.rs#L5526-L5568"
APPROVAL_VALUES = f"{CODEX}/protocol/src/protocol.rs#L1163-L1187"
COMMANDS = "commands_without_prompts"
FILESYSTEM = "unrestricted_filesystem"
NEVER = SETTINGS.replace("on-request", "never")
FULL = SETTINGS.replace("workspace-write", "danger-full-access")


class CodexRequirementBlockTests(RequirementsCase):
    # Why: #1062
    def test_a_system_approval_list_blocks_never(self):
        with self.subTest(docs=MANAGED, loader=FALLBACK, choices=ALLOWLISTS):
            self.settings.write_text(NEVER, encoding="utf-8")
            self.requirements.write_text(LISTS, encoding="utf-8")
            self.assert_blocked(COMMANDS, "approval_policy", "never", APPROVAL)

    # Why: #1062
    def test_a_system_sandbox_list_blocks_full_access_and_its_approval_notes(self):
        for policy, findings in (("on-request", (COMMANDS,)), ("never", ("automatic_tools",))):
            with self.subTest(policy=policy, docs=MANAGED, loader=FALLBACK, choices=ALLOWLISTS):
                self.settings.write_text(FULL.replace("on-request", policy), encoding="utf-8")
                self.requirements.write_text(LISTS.replace('["on-request"]', f'["{policy}"]'), encoding="utf-8")
                report, markdown = self.assert_blocked(FILESYSTEM, "sandbox_mode", "danger-full-access", SANDBOX)
                approval = next(entry for entry in report["catalog"] if entry["name"] == "approval_policy")
                self.assertEqual(approval["observations"], [policy])
                self.assertTrue({risk["rule"] for risk in report["risks"]}.isdisjoint(findings))
                self.assertNotIn("ordinary commands can run without asking", markdown.lower())
                self.assertNotIn("MCP and app tool calls can run without asking", markdown)
                if policy == "never":
                    self.assertIn(COMMANDS, [risk["rule"] for risk in report["risks"]])
                    self.assertNotIn("These settings turn off the filesystem sandbox", markdown)

    # Why: #1062
    def test_system_lists_still_block_configured_values_with_other_gaps(self):
        for gap_source in ("config", "requirements", "profile"):
            with self.subTest(gap_source=gap_source, docs=MANAGED, loader=FALLBACK):
                settings = FULL.replace("on-request", "never")
                self.settings.write_text(settings + ("unchecked = true\n" if gap_source == "config" else ""),
                                         encoding="utf-8")
                self.requirements.write_text(LISTS + ("unchecked = true\n" if gap_source == "requirements" else ""),
                                             encoding="utf-8")
                if gap_source == "profile":
                    self.settings.with_name("work.config.toml").write_text(settings, encoding="utf-8")
                for rule, name, value, key in ((COMMANDS, "approval_policy", "never", APPROVAL),
                                               (FILESYSTEM, "sandbox_mode", "danger-full-access", SANDBOX)):
                    report, markdown = self.assert_blocked(rule, name, value, key, status=2)
                    self.assertTrue(report["inspection_gaps"])
                    self.assertIn("## Not checked (1)", markdown)

    # Why: #1062
    def test_a_sandbox_list_with_profiles_or_host_entries_keeps_the_warning(self):
        self.settings.write_text(FULL, encoding="utf-8")
        for extra, status in ((BUILT_IN_PROFILES, 0), (HOST_SANDBOX, 2)):
            with self.subTest(extra=extra, docs=MANAGED, profiles=PROFILE_SELECTION):
                self.requirements.write_text(LISTS + extra, encoding="utf-8")
                self.assert_warning_remains(FILESYSTEM, status=status)

    # Why: #1062
    def test_lists_without_a_valid_fallback_keep_the_warning(self):
        self.settings.write_text(FULL.replace("on-request", "never"), encoding="utf-8")
        for lists in (f'{APPROVAL} = []\n{SANDBOX} = ["workspace-write"]\n',
                      f'{APPROVAL} = ["on-request", "unknown-policy"]\n'
                      f'{SANDBOX} = ["read-only", "unknown-mode"]\n',
                      f'{APPROVAL} = ["granular"]\n'):
            with self.subTest(lists=lists, choices=ALLOWLISTS, approval_values=APPROVAL_VALUES):
                self.requirements.write_text(lists, encoding="utf-8")
                self.assert_warning_remains(COMMANDS)
                self.assert_warning_remains(FILESYSTEM)

    def assert_blocked(self, rule, name, value, key, *, status=0):
        report = json.loads(self.scan("json", expected_status=status))
        markdown = self.scan("markdown", expected_status=status)
        self.assertNotIn(rule, [risk["rule"] for risk in report["risks"]])
        ruled_out, = [item for item in report["ruled_out"] if item["rule"] == rule]
        self.assertEqual(ruled_out["entry"], f"config-1:{name}")
        self.assertEqual(ruled_out["requirement"], {"key": key, "source": SOURCE})
        self.assertNotIn(rule, section(markdown, "Findings"))
        line, = [line for line in section(markdown, "Ruled out").splitlines() if f"`{rule}`" in line]
        for statement in (ruled_out["statement"], line.replace("`", "").replace("**", "")):
            self.assertIn(f'{name} = "{value}"', statement)
            self.assertIn(f"{key} in {SOURCE} does not allow", statement)
            self.assertIn("uses an allowed value instead unless", statement)
            for higher in ("cloud requirements", "managed_config.toml", "MDM", "replaces the list"):
                self.assertIn(higher, statement)
        return report, markdown

    def assert_warning_remains(self, rule, *, status=0):
        report = json.loads(self.scan("json", expected_status=status))
        markdown = self.scan("markdown", expected_status=status)
        self.assertIn(rule, [risk["rule"] for risk in report["risks"]])
        self.assertNotIn(rule, [item["rule"] for item in report["ruled_out"]])
        self.assertIn(f"`{rule}`", section(markdown, "Findings"))
