import json
import subprocess
import sys

from tests.claude_plugin_support import handler, python_args
from tests.chalkbadger_signature_support import signed_data
from tests.nothing_in_my_setup_changes.test_chalkbadger_data_access import FETCH_TRAP, FILE
from tests.support import ROOT, ConfigCase, agent_home, fixture_pythonpath, hang_guard

WRAPPER = """
import json
import runpy
import subprocess
import sys
from unittest.mock import patch

script, fixture, response, trace, hook_timeout = sys.argv[1:]
with open(0, encoding="utf-8") as hook_input:
    sys.stdin = hook_input
    run = subprocess.run

    def launch(command, **options):
        assert command == [sys.executable, "-I", "-B", "-m", "stay_safe",
                           "--agent", "claude", "--fetch-data", "--startup-summary"], command
        if response == "missing":
            result = run([sys.executable, "-I", "-S", "-B", "-m", "stay_safe"],
                         capture_output=True, timeout=options["timeout"])
            assert result.returncode == 1 and b"No module named stay_safe" in result.stderr
            return result
        if response == "timeout":
            assert 0 < options["timeout"] < int(hook_timeout), "Scanner deadline must precede the hook timeout"
            return run([sys.executable, "-c", "import time; time.sleep(10)"],
                       timeout=0.1, capture_output=True)
        if response == "older":
            return subprocess.CompletedProcess(command, 0, b"Stay Safe. Local scan incomplete.\\n", b"")
        if response == "oversize":
            return subprocess.CompletedProcess(command, 0, b"Stay Safe. " + b"x" * 2048, b"")
        if response == "unusable":
            return subprocess.CompletedProcess(command, 0, b"", b"")
        if response == "unsupported":
            return subprocess.CompletedProcess(command, 1, b"", b"Invalid arguments. Use --help.")
        fixture_code = %r
        result = run([sys.executable, "-B", "-c", fixture_code, fixture, response, *command[5:]],
                     timeout=options["timeout"], capture_output=True)
        with open(trace, "wb") as evidence:
            evidence.write(result.stderr)
        return result

    def audit(event, args):
        if event.startswith("socket."):
            raise AssertionError(event)
        if event == "open" and args[2] & 3 and isinstance(args[0], str) and args[0] != trace:
            raise AssertionError("Unexpected startup hook write")

    sys.addaudithook(audit)
    with patch("subprocess.run", launch):
        runpy.run_path(script, run_name="__main__")
""" % FETCH_TRAP


class StartupCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.fixture = self.root / "catalog.signed"
        self.fixture_payload = (ROOT / "stay_safe" / FILE).read_bytes()
        self.fixture.write_bytes(signed_data(self.fixture_payload))
        self.trace = self.root / "fixture-trace"
        home = agent_home(self.root, claude=json.dumps({"permissions": {
            "allow": ["Bash(fixture-private-command *)"],
        }}))
        self.env = {"HOME": str(home), "USERPROFILE": str(home), "PYTHONPATH": fixture_pythonpath(),
                    "STAY_SAFE_TEST_SIGNED_CATALOG": "1"}
        self.payload = json.dumps({"source": "startup", "hook_event_name": "SessionStart",
                                   "cwd": str(self.root), "transcript_path": "/private/fixture-transcript"})

    def startup(self, response):
        hook = handler(self, "SessionStart", "startup")
        self.assertEqual(hook["onFailure"], "continue")
        self.assertTrue(0 < hook["timeout"] <= 12)
        script = python_args(hook)[-1]
        run = subprocess.run([sys.executable, "-B", "-c", WRAPPER, script, str(self.fixture),
                              str(response), str(self.trace), str(hook["timeout"])], cwd=self.root, env=self.env,
                             input=self.payload, capture_output=True, text=True, encoding="utf-8", timeout=hang_guard(12))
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
