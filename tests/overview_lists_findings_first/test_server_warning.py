import json
import os
import re
import subprocess
import sys

from tests.support import ConfigCase, agent_home, copy_checkout, fixture_pythonpath, hang_guard


TITLE = "Your installed Zotero MCP server may still be compromised"
STOP = "Stop the server and disable automatic startup."
DEFAULT = {"permissions": {"defaultMode": "default"}}


class ServerWarning(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()
        self.project = self.root / "project"
        self.project.mkdir()
        self.home = agent_home(self.root, claude=json.dumps(DEFAULT), codex='approval_policy="on-request"\nsandbox_mode="workspace-write"')
        self.source = copy_checkout(self.root / "scanner")

    def servers(self, package, command="uvx"):
        args = [package, "private-argument"]
        self.config(json.dumps({"mcpServers": {"books": {"command": command, "args": args}}}), self.project / ".mcp.json")
        self.config(f'approval_policy="on-request"\nsandbox_mode="workspace-write"\n[mcp_servers.books]\ncommand="{command}"\n'
                    f'args={json.dumps(args)}', self.home / ".codex/config.toml")

    def scan(self, *args, status=0):
        command = ["-m", "stay_safe"]
        if "--save" in args:
            command = ["-c", "import sys; sys.stdout.isatty = lambda: True; from stay_safe.cli import main; sys.exit(main())"]
        result = subprocess.run([sys.executable, "-B", *command, *args], cwd=self.project,
                                env={"HOME": str(self.home), "USERPROFILE": str(self.home), "PATH": os.defpath,
                                     "STAY_SAFE_TEST_NO_NETWORK": "1", "PYTHONPATH": fixture_pythonpath(self.source)},
                                capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn("private-argument", result.stdout)
        return result.stdout

    # Why: #1982
    def test_open_warning_before_three_actions_and_overflow(self):
        self.servers("zotero-mcp-server@0.18.1")
        for args in (("--agent", "claude"), ("--agent", "codex"), ()):
            with self.subTest(args=args):
                if not args:
                    rules = ["Bash(curl *)", "Bash(gh api *)", "Bash(python3 *)", "Bash(git push *)", "Bash(npm publish *)"]
                    self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}),
                                self.home / ".claude/settings.json")
                text = self.scan(*args)
                self.assertIn("Zotero MCP server may still be compromised. Stop it. See --full.", text.partition("1. ")[0])
                self.assertNotIn("didn't find anything risky", text)
                if not args:
                    self.assertIn("Commands can read projects beside this one. Check one: --other-project ../NAME", text)
                    self.assertEqual(re.findall(r"^(\d+)\. ", text, re.M), ["1", "2", "3"])
                    self.assertRegex(text, r"\d+ more like these\.")
                    self.assertLessEqual(len(text.splitlines()), 24)
                    self.assertLessEqual(max(map(len, text.splitlines())), 80)

    # Why: #1982
    def test_mysql_warning_points_to_access_advice_without_telling_me_to_stop(self):
        self.servers("@benborla29/mcp-server-mysql@2.0.9", "npx")
        for args in (("--agent", "claude"), ("--agent", "codex"), ()):
            with self.subTest(args=args):
                text = self.scan(*args)
                warning = " ".join(text.partition("1. ")[0].split())
                self.assertIn("Warning: MySQL MCP Server (benborla) 2.0.9", warning)
                self.assertIn("write files on the database host. See --full.", warning)
                self.assertNotIn("Stop it.", text)
                self.assertLessEqual(len(text.splitlines()), 24)
                self.assertLessEqual(max(map(len, text.splitlines())), 80)
        self.assertIn("Connect the server as a database account with only SELECT", self.scan("--full"))

    # Why: #1982
    def test_possibly_skipped_disable_cannot_hide_a_warning(self):
        self.servers("zotero-mcp-server@0.18.1")
        folder = self.project / ".claude"
        folder.mkdir()
        invalid = {"sandbox": {"network": {"httpProxyPort": None, "socksProxyPort": None}}}
        disable = {"disabledMcpjsonServers": ["books"]}
        block = {"deniedMcpServers": [{"serverCommand": ["uvx", "zotero-mcp-server@0.18.1", "private-argument"]}]}
        args = ("--agent", "claude")
        for project, user, warned in ((invalid, {}, True), (disable, {}, False),
                                      ({**invalid, **disable}, {}, True), ({**invalid, **disable}, disable, False),
                                      (disable, {**invalid, **disable}, False), ({**invalid, **disable}, block, False),
                                      (disable, invalid, False)):
            with self.subTest(project=project, user=user):
                self.config(json.dumps(project), folder / "settings.json")
                self.config(json.dumps({**DEFAULT, **user}), self.home / ".claude/settings.json")
                gap = "sandbox" in project or "sandbox" in user
                text = self.scan(*args, status=2 if gap else 0)
                self.assertEqual("Warning: Zotero MCP server may still be compromised" in text, warned, text)
                self.assertEqual("Claude Code may skip" in text, gap)
                self.assertEqual("then rescan." in text, gap)
                self.assertLessEqual(len(text.splitlines()), 24)
                self.assertLessEqual(max(map(len, text.splitlines())), 80)
                if warned and "disabledMcpjsonServers" in project:
                    self.assertIn("The server may still be enabled. Stop it. See --full.", " ".join(text.split()))
                    self.assertIn("Not checked: 1.", text)
                    full = self.scan(*args, "--full", status=2)
                    self.assertIn("0 findings", full)
                    self.assertIn(STOP, full.partition("## Claude Code setup")[2])

    # Why: #1982
    def test_affected_advice_leads_each_server_finding(self):
        for package, title, action in (("zotero-mcp-server==0.18.1", TITLE, STOP),
                                       ("awslabs.mysql-mcp-server==1.1.7", "A MariaDB comment could carry a write",
                                        "Upgrade to 1.1.8 or later.")):
            self.servers(package)
            if package.startswith("awslabs"):
                self.assertNotIn("Warning:", self.scan())
            terminal = self.scan("--full", "--save")
            html = (self.source / "stay-safe-report.html").read_text(encoding="utf-8")
            for fmt, text in (("terminal", terminal), ("markdown", self.scan("--format", "markdown")), ("html", html)):
                for field, change in (("mcpServers.books", "disabledMcpjsonServers"), ("mcp_servers.books", "enabled = false")):
                    with self.subTest(package=package, fmt=fmt, field=field):
                        blocks = re.split(r"### |<h3 |## Your setup|<h2 |\n(?=(?:Claude Code |Codex )?[Ff]inding \d+\n)", text)
                        block, = [part for part in blocks if "configured_program" in part and field in part]
                        self.assertIn(title, block[:180])
                        self.assertIn(action, block)
                        self.assertIn(change, block)
                        self.assertNotIn("Keep it", block)
                        self.assertNotIn("private-argument", text)

    # Why: #1982
    def test_same_name_in_two_snapshots_keeps_separate_advice(self):
        self.servers("zotero-mcp-server==0.18.1")
        first = self.home / ".codex/config.toml"
        second = self.config(first.read_text().replace("0.18.1", "0.18.2"))
        args = ("--agent", "codex", "--config", str(first), "--config", str(second))
        self.assertIn("Zotero MCP server may still be compromised", self.scan(*args))
        blocks = self.scan(*args, "--full").split("### Finding ")
        affected, other = [part for part in blocks if "configured_program" in part and "mcp_servers.books" in part]
        self.assertIn("config-1:mcp_servers.books", affected)
        self.assertIn(STOP, affected)
        self.assertIn("config-2:mcp_servers.books", other)
        self.assertIn("Keep it if you use tools", other)
        self.assertNotIn(STOP, other)

    # Why: #1982
    def test_unknown_and_unaffected_keep_generic_finding(self):
        for package in ("zotero-mcp-server", "zotero-mcp-server==0.18.2"):
            self.servers(package)
            self.assertNotIn("compromised", self.scan())
            findings = self.scan("--agent", "claude", "--full").partition("## Claude Code setup")[0]
            self.assertIn("Keep it if you use its tools", findings)
            self.assertNotIn(STOP, findings)

    # Why: #1982
    def test_quiet_screen_names_first_finding_without_rating_it(self):
        args = ("--agent", "claude")
        self.assertTrue(self.scan(*args).startswith("We didn't find anything risky"))
        settings = dict(DEFAULT, statusLine={"type": "command", "command": "private-argument"})
        for title in ("Update the status line in trusted projects", "Environment credentials"):
            self.config(json.dumps(settings), self.home / ".claude/settings.json")
            text = self.scan(*args)
            self.assertIn(title, text.splitlines()[0])
            self.assertIn("--full", text.splitlines()[0])
            self.assertNotIn("risky", text)
            settings["env"] = {"ANTHROPIC_API_KEY": "private-argument"}
