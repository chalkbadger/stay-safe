import json
import shlex
import subprocess
import sys

from tests.chalkbadger_signature_support import signed_data
from tests.nothing_in_my_setup_changes.test_chalkbadger_data_access import FETCH_TRAP, FILE
from tests.see_what_plugins_and_mcp_servers_add.test_codex_mcp_packages import BASE, command_server
from tests.support import ROOT, ConfigCase, agent_home, fixture_pythonpath, hang_guard

AGENT_ARGS = ["--agent", "codex", "--fetch-data"]
PLUGIN = ROOT / "plugins" / "stay-safe-codex"
WRAPPER = """
import runpy
import subprocess
import sys
from unittest.mock import patch

script, fixture, response, trace, hook_timeout = sys.argv[1:]
run = subprocess.run

def launch(command, **options):
    assert command == [sys.executable, "-I", "-B", "-m", "stay_safe", *%r, "--startup-summary"], command
    assert 0 < options["timeout"] < int(hook_timeout), "Scanner deadline must precede the hook timeout"
    if response == "missing":
        return run([sys.executable, "-I", "-S", "-B", "-m", "stay_safe"],
                   capture_output=True, timeout=options["timeout"])
    if response == "timeout":
        return run([sys.executable, "-c", "import time; time.sleep(10)"],
                   timeout=0.1, capture_output=True)
    if response == "failed":
        return subprocess.CompletedProcess(command, 1, b"fixture-raw-arg", b"fixture-secret")
    if response == "older":
        return subprocess.CompletedProcess(command, 0, b"Stay Safe. Local scan incomplete.\\n", b"")
    if response == "oversize":
        return subprocess.CompletedProcess(command, 0, b"Stay Safe. " + b"x" * 2048, b"")
    if response == "unusable":
        return subprocess.CompletedProcess(command, 0, b"", b"")
    if response == "unsupported":
        return subprocess.CompletedProcess(command, 1, b"", b"Invalid arguments. Use --help.")
    result = run([sys.executable, "-B", "-c", %r, fixture, response, *command[5:]],
                 timeout=options["timeout"], capture_output=True)
    with open(trace, "wb") as evidence:
        evidence.write(result.stderr)
    return result

def audit(event, args):
    if event.startswith("socket."):
        raise AssertionError(event)
    if event == "open" and args[2] & 3 and args[0] != trace:
        raise AssertionError("Unexpected startup hook write")

sys.addaudithook(audit)
with patch("subprocess.run", launch):
    runpy.run_path(script, run_name="__main__")
""" % (AGENT_ARGS, FETCH_TRAP)


class CodexStartupCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()
        self.fixture = self.root / "catalog.signed"
        self.fixture_payload = (ROOT / "stay_safe" / FILE).read_bytes()
        self.fixture.write_bytes(signed_data(self.fixture_payload))
        self.trace = self.root / "fixture-trace"
        self.home = agent_home(self.root, codex=BASE.replace('inherit="none"', 'inherit="all"'))
        self.config = self.home / ".codex" / "config.toml"
        self.env = {"HOME": str(self.home), "USERPROFILE": str(self.home), "PYTHONPATH": fixture_pythonpath(),
                    "STAY_SAFE_TEST_SIGNED_CATALOG": "1"}
        self.payload = json.dumps({"source": "startup", "hook_event_name": "SessionStart",
                                   "cwd": str(self.root), "transcript_path": "/private/fixture-transcript"})

    def pin(self, version):
        package = "@toolbox-sdk/server"
        if version is not None:
            package += f"@{version}"
        with self.config.open("a", encoding="utf-8") as config:
            config.write("\n[mcp_servers.fixture-server-name]\n" +
                         command_server("npx", "-y", package, "fixture-raw-arg") +
                         'env = { TOKEN = "fixture-secret" }\n')

    def cli(self):
        return subprocess.run([sys.executable, "-B", "-c", FETCH_TRAP, str(self.fixture), "200",
                               *AGENT_ARGS, "--format", "json"],
                              cwd=self.root, env=self.env, capture_output=True, text=True, timeout=hang_guard(12))

    def startup(self, response):
        config = PLUGIN / "hooks" / "hooks.json"
        self.assertTrue(config.is_file(), "The Stay Safe Codex plugin does not register a startup hook")
        hooks = json.loads(config.read_bytes())["hooks"]
        self.assertEqual(set(hooks), {"SessionStart", "PreToolUse"})
        group, = hooks["SessionStart"]
        self.assertEqual(group["matcher"], "startup")
        hook, = group["hooks"]
        self.assertEqual(hook["type"], "command")
        self.assertTrue(0 < hook["timeout"] <= 12)
        command = shlex.split(hook["command"])
        self.assertEqual(command, ["python3", "-I", "-B", "${PLUGIN_ROOT}/hooks/startup.py"])
        script = command[-1].replace("${PLUGIN_ROOT}", str(PLUGIN))
        run = subprocess.run([sys.executable, "-B", "-c", WRAPPER, script, str(self.fixture),
                              str(response), str(self.trace), str(hook["timeout"])], cwd=self.root, env=self.env,
                             input=self.payload, capture_output=True, text=True, encoding="utf-8", timeout=hang_guard(12))
        self.assertEqual((run.returncode, run.stderr), (0, ""), run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(set(result), {"systemMessage"})
        message = result["systemMessage"]
        self.assertIn("check", message)
        for private in ("fixture-server-name", "fixture-raw-arg", "fixture-secret", "fixture-transcript",
                        str(self.root)):
            self.assertNotIn(private, message)
        return message
