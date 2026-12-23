import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import stat
import sys
from tempfile import NamedTemporaryFile


MODES = ("default", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions")
SESSION_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


def scan_args(command):
    if not isinstance(command, str) or any(char in command for char in ";&|<>()\r\n$`"):
        return None
    executable, *args = shlex.split(command) or [""]
    name = Path(executable).name
    if name == "stay-safe":
        return args
    if re.fullmatch(r"python(?:3(?:\.\d+)?)?", name):
        while args and re.fullmatch(r"-[IB]+", args[0]):
            args = args[1:]
        if args[:2] == ["-m", "stay_safe"]:
            return args[2:]
        if args and Path(args[0]).name == "stay_safe":
            return args[1:]
    return None


def record_mode(event):
    if event.get("hook_event_name") != "PreToolUse" or event.get("tool_name") != "Bash":
        return
    session = event.get("session_id")
    if not isinstance(session, str) or not SESSION_ID.fullmatch(session):
        return
    args = scan_args(event.get("tool_input", {}).get("command"))
    if args is None:
        return
    mode = event.get("permission_mode")
    digest = hashlib.sha256(json.dumps(args).encode("ascii")).hexdigest()
    uid = os.getuid()
    root = Path(os.environ.get("TMPDIR") or "/tmp") / f"stay-safe-claude-mode-{uid}"
    root.mkdir(mode=0o700, exist_ok=True)
    info = root.lstat()
    if info.st_uid != uid or info.st_mode != stat.S_IFDIR | 0o700:
        return
    with NamedTemporaryFile(mode="w", encoding="ascii", dir=root, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump([digest, mode if mode in MODES else None], stream)
            stream.close()
            temporary.replace(root / session)
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__" and sys.platform.startswith("linux"):
    try:
        record_mode(json.load(sys.stdin))
    except (AttributeError, OSError, ValueError):
        pass
