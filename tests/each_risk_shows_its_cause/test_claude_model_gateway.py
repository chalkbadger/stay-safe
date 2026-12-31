import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from stay_safe.startup_summary import summary
from tests.support import ConfigCase, agent_home, run_home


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
                                 [(f"settings-1:env.{name}", ["supply-73c6ca", "supply-fbc1df"])])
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


    # Why: #1850
    def test_project_proxy_with_added_ca_or_disabled_checks_names_both_settings(self):
        for proxy in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY"):
            for cert, value in (("NODE_EXTRA_CA_CERTS", "/private-cert"), ("NODE_TLS_REJECT_UNAUTHORIZED", "0")):
                with self.subTest(proxy=proxy, cert=cert):
                    env = {proxy: "http://hidden.invalid", cert: value}
                    path = self.config(json.dumps({"env": env}), "settings.json")
                    report = inspect([path], discovered=True, scopes=["project"])
                    warning = self.assert_finding(report, RULE, f"settings-1:env.{proxy}")
                    self.assertIn("Model gateway finding in Claude Code settings.", summary(report, "claude"))
                    self.assertIn(proxy, warning["explanation"])
                    self.assertIn(cert, warning["explanation"])
                    self.assertIn("could", warning["explanation"])
                    self.assertIn("commands Claude Code runs", warning["explanation"])
                    self.assertEqual(report["inspection_gaps"], [])

    # Why: #1850
    def test_discovery_shares_one_gateway_explanation_and_withholds_values_in_mixed_project(self):
        home = agent_home(self.root)
        folder = self.root / ".claude"
        folder.mkdir()
        names = ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY")
        env = {key: "http://hidden.invalid/private-route" for key in reversed(names)}
        env.update(NODE_EXTRA_CA_CERTS="/private-cert", NODE_TLS_REJECT_UNAUTHORIZED="0",
                   ANTHROPIC_BASE_URL="https://private-api.invalid", ANTHROPIC_VERTEX_BASE_URL="private-vertex")
        shared = self.config(json.dumps({"env": env}), folder / "settings.json")
        self.config(json.dumps({"env": env}), folder / "settings.local.json")
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                if output in ("plain", "html"):
                    text = render(inspect([shared], scopes=["project"], discovered=True), output)
                else:
                    run = run_home(home, "--agent", "claude", "--format", output, cwd=self.root)
                    text = run.stdout
                    self.assertIn("settings.local.json", text)
                self.assertIn("settings-1", text)
                for key in env:
                    self.assertIn(key, text)
                for hidden in ("hidden.invalid", "private-route", "private-cert", "private-api", "private-vertex"):
                    self.assertNotIn(hidden, text)
                self.assertEqual(text.count("commands Claude Code runs"), 1)
                self.assertIn("could intercept model requests", text)
                self.assertNotIn("what else they ask Claude to do", text)
                self.assertNotIn("for the instructions listed above", text)
                if output in ("markdown", "plain", "html"):
                    self.assertIn("Route model requests through a project proxy", text)
                    self.assertIn("no evidence of operator abuse", text)
                if output != "sarif":
                    self.assertEqual(text.count("permissions.allow"), 1)
                if output == "json":
                    warning, = self.findings_for_rule(json.loads(text), RULE)
                    positions = [warning["explanation"].index(name) for name in names]
                    self.assertEqual(positions, sorted(positions))

    # Why: #1850
    def test_incomplete_pairs_and_other_scopes_keep_the_environment_gap(self):
        proxy = {"HTTPS_PROXY": "fixture"}
        ca = {"NODE_EXTRA_CA_CERTS": "/fixture"}
        off = {"NODE_TLS_REJECT_UNAUTHORIZED": "0"}
        for env in (proxy, ca, off, dict(proxy, NODE_TLS_REJECT_UNAUTHORIZED="1"),
                    dict(proxy, NODE_EXTRA_CA_CERTS=""), dict(ca, HTTPS_PROXY=""), dict(ca, ALL_PROXY="fixture")):
            with self.subTest(env=env):
                path = self.config(json.dumps({"env": env}), "settings.json")
                report = inspect([path], discovered=True, scopes=["project"])
                self.assert_no_finding(report, RULE)
                self.assertIn("env was checked only", str(report["inspection_gaps"]))
        for scope in ("managed", "user", None):
            with self.subTest(scope=scope):
                path = self.config(json.dumps({"env": {**proxy, **off}}), "settings.json")
                report = inspect([path], discovered=bool(scope), scopes=[scope])
                self.assert_no_finding(report, RULE)
                self.assertIn("env was checked only", str(report["inspection_gaps"]))
        project = self.config(json.dumps({"env": proxy}), "project.json")
        user = self.config(json.dumps({"env": off}), "user.json")
        self.assert_no_finding(inspect([project, user], discovered=True, scopes=["project", "user"]), RULE)

    # Why: #1850
    def test_addresses_keep_individual_findings_without_a_qualifying_project_proxy(self):
        endpoints = ("ANTHROPIC_BASE_URL", "ANTHROPIC_VERTEX_BASE_URL")
        for scope in (None, "project", "user", "managed"):
            for extra in ({}, {"HTTPS_PROXY": "http://proxy.invalid"}):
                with self.subTest(scope=scope, extra=extra):
                    env = {**dict.fromkeys(endpoints, "https://route.invalid"), **extra}
                    path = self.config(json.dumps({"env": env}), "settings.json")
                    report = inspect([path], discovered=bool(scope), scopes=[scope])
                    warnings = self.findings_for_rule(report, RULE)
                    self.assertCountEqual([risk["entry"] for risk in warnings],
                                          [f"settings-1:env.{name}" for name in endpoints])
                    for name in endpoints:
                        warning = self.assert_finding(report, RULE, f"settings-1:env.{name}")
                        self.assertIn(f"`{name}` sets where Claude Code sends model requests. "
                                      "When that address is a gateway or proxy, it can rewrite", warning["explanation"])
