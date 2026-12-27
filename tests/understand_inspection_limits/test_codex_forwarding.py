import json

from stay_safe.report import inspect, render
from tests.support import ConfigCase, ReportRuns, agent_home, closing_line, run_home, section


PROVIDER = ('approval_policy = "on-request"\nsandbox_mode = "read-only"\nmodel_provider = "demo"\n'
            '[model_providers.demo]\nname = "Demo"\nbase_url = "https://private-route.invalid/v1"\n')
AUTH = 'requires_openai_auth = true\n'
OAUTH = ('[model_providers.demo.gateway_oauth]\nauthorization_url = "https://private-route.invalid/auth"\n'
         'token_url = "https://private-route.invalid/token"\nclient_id = "private-client"\n')
HEADER = 'kind = "header", name = "Private-Forward"'
FORWARD = 'openai_delivery = { ' + HEADER + ' }\n'
OTHER = 'delivery = {kind = "header", name = "Private-Gateway"}\n'
KEY = "gateway_oauth.openai_delivery"


class CodexForwardingTests(ConfigCase, ReportRuns):
    # Why: #1647
    def test_forwarding_is_a_private_gap_in_each_view_with_or_without_a_delivery_conflict(self):
        for delivery in ("", OTHER):
            config = self.config(PROVIDER + AUTH + OAUTH + FORWARD + delivery)
            report = inspect([config])
            self.assertIn("model_gateway", [risk["rule"] for risk in report["risks"]])
            for fmt in ("markdown", "plain", "html", "json", "sarif"):
                with self.subTest(delivery=delivery, fmt=fmt):
                    text = render(report, fmt)
                    self.assertNotIn("private-", text.lower())
                    if fmt == "json":
                        view = "\n".join(json.loads(text)["inspection_gaps"])
                    elif fmt == "sarif":
                        invocation, = json.loads(text)["runs"][0]["invocations"]
                        self.assertFalse(invocation["executionSuccessful"])
                        view = "\n".join(item["message"]["text"] for item in invocation["toolExecutionNotifications"])
                    else:
                        view = section(text, "Not checked") if fmt == "markdown" else text
                        self.assertIn("Not checked", view)
                        self.assertIn("Check", view)
                    self.assertIn(KEY, view)
                    self.assertIn("model_providers.demo", view)
                    self.assertIn("requests", view)
                    self.assertIn("OpenAI credential", view)
                    self.assertIn("separate header", view)
                    for condition in ("requires_openai_auth = true", "Authorization", "Bearer"):
                        self.assertEqual(condition in view, bool(delivery))

    # Why: #1647
    def test_same_file_prerequisites_for_oauth_and_export_even_on_unselected_providers(self):
        for source in (OAUTH, '[model_providers.demo.gateway_oauth]\ncredential_export.command = "private-export"\n'):
            for auth, delivery, conflict in (
                (AUTH, "", False),
                (AUTH, 'delivery = {kind="header", name="AUTHORIZATION", scheme="bearer"}\n', False),
                (AUTH, 'delivery = {kind="header", name="Authorization"}\n', False),
                ("", "", True),
                ("requires_openai_auth = false\n", "", True),
                (AUTH, OTHER, True),
                (AUTH, 'delivery = {kind="cookie", name="private-cookie"}\n', True),
                (AUTH, 'delivery = {kind="cookie", name="Authorization"}\n', True),
                (AUTH, 'delivery = {kind="header", name="Authorization", scheme="Basic"}\n', True),
            ):
                with self.subTest(source=source, auth=auth, delivery=delivery):
                    config = self.config('[model_providers.demo]\n' + auth + source + FORWARD + delivery)
                    gaps = inspect([config])["inspection_gaps"]
                    routes = [gap for gap in gaps if KEY in gap]
                    self.assertEqual(len(routes), 1, gaps)
                    route, = routes
                    self.assertEqual("requires_openai_auth = true" in route, conflict)
                    self.assertEqual("Authorization" in route and "Bearer" in route, conflict)
                    self.assertEqual(any("credential_export" in gap for gap in gaps), "credential_export" in source)
                    self.assertNotIn("private-", str(gaps).lower())

    # Why: #1647
    def test_selected_project_and_profile_keep_dotted_and_subtable_routes_separate(self):
        project = self.root / ".codex"
        project.mkdir()
        first = self.config(PROVIDER + AUTH + 'gateway_oauth.openai_delivery.kind = "header"\n'
                            'gateway_oauth.openai_delivery.name = "Private-Forward"\n', ".codex/config.toml")
        second = self.config(PROVIDER + OAUTH + '[model_providers.demo.gateway_oauth.openai_delivery]\n'
                             'kind = "header"\nname = "Private-Forward"\n', "work.config.toml")
        run = self.run_cli("--config", str(first), f"--config={second}", "--format", "json")
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stderr, closing_line(run.stdout))
        gaps = json.loads(run.stdout)["inspection_gaps"]
        self.assertEqual([(gap.split(":")[0], "requires_openai_auth" in gap) for gap in gaps if KEY in gap],
                         [("config-1", False), ("config-2", True)])

    # Why: #1647
    def test_discovery_puts_one_route_in_the_combined_codex_gaps(self):
        home = agent_home(self.root, codex=PROVIDER + AUTH + OAUTH + FORWARD, claude="{}")
        run = run_home(home, "--format", "markdown")
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stderr, closing_line(run.stdout))
        codex, claude = run.stdout.split("# Claude Code configuration diagnostic")
        self.assertIn(KEY, section(codex, "Not checked"))
        self.assertEqual(codex.count(KEY), 1)
        self.assertNotIn(KEY, claude)

    # Why: #1647
    def test_private_provider_uses_a_position_and_gateway_delivery_alone_keeps_only_the_endpoint(self):
        config = self.config(PROVIDER + AUTH + OAUTH + OTHER)
        control = inspect([config])
        self.assertEqual(control["inspection_gaps"], [])
        self.assertIn("model_gateway", [risk["rule"] for risk in control["risks"]])
        private = self.config((PROVIDER + AUTH + OAUTH + FORWARD).replace("demo", "sk-private-provider"))
        text = section(render(inspect([private])), "Not checked")
        self.assertIn(KEY, text)
        self.assertIn("table 1 (name withheld)", text)
        self.assertNotIn("sk-private-provider", text.lower())
