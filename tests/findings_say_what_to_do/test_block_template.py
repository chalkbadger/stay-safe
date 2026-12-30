import json

from tests.support import ConfigCase, REPORT, agent_home, copy_checkout, run_checkout


class BlockTemplateTests(ConfigCase):
    # Why: #1708
    def test_open_warning_gives_a_private_fill_in_template(self):
        self.require_no_system_folder()
        home = agent_home(self.root, claude="{}", codex="")
        settings = home / ".claude/settings.json"
        checkout = copy_checkout(self.root / "checkout")
        (self.root / ".mcp.json").write_text(json.dumps({"mcpServers": {
            "books": {"command": "uvx", "args": ["zotero-mcp-server==0.18.1", "private-argument"]},
            "other": {"command": "uvx", "args": ["zotero-mcp-server==0.18.2", "private-argument"]},
        }}), encoding="utf-8")
        for mode in ("markdown", "json", "sarif", "saved", "combined"):
            args = () if mode == "combined" else ("--agent", "claude")
            args += ("--save",) if mode == "saved" else ("--format", mode if mode != "combined" else "markdown")
            result = run_checkout(checkout, *args, cwd=self.root, env={"HOME": str(home)})
            with self.subTest(mode=mode):
                self.assertIn(result.returncode, (0, 2), result.stderr)
                text = (checkout / REPORT).read_text(encoding="utf-8") if mode == "saved" else result.stdout
                self.assertNotIn("private-argument", text + result.stderr)
                self.assertEqual(settings.read_bytes(), b"{}")
                if mode == "json":
                    servers = {e["name"]: e for e in json.loads(text)["catalog"] if e["kind"] == "MCP server"}
                    text = json.dumps(servers["mcpServers.books"]["chalkbadger"]["warnings"][0])
                    self.assertNotIn("deniedMcpServers", json.dumps(servers["mcpServers.other"]))
                if mode == "markdown":
                    text = text.split("CBW-2026-0003", 1)[1].split("\n- ", 1)[0]
                    self.assertIn("Stop the server", text)
                    self.assertIn('{"serverCommand": ["COMMAND", "ARG", "..."]}', text)
                for word in ("deniedMcpServers", "serverCommand", "command", "args", "next session"):
                    self.assertIn(word, text)
