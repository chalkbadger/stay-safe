import json
import subprocess
import sys

from tests.claude_plugin_startup_support import StartupCase
from tests.nothing_in_my_setup_changes.test_chalkbadger_data_access import FETCH_TRAP


class ClaudePluginStartupTests(StartupCase):
    def test_startup_summarizes_the_same_saved_approval_as_the_cli(self):
        run = subprocess.run([sys.executable, "-B", "-c", FETCH_TRAP, str(self.fixture), "200"],
                             cwd=self.root, env=self.env, capture_output=True, text=True, timeout=12)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        self.assertIn("saved_approval", {risk["rule"] for risk in json.loads(run.stdout)["risks"]})
        self.assertIn("Saved approval", self.startup(200))

    def test_startup_shows_the_affected_public_warning_before_an_inspection_gap(self):
        (self.root / ".mcp.json").write_text(json.dumps({"mcpServers": {
            "fixture-server-name": {"command": "uvx", "args": ["zotero-mcp-server==0.18.1"],
                                    "env": {"TOKEN": "fixture-secret"}},
        }}), encoding="utf-8")
        settings = self.root / ".claude"
        settings.mkdir()
        (settings / "settings.json").write_text("{", encoding="utf-8")
        (settings / "settings.local.json").write_text("fixture-local-secret", encoding="utf-8")
        message = self.startup(200)
        self.assertIn("CBW-2026-0003", message)
        self.assertIn(json.loads(self.fixture.read_bytes())["published"], message)
        self.assertIn("Local scan incomplete", message)
        self.assertIn("Private local settings are unchecked", message)
        self.assertLess(message.index("CBW-2026-0003"), message.index("Local scan incomplete"))
        self.assertNotIn("Saved approval", message)

    def test_startup_says_when_public_data_is_missing_or_unusable(self):
        self.assertIn("Public data check incomplete", self.startup(503))
        self.fixture = self.root / "unusable-data.json"
        self.fixture.write_text("fixture-secret", encoding="utf-8")
        self.assertIn("Public data check incomplete", self.startup(200))

    def test_startup_continues_when_the_scanner_is_unavailable_or_times_out(self):
        self.assertIn("install", self.startup("missing"))
        self.assertIn("timed out", self.startup("timeout"))
