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

    def servers(self, package):
        args = [package, "private-argument"]
        self.config(json.dumps({"mcpServers": {"books": {"command": "uvx", "args": args}}}), self.project / ".mcp.json")
        self.config('approval_policy="on-request"\nsandbox_mode="workspace-write"\n[mcp_servers.books]\ncommand="uvx"\n'
                    f'args={json.dumps(args)}', self.home / ".codex/config.toml")

    def scan(self, *args):
        result = subprocess.run([sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.project,
                                env={"HOME": str(self.home), "USERPROFILE": str(self.home), "PATH": os.defpath,
                                     "STAY_SAFE_TEST_NO_NETWORK": "1", "PYTHONPATH": fixture_pythonpath(self.source)},
                                capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("private-argument", result.stdout)
        return result.stdout

    # Why: #1982
    def test_open_warning_before_three_actions_and_overflow(self):
        self.servers("zotero-mcp-server@0.18.1")
        for args in (("--agent", "claude"), ("--agent", "codex"), ()):
            with self.subTest(args=args):
                if not args:
                    self.config("{}", self.home / ".claude/settings.json")
                text = self.scan(*args)
                self.assertIn("Zotero MCP server may still be compromised. Stop it. See --full.", text.partition("1. ")[0])
                self.assertNotIn("didn't find anything risky", text)
                if not args:
                    self.assertEqual(re.findall(r"^(\d+)\. ", text, re.M), ["1", "2", "3"])
                    self.assertRegex(text, r"\d+ more like these\.")
                    self.assertLessEqual(len(text.splitlines()), 24)
                    self.assertLessEqual(max(map(len, text.splitlines())), 80)

    # Why: #1982
    def test_affected_advice_leads_each_server_finding(self):
        for package, title, action in (("zotero-mcp-server==0.18.1", TITLE, STOP),
                                       ("awslabs.mysql-mcp-server==1.1.7", "A MariaDB comment could carry a write",
                                        "Upgrade to 1.1.8 or later.")):
            self.servers(package)
            terminal = self.scan("--full", "--save")
            html = (self.source / "stay-safe-report.html").read_text(encoding="utf-8")
            for fmt, text in (("terminal", terminal), ("markdown", self.scan("--format", "markdown")), ("html", html)):
                for field, change in (("mcpServers.books", "disabledMcpjsonServers"), ("mcp_servers.books", "enabled = false")):
                    with self.subTest(package=package, fmt=fmt, field=field):
                        blocks = re.split(r"### |<h3 |## Your setup|<h2 ", text)
                        block, = [part for part in blocks if "configured_program" in part and field in part]
                        self.assertIn(title, block[:180])
                        self.assertIn(action, block)
                        self.assertIn(change, block)
                        self.assertNotIn("Keep it", block)
                        self.assertNotIn("private-argument", text)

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
