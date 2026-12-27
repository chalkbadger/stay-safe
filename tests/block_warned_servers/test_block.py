import io
import json
import os
import runpy
from unittest.mock import patch

from tests.claude_plugin_support import PLUGIN
from tests.support import ConfigCase, agent_home


COMMAND = ["uvx", "--quiet", "zotero-mcp-server==0.18.1", "--library", "private path"]
ENTRY = {"serverCommand": COMMAND}
SERVER = {"command": COMMAND[0], "args": COMMAND[1:]}
OLD = b'{ "theme": "dark", "deniedMcpServers": [{"serverName":"existing"}] }\n'


class BlockTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()
        self.home = agent_home(self.root, claude="{}")
        self.config = self.home / "custom"
        self.config.mkdir()
        self.settings = self.config / "settings.json"
        self.settings.write_bytes(OLD)
        self.account = self.config / ".claude.json"
        self.account.write_text(json.dumps({"mcpServers": {"books": SERVER}}), encoding="utf-8")

    def interact(self, answer, *, terminal=True, status=0):
        skill = PLUGIN / "skills" / "block" / "SKILL.md"
        self.assertTrue(skill.exists(), "The plugin has no /stay-safe:block action")
        self.assertIn("stay-safe-block", skill.read_text(encoding="utf-8"))
        action = runpy.run_path(str(PLUGIN / "stay_safe_block" / "__init__.py"))
        output = io.StringIO()
        stream = io.StringIO(answer + "\n")
        output.isatty = stream.isatty = lambda: terminal
        flush = patch("msvcrt.kbhit", return_value=False) if os.name == "nt" else patch("termios.tcflush")
        with flush, patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home),
                                     "CLAUDE_CONFIG_DIR": str(self.config)}, clear=True), \
                patch("sys.stdout", output), patch("sys.stdin", stream), patch("sys.argv", ["stay-safe-block", "--offline"]):
            self.assertEqual(action["main"](), status, output.getvalue())
        return output.getvalue()

    # Why: #1708
    def test_preview_and_no_leave_user_settings_byte_identical(self):
        text = self.interact("no")
        self.assertIn("CBW-2026-0003", text)
        self.assertIn(json.dumps(ENTRY), text.split("Type yes")[0])
        self.assertIn("Type yes", text)
        for phrase in ("next session", "already ran", "changed command", "deniedMcpServers", "settings.json"):
            self.assertIn(phrase, text)
        self.assertEqual(self.settings.read_bytes(), OLD)
        self.assertNotIn("Added", text)

    # Why: #1708
    def test_yes_preserves_settings_and_explains_how_to_undo_just_this_entry(self):
        text = self.interact("yes")
        self.assertIn("Added", text)
        self.assertIn("remove only", text)
        expected = json.loads(OLD)
        expected["deniedMcpServers"].append(ENTRY)
        self.assertEqual(json.loads(self.settings.read_bytes()), expected)
        self.assertEqual((self.home / ".claude/settings.json").read_bytes(), b"{}")
        before = self.settings.read_bytes()
        self.assertNotIn("Type yes", self.interact("yes"))
        self.assertEqual(self.settings.read_bytes(), before)
        self.assertEqual(before.replace(b"," + json.dumps(ENTRY).encode(), b""), OLD)

    # Why: #1708
    def test_redirected_yes_cannot_preview_or_write(self):
        text = self.interact("yes", terminal=False, status=1)
        self.assertNotIn("private path", text)
        self.assertNotIn("Added", text)
        self.assertEqual(self.settings.read_bytes(), OLD)

    # Why: #1708
    def test_no_offer_for_ambiguous_substituted_remote_resolved_or_fixed_servers(self):
        for server in ({"args": ["zotero-mcp-server==0.18.2"]}, {"args": ["awslabs.mysql-mcp-server==1.1.8"]},
                       {"args": ["awslabs.mysql-mcp-server==1.1.7"]}, {"args": [*COMMAND[1:], "${LIBRARY}"]},
                       {"type": "http", "url": "https://example.org/zotero-mcp-server==0.18.1"},
                       {"url": "https://example.org/*"}, {"args": ["zotero-mcp-server"]}):
            self.account.write_text(json.dumps({"mcpServers": {"books": {**SERVER, **server}}}), encoding="utf-8")
            with self.subTest(server=server):
                self.assertNotIn("Type yes", self.interact("yes"))
                self.assertEqual(self.settings.read_bytes(), OLD)
        self.account.write_text(json.dumps({"mcpServers": {"books": SERVER}}), encoding="utf-8")
        (self.root / ".mcp.json").write_text(json.dumps({"mcpServers": {"books": {"command": "other"}}}), encoding="utf-8")
        self.assertNotIn("Type yes", self.interact("yes"))
        self.assertEqual(self.settings.read_bytes(), OLD)

    # Why: #1708
    def test_each_command_needs_fresh_consent_in_the_default_home(self):
        self.account.unlink()
        project = self.root / ".mcp.json"
        project.write_text(json.dumps({"mcpServers": {
            "one": SERVER, "two": {"command": "npx", "args": ["-y", "@benborla29/mcp-server-mysql@2.0.9"]}
        }}), encoding="utf-8")
        self.config = ""
        text = self.interact("yes")
        self.assertEqual(text.count("Type yes"), 2)
        self.assertIn("CBW-2026-0010", text)
        self.assertIn("Skipped", text)
        self.assertEqual(json.loads((self.home / ".claude/settings.json").read_bytes()), {"deniedMcpServers": [ENTRY]})

    # Why: #1708
    def test_unsafe_settings_and_concurrent_edits_are_preserved(self):
        for raw in (b"{", b'{"deniedMcpServers":{}}', b'{"theme":1,"theme":2}'):
            self.settings.write_bytes(raw)
            self.assertNotIn("Added", self.interact("yes", status=1))
            self.assertEqual(self.settings.read_bytes(), raw)
        self.settings.write_bytes(OLD)

        def edit(stream, *args):
            self.settings.write_bytes(b'{"theme":"light"}')
            return "yes\n"

        with patch("io.StringIO", type("Editing", (io.StringIO,), {"readline": edit})):
            self.assertNotIn("Added", self.interact("yes", status=1))
        self.assertEqual(self.settings.read_bytes(), b'{"theme":"light"}')

    # Why: #1708
    def test_duplicate_keys_and_unread_sources_withhold_the_offer(self):
        project = self.root / ".mcp.json"
        for raw in ('{"mcpServers": {}, "mcpServers": {}}', "{"):
            project.write_text(raw, encoding="utf-8")
            self.assertNotIn("Type yes", self.interact("yes"))
            self.assertEqual(self.settings.read_bytes(), OLD)
