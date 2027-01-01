import json
import os
import plistlib
import subprocess
import sys
from pathlib import Path

from tests.startup_config import StartupConfigCase
from tests.support import ROOT, hang_guard

KEY = "allowManagedHooksOnly"
SOURCE = "managed-settings"
FILE = "managed-settings.json"
MCP_FILE = "managed-mcp.json"
MODE_RULE = "writable_managed_settings"
SYSTEM_FOLDERS = {"darwin": "Library/Application Support/ClaudeCode", "linux": "etc/claude-code"}
SCAN = """
import grp
import json
import os
import pwd
import sys
from pathlib import Path
from unittest.mock import patch

from stay_safe import claude, cli

open_folder = claude.open_folder
render_all = cli.render_all
stat_fd = os.fstat
stat_path = os.stat
group_by_id = grp.getgrgid
user_by_id = pwd.getpwuid
owners = {(device, inode): (owner, group) for device, inode, owner, group in
          json.loads(os.environ["STAY_SAFE_TEST_SYSTEM_OWNERS"])}
home = Path(os.environ["HOME"]).resolve()
system_root = Path(sys.argv[1])
allowed_relative = {part for part in claude.MANAGED_SETTINGS_DIRS.get(sys.platform, Path("/")).parts[1:]}
allowed_relative.update({"managed-settings.json", "managed-settings.d", "managed-mcp.json", "Library", "Managed Preferences",
                         "com.anthropic.claudecode.plist"})
allowed_relative.update(sys.argv[3].split(","))
allowed_home_reads = {home / ".claude" / "settings.json", home / ".claude.json"}

def under_fixture_root(name, parent=None):
    if name == "/" and parent is None:
        name = sys.argv[1]
    return open_folder(name, parent)

def fixture_ownership(info):
    ownership = owners.get((info.st_dev, info.st_ino))
    if ownership is None:
        return info
    return os.stat_result((*info[:4], *ownership, *info[6:]))

def fixture_group_name(gid):
    if gid == 45679:
        return grp.struct_group(("private-managed-group", "", gid, []))
    return group_by_id(gid)

def fixture_user_name(uid):
    if uid == 45678:
        return pwd.struct_passwd(("private-managed-account", "", uid, 45679, "", "", ""))
    return user_by_id(uid)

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
            if leaf.startswith("private-link-target"):
                raise AssertionError("scan opened a managed link target")
            if leaf == "managed-mcp.json":
                raise AssertionError("scan opened managed MCP policy contents")
            if sys.argv[2] == "inventory":
                if home in path.parents and path not in allowed_home_reads:
                    raise AssertionError("scan opened an unexpected home file")
                if not path.is_absolute() and str(path) not in allowed_relative:
                    raise AssertionError("scan opened an unexpected relative file")
                if system_root in path.parents:
                    raise AssertionError("scan opened a system file by absolute path")
            if leaf in {"remote-settings.json", "ignored.json", ".hidden.json", "ignore.txt"}:
                raise AssertionError("scan opened an out-of-scope source")
            if str(name).startswith(("/etc/claude-code", "/etc/codex", "/Library/Application Support/ClaudeCode")):
                raise AssertionError("scan opened actual system settings")
            if leaf in allowed_relative and sys.argv[2] == "forbid":
                if leaf in {"managed-settings.json", "managed-settings.d", "managed-mcp.json", "com.anthropic.claudecode.plist",
                            *sys.argv[3].split(",")}:
                    raise AssertionError("scan opened settings outside Claude Code discovery")
            if (sys.argv[2] == "denied" and leaf == "managed-settings.json"
                    or sys.argv[2] == "deny:" + leaf):
                raise PermissionError(13, "Permission denied", name)

sys.addaudithook(guard)
profile = Path("/Library/Managed Preferences/com.anthropic.claudecode.plist")
with patch.object(claude, "open_folder", side_effect=under_fixture_root), patch.object(
        claude, "MANAGED_PROFILE_PATHS", {sys.platform: profile}, create=True), patch.object(
        os, "fstat", lambda fd: fixture_ownership(stat_fd(fd))), patch.object(
        os, "stat", lambda *args, **kwargs: fixture_ownership(stat_path(*args, **kwargs))), patch.object(
        grp, "getgrgid", fixture_group_name), patch.object(pwd, "getpwuid", fixture_user_name), patch.object(
        cli, "SYSTEM", system_root / "etc/codex"), patch.object(
        cli, "render_all", side_effect=lambda runs, fmt, **opts: render_all(runs, sys.argv[4], **opts)):
    fmt = sys.argv[4] if sys.argv[4] in {"json", "sarif"} else "markdown"
    sys.exit(cli.main(sys.argv[5:] if sys.argv[4] == "short" else ["--format", fmt, *sys.argv[5:]]))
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

    def scan(self, fmt="json", *args, access="read", agent="claude", ownership=None):
        leaves = ",".join(path.name for path in self.drop_ins.iterdir()
                          if not path.name.startswith(".") and path.name.endswith(".json")) if self.drop_ins.is_dir() else ""
        owners = []
        for folder, _, files in os.walk(self.fake_root):
            for path in (Path(folder), *(Path(folder) / name for name in files)):
                if not path.is_symlink():
                    info = path.stat()
                    owners.append((info.st_dev, info.st_ino, *(ownership or {}).get(path, (0, 0))))
        return subprocess.run(
            [sys.executable, "-B", "-c", SCAN, str(self.fake_root), access, leaves, fmt,
             *(("--agent", agent) if agent is not None else ()), *args],
            cwd=self.project, env={"HOME": str(self.home), "PYTHONPATH": str(ROOT),
                                   "STAY_SAFE_TEST_SYSTEM_OWNERS": json.dumps(owners)},
            capture_output=True, text=True, timeout=hang_guard(),
        )

    def write_managed(self, data):
        self.managed.write_text(json.dumps(data), encoding="utf-8")

    def write_profile(self, data, fmt=plistlib.FMT_XML):
        self.profile.write_bytes(plistlib.dumps(data, fmt=fmt))

    def write_drop_in(self, name, data):
        path = self.drop_ins / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def system_path(self, fixture_path):
        return "/" + fixture_path.relative_to(self.fake_root).as_posix()
