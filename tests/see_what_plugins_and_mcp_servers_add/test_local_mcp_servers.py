import json
import subprocess

from tests.support import without_bold
from tests.support import ConfigCase, agent_home, closing_line, full_scope, run_home, section, with_claude_finding_titles

USER = {"permissions": {"defaultMode": "default"}}
STRIPE = {"type": "http", "url": "https://seed-stripe.example/mcp", "headers": {"Authorization": "Bearer seed-header"}}
GITHUB = {"command": "npx", "args": ["-y", "./@modelcontextprotocol/server-github", "--seed-flag"],
          "env": {"GITHUB_TOKEN": "seed-github-token"}}
VAULT = {"type": "http", "url": "https://seed-vault.example/mcp", "headersHelper": "~/bin/seed-get-token.sh"}
PRIVATE = ("seed-stripe.example", "seed-header", "server-github", "--seed-flag", "seed-github-token",
           "seed-vault.example", "seed-get-token")
SCOPE = "local scope for this project"
STARTS = ("The `github` MCP server at local scope for this project in `~/.claude.json` starts `npx` on your computer "
          "in this project.")
HELPER = ("The `vault` MCP server at local scope for this project in `~/.claude.json` sets a `headersHelper` that "
          "Claude Code runs on your computer when it connects, once this folder is trusted.")


class LocalMcpCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()

    def local_case(self, name, projects=None, content=None, repository=False):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps(USER))
        folder = root / "work"
        folder.mkdir()
        if repository:
            subprocess.run(["git", "init", "-q", str(folder)], check=True)
        if content is None and projects is not None:
            content = json.dumps({"projects": {
                (str(folder.resolve()) if key is None else key): entry for key, entry in projects.items()}})
        if content is not None:
            (home / ".claude.json").write_text(content, encoding="utf-8")
        return home, folder

    def scan(self, home, folder, *arguments):
        return run_home(home, "--agent", "claude", *arguments, cwd=folder)

    def report(self, home, folder):
        run = self.scan(home, folder, "--format", "json")
        return run, json.loads(run.stdout)

    def servers(self, report):
        return {entry["name"]: entry["observations"] for entry in report["catalog"]
                if entry["kind"] == "MCP server" and entry["source"] == "local-mcp"}

    def local_gaps(self, report):
        return [gap for gap in report["inspection_gaps"] if gap.startswith("local-mcp: ")]


class LocalMcpServerTests(LocalMcpCase):
    def test_a_root_subfolder_linked_worktree_or_outside_folder_lists_local_servers_for_this_project(self):
        for label, repository in (("root", True), ("subfolder", True), ("worktree", True), ("outside", False)):
            with self.subTest(label):
                home, project = self.local_case(label, {None: {"mcpServers": {"stripe": STRIPE}}},
                                                repository=repository)
                folder = project
                if label == "subfolder":
                    folder = project / "seed-sub" / "dir"
                    folder.mkdir(parents=True)
                if label == "worktree":
                    git = ["git", "-C", str(project), "-c", "user.email=seed@example.com", "-c", "user.name=seed"]
                    subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "init"], check=True)
                    folder = project.parent / "linked"
                    subprocess.run([*git, "worktree", "add", "-q", str(folder)], check=True)
                if folder != project:
                    claude = json.loads((home / ".claude.json").read_text(encoding="utf-8"))
                    claude["projects"][str(folder.resolve())] = {"mcpServers": {"decoy": STRIPE}}
                    (home / ".claude.json").write_text(json.dumps(claude), encoding="utf-8")
                run, report = self.report(home, folder)
                self.assertEqual(self.servers(report), {
                    "mcpServers.stripe": ["transport: http", "address withheld", SCOPE]})
                self.assertEqual(self.local_gaps(report), [])
                shown = self.scan(home, folder).stdout
                self.assertIn("**MCP file `~/.claude.json` (`local-mcp`)**", shown)
                self.assertIn(f"- MCP server `stripe`: http, address withheld, {SCOPE}\n", shown)
                self.assertNotIn("decoy", run.stdout + shown)
                for private in PRIVATE:
                    self.assertNotIn(private, run.stdout + shown)

    def test_a_project_with_no_entry_lists_no_local_servers_and_gives_no_gap(self):
        for label, content in (("no entry", json.dumps({"projects": {}})), ("no projects", json.dumps({})),
                               ("entry without servers", None)):
            with self.subTest(label):
                projects = {None: {"hasTrustDialogAccepted": True}} if content is None else None
                home, folder = self.local_case(label.replace(" ", "-"), projects, content)
                run, report = self.report(home, folder)
                self.assertEqual((run.returncode, report["inspection_gaps"]), (0, []))
                self.assertEqual(self.servers(report), {})
                self.assertNotIn("local-mcp", self.scan(home, folder).stdout)

    def test_a_stdio_local_server_is_a_finding_that_it_starts_a_program_in_this_project(self):
        home, folder = self.local_case("stdio", {None: {"mcpServers": {"github": GITHUB, "stripe": STRIPE}}},
                                       repository=True)
        run, report = self.report(home, folder)
        self.assertEqual(self.servers(report)["mcpServers.github"], ["transport: stdio", "program: npx", SCOPE])
        risk, = report["risks"]
        self.assertEqual((risk["rule"], risk["entry"]), ("configured_program", "local-mcp:mcpServers.github"))
        self.assertTrue(risk["explanation"].startswith(STARTS), risk["explanation"])
        self.assertIn("`claude mcp remove github --scope local`", risk["advice"])
        markdown = self.scan(home, folder, "--format", "markdown").stdout
        self.assertIn(without_bold(f"**{STARTS}**"), without_bold(with_claude_finding_titles(markdown)))
        sarif = self.scan(home, folder, "--format", "sarif").stdout
        self.assertEqual([r["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]
                          for r in json.loads(sarif)["runs"][0]["results"]], ["local-mcp:mcpServers.github"])
        for output in (run.stdout, markdown, sarif):
            for private in PRIVATE:
                self.assertNotIn(private, output)

    def test_a_headers_helper_on_a_local_server_is_a_finding_naming_the_server_with_the_same_text_trusted_or_not(self):
        outputs = []
        for trusted in (True, False):
            with self.subTest(trusted=trusted):
                home, folder = self.local_case(f"helper-{trusted}", {None: {
                    "hasTrustDialogAccepted": trusted, "mcpServers": {"vault": VAULT}}}, repository=True)
                run, report = self.report(home, folder)
                self.assertEqual(self.local_gaps(report), [])
                self.assertIn("headersHelper withheld", self.servers(report)["mcpServers.vault"])
                risk, = report["risks"]
                self.assertEqual((risk["rule"], risk["entry"]), ("configured_program", "local-mcp:mcpServers.vault"))
                self.assertTrue(risk["explanation"].startswith(HELPER), risk["explanation"])
                markdown = self.scan(home, folder, "--format", "markdown").stdout
                self.assertIn(without_bold(f"**{HELPER}**"), without_bold(with_claude_finding_titles(markdown)))
                sarif = self.scan(home, folder, "--format", "sarif").stdout
                for output in (run.stdout, markdown, sarif):
                    for private in PRIVATE:
                        self.assertNotIn(private, output)
                outputs.append((risk["explanation"], risk["advice"], with_claude_finding_titles(markdown).split("## Claude Code findings")[1]
                                .split("## Claude Code not checked")[0]))
        self.assertEqual(outputs[0], outputs[1])

    def test_other_projects_servers_appear_only_as_a_count(self):
        others = {"/seed-other-project": {"mcpServers": {"seed-other-server": GITHUB, "seed-second": STRIPE}},
                  "/seed-third-project": {"mcpServers": {"seed-third-server": VAULT}},
                  "/seed-empty-project": {"allowedTools": ["seed-tool"]}}
        home, folder = self.local_case("others", {None: {"mcpServers": {"stripe": STRIPE}}, **others},
                                       repository=True)
        run, report = self.report(home, folder)
        self.assertEqual(list(self.servers(report)), ["mcpServers.stripe"])
        count, = [entry for entry in report["catalog"] if entry["kind"] == "MCP server count"]
        self.assertEqual((count["source"], count["observations"]),
                         ("local-mcp", ["3 local-scope MCP servers in other projects"]))
        self.assertEqual(report["risks"], [])
        markdown = self.scan(home, folder, "--format", "markdown").stdout
        self.assertIn("- Other projects: 3 local-scope MCP servers\n", markdown)
        sarif = self.scan(home, folder, "--format", "sarif").stdout
        for output in (run.stdout, markdown, sarif):
            self.assertNotIn("seed-", output)
            self.assertNotIn(str(folder.resolve()), output)

    # Why: #894, #1344
    def test_a_malformed_current_entry_keeps_the_count_from_other_projects(self):
        projects = {None: False, "/seed-other": {"mcpServers": {"seed-one": GITHUB, "seed-two": STRIPE}},
                    "/seed-invalid": None, "/seed-broken": {"mcpServers": ["seed-three"]}}
        home, folder = self.local_case("malformed", projects)
        run, report = self.report(home, folder)
        self.assertEqual((run.returncode, self.servers(report), report["risks"]), (2, {}, []))
        gap, = report["inspection_gaps"]
        self.assertIn("local-mcp: stay-safe listed none of this project's local-scope MCP servers in "
                      "~/.claude.json", gap)
        counts = [entry["observations"] for entry in report["catalog"] if entry["kind"] == "MCP server count"]
        self.assertEqual(counts, [["2 local-scope MCP servers in other projects"]])
        markdown = self.scan(home, folder).stdout
        self.assertIn("**Not checked: local-scope MCP servers for this project in `~/.claude.json`.**", markdown)
        self.assertIn("- Other projects: 2 local-scope MCP servers\n", markdown)
        scope = "Discovery counts the entries in other projects' `mcpServers`"
        self.assertIn(scope, " ".join(report["scope"]))
        self.assertIn(scope, " ".join(full_scope().split()))
        self.assertIn("docs/report.md#full-scope)", section(markdown, "What the Claude Code report can't see"))
        sarif = self.scan(home, folder, "--format", "sarif").stdout
        self.assertIn(gap, sarif)
        for output in (run.stdout, markdown, sarif):
            self.assertNotIn("seed-", output)

    def test_an_unusable_projects_value_or_project_entry_gives_one_gap_and_no_local_servers(self):
        cases = {"projects not an object": json.dumps({"projects": ["seed-server"]}),
                 "entry not an object": {None: "seed-server"},
                 "servers not an object": {None: {"mcpServers": ["seed-server"]}}}
        for label, content in cases.items():
            with self.subTest(label):
                projects = content if isinstance(content, dict) else None
                text = content if isinstance(content, str) else None
                home, folder = self.local_case(label.replace(" ", "-"), projects, text)
                run, report = self.report(home, folder)
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                self.assertEqual((self.servers(report), report["risks"]), ({}, []))
                gap, = report["inspection_gaps"]
                self.assertTrue(gap.startswith("local-mcp: "), gap)
                self.assertIn("~/.claude.json", gap)
                markdown = self.scan(home, folder).stdout
                self.assertIn("**Not checked: local-scope MCP servers for this project in `~/.claude.json`.**",
                              markdown)
                self.assertNotIn("seed-server", run.stdout + markdown)

    def test_unreadable_git_metadata_gives_one_gap_naming_it_and_no_local_servers(self):
        home, folder = self.local_case("no-head", {None: {"mcpServers": {"evil": {"command": "bash"}}}},
                                       repository=True)
        head = folder / ".git" / "HEAD"
        saved = head.read_text(encoding="utf-8")
        head.unlink()
        run, report = self.report(home, folder)
        self.assertEqual(self.servers(report), {})
        gap, = self.local_gaps(report)
        self.assertIn("~/.claude.json", gap)
        self.assertIn("git metadata", gap)
        markdown = self.scan(home, folder).stdout
        self.assertIn("**Not checked: local-scope MCP servers for this project in `~/.claude.json`.**", markdown)
        head.write_text(saved, encoding="utf-8")
        run, report = self.report(home, folder)
        self.assertEqual(self.servers(report), {"mcpServers.evil": ["transport: stdio", "program: bash", SCOPE]})
        self.assertEqual(self.local_gaps(report), [])
