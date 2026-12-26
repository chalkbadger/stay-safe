import json
import os
from unittest.mock import patch

from tests.codex_requirements import APPROVAL, LISTS, PLUGINS, PROFILES, SANDBOX, SOURCE, SETTINGS, RequirementsCase
from tests.codex_requirements import MCP, MCP_FILTER_TESTS, MCP_MATCHING, MCP_POLICY
from tests.support import finding_items, section

MANAGED_DOCS = "https://developers.openai.com/codex/enterprise/managed-configuration"
REFERENCE = "https://developers.openai.com/codex/config-file/config-reference#requirementstoml"
SANDBOX_SOURCE = ("https://github.com/openai/codex/blob/37c4a209808a03963c1d4384cd1c64c4d2bac26f/"
                  "codex-rs/config/src/config_requirements.rs#L1967-L1982")
PLUGINS_DEFAULT = "https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/features/src/lib.rs#L2138-L2143"
NORMALIZE = ("https://github.com/openai/codex/blob/rust-v0.179.0/"
             "codex-rs/core/src/config/managed_features.rs#L211-L226")
USER_FEATURES_GAP = "config-1: features contains fields outside reader coverage; their values were withheld."


class CodexRequirementsTests(RequirementsCase):
    # Why: #1068
    def test_mcp_allowlist_shows_names_and_source_with_identities_withheld(self):
        self.requirements.write_text(
            '[mcp_servers.docs]\nidentity = { command = "private-command" }\n'
            '[mcp_servers.remote]\nidentity = { url = { match = "prefix", value = "https://private-endpoint.invalid/" } }\n',
            encoding="utf-8")
        with self.subTest(sources=(MANAGED_DOCS, MCP_POLICY)):
            data = self.scan("json")
            markdown = self.scan("markdown")
            self.assertEqual(json.loads(data)["system_requirements"][MCP], {
                "configured_allowed": ["docs", "remote"], "source": SOURCE,
            })
            setup = section(markdown, "Your setup")
            line, = [line for line in setup.splitlines() if "MCP server allowlist" in line]
            for value in (SOURCE, "docs", "remote"):
                self.assertIn(f"`{value}`", line)
            for output in (data, markdown):
                self.assertNotIn("private-command", output)
                self.assertNotIn("private-endpoint", output)
            self.requirements.write_text(
                '[mcp_servers.sk-private-server]\nidentity = { command = "private-command" }\n', encoding="utf-8")
            data = self.scan("json")
            markdown = self.scan("markdown")
            self.assertEqual(json.loads(data)["system_requirements"][MCP], {
                "configured_allowed": [], "source": SOURCE, "values_withheld": 1,
            })
            self.assertIn("1 value withheld", section(markdown, "Your setup"))
            for output in (data, markdown):
                self.assertNotIn("sk-private-server", output)

    # Why: #1068, #1103
    def test_empty_mcp_allowlist_shows_no_servers_allowed_and_keeps_codex_apps(self):
        self.settings.write_text(
            SETTINGS + '[mcp_servers.docs]\ncommand = "private-program"\n'
            '[mcp_servers.codex_apps]\nenabled = false\nurl = "https://private-apps.invalid"\n', encoding="utf-8")
        with self.subTest(sources=(MANAGED_DOCS, MCP_FILTER_TESTS)):
            snapshot = json.loads(self.scan("json"))
            absent_file_markdown = self.scan("markdown")
            before = section(absent_file_markdown, "Your setup")
            self.assertNotIn(MCP, snapshot["system_requirements"])
            self.assertNotIn("MCP server allowlist", before)
            self.assert_mcp_state("docs", snapshot, before, True)
            self.requirements.write_text(LISTS, encoding="utf-8")
            without_allowlist = json.loads(self.scan("json"))
            self.assertNotIn(MCP, without_allowlist["system_requirements"])
            self.assertEqual(without_allowlist["catalog"], snapshot["catalog"])
            self.assertEqual(without_allowlist["risks"], snapshot["risks"])
            without_allowlist_markdown = self.scan("markdown")
            self.assert_mcp_state("docs", without_allowlist, section(without_allowlist_markdown, "Your setup"), True)
            absent_file_findings = [item for item in finding_items(absent_file_markdown) if "`docs`" in item]
            without_allowlist_findings = [item for item in finding_items(without_allowlist_markdown) if "`docs`" in item]
            self.assertTrue(absent_file_findings)
            self.assertTrue(without_allowlist_findings)
            self.assertEqual(without_allowlist_findings, absent_file_findings)
            self.requirements.write_text("mcp_servers = {}\n", encoding="utf-8")
            report = json.loads(self.scan("json"))
            self.assertEqual(report["system_requirements"][MCP], {"configured_allowed": [], "source": SOURCE})
            setup = section(self.scan("markdown"), "Your setup")
            self.assertIn(f"`{SOURCE}` allows no MCP servers", setup)
            self.assert_mcp_state("docs", report, setup, False)
            for name in ("mcp_servers.codex_apps", "features.apps"):
                before, = [entry for entry in snapshot["catalog"] if entry["name"] == name]
                after, = [entry for entry in report["catalog"] if entry["name"] == name]
                self.assertEqual(after, before)

    # Why: #1068
    def test_mcp_requirements_filter_by_name_and_identity_in_both_reports(self):
        positional = ('{ executable = "private-executable", args = '
                      '[{ match = "exact", value = "private-first" }, { match = "prefix", value = "private-second" }] }')
        endpoint = "https://private-host.invalid/mcp"
        command = 'command = "private-executable"'
        matching_args = '\nargs = ["private-first", "private-second-more"]'
        url = f'url = "{endpoint}"'
        fixtures = (
            ("absent", command, None, False),
            ("command-equal", command + matching_args, command, True),
            ("command-longer", command.replace('executable"', 'executable-more"'), command, False),
            ("url-equal", url, url, True),
            ("url-longer", f'url = "{endpoint}/more"', url, False),
            ("wrong-transport", command, url, False),
            ("args-match", command + matching_args, f"command = {positional}", True),
            ("args-wrong-executable", 'command = "private-other"' + matching_args, f"command = {positional}", False),
            ("args-too-short", command + '\nargs = ["private-first"]', f"command = {positional}", False),
            ("args-too-long", command + matching_args.replace('more"]', 'more", "private-extra"]'),
             f"command = {positional}", False),
            ("args-swapped", command + '\nargs = ["private-second-more", "private-first"]',
             f"command = {positional}", False),
            ("args-exact-mismatch", command + matching_args.replace("private-first", "private-first-more"),
             f"command = {positional}", False),
            ("args-prefix-mismatch", command + matching_args.replace("private-second", "private-other"),
             f"command = {positional}", False),
            ("url-exact-match", url, f'url = {{ match = "exact", value = "{endpoint}" }}', True),
            ("url-exact-mismatch", f'url = "{endpoint}/more"', f'url = {{ match = "exact", value = "{endpoint}" }}', False),
            ("url-prefix-match", f'url = "{endpoint}/more"', f'url = {{ match = "prefix", value = "{endpoint}" }}', True),
            ("url-prefix-mismatch", url, f'url = {{ match = "prefix", value = "{endpoint}/more" }}', False),
            ("url-prefix-inside", f'url = "https://other.invalid/?u={endpoint}"',
             f'url = {{ match = "prefix", value = "{endpoint}" }}', False),
        )
        settings, requirements = [SETTINGS], []
        for name, server, identity, _ in fixtures:
            settings.append(f"[mcp_servers.{name}]\n{server}\n")
            if identity is not None:
                requirements.append(f"[mcp_servers.{name}]\nidentity = {{ {identity} }}\n")
        self.settings.write_text("".join(settings), encoding="utf-8")
        self.requirements.write_text("".join(requirements), encoding="utf-8")
        report = json.loads(self.scan("json"))
        markdown = self.scan("markdown")
        setup = section(markdown, "Your setup")
        findings = finding_items(markdown)
        for name, server, _, enabled in fixtures:
            with self.subTest(name=name, sources=(MCP_MATCHING, MCP_POLICY, MCP_FILTER_TESTS)):
                self.assert_mcp_state(name, report, setup, enabled)
                rules = [risk["rule"] for risk in report["risks"] if risk["entry"] == f"config-1:mcp_servers.{name}"]
                expected_rules = ["self_described_tools"] if enabled else []
                if enabled and server.startswith("command"):
                    expected_rules.append("configured_program")
                self.assertCountEqual(rules, expected_rules)
                self.assertEqual(any(f"`{name}`" in item for item in findings), enabled)

    def assert_mcp_state(self, name, report, setup, enabled):
        entry, = [entry for entry in report["catalog"] if entry["name"] == f"mcp_servers.{name}"]
        line, = [line for line in setup.splitlines() if f"MCP server `{name}`:" in line]
        self.assertEqual("configured enabled" in entry["observations"], enabled)
        if enabled:
            self.assertIn(": on", line)
            self.assertNotIn(SOURCE, line)
        else:
            self.assertTrue(any("disabled" in obs and SOURCE in obs for obs in entry["observations"]))
            self.assertIn(f"off because `{SOURCE}`", line)

    # Why: #1063
    def test_plugins_pin_shows_the_lock_and_any_override_in_both_reports(self):
        for pin, enabled, state in (("false", False, "off"), ("true", True, "on")):
            self.requirements.write_text(f"[features]\nplugins = {pin}\n", encoding="utf-8")
            for own in (None, "false", "true", '"yes"'):
                with self.subTest(pin=pin, own=own, sources=(MANAGED_DOCS, PLUGINS_DEFAULT, NORMALIZE)):
                    self.settings.write_text(SETTINGS + (f"[features]\nplugins = {own}\n" if own else ""),
                                             encoding="utf-8")
                    boolean = own in ("false", "true")
                    invalid = own == '"yes"'
                    status = 2 if invalid else 0
                    override = boolean and own != pin
                    report = json.loads(self.scan("json", expected_status=status))
                    self.assertEqual(report["system_requirements"][PLUGINS], {
                        "configured_enabled": enabled, "locked": True, "source": SOURCE,
                        "overrides_user_setting": override,
                    })
                    self.assertEqual(report["top_level_settings"]["config-1"],
                                     {"interpreted": 3 + boolean, "not_checked": int(invalid), "not_recognized": 0})
                    self.assertEqual(report["inspection_gaps"], [USER_FEATURES_GAP] if invalid else [])
                    markdown = self.scan("markdown", expected_status=status)
                    self.assertEqual("`features`" in section(markdown, "Not checked"), invalid)
                    setup = section(markdown, "Your setup")
                    line, = [line for line in setup.splitlines() if f"**Plugins {state}.**" in line]
                    self.assertIn(f"Locked by `{SOURCE}`.", line)
                    self.assertEqual("This overrides your `features.plugins` setting." in line, override)

    # Why: #1063
    def test_without_a_plugins_pin_the_user_setting_stays_outside_coverage(self):
        self.settings.write_text(SETTINGS + "[features]\nplugins = true\n", encoding="utf-8")
        for content, system_gap in ((None, False), (LISTS, False), (LISTS + "[features]\n", True),
                                    (LISTS + "[features]\nhooks = true\n", True)):
            with self.subTest(content=content, source=MANAGED_DOCS):
                if content is not None:
                    self.requirements.write_text(content, encoding="utf-8")
                report = json.loads(self.scan("json", expected_status=2))
                self.assertNotIn(PLUGINS, report["system_requirements"])
                self.assertEqual(report["top_level_settings"]["config-1"],
                                 {"interpreted": 3, "not_checked": 1, "not_recognized": 0})
                gaps = [USER_FEATURES_GAP]
                if system_gap:
                    gaps.insert(0, f"{SOURCE}: The file holds other settings stay-safe leaves unchecked.")
                self.assertCountEqual(report["inspection_gaps"], gaps)
                markdown = self.scan("markdown", expected_status=2)
                self.assertNotIn("**Plugins", section(markdown, "Your setup"))
                unchecked = section(markdown, "Not checked").split("### System requirements scope")[0]
                self.assertIn("features", unchecked)
                self.assertEqual(SOURCE in unchecked, system_gap)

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

    # Why: #1100
    def test_legacy_requirements_show_each_configured_value_and_source_beside_system_lists(self):
        legacy = self.system / "managed_config.toml"
        source = "/etc/codex/managed_config.toml"
        self.requirements.write_text(LISTS, encoding="utf-8")
        for policy, reviewer, sandbox in (("never", "auto_review", "danger-full-access"),
                                          ("untrusted", "user", "read-only"),
                                          ("on-request", "guardian_subagent", "workspace-write")):
            with self.subTest(policy=policy, docs=MANAGED_DOCS, loader=(
                    "https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/config/src/loader/mod.rs#L1036-L1073")):
                fields = {"approval_policy": policy, "approvals_reviewer": reviewer, "sandbox_mode": sandbox}
                legacy.write_text("".join(f'{key} = "{value}"\n' for key, value in fields.items()), encoding="utf-8")
                data = json.loads(self.scan("json", expected_status=2))
                requirements = data["system_requirements"]
                setup = section(self.scan("markdown", expected_status=2), "Your setup")
                self.assertEqual(setup.count("### System requirements\n"), 1)
                body = setup.split("### System requirements\n")[1].split("\n### ")[0]
                with self.subTest(format="json"):
                    for key, value in fields.items():
                        self.assertEqual(requirements.get(key), {"configured_value": value, "source": source})
                for key, value in fields.items():
                    self.assertIn(f"`{key}`", body)
                    line, = [line for line in body.splitlines() if f"`{key}`" in line]
                    for word in ("configured", f"`{value}`", f"`{source}`"):
                        self.assertIn(word, line)
                for key, choices in ((APPROVAL, ["on-request"]), (SANDBOX, ["read-only", "workspace-write"])):
                    self.assertEqual(requirements[key], {"configured_allowed": choices, "source": SOURCE})
                    line, = [line for line in body.splitlines() if f"`{key}`" in line]
                    for word in (SOURCE, *choices):
                        self.assertIn(f"`{word}`", line)
