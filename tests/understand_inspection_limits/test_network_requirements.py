import json

from tests.codex_requirements import APPROVAL, LISTS, NETWORK_DOCS, NETWORK_FIELDS, SOURCE, RequirementsCase
from tests.support import section


class NetworkLimitsTests(RequirementsCase):
    # Why: #1099
    def test_unchecked_network_entries_keep_approval_choices_until_rescan_clears_gap(self):
        cases = (
            'network_proxy = false', 'experimental_network.enabled = 1',
            'network_proxy.domains = ["one.invalid"]', 'network_proxy.domains."" = "deny"',
            'network_proxy.domains."one.invalid" = "other"', 'experimental_network.allowed_domains = "one.invalid"',
            'network_proxy.denied_domains = ["one.invalid", false]', 'network_proxy.allowed_domains = [" "]',
            'network_proxy.domains = {}\nnetwork_proxy.allowed_domains = []',
            'experimental_network.domains = {}\nexperimental_network.denied_domains = []',
            'network_proxy.enabled = true\nexperimental_network.enabled = false',
        )
        for entry in cases:
            with self.subTest(entry=entry, sources=(NETWORK_DOCS, NETWORK_FIELDS)):
                self.requirements.write_text(LISTS + entry, encoding="utf-8")
                report = json.loads(self.scan("json", expected_status=2))
                markdown = self.scan("markdown", expected_status=2)
                gap, = report["inspection_gaps"]
                for text in (gap, section(markdown, "Not checked")):
                    self.assertIn(SOURCE, text)
                    self.assertIn("network", text)
                requirements = report["system_requirements"]
                self.assertEqual(requirements[APPROVAL]["configured_allowed"], ["on-request"])
                self.assertIn(f"`{APPROVAL}`, configured in `{SOURCE}`: `on-request`", markdown)
                self.assertFalse({"network_proxy", "experimental_network"} & requirements.keys())
                self.assertNotIn("supported command traffic", markdown)
        self.requirements.write_text(LISTS + "network_proxy.enabled = true", encoding="utf-8")
        self.assertEqual(json.loads(self.scan("json"))["inspection_gaps"], [])
        self.assertIn("## Not checked (0)", self.scan("markdown"))

    # Why: #1099
    def test_unsupported_network_entry_keeps_supported_switch_and_other_file_gap(self):
        self.requirements.write_text(LISTS + 'unknown = true\n[network_proxy]\nenabled = false\nhttp_port = 8181',
                                     encoding="utf-8")
        report = json.loads(self.scan("json", expected_status=2))
        markdown = self.scan("markdown", expected_status=2)
        self.assertIn("network_proxy", report["system_requirements"])
        self.assertEqual(report["system_requirements"]["network_proxy"]["configured_switches"], {"enabled": False})
        self.assertIn("enabled=false", markdown)
        for text in (report["inspection_gaps"][0], section(markdown, "Not checked")):
            self.assertIn("network", text)
            self.assertIn("holds other settings", text)

    # Why: #1099
    def test_unknown_boolean_keeps_network_gap_and_stays_out_of_switches(self):
        self.requirements.write_text(LISTS + "[network_proxy]\nenabled = true\nunknown_switch = true", encoding="utf-8")
        report = json.loads(self.scan("json", expected_status=2))
        markdown = self.scan("markdown", expected_status=2)
        self.assertEqual(report["system_requirements"]["network_proxy"]["configured_switches"], {"enabled": True})
        self.assertIn("enabled=true", markdown)
        self.assertNotIn("unknown_switch", markdown)
        for text in (report["inspection_gaps"][0], section(markdown, "Not checked")):
            self.assertIn("network_proxy", text)
