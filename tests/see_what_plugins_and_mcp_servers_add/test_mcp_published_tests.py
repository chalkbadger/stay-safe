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
    def reports(self, agent, fixture, servers, *, computer_use=False):
        project = self.root / fixture
        project.mkdir()
        if agent == "codex":
            config = BASE_CODEX
            for name, package in servers.items():
                config += f'\n[mcp_servers.{name}]\ncommand = "npx"\nargs = ["-y", "{package}"]\n'
            home = agent_home(project, codex=config)
        else:
            home = agent_home(project, claude=BASE_CLAUDE)
            if computer_use:
                (home / ".claude.json").write_text(json.dumps({
                    "projects": {str(project.resolve()): {"enabledMcpServers": ["computer-use"]}}
                }), encoding="utf-8")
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
        cases = [("codex", servers, False), ("claude", servers, False), ("claude", {}, True)]
        for index, (agent, configured, computer_use) in enumerate(cases):
            names = ("computer-use",) if computer_use else configured
            for fmt, output in self.reports(agent, f"{agent}-{index}", configured, computer_use=computer_use):
                with self.subTest(agent=agent, format=fmt, computer_use=computer_use):
                    if fmt == "markdown":
                        setup = section(output, HEADINGS[agent]).splitlines()
                        label = "Built-in MCP server" if computer_use else "MCP server"
                        for name in names:
                            self.assertTrue(any(line.startswith(f"- {label} `{name}`:") for line in setup))
                        self.assertEqual(setup[-1], LINE)
                    else:
                        report = json.loads(output)
                        prefix = "" if computer_use else {"codex": "mcp_servers.", "claude": "mcpServers."}[agent]
                        for name in names:
                            self.assertIn(prefix + name, [entry["name"] for entry in report["catalog"]])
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

    # Why: #1576
    def test_project_servers_keep_the_full_notice_once_in_standalone_and_combined_text(self):
        home = agent_home(self.root, codex=BASE_CODEX + '[mcp_servers.user]\ncommand="demo"\n', claude=BASE_CLAUDE)
        project = self.root / "project"
        (project / ".codex").mkdir(parents=True)
        (project / ".codex/config.toml").write_text('[mcp_servers.project]\ncommand="demo"\n', encoding="utf-8")
        for shared in (False, True):
            if shared:
                (project / ".mcp.json").write_text('{"mcpServers":{"other":{"command":"demo"}}}', encoding="utf-8")
            for args in (("--agent", "codex"), ()):
                with self.subTest(shared=shared, args=args):
                    text = run_home(home, *args, "--format", "markdown", cwd=project).stdout
                    self.assertIn("MCP server `project`", text)
                    self.assertEqual(text.count(LINE), 1)
                    self.assertEqual(text.count(URL), 1)
                    data = json.loads(run_home(home, *args, "--format", "json", cwd=project).stdout)
                    reports = [data] if args else data["reports"]
                    self.assertEqual(reports[0]["mcp_server_tests"], JSON_NOTICE)
                    if shared and not args:
                        self.assertEqual(reports[1]["mcp_server_tests"], JSON_NOTICE)
