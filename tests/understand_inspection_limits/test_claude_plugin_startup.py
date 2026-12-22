import json
import subprocess
import sys

from tests.claude_plugin_support import handler, python_args
from tests.nothing_in_my_setup_changes.test_chalkbadger_data_access import FETCH_TRAP, FILE
from tests.support import ROOT, ConfigCase, agent_home, fixture_pythonpath

WRAPPER = """
import json
import runpy
import subprocess
import sys
from unittest.mock import patch

script, fixture, response, trace = sys.argv[1:]
with open(0, encoding="utf-8") as hook_input:
    sys.stdin = hook_input
    run = subprocess.run

    def launch(command, **options):
        assert command == [sys.executable, "-I", "-B", "-m", "stay_safe",
                           "--agent", "claude", "--fetch-data", "--format", "json"], command
        if response == "missing":
            raise FileNotFoundError("/private/missing-scanner")
        if response == "timeout":
            return run([sys.executable, "-c", "import time; time.sleep(10)"],
                       timeout=0.1, capture_output=True)
        fixture_code = %r
        result = run([sys.executable, "-B", "-c", fixture_code, fixture, response],
                     timeout=options["timeout"], capture_output=True)
        with open(trace, "wb") as evidence:
            evidence.write(result.stderr)
        return result

    with patch("subprocess.run", launch):
        runpy.run_path(script, run_name="__main__")
""" % FETCH_TRAP


class ClaudePluginStartupTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.fixture = ROOT / "stay_safe" / FILE
        self.trace = self.root / "fixture-trace"
        home = agent_home(self.root, claude=json.dumps({"permissions": {
            "allow": ["Bash(fixture-private-command *)"],
        }}))
        self.env = {"HOME": str(home), "USERPROFILE": str(home), "PYTHONPATH": fixture_pythonpath()}
        self.payload = json.dumps({"source": "startup", "hook_event_name": "SessionStart",
                                   "cwd": str(self.root), "transcript_path": "/private/fixture-transcript"})

    def startup(self, response):
        hook = handler(self, "SessionStart", "startup")
        self.assertEqual(hook["onFailure"], "continue")
        self.assertTrue(0 < hook["timeout"] <= 12)
        script = python_args(hook)[-1]
        run = subprocess.run([sys.executable, "-B", "-c", WRAPPER, script, str(self.fixture),
                              str(response), str(self.trace)], cwd=self.root, env=self.env,
                             input=self.payload, capture_output=True, text=True, encoding="utf-8", timeout=12)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, "")
        result = json.loads(run.stdout)
        self.assertEqual(set(result), {"systemMessage"})
        message = result["systemMessage"]
        self.assertIn("/stay-safe:check", message)
        for private in ("fixture-private-command", "fixture-server-name", "fixture-secret", "fixture-transcript",
                        "fixture-local-secret", str(self.root)):
            self.assertNotIn(private, message)
        return message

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
        self.assertEqual(json.loads(self.trace.read_text(encoding="utf-8").splitlines()[-1]), {
            "requests": [["chalkbadger.com", "GET", "/data/stay-safe-v1.json", None, {}]], "writes": [],
        })

    def test_startup_says_when_public_data_is_missing_or_unusable(self):
        self.assertIn("Public data check incomplete", self.startup(503))
        self.fixture = self.root / "unusable-data.json"
        self.fixture.write_text("fixture-secret", encoding="utf-8")
        self.assertIn("Public data check incomplete", self.startup(200))

    def test_startup_continues_when_the_scanner_is_unavailable_or_times_out(self):
        self.assertIn("install", self.startup("missing"))
        self.assertIn("timed out", self.startup("timeout"))
