import json
import re
import subprocess
import sys

from tests.support import without_bold, with_claude_finding_titles, hang_guard
from tests.support import ConfigCase, agent_home, closing_line, run_home, fixture_pythonpath, scan_bytecode_cache

USER = {"permissions": {"defaultMode": "default"}}
GITHUB = {"command": "npx", "args": ["-y", "./seed-server-github", "--seed-flag"],
          "env": {"GITHUB_TOKEN": "seed-github-token"}}
JIRA = {"type": "http", "url": "http://127.0.0.1:8080/seed-path", "headers": {"Authorization": "Bearer seed-header"}}
PUBLIC = {"type": "http", "url": "https://seed-public.example/mcp"}
PRIVATE = ("seed-server-github", "--seed-flag", "seed-github-token", "127.0.0.1", "8080", "seed-path",
           "seed-header", "seed-public.example")
TITLE = "The `github` MCP server at user scope in `~/.claude.json` starts `npx` on your computer in every project."
LOOPBACK = "loopback or private address"


def without_revisions(output):
    return re.sub(r"[0-9a-f]{40,}", "", output)


class UserMcpCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()

    def user_case(self, name, content, **extra):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps(USER))
        if content is not None:
            text = content if isinstance(content, str) else json.dumps({**content, **extra})
            (home / ".claude.json").write_text(text, encoding="utf-8")
        folder = root / "work"
        folder.mkdir()
        return home, folder

    def scan(self, home, folder, *arguments, **env):
        return run_home(home, "--agent", "claude", *arguments, cwd=folder, **env)

    def report(self, home, folder, **env):
        run = self.scan(home, folder, "--format", "json", **env)
        return run, json.loads(run.stdout)

    def servers(self, report, source="user-mcp"):
        return {entry["name"]: entry["observations"] for entry in report["catalog"]
                if entry["kind"] == "MCP server" and entry["source"] == source}

    def user_gaps(self, report):
        return [gap for gap in report["inspection_gaps"] if gap.startswith("user-mcp: ")]


class UserMcpServerTests(UserMcpCase):
    def test_a_stdio_and_an_http_server_are_listed_as_user_scope_with_arguments_and_addresses_withheld(self):
        home, folder = self.user_case("listed", {"mcpServers": {"github": GITHUB, "public": PUBLIC}})
        shown = self.scan(home, folder)
        self.assertEqual((shown.returncode, shown.stderr), (0, ""))
        self.assertIn("**MCP file `~/.claude.json` (`user-mcp`)**", shown.stdout)
        self.assertIn("- MCP server `github`: stdio, starts `npx`, user scope\n", shown.stdout)
        self.assertIn("- MCP server `public`: http, address withheld, user scope\n", shown.stdout)
        run, report = self.report(home, folder)
        self.assertEqual(self.servers(report), {
            "mcpServers.github": ["transport: stdio", "program: npx", "user scope"],
            "mcpServers.public": ["transport: http", "address withheld", "user scope"]})
        self.assertEqual(self.user_gaps(report), [])
        sarif = self.scan(home, folder, "--format", "sarif").stdout
        for output in (shown.stdout, run.stdout, sarif):
            for private in PRIVATE:
                self.assertNotIn(private, without_revisions(output))

    def test_a_stdio_user_scope_server_is_a_finding_that_it_starts_a_program_in_every_project(self):
        home, folder = self.user_case("finding", {"mcpServers": {"github": GITHUB, "public": PUBLIC}})
        _, report = self.report(home, folder)
        risk, = report["risks"]
        self.assertEqual((risk["rule"], risk["entry"]), ("configured_program", "user-mcp:mcpServers.github"))
        self.assertTrue(risk["explanation"].startswith(TITLE), risk["explanation"])
        self.assertIn("`~/.claude.json` records", risk["explanation"])
        self.assertIn("`claude mcp remove github --scope user`", risk["advice"])
        for chosen in ("you chose", "you added", "your choice"):
            self.assertNotIn(chosen, risk["explanation"] + risk["advice"])
        markdown = self.scan(home, folder, "--format", "markdown").stdout
        self.assertIn(without_bold(f"**{TITLE}**"), without_bold(with_claude_finding_titles(markdown)))
        sarif = json.loads(self.scan(home, folder, "--format", "sarif").stdout)
        self.assertEqual([r["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]
                          for r in sarif["runs"][0]["results"]], ["user-mcp:mcpServers.github"])

    def test_a_streamable_http_server_is_listed_the_same_as_an_http_server(self):
        alias = {**PUBLIC, "type": "streamable-http"}
        home, folder = self.user_case("alias", {"mcpServers": {"plain": PUBLIC, "alias": alias}})
        (folder / ".mcp.json").write_text(json.dumps({"mcpServers": {"plain": PUBLIC, "alias": alias}}),
                                          encoding="utf-8")
        run, report = self.report(home, folder)
        self.assertEqual(report["inspection_gaps"], [])
        self.assertEqual(report["risks"], [])
        for source in ("user-mcp", "mcp-1"):
            with self.subTest(source=source):
                servers = self.servers(report, source)
                self.assertEqual(servers["mcpServers.alias"], servers["mcpServers.plain"])
                self.assertEqual(servers["mcpServers.alias"][:2], ["transport: http", "address withheld"])

    def test_a_loopback_or_private_host_is_marked_and_a_public_host_is_not(self):
        marked = {"loopback": "http://127.0.0.1:8080/seed-path", "localhost": "http://localhost:3000/mcp",
                  "ipv6": "http://[::1]:9000/mcp", "private": "http://10.1.2.3/mcp", "lan": "https://192.168.0.4/mcp",
                  "short": "http://127.1/mcp", "hex": "http://0x7f000001/mcp", "dot": "http://localhost./mcp",
                  "zero": "http://0x/mcp"}
        public = {"atlassian": "https://mcp.atlassian.com/v1/sse", "dns": "http://8.8.8.8/mcp",
                  "lookalike": "https://localhost.seed.example/mcp", "public_short": "http://8.8.2056/mcp"}
        servers = {name: {"type": "http", "url": url} for name, url in {**marked, **public}.items()}
        home, folder = self.user_case("hosts", {"mcpServers": servers})
        run, report = self.report(home, folder)
        listed = self.servers(report)
        for name in marked:
            with self.subTest(name=name):
                self.assertIn(LOOPBACK, listed[f"mcpServers.{name}"])
                self.assertIn("address withheld", listed[f"mcpServers.{name}"])
        for name in public:
            with self.subTest(name=name):
                self.assertNotIn(LOOPBACK, listed[f"mcpServers.{name}"])
        markdown = self.scan(home, folder).stdout
        self.assertIn(f"- MCP server `loopback`: http, address withheld, {LOOPBACK}, user scope\n", markdown)
        for output in (run.stdout, markdown):
            for host in ("127.0.0.1", "localhost:3000", "::1", "10.1.2.3", "192.168", "mcp.atlassian.com", "8.8.8.8",
                         "localhost.seed", "127.1", "0x7f000001", "localhost./", "8.8.2056", "0x/"):
                self.assertNotIn(host, output)

    # Why: #1962
    def test_bracketed_localhost_is_not_marked_private_but_ipv6_loopback_is(self):
        hosts = {"name": "[localhost]", "mixed": "evil.example[::1]", "ipv6": "[::1]", "plain": "localhost"}
        servers = {name: {"type": "http", "url": f"http://user@{host}:8080/[path]"} for name, host in hosts.items()}
        home, folder = self.user_case("brackets", {"mcpServers": servers})
        _, report = self.report(home, folder)
        listed = self.servers(report)
        for name in ("name", "mixed"):
            self.assertNotIn(LOOPBACK, listed[f"mcpServers.{name}"])
        for name in ("ipv6", "plain"):
            self.assertIn(LOOPBACK, listed[f"mcpServers.{name}"])

    def test_claude_config_dir_reads_the_file_there_and_names_it(self):
        home, folder = self.user_case("moved", {"mcpServers": {"decoy": GITHUB}})
        config = self.root / "moved" / "config"
        config.mkdir()
        (config / "settings.json").write_text(json.dumps(USER), encoding="utf-8")
        (config / ".claude.json").write_text(json.dumps({"mcpServers": {"github": GITHUB}}), encoding="utf-8")
        run, report = self.report(home, folder, CLAUDE_CONFIG_DIR=str(config))
        self.assertEqual(list(self.servers(report)), ["mcpServers.github"])
        risk, = report["risks"]
        self.assertTrue(risk["explanation"].startswith(
            "The `github` MCP server at user scope in `$CLAUDE_CONFIG_DIR/.claude.json` starts `npx` on your "
            "computer in every project."), risk["explanation"])
        markdown = self.scan(home, folder, CLAUDE_CONFIG_DIR=str(config)).stdout
        self.assertIn("**MCP file `$CLAUDE_CONFIG_DIR/.claude.json` (`user-mcp`)**", markdown)
        self.assertNotIn("decoy", markdown)
        self.assertNotIn("~/.claude.json", markdown)

    # Why: #894
    def test_the_read_summary_names_the_claude_json_file_once(self):
        home, folder = self.user_case("once", {"mcpServers": {"public": PUBLIC}})
        config = self.root / "once" / "config"
        config.mkdir()
        (config / "settings.json").write_text(json.dumps(USER), encoding="utf-8")
        (config / ".claude.json").write_text(json.dumps({"mcpServers": {"public": PUBLIC}}), encoding="utf-8")
        for env, expected in (
                ({}, "`~/.claude/settings.json` and `~/.claude.json`"),
                ({"CLAUDE_CONFIG_DIR": str(config)},
                 "`$CLAUDE_CONFIG_DIR/settings.json` and `$CLAUDE_CONFIG_DIR/.claude.json`")):
            with self.subTest(env=env):
                run = self.scan(home, folder, **env)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                summary, = [line for line in run.stdout.splitlines()
                            if line.startswith("stay-safe read your Claude Code settings in ")]
                self.assertEqual(summary, f"stay-safe read your Claude Code settings in {expected} "
                                          "without starting Claude Code.")

    def test_an_unusable_file_gives_one_gap_and_no_servers(self):
        servers = {"mcpServers": {"seedserver": GITHUB}}
        cases = {"invalid": "{", "array": json.dumps([servers]), "text": json.dumps("seed"),
                 "larger than 16 MiB": json.dumps(servers) + " " * (16 << 20),
                 "servers not an object": json.dumps({"mcpServers": ["seedserver"]})}
        for label, content in cases.items():
            with self.subTest(label):
                home, folder = self.user_case(label.replace(" ", "-"), content)
                run, report = self.report(home, folder)
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                self.assertEqual(self.servers(report), {})
                self.assertEqual(report["risks"], [])
                gap, = self.user_gaps(report)
                self.assertIn("~/.claude.json", gap)
                self.assertNotIn("seedserver", run.stdout + self.scan(home, folder).stdout)

    def test_a_symlinked_file_is_not_followed(self):
        home, folder = self.user_case("link", None)
        target = self.root / "target.json"
        target.write_text(json.dumps({"mcpServers": {"github": GITHUB}}), encoding="utf-8")
        (home / ".claude.json").symlink_to(target)
        run, report = self.report(home, folder)
        self.assertEqual(run.returncode, 2)
        self.assertEqual((self.servers(report), report["risks"]), ({}, []))
        self.assertEqual(len(self.user_gaps(report)), 1)

    def test_a_file_over_1_mib_and_under_16_mib_is_read(self):
        home, folder = self.user_case("large", json.dumps({"mcpServers": {"github": GITHUB}}) + " " * (2 << 20))
        run, report = self.report(home, folder)
        self.assertEqual(self.user_gaps(report), [])
        self.assertEqual(list(self.servers(report)), ["mcpServers.github"])

    def test_a_missing_file_gives_no_gap(self):
        home, folder = self.user_case("missing", None)
        run, report = self.report(home, folder)
        self.assertEqual((run.returncode, report["inspection_gaps"]), (0, []))
        self.assertEqual(self.servers(report), {})
        self.assertNotIn(".claude.json", self.scan(home, folder).stdout.split("## What the Claude Code report")[0])

    def test_a_malformed_server_or_a_headers_helper_gives_a_gap_naming_the_server_and_the_file(self):
        servers = {"a": "seed-text", "b": {"type": "grpc"}, "c": {"args": ["seed-arg"]},
                   "d": {**PUBLIC, "headersHelper": "seed-helper"}, "e": GITHUB}
        home, folder = self.user_case("malformed", {"mcpServers": servers})
        run, report = self.report(home, folder)
        gaps = self.user_gaps(report)
        self.assertEqual([gap.split(" ")[2] for gap in gaps], ["a", "b", "c", "d"])
        self.assertEqual(sorted(self.servers(report)), ["mcpServers.d", "mcpServers.e"])
        markdown = self.scan(home, folder).stdout
        self.assertEqual(markdown.count("**Not checked: an MCP server in `~/.claude.json`.**"), 4)
        self.assertNotIn("an MCP server in `.mcp.json`", markdown)
        self.assertNotIn("seed", markdown)

    def test_the_scan_starts_no_process_and_opens_no_connection(self):
        home, folder = self.user_case("audited", {"mcpServers": {"github": GITHUB, "jira": JIRA}})
        script = """
import json
import sys
from stay_safe.cli import main

seen = []
FORBIDDEN = ("subprocess.Popen", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.fork", "os.forkpty",
             "socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.sendto", "socket.bind")

def guard(event, args):
    if event in FORBIDDEN:
        seen.append(event)
        raise RuntimeError(event)

sys.addaudithook(guard)
try:
    main(["--agent", "claude", "--format", "json"])
finally:
    with open(sys.argv[1], "w", encoding="utf-8") as file:
        file.write(json.dumps(seen))
"""
        record = self.root / "record.json"
        run = subprocess.run([sys.executable, "-B", "-c", script, str(record)], cwd=folder,
                             env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(),
                                  "PYTHONPYCACHEPREFIX": scan_bytecode_cache(__name__).name},
                             capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(json.loads(record.read_text(encoding="utf-8")), [], run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual([risk["entry"] for risk in report["risks"]], ["user-mcp:mcpServers.github"])
        jira, = [entry for entry in report["catalog"] if entry["name"] == "mcpServers.jira"]
        self.assertIn(LOOPBACK, jira["observations"])
