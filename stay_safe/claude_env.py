from dataclasses import dataclass
import os
from pathlib import Path
import stat

from . import claude
from .scheduled_launches import directory_names


def children(folder):
    if os.name == "nt":
        from .windows_readers import checked_directory

        with checked_directory(folder) as directory:
            yield from directory_names(directory)
    else:
        yield from directory_names(folder)


def search():
    found, problems = [], set()
    remaining = claude.ENV_ENTRY_LIMIT
    limit = f"The .env search reached its {claude.ENV_ENTRY_LIMIT:,}-entry limit."
    unread = "Stay-safe couldn't search part of the project for .env files."

    def visit(name, parent, prefix):
        nonlocal remaining
        folder = claude.open_folder(name, parent)
        try:
            if parent is None and os.name != "nt":
                here, opened = Path(".").lstat(), os.fstat(folder)
                if (here.st_dev, here.st_ino) != (opened.st_dev, opened.st_ino):
                    problems.add(unread)
                    return
            folders = []
            for leaf in children(folder):
                if not remaining:
                    problems.add(limit)
                    return
                remaining -= 1
                if leaf in (".git", "node_modules"):
                    continue
                try:
                    info = claude.folder_entry_metadata(leaf, folder)
                except OSError:
                    problems.add(unread)
                    continue
                link = stat.S_ISLNK(info.st_mode) or (os.name == "nt" and
                        info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
                if leaf == ".env" and (link or stat.S_ISREG(info.st_mode)):
                    found.append(prefix + (leaf,))
                elif not link and stat.S_ISDIR(info.st_mode):
                    folders.append(leaf)
            for child in folders:
                if limit in problems:
                    break
                try:
                    visit(child, folder, prefix + (child,))
                except (OSError, RecursionError):
                    problems.add(unread)
        finally:
            claude.close_folder(folder)

    try:
        visit(Path(".").absolute(), None, ())
    except OSError:
        problems.add(unread)
    return found, " ".join(sorted(problems))


def parts(path):
    if not path or not path.is_absolute():
        return None
    if os.name == "nt":
        drive = path.anchor[:2]
        if not drive.endswith(":"):
            return None
        return (drive[0].lower(), *path.parts[1:])
    return path.parts[1:]


def segment(pattern, name):
    first, *rest = pattern.split("*")
    if not rest:
        return first == name
    last = rest.pop()
    if not name.startswith(first) or not name.endswith(last):
        return False
    start = len(first)
    for piece in rest:
        index = name.find(piece, start)
        if index < 0:
            return False
        start = index + len(piece)
    return start + len(last) <= len(name)


def parse(rule, scope, cwd, home):
    if rule == "Read":
        return False, True, (), ("**",)
    if not rule.startswith("Read(") or not rule.endswith(")"):
        return None
    raw = rule[5:-1]
    exception = raw.startswith("!")
    path = raw[1:] if exception else raw
    anchored = not exception and path.startswith(("/", "~/"))
    prefix = ()
    if exception:
        path = path.removeprefix("./").lstrip("/")
    elif path.startswith("//"):
        if cwd is None:
            return None
        prefix, path = cwd, path[2:]
    elif path.startswith(("~/", "/")):
        if path.startswith("~/") or scope == "user":
            if home is None or cwd is None:
                return None
            base = home
            if not path.startswith("~/"):
                override = os.environ.get("CLAUDE_CONFIG_DIR")
                base = parts(Path(override).absolute()) if override else (*home, ".claude")
                if base is None:
                    return None
            prefix = cwd[len(base):] if cwd[:len(base)] == base else None
        elif scope != "project":
            return None
        path = path.split("/", 1)[1]
    else:
        path = path.removeprefix("./")
    patterns = tuple(path.split("/"))
    if (raw != raw.strip() or any(c in path for c in "[]\\?{}\n\r\t") or
            any(p in ("", ".", "..") or p.strip() != p or "**" in p and p != "**" for p in patterns)):
        return None
    if not anchored and patterns[0] != "**" and not raw.removeprefix("!").startswith(("./", "/")) and (
            len(patterns) == 1 or len(patterns) == 2 and patterns[-1] == "**"):
        patterns = ("**", *patterns)
    return exception, anchored, prefix, patterns


def matches(patterns, path, general):
    states = {0}
    for index, name in enumerate(path):
        following = set()
        for pos in states:
            while pos < len(patterns) and patterns[pos] == "**":
                following.add(pos)
                pos += 1
            if pos < len(patterns) and segment(patterns[pos], name):
                following.add(pos + 1)
        if index < len(path) - 1:
            if len(patterns) in following or patterns[-1] == "**" and len(patterns) - 1 in following:
                return "directory"
        elif patterns[-1] == "**" and len(patterns) - 1 in states:
            return "file"
        elif len(patterns) in following:
            if not general or len(patterns) >= 2 and patterns[-2] == "**" and len(patterns) - 2 in following:
                return "file"
        states = following
    return None


def coverage(rules, file):
    protected = False
    general = not file
    for parsed in rules:
        if parsed is None:
            protected = None
            continue
        exception, anchored, prefix, patterns = parsed
        if prefix is None:
            continue
        match = matches(patterns, prefix + (file or (".env",)), general and not exception)
        if exception:
            if match:
                protected = False
            elif general and protected and (patterns[-1] == "**" or segment(patterns[-1], ".env")):
                protected = False
        elif match:
            if anchored or match == "directory":
                return True
            protected = True
    return protected


def evaluate(layers, found, managed_only, readers, managed_checked):
    from .claude_web import table

    try:
        cwd = parts(Path(".").absolute())
    except OSError:
        cwd = None
    home = parts(claude.user_home())
    groups = []
    for scope, data in layers:
        if managed_only and scope != "managed":
            continue
        for key in ("deny", "ask"):
            values = table(data.get("permissions")).get(key, [])
            if not isinstance(values, list):
                continue
            group = []
            for position, rule in enumerate(values, 1):
                if not isinstance(rule, str):
                    continue
                if rule.strip() != "Read" and not rule.strip().startswith(("Read(", "Read ", "Read\t")):
                    continue
                parsed = parse(rule, scope, cwd, home)
                if parsed is not None:
                    if scope == "managed":
                        managed_checked.add(rule)
                    for reader in readers.values():
                        if reader.web_settings is data:
                            reader.checked_rules.add((key, position))
                group.append(parsed)
            if group:
                groups.append(group)
    uncertain = False
    for file in found or [()]:
        results = [coverage(group, file) for group in groups]
        if True not in results:
            if None not in results:
                return False
            uncertain = True
    return None if uncertain else True


@dataclass
class EnvCheck:
    count: int
    nested: bool
    partial: str
    covered: object
    managed_checked: set


def check(readers, scopes, resolution):
    from .claude_web import permission_layers, table

    found, partial = search()
    layers, _, _ = permission_layers(readers, scopes, resolution)
    locked = resolution and resolution.lock_source(claude.MANAGED_PERMISSION_RULES)
    enabled = any(table(data.get("sandbox")).get("enabled") is True for _, data in layers)
    managed_checked = set()
    covered = evaluate(layers, found, locked, readers, managed_checked) if found or enabled else False
    return EnvCheck(len(found), any(len(file) > 1 for file in found), partial, covered, managed_checked)
