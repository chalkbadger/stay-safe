import json

from stay_safe.report import render
from tests.support import ConfigCase, closing_line, ROOT, run_checkout, section


class AppsServerLaunchTests(ConfigCase):
    # Why: #322
    def test_reserved_command_has_a_gap_only_for_launches_outside_a_session(self):
        base = 'approval_policy="on-request"\nsandbox_mode="workspace-write"\nshell_environment_policy.inherit="none"\n'
        for server in ("codex_apps", "helper"):
            path = self.config(base + f'[mcp_servers.{server}]\ncommand="private-run"\n')
            run = run_checkout(ROOT, "--config", str(path), "--format", "json", cwd=self.root)
            report = json.loads(run.stdout)
            risks = {(r["rule"], r["entry"]) for r in report["risks"]}
            if server == "helper":
                self.assertEqual((run.returncode, run.stderr, report["inspection_gaps"]), (0, "", []))
                self.assertEqual(risks, {("configured_program", "config-1:mcp_servers.helper"),
                                         ("self_described_tools", "config-1:mcp_servers.helper"),
                                         ("codex_ai_approval_reviewer", "config-1:approvals_reviewer"),
                                         ("legacy_sandbox_credential_reads", "config-1:sandbox_mode"),
                                         ("workspace_write_without_prompts", "config-1:sandbox_mode")})
                continue
            self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
            self.assertEqual(risks, {("codex_ai_approval_reviewer", "config-1:approvals_reviewer"),
                                         ("legacy_sandbox_credential_reads", "config-1:sandbox_mode"),
                                     ("workspace_write_without_prompts", "config-1:sandbox_mode")})
            gap, = report["inspection_gaps"]
            self.assertIn("mcp_servers.codex_apps", gap)
            self.assertIn("Stay-safe did not check whether it can start outside a session.", gap)
            setup = section(render(report), "Your setup")
            self.assertIn("stdio", setup)
            self.assertIn("session", setup)
            self.assertIn("app tool approval comes from `[apps]`", setup)
            self.assertNotIn("starts a program on your computer", setup)
            self.assertIn("Stay-safe did not check whether other Codex operations can start it.",
                          section(render(report), "Not checked"))

    # Why: #322
    def test_reserved_http_header_helper_is_named_for_review_without_disclosing_it(self):
        path = self.config('approval_policy="on-request"\nsandbox_mode="workspace-write"\n'
                           '[mcp_servers.codex_apps]\nurl="https://example.invalid"\n'
                           'http_headers_helper="private-helper"\n')
        run = run_checkout(ROOT, "--config", str(path), "--format", "markdown", cwd=self.root)
        self.assertEqual(run.returncode, 2)
        self.assertIn("configured HTTP header helper withheld", section(run.stdout, "Your setup"))
        gap = section(run.stdout, "Not checked")
        self.assertIn("checking MCP server status without an active session", gap)
        self.assertIn("`http_headers_helper` under `[mcp_servers.codex_apps]`", gap)
        self.assertNotIn("private-helper", run.stdout)
