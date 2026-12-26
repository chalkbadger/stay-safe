import json
import os
import subprocess
import sys

from tests.startup_config import StartupConfigCase
from tests.support import ROOT, hang_guard

KEY = "allowManagedHooksOnly"
HKLM = r"HKLM\SOFTWARE\Policies\ClaudeCode\Settings"
HKCU = r"HKCU\SOFTWARE\Policies\ClaudeCode\Settings"
HKCU_RULE = "user_writable_managed_settings"
LEGACY_RULE = "legacy_windows_managed_settings"
FILE = "managed-settings.json"

SCAN = """
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

from stay_safe import claude, cli

root = Path(sys.argv[1])
legacy = root / "ProgramData" / "ClaudeCode" / "managed-settings.json"
system = root / "Program Files" / "ClaudeCode"
registry = json.loads(sys.argv[2])
requested_format = sys.argv[3]
deny_drop_ins = sys.argv[4] == "deny-drop-ins"
render_all = cli.render_all

def read_registry(hive):
    if hive not in registry:
        raise FileNotFoundError
    value = registry[hive]
    if value == "unreadable":
        raise PermissionError("private-registry-error")
    return json.dumps(value)

def guard(event, args):
    if event in {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "socket.connect",
                 "winreg.OpenKey", "winreg.QueryValue"}:
        raise AssertionError(event)
    if event == "os.listdir" and isinstance(args[0], str) and Path(args[0]) == system / "managed-settings.d":
        if deny_drop_ins:
            raise PermissionError(13, "Permission denied")
        if Path(args[0]).is_symlink():
            raise AssertionError("scan listed a linked drop-in folder")
    if event == "open":
        name, _, flags = args
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
            raise AssertionError("scan tried to write")
        if isinstance(name, (str, bytes, Path)):
            path = Path(os.fsdecode(name))
            if path == legacy or path.name in {".hidden.json", "ignore.txt", "managed-mcp.json"}:
                raise AssertionError("scan opened an out-of-scope source")

with patch.object(sys, "platform", "win32"), patch.object(
        claude, "read_windows_registry_settings", side_effect=read_registry, create=True), patch.object(
        claude, "windows_managed_paths", return_value=(system, legacy), create=True), patch.object(
        cli, "render_all", side_effect=lambda runs, fmt, **options: render_all(runs, requested_format, **options)):
    sys.addaudithook(guard)
    fmt = requested_format if requested_format in {"json", "sarif"} else "markdown"
    sys.exit(cli.main(["--agent", "claude", "--format", fmt]))
"""


class WindowsManagedSettingsCase(StartupConfigCase):
    def setUp(self):
        super().setUp()
        self.registry = {}
        self.system = self.root.resolve() / "Program Files" / "ClaudeCode"
        self.system.mkdir(parents=True)
        self.managed = self.system / FILE
        self.drop_ins = self.system / "managed-settings.d"
        self.legacy = self.root.resolve() / "ProgramData" / "ClaudeCode" / FILE

    def scan(self, fmt="json", *, deny_drop_ins=False):
        return subprocess.run(
            [sys.executable, "-B", "-c", SCAN, str(self.root.resolve()), json.dumps(self.registry), fmt,
             "deny-drop-ins" if deny_drop_ins else ""],
            cwd=self.project,
            env={**os.environ, "HOME": str(self.home), "PYTHONPATH": str(ROOT),
                 "CLAUDE_CONFIG_DIR": str(self.home / ".claude"), "CLAUDE_CODE_REMOTE": "false"},
            capture_output=True, text=True, timeout=hang_guard(),
        )

    def write_policy(self, path, data):
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    def reports(self, status=0, **options):
        markdown, structured = self.scan("markdown", **options), self.scan(**options)
        for run in (markdown, structured):
            self.assertEqual(run.returncode, status, run.stderr)
            self.assertTrue(run.stdout)
            if status == 0:
                self.assertEqual(run.stderr, "")
            else:
                self.assertIn("1 thing not checked", run.stderr)
        return markdown.stdout, json.loads(structured.stdout)
