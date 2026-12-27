import json

from tests.claude_plugin_startup_support import StartupCase
from tests.support import run_home


class OfferTests(StartupCase):
    # Why: #1708
    def test_startup_points_to_private_review_without_disclosing_or_writing_the_entry(self):
        project = self.root / ".mcp.json"
        for version, offered in (("0.18.1", True), ("0.18.2", False)):
            project.write_text(json.dumps({"mcpServers": {"books": {
                "command": "uvx", "args": ["zotero-mcp-server==" + version, "private-startup-argument"]
            }}}), encoding="utf-8")
            notice = self.startup(200)
            self.assertEqual("/stay-safe:block" in notice, offered)
            self.assertNotIn("private-startup-argument", notice)
            self.assertNotIn("serverCommand", notice)
            self.assertEqual(json.loads(self.trace.read_text(encoding="utf-8").splitlines()[-1])["writes"], [])

    # Why: #1708
    def test_startup_distinguishes_exact_user_blocks_from_remaining_offers(self):
        command = ["uvx", "zotero-mcp-server==0.18.1", "private-startup-argument"]
        project = self.root / ".mcp.json"
        servers = {"books": {"command": command[0], "args": command[1:]}}
        config = self.root / "custom"
        config.mkdir()
        self.env["CLAUDE_CONFIG_DIR"] = str(config)
        settings = config / "settings.json"
        (self.root / ".claude").mkdir()
        exact = json.dumps({"deniedMcpServers": [{"serverCommand": command}]})
        (self.root / ".claude/settings.json").write_text(exact, encoding="utf-8")
        for entry, second, configured, offered in (
                ({"serverCommand": command[:-1]}, False, False, True),
                ({"serverCommand": [command[0], *reversed(command[1:])]}, False, False, True),
                ({"serverName": "books"}, False, False, True),
                ({"serverCommand": command}, False, True, False),
                ({"serverCommand": command}, True, True, True)):
            with self.subTest(entry=entry, second=second):
                if second:
                    servers["more"] = {"command": "uvx", "args": [*command[1:], "--other"]}
                project.write_text(json.dumps({"mcpServers": servers}), encoding="utf-8")
                settings.write_text(json.dumps({"deniedMcpServers": [entry]}), encoding="utf-8")
                notice = self.startup(200)
                self.assertIn("CBW-2026-0003", notice)
                self.assertEqual("A startup block is configured" in notice, configured)
                self.assertEqual("/stay-safe:block" in notice, offered)
                self.assertNotIn("private-startup-argument", notice)
                self.assertNotIn("serverCommand", notice)
                self.assertEqual(json.loads(self.trace.read_text(encoding="utf-8").splitlines()[-1])["writes"], [])
        result = run_home(self.root / "home", "--agent", "claude", "--format", "markdown",
                          cwd=self.root, CLAUDE_CONFIG_DIR=str(config))
        section = result.stdout.split("- MCP server `books`:", 1)[1].split("\n- ", 1)[0]
        self.assertIn("CBW-2026-0003", section)
        self.assertIn("Stop the server", section)
        self.assertNotIn("private-startup-argument", result.stdout + result.stderr)
