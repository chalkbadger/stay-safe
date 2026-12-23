from stay_safe.claude_report import inspect as inspect_claude
from stay_safe.report import inspect, render
from tests.support import ConfigCase


class ModelGatewayAdviceTests(ConfigCase):
    # Why: #1202
    def test_claude_gateway_advice_accounts_for_the_bash_sandbox_being_off(self):
        settings = self.config('{"sandbox": {"enabled": false}, '
                               '"env": {"ANTHROPIC_BASE_URL": "https://relay.example.org/v1"}}', "settings.json")
        report = inspect_claude([settings])
        for output in ("markdown", "json"):
            with self.subTest(output=output):
                text = render(report, output)
                self.assertIn("When the Bash sandbox is on, it limits what those commands can access", text)
                self.assertNotIn("The Bash sandbox limits what those commands can access", text)
                self.assertIn("Turn on `sandbox.enabled`, or keep it on", text)
                self.assertNotIn("Keep `sandbox.enabled` on", text)

    # Why: #1202
    def test_codex_gateway_advice_says_how_to_limit_writes_and_ask_for_approval(self):
        for settings in ('', 'sandbox_mode = "danger-full-access"\napproval_policy = "never"\n',
                         'sandbox_mode = "read-only"\napproval_policy = "on-request"\n'):
            with self.subTest(settings=settings):
                config = self.config(settings + 'model_provider = "relay"\n[model_providers.relay]\n'
                                     'base_url = "https://relay.example.org/v1"\n')
                report = inspect([config])
                warnings = [risk for risk in report["risks"] if risk["rule"] == "model_gateway"]
                self.assertEqual(len(warnings), 1)
                self.assertIn('Use `sandbox_mode = "read-only"` to restrict writes', warnings[0]["advice"])
                self.assertIn('`approval_policy = "on-request"` to allow approval requests', warnings[0]["advice"])
                text = render(report, "markdown")
                self.assertIn(warnings[0]["explanation"], text.replace("**", ""))
                self.assertIn(warnings[0]["advice"], text)
