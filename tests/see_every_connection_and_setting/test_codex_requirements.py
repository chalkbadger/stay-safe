import json
import os
from unittest.mock import patch

from tests.codex_requirements import APPROVAL, FEATURE_REQUIREMENTS, LISTS, PLUGINS, PROFILES, SANDBOX, SOURCE
from tests.codex_requirements import SETTINGS, RequirementsCase
from tests.support import section

MANAGED_DOCS = "https://developers.openai.com/codex/enterprise/managed-configuration"
REFERENCE = "https://developers.openai.com/codex/config-file/config-reference#requirementstoml"
SANDBOX_SOURCE = ("https://github.com/openai/codex/blob/37c4a209808a03963c1d4384cd1c64c4d2bac26f/"
                  "codex-rs/config/src/config_requirements.rs#L1967-L1982")
PLUGINS_DEFAULT = "https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/features/src/lib.rs#L2138-L2143"
NORMALIZE = ("https://github.com/openai/codex/blob/rust-v0.179.0/"
             "codex-rs/core/src/config/managed_features.rs#L211-L226")
RUNTIME_AUTH = "https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/features/src/runtime_auth.rs#L9-L25"


class CodexRequirementsTests(RequirementsCase):
    # Why: #1063
    def test_plugins_pin_shows_the_lock_and_any_override_in_both_reports(self):
        for pin, enabled, state in (("false", False, "off"), ("true", True, "on")):
            self.requirements.write_text(f"[features]\nplugins = {pin}\n", encoding="utf-8")
            for own in (None, "false", "true"):
                with self.subTest(pin=pin, own=own, sources=(MANAGED_DOCS, PLUGINS_DEFAULT, NORMALIZE)):
                    self.settings.write_text(SETTINGS + (f"[features]\nplugins = {own}\n" if own else ""),
                                             encoding="utf-8")
                    override = own is not None and own != pin
                    report = json.loads(self.scan("json"))
                    self.assertEqual(report["system_requirements"][PLUGINS], {
                        "configured_enabled": enabled, "locked": True, "source": SOURCE,
                        "overrides_user_setting": override,
                    })
                    self.assertEqual(report["top_level_settings"]["config-1"],
                                     {"interpreted": 4 if own else 3, "not_checked": 0, "not_recognized": 0})
                    self.assertEqual(report["inspection_gaps"], [])
                    setup = section(self.scan("markdown"), "Your setup")
                    line, = [line for line in setup.splitlines() if f"**Plugins {state}.**" in line]
                    self.assertIn(f"Locked by `{SOURCE}`.", line)
                    self.assertEqual("This overrides your `features.plugins` setting." in line, override)

    # Why: #1063
    def test_without_a_plugins_pin_the_user_setting_stays_outside_coverage(self):
        self.settings.write_text(SETTINGS + "[features]\nplugins = true\n", encoding="utf-8")
        for content, other_feature in ((None, False), (LISTS, False), (LISTS + "[features]\nhooks = true\n", True)):
            with self.subTest(other_feature=other_feature, source=MANAGED_DOCS):
                if content is not None:
                    self.requirements.write_text(content, encoding="utf-8")
                report = json.loads(self.scan("json", expected_status=2))
                self.assertNotIn(PLUGINS, report["system_requirements"])
                self.assertEqual(report["top_level_settings"]["config-1"],
                                 {"interpreted": 3, "not_checked": 1, "not_recognized": 0})
                user_gap = "config-1: features contains fields outside reader coverage; their values were withheld."
                gaps = [user_gap]
                if other_feature:
                    gaps.insert(0, f"{SOURCE}: The file holds other settings stay-safe leaves unchecked.")
                self.assertCountEqual(report["inspection_gaps"], gaps)
                markdown = self.scan("markdown", expected_status=2)
                self.assertNotIn("**Plugins", section(markdown, "Your setup"))
                unchecked = section(markdown, "Not checked").split("### System requirements scope")[0]
                self.assertIn("features", unchecked)
                self.assertEqual(SOURCE in unchecked, other_feature)

    # Why: #1063
    def test_runtime_auth_mode_does_not_make_the_file_unreadable(self):
        for runtime in ('runtime_auth_mode = "assertion_only"\n',
                        'runtime_agent_instances = { mode = "assertion_only" }\n'):
            for pin in ("", "plugins = false\n"):
                with self.subTest(runtime=runtime, pin=pin, sources=(FEATURE_REQUIREMENTS, RUNTIME_AUTH)):
                    self.requirements.write_text("[features]\n" + pin + runtime, encoding="utf-8")
                    report = json.loads(self.scan("json"))
                    self.assertEqual(report["inspection_gaps"], [])
                    markdown = self.scan("markdown")
                    self.assertEqual(PLUGINS in report["system_requirements"], bool(pin))
                    lock = f"**Plugins off.** Locked by `{SOURCE}`."
                    self.assertEqual(lock in section(markdown, "Your setup"), bool(pin))
                    self.assertIn("## Not checked (0)", markdown)

    # Why: #1061
    def test_system_file_shows_configured_choices_and_source_in_both_reports(self):
        listed = LISTS.replace('"read-only", "workspace-write"',
                               '"read-only", "workspace-write", "external-sandbox", "sk-list-secret"')
        self.requirements.write_text(listed + f'[{PROFILES}]\n":read-only" = true\n":workspace" = true\n'
                                     '":danger-full-access" = false\ncustom = true\n'
                                     '"https://private-host.example" = true\n"sk-private-token" = true\n',
                                     encoding="utf-8")
        examples = {
            SANDBOX: ["read-only", "workspace-write", "external-sandbox"],
            APPROVAL: ["on-request"],
            PROFILES: [":read-only", ":workspace", "custom"],
        }
        data = self.scan("json")
        markdown = self.scan("markdown")
        report = json.loads(data)["system_requirements"]
        setup = section(markdown, "Your setup")
        sources = {SANDBOX: SANDBOX_SOURCE, APPROVAL: MANAGED_DOCS, PROFILES: REFERENCE}
        for key, allowed in examples.items():
            with self.subTest(key=key, source=sources[key]):
                self.assertEqual(report[key]["configured_allowed"], allowed)
                self.assertEqual(report[key]["source"], SOURCE)
                line, = [line for line in setup.splitlines() if f'`{key}`' in line]
                self.assertIn(f"`{SOURCE}`", line)
                self.assertIn("configured", line)
                self.assertIn(", ".join(f"`{choice}`" for choice in allowed), line)
                self.assertNotIn("can change", line)
        for output in (setup, data):
            self.assertNotIn(":danger-full-access", output)
            self.assertNotIn("private-host.example", output)
            self.assertNotIn("sk-private-token", output)
            self.assertNotIn("sk-list-secret", output)
            self.assertIn("withheld", output)
        self.assertEqual(report[SANDBOX]["values_withheld"], 1)
        self.assertIn("1 value withheld", next(line for line in setup.splitlines() if f"`{SANDBOX}`" in line))
        self.assertEqual(report[PROFILES]["values_withheld"], 2)

    # Why: #1061
    def test_sandbox_and_approval_show_where_admins_can_set_missing_limits(self):
        fixtures = (
            (None, ("sandbox", APPROVAL)),
            (LISTS, ()),
            (f'[{PROFILES}]\n":read-only" = true\n', (APPROVAL,)),
            ('allowed_sandbox_modes = ["read-only"]\n', (APPROVAL,)),
            ('allowed_approval_policies = ["on-request"]\n', ("sandbox",)),
        )
        for content, unset in fixtures:
            with self.subTest(unset=unset, source=REFERENCE):
                if content is not None:
                    self.requirements.write_text(content, encoding="utf-8")
                report = json.loads(self.scan("json"))["system_requirements"]
                setup = section(self.scan("markdown"), "Your setup")
                self.assertEqual(tuple(key for key in report if "can_change" in report[key]), unset)
                fallback_lines = [line for line in setup.splitlines() if "can change" in line]
                self.assertEqual(len(fallback_lines), len(unset))
                for key, line in zip(unset, fallback_lines):
                    for message in (report[key]["can_change"], line):
                        self.assertIn(f"No limit set in `{SOURCE}`", message)
                        self.assertIn("your config, a project's config or a command-line flag can change", message.lower())
                        self.assertIn("administrator can limit it", message)
                        for limit in ((SANDBOX, PROFILES) if key == "sandbox" else (APPROVAL,)):
                            self.assertIn(f"`{limit}`", message)

    # Why: #1061
    def test_selected_snapshots_and_claude_only_leave_the_system_file_unopened(self):
        self.requirements.write_text(LISTS, encoding="utf-8")
        real_open = os.open

        def trap(path, *args, **kwargs):
            if os.path.basename(os.fsdecode(path)) == self.requirements.name:
                self.fail("A scan outside Codex discovery tried to open the system requirements.")
            return real_open(path, *args, **kwargs)

        claude = self.root / ".claude" / "settings.json"
        claude.parent.mkdir()
        claude.write_text("{}", encoding="utf-8")
        with patch("os.open", side_effect=trap):
            for args in (("--config", str(self.settings)), ("--agent", "claude")):
                with self.subTest(args=args):
                    output = self.scan("json", *args)
                    self.assertNotIn("system_requirements", json.loads(output))
                    self.assertNotIn(SOURCE, output)

    # Why: #1061
    def test_windows_leaves_system_requirements_unopened(self):
        self.requirements.write_text(LISTS, encoding="utf-8")
        real_open = os.open

        def trap(path, *args, **kwargs):
            if os.path.basename(os.fsdecode(path)) == self.requirements.name:
                self.fail("A Windows scan tried to open the Unix system requirements.")
            return real_open(path, *args, **kwargs)

        with patch("stay_safe.cli.sys.platform", "win32"), patch("os.open", side_effect=trap):
            report = json.loads(self.scan("json", "--agent", "codex", expected_status=2))
        self.assertNotIn("system_requirements", report)
        self.assertIn("managed policies and runtime overrides are not inspected", " ".join(report["scope"]))
