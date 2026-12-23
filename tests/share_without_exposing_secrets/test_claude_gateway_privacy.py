import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase


class GatewayPrivacyTests(ConfigCase):
    # Why: #998
    def test_public_and_loopback_gateway_addresses_stay_out_of_every_format(self):
        for host in ("relay.example.org", "127.0.0.1"):
            with self.subTest(host=host):
                url = f"https://{host}:8443/private-gateway-path"
                settings = self.config(json.dumps({"env": {"ANTHROPIC_BASE_URL": url}}), "settings.json")
                report = inspect([settings])
                self.assertTrue(any(risk["rule"] == "model_gateway" for risk in report["risks"]),
                                "Gateway finding is missing")
                for output in ("markdown", "plain", "html", "json", "sarif"):
                    with self.subTest(output=output):
                        text = render(report, output)
                        for part in (host, "8443", "private-gateway-path"):
                            self.assertNotIn(part, text)
