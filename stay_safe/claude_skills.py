import os
import re
import stat

from .claude import close_folder, folder_entry_metadata, open_folder
from .codex import MAX_BYTES, open_input, public_name
from .rules import FORKED_SKILL_HOOKS


UPSTREAM = "https://github.com/anthropics/claude-code/issues/120102"
KEY = re.compile(r"([A-Za-z0-9_-]+):(?: +(.+))?")
CONTEXT = re.compile(r"""(?:([A-Za-z0-9_-]+)|'([A-Za-z0-9_-]+)'|"([A-Za-z0-9_-]+)")""")
UNREADABLE = "Could not read `SKILL.md` frontmatter for {}."
UNSUPPORTED = "Unsupported `SKILL.md` frontmatter for {}."
ROOT_GAP = "Could not check the Claude Code {} skills folder."
LINKED_ROOT = "Skipped the Claude Code {} skills folder because its path uses a link."
LINKED_SKILL = "Skipped linked folder for {}."


def fields(lines, *, indentless=False):
    result = {}
    key = None
    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith(" ") or indentless and line.startswith("- "):
            if key is None:
                raise ValueError()
            result[key][1].append(line)
            continue
        match = KEY.fullmatch(line.rstrip())
        if not match or match[1] in result:
            raise ValueError()
        key, value = match.groups()
        result[key] = (value or "", [])
    return result


def literal(value):
    return re.split(r"(?:^|[ \t]+)#", value, maxsplit=1)[0].rstrip()


def block_items(lines):
    items = []
    for line in lines:
        if line.startswith("- "):
            items.append([line[2:]])
        elif items and line.startswith("  "):
            items[-1].append(line[2:])
        else:
            raise ValueError()
    if not items:
        raise ValueError()
    return [fields(item, indentless=True) for item in items]


def unindent(lines):
    if not lines:
        raise ValueError()
    indent = min(len(line) - len(line.lstrip(" ")) for line in lines)
    return [line[indent:] for line in lines]


def sequence(value, lines):
    scalar = literal(value)
    if scalar == "[]" and not lines:
        return []
    if scalar:
        raise ValueError()
    return block_items(unindent(lines))


def hook_map(value, lines):
    scalar = literal(value)
    if scalar == "{}" and not lines:
        return False
    if scalar:
        raise ValueError()
    handlers = []
    for groups in fields(unindent(lines), indentless=True).values():
        for group in sequence(*groups):
            if "hooks" not in group:
                raise ValueError()
            handlers.extend(sequence(*group["hooks"]))
    if any("type" not in handler for handler in handlers):
        raise ValueError()
    return bool(handlers)


def forked_hooks(text):
    lines = text.split("\n")
    if lines[0].strip(" \r\t") != "---":
        return False
    lines = [line.removesuffix("\r") for line in lines]
    end = next((index for index, line in enumerate(lines[1:], 1) if line.rstrip(" \t") == "---"), None)
    if end is None or lines[0].startswith((" ", "\t")):
        raise ValueError()
    frontmatter = fields(lines[1:end], indentless=True)
    value, nested = frontmatter.get("context", ("inline", []))
    context = CONTEXT.fullmatch(literal(value))
    if nested or context is None or not {"inline", "fork"}.intersection(context.groups()):
        raise ValueError()
    hooks = hook_map(*frontmatter["hooks"]) if "hooks" in frontmatter else False
    return "fork" in context.groups() and hooks


def read_skill(folder):
    fd = open_input("SKILL.md", dir_fd=folder)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > MAX_BYTES:
            raise OSError()
        content = stream.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise OSError()
    return content.decode("utf-8-sig")


def is_link(info):
    return stat.S_ISLNK(info.st_mode) or (
        os.name == "nt" and bool(info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def directory_entries(folder):
    for name in sorted(os.listdir(folder)):
        info = folder_entry_metadata(name, folder)
        linked = is_link(info)
        if stat.S_ISDIR(info.st_mode) or linked:
            yield name, linked


def linked_root_path(base, parts):
    path = base
    for part in ("", *parts):
        path /= part
        info = path.lstat()
        if is_link(info):
            return True
        if not stat.S_ISDIR(info.st_mode):
            raise NotADirectoryError()
    return False


def scan_root(base, parts, scope, matches, gaps):
    opened = []
    try:
        if linked_root_path(base, parts):
            gaps.append(LINKED_ROOT.format(scope))
            return
        folder = open_folder(base)
        opened.append(folder)
        for part in parts:
            folder = open_folder(part, folder)
            opened.append(folder)
        for name, linked in directory_entries(folder):
            label = f"`{name}`" if public_name(name) else "(name withheld)"
            skill = f"{scope} skill {label}"
            if linked:
                gaps.append(LINKED_SKILL.format(skill))
                continue
            try:
                child = open_folder(name, folder)
                try:
                    content = read_skill(child)
                finally:
                    close_folder(child)
            except FileNotFoundError:
                continue
            except (OSError, UnicodeError):
                gaps.append(UNREADABLE.format(skill))
                continue
            try:
                if forked_hooks(content):
                    matches.append(skill)
            except ValueError:
                gaps.append(UNSUPPORTED.format(skill))
    except FileNotFoundError:
        pass
    except OSError:
        gaps.append(ROOT_GAP.format(scope))
    finally:
        for directory in reversed(opened):
            close_folder(directory)


def inspect(roots):
    matches, gaps = [], []
    for base, parts, scope in roots:
        scan_root(base, parts, scope, matches, gaps)
    entries = [{"id": f"skill-{number}:hooks", "source": f"skill-{number}", "name": "hooks",
                "kind": "skill frontmatter", "observations": ["context: fork and hooks configured"],
                "facts": {FORKED_SKILL_HOOKS.id: True, "skill": skill}}
               for number, skill in enumerate(matches, 1)]
    return entries, gaps
