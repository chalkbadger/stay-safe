import json
from unittest.mock import patch

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase


class GatewayPrivacyTests(ConfigCase):
    # Why: #998, #1472
    def test_public_and_loopback_gateway_addresses_stay_out_of_every_format(self):
        revision = "3c9f35d61fa8a5b28443dad3d726d08352a53a9d"
        revision_link = f"https://github.com/chalkbadger/stay-safe/blob/{revision}/"
        digests = {
            "tool_revision": "sha256:" + "a" * 30 + "8443" + "b" * 30,
            "rules_revision": "sha256:" + "c" * 30 + "8443" + "d" * 30,
        }
        for host in ("relay.example.org", "127.0.0.1"):
            with self.subTest(host=host):
                url = f"https://{host}:8443/private-gateway-path"
                settings = self.config(json.dumps({"env": {"ANTHROPIC_BASE_URL": url}}), "settings.json")
                with patch("stay_safe.provenance.source_revision", return_value=(revision, "checkout commit")):
                    report = inspect([settings])
                report["provenance"].update(digests)
                self.assertTrue(any(risk["rule"] == "model_gateway" for risk in report["risks"]),
                                "Gateway finding is missing")
                for output in ("markdown", "plain", "html", "json", "sarif"):
                    with self.subTest(output=output):
                        text = render(report, output)
                        self.assertIn(revision_link, text)
                        if output == "json":
                            for digest in digests.values():
                                self.assertIn(digest, text)
                        for part in (host, "private-gateway-path"):
                            self.assertNotIn(part, text)
                        for value in (revision, *digests.values()):
                            text = text.replace(value, "<revision>")
                        self.assertNotIn("8443", text)
