import json

from tests.support import without_bold, with_claude_finding_titles
from tests.support import run_home
from tests.see_what_plugins_and_mcp_servers_add.test_plugin_hooks import LABEL, MANIFEST_UNREAD, PLUGIN, PluginHookCase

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
MANIFEST = ("plugin-1-mcp-manifest: Some MCP declarations or channels in the cached manifest of " + LABEL +
            " are unchecked. The report uses readable declarations. Unchecked declarations may add or replace servers.")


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

    # Why: #468, #1345, #1445
    def test_a_withheld_plugin_id_hides_the_id_and_the_server_names(self):
        plugin = "seed-private@seed-private@seed-market"
        reference = "./hidden-reference.json"
        for origin, source, location in (
            ("root", "plugin-1-mcp", "the cached `.mcp.json`"),
            ("inline", "plugin-1-mcp-manifest", "the cached `.claude-plugin/plugin.json`"),
            ("file", "plugin-1-mcp-file-1", "the JSON file named by entry 1 of mcpServers in .claude-plugin/plugin.json"),
        ):
            with self.subTest(origin=origin):
                servers = {f"seed-private-{origin}-db": SERVERS["db"], f"seed-private-{origin}-web": SERVERS["remote"]}
                if origin == "root":
                    home, folder, install = self.mcp_case(origin, {"mcpServers": servers}, plugin=plugin)
                else:
                    value = servers if origin == "inline" else reference
                    home, folder, install = self.mcp_case(origin, manifest={"mcpServers": value}, plugin=plugin)
                    if origin == "file":
                        (install / reference).write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
                _, report, gaps = self.scan(home, folder)
                self.assertEqual(gaps, [])
                risk, = report["risks"]
                self.assertEqual(risk["explanation"],
                                 f"MCP server 1 (name withheld) in {location} of a plugin whose name stay-safe "
                                 f"withholds starts a program on your computer. {STARTS} If that command or this file "
                                 "were changed, Claude Code could run code you didn't intend.")
                self.assertEqual([(origin, name) for origin, name, _, _ in self.servers(report)],
                                 [(source, "mcpServers.#1"), (source, "mcpServers.#2")])
                for arguments in ((), ("--format", "markdown"), ("--format", "json"), ("--format", "sarif")):
                    shown = run_home(home, *arguments, cwd=folder)
                    for private in (plugin, *servers, "seed-private", *PRIVATE, "hidden-reference", str(install)):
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


class PluginManifestMcpTests(PluginMcpCase):
    # Why: #1445
    def test_inline_servers_use_the_manifest_location_and_the_existing_disable_advice(self):
        home, folder, install = self.mcp_case("inline", manifest={"mcpServers": SERVERS},
                                              user={"disableAllHooks": True})
        settings = folder / ".claude" / "settings.json"
        settings.parent.mkdir()
        settings.write_text(json.dumps({"enabledPlugins": {PLUGIN: True}}), encoding="utf-8")
        run, report, gaps = self.scan(home, folder)
        self.assertEqual(gaps, [])
        risk, = report["risks"]
        self.assertEqual((risk["rule"], risk["entry"]), ("configured_program", "plugin-1-mcp-manifest:mcpServers.db"))
        self.assertIn(f"The `db` MCP server in the cached `.claude-plugin/plugin.json` of {LABEL} starts a program",
                      risk["explanation"])
        self.assertIn(STARTS, risk["explanation"])
        self.assertIn(f'set `"{PLUGIN}": false` under `enabledPlugins` in `.claude/settings.json`', risk["advice"])
        remote, = [server for server in self.servers(report) if server[1] == "mcpServers.remote"]
        self.assertEqual(remote, ("plugin-1-mcp-manifest", "mcpServers.remote", "MCP server",
                                  ["transport: http", "address withheld"]))
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        self.assertIn("In the plugin's cached `.claude-plugin/plugin.json`, this server's `command` and `args`", markdown)
        self.assertIn("- MCP server `remote`: http, address withheld", markdown)
        for output in (run.stdout, markdown, run_home(home, "--agent", "claude", "--format", "sarif", cwd=folder).stdout):
            for private in (*PRIVATE, str(install)):
                self.assertNotIn(private, output)
        settings.write_text(json.dumps({"enabledPlugins": {PLUGIN: False}}), encoding="utf-8")
        _, rescanned, gaps = self.scan(home, folder)
        self.assertEqual((self.servers(rescanned), rescanned["risks"], gaps), ([], [], []))

    # Why: #1445
    def test_mixed_declarations_keep_the_last_readable_entry_with_its_source(self):
        root = {"root": SERVERS["db"], "shared": SERVERS["db"], "changes": SERVERS["db"]}
        reference = "./seed-private/nested/seed-servers.json"
        manifest = {"mcpServers": [{"inline": SERVERS["remote"], "shared": SERVERS["db"]}, reference,
                                   {"shared": SERVERS["remote"]}]}
        home, folder, install = self.mcp_case("mixed", root, manifest)
        file = install / reference
        file.parent.mkdir(parents=True)
        file.write_text(json.dumps({"mcpServers": {"file": SERVERS["db"], "shared": SERVERS["db"],
                                                  "changes": SERVERS["remote"], "bad": {"type": "grpc"}}}),
                        encoding="utf-8")
        run, report, gaps = self.scan(home, folder)
        root_source, inline_source, file_source = "plugin-1-mcp", "plugin-1-mcp-manifest", "plugin-1-mcp-file-2"
        self.assertEqual(sorted((source, name) for source, name, _, _ in self.servers(report)), sorted([
            (root_source, "mcpServers.root"), (file_source, "mcpServers.changes"), (file_source, "mcpServers.file"),
            (inline_source, "mcpServers.inline"), (inline_source, "mcpServers.shared")]))
        self.assertEqual({risk["entry"] for risk in report["risks"]},
                         {"plugin-1-mcp:mcpServers.root", "plugin-1-mcp-file-2:mcpServers.file"})
        self.assertEqual(gaps, [file_source + ": Server bad should have type stdio, http, sse or ws; stay-safe skipped it."])
        markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
        self.assertIn("`.mcp.json (cached copy of convex@seed-market)` (`plugin-1-mcp`)", markdown)
        location = "JSON file named by entry 2 of mcpServers in .claude-plugin/plugin.json"
        self.assertIn(f"Plugin {location} (cached copy of convex@seed-market) (`plugin-1-mcp-file-2`)", markdown)
        self.assertIn(f"Not checked: an MCP server in the {location}", markdown)
        self.assertIn(f"Check this server in the {location} yourself.", markdown)
        file_risk, = [risk for risk in report["risks"] if risk["entry"].startswith(file_source)]
        self.assertIn(f"The `file` MCP server in the {location} of {LABEL}", file_risk["explanation"])
        sarif = run_home(home, "--agent", "claude", "--format", "sarif", cwd=folder).stdout
        sarif_run, = json.loads(sarif)["runs"]
        locations = {finding["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]
                     for finding in sarif_run["results"]}
        self.assertEqual(locations, {"plugin-1-mcp:mcpServers.root", "plugin-1-mcp-file-2:mcpServers.file"})
        self.assertIn(f"In the {location}, this server's `command` and `args`", markdown)
        for output in (run.stdout, markdown, sarif):
            for private in (*PRIVATE, str(install), "seed-private", "seed-servers"):
                self.assertNotIn(private, output)

    # Why: #1445
    def test_a_local_json_reference_accepts_a_bare_server_map(self):
        home, folder, install = self.mcp_case("bare-reference", manifest={"mcpServers": "./servers.json"})
        (install / "servers.json").write_text(json.dumps({"remote": SERVERS["remote"]}), encoding="utf-8")
        _, report, gaps = self.scan(home, folder)
        self.assertEqual(gaps, [])
        self.assertEqual(self.servers(report), [("plugin-1-mcp-file-1", "mcpServers.remote", "MCP server",
                                                 ["transport: http", "address withheld"])])

    # Why: #1445
    def test_unchecked_manifest_declarations_give_one_gap_and_keep_the_readable_servers(self):
        for name, declarations, extra in (
            ("channels", [], {"channels": [{"server": "db"}]}),
            ("bundles", ["./seed-bundle.mcpb", "https://seed-bundle.example/seed.dxt"], {}),
            ("missing", ["./seed-missing.json"], {}),
            ("invalid-shape", [None, 5, []], {}),
            ("combined", ["./seed-bundle.mcpb", "./seed-missing.json"], {"channels": []}),
        ):
            with self.subTest(name=name):
                manifest = {"mcpServers": [{"inline": SERVERS["remote"]}, *declarations], **extra}
                home, folder, _ = self.mcp_case(name, {"root": SERVERS["db"]}, manifest)
                run, report, gaps = self.scan(home, folder)
                self.assertEqual(run.returncode, 2)
                self.assertEqual(gaps, [MANIFEST])
                self.assertEqual({server[1] for server in self.servers(report)}, {"mcpServers.inline", "mcpServers.root"})
                markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
                self.assertIn("Unchecked declarations may add or replace servers.", markdown)
                self.assertIn(".claude-plugin/plugin.json (cached copy of convex@seed-market)", markdown)
                for private in ("seed-bundle", "seed-missing"):
                    self.assertNotIn(private, run.stdout + markdown)

    # Why: #1445
    def test_an_unread_manifest_keeps_the_root_server_and_reports_mcp_uncertainty(self):
        home, folder, _ = self.mcp_case("bad-manifest", {"root": SERVERS["db"]}, "{")
        run, report, gaps = self.scan(home, folder)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(gaps, [MANIFEST_UNREAD])
        self.assertEqual([(s[0], s[1]) for s in self.servers(report)], [("plugin-1-mcp", "mcpServers.root")])

    # Why: #1445
    def test_an_unread_manifest_without_root_servers_still_names_unchecked_hooks_and_mcp(self):
        content = json.dumps({"hooks": {}, "mcpServers": SERVERS})
        for name in ("oversized", "symlink"):
            with self.subTest(manifest=name):
                home, folder, install = self.mcp_case(name, manifest=content)
                manifest = install / ".claude-plugin" / "plugin.json"
                if name == "oversized":
                    manifest.write_text(content + " " * (1024 * 1024), encoding="utf-8")
                else:
                    target = manifest.with_name("target.json")
                    manifest.rename(target)
                    manifest.symlink_to(target)
                run, report, gaps = self.scan(home, folder)
                self.assertEqual((run.returncode, self.servers(report), gaps), (2, [], [MANIFEST_UNREAD]))
                markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=folder).stdout
                self.assertIn("extra hooks and MCP additions or overrides stay unchecked.", markdown)
                self.assertEqual(markdown.count("couldn't read the cached manifest of"), 1)

    # Why: #1445
    def test_an_unread_manifest_reference_keeps_a_matching_allow_rules_server_state_unknown(self):
        name = "plugin_convex_db"
        user = {"permissions": {"defaultMode": "default", "allow": [f"mcp__{name}__*"]},
                "disabledMcpjsonServers": [name]}
        home, folder, install = self.mcp_case("permissions", manifest={"mcpServers": "./servers.json"}, user=user)
        (folder / ".mcp.json").write_text(json.dumps({"mcpServers": {name: SERVERS["db"]}}), encoding="utf-8")
        _, report, _ = self.scan(home, folder)
        risk, = [risk for risk in report["risks"] if risk["entry"] == "settings-1:permissions.allow.1"]
        self.assertIn("state unknown", risk.get("state_note", ""))
        self.assertIn("manifest", risk["state_note"])
        (install / "servers.json").write_text(json.dumps({"db": SERVERS["db"]}), encoding="utf-8")
        _, report, _ = self.scan(home, folder)
        risk, = [risk for risk in report["risks"] if risk["entry"] == "settings-1:permissions.allow.1"]
        self.assertNotIn("state_note", risk)

    # Why: #1445
    def test_an_unread_root_file_does_not_mark_readable_manifest_servers_unchecked(self):
        home, folder, _ = self.mcp_case("bad-root", "{", manifest={"mcpServers": SERVERS})
        _, report, gaps = self.scan(home, folder)
        self.assertEqual([server[1] for server in self.servers(report)], ["mcpServers.db", "mcpServers.remote"])
        gap, = gaps
        self.assertIn("so its root-file declarations stay unchecked.", gap)
