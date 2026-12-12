import json
import subprocess

from tests.support import ConfigCase, agent_home, run_home

SERVERS = '{"mcpServers":{"demo":{"command":"demo-server"}}}'


class McpJsonTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()
        self.project = self.root / "project"
        subprocess.run(["git", "init", "-q", str(self.project)], check=True)

    def test_default_run_lists_the_server_of_an_mcp_json_only_project(self):
        home = agent_home(self.root)
        (self.project / ".mcp.json").write_text(SERVERS, encoding="utf-8")
        run = run_home(home, "--format", "json", cwd=self.project)
        report = json.loads(run.stdout)
        self.assertEqual(report["harness"], "Claude Code")
        self.assertEqual([(entry["name"], entry["kind"]) for entry in report["catalog"]],
                         [("mcpServers.demo", "MCP server")])
        self.assertEqual([risk["entry"] for risk in report["risks"]], ["mcp-1:mcpServers.demo"])
