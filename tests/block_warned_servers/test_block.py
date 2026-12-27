import argparse
import io
import json
import os
import runpy
from unittest.mock import patch

from stay_safe import chalkbadger_data, cli
from tests.claude_plugin_support import PLUGIN
from tests.support import ConfigCase, agent_home, plugin_home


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

    def interact(self, answer, *, terminal=True, status=0, offline=True, **env):
        skill = PLUGIN / "skills" / "block" / "SKILL.md"
        self.assertTrue(skill.exists(), "The plugin has no /stay-safe:block action")
        self.assertIn("stay-safe-block", skill.read_text(encoding="utf-8"))
        action = runpy.run_path(str(PLUGIN / "stay_safe_block" / "__init__.py"))
        output = io.StringIO()
        stream = io.StringIO(answer + "\n")
        output.isatty = stream.isatty = lambda: terminal
        flush = patch("msvcrt.kbhit", return_value=False) if os.name == "nt" else patch("termios.tcflush")
        args = ["stay-safe-block", "--offline"] if offline else ["stay-safe-block"]
        environment = {"HOME": str(self.home), "USERPROFILE": str(self.home), "CLAUDE_CONFIG_DIR": str(self.config), **env}
        with flush, patch.dict(os.environ, environment, clear=True), \
                patch("sys.stdout", output), patch("sys.stdin", stream), patch("sys.argv", args):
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

    # Why: #1708
    def test_first_block_keeps_other_user_settings(self):
        self.settings.write_bytes(b'{"theme": "dark"}\n')
        text = self.interact("yes")
        self.assertIn(json.dumps(ENTRY), text.split("Type yes")[0])
        self.assertEqual(json.loads(self.settings.read_bytes()), {"theme": "dark", "deniedMcpServers": [ENTRY]})

    # Why: #1708
    def test_download_failure_stops_before_preview(self):
        with patch.object(chalkbadger_data, "fetch", side_effect=chalkbadger_data.DataError("could not download the file")) as fetch:
            text = self.interact("yes", offline=False, status=1)
        fetch.assert_called_once_with()
        self.assertEqual(text.strip(), "Could not check public data. No changes.")
        self.assertEqual(self.settings.read_bytes(), OLD)

    # Why: #1708
    def test_inside_claude_code_the_command_refuses_even_a_terminal(self):
        text = self.interact("yes", CLAUDECODE="1", status=1)
        self.assertEqual(text.strip(), "Run stay-safe-block in a separate private terminal outside Claude Code.")
        self.assertEqual(self.settings.read_bytes(), OLD)

    # Why: #1708
    def test_disabled_and_nonprintable_commands_have_no_preview(self):
        for data in ({"mcpServers": {"books": SERVER},
                      "projects": {str(self.root.resolve()): {"disabledMcpServers": ["books"]}}},
                     {"mcpServers": {"books": {**SERVER, "args": [*COMMAND[1:], "private\x1b[31m"]}}}):
            self.account.write_text(json.dumps(data), encoding="utf-8")
            self.assertEqual(self.interact("yes").strip(), "No new exact blocks for open warnings.")
            self.assertEqual(self.settings.read_bytes(), OLD)

    # Why: #1708
    def test_cached_plugin_server_is_discovered_but_withheld_from_private_review(self):
        (self.root / "plugin").mkdir()
        self.home = plugin_home(self.root / "plugin", {}, {})
        self.config = self.home / ".claude"
        install = self.config / "plugins/cache/seed-market/convex/1.0.0"
        (install / ".mcp.json").write_text(json.dumps({"mcpServers": {"books": SERVER}}), encoding="utf-8")
        starts = {}
        with patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home),
                                     "CLAUDE_CONFIG_DIR": str(self.config)}, clear=True):
            (report, _), = cli.discovered_agent_reports(argparse.Namespace(workspace=None), ["claude"],
                                                       check_launcher=False, advisories=None, private_starts=starts)
        self.assertIn("plugin-1-mcp:mcpServers.books", [row["id"] for row in report["catalog"]])
        self.assertEqual(starts, {})
        self.assertEqual(self.interact("yes").strip(), "No new exact blocks for open warnings.")

    # Why: #1708
    def test_existing_list_undo_restores_bytes_and_reports_posix_mode_before_consent(self):
        for mode in (0o640, 0o644, 0o600):
            with self.subTest(mode=mode):
                self.settings.write_bytes(OLD)
                if os.name == "posix":
                    self.settings.chmod(mode)
                refused = self.interact("no")
                self.assertEqual(self.settings.read_bytes(), OLD)
                if os.name == "posix":
                    self.assertEqual(self.settings.stat().st_mode & 0o777, mode)
                accepted = self.interact("yes")
                preview, undo = accepted.split("Type yes")
                self.assertIn("remove only the entry above", undo)
                if os.name == "posix":
                    self.assertEqual(self.settings.stat().st_mode & 0o777, 0o600)
                    if mode != 0o600:
                        change = f"{mode:04o} to 0600"
                        self.assertIn(change, preview)
                        self.assertIn(change, refused.split("Type yes")[0])
                        self.assertIn(f'chmod {mode:04o} "$CLAUDE_CONFIG_DIR/settings.json"', undo)
                    else:
                        self.assertNotIn("chmod", accepted)
                self.assertIn("separating comma", undo)
                self.settings.write_bytes(self.settings.read_bytes().replace(b"," + json.dumps(ENTRY).encode(), b""))
                if os.name == "posix" and mode != 0o600:
                    self.settings.chmod(int(undo.split("chmod ")[1].split()[0], 8))
                    self.assertEqual(self.settings.stat().st_mode & 0o777, mode)
                self.assertEqual(self.settings.read_bytes(), OLD)

    # Why: #1708
    def test_undo_distinguishes_a_new_setting_from_a_new_file_and_keeps_later_edits(self):
        for before in (b'{"theme":"dark"}\n', b'{}', None):
            with self.subTest(before=before):
                if before is None:
                    self.settings.unlink()
                else:
                    self.settings.write_bytes(before)
                text = self.interact("yes")
                undo = text.split("Added.")[1]
                self.assertIn("remove only the entry", undo)
                if before is None:
                    self.assertIn("remove the new file only if it still contains just this change", undo)
                else:
                    self.assertNotIn("remove the new file", undo)
                self.assertIn("remove the entire added deniedMcpServers setting", undo)
                self.assertIn("separating comma", undo)
                self.assertIn("other entries", undo)
                self.assertIn("Keep unrelated edits", undo)
                addition = b'"deniedMcpServers": [' + json.dumps(ENTRY).encode() + b']'
                if before is None:
                    self.assertEqual(self.settings.read_bytes(), b"{" + addition + b"}")
                else:
                    separator = b"," if json.loads(before) else b""
                    self.assertEqual(self.settings.read_bytes().replace(separator + addition, b""), before)
