import os
from plistlib import InvalidFileException, loads
import re
import stat
import sys
from xml.parsers.expat import ExpatError

from . import inventory
from .codex import MAX_BYTES, open_input, public_name, user_home
from .project_launches import ASSIGNMENT, PROJECT_UNREAD, command_words, flag_options, launch_entries

SYSTEMD = ".config/systemd/user"
LAUNCH_AGENTS = "Library/LaunchAgents"
DIRECTORY_LIMIT = 512
SOURCE_LIMIT = 64
TIMER_KEYS = {"OnActiveSec", "OnBootSec", "OnStartupSec", "OnUnitActiveSec", "OnUnitInactiveSec", "OnCalendar"}
CALENDAR_KEYS = {"Minute", "Hour", "Day", "Weekday", "Month"}
DIRECT_EXECUTABLE = re.compile(r"(?:/[^/]+)*/[\w.+-]+|[\w.+-]+")
WRAPPERS = {"sh", "bash", "dash", "zsh", "fish", "ksh", "csh", "tcsh", "env", "busybox"}
UNIT_WORD = r"""(?:[^\s'"\\`$%#;&|()<>]+|'[^'\\$%]*'|"[^"\\$%]*")"""
DIRECT_COMMAND = re.compile(UNIT_WORD + rf"(?:[ \t]+{UNIT_WORD})*")
SCHEDULER_SCOPE = "User crontab was not read. Job status was not checked."


def source_label(root, name):
    return f"~/{root}/{name}"


def read_source(directory, name):
    if not stat.S_ISREG(os.stat(name, dir_fd=directory, follow_symlinks=False).st_mode):
        raise ValueError
    with os.fdopen(open_input(name, dir_fd=directory), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            raise ValueError
        content = stream.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise ValueError
    return content


def selected_names(directory, suffix, gaps, root):
    names = []
    with os.scandir(directory) as records:
        for index, record in enumerate(records, 1):
            if index > DIRECTORY_LIMIT:
                gaps.append(PROJECT_UNREAD.format(f"~/{root}", "The directory exceeds the 512-entry limit."))
                return []
            if record.name.endswith(suffix):
                names.append(record.name)
    if len(names) > SOURCE_LIMIT:
        gaps.append(PROJECT_UNREAD.format(f"~/{root}", "Only the first 64 matching files were checked."))
    return sorted(names)[:SOURCE_LIMIT]


def unit_assignments(directory, name, section, keys):
    current = None
    for number, line in enumerate(read_source(directory, name).decode("utf-8").splitlines(), 1):
        text = line.strip()
        if not text or text.startswith(("#", ";")):
            continue
        if text.endswith("\\") or "\x00" in text:
            raise ValueError
        if re.fullmatch(r"\[[^\[\]]+\]", text):
            current = text[1:-1]
        else:
            key, separator, value = text.partition("=")
            if current is None or not separator:
                raise ValueError
            if current == section and key.rstrip() in keys:
                yield number, key.rstrip(), value.strip()


def timer_service(directory, name):
    target = name.removesuffix(".timer") + ".service"
    scheduled = False
    for _, key, value in unit_assignments(directory, name, "Timer", TIMER_KEYS | {"Unit"}):
        if key == "Unit":
            target = value or name.removesuffix(".timer") + ".service"
        elif value:
            if "$" in value or "%" in value:
                raise ValueError
            scheduled = True
        else:
            scheduled = False
    if scheduled:
        if not public_name(target) or not target.endswith(".service"):
            raise ValueError
        return target


def direct_options(words):
    executable = words[0]
    name = executable.rsplit("/", 1)[-1]
    if not DIRECT_EXECUTABLE.fullmatch(executable) or name in WRAPPERS or name.endswith(".sh"):
        raise ValueError
    return flag_options([name, *words[1:]], literal=True)


def service_launches(directory, name, path, gaps):
    commands = []
    service_type = None
    for line, key, value in unit_assignments(directory, name, "Service", {"ExecStart", "Type"}):
        if key == "Type":
            service_type = value
        elif value:
            commands.append((line, value))
        else:
            commands.clear()
    if len(commands) > 1 and service_type != "oneshot":
        raise ValueError
    for line, command in commands:
        try:
            if not DIRECT_COMMAND.fullmatch(command) or command[0] in "-+!@:" or ASSIGNMENT.match(command):
                raise ValueError
            (words, _), = command_words(command)
            words = [word[1:-1] if word.startswith(("'", '"')) else word for word in words]
            yield from ((line, tool, flag) for tool, flag in direct_options(words))
        except (ValueError, IndexError):
            gaps.append(PROJECT_UNREAD.format(path, f"Line {line} has an unsupported ExecStart command."))


def systemd_launches(directory, names, gaps, sources):
    services = {}
    for name in names:
        path = source_label(SYSTEMD, name)
        try:
            target = timer_service(directory, name)
        except (OSError, ValueError) as error:
            sources.outcome(path, error)
            gaps.append(PROJECT_UNREAD.format(path, "The timer could not be read as a literal local definition."))
            continue
        sources.add(path)
        if target:
            services.setdefault(target, []).append(name)
    for name, timers in services.items():
        path = source_label(SYSTEMD, name)
        triggers = ", ".join(f"`{timer}`" for timer in timers)
        note = f" The systemd timer files {triggers} select this service."
        try:
            found = list(service_launches(directory, name, path, gaps))
        except (OSError, ValueError) as error:
            sources.outcome(path, error)
            gaps.append(PROJECT_UNREAD.format(path, f"The service for {triggers} could not be checked."))
            continue
        sources.add(path)
        yield from launch_entries(f"systemd-{name}", path, found, source_note=note, scheduled=True)


class UniqueKeys(dict):
    def __setitem__(self, key, value):
        if key in self:
            raise ValueError
        super().__setitem__(key, value)


def calendar_dictionary(value):
    return (isinstance(value, dict) and value.keys() <= CALENDAR_KEYS
            and all(type(number) is int for number in value.values()))


def plist_launches(directory, name):
    job = loads(read_source(directory, name), dict_type=UniqueKeys)
    if not isinstance(job, dict):
        raise ValueError
    if "StartInterval" not in job and "StartCalendarInterval" not in job:
        return []
    if "StartInterval" in job:
        interval = job["StartInterval"]
        if type(interval) is not int or interval <= 0:
            raise ValueError
    if "StartCalendarInterval" in job:
        calendar = job["StartCalendarInterval"]
        schedules = calendar if isinstance(calendar, list) else [calendar]
        if not schedules or not all(calendar_dictionary(value) for value in schedules):
            raise ValueError
    words = job.get("ProgramArguments")
    if ("Program" in job or "BundleProgram" in job or job.get("EnableGlobbing", False) is not False
            or not isinstance(words, list) or not words
            or any(not isinstance(word, str) or "\x00" in word for word in words)):
        raise ValueError
    return [(1, tool, flag) for tool, flag in direct_options(words)]


def launch_agent_launches(directory, names, gaps, sources):
    for name in names:
        path = source_label(LAUNCH_AGENTS, name)
        try:
            found = plist_launches(directory, name)
        except (OSError, ValueError, InvalidFileException, ExpatError, RecursionError, LookupError, AttributeError,
                OverflowError) as error:
            sources.outcome(path, error)
            gaps.append(PROJECT_UNREAD.format(path, "The plist or its scheduled ProgramArguments could not be checked."))
            continue
        sources.add(path)
        yield from launch_entries(f"launch-agent-{name}", path, found, key="ProgramArguments",
                                  source_note=" The LaunchAgent file specifies a schedule.",
                                  scheduled=True)


def inspect(sources=None):
    sources = sources or inventory.Inventory()
    home = user_home()
    if home is None or not home.is_absolute() or os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        return [], []
    if sys.platform.startswith("linux"):
        root, suffix, reader = SYSTEMD, ".timer", systemd_launches
    elif sys.platform == "darwin":
        root, suffix, reader = LAUNCH_AGENTS, ".plist", launch_agent_launches
    else:
        return [], []

    entries, gaps, descriptors = [], [], []
    try:
        (home / root).lstat()
        directory = os.open(home, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        descriptors.append(directory)
        label = "~"
        for part in root.split("/"):
            label += "/" + part
            if stat.S_ISLNK(os.stat(part, dir_fd=directory, follow_symlinks=False).st_mode):
                gaps.append(PROJECT_UNREAD.format(f"~/{root}", f"`{label}` is a symbolic link."))
                break
            directory = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            descriptors.append(directory)
        else:
            names = selected_names(directory, suffix, gaps, root)
            visible = [name for name in names if public_name(name)]
            if len(visible) != len(names):
                gaps.append(PROJECT_UNREAD.format(f"~/{root}", "Some selected names were withheld and not checked."))
            for number in range(len(names) - len(visible)):
                sources.skipped(f"Scheduler file {number + 1} (name withheld)", "The name did not pass the public name check.")
            entries.extend(reader(directory, visible, gaps, sources))
    except FileNotFoundError:
        pass
    except OSError:
        gaps.append(PROJECT_UNREAD.format(f"~/{root}", "The scheduler directory could not be checked."))
    finally:
        for directory in descriptors:
            os.close(directory)
    if entries:
        entries[0]["facts"]["scheduler_scope"] = SCHEDULER_SCOPE
    return entries, gaps
