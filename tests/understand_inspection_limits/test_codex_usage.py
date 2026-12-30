import json

from stay_safe.report import inspect, render
from tests.support import ConfigCase, ReportRuns, agent_home, closing_line, run_home, section


SELECT = 'model_provider = "demo"\n'
TABLE = '[model_providers.demo]\nname = "Demo"\n'
BASE = 'base_url = "https://private-model.invalid/v1"\n'
USAGE = 'usage_url = "https://private-usage.invalid/usage"\n'
OAUTH = '''requires_openai_auth = true
[model_providers.demo.gateway_oauth]
authorization_url = "https://private-route.invalid/auth"
token_url = "https://private-route.invalid/token"
client_id = "private-client"
openai_delivery = { kind = "header", name = "Example-Auth" }
'''


class CodexUsageTests(ConfigCase, ReportRuns):
    # Why: #1646
    def test_usage_review_and_request_limits_are_private_in_each_format_even_for_wrong_types(self):
        for setting in (USAGE, 'usage_url = ["private-value"]\n'):
            report = inspect([self.config(SELECT + TABLE + BASE + setting + OAUTH)])
            self.assertEqual(len(self.findings_for_rule(report, "model_gateway")), 1)
            for fmt in ("markdown", "plain", "json", "sarif"):
                with self.subTest(setting=setting, fmt=fmt):
                    text = render(report, fmt)
                    self.assertNotIn("private-", text.lower())
                    if fmt == "json":
                        lines = json.loads(text)["inspection_gaps"]
                    elif fmt == "sarif":
                        invocation, = json.loads(text)["runs"][0]["invocations"]
                        self.assertFalse(invocation["executionSuccessful"])
                        lines = [item["message"]["text"] for item in invocation["toolExecutionNotifications"]]
                    else:
                        view = section(text, "Not checked") if fmt == "markdown" else text
                        self.assertIn("Compare the address in this file with the usage endpoint you expect", view)
                        lines = view.splitlines()
                    matches = [line for line in lines if "usage_url" in line]
                    self.assertEqual(len(matches), 1)
                    gap = matches[0]
                    for phrase in ("model_providers.demo", "usage requests", "whether your session sends",
                                   "what credentials it uses"):
                        self.assertIn(phrase, gap)

    # Why: #1646
    def test_only_local_custom_selection_counts_and_usage_alone_adds_no_model_finding(self):
        for config in (SELECT + TABLE + BASE, TABLE + USAGE, 'model_provider = "other"\n' + TABLE + USAGE,
                       '[profiles.demo]\nmodel_provider = "demo"\n' + TABLE + USAGE,
                       *((SELECT + TABLE + USAGE).replace("demo", key) for key in
                         ("openai", "ollama", "lmstudio", "amazon-bedrock", "amazon-bedrock-runtime", "gcp"))):
            with self.subTest(config=config):
                self.assertNotIn("usage_url", str(inspect([self.config(config)])["inspection_gaps"]))
        report = inspect([self.config(SELECT + TABLE + USAGE)])
        self.assertFalse(self.findings_for_rule(report, "model_gateway"))
        self.assertIn("usage_url", str(report["inspection_gaps"]))

    # Why: #1646
    def test_selected_snapshots_keep_private_positions_and_do_not_share_selection(self):
        (self.root / ".codex").mkdir()
        first = self.config(SELECT + "model_providers.demo." + USAGE, ".codex/config.toml")
        second = self.config(TABLE + USAGE, "other.toml")
        profile = self.config((SELECT + TABLE + USAGE).replace("demo", "sk-private-provider"), "work.config.toml")
        user = self.config(SELECT + "model_providers.demo." + USAGE, "user.toml")
        run = self.run_cli("--workspace", str(self.root), "--config", str(first), f"--config={second}",
                           f"--config={profile}", "--config", str(user), "--format", "json")
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stderr, closing_line(run.stdout))
        self.assertNotIn("private-", run.stdout.lower())
        gaps = [gap for gap in json.loads(run.stdout)["inspection_gaps"] if "usage_url" in gap]
        self.assertIn("config-1: Codex ignores these project settings: model_provider and model_providers.",
                      json.loads(run.stdout)["inspection_gaps"])
        self.assertEqual([gap.split(":")[0] for gap in gaps], ["config-3", "config-4"])
        self.assertIn("table 1 (name withheld)", gaps[0])
        self.assertIn("model_providers.demo", gaps[1])

    # Why: #1646
    def test_combined_discovery_counts_home_usage_only_under_codex(self):
        home = agent_home(self.root, codex=SELECT + TABLE + USAGE, claude="{}")
        run = run_home(home, "--format", "markdown")
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stderr, closing_line(run.stdout))
        codex, claude = run.stdout.split("# Claude Code configuration diagnostic")
        self.assertEqual(section(codex, "Not checked").count("usage_url"), 1)
        self.assertNotIn("usage_url", claude)
        reports = json.loads(run_home(home, "--format", "json").stdout)["reports"]
        self.assertEqual([sum("usage_url" in gap for gap in r["inspection_gaps"]) for r in reports], [1, 0])
        count = len(reports[0]["inspection_gaps"])
        self.assertIn(f"{count} things not checked", codex)
        self.assertIn(f"## Not checked ({count})", codex)

    # Why: #1646
    def test_builtin_auth_names_exclude_only_usage_for_a_custom_id(self):
        for name, expected in (
            ('"OpenAI"', 0), ('"Amazon Bedrock"', 0), ('"Amazon Bedrock Runtime"', 0),
            ('"Google Cloud Vertex AI"', 0), ('"Demo"', 1), ('"openai"', 1),
            ('["OpenAI"]', 1), ('{ value = "OpenAI" }', 1),
        ):
            with self.subTest(name=name):
                config = SELECT + TABLE.replace('"Demo"', name) + BASE + USAGE + OAUTH
                report = inspect([self.config(config)])
                self.assertEqual(len(self.findings_for_rule(report, "model_gateway")), 1)
                self.assertEqual(sum("usage_url" in gap for gap in report["inspection_gaps"]), expected)
