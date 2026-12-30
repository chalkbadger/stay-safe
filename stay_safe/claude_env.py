from dataclasses import dataclass
import os
from pathlib import Path
import re
import stat

from . import claude
from .scheduled_launches import directory_names
from .claude_web import permission_layers, table


SHARED = {".env.example", ".env.sample", ".env.template", ".env.dist"}
COMMON = {".env"} | {f".env.{name}{suffix}" for name in
                     ("local", "dev", "development", "prod", "production", "staging", "test")
                     for suffix in ("", ".local")}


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
                candidate = leaf == ".env" or leaf.startswith(".env.") and leaf not in SHARED
                if candidate and (link or stat.S_ISREG(info.st_mode)):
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
    if not path.is_absolute():
        return None
    if os.name != "nt":
        return path.parts[1:]
    drive = path.anchor[:2]
    return (drive[0].lower(), *path.parts[1:]) if drive.endswith(":") else None


def segment(pattern, name):
    first, *rest = pattern.split("*")
    if not rest:
        return first == name
    last = rest.pop()
    start = len(first)
    for piece in rest:
        start = name.find(piece, start)
        if start < 0:
            return False
        start += len(piece)
    return name.startswith(first) and name.endswith(last) and start + len(last) <= len(name)


def anchors():
    try:
        cwd = parts(Path(".").absolute())
    except OSError:
        cwd = None
    home = claude.user_home()
    try:
        homes = {parts(home), parts(home.resolve())} if home else set()
    except (OSError, RuntimeError):
        homes = set()
    return cwd, homes


def parse(raw, scope, cwd, homes):
    if raw is None:
        return True, [()], ["**"], False
    body = raw.removeprefix("!")
    fixed = raw.startswith(("/", "~/"))
    prefixes, unsure = [()], False
    path = body.removeprefix("./").lstrip("/")
    if fixed and body.startswith("//"):
        prefixes, path = [cwd], body[2:]
    elif fixed and (body.startswith("~/") or scope == "user"):
        if not homes or None in homes or cwd is None:
            return None
        if body.startswith("~/"):
            path = body[2:]
        elif os.environ.get("CLAUDE_CONFIG_DIR"):
            return None
        else:
            homes = {(*h, ".claude") for h in homes}
        prefixes = [cwd[len(h):] for h in homes if cwd[:len(h)] == h]
        unsure = len(homes) > 1 and bool(prefixes)
    elif fixed and scope != "project":
        return None
    if None in prefixes or re.search(r"[\n\r\t]", path):
        return None
    patterns = []
    for piece in path.split("/"):
        if piece.strip() != piece or piece in ("", ".", "..") or "**" in piece and piece != "**":
            return None
        wide = re.sub(r"\[[^][]*\]|\{[^{}]*\}|\\.|[?]", "*", piece)
        if any(c in wide for c in "[]{}\\"):
            return None
        unsure |= wide != piece
        patterns.append("*" if wide == "**" and piece != wide else wide)
    if body == path and patterns[0] != "**" and patterns[1:] in ([], ["**"]):
        patterns.insert(0, "**")
    return fixed, prefixes, patterns, unsure


def matches(patterns, path, possible):
    states = {0}
    for index, name in enumerate(path):
        following = set()
        for pos in states:
            while pos < len(patterns) and patterns[pos] == "**":
                following.add(pos)
                if pos + 1 == len(patterns):
                    following.add(pos + 1)
                pos += 1
            if pos < len(patterns) and (patterns[pos] == "*" if name is None else segment(patterns[pos], name)):
                following.add(pos + 1)
        if len(patterns) in following:
            return "file" if index + 1 == len(path) else "folder"
        if name is None:
            if possible and states:
                return "file" if min(states) + 1 < len(patterns) and segment(patterns[-1], path[-1]) else "folder"
            following = {p for p in following if patterns[p] == "**"}
        states = following


def coverage(group, file):
    protected, uncertain = False, False
    for exception, parsed in group:
        if exception and not protected:
            continue
        if parsed is None:
            uncertain = True
            if exception:
                protected = False
            continue
        fixed, prefixes, patterns, unsure = parsed
        for prefix in prefixes:
            match = matches(patterns, prefix + file, exception)
            if not match:
                continue
            if exception:
                uncertain |= unsure or protected != "file" or match != "file"
                protected = False
            elif unsure:
                uncertain = True
            elif fixed:
                return True
            elif protected != "folder":
                protected = match
    return True if protected else None if uncertain else False


def evaluate(layers, found, managed_only, readers, managed_checked):
    roots, groups = anchors(), []
    for scope, data in layers:
        if managed_only and scope != "managed":
            continue
        reader = next((r for r in readers.values() if r.web_settings is data), None)
        for key in ("deny", "ask"):
            group = []
            for position, rule in enumerate(claude.read_list(table(data.get("permissions")).get(key)), 1):
                if not isinstance(rule, str) or not re.match(r"\s*Read(?:\s|\(|$)", rule):
                    continue
                match = claude.RULE.fullmatch(rule)
                parsed = parse(match[2], scope, *roots) if match else None
                if parsed and not parsed[-1]:
                    if reader:
                        reader.checked_rules.add((key, position))
                    else:
                        managed_checked.add(rule)
                group.append((bool(re.match(r"\s*Read\s*\(\s*!", rule)), parsed))
            groups.append(group)
    exposed, unknown = [], []
    for file in found or [(".env",), (None, ".env")]:
        states = {coverage(group, file) for group in groups}
        if True not in states:
            (unknown if None in states else exposed).append(file)
    return exposed, unknown


@dataclass
class EnvCheck:
    count: int
    nested: bool
    partial: str
    covered: object
    names: list
    other: int
    uncertain: list
    many: bool

    def label(self):
        if not self.names:
            return "`.env.*` files"
        return "`.env` files" if self.other or len(self.names) > 1 else f"`{self.names[0]}`"


def public_names(files):
    return [file[-1] if file[-1] in COMMON else ".env.*" for file in files]


@dataclass
class EnvMatches:
    found: list
    exposed: list
    unknown: list
    partial: str
    managed_checked: set

    def summary(self, variants_only):
        exposed, unknown = self.exposed, self.unknown
        if variants_only:
            exposed = [file for file in exposed if file[-1] != ".env"]
            unknown = [file for file in unknown if file[-1] != ".env"]
        covered = False if exposed else None if unknown else True
        shown = (exposed or unknown) if self.found else []
        rest = public_names(unknown) if exposed and self.found else []
        if shown and not rest and all(file[-1] == ".env" for file in self.found):
            shown = self.found
        names = public_names(shown)
        return EnvCheck(len(shown), any(len(file) > 1 for file in shown), self.partial, covered,
                        sorted(set(names) & COMMON), names.count(".env.*"), rest,
                        len({file[-1] for file in shown if file[-1] != ".env"}) > 3)


def check(readers, scopes, resolution):
    found, partial = search()
    layers, _, _ = permission_layers(readers, scopes, resolution)
    locked = resolution and resolution.lock_source(claude.MANAGED_PERMISSION_RULES)
    enabled = any(table(data.get("sandbox")).get("enabled") is True for _, data in layers)
    managed_checked = set()
    exposed, unknown = evaluate(layers, found, locked, readers, managed_checked) if found or enabled else ([], [])
    return EnvMatches(found, exposed, unknown, partial, managed_checked)
