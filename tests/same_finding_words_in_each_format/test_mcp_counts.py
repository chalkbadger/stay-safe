import json
import shutil
import subprocess

from scripts.report_size import FIXTURES
from tests.support import ConfigCase, agent_home, hang_guard, run_home


class McpCounts(ConfigCase):
    # Why: #1672, #1704
    def test_both_openings_count_nested_server_warnings_across_formats(self):
        home = agent_home(self.root, codex=(FIXTURES / "codex-default.toml").read_text(encoding="utf-8"))
        project = home / "project"
        shutil.copytree(FIXTURES / "cc-multi-warning", project)
        subprocess.run(["git", "init", "--quiet", "--template="], cwd=project, check=True, timeout=hang_guard())
        (project / "AGENTS.md").write_text("Never push.\n", encoding="utf-8")
        (project / "Makefile").write_text("check:\n\tclaude --dangerously-skip-permissions\n\tcodex --yolo\n",
                                          encoding="utf-8")
        args = ["-y", "@benborla29/mcp-server-mysql@2.0.9"]
        for codex_server, mysql in ((False, False), (True, False), (True, True)):
            if mysql:
                servers = project / ".mcp.json"
                data = json.loads(servers.read_text(encoding="utf-8"))
                data["mcpServers"]["db"] = {"command": "npx", "args": args}
                servers.write_text(json.dumps(data), encoding="utf-8")
                with (home / ".codex/config.toml").open("a", encoding="utf-8") as config:
                    config.write(f'\n[mcp_servers.db]\ncommand="npx"\nargs={json.dumps(args)}\n')
            elif codex_server:
                with (home / ".codex/config.toml").open("a", encoding="utf-8") as config:
                    config.write('\n[mcp_servers.git]\ncommand="docker"\nargs=["run","mcp/git"]\n')
            outputs = {}
            for fmt in ("markdown", "json", "sarif"):
                scan = run_home(home, "--format", fmt, cwd=project)
                self.assertEqual(scan.returncode, 2, scan.stderr)
                outputs[fmt] = scan.stdout
            markdown = outputs["markdown"]
            reports = json.loads(outputs["json"])["reports"]
            runs = json.loads(outputs["sarif"])["runs"]
            self.assertEqual([report["harness"] for report in reports], ["Codex", "Claude Code"])
            self.assertEqual(len(runs), 2)
            for report, run in zip(reports, runs):
                label = report["harness"]
                with self.subTest(agent=label, codex_server=codex_server, mysql=mysql):
                    risks = report["risks"]
                    results = run["results"]
                    warnings = [risk["entry"] for risk in risks if risk["rule"] == "mcp_read_only_warning"]
                    if label == "Claude Code":
                        expected = ["mcp-1:mcpServers.git-image", "mcp-1:mcpServers.git-package"]
                    else:
                        expected = ["config-1:mcp_servers.git"] if codex_server else []
                        self.assertIn(f"## Findings ({len(risks)})", markdown)
                    if mysql:
                        server = "mcp-1:mcpServers.db" if label == "Claude Code" else "config-1:mcp_servers.db"
                        expected += [server] * 3
                    self.assertCountEqual(warnings, expected)
                    self.assertCountEqual([risk["rule"] for risk in risks], [item["ruleId"] for item in results])
                    self.assertCountEqual(warnings, [item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]
                                                     for item in results if item["ruleId"] == "mcp_read_only_warning"])
                    count = len(risks)
                    if label == "Claude Code":
                        self.assertEqual([risk["entry"] for risk in risks if risk["rule"] == "saved_approval"],
                                         ["settings-1:permissions.allow.1", "settings-1:permissions.allow.2"])
                        self.assertIn("2 saved approvals. 2 narrower rules (`git`).", markdown)
                        self.assertIn("rule 2 of `permissions.allow` in `.claude/settings.json`", markdown)
                        count -= 1
                    total = f"{count} findings,"
                    self.assertIn(f"# {label} configuration diagnostic\n\n{total}", markdown)
                    self.assertRegex(markdown.split("\n\n")[0], rf"\[{label}\]\([^)]+\) — {total}")
