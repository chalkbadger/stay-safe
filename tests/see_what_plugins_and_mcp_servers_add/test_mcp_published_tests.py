import json

from tests.support import ConfigCase, agent_home, run_home, section

URL = "https://chalkbadger.com/#tools"
QUESTION = "Has anyone published tests of these MCP servers?"
LINK_TEXT = "Chalkbadger's tool list"
NOTE = "A published result covers the release and setup it names."
LINE = f"**{QUESTION}** Look them up on [{LINK_TEXT}]({URL}). {NOTE}"
JSON_NOTICE = {"question": QUESTION, "link_text": LINK_TEXT, "url": URL, "note": NOTE}
HEADINGS = {"codex": "Your setup", "claude": "Claude Code setup"}
BASE_CODEX = 'sandbox_mode = "read-only"\napproval_policy = "on-request"\n'
BASE_CLAUDE = '{"permissions":{"defaultMode":"default"}}'


class McpPublishedTests(ConfigCase):
    def reports(self, agent, fixture, servers):
        project = self.root / fixture
        project.mkdir()
        if agent == "codex":
            config = BASE_CODEX
            for name, package in servers.items():
                config += f'\n[mcp_servers.{name}]\ncommand = "npx"\nargs = ["-y", "{package}"]\n'
            home = agent_home(project, codex=config)
        else:
            home = agent_home(project, claude=BASE_CLAUDE)
            if servers:
                (project / ".mcp.json").write_text(json.dumps({
                    "mcpServers": {name: {"command": "npx", "args": ["-y", package]}
                                   for name, package in servers.items()}
                }), encoding="utf-8")
        for fmt in ("markdown", "json"):
            run = run_home(home, "--agent", agent, "--format", fmt, cwd=project)
            self.assertIn(run.returncode, (0, 2), run.stderr)
            yield fmt, run.stdout

    # Why: #455
    def test_both_report_formats_show_one_notice_after_the_server_list(self):
        servers = {"docs": "@sample/docs@1.0.0", "search": "@sample/search@2.0.0"}
        for agent, heading in HEADINGS.items():
            for fmt, output in self.reports(agent, f"{agent}-multiple", servers):
                with self.subTest(agent=agent, format=fmt):
                    if fmt == "markdown":
                        setup = section(output, heading).splitlines()
                        for name in servers:
                            self.assertTrue(any(line.startswith(f"- MCP server `{name}`:") for line in setup))
                        self.assertEqual(setup[-1], LINE)
                    else:
                        report = json.loads(output)
                        for name in servers:
                            key = {"codex": "mcp_servers", "claude": "mcpServers"}[agent] + f".{name}"
                            self.assertIn(key, [entry["name"] for entry in report["catalog"]])
                        self.assertEqual(report.get("mcp_server_tests"), JSON_NOTICE)
                        fields = list(report)
                        self.assertEqual(fields[fields.index("catalog") + 1], "mcp_server_tests")
                    self.assertEqual(output.count(URL), 1)

    # Why: #455
    def test_a_report_with_no_listed_server_omits_the_notice(self):
        for agent in HEADINGS:
            for fmt, output in self.reports(agent, f"{agent}-none", {}):
                with self.subTest(agent=agent, format=fmt):
                    self.assertNotIn(URL, output)
                    self.assertNotIn(QUESTION, output)
                    if fmt == "json":
                        self.assertNotIn("mcp_server_tests", json.loads(output))

    # Why: #455
    def test_different_server_names_and_packages_have_the_same_link(self):
        for agent in HEADINGS:
            fixtures = ({"docs": "@sample/docs@1.0.0"}, {"search": "@sample/search@2.0.0"})
            for index, servers in enumerate(fixtures):
                for fmt, output in self.reports(agent, f"{agent}-fixed-{index}", servers):
                    with self.subTest(agent=agent, format=fmt, servers=servers):
                        if fmt == "markdown":
                            setup = section(output, HEADINGS[agent])
                            self.assertIn(f"[{LINK_TEXT}]({URL})", setup)
                        else:
                            self.assertEqual(json.loads(output).get("mcp_server_tests", {}).get("url"), URL)
