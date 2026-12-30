import json
import os
from unittest.mock import patch

from stay_safe.report import inspect, render
from tests.support import ConfigCase, ReportRuns, closing_line


SETTINGS = """notify = ["private-notifier"]
model_provider = "private-provider"
[model_providers.private-provider]
base_url = "https://private-endpoint.invalid"
auth.command = "private-helper"
[otel.headers_helper]
command = "private-telemetry"
"""
IGNORED = "Codex ignores these project settings"


class ProjectKeyTests(ConfigCase, ReportRuns):
    def setUp(self):
        super().setUp()
        self.project = self.root / "checkout"
        folder = self.project / ".codex"
        folder.mkdir(parents=True)
        self.path = self.config(SETTINGS, folder / "config.toml")
        self.user = self.root / ".codex"
        self.user.mkdir()
        home = patch.dict(os.environ, {"CODEX_HOME": str(self.user)})
        home.start()
        self.addCleanup(home.stop)

    # Why: #329
    def test_identified_project_names_ignored_keys_once_without_their_values_or_effects(self):
        report = inspect([self.path], workspace=str(self.project))
        for fmt in ("json", "markdown", "sarif", "plain", "html"):
            with self.subTest(fmt=fmt):
                output = render(report, fmt)
                self.assertEqual(output.count(IGNORED), 1)
                self.assertIn("notify, model_provider, model_providers and otel", output)
                for hidden in ("private-", "headers_helper", "command-backed authentication",
                               "configured_program", "model_gateway"):
                    self.assertNotIn(hidden, output)
        self.assertFalse([e for e in report["catalog"] if e["kind"] in ("automation", "model provider")])

    # Why: #329
    def test_only_the_project_snapshot_loses_its_program_and_gateway(self):
        user = self.config(SETTINGS, self.user / "config.toml")
        for args in (("--config", str(self.path), "--workspace", str(self.project)),
                     (f"--config={self.path}", f"--workspace={self.project}")):
            run = self.run_cli(*args, "--config", str(user), "--format", "json", env={"HOME": str(self.root)})
            self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
            report = json.loads(run.stdout)
            for rule in ("configured_program", "model_gateway"):
                self.assertEqual([r["entry"].split(":")[0] for r in self.findings_for_rule(report, rule)], ["config-2"])
            for phrase in ("headers_helper", "command-backed authentication"):
                self.assertEqual([g.split(":")[0] for g in report["inspection_gaps"] if phrase in g], ["config-2"])
        for path, workspace in ((self.path, None), (user, self.root)):
            report = inspect([path], workspace=workspace)
            self.assertNotIn(IGNORED, render(report))
            self.assertTrue(self.findings_for_rule(report, "model_gateway"))
            self.assertTrue(self.findings_for_rule(report, "configured_program"))

    # Why: #329
    def test_each_present_key_is_named_alone_and_the_project_mcp_entry_remains(self):
        for key in ("notify", "model_provider", "model_providers", "otel"):
            self.path.write_text(f'{key}=false\n[mcp_servers.demo]\ncommand="demo"\n', encoding="utf-8")
            report = inspect([self.path], workspace=self.project)
            self.assertEqual([g for g in report["inspection_gaps"] if IGNORED in g],
                             [f"config-1: {IGNORED}: {key}."])
            self.assertIn("mcp_servers.demo", [entry["name"] for entry in report["catalog"]])
