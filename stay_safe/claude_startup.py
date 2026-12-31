import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
from time import time

from .codex import open_input
from .git_objects import metadata
from .rules import CLAUDE_STARTUP


MARKER = "CLAUDECODE"
OFF = "--dangerously-skip-permissions"
ALLOW = "--allow-dangerously-skip-permissions"
MODE = "--permission-mode"
MODES = ("default", "manual", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions")
BYPASS = f"{MODE} bypassPermissions"
LIVE_BYPASS = "permission_mode:bypassPermissions"
SESSION_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
LIVE_RECORD_SECONDS = 5
WITHOUT_PROMPTS = "Commands and edits can run without asking."
LIMIT = (
    "Other launch options, such as `--settings`, `--allowedTools` and `--mcp-config`, go unchecked.",
    "This report cannot see mode changes after startup or how Claude Code starts from other terminals, aliases or apps.",
)
OUTSIDE = "Claude Code start-up flags weren't visible because this scan ran outside Claude Code."
SNAPSHOT = "A scan with --config checks the selected files. It leaves Claude Code start-up flags unchecked."
UNREADABLE = "Claude Code start-up flags: stay-safe couldn't read this session's launch options."
NO_PROCESS = "Claude Code start-up flags: stay-safe found no Claude Code process above this scan."
UNKNOWN_MODE = "Claude Code start-up flags: stay-safe couldn't identify the mode supplied to --permission-mode."


def linux_parent(pid):
    stat = metadata(Path(f"/proc/{pid}/stat"), 8192)
    return int(stat.rsplit(b") ", 1)[1].split()[1])


def linux_arguments(pid):
    data = metadata(Path(f"/proc/{pid}/cmdline"), 1024 * 1024)
    if not data.endswith(b"\0"):
        raise ValueError
    return data[:-1].split(b"\0")


def running_options():
    if sys.platform.startswith("linux"):
        arguments, parent = linux_arguments, linux_parent
    elif sys.platform == "darwin":
        from .macos_process import arguments, parent
    else:
        raise ValueError

    pid = os.getppid()
    for _ in range(64):
        if pid <= 1:
            return None
        words = arguments(pid)
        if words and PurePosixPath(os.fsdecode(words[0])).name == "claude":
            options = words[1:]
            if options and not any(options):
                raise ValueError
            return options
        pid = parent(pid)
    raise ValueError


def permissions(options):
    names, unknown_mode = [], False
    words = iter(options)
    for word in words:
        if word == b"--":
            break
        if word in (OFF.encode(), ALLOW.encode()):
            names.append(word.decode("ascii"))
            continue
        name, equals, value = word.partition(b"=")
        if name == MODE.encode():
            value = value if equals else next(words, b"")
            mode = next((known for known in MODES if known.encode() == value), None)
            if mode is None:
                unknown_mode = True
                if not equals and value.startswith(b"--"):
                    break
            else:
                names.append(f"{MODE} {mode}")
    return list(dict.fromkeys(names)), unknown_mode


def is_startup_flag(risk):
    return risk["rule"] == CLAUDE_STARTUP.id and risk["entry"] != LIVE_BYPASS


def finding(flag):
    if flag == ALLOW:
        title = "Bypass mode is available from startup"
        meaning = "This makes bypass mode available. In interactive plan mode, commands and edits can run without asking."
    else:
        title = "Claude Code started with a flag that turns off permission prompts"
        meaning = f"Claude Code requested permission prompts off at start-up. {WITHOUT_PROMPTS}"
    advice = f"Restart Claude Code without `{flag}`."
    return {"rule": CLAUDE_STARTUP.id, "entry": f"startup:{flag}", "configured_evidence": [flag],
            "title": title, "explanation": f"Started with `{flag}`. {meaning}", "incidents": list(CLAUDE_STARTUP.incidents), "advice": advice}


def live_mode():
    session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not sys.platform.startswith("linux") or not SESSION_ID.fullmatch(session):
        return None
    uid = os.getuid()
    root = Path(os.environ.get("TMPDIR") or "/tmp") / f"stay-safe-claude-mode-{uid}"
    try:
        directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            info = os.fstat(directory)
            if info.st_uid != uid or stat.S_IMODE(info.st_mode) != 0o700:
                return None
            with os.fdopen(open_input(session, dir_fd=directory), "rb") as stream:
                info = os.fstat(stream.fileno())
                if (not stat.S_ISREG(info.st_mode) or info.st_uid != uid or info.st_nlink != 1
                        or not 0 <= time() - info.st_mtime <= LIVE_RECORD_SECONDS):
                    return None
                digest, mode = json.loads(stream.read(128))
        finally:
            os.close(directory)
    except (OSError, ValueError, TypeError):
        return None
    expected = hashlib.sha256(json.dumps(sys.argv[1:]).encode("ascii")).hexdigest()
    return mode if digest == expected and mode in MODES and mode != "manual" else None


def live_evidence(mode):
    if mode is None:
        return list(LIMIT), []
    scope = [
        LIMIT[0],
        f"Claude Code reported `{mode}` for the latest Stay Safe command in this session, just before this scan, "
        "and this report cannot see how Claude Code starts from other terminals, aliases or apps.",
        "Other agents in this session, including the main conversation or a subagent, can run in another mode.",
    ]
    risks = []
    if mode == "bypassPermissions":
        risks.append({"rule": CLAUDE_STARTUP.id, "entry": LIVE_BYPASS, "configured_evidence": [mode],
                      "title": "Claude Code reported bypass mode before this scan",
                      "explanation": WITHOUT_PROMPTS,
                      "incidents": list(CLAUDE_STARTUP.incidents),
                      "advice": "Leave bypass mode (in the CLI, Shift+Tab cycles modes)."})
    return scope, risks


def excluded_sources(options, names, mode):
    sources = {"user", "project", "local"}
    if mode == "dontAsk" or f"{MODE} dontAsk" in names:
        return sources | {"managed"}
    excluded = set()
    words = iter(options)
    for word in words:
        if word == b"--":
            break
        name, equals, value = word.partition(b"=")
        if name in (b"--print", b"-p"):
            return sources | {"managed"}
        if name == b"--permission-prompts" and (value if equals else next(words, b"")) == b"none":
            return sources | {"managed"}
        if name == b"--setting-sources":
            included = (value if equals else next(words, b"")).split(b",")
            excluded.update(source for source in sources if source.encode() not in included)
    return excluded


def inspect(discovered):
    if not discovered:
        return [SNAPSHOT, *LIMIT], [], [], set()
    if os.environ.get(MARKER) != "1":
        return [OUTSIDE, *LIMIT], [], [], set()
    try:
        options = running_options()
    except (OSError, ValueError, IndexError, ImportError, AttributeError):
        return list(LIMIT), [], [UNREADABLE], set()
    if options is None:
        return list(LIMIT), [], [NO_PROCESS], set()
    mode = live_mode()
    limits, live_risks = live_evidence(mode)
    names, unknown_mode = permissions(options)
    risks = [finding(name) for name in names if name in (OFF, ALLOW, BYPASS)]
    scope = [f"Claude Code started with `{name}`." for name in names if name not in (OFF, ALLOW, BYPASS)]
    if not names and not unknown_mode:
        scope.append("stay-safe found no supported permission options on this Claude Code session's launch.")
    return [*scope, *limits], [*risks, *live_risks], [UNKNOWN_MODE] if unknown_mode else [], excluded_sources(options, names, mode)
