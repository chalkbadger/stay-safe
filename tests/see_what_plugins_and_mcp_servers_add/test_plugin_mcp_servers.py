import json

from tests.support import without_bold, with_claude_finding_titles
from tests.support import run_home
from tests.see_what_plugins_and_mcp_servers_add.test_plugin_hooks import LABEL, PluginHookCase

SERVERS = {"db": {"command": "seed-db-server", "args": ["--token", "seed-secret"], "env": {"SEED_KEY": "seed-env"}},
           "remote": {"type": "http", "url": "https://seed-remote.example/mcp",
                      "headers": {"Authorization": "Bearer seed-header"}}}
PRIVATE = ("seed-db-server", "seed-secret", "seed-env", "seed-remote", "seed-header")
TITLE = (f"The `db` MCP server in the cached `.mcp.json` of {LABEL} starts a program on your computer.")
STARTS = ("Claude Code starts it automatically while the plugin is on, even when `disableAllHooks` is `true`. "
          "A `/mcp` toggle can turn it off for one project.")
UNREAD = ("plugin-1-mcp: stay-safe couldn't read the cached `.mcp.json` of " + LABEL + ", so that plugin's MCP "
          "servers stay unchecked. It must be a regular file of at most 1 MiB that holds a JSON object, with no "
          "symbolic link on the way.")
MANIFEST = ("plugin-1: The cached manifest of " + LABEL + " declares MCP servers or channels, which stay-safe doesn't "
            "read.")


class PluginMcpCase(PluginHookCase):
    def mcp_case(self, name, content=None, manifest=None, user=None, plugin=None):
        extra = {"plugin": plugin} if plugin else {}
        home, folder, install = self.case(name, manifest=manifest, user=user, **extra)
        if content is not None:
            text = content if isinstance(content, str) else json.dumps(content)
            (install / ".mcp.json").write_text(text, encoding="utf-8")
        return home, folder, install

    def servers(self, report):
        return [(e["source"], e["name"], e["kind"], e["observations"]) for e in report["catalog"]
                if e["kind"] == "MCP server"]


class PluginMcpServerTests(PluginMcpCase):
    # Why: #468, #1345
    def test_a_server_that_starts_a_program_is_a_finding_that_names_the_plugin_and_withholds_the_command(self):
        home, folder, install = self.mcp_case("program", {"mcpServers": SERVERS})
        run, report, gaps = self.scan(home, folder)
        self.assertEqual(gaps, [])
        risk, = report["risks"]
        self.assertEqual((risk["rule"], risk["entry"]), ("configured_program", "plugin-1-mcp:mcpServers.db"))
        self.assertEqual(risk["explanation"], f"{TITLE} {STARTS} If that command or this file were changed, Claude Code could run code you didn't intend.")
        self.assertIn('set `"convex@seed-market": false` under `enabledPlugins`', risk["advice"])
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        self.assertIn(without_bold(f"**{TITLE}** {STARTS}"), without_bold(with_claude_finding_titles(markdown)))
        self.assertIn("**Plugin file `.mcp.json (cached copy of convex@seed-market)` (`plugin-1-mcp`)**", markdown)
        self.assertNotIn("disabledMcpjsonServers", markdown)
        for arguments in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            shown = run_home(home, *arguments, cwd=folder)
            for private in (*PRIVATE, str(install)):
                self.assertNotIn(private, shown.stdout + shown.stderr)

    # Why: #468
    def test_a_program_list_word_is_named(self):
        home, folder, _ = self.mcp_case("node", {"mcpServers": {"db": {"command": "node", "args": ["seed-secret"]}}})
        run, report, _ = self.scan(home, folder)
        risk, = report["risks"]
        self.assertTrue(risk["explanation"].startswith(
            f"The `db` MCP server in the cached `.mcp.json` of {LABEL} starts `node` on your computer."))

    # Why: #468
    def test_a_server_that_connects_to_an_address_is_listed_with_no_finding(self):
        home, folder, _ = self.mcp_case("address", {"mcpServers": {"remote": SERVERS["remote"]}})
        run, report, gaps = self.scan(home, folder)
        self.assertEqual((report["risks"], gaps), ([], []))
        self.assertEqual(self.servers(report), [("plugin-1-mcp", "mcpServers.remote", "MCP server",
                                                 ["transport: http", "address withheld"])])
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        self.assertIn("- MCP server `remote`: http, address withheld", markdown)
        self.assertNotIn("without asking, approved or not", markdown)

    # Why: #871, #899
    def test_project_and_plugin_servers_mark_loopback_and_private_hosts_and_withhold_addresses(self):
        hosts = {"loop": "127.0.0.1", "lan": "192.168.1.7", "zero": "0x", "public": "8.8.8.8",
                 "invalid": "9" * 4301}

        def servers(prefix):
            return {"mcpServers": {prefix + name: {"type": "http", "url": f"http://{host}/seed-path"}
                                   for name, host in hosts.items()}}

        home, folder, _ = self.mcp_case("hosts", servers("plugin"))
        (folder / ".mcp.json").write_text(json.dumps(servers("project")), encoding="utf-8")
        run, report, _ = self.scan(home, folder)
        self.assertEqual(report["risks"], [])
        gap, = report["inspection_gaps"]
        self.assertTrue(gap.startswith("settings-1: This scan checks supported hooks in your plugins"), gap)
        listed = {(source, name): notes for source, name, _, notes in self.servers(report)}
        markdown = run_home(home, "--agent", "claude", cwd=folder).stdout
        for prefix, source in (("project", "mcp-1"), ("plugin", "plugin-1-mcp")):
            for name in hosts:
                with self.subTest(prefix=prefix, name=name):
                    notes = listed[source, "mcpServers." + prefix + name]
                    self.assertIn("address withheld", notes)
                    self.assertEqual("loopback or private address" in notes, name in ("loop", "lan", "zero"))
                    start = f"- MCP server `{prefix}{name}`:"
                    line, = [line for line in markdown.splitlines() if line.startswith(start)]
                    self.assertIn("address withheld", line)
                    self.assertEqual("loopback or private address" in line, name in ("loop", "lan", "zero"))
        sarif = run_home(home, "--agent", "claude", "--format", "sarif", cwd=folder).stdout
        self.assertIn(gap, sarif)
        for text in (*hosts.values(), "seed-path"):
            self.assertNotIn(text, run.stdout + markdown + sarif)

    # Why: #468
    def test_a_file_without_the_mcp_servers_wrapper_gives_the_same_result(self):
        home, folder, _ = self.mcp_case("wrapped", {"mcpServers": SERVERS})
        _, wrapped, _ = self.scan(home, folder)
        home2, folder2, _ = self.mcp_case("bare", SERVERS)
        _, bare, gaps = self.scan(home2, folder2)
        self.assertEqual(gaps, [])
        self.assertEqual(len(self.servers(bare)), 2)
        self.assertEqual(self.servers(bare), self.servers(wrapped))
        self.assertEqual([(r["rule"], r["entry"], r["explanation"]) for r in bare["risks"]],
                         [(r["rule"], r["entry"], r["explanation"]) for r in wrapped["risks"]])

    # Why: #468
    def test_disable_all_hooks_leaves_the_finding(self):
        home, folder, _ = self.mcp_case("hooks-off", {"mcpServers": SERVERS}, user={"disableAllHooks": True})
        run, report, _ = self.scan(home, folder)
        self.assertEqual([(r["rule"], r["entry"]) for r in report["risks"]],
                         [("configured_program", "plugin-1-mcp:mcpServers.db")])

    # Why: #468
    def test_a_plugin_that_is_installed_but_turned_off_shows_no_servers(self):
        home, folder, _ = self.mcp_case("off", {"mcpServers": SERVERS},
                                        user={"enabledPlugins": {"convex@seed-market": False}})
        run, report, gaps = self.scan(home, folder)
        self.assertEqual((self.servers(report), report["risks"], gaps), ([], [], []))

    # Why: #468
    def test_a_manifest_mcp_servers_or_channels_key_gives_one_gap(self):
        for key, value in (("mcpServers", {"db": {"command": "seed-db-server"}}), ("mcpServers", "./servers.json"),
                           ("channels", [{"server": "db"}])):
            with self.subTest(key=key, value=value):
                home, folder, _ = self.mcp_case(f"manifest-{key}-{type(value).__name__}", manifest={key: value})
                run, report, gaps = self.scan(home, folder)
                self.assertEqual((report["risks"], gaps), ([], [MANIFEST]))
                markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
                self.assertIn(f"declares MCP servers or channels, which stay-safe doesn't read.", markdown)

    # Why: #468
    def test_an_unusable_mcp_json_gives_one_gap(self):
        cases = {"invalid": "{", "large": json.dumps({"mcpServers": {"db": {"command": "x" * (1024 * 1024)}}}),
                 "array": "[]", "servers-not-an-object": json.dumps({"mcpServers": ["db"]})}
        for name, content in cases.items():
            with self.subTest(name=name):
                home, folder, _ = self.mcp_case(f"unusable-{name}", content)
                run, report, gaps = self.scan(home, folder)
                self.assertEqual((self.servers(report), report["risks"], gaps), ([], [], [UNREAD]))

    # Why: #468
    def test_a_symlinked_mcp_json_is_not_read(self):
        home, folder, install = self.mcp_case("link")
        outside = self.root / "outside-mcp.json"
        outside.write_text(json.dumps({"mcpServers": SERVERS}), encoding="utf-8")
        (install / ".mcp.json").symlink_to(outside)
        run, report, gaps = self.scan(home, folder)
        self.assertEqual((self.servers(report), report["risks"], gaps), ([], [], [UNREAD]))

    # Why: #468, #1345
    def test_a_withheld_plugin_id_hides_the_id_and_the_server_names(self):
        plugin = "seed-private@seed-private@seed-market"
        servers = {"seed-private-db": SERVERS["db"], "seed-private-web": SERVERS["remote"]}
        home, folder, _ = self.mcp_case("withheld", {"mcpServers": servers}, plugin=plugin)
        run, report, gaps = self.scan(home, folder)
        risk, = report["risks"]
        self.assertEqual(risk["explanation"],
                         "MCP server 1 (name withheld) in the cached `.mcp.json` of a plugin whose name stay-safe "
                         f"withholds starts a program on your computer. {STARTS} If that command or this file were changed, Claude Code could run code you didn't intend.")
        self.assertEqual([name for _, name, _, _ in self.servers(report)], ["mcpServers.#1", "mcpServers.#2"])
        for arguments in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
            shown = run_home(home, *arguments, cwd=folder)
            for private in ("seed-private", *PRIVATE):
                self.assertNotIn(private, shown.stdout + shown.stderr)

    # Why: #468
    def test_a_malformed_server_or_a_headers_helper_gives_one_gap_naming_the_server(self):
        servers = {"a": "seed-text", "b": {"type": "grpc", "command": "seed-grpc"}, "c": {"args": ["seed-arg"]},
                   "d": {"type": "http", "url": "https://seed-remote.example", "headersHelper": "seed-helper"}}
        home, folder, _ = self.mcp_case("malformed", {"mcpServers": servers})
        run, report, gaps = self.scan(home, folder)
        self.assertEqual(gaps, [
            "plugin-1-mcp: Server a should be an object; stay-safe skipped it.",
            "plugin-1-mcp: Server b should have type stdio, http, sse or ws; stay-safe skipped it.",
            "plugin-1-mcp: Server c should have its command written as text; stay-safe skipped it.",
            "plugin-1-mcp: Server d sets headersHelper, a command Claude Code runs when it connects. stay-safe "
            "withheld it."])
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        for gap in gaps:
            self.assertIn(f"**Not checked: an MCP server in `.mcp.json`.** {gap.partition(': ')[2]}\n\n"
                          "*What to do:* Check this server in the plugin's cached `.mcp.json` yourself.\n\n"
                          "*File `.mcp.json (cached copy of convex@seed-market)`*", markdown)
        self.assertNotIn("once you trust this folder", markdown)
        for private in ("seed-text", "seed-grpc", "seed-arg", "seed-remote", "seed-helper"):
            self.assertNotIn(private, markdown)
