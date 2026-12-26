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
STARTUP_PAIR = f"{CODEX}/core/src/config/mod.rs#L4742-L4758"
LEGACY_ORDER = f"{CODEX}/config/src/loader/mod.rs#L148-L161"
LEGACY_REQUIREMENTS = f"{CODEX}/config/src/loader/mod.rs#L1036-L1073"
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
        for policy in ("on-request", "never"):
            with self.subTest(policy=policy, docs=MANAGED, loader=FALLBACK, choices=ALLOWLISTS, pair=STARTUP_PAIR):
                self.settings.write_text(FULL.replace("on-request", policy), encoding="utf-8")
                self.requirements.write_text(LISTS, encoding="utf-8")
                report, markdown = self.assert_blocked(FILESYSTEM, "sandbox_mode", "danger-full-access", SANDBOX)
                approval = next(entry for entry in report["catalog"] if entry["name"] == "approval_policy")
                self.assertEqual(approval["observations"], [policy])
                self.assertTrue({risk["rule"] for risk in report["risks"]}.isdisjoint((COMMANDS, "automatic_tools")))
                self.assertNotIn("ordinary commands can run without asking", markdown.lower())
                self.assertNotIn("MCP and app tool calls can run without asking", markdown)

    # Why: #1062
    def test_the_approval_list_keeps_the_commands_warning_when_full_access_stays(self):
        self.requirements.write_text(f'{APPROVAL} = ["on-request"]\n', encoding="utf-8")
        for sandbox in ('sandbox_mode="danger-full-access"', 'default_permissions=":danger-full-access"'):
            with self.subTest(sandbox=sandbox, docs=MANAGED, loader=FALLBACK, choices=ALLOWLISTS):
                settings = NEVER.replace('sandbox_mode="workspace-write"', sandbox)
                self.settings.write_text(settings, encoding="utf-8")
                self.assert_warning_remains(COMMANDS)
                self.assert_warning_remains(FILESYSTEM)
                self.assertIn("Ordinary commands can run without asking", self.scan("markdown"))

    # Why: #1062
    def test_the_sandbox_list_keeps_the_warnings_when_never_stays(self):
        self.settings.write_text(FULL.replace("on-request", "never"), encoding="utf-8")
        sandbox_list = f'{SANDBOX} = ["read-only", "workspace-write"]\n'
        for approval_list in ("", f'{APPROVAL} = ["never"]\n'):
            with self.subTest(approval_list=approval_list, pair=STARTUP_PAIR, choices=ALLOWLISTS):
                self.requirements.write_text(sandbox_list + approval_list, encoding="utf-8")
                self.assert_warning_remains(FILESYSTEM)
                self.assert_warning_remains(COMMANDS)
                self.assert_warning_remains("automatic_tools")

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
    def test_legacy_managed_config_keeps_both_warnings(self):
        with self.subTest(docs=MANAGED, order=LEGACY_ORDER, requirements=LEGACY_REQUIREMENTS):
            self.settings.write_text(FULL.replace("on-request", "never"), encoding="utf-8")
            self.requirements.write_text(LISTS, encoding="utf-8")
            legacy = self.system / "managed_config.toml"
            legacy.write_text('approval_policy = "never"\n', encoding="utf-8")
            for rule in (COMMANDS, FILESYSTEM):
                self.assert_warning_remains(rule, status=2)
            self.assertIn("Codex's system folder", section(self.scan("markdown", expected_status=2), "Not checked"))
            legacy.unlink()
            self.assert_blocked(COMMANDS, "approval_policy", "never", APPROVAL)
            self.assert_blocked(FILESYSTEM, "sandbox_mode", "danger-full-access", SANDBOX)

    # Why: #1062
    def test_ruled_out_intro_explains_config_checks_and_system_requirements(self):
        with self.subTest(docs=MANAGED, loader=FALLBACK):
            self.settings.write_text(NEVER, encoding="utf-8")
            self.requirements.write_text(LISTS, encoding="utf-8")
            body = section(self.scan("markdown"), "Ruled out")
            intro = body.split("\n\n", 1)[0]
            self.assertIn("system requirements", intro)
            self.assertIn("settings stay-safe read", intro)
            self.assertIn("The sandbox limits what commands can write", body)
            self.assertIn(f"`{APPROVAL}` in `{SOURCE}` does not allow", body)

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

    # Why: #1100
    def test_restrictive_legacy_values_keep_both_configured_warnings(self):
        with self.subTest(source=LEGACY_REQUIREMENTS, order=LEGACY_ORDER):
            self.settings.write_text(FULL.replace("on-request", "never"), encoding="utf-8")
            self.requirements.write_text(LISTS, encoding="utf-8")
            legacy = self.system / "managed_config.toml"
            legacy.write_text('approval_policy = "untrusted"\napprovals_reviewer = "user"\nsandbox_mode = "read-only"\n',
                              encoding="utf-8")
            for rule in (COMMANDS, FILESYSTEM):
                self.assert_warning_remains(rule, status=2)
            legacy.unlink()
            self.assert_blocked(COMMANDS, "approval_policy", "never", APPROVAL)
            self.assert_blocked(FILESYSTEM, "sandbox_mode", "danger-full-access", SANDBOX)
