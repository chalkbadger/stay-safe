import json
import os
from pathlib import Path
import subprocess
import sys
from unittest import skipUnless
from unittest.mock import patch

from tests.codex_requirements import APPROVAL, FEATURE_REQUIREMENTS, LISTS, PLUGINS, PROFILES, SANDBOX, SOURCE
from tests.codex_requirements import CODEX_SOURCE, MCP, MCP_FILTER_TESTS, MCP_MATCHING, MCP_POLICY, RequirementsCase, SETTINGS
from tests.support import ROOT, closing_line, section, hang_guard

MANAGED_DOCS = "https://developers.openai.com/codex/enterprise/managed-configuration"
REFERENCE = "https://developers.openai.com/codex/config-file/config-reference#requirementstoml"
FOLDER_GAP = "System config folder: /etc/codex holds Codex configuration that was not inspected."


class CodexRequirementsLimitsTests(RequirementsCase):
    # Why: #1363
    @skipUnless(sys.platform in ("darwin", "linux"), "Unix system requirements discovery")
    def test_unchecked_requirements_access_blocks_ruled_out_statements(self):
        self.requirements.write_text(LISTS, encoding="utf-8")
        control = json.loads(self.scan("json"))
        self.assertEqual(control["inspection_gaps"], [])
        self.assertTrue(control["ruled_out"])
        self.assertIn("## Ruled out", self.scan("markdown"))
        actual_lstat = Path.lstat

        def deny_metadata(path):
            if path == self.requirements:
                raise PermissionError(13, "fixture metadata denied")
            return actual_lstat(path)

        cases = [(deny_metadata, {}, f"{SOURCE}: stay-safe could not check ownership and permissions.")]
        if sys.platform == "linux":
            cases.append((actual_lstat, {self.requirements: (65534, 65534)},
                          "Stay Safe can't tell who owns the system policy files from where it runs."))
        for read_metadata, ownership, gap in cases:
            with self.subTest(gap=gap), patch.object(Path, "lstat", read_metadata):
                data = json.loads(self.scan("json", expected_status=2, ownership=ownership))
                self.assertEqual(data["inspection_gaps"], [gap])
                self.assertEqual(data["ruled_out"], [])
                markdown = self.scan("markdown", expected_status=2, ownership=ownership)
                self.assertNotIn("## Ruled out", markdown)

    # Why: #1068
    def test_legacy_system_file_skips_mcp_identity_matching_but_checks_names(self):
        self.settings.write_text(SETTINGS + '[mcp_servers.docs]\ncommand = "test-program"\n'
                                 '[mcp_servers.scratch]\ncommand = "scratch-program"\n', encoding="utf-8")
        baseline = json.loads(self.scan("json"))
        self.requirements.write_text('[mcp_servers.docs]\nidentity = { command = "different-program" }\n', encoding="utf-8")
        legacy = self.system / "managed_config.toml"
        for present in (True, False):
            with self.subTest(present=present, sources=(CODEX_SOURCE + "config/src/loader/mod.rs#L497-L523",
                                                       CODEX_SOURCE + "config/src/loader/mod.rs#L1036-L1041",
                                                       MCP_FILTER_TESTS)):
                if present:
                    legacy.touch()
                else:
                    legacy.unlink()
                status = 2 if present else 0
                report = json.loads(self.scan("json", expected_status=status))
                markdown = self.scan("markdown", expected_status=status)
                self.assertEqual(report["system_requirements"][MCP], {"configured_allowed": ["docs"], "source": SOURCE})
                self.assertEqual(report["inspection_gaps"], [FOLDER_GAP] if present else [])
                entries = {"config-1:approvals_reviewer", "config-1:sandbox_mode"}
                if present:
                    entries.add("config-1:mcp_servers.docs")
                expected_risks = [risk for risk in baseline["risks"] if risk["entry"] in entries]
                self.assertEqual(report["risks"], expected_risks)
                setup = section(markdown, "Your setup")
                for name in ("docs", "scratch"):
                    entry, = [entry for entry in report["catalog"] if entry["name"] == f"mcp_servers.{name}"]
                    if present and name == "docs":
                        self.assertIn("configured enabled", entry["observations"])
                        self.assertIn("MCP server `docs`: on", setup)
                    else:
                        self.assertTrue(any("disabled" in item and SOURCE in item for item in entry["observations"]))
                        self.assertIn(f"MCP server `{name}`: off because `{SOURCE}`", setup)
                self.assertEqual("Codex's system folder" in section(markdown, "Not checked"), present)

    # Why: #1068
    def test_mcp_regex_leaves_configured_servers_as_they_were_and_names_the_gap(self):
        self.settings.write_text(
            SETTINGS + '[mcp_servers.remote]\nurl = "https://server.invalid/mcp"\n'
            '[mcp_servers.local]\ncommand = "test-program"\nargs = ["test-arg"]\nenabled = false\n', encoding="utf-8")
        baseline = json.loads(self.scan("json"))
        before = section(self.scan("markdown"), "Your setup")
        pattern = '{ match = "regex", expression = "private-pattern.*" }'
        self.requirements.write_text(
            f'[mcp_servers.remote]\nidentity = {{ url = {pattern} }}\n'
            f'[mcp_servers.local]\nidentity = {{ command = {{ executable = "test-program", args = [{pattern}] }} }}\n'
            f'[mcp_servers.unconfigured]\nidentity = {{ url = {pattern} }}\n', encoding="utf-8")
        with self.subTest(sources=(MCP_MATCHING, MCP_POLICY)):
            data = self.scan("json", expected_status=2)
            markdown = self.scan("markdown", expected_status=2)
            report = json.loads(data)
            self.assertEqual(report["catalog"], baseline["catalog"])
            self.assertEqual(report["risks"], baseline["risks"])
            setup = section(markdown, "Your setup")
            for name in ("remote", "local"):
                original, = [line for line in before.splitlines() if f"MCP server `{name}`:" in line]
                self.assertIn(original, setup)
            gaps = report["inspection_gaps"]
            self.assertEqual(len(gaps), 2)
            for gap in (*gaps, section(markdown, "Not checked")):
                for word in (SOURCE, "regex", "did not check"):
                    self.assertIn(word, gap)
                self.assertNotIn("unconfigured", gap)
            for name in ("remote", "local"):
                self.assertEqual(sum(name in gap for gap in gaps), 1)
            for output in (data, markdown):
                self.assertNotIn("private-pattern", output)

    # Why: #1068
    def test_invalid_mcp_allowlist_gives_a_file_gap_and_withholds_choices(self):
        for invalid in (
            'mcp_servers = ["private-value"]',
            'mcp_servers.private_server = "private-value"',
            'mcp_servers.private_server = { command = "private-value" }',
            'mcp_servers.private_server.identity = { command = 1 }',
            'mcp_servers.private_server.identity.command = { executable = "private-value" }',
            'mcp_servers.private_server.identity.command = { executable = "private-value", args = ["private-value"] }',
            'mcp_servers.private_server.identity.command = { executable = "private-value", args = [], extra = true }',
            'mcp_servers.private_server.identity.url = { match = "prefix", value = 1 }',
            'mcp_servers.private_server.identity.url = { match = "exact", value = "private-value", extra = true }',
            'mcp_servers.private_server.identity.url = { match = "regex", value = "private-value" }',
            'mcp_servers.private_server.identity.url = { match = "unknown", value = "private-value" }',
        ):
            with self.subTest(invalid=invalid, source=MCP_POLICY):
                self.requirements.write_text(LISTS + invalid + '\n[features]\nplugins = false\n', encoding="utf-8")
                self.assert_unreadable(MCP)

    # Why: #1063
    def test_invalid_features_or_plugins_gives_a_file_gap_and_withholds_choices(self):
        for entry, reason in (('features = ["private-value"]\n', "`features` must be a table"),
                              ('[features]\nplugins = "private-value"\n', f"`{PLUGINS}` must be a Boolean"),
                              ("[features]\nplugins = 1\n", f"`{PLUGINS}` must be a Boolean")):
            with self.subTest(entry=entry, source=FEATURE_REQUIREMENTS):
                self.requirements.write_text(LISTS + entry, encoding="utf-8")
                self.assert_unreadable(reason)

    # Why: #1061
    def test_higher_requirements_are_unchecked_without_an_inspection_error(self):
        for found in (False, True):
            with self.subTest(found=found, source=MANAGED_DOCS):
                if found:
                    self.requirements.write_text(LISTS, encoding="utf-8")
                report = json.loads(self.scan("json"))
                self.assertEqual(report["inspection_gaps"], [])
                self.assertEqual(report["file_inspection"], "complete for supported fields")
                markdown = self.scan("markdown")
                for scope in (" ".join(report["scope"]), section(markdown, "Not checked")):
                    for reason in ("cloud requirements", "managed_config.toml", "MDM", "can change",
                                   "configured limits", "stay-safe leaves"):
                        self.assertIn(reason.lower(), scope.lower())
                self.assertIn("## Not checked (0)", markdown)

    # Why: #1061
    def test_selected_snapshot_still_says_managed_policies_are_unchecked(self):
        args = ("--config", str(self.settings))
        report = json.loads(self.scan("json", *args))
        self.assertIn("managed policies and runtime overrides are not inspected", " ".join(report["scope"]))
        self.assertIn("Managed policies are outside this scan", self.scan("markdown", *args))

    # Why: #1061
    def test_unread_settings_keep_one_file_gap_without_printing_names_or_values(self):
        for unread in ('[hooks]\nmanaged_dir = "/private-host.example"\n',
                       '[plugins.private-plugin.mcp_servers.private-server]\nidentity = { command = "private-command" }\n',
                       'unknown_private_key = "private-secret"\n'):
            with self.subTest(unread=unread, source=REFERENCE):
                self.requirements.write_text(LISTS + unread, encoding="utf-8")
                data = self.scan("json", expected_status=2)
                markdown = self.scan("markdown", expected_status=2)
                report = json.loads(data)
                gap, = report["inspection_gaps"]
                for text in (gap, section(markdown, "Not checked")):
                    self.assertIn(SOURCE, text)
                    self.assertIn("holds other settings stay-safe leaves unchecked", text)
                self.assertEqual(report["system_requirements"][SANDBOX]["configured_allowed"],
                                 ["read-only", "workspace-write"])
                self.assertIn(f"`{SANDBOX}`, configured in `{SOURCE}`", section(markdown, "Your setup"))
                for output in (data, markdown):
                    self.assertNotIn("private-", output)
                    self.assertNotIn("unknown_private_key", output)

    # Why: #1061
    def test_host_overrides_leave_sandbox_values_out_and_keep_approval(self):
        profiles = f'[{PROFILES}]\n":workspace" = true\n'
        host = ('[[remote_sandbox_config]]\nhostname_patterns = ["private-host.example", "*"]\n'
                'allowed_sandbox_modes = ["read-only", "workspace-write", "danger-full-access"]\n')
        for base in (f'{APPROVAL} = ["on-request"]\n', LISTS + profiles):
            for extra in ("", '\n[hooks]\nmanaged_dir = "/private-location"\n'):
                with self.subTest(top_level_sandbox=base.startswith(LISTS), extra=bool(extra), source=REFERENCE):
                    self.requirements.write_text(base + host + extra, encoding="utf-8")
                    data = self.scan("json", expected_status=2)
                    markdown = self.scan("markdown", expected_status=2)
                    report = json.loads(data)
                    gap, = report["inspection_gaps"]
                    for text in (gap, section(markdown, "Not checked")):
                        self.assertIn(SOURCE, text)
                        self.assertIn("Host entries can replace the sandbox list", text)
                        self.assertEqual("holds other settings" in text, bool(extra))
                    requirements = report["system_requirements"]
                    self.assertEqual(set(requirements), {APPROVAL})
                    self.assertEqual(requirements[APPROVAL]["configured_allowed"], ["on-request"])
                    setup = section(markdown, "Your setup")
                    self.assertIn(f"`{APPROVAL}`, configured in `{SOURCE}`: `on-request`", setup)
                    for omitted in (SANDBOX, PROFILES, "No limit set", ":workspace"):
                        self.assertNotIn(omitted, setup)
                    for output in (data, markdown):
                        self.assertNotIn("private-", output)
                        self.assertNotIn("danger-full-access", output)

    # Why: #1061
    def test_requirements_stop_triggering_the_system_folder_gap_but_other_config_keeps_it(self):
        self.requirements.write_text(LISTS, encoding="utf-8")
        self.assertEqual(json.loads(self.scan("json"))["inspection_gaps"], [])
        for name in ("config.toml", "managed_config.toml", "rules/company.rules"):
            with self.subTest(name=name):
                other = self.system / name
                other.parent.mkdir(exist_ok=True)
                other.write_text("private-command-or-host", encoding="utf-8")
                json_output = self.scan("json", expected_status=2)
                report = json.loads(json_output)
                self.assertEqual(report["inspection_gaps"], [FOLDER_GAP])
                self.assertEqual(report["system_requirements"][APPROVAL]["configured_allowed"], ["on-request"])
                self.assertNotIn("private-command-or-host", json_output)
                markdown = self.scan("markdown", expected_status=2)
                self.assertIn("Codex's system folder", section(markdown, "Not checked"))
                self.assertNotIn("private-command-or-host", markdown)
                other.unlink()

    # Why: #1061
    def test_unusable_file_or_invalid_shape_gives_a_file_gap_and_withholds_all_choices(self):
        files = (
            (b'["private-parse-error"', "valid UTF-8 TOML"),
            (b"#\xff", "valid UTF-8 TOML"),
            (LISTS.encode().ljust(1024 * 1024 + 1), "1 MiB"),
            (b'allowed_sandbox_modes = ["workspace-write", 1]\nallowed_approval_policies = ["on-request"]',
             SANDBOX),
            (b'allowed_approval_policies = "private-value"\nallowed_sandbox_modes = ["workspace-write"]',
             APPROVAL),
            ((LISTS + f'{PROFILES} = [":workspace"]\n').encode(), PROFILES),
            ((LISTS + f'[{PROFILES}]\ncustom = 1\n').encode(), PROFILES),
            ((LISTS + f'[{PROFILES}]\ncustom = "private-value"\n').encode(), PROFILES),
        )
        for contents, reason in files:
            with self.subTest(reason=reason, source=REFERENCE):
                self.requirements.write_bytes(contents)
                self.assert_unreadable(reason)
        real_open = os.open

        def deny(path, *args, **kwargs):
            if os.path.basename(os.fsdecode(path)) == self.requirements.name:
                raise PermissionError(13, "private-open-error")
            return real_open(path, *args, **kwargs)

        self.requirements.write_text(LISTS, encoding="utf-8")
        with patch("os.open", side_effect=deny):
            self.assert_unreadable("could not read")
        self.requirements.unlink()
        target = self.config(LISTS, "target.toml")
        self.requirements.symlink_to(target)
        self.assert_unreadable("symbolic link")
        target.unlink()
        self.assert_unreadable("symbolic link")
        self.requirements.unlink()
        self.requirements.mkdir()
        self.assert_unreadable("regular file")

    # Why: #1061
    def test_fifo_returns_a_file_gap_without_waiting_for_a_writer(self):
        os.mkfifo(self.requirements)
        code = ("import sys\nfrom pathlib import Path\nfrom stay_safe import cli\n"
                "cli.SYSTEM = Path(sys.argv[1])\n"
                "raise SystemExit(cli.main(['--agent', 'codex', '--format', 'json']))\n")
        run = subprocess.run([sys.executable, "-B", "-c", code, str(self.system)], cwd=self.root,
                             env={**self.env, "PYTHONPATH": str(ROOT)}, capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(run.stderr, closing_line(run.stdout))
        gap, = json.loads(run.stdout)["inspection_gaps"]
        self.assertIn(SOURCE, gap)
        self.assertIn("regular file", gap)

    def assert_unreadable(self, reason):
        data = self.scan("json", expected_status=2)
        markdown = self.scan("markdown", expected_status=2)
        report = json.loads(data)
        gap, = report["inspection_gaps"]
        self.assertEqual(report["file_inspection"], "incomplete")
        self.assertNotIn("system_requirements", report)
        setup = section(markdown, "Your setup")
        for key in (SANDBOX, PROFILES, APPROVAL, "Plugins", "MCP server allowlist"):
            self.assertNotIn(key, setup)
        for diagnostic in (gap, section(markdown, "Not checked")):
            self.assertIn(SOURCE, diagnostic)
            self.assertIn(reason, diagnostic)
        for output in (data, markdown):
            self.assertNotIn("private-", output)

    # Why: #1100
    def test_legacy_scan_withholds_unsupported_fields_and_keeps_supported_siblings(self):
        legacy = self.system / "managed_config.toml"
        for other in ('approval_policy = "private-policy"', 'approvals_reviewer = ["private-reviewer"]',
                      'private-key = "private-command"', '[private-profile]\napproval_policy = "never"'):
            with self.subTest(other=other, docs=MANAGED_DOCS):
                legacy.write_text('sandbox_mode = "read-only"\n' + other, encoding="utf-8")
                data = self.scan("json", expected_status=2)
                markdown = self.scan("markdown", expected_status=2)
                report = json.loads(data)
                self.assertIn(FOLDER_GAP, report["inspection_gaps"])
                self.assertIn("Codex's system folder", section(markdown, "Not checked"))
                for output in (data, markdown):
                    self.assertNotIn("private-", output)
                fields = {k: v["configured_value"] for k, v in report["system_requirements"].items()
                          if "configured_value" in v}
                self.assertEqual(fields, {"sandbox_mode": "read-only"})
                setup = section(markdown, "Your setup").split("### System requirements\n")[1]
                self.assertIn("`read-only`", setup)
                self.assertNotIn("`never`", setup)

    # Why: #1100
    def test_unsafe_legacy_inputs_leave_a_gap_without_values(self):
        legacy = self.system / "managed_config.toml"
        prefix = b'approval_policy = "never"\n'
        for suffix in (b"private-broken", b"#private-\xff", b"#" + b"x" * 1048576):
            with self.subTest(size=len(suffix)):
                legacy.write_bytes(prefix + suffix)
                self.assert_legacy_gap()
        legacy.unlink()
        legacy.symlink_to(self.config(prefix.decode(), "private-target.toml"))
        self.assert_legacy_gap()

    def assert_legacy_gap(self):
        data = self.scan("json", expected_status=2)
        markdown = self.scan("markdown", expected_status=2)
        report = json.loads(data)
        self.assertIn(FOLDER_GAP, report["inspection_gaps"])
        self.assertIn("Codex's system folder", section(markdown, "Not checked"))
        self.assertNotIn("approval_policy", report["system_requirements"])
        self.assertNotIn("`never`", section(markdown, "Your setup"))
        for output in (data, markdown):
            self.assertNotIn("private-", output)

    # Why: #1100
    def test_snapshot_leaves_legacy_requirements_unopened(self):
        legacy = self.system / "managed_config.toml"
        legacy.write_text('approval_policy = "never"', encoding="utf-8")
        real_open = os.open

        def trap(path, *args, **kwargs):
            self.assertNotEqual(os.path.basename(os.fsdecode(path)), legacy.name)
            return real_open(path, *args, **kwargs)

        with patch("os.open", side_effect=trap):
            args = ("--config", str(self.settings))
            report = json.loads(self.scan("json", *args))
            self.assertNotIn("system_requirements", report)
            self.assertIn("Managed policies are outside this scan", self.scan("markdown", *args))

    # Why: #1100
    def test_legacy_fifo_reports_a_gap_without_waiting_for_a_writer(self):
        os.mkfifo(self.system / "managed_config.toml")
        code = ("import sys\nfrom pathlib import Path\nfrom stay_safe import cli\n"
                "cli.SYSTEM = Path(sys.argv[1])\n"
                "raise SystemExit(cli.main(['--agent', 'codex', '--format', 'json']))\n")
        run = subprocess.run([sys.executable, "-B", "-c", code, str(self.system)], cwd=self.root,
                             env={**self.env, "PYTHONPATH": str(ROOT)}, capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(run.stderr, closing_line(run.stdout))
        self.assertIn(FOLDER_GAP, json.loads(run.stdout)["inspection_gaps"])
