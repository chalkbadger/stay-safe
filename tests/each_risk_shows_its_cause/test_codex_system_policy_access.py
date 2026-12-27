import json
import sys
from unittest import skipUnless
from unittest.mock import patch

from tests.codex_requirements import LISTS, SOURCE, RequirementsCase
from tests.support import finding_items


@skipUnless(sys.platform in ("darwin", "linux"), "Unix system requirements discovery")
class CodexSystemPolicyAccessTests(RequirementsCase):
    # Why: #1363
    def test_requirements_file_and_folder_warnings_name_the_path_and_cause(self):
        self.requirements.write_text(LISTS, encoding="utf-8")
        rule = "writable_managed_settings"
        folder = SOURCE.rsplit("/", 1)[0]
        for mode, owners, cause in (
            (0o775, (0, 0), None),
            (0o755, (12345, 0), "owned by an account other than root"),
            (0o775, (0, 12345), "group-write bit"),
            (0o777, (0, 0), "other-write bit"),
        ):
            for fixture, label, kind in ((self.requirements, SOURCE, "file"), (self.system, folder, "folder")):
                self.requirements.chmod(0o644)
                self.system.chmod(0o755)
                fixture.chmod(mode)
                ownership = {fixture: owners}
                with self.subTest(path=label, cause=cause):
                    advice = f"The {kind} should be owned by root and writable only by administrators."
                    for fmt in ("json", "markdown"):
                        with self.subTest(format=fmt):
                            output = self.scan(fmt, "--agent", "codex", ownership=ownership)
                            if fmt == "json":
                                warnings = [f"{risk['title']} {risk['explanation']} {risk['advice']}"
                                            for risk in self.findings_for_rule(json.loads(output), rule)]
                            else:
                                warnings = [item for item in finding_items(output) if rule in item]
                            if cause is None:
                                self.assertEqual(warnings, [])
                            else:
                                self.assertEqual(len(warnings), 1, warnings)
                                for text in (f"`{label}`", cause, "Ask your administrator", advice):
                                    self.assertIn(text, warnings[0])

        self.system.chmod(0o1777)
        self.requirements.chmod(0o666)
        with self.subTest(sticky_folder=True):
            data = json.loads(self.scan("json", "--agent", "codex"))
            findings = self.findings_for_rule(data, rule)
            self.assertCountEqual([risk["title"] for risk in findings],
                                  [f"`{path}` has the other-write bit set." for path in (folder, SOURCE)])
            folder_risk = next(risk for risk in findings if risk["title"].startswith(f"`{folder}`"))
            self.assertIn("could add system policy files", folder_risk["explanation"])
            markdown = [item for item in finding_items(self.scan("markdown", "--agent", "codex")) if rule in item]
            self.assertEqual(len(markdown), 2, markdown)
            for path in (folder, SOURCE):
                self.assertTrue(any(f"`{path}` has the other-write bit set." in item for item in markdown), markdown)

        with patch("stay_safe.cli.read_system_requirements",
                   side_effect=AssertionError("selected config inspected system requirements")):
            for fmt in ("json", "markdown"):
                with self.subTest(format=fmt, selected_config=True):
                    self.assertNotIn(rule, self.scan(fmt, "--agent", "codex", "--config", str(self.settings)))

    # Why: #1580
    def test_legacy_policy_warning_names_unsafe_owner_or_mode_and_administrator_fix(self):
        legacy = self.system / "managed_config.toml"
        rule = "writable_managed_settings"
        for contents, mode, owners, cause in (
            ("", 0o644, (12345, 0), "non-root owner"),
            ('sandbox_mode="read-only"', 0o664, (0, 12345), "non-admin group-write bit"),
            ('sandbox_mode="read-only"', 0o666, (0, 0), "other-write bit"),
            ("", 0o666, (12345, 12345), "non-root owner, non-admin group-write bit, other-write bit"),
            ('sandbox_mode="read-only"', 0o664, (0, 0), None),
            ("broken =", 0o666, (12345, 0), None),
        ):
            with self.subTest(contents=contents, mode=mode, owners=owners):
                legacy.write_text(contents, encoding="utf-8")
                legacy.chmod(mode)
                options = dict(expected_status=2, ownership={legacy: owners})
                report = json.loads(self.scan("json", "--agent", "codex", **options))
                markdown = self.scan("markdown", "--agent", "codex", **options)
                self.assertIn("System config folder: /etc/codex holds Codex configuration that was not inspected.",
                              report["inspection_gaps"])
                if contents.startswith("sandbox_mode"):
                    self.assertEqual(report["system_requirements"]["sandbox_mode"]["configured_value"], "read-only")
                    self.assertIn("`read-only`", markdown.split("### System requirements\n")[1])
                risks = self.findings_for_rule(report, rule)
                items = [item for item in finding_items(markdown) if rule in item]
                if cause is None:
                    self.assertEqual(risks, [])
                    self.assertEqual(items, [])
                    continue
                self.assertEqual(len(risks), 1)
                self.assertEqual(len(items), 1)
                title = f"`/etc/codex/managed_config.toml`: {cause}."
                effect = "ACLs may block user writes."
                advice = ("Ask your administrator to check the policy and make it root-owned "
                          "and writable only by administrators.")
                self.assertEqual(risks[0]["title"], title)
                self.assertEqual(risks[0]["explanation"], effect)
                self.assertEqual(risks[0]["advice"], advice)
                self.assertIn(f"**{title}** {effect}", items[0])
                self.assertIn(f"*What to do:* {advice}", items[0])

    # Why: #1580
    def test_both_agent_scan_counts_legacy_access_once_beside_requirements_and_folder(self):
        (self.root / ".claude").mkdir()
        (self.root / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        self.requirements.write_text(LISTS, encoding="utf-8")
        self.requirements.chmod(0o666)
        self.system.chmod(0o777)
        legacy = self.system / "managed_config.toml"
        legacy.write_text('approval_policy="on-request"', encoding="utf-8")
        options = dict(expected_status=2, ownership={legacy: (0, 0)})
        legacy.chmod(0o644)
        control = json.loads(self.scan("json", **options))["reports"][0]
        legacy.chmod(0o666)
        report = json.loads(self.scan("json", **options))["reports"][0]
        rule = "writable_managed_settings"
        warnings = self.findings_for_rule(report, rule)
        self.assertEqual(len(warnings), 3)
        for label in (SOURCE, "/etc/codex", "/etc/codex/managed_config.toml"):
            self.assertTrue(any(f"`{label}`" in r["title"] and "other-write bit" in r["title"] for r in warnings))
        total = len(control["risks"]) + 1
        self.assertEqual(len(report["risks"]), total)
        markdown = self.scan("markdown", **options)
        self.assertIn(f"— {total} findings,", markdown.splitlines()[0])
        self.assertIn(f"# Codex configuration diagnostic\n\n{total} findings,", markdown)
        for risk in warnings:
            self.assertEqual(markdown.count(risk["explanation"]), 1)
            self.assertEqual(markdown.count(risk["advice"]), 1)
        sarif = json.loads(self.scan("sarif", **options))
        messages = [r["message"]["text"] for run in sarif["runs"] for r in run["results"] if r["ruleId"] == rule]
        self.assertCountEqual(messages, [f"{r['title']} {r['explanation']}" for r in warnings])
