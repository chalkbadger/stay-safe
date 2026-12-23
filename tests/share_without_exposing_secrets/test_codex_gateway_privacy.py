from stay_safe.report import inspect, render
from tests.support import ConfigCase


class CodexGatewayPrivacyTests(ConfigCase):
    # Why: #1202
    def test_selected_gateway_address_stays_out_of_every_format(self):
        config = self.config('model_provider = "relay"\n[model_providers.relay]\n'
                             'base_url = "https://private-relay.example.org:48231/private-gateway-path"\n')
        report = inspect([config])
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output)
                self.assertIn("model_gateway", text)
                for part in ("private-relay.example.org", "48231", "private-gateway-path"):
                    self.assertNotIn(part, text)
