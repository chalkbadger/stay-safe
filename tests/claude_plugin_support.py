import json
import subprocess
import sys

from tests.support import ROOT, hang_guard

PLUGIN = ROOT / "plugins" / "stay-safe"


def handler(test, event, matcher, condition=None):
    config = PLUGIN / "hooks" / "hooks.json"
    test.assertTrue(config.is_file(), "The Stay Safe plugin does not register hooks")
    group, = json.loads(config.read_text(encoding="utf-8"))["hooks"][event]
    test.assertEqual(group["matcher"], matcher)
    command, = (item for item in group["hooks"] if item.get("if") == condition)
    test.assertEqual(command["type"], "command")
    test.assertEqual(command["command"], "python3")
    return command


def python_args(command):
    return [sys.executable, *(item.replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN)) for item in command["args"])]


def run_hook(command, payload, cwd):
    return subprocess.run(python_args(command), input=json.dumps(payload), text=True,
                          encoding="utf-8", capture_output=True, cwd=cwd, timeout=hang_guard(12))
