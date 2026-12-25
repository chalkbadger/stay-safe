"""Report local apply_patch targets covered by the Codex home's legacy write list."""

import hashlib
import json
import os
from pathlib import Path
import sys

try:
    import tomllib
except ImportError:
    tomllib = None


GAP = "Stay Safe: Edits outside the project aren't being checked in this session."
PATCH_HEADERS = ("*** Add File: ", "*** Update File: ", "*** Delete File: ", "*** Move to: ")


def patch_targets(command):
    lines = command.strip().split("\n")
    if lines[0].strip() in {"<<EOF", "<<'EOF'", '<<"EOF"'} and lines[-1].endswith("EOF"):
        lines = lines[1:-1]
    if len(lines) < 3 or lines[0].strip() != "*** Begin Patch" or lines[-1].strip() != "*** End Patch":
        return
    if lines[1].startswith("*** Environment ID: "):
        return
    for line in lines[1:-1]:
        for header in PATCH_HEADERS:
            if line.startswith(header):
                name = line[len(header):].strip()
                if name:
                    yield name
                break


def absolute_path(base, name):
    # Codex folds parent components before invoking the local patch tool.
    return Path(os.path.normpath(base / name))


def write_roots(config):
    if tomllib is None:
        raise ValueError("TOML reader unavailable")
    try:
        with config.open("rb") as source:
            settings = tomllib.load(source)
    except FileNotFoundError:
        return {}
    if settings.get("sandbox_mode", "workspace-write") != "workspace-write" or "default_permissions" in settings:
        return {}
    table = settings.get("sandbox_workspace_write", {})
    roots = table.get("writable_roots", []) if isinstance(table, dict) else None
    if not isinstance(roots, list) or any(not isinstance(root, str) or not root or "\0" in root for root in roots):
        raise ValueError("Invalid writable_roots")
    return {absolute_path(config.parent, home_relative(root)).resolve(): root for root in reversed(roots)}


def home_relative(root):
    if root == "~" or root.startswith("~/"):
        return Path.home() / root[2:]
    return root


def first_notice(state, session, key):
    # Empty, exclusive markers keep deduplication atomic across simultaneous hooks.
    # The names contain neither raw paths nor session IDs.
    marker = hashlib.sha256(os.fsencode(json.dumps([session, key]))).hexdigest()
    state.mkdir(mode=0o700, exist_ok=True)
    try:
        with (state / marker).open("xb"):
            pass
    except FileExistsError:
        return False
    return True


def visible(value):
    return "".join(char if char.isprintable() else ascii(char)[1:-1] for char in str(value))


def notices(event):
    if (event.get("hook_event_name") != "PreToolUse" or event.get("tool_name") != "apply_patch"
            or event.get("tool_target_is_remote")):
        return []
    command = event.get("tool_input", {}).get("command")
    session = event.get("session_id")
    cwd = event.get("cwd")
    if not all(isinstance(value, str) and value for value in (command, session, cwd)):
        return []
    project = Path(event.get("workspace_cwd") or cwd)
    config = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
    state = config.parent / "stay-safe-edit-notices"
    try:
        paths = [absolute_path(Path(cwd), name).resolve() for name in patch_targets(command)]
        if not paths:
            return []
        project = project.resolve()
        roots = write_roots(config)
        matches = {
            root for path in paths if not path.is_relative_to(project)
            for root in roots if path.is_relative_to(root)
        }
        if not matches:
            return []
        folders = [visible(label) for root, label in roots.items()
                   if root in matches and first_notice(state, session, str(root))]
    except (OSError, RuntimeError, ValueError):
        try:
            if not first_notice(state, session, None):
                return []
        except OSError:
            pass
        return [GAP]
    return [
        f"Stay Safe: This edit is outside the project. Your settings list {folder} as writable without asking. "
        f"To have Codex ask first, remove {folder} from writable_roots in {visible(config)}."
        for folder in folders
    ]


if __name__ == "__main__":
    messages = notices(json.load(sys.stdin))
    if messages:
        print(json.dumps({"systemMessage": "\n".join(messages)}))
