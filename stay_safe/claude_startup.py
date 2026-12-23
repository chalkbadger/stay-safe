import os
from pathlib import Path, PurePosixPath
import sys

from .git_objects import metadata
from .rules import CLAUDE_STARTUP


MARKER = "CLAUDECODE"
OFF = "--dangerously-skip-permissions"
ALLOW = "--allow-dangerously-skip-permissions"
MODE = "--permission-mode"
MODES = ("default", "manual", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions")
BYPASS = f"{MODE} bypassPermissions"
LIMIT = "This report cannot see mode changes after startup or how Claude Code starts from other terminals, aliases or apps."
OUTSIDE = "Claude Code start-up flags weren't visible because this scan ran outside Claude Code."
SNAPSHOT = "A scan with --config checks the selected files. It leaves Claude Code start-up flags unchecked."
UNREADABLE = "Claude Code start-up flags: stay-safe couldn't read this session's launch options."
UNKNOWN_MODE = "Claude Code start-up flags: stay-safe couldn't identify the mode supplied to --permission-mode."


def linux_parent(pid):
    stat = metadata(Path(f"/proc/{pid}/stat"), 8192)
    return int(stat.rsplit(b") ", 1)[1].split()[1])


def linux_arguments(pid):
    data = metadata(Path(f"/proc/{pid}/cmdline"), 1024 * 1024)
    if not data.endswith(b"\0"):
        raise ValueError
    return data[:-1].split(b"\0")


def claude_options(words):
    program = PurePosixPath(os.fsdecode(words[0])).name
    if program == "claude":
        return words[1:]
    if program == "node" and len(words) > 1:
        script = PurePosixPath(os.fsdecode(words[1]))
        if script.parts[-3:] == ("@anthropic-ai", "claude-code", "cli.js"):
            return words[2:]
    return None


def running_options():
    if sys.platform.startswith("linux"):
        arguments, parent = linux_arguments, linux_parent
    elif sys.platform == "darwin":
        from .macos_process import arguments, parent
    else:
        return None

    pid = os.getppid()
    for _ in range(64):
        if pid <= 1:
            return None
        words = arguments(pid)
        if words and (options := claude_options(words)) is not None:
            if options and not any(options):
                return None
            return options
        pid = parent(pid)
    return None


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


def finding(flag):
    if flag == ALLOW:
        meaning = "This makes bypass mode available. In interactive plan mode, commands and edits can run without asking."
    else:
        meaning = "Claude Code requested permission prompts off at start-up. Commands and edits can run without asking."
    advice = f"Restart Claude Code without `{flag}`."
    return {"rule": CLAUDE_STARTUP.id, "entry": f"startup:{flag}", "configured_evidence": [flag],
            "explanation": f"Started with `{flag}`. {meaning}", "incidents": list(CLAUDE_STARTUP.incidents), "advice": advice}


def inspect(discovered):
    if not discovered:
        return [SNAPSHOT, LIMIT], [], []
    if os.environ.get(MARKER) != "1":
        return [OUTSIDE, LIMIT], [], []
    try:
        options = running_options()
    except (OSError, ValueError, IndexError, ImportError, AttributeError):
        options = None
    if options is None:
        return [LIMIT], [], [UNREADABLE]
    names, unknown_mode = permissions(options)
    risks = [finding(name) for name in names if name in (OFF, ALLOW, BYPASS)]
    scope = [f"Claude Code started with `{name}`." for name in names if name not in (OFF, ALLOW, BYPASS)]
    if not names and not unknown_mode:
        scope.append("stay-safe found no supported permission options on this Claude Code session's launch.")
    return [*scope, LIMIT], risks, [UNKNOWN_MODE] if unknown_mode else []
