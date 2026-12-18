import json
import plistlib
import subprocess
import sys

from tests.startup_config import StartupConfigCase
from tests.support import ROOT

KEY = "allowManagedHooksOnly"
SOURCE = "managed-settings"
FILE = "managed-settings.json"
SYSTEM_FOLDERS = {"darwin": "Library/Application Support/ClaudeCode", "linux": "etc/claude-code"}
SCAN = """
import os
import sys
from pathlib import Path
from unittest.mock import patch

from stay_safe import claude, cli

open_folder = claude.open_folder
render_all = cli.render_all
home = Path(os.environ["HOME"]).resolve()
system_root = Path(sys.argv[1])
allowed_relative = {part for part in claude.MANAGED_SETTINGS_DIRS.get(sys.platform, Path("/")).parts[1:]}
allowed_relative.update({"managed-settings.json", "managed-settings.d", "Library", "Managed Preferences",
                         "com.anthropic.claudecode.plist"})
allowed_relative.update(sys.argv[3].split(","))
allowed_home_reads = {home / ".claude" / "settings.json", home / ".claude.json"}

def under_fixture_root(name, parent=None):
    if name == "/" and parent is None:
        name = sys.argv[1]
    return open_folder(name, parent)

def guard(event, args):
    if event in {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "socket.connect"}:
        raise AssertionError(event)
    if event == "open":
        name, _, flags = args
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
            raise AssertionError("scan tried to write")
        if isinstance(name, (str, bytes, Path)):
            path = Path(os.fsdecode(name))
            leaf = path.name
            if sys.argv[2] == "inventory":
                if home in path.parents and path not in allowed_home_reads:
                    raise AssertionError("scan opened an unexpected home file")
                if not path.is_absolute() and str(path) not in allowed_relative:
                    raise AssertionError("scan opened an unexpected relative file")
                if system_root in path.parents:
                    raise AssertionError("scan opened a system file by absolute path")
            if leaf in {"remote-settings.json", "ignored.json", ".hidden.json", "ignore.txt"}:
                raise AssertionError("scan opened an out-of-scope source")
            if str(name).startswith(("/etc/claude-code", "/Library/Application Support/ClaudeCode")):
                raise AssertionError("scan opened actual system settings")
            if leaf in allowed_relative and sys.argv[2] == "forbid":
                if leaf in {"managed-settings.json", "managed-settings.d", "com.anthropic.claudecode.plist",
                            *sys.argv[3].split(",")}:
                    raise AssertionError("scan opened settings outside Claude Code discovery")
            if (sys.argv[2] == "denied" and leaf == "managed-settings.json"
                    or sys.argv[2] == "deny:" + leaf):
                raise PermissionError(13, "Permission denied", name)

sys.addaudithook(guard)
profile = Path("/Library/Managed Preferences/com.anthropic.claudecode.plist")
with patch.object(claude, "open_folder", side_effect=under_fixture_root), patch.object(
        claude, "MANAGED_PROFILE_PATHS", {sys.platform: profile}, create=True), patch.object(
        cli, "render_all", side_effect=lambda runs, fmt, **opts: render_all(runs, sys.argv[4], **opts)):
    fmt = sys.argv[4] if sys.argv[4] in {"json", "sarif"} else "markdown"
    sys.exit(cli.main(["--format", fmt, *sys.argv[5:]]))
"""


class ManagedSettingsCase(StartupConfigCase):
    def setUp(self):
        super().setUp()
        if sys.platform not in SYSTEM_FOLDERS:
            self.skipTest("system managed settings discovery is supported on macOS and Linux")
        self.fake_root = self.root.resolve() / "system-root"
        self.system = self.fake_root / SYSTEM_FOLDERS[sys.platform]
        self.system.mkdir(parents=True)
        self.managed = self.system / FILE
        (self.home / ".claude" / "remote-settings.json").write_text(json.dumps({KEY: False}), encoding="utf-8")
        (self.home / ".claude" / "another-policy.json").write_text(json.dumps({KEY: False}), encoding="utf-8")
        self.drop_ins = self.system / "managed-settings.d"
        self.drop_ins.mkdir()
        (self.drop_ins / ".hidden.json").write_text(json.dumps({KEY: False}), encoding="utf-8")
        (self.drop_ins / "ignore.txt").write_text(json.dumps({KEY: False}), encoding="utf-8")
        self.profile = self.fake_root / "Library/Managed Preferences/com.anthropic.claudecode.plist"
        self.profile.parent.mkdir(parents=True, exist_ok=True)

    def scan(self, fmt="json", *args, access="read", agent="claude"):
        leaves = ",".join(path.name for path in self.drop_ins.iterdir()
                          if not path.name.startswith(".") and path.name.endswith(".json")) if self.drop_ins.is_dir() else ""
        return subprocess.run(
            [sys.executable, "-B", "-c", SCAN, str(self.fake_root), access, leaves, fmt,
             "--agent", agent, *args],
            cwd=self.project, env={"HOME": str(self.home), "PYTHONPATH": str(ROOT)},
            capture_output=True, text=True, timeout=10,
        )

    def write_managed(self, data):
        self.managed.write_text(json.dumps(data), encoding="utf-8")

    def write_profile(self, data, fmt=plistlib.FMT_XML):
        self.profile.write_bytes(plistlib.dumps(data, fmt=fmt))

    def write_drop_in(self, name, data):
        path = self.drop_ins / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path
