import json

from tests.codex_requirements import LISTS, NETWORK_DOCS, NETWORK_FIELDS, SOURCE, RequirementsCase
from tests.support import section


class NetworkRequirementsTests(RequirementsCase):
    # Why: #1099
    def test_configured_switches_and_domain_counts_for_supported_command_traffic(self):
        cases = (
            ("network_proxy", {"enabled": True, "managed_allowed_domains_only": False},
             'domains = {"*.one.invalid"="allow", "two.invalid"="deny", "**.three.invalid"="allow"}', 2, 1),
            ("experimental_network", {"enabled": False, "allow_upstream_proxy": True, "transparent_tcp": False,
                                      "dangerously_allow_non_loopback_proxy": False, "allow_local_binding": True,
                                      "dangerously_allow_all_unix_sockets": False},
             'allowed_domains = ["one.invalid"]\ndenied_domains = ["two.invalid", "three.invalid"]', 1, 2),
            ("network_proxy", {"enabled": False}, "", 0, 0),
            ("experimental_network", {}, 'denied_domains = ["one.invalid"]', 0, 1),
        )
        for table, switches, rules, allow, deny in cases:
            with self.subTest(table=table, sources=(NETWORK_DOCS, NETWORK_FIELDS)):
                fields = [f"{key}={str(value).lower()}" for key, value in switches.items()]
                self.requirements.write_text(LISTS + f"[{table}]\n" + "\n".join([*fields, rules]), encoding="utf-8")
                report = json.loads(self.scan("json"))
                markdown = self.scan("markdown")
                scope = "supported command traffic"
                self.assertEqual(report["system_requirements"][table], {
                    "source": SOURCE, "scope": scope, "configured_switches": switches,
                    "configured_domains": {"allow": allow, "deny": deny},
                })
                setup = section(markdown, "Your setup").split("### System requirements\n")[1].split("\n### ")[0]
                line, = [line for line in setup.splitlines() if table in line]
                for part in (SOURCE, "configured", scope, f"{allow} allow", f"{deny} deny", *fields):
                    self.assertIn(part, line)
                for text in (markdown, " ".join(report["scope"])):
                    self.assertIn("Higher requirements can change", text)
