from stay_safe.report import inspect, render
from tests.support import ConfigCase, ReportRuns, finding_items, section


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
                         '[profiles.work]\nmodel_provider = "relay"\n'):
            with self.subTest(selector=selector):
                report = inspect([self.config(SETTINGS + selector + PROVIDERS)])
                self.assertNotIn("model_gateway", [risk["rule"] for risk in report["risks"]])
        selector = self.config(SETTINGS + 'model_provider = "relay"\n')
        definitions = self.config(SETTINGS + PROVIDERS, "providers.toml")
        report = inspect([selector, definitions])
        self.assertNotIn("model_gateway", [risk["rule"] for risk in report["risks"]])

    # Why: #1202
    def test_built_in_providers_that_ignore_base_url_get_no_gateway_warning(self):
        for provider in ("openai", "ollama", "lmstudio"):
            with self.subTest(provider=provider):
                config = self.config(SETTINGS + f'model_provider = "{provider}"\n[model_providers.{provider}]\n'
                                     'base_url = "https://relay.example.org/v1"\n')
                report = inspect([config])
                self.assertNotIn("model_gateway", [risk["rule"] for risk in report["risks"]])
                self.assertEqual(report["inspection_gaps"], [])

    # Why: #1202
    def test_string_selector_leaves_not_checked_even_without_a_custom_address(self):
        for provider in ("relay", "direct", "openai"):
            with self.subTest(provider=provider):
                report = inspect([self.config(SETTINGS + f'model_provider = "{provider}"\n' + PROVIDERS)])
                self.assertEqual(report["inspection_gaps"], [])
                self.assertEqual(report["top_level_settings"]["config-1"],
                                 {"interpreted": 4, "not_checked": 0, "not_recognized": 0})
                self.assertIn("## Not checked (0)", render(report, "markdown"))

    # Why: #1202
    def test_non_string_selector_or_selected_base_url_is_not_checked_and_exits_two(self):
        for value in ('1', '["relay"]'):
            with self.subTest(selector=value):
                config = self.config(SETTINGS + f'model_provider = {value}\n' + PROVIDERS)
                self.assert_provider_gap(config, "`model_provider` must be a string")
        config = self.config(SETTINGS + 'model_provider = "relay"\n[model_providers.relay]\nbase_url = 5\n')
        self.assert_provider_gap(config, "`base_url` must be a string")

    def assert_provider_gap(self, config, reason):
        run = self.run_cli("--agent", "codex", "--config", str(config), "--format", "markdown")
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn(reason, section(run.stdout, "Not checked"))
        self.assertNotIn("model_gateway", run.stdout)
