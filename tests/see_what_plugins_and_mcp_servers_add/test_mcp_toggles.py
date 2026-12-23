import json

from tests.support import without_bold, with_claude_finding_titles
from tests.support import ConfigCase, agent_home, run_home

PLUGIN = "convex@seed-market"
SETTINGS = {"permissions": {"defaultMode": "default"}, "enabledPlugins": {PLUGIN: True}}
USER_SERVER = {"command": "npx", "args": ["-y", "./seed-user-package"], "env": {"SEED_TOKEN": "seed-user-token"}}
LOCAL_SERVER = {"command": "node", "args": ["seed-local-script.js"]}
VAULT = {"type": "http", "url": "https://seed-vault.example/mcp", "headersHelper": "~/bin/seed-get-token.sh"}
PLUGIN_SERVER = {"command": "seed-db-server", "args": ["--token", "seed-secret"]}
PRIVATE = ("seed-user-package", "seed-user-token", "seed-local-script", "seed-vault.example", "seed-get-token",
           "seed-db-server", "seed-secret")
SERVER_ENTRIES = {"user": "user-mcp:mcpServers.github", "local": "local-mcp:mcpServers.localgh",
                  "helper": "local-mcp:mcpServers.vault", "plugin": "plugin-1-mcp:mcpServers.db"}
DISABLED = "disabled for this project by disabledMcpServers in ~/.claude.json"
COMPUTER_USE = "local-mcp:computer-use"


class McpToggleCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()

    def toggle_case(self, name, **lists):
        root = self.root / name
        root.mkdir()
        home = agent_home(root, claude=json.dumps(SETTINGS))
        plugins = home / ".claude" / "plugins"
        install = plugins / "cache" / "seed-market" / "convex" / "1.0.0"
        install.mkdir(parents=True)
        (plugins / "installed_plugins.json").write_text(
            json.dumps({"plugins": {PLUGIN: [{"scope": "user", "installPath": str(install)}]}}), encoding="utf-8")
        (install / ".mcp.json").write_text(json.dumps({"mcpServers": {"db": PLUGIN_SERVER}}), encoding="utf-8")
        folder = root / "work"
        folder.mkdir()
        entry = {"mcpServers": {"localgh": LOCAL_SERVER, "vault": VAULT}, **lists}
        (home / ".claude.json").write_text(json.dumps({
            "mcpServers": {"github": USER_SERVER},
            "projects": {str(folder.resolve()): entry,
                         "/seed-other-project": {"disabledMcpServers": ["github", "localgh", "plugin:convex:db"],
                                                 "enabledMcpServers": ["computer-use"]}}}), encoding="utf-8")
        return home, folder

    def scan(self, home, folder, *arguments):
        return run_home(home, "--agent", "claude", *arguments, cwd=folder)

    def report(self, home, folder):
        run = self.scan(home, folder, "--format", "json")
        return run, json.loads(run.stdout)

    def catalog(self, report):
        return {entry["id"]: entry["observations"] for entry in report["catalog"]}

    def program_findings(self, report):
        return sorted(risk["entry"] for risk in report["risks"] if risk["rule"] == "configured_program")

    def toggle_gaps(self, report):
        return [gap for gap in report["inspection_gaps"] if "McpServers" in gap]

    def outputs(self, home, folder):
        return [self.scan(home, folder, *arguments).stdout
                for arguments in ((), ("--format", "json"), ("--format", "sarif"))]


class McpToggleTests(McpToggleCase):
    # Why: #482
    def test_a_project_with_neither_list_reports_each_server_as_on_even_when_other_projects_have_lists(self):
        home, folder = self.toggle_case("neither")
        _, report = self.report(home, folder)
        self.assertEqual(self.toggle_gaps(report), [])
        self.assertEqual(self.program_findings(report), sorted(SERVER_ENTRIES.values()))
        catalog = self.catalog(report)
        self.assertNotIn(COMPUTER_USE, catalog)
        for entry in SERVER_ENTRIES.values():
            self.assertNotIn(DISABLED, catalog[entry])
        self.assertNotIn("disabled for this project", self.scan(home, folder).stdout)

    # Why: #482
    def test_computer_use_in_enabled_mcp_servers_is_a_finding_in_markdown_and_json(self):
        home, folder = self.toggle_case("computer-use", enabledMcpServers=["computer-use"])
        _, report = self.report(home, folder)
        self.assertEqual(self.toggle_gaps(report), [])
        risk, = [risk for risk in report["risks"] if risk["entry"] == COMPUTER_USE]
        explanation = risk["explanation"]
        for words in ("turns on the built-in `computer-use` MCP server", "`~/.claude.json`", "see your screen",
                      "click", "type", "macOS", "interactive", "each app"):
            self.assertIn(words, explanation)
        self.assertIn("/mcp", risk["advice"])
        self.assertEqual(self.catalog(report)[COMPUTER_USE],
                         ["built-in, off by default", "enabled for this project by enabledMcpServers in ~/.claude.json"])
        self.assertEqual(self.program_findings(report), sorted(SERVER_ENTRIES.values()))
        markdown = self.scan(home, folder, "--format", "markdown").stdout
        title = explanation.split(". ")[0] + "."
        self.assertIn(without_bold(f"**{title}**"), without_bold(with_claude_finding_titles(markdown)))
        self.assertIn("- Built-in MCP server `computer-use`: off by default, enabled for this project by "
                      "`enabledMcpServers` in `~/.claude.json`\n", markdown)

    # Why: #482
    def test_user_local_and_plugin_servers_in_disabled_mcp_servers_are_listed_as_disabled_with_no_program_finding(self):
        home, folder = self.toggle_case("disabled", disabledMcpServers=["github", "localgh", "vault",
                                                                        "plugin:convex:db"])
        _, report = self.report(home, folder)
        self.assertEqual(self.toggle_gaps(report), [])
        self.assertEqual(self.program_findings(report), [])
        catalog = self.catalog(report)
        for entry in SERVER_ENTRIES.values():
            with self.subTest(entry):
                self.assertEqual(catalog[entry][-1], DISABLED)
        markdown = self.scan(home, folder).stdout
        for name in ("github", "localgh", "vault", "db"):
            self.assertRegex(markdown, rf"- MCP server `{name}`: [^\n]*, disabled for this project by "
                                       r"`disabledMcpServers` in `~/\.claude\.json`\n")
        for output in self.outputs(home, folder) + [markdown]:
            for private in PRIVATE:
                self.assertNotIn(private, output)

    # Why: #482
    def test_a_plugin_server_named_without_its_plugin_scope_stays_on(self):
        home, folder = self.toggle_case("bare-plugin-name", disabledMcpServers=["db", "plugin:other:db"])
        _, report = self.report(home, folder)
        self.assertIn(SERVER_ENTRIES["plugin"], self.program_findings(report))
        self.assertNotIn(DISABLED, self.catalog(report)[SERVER_ENTRIES["plugin"]])

    # Why: #482
    def test_a_listed_server_in_enabled_mcp_servers_and_computer_use_in_disabled_mcp_servers_get_the_ignored_note(self):
        home, folder = self.toggle_case("wrong-list", enabledMcpServers=["github", "plugin:convex:db"],
                                        disabledMcpServers=["computer-use"])
        _, report = self.report(home, folder)
        self.assertEqual(self.toggle_gaps(report), [])
        self.assertEqual(self.program_findings(report), sorted(SERVER_ENTRIES.values()))
        self.assertNotIn(COMPUTER_USE, [risk["entry"] for risk in report["risks"]])
        catalog = self.catalog(report)
        ignored = "listed in {} in ~/.claude.json, which Claude Code ignores for this server"
        self.assertEqual(catalog[SERVER_ENTRIES["user"]][-1], ignored.format("enabledMcpServers"))
        self.assertEqual(catalog[SERVER_ENTRIES["plugin"]][-1], ignored.format("enabledMcpServers"))
        self.assertEqual(catalog[COMPUTER_USE], ["built-in, off by default", ignored.format("disabledMcpServers")])
        markdown = self.scan(home, folder).stdout
        self.assertIn("- Built-in MCP server `computer-use`: off by default, listed in `disabledMcpServers` in "
                      "`~/.claude.json`, which Claude Code ignores for this server\n", markdown)

    # Why: #482
    def test_an_unknown_name_in_enabled_mcp_servers_gives_one_gap_and_withholds_an_unshareable_name(self):
        home, folder = self.toggle_case("unknown", enabledMcpServers=["seed-unknown", "sk-seed-secret-name",
                                                                      "computer-use"])
        _, report = self.report(home, folder)
        gap, = self.toggle_gaps(report)
        self.assertTrue(gap.startswith("local-mcp: "), gap)
        for words in ("enabledMcpServers", "~/.claude.json", "seed-unknown", "built-in", "off by default"):
            self.assertIn(words, gap)
        self.assertIn(COMPUTER_USE, [risk["entry"] for risk in report["risks"]])
        markdown = self.scan(home, folder).stdout
        self.assertIn("seed-unknown", markdown)
        for output in self.outputs(home, folder) + [markdown]:
            self.assertNotIn("sk-seed-secret-name", output)

    # Why: #482
    def test_a_list_of_the_wrong_type_gives_one_gap_naming_its_key_and_changes_no_server(self):
        cases = {"enabled not a list": {"enabledMcpServers": "computer-use"},
                 "enabled with a number": {"enabledMcpServers": ["computer-use", 1]},
                 "disabled not a list": {"disabledMcpServers": {"github": True}},
                 "disabled with a number": {"disabledMcpServers": ["github", None]}}
        for label, lists in cases.items():
            with self.subTest(label):
                home, folder = self.toggle_case(label.replace(" ", "-"), **lists)
                _, report = self.report(home, folder)
                gap, = self.toggle_gaps(report)
                key, = lists
                self.assertTrue(gap.startswith("local-mcp: "), gap)
                self.assertIn(key, gap)
                self.assertIn("~/.claude.json", gap)
                self.assertEqual(self.program_findings(report), sorted(SERVER_ENTRIES.values()))
                self.assertNotIn(COMPUTER_USE, self.catalog(report))
                self.assertIn(f"`{key}`", self.scan(home, folder).stdout)

    # Why: #905, #903
    def test_user_and_plugin_header_gaps_keep_their_servers_switch_state(self):
        for off in ([], ["vault", "plugin:convex:db"]):
            with self.subTest(off=off):
                home, folder = self.toggle_case("off" if off else "on", disabledMcpServers=off)
                account = home / ".claude.json"
                data = json.loads(account.read_text("utf-8"))
                data["mcpServers"] = {"vault": VAULT, "active": VAULT}
                data["projects"][str(folder.resolve())]["mcpServers"] = {}
                account.write_text(json.dumps(data), encoding="utf-8")
                plugin, = (home / ".claude/plugins/cache").rglob(".mcp.json")
                plugin.write_text(json.dumps({"db": VAULT}), encoding="utf-8")
                run, report = self.report(home, folder)
                self.assertEqual(run.returncode, 2)
                gaps = [gap for gap in report["inspection_gaps"] if "headersHelper" in gap]
                self.assertTrue(any("Server active sets headersHelper" in gap for gap in gaps))
                for name, entry in (("vault", "user-mcp:mcpServers.vault"), ("db", SERVER_ENTRIES["plugin"])):
                    self.assertEqual(DISABLED in self.catalog(report)[entry], bool(off))
                    gap, = [gap for gap in gaps if f"Server {name} sets headersHelper" in gap]
                    note = report.get("gap_notes", {}).get(gap, "")
                    self.assertEqual("turned off for this project" in note, bool(off))
                self.assertNotIn("Server active", str(report.get("gap_notes", {})))
                self.assertNotIn("seed-get-token", run.stdout)

    # Why: #905, #903
    def test_claude_skips_configured_computer_use_even_when_the_builtin_is_on(self):
        for scope in ("user", "local", "project"):
            for enabled in (False, True):
                with self.subTest(scope=scope, enabled=enabled):
                    home, folder = self.toggle_case(f"{scope}-{enabled}",
                                                    enabledMcpServers=["computer-use"] if enabled else [])
                    account = home / ".claude.json"
                    data = json.loads(account.read_text("utf-8"))
                    configured = {"computer-use": USER_SERVER}
                    if scope == "project":
                        (folder / ".mcp.json").write_text(json.dumps({"mcpServers": configured}), encoding="utf-8")
                    else:
                        owner = data if scope == "user" else data["projects"][str(folder.resolve())]
                        owner["mcpServers"].update(configured)
                        account.write_text(json.dumps(data), encoding="utf-8")
                    _, report = self.report(home, folder)
                    source = "mcp-1" if scope == "project" else f"{scope}-mcp"
                    key = f"{source}:mcpServers.computer-use"
                    self.assertIn(key, self.program_findings(report))
                    self.assertIn(SERVER_ENTRIES["user"], self.program_findings(report))
                    risk, = [r for r in report["risks"] if r["entry"] == key]
                    self.assertRegex(risk.get("state_note", ""), "skipped by Claude Code.*reserved")
                    entry, = [e for e in report["catalog"] if e["id"] == key]
                    self.assertEqual(entry["state_note"], risk["state_note"])
                    self.assertEqual(entry["observations"], risk["configured_evidence"])
                    self.assertEqual([r["entry"] for r in report["risks"] if r["rule"] == "computer_use"],
                                     [COMPUTER_USE] if enabled else [])
                    text = self.scan(home, folder).stdout
                    self.assertIn(risk["state_note"], text)
                    self.assertIn("MCP server `computer-use`: stdio, starts", text)
                    self.assertEqual("start the servers in `.mcp.json` without asking" in text, scope == "project")

    # Why: #917
    def test_reserved_names_explain_how_to_rename_beside_existing_program_warnings_and_header_gaps(self):
        cases = (("workspace", "workspace-custom", True),
                 ("claude-in-chrome", "claude-in-chrome-custom", True),
                 ("Claude Preview", "Claude_Preview", False),
                 ("Claude Browser", "Claude_Browser", False))
        for scope in ("user", "local", "project"):
            home, folder = self.toggle_case(scope, enabledMcpServers=["computer-use"])
            account = home / ".claude.json"
            config = json.loads(account.read_text("utf-8"))
            owner = config["projects"][str(folder.resolve())] if scope == "local" else config
            source = "mcp-1" if scope == "project" else f"{scope}-mcp"
            for reserved, ordinary, shareable in cases:
                for kind, server in (("stdio", USER_SERVER), ("headersHelper", VAULT)):
                    for name in (ordinary, reserved):
                        with self.subTest(scope=scope, name=name, kind=kind):
                            servers = {name: server, "active": LOCAL_SERVER}
                            if scope == "project":
                                path, data = folder / ".mcp.json", {"mcpServers": servers}
                            else:
                                owner["mcpServers"] = servers
                                path, data = account, config
                            path.write_text(json.dumps(data), encoding="utf-8")

                            raw, report = self.report(home, folder)
                            markdown = self.scan(home, folder)
                            sarif = self.scan(home, folder, "--format", "sarif")
                            for output in (raw.stdout, markdown.stdout, sarif.stdout):
                                for secret in (*PRIVATE, *((reserved,) if name == reserved and not shareable else ())):
                                    self.assertNotIn(secret, output)

                            shown = shareable or name == ordinary
                            key = f"{source}:mcpServers." + (name if shown else "#1")
                            label = name if shown else "1 (name withheld)"
                            catalog = {entry["id"]: entry for entry in report["catalog"]}
                            risks = {risk["entry"]: risk for risk in report["risks"]}
                            active = risks[f"{source}:mcpServers.active"]
                            self.assertEqual(active["rule"], "configured_program")
                            self.assertIn("starts `node`", active["explanation"])
                            self.assertNotIn("state_note", active)
                            self.assertEqual(risks[COMPUTER_USE]["rule"], "computer_use")
                            self.assertNotIn("state_note", risks[COMPUTER_USE])

                            note = catalog[key].get("state_note", "")
                            if kind == "stdio" or scope == "local":
                                risk = risks[key]
                                self.assertEqual(risk["rule"], "configured_program")
                                self.assertIn("starts `npx`" if kind == "stdio" else "headersHelper", risk["explanation"])
                                self.assertEqual(risk.get("state_note", ""), note)
                            else:
                                gap, = [g for g in report["inspection_gaps"] if f"Server {label} sets headersHelper" in g]
                                expected = note
                                if scope == "project" and name == ordinary:
                                    expected = ("The account file records no trust mark for this project. Without exact-folder trust, "
                                                "Claude Code holds `headersHelper` until you accept the interactive workspace trust "
                                                "dialog naming its source. In an untrusted folder, `claude -p` and SDK sessions skip "
                                                "the helper and print a warning. If the server connects before exact-folder trust, "
                                                "it uses its static `headers` alone.")
                                    self.assertIn(expected, markdown.stdout)
                                    self.assertIn(expected, sarif.stdout)
                                self.assertEqual(report.get("gap_notes", {}).get(gap, ""), expected)
                            if name == reserved:
                                self.assertRegex(note, r"skipped by Claude Code.*reserved.*[Rr]ename")
                                self.assertIn(note, markdown.stdout)
                                self.assertIn(note, sarif.stdout)
                            else:
                                self.assertEqual(note, "")
                                self.assertNotIn("Configured server skipped", markdown.stdout)
                                self.assertNotIn("Configured server skipped", sarif.stdout)

    # Why: #917
    def test_an_allowance_keeps_its_warning_without_inheriting_a_reserved_definition_skip(self):
        home = agent_home(self.root, claude="{}")
        folder = self.root / "work"
        folder.mkdir()
        cases = (
            ("workspace", ("workspace",), True),
            ("workspace", ("workspace-custom",), True),
            ("Claude_Preview", ("Claude Preview",), True),
            ("Claude_Preview", ("Claude_Preview",), False),
            ("Claude_Preview", ("Claude Preview", "Claude_Preview"), False),
        )
        for tool, names, unknown in cases:
            with self.subTest(tool=tool, names=names):
                settings = {"permissions": {"defaultMode": "default", "allow": [f"mcp__{tool}"]}}
                (home / ".claude/settings.json").write_text(json.dumps(settings), encoding="utf-8")
                account = {"mcpServers": dict.fromkeys(names, USER_SERVER), "projects": {str(folder.resolve()): {}}}
                (home / ".claude.json").write_text(json.dumps(account), encoding="utf-8")
                raw, report = self.report(home, folder)
                markdown = self.scan(home, folder)
                self.assertEqual((raw.returncode, markdown.returncode), (0, 0))

                warnings = report["risks"]
                allowance, = [risk for risk in warnings if risk["rule"] == "approved_mcp_tools"]
                self.assertEqual(allowance["entry"], "settings-1:permissions.allow.1")
                self.assertIn(f"`{tool}`", allowance["explanation"])
                heading = f"### Claude Code finding {warnings.index(allowance) + 1}\n"
                body = markdown.stdout.split(heading)[1].split("\n---\n")[0].split("\n## ")[0]
                note = "Server state unknown. No matching definition was found in the files checked."
                self.assertEqual(allowance.get("state_note", ""), note if unknown else "")
                self.assertEqual(note in body, unknown)
                self.assertNotIn("Rename your configured server", body)
                programs = [risk for risk in warnings if risk["rule"] == "configured_program"]
                self.assertEqual(len(programs), len(names))
                self.assertEqual(sum("Rename your configured server" in risk.get("state_note", "") for risk in programs),
                                 int("workspace" in names or "Claude Preview" in names))
