import json
from pathlib import PureWindowsPath
from unittest.mock import patch

from stay_safe import mcp_advisories

from tests.nothing_in_my_setup_changes.process_support import setup_with_programs, trapped_run
from tests.support import FIRST, REPORT, ROOT, ConfigCase, agent_home, section, with_claude_finding_titles

CODEX = ("Your `PreToolUse` hooks can start a program on your computer.",
         "Your `github` MCP server can start a program on your computer.",
         "Your `notify` setting can start a program on your computer.")
CLAUDE = ("The `files` MCP server in `.mcp.json` starts a program on your computer.",
          "runs a command hook on your computer: on `SessionStart`",
          "can run the command from your user settings to update your status line.")
TOKEN_SERVER = '\n[mcp_servers.tracker]\nurl = "https://seed-tracker-host.example/mcp"\n' \
               'http_headers = { Authorization = "Bearer seed-token" }\n'
WORKSPACE = ('approval_policy = "on-request"\nsandbox_mode = "workspace-write"\nnotify = ["seed-notify-program"]\n'
             '[sandbox_workspace_write]\nwritable_roots = [%s]\n')
PROGRAM_ENTRIES = {"config-1:hooks.PreToolUse", "config-1:mcp_servers.github", "config-1:notify"}


def markdown(*texts):
    return lambda output: [text for text in texts if text not in output]


def json_programs(output):
    entries = {risk["entry"] for risk in json.loads(output)["risks"] if risk["rule"] == "configured_program"}
    return sorted(PROGRAM_ENTRIES - entries)


def sarif_programs(output):
    results = json.loads(output)["runs"][0]["results"]
    entries = {logical["fullyQualifiedName"] for item in results if item["ruleId"] == "configured_program"
               for location in item["locations"] for logical in location["logicalLocations"]}
    return sorted(PROGRAM_ENTRIES - entries)


class StartsNoProgramTests(ConfigCase):
    def test_codex_and_claude_code_scans_rules_save_and_check_env_start_no_program(self):
        self.require_no_system_folder()
        home, project, rules, checkout = setup_with_programs(self.root)
        cases = [
            ("Codex scan", ["--agent", "codex"], 2, CODEX),
            ("Claude Code scan", ["--agent", "claude"], 0, CLAUDE),
            ("rules file", ["--rules", str(rules)], 0, ("rules-1:prefix_rule.1",)),
            ("both agents, saved", ["--save"], 2, CODEX + CLAUDE + ("Saved the formatted report. Open it with: ",)),
            ("environment names", ["--check-env"], 0, ("This command received GH_TOKEN.",)),
        ]
        for number, (name, args, status, shown) in enumerate(cases):
            with self.subTest(run=name):
                run, record = trapped_run(checkout, home, project, self.root / f"record-{number}.json", *args,
                                          env={"GH_TOKEN": "fixture-value"})
                self.assertEqual(record, {"started": [], "status": status}, run.stderr)
                for text in shown:
                    self.assertIn(text, run.stdout)
        self.assertTrue((checkout / REPORT).is_file())

    # Why: #922
    def test_scanning_an_unpinned_lookalike_package_starts_no_program_or_network_lookup(self):
        self.require_no_system_folder()
        home, project, _, checkout = setup_with_programs(self.root)
        servers = {"files": {"command": "npx", "args": ["-y", "@anthropic/mcp-github"],
                             "env": {"GITHUB_TOKEN": "seed-mcp-token"}}}
        (project / ".mcp.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
        run, record = trapped_run(checkout, home, project, self.root / "mcp-record.json", "--agent", "claude",
                                  forbid_network=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(record, {"started": [], "status": 0}, run.stderr)
        self.assertIn("npm:@anthropic/mcp-github", run.stdout)

    # Why: #1038
    def test_catalog_read_only_check_starts_no_program_and_makes_no_network_lookup(self):
        self.require_no_system_folder()
        home, project, _, checkout = setup_with_programs(self.root)
        servers = {"db": {"command": "npx", "args": ["@supabase/mcp-server-supabase", "--read-only"]}}
        (project / ".mcp.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
        run, record = trapped_run(checkout, home, project, self.root / "read-only-record.json",
                                  "--agent", "claude", forbid_network=True)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertEqual(record, {"started": [], "status": 0})
        self.assertIn("This config turns on read-only mode with `--read-only`.", run.stdout)

    # Why: #1143
    def test_selected_advisory_rejects_windows_shares_before_reading(self):
        for selected in (r"\\fixture-host\share\advisories.json", "//fixture-host/share/advisories.json"):
            with self.subTest(selected=selected), patch.object(mcp_advisories, "Path", PureWindowsPath), \
                    patch.object(mcp_advisories.chalkbadger_data, "read", return_value=b"{}") as read:
                advisories, gaps = mcp_advisories.load(selected)
                read.assert_not_called()
                self.assertEqual(advisories, {})
                self.assertEqual(gaps, ("Local MCP advisories: select a local file. "
                                        "The local advisory check was incomplete.",))

    # Why: #1482
    def test_extended_windows_shares_and_non_drive_paths_stop_before_reading(self):
        for selected in (r"\\?\UNC\fixture-host\share\local.json", "//?/UNC/fixture-host/share/local.json",
                         r"\\.\C:\local.json", r"\\?\GLOBALROOT\Device\local.json",
                         r"\\?\C:local.json", r"\\?\1:\local.json", r"\\?\é:\local.json"):
            with self.subTest(selected=selected), patch.object(mcp_advisories, "Path", PureWindowsPath), \
                    patch.object(mcp_advisories.chalkbadger_data, "read", return_value=b"{}") as read:
                advisories, gaps = mcp_advisories.load(selected)
                read.assert_not_called()
                self.assertEqual(advisories, {})
                self.assertEqual(gaps, ("Local MCP advisories: select a local file. "
                                        "The local advisory check was incomplete.",))

    # Why: #1143
    def test_selected_advisory_starts_no_program_and_uses_no_network(self):
        self.require_no_system_folder()
        package = "fixture-mcp"
        command = {"command": "npx", "args": [package + "@1.0.0"]}
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}',
                          codex='approval_policy="on-request"\nsandbox_mode="read-only"\n'
                                '[mcp_servers.fixture]\ncommand="npx"\nargs=["fixture-mcp@1.0.0"]\n')
        (self.root / ".mcp.json").write_text(json.dumps({"mcpServers": {"fixture": command}}), encoding="utf-8")
        source = "https://advisories.example/TEST-2026-003"
        data = {"npm:fixture-mcp": {"warnings": [{"id": "TEST-2026-003", "affected": "<2.0.0",
                                                 "fixed": "2.0.0", "source": source,
                                                 "checked": "2026-12-25", "summary": "A test advisory."}]}}
        selected = self.root / "advisories.json"
        selected.write_text(json.dumps(data), encoding="utf-8")
        run, record = trapped_run(ROOT, home, self.root, self.root / "advisory-record.json",
                                  "--agent", "codex", "--agent", "claude", "--format", "json",
                                  "--mcp-advisories", str(selected), forbid_network=True)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertEqual(record, {"started": [], "status": 0})
        reports = json.loads(run.stdout)["reports"]
        self.assertEqual({report["harness"] for report in reports}, {"Codex", "Claude Code"})
        for report in reports:
            self.assertTrue(any(source in risk["explanation"] for risk in report["risks"]))

    # Why: #1110
    def test_default_scan_reports_the_bundled_git_advisory_without_a_network_lookup(self):
        self.require_no_system_folder()
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        servers = {"git": {"command": "uvx", "args": ["mcp-server-git==2026.11.4"]}}
        (self.root / ".mcp.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
        run, record = trapped_run(ROOT, home, self.root, self.root / "git-record.json", forbid_network=True)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertEqual(record, {"started": [], "status": 0})
        self.assertIn("https://github.com/modelcontextprotocol/servers/security/advisories/GHSA-6hqx-gqrx-c5r2",
                      run.stdout)
        self.assertIn("Point the server only at repositories you trust.", run.stdout)

    # Why: #1151
    def test_default_scan_reports_git_docker_guidance_without_running_a_program_or_using_network(self):
        self.require_no_system_folder()
        home = agent_home(self.root, codex='approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
                          'shell_environment_policy.inherit = "none"\nfeatures.apps = false\n'
                          '\n[mcp_servers.git]\ncommand = "docker"\n'
                          'args = ["run", "docker.io/mcp/git"]\n',
                          claude='{"permissions":{"defaultMode":"default"}}')
        servers = {"git": {"command": "docker", "args": ["run", "mcp/git"]}}
        (self.root / ".mcp.json").write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
        run, record = trapped_run(ROOT, home, self.root, self.root / "git-docker-record.json", forbid_network=True)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertEqual(record, {"started": [], "status": 0})
        report = with_claude_finding_titles(run.stdout)
        for heading in ("Findings", "Claude Code findings"):
            self.assertIn("treats every repository you mount into it as trusted.", section(report, heading))

    # Why: #937
    def test_selected_files_workspace_header_check_json_and_sarif_start_no_program(self):
        self.require_no_system_folder()
        physical = self.root / "physical-temp"
        physical.mkdir()
        alias = self.root / "temp-alias"
        alias.symlink_to(physical, target_is_directory=True)
        home, project, _, checkout = setup_with_programs(alias)
        home = home.resolve()
        workspace = project.resolve()
        (project / "team.toml").write_text(FIRST + TOKEN_SERVER, encoding="utf-8")
        (project / "workspace.toml").write_text(WORKSPACE % json.dumps(str(workspace / ".codex")), encoding="utf-8")
        claude_user = home / ".claude" / "settings.json"
        cases = [
            ("Codex file", ["--config", "team.toml"], 2, markdown(*CODEX)),
            ("Claude Code file", ["--agent", "claude", "--config", str(claude_user)], 0,
             markdown("Hook 1 can block or change a matching tool call",
                      "Claude Code can run the selected file’s command to update your status line.")),
            ("workspace", ["--config", "workspace.toml", "--workspace", str(workspace)], 2,
             markdown("Your config lists the project's `.codex` directory as writable.",
                      "Your `notify` setting can start a program on your computer.")),
            ("header check", ["--config", "team.toml", "--check-header-credentials"], 2,
             markdown("Sharing this file would also share the bearer token configured for `tracker`.", *CODEX)),
            ("JSON", ["--agent", "codex", "--format", "json"], 2, json_programs),
            ("SARIF", ["--config", "team.toml", "--format", "sarif"], 2, sarif_programs),
        ]
        for number, (name, args, status, missing) in enumerate(cases):
            with self.subTest(run=name):
                run, record = trapped_run(checkout, home, project, self.root / f"options-{number}.json", *args)
                self.assertEqual(record, {"started": [], "status": status}, run.stderr)
                self.assertEqual(missing(run.stdout), [])
