import json
import os
from unittest.mock import patch

from tests.codex_requirements import APPROVAL, LISTS, PROFILES, SANDBOX, SOURCE, RequirementsCase
from tests.support import section

MANAGED_DOCS = "https://developers.openai.com/codex/enterprise/managed-configuration"
REFERENCE = "https://developers.openai.com/codex/config-file/config-reference#requirementstoml"


class CodexRequirementsTests(RequirementsCase):
    # Why: #1061
    def test_system_file_shows_configured_choices_and_source_in_both_reports(self):
        self.requirements.write_text(LISTS + f'[{PROFILES}]\n":read-only" = true\n":workspace" = true\n'
                                     '":danger-full-access" = false\ncustom = true\n'
                                     '"https://private-host.example" = true\n"sk-private-token" = true\n',
                                     encoding="utf-8")
        examples = {
            SANDBOX: ["read-only", "workspace-write"],
            APPROVAL: ["on-request"],
            PROFILES: [":read-only", ":workspace", "custom"],
        }
        data = self.scan("json")
        markdown = self.scan("markdown")
        report = json.loads(data)["system_requirements"]
        setup = section(markdown, "Your setup")
        for key, allowed in examples.items():
            with self.subTest(key=key, source=MANAGED_DOCS if key != PROFILES else REFERENCE):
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
            self.assertIn("withheld", output)

    # Why: #1061
    def test_missing_file_and_individually_missing_keys_show_what_can_change_each_setting(self):
        fixtures = (
            (None, (SANDBOX, PROFILES, APPROVAL)),
            (LISTS, (PROFILES,)),
            (f'[{PROFILES}]\n":read-only" = true\n', (SANDBOX, APPROVAL)),
            ('allowed_sandbox_modes = ["read-only"]\n', (PROFILES, APPROVAL)),
            ('allowed_approval_policies = ["on-request"]\n', (SANDBOX, PROFILES)),
        )
        for content, unset in fixtures:
            with self.subTest(unset=unset, source=REFERENCE):
                if content is not None:
                    self.requirements.write_text(content, encoding="utf-8")
                report = json.loads(self.scan("json"))["system_requirements"]
                setup = section(self.scan("markdown"), "Your setup")
                for key in unset:
                    self.assertNotIn("configured_allowed", report[key])
                    line, = [line for line in setup.splitlines() if f"`{key}`" in line]
                    for message in (report[key]["can_change"], line):
                        self.assertIn("your config, a project's config or a command-line flag can change", message.lower())
                        self.assertIn(key, message)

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
    def test_empty_allowlist_shows_a_configured_limit(self):
        self.requirements.write_text(f"{SANDBOX} = []\n{APPROVAL} = []\n[{PROFILES}]\n"
                                     '":read-only" = false\n', encoding="utf-8")
        report = json.loads(self.scan("json"))["system_requirements"]
        setup = section(self.scan("markdown"), "Your setup")
        for key in (SANDBOX, PROFILES, APPROVAL):
            with self.subTest(key=key, source=REFERENCE):
                self.assertEqual(report[key]["configured_allowed"], [])
                self.assertEqual(report[key]["source"], SOURCE)
                line, = [line for line in setup.splitlines() if f"`{key}`" in line]
                self.assertIn("no allowed values listed", line)
                self.assertNotIn("can change", line)
