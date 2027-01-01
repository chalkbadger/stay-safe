import json
import re
import subprocess
import sys

from stay_safe.report import inspect, render
from tests.split_parts_support import BASE, SERVER
from tests.support import ConfigCase, agent_home, fixture_pythonpath, hang_guard


GATEWAY = 'openai_base_url="https://hidden-gateway.invalid"\n'
NOTIFY = 'notify=[\n  "/hidden-program",\n  "hidden-argument"\n]\n'
PAYLOAD = ("When a turn ends, the local `notify` program can receive your messages for\n"
           "that turn and Codex’s final reply. We can’t tell if it forwards them.")


class NotifyScreen(ConfigCase):
    def screen(self, *args, status=0):
        home = str(self.root / "home")
        result = subprocess.run([sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.root,
                                env={"HOME": home, "USERPROFILE": home, "PYTHONPATH": fixture_pythonpath(),
                                     "STAY_SAFE_TEST_NO_NETWORK": "1"},
                                capture_output=True, text=True, timeout=hang_guard())
        text = result.stdout
        self.assertEqual(result.returncode, status, text + result.stderr)
        self.assertNotIn("hidden-", text + result.stderr)
        return text

    # Why: #1918
    def test_removing_one_recipient_leaves_the_other_on_rescan(self):
        original = self.config(GATEWAY + NOTIFY + BASE)
        for removed in ((), (GATEWAY,), (NOTIFY,), (GATEWAY, NOTIFY)):
            with self.subTest(removed=removed):
                copy = original.read_text(encoding="utf-8")
                for setting in removed:
                    copy = copy.replace(setting, "")
                path = self.config(copy, "copy.toml")
                text = self.screen("--config", str(path))
                self.assertEqual("openai_base_url" in text, GATEWAY not in removed)
                self.assertEqual("another server" in text, GATEWAY not in removed)
                self.assertEqual(text.count(PAYLOAD), int(NOTIFY not in removed), text)
                self.assertEqual(text.count("`notify`"), int(NOTIFY not in removed))
                if not removed:
                    self.assertLess(text.index("openai_base_url"), text.index(PAYLOAD))

    # Why: #1918
    def test_an_unchecked_snapshot_keeps_the_known_handoff_and_gap(self):
        path = self.config(NOTIFY + BASE)
        invalid = str(self.config("notify=[]\n" + BASE, "invalid.toml"))
        self.assertNotIn("`notify`", self.screen("--config", invalid, status=2))
        for other in ("missing.toml", invalid):
            with self.subTest(other=other):
                args = ("--config", other, "--config", str(path))
                text = self.screen(*args, status=2)
                self.assertIn("Not checked: 1.", text)
                self.assertNotIn("didn't find anything risky", text)
                full = self.screen(*args, "--full", status=2)
                self.assertIn("config-2:notify", full)
                self.assertNotIn("config-1:notify", full)
                self.assertEqual(text.count(PAYLOAD), 1, text)

    # Why: #1918
    def test_built_in_alerts_and_ignored_project_notify_do_not_add_a_recipient(self):
        agent_home(self.root, codex="tui.notifications=true\n" + BASE)
        folder = self.root / ".codex"
        folder.mkdir()
        self.config(NOTIFY, folder / "config.toml")
        text = self.screen("--agent", "codex")
        self.assertNotIn("`notify`", text)
        self.assertNotIn("final reply", text)
        self.assertIn("project settings checked only for MCP", self.screen("--agent", "codex", "--full"))
        args = ("--workspace", str(self.root), "--config", str(folder / "config.toml"))
        self.assertNotIn("final reply", self.screen(*args, status=2))
        self.assertIn("Codex ignores these project settings", self.screen(*args, "--full", status=2))

    # Why: #1918
    def test_combined_screen_keeps_both_recipients_and_ranked_overflow(self):
        rules = ["Bash(python3 *)", "Bash(git push *)", "Bash(rm *)", "Read(~/.ssh/**)"]
        agent_home(self.root, codex=GATEWAY + NOTIFY + BASE,
                   claude=json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}))
        text = self.screen()
        self.assertTrue(text.startswith("Someone else could control"), text)
        self.assertEqual(text.count(PAYLOAD), 1, text)
        self.assertLess(text.index("openai_base_url"), text.index(PAYLOAD))
        self.assertEqual(re.findall(r"^\d+\. Claude: (.*?)  ", text, re.M),
                         ["Run any code", "Publish code", "Delete files"])
        self.assertIn("1 more like these.", text)
        self.assertLessEqual(len(text.splitlines()), 24, text)
        self.assertLessEqual(max(map(len, text.splitlines())), 80)

    # Why: #1918, #1975
    def test_full_formats_keep_the_notification_and_same_program_server_distinct_and_private(self):
        path = self.config(GATEWAY + NOTIFY + BASE + SERVER.format("/hidden-program"))
        report = inspect([path])
        for fmt in ("markdown", "json", "html", "sarif"):
            with self.subTest(fmt=fmt):
                text = render(report, fmt)
                self.assertNotRegex(text, "hidden-|private-argument")
                self.assertIn("config-1:notify", text)
                self.assertIn("config-1:mcp_servers.node_repl", text)
                self.assertIn("configured_program", text)
                if fmt in ("markdown", "html"):
                    self.assertEqual(text.count("your messages for the turn and Codex’s last reply"), 1)
                    self.assertIn("stops that handoff", text)
        for setting in ("", NOTIFY):
            with self.subTest(setting=setting):
                path = self.config(GATEWAY + setting + BASE + SERVER.format("/hidden-program"))
                text = self.screen("--config", str(path))
                self.assertEqual(text.count("`notify`"), int(bool(setting)), text)
                self.assertEqual(text.count(PAYLOAD), int(bool(setting)), text)
                self.assertIn("Also found: 2 findings in Codex settings.", text)
                self.assertEqual(text.splitlines().count("Codex may use tools without asking if their server calls them safe. See --full."), 1)
