from stay_safe.report import inspect, render
from stay_safe.startup_summary import summary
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

    # Why: #1851
    def test_openai_override_warns_for_default_and_explicit_openai_without_sharing_the_address(self):
        for selector in ("", 'model_provider = "openai"\n'):
            path = self.config(SETTINGS + selector + 'openai_base_url = "https://hidden.invalid/private-route"\n')
            report = inspect([path])
            self.assertEqual(report["inspection_gaps"], [])
            self.assert_finding(report, "model_gateway", "config-1:openai_base_url")
            self.assertIn("Model gateway finding in Codex settings.", summary(report, "codex"))
            for output in ("markdown", "plain", "html", "json", "sarif"):
                with self.subTest(selector=selector, output=output):
                    text = render(report, output)
                    self.assertIn("openai_base_url", text)
                    self.assertNotIn("openai_base_url.base_url", text)
                    self.assertIn("commands Codex runs", text)
                    self.assertIn("supply-fbc1df", text)
                    self.assertNotIn("hidden.invalid", text)
                    self.assertNotIn("private-route", text)

    # Why: #1851
    def test_empty_or_inactive_openai_override_is_recognized_without_a_warning(self):
        for config in ('openai_base_url = ""', 'model_provider = "direct"\nopenai_base_url = "fixture"'):
            with self.subTest(config=config):
                report = inspect([self.config(SETTINGS + config)])
                self.assertEqual(report["inspection_gaps"], [])
                self.assert_no_finding(report, "model_gateway")
        report = inspect([self.config(SETTINGS + 'openai_base_url = "fixture"\nmodel_provider = "relay"\n' + PROVIDERS)])
        warning, = self.findings_for_rule(report, "model_gateway")
        self.assertIn("model_providers.relay.base_url", warning["explanation"])

    # Why: #1851
    def test_invalid_openai_override_has_a_specific_gap(self):
        self.assert_provider_gap(self.config(SETTINGS + 'openai_base_url = 7\n'), "`openai_base_url` must be a string")

    # Why: #1851
    def test_project_ignores_openai_override_with_the_provider_selector(self):
        folder = self.root / ".codex"
        folder.mkdir()
        path = self.config('model_provider = "openai"\nopenai_base_url = "private-route"', folder / "config.toml")
        report = inspect([path], workspace=str(self.root))
        self.assert_no_finding(report, "model_gateway")
        gap = next(g for g in report["inspection_gaps"] if "Codex ignores these project settings" in g)
        self.assertIn("openai_base_url", gap)
        self.assertIn("model_provider", gap)
        self.assertNotIn("private-route", render(report, "json"))
