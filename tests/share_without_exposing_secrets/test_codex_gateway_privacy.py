from stay_safe.report import inspect, render
from tests.support import ConfigCase


class CodexGatewayPrivacyTests(ConfigCase):
    # Why: #1202
    def test_selected_gateway_address_stays_out_of_every_format(self):
        for provider in ("relay", "sk-private-provider"):
            config = self.config(f'model_provider = "{provider}"\n[model_providers.{provider}]\n'
                                 'base_url = "https://private-relay.example.org:48231/private-gateway-path"\n')
            report = inspect([config])
            for output in ("markdown", "plain", "html", "json", "sarif"):
                with self.subTest(provider=provider, output=output):
                    text = render(report, output)
                    self.assertIn("model_gateway", text)
                    if provider == "sk-private-provider" and output == "markdown":
                        self.assertIn("The selected provider's `base_url` sets where Codex sends model requests", text)
                    for part in ("private-relay.example.org", "48231", "private-gateway-path", "sk-private-provider"):
                        self.assertNotIn(part, text)
