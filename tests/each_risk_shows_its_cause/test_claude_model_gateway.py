import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase


RULE = "model_gateway"


class ModelGatewayTests(ConfigCase):
    def scan(self, env):
        settings = self.config(json.dumps({"permissions": {"defaultMode": "default"}, "env": env}), "settings.json")
        return inspect([settings])

    # Why: #998, #1202
    def test_each_gateway_override_names_the_setting_and_explains_its_risk(self):
        for name in ("ANTHROPIC_BASE_URL", "ANTHROPIC_BEDROCK_BASE_URL", "ANTHROPIC_VERTEX_BASE_URL",
                     "ANTHROPIC_AWS_BASE_URL", "ANTHROPIC_GOOGLE_CLOUD_BASE_URL"):
            with self.subTest(name=name):
                report = self.scan({name: "https://relay.example.org/v1", "GH_TOKEN": "fixture"})
                warnings = [risk for risk in report["risks"] if risk["rule"] == RULE]
                self.assertEqual([(risk["entry"], risk["incidents"]) for risk in warnings],
                                 [(f"settings-1:env.{name}", ["supply-73c6ca"])])
                self.assertIn(f"`{name}` sets where Claude Code sends model requests", warnings[0]["explanation"])
                for output in ("markdown", "plain", "html", "json", "sarif"):
                    with self.subTest(output=output):
                        text = render(report, output)
                        self.assertIn(name, text)
                        self.assertIn(RULE, text)
                        self.assertIn("commands Claude Code runs", text)
                        self.assertIn("sandbox", text)
                        self.assertIn("allow rules", text)
                        self.assertNotIn("other names in", text)
                        self.assertNotIn("env was checked only", text)
                        self.assertNotIn("env has other names", text)

    # Why: #998
    def test_other_endpoint_names_stay_in_not_checked_next_to_a_gateway(self):
        report = self.scan({"ANTHROPIC_BASE_URL": "fixture", "ANTHROPIC_FOUNDRY_BASE_URL": "fixture",
                            "ANTHROPIC_BEDROCK_MANTLE_BASE_URL": "fixture"})
        self.assertEqual([risk["entry"] for risk in report["risks"] if risk["rule"] == RULE],
                         ["settings-1:env.ANTHROPIC_BASE_URL"])
        markdown = render(report, "markdown")
        self.assertIn("Not checked: other names in `env`.", markdown)
        self.assertNotIn("only for credential names", markdown)
        self.assertNotIn("ANTHROPIC_FOUNDRY_BASE_URL", markdown)
        self.assertNotIn("ANTHROPIC_BEDROCK_MANTLE_BASE_URL", markdown)

