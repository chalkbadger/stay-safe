from stay_safe.report import inspect, render
from tests.support import ConfigCase, ReportRuns, finding_items


PROVIDERS = ('[model_providers.relay]\nbase_url = "https://relay.example.org/v1"\n'
             '[model_providers.spare]\nbase_url = "https://spare.example.org/v1"\n'
             '[model_providers.direct]\nname = "Direct"\n')
SETTINGS = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n'


class CodexModelGatewayTests(ConfigCase, ReportRuns):
    # Why: #1202
    def test_only_the_selected_gateway_gets_a_warning_naming_its_setting_and_incident(self):
        config = self.config(SETTINGS + 'model_provider = "relay"\n' + PROVIDERS)
        run = self.run_cli("--agent", "codex", "--config", str(config), "--format", "markdown")
        findings = [item for item in finding_items(run.stdout) if "Rule `model_gateway`" in item]
        self.assertEqual(len(findings), 1)
        self.assertIn("`model_providers.relay.base_url` sets where Codex sends model requests", findings[0])
        self.assertIn("it can rewrite the model's replies, including the commands Codex runs", findings[0])
        self.assertIn("supply-73c6ca", findings[0])
        self.assertEqual((run.returncode, run.stderr), (0, ""))

    # Why: #1202
    def test_provider_definitions_warn_only_for_an_explicit_local_selection_with_a_base_url(self):
        for selector in ('', 'model_provider = "openai"\n', 'model_provider = "direct"\n',
                         'model_provider = ["relay"]\n', '[profiles.work]\nmodel_provider = "relay"\n'):
            with self.subTest(selector=selector):
                report = inspect([self.config(SETTINGS + selector + PROVIDERS)])
                self.assertNotIn("model_gateway", [risk["rule"] for risk in report["risks"]])
        selector = self.config(SETTINGS + 'model_provider = "relay"\n')
        definitions = self.config(SETTINGS + PROVIDERS, "providers.toml")
        report = inspect([selector, definitions])
        self.assertNotIn("model_gateway", [risk["rule"] for risk in report["risks"]])

    # Why: #1202
    def test_string_selector_leaves_not_checked_even_without_a_custom_address(self):
        for provider in ("relay", "direct", "openai"):
            with self.subTest(provider=provider):
                report = inspect([self.config(SETTINGS + f'model_provider = "{provider}"\n' + PROVIDERS)])
                self.assertEqual(report["inspection_gaps"], [])
                self.assertEqual(report["top_level_settings"]["config-1"],
                                 {"interpreted": 4, "not_checked": 0, "not_recognized": 0})
                self.assertIn("## Not checked (0)", render(report, "markdown"))
