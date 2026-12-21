import json
import os
import subprocess
import sys
from unittest.mock import patch

from tests.codex_requirements import APPROVAL, FEATURE_REQUIREMENTS, LISTS, PLUGINS, PROFILES, SANDBOX, SOURCE
from tests.codex_requirements import RequirementsCase
from tests.support import ROOT, closing_line, section

MANAGED_DOCS = "https://developers.openai.com/codex/enterprise/managed-configuration"
REFERENCE = "https://developers.openai.com/codex/config-file/config-reference#requirementstoml"
FOLDER_GAP = "System config folder: /etc/codex holds Codex configuration that was not inspected."


class CodexRequirementsLimitsTests(RequirementsCase):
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
                       '[mcp_servers]\nprivate-server = "private-command"\n',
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
                             env={**self.env, "PYTHONPATH": str(ROOT)}, capture_output=True, text=True, timeout=10)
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
        self.assertNotIn("configured_allowed", data)
        setup = section(markdown, "Your setup")
        for key in (SANDBOX, PROFILES, APPROVAL):
            self.assertNotIn(key, setup)
        for diagnostic in (gap, section(markdown, "Not checked")):
            self.assertIn(SOURCE, diagnostic)
            self.assertIn(reason, diagnostic)
        for output in (data, markdown):
            self.assertNotIn("private-", output)
