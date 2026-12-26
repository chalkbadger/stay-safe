import os
import re
import stat

from . import inventory
from .claude import close_folder, folder_entry_metadata, open_folder
from .codex import MAX_BYTES, open_input, public_name
from .instructions import FENCE, LIST_ITEM
from .project_launches import PROJECT_UNREAD, instruction_launches, launch_entries, launch_location
from .rules import FORKED_SKILL_HOOKS


UPSTREAM = "https://github.com/anthropics/claude-code/issues/120102"
KEY = re.compile(r"([A-Za-z0-9_-]+):(?: +(.+))?")
CONTEXT = re.compile(r"""(?:([A-Za-z0-9_-]+)|'([A-Za-z0-9_-]+)'|"([A-Za-z0-9_-]+)")""")
UNREADABLE = "Could not read `SKILL.md` frontmatter for {}."
UNSUPPORTED = "Unsupported `SKILL.md` frontmatter for {}."
ROOT_GAP = "Could not check the {} skills folder."
LINKED_ROOT = "Skipped the {} skills folder because its path uses a link."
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


def skill_documents(base, parts, scope, gaps, *, limit=None, root_scope=None, sources=None):
    sources = sources or inventory.Inventory()
    root_scope = root_scope or f"Claude Code {scope}"
    opened = []
    try:
        if linked_root_path(base, parts):
            sources.skipped(f"{root_scope} skills", "The folder path uses a link.")
            gaps.append(LINKED_ROOT.format(root_scope))
            return
        folder = open_folder(base)
        opened.append(folder)
        for part in parts:
            folder = open_folder(part, folder)
            opened.append(folder)
        for position, (name, linked) in enumerate(directory_entries(folder), 1):
            if limit is not None and position > limit:
                gaps.append(PROJECT_UNREAD.format(scope + " skills", "Only the first 128 skill folders were checked."))
                break
            label = f"`{name}`" if public_name(name) else "(name withheld)"
            skill = f"{scope} skill {label}"
            item = sources.numbered(f"{root_scope} skill")
            if linked:
                sources.skipped(item, "The skill is a symbolic link.")
                gaps.append(LINKED_SKILL.format(skill))
                continue
            try:
                child = open_folder(name, folder)
                try:
                    content = read_skill(child)
                finally:
                    close_folder(child)
            except FileNotFoundError:
                sources.add(item, "missing")
                continue
            except (OSError, UnicodeError) as error:
                sources.outcome(item, error)
                gaps.append(UNREADABLE.format(skill))
                continue
            sources.add(item)
            yield position, name, skill, content
    except FileNotFoundError:
        pass
    except OSError:
        sources.skipped(f"{root_scope} skills", "Could not inspect the skills folder.")
        gaps.append(ROOT_GAP.format(root_scope))
    finally:
        for directory in reversed(opened):
            close_folder(directory)


def skill_body(text):
    lines = text.splitlines(keepends=True)
    if lines and lines[0].strip() == "---":
        end = next((index for index, line in enumerate(lines[1:], 1) if line.rstrip() == "---"), len(lines) - 1)
        return "\n" * (end + 1) + "".join(lines[end + 1:])
    return text


def launch_skill(base, parts, prefix, position, name, content, references, entries, gaps, *, condition=None,
                 project=None):
    label = name if public_name(name) else f"skill {position} (name withheld)"
    prefix += "/".join((*parts, label)) + "/"
    path = prefix + "SKILL.md"
    scripts = []
    found = list(instruction_launches(skill_body(content), FENCE, LIST_ITEM, references=scripts))
    conditions = {line: condition for line, _, _ in found} if condition else None
    entries.extend(launch_entries(f"project-{path}", path, found, instruction=True, conditions=conditions))
    unique = {}
    for line, reference, at_project_root in scripts:
        unique.setdefault((reference, at_project_root), line)
    for index, ((reference, at_project_root), line) in enumerate(unique.items()):
        if index:
            gaps.append(PROJECT_UNREAD.format(path, "Only the first script reference in this skill was checked."))
            break
        trigger = launch_location(path, line, False) + (f" ({condition})" if condition else "")
        root, root_prefix = (project or (None, "")) if at_project_root else (base.joinpath(*parts, name), prefix)
        references.add(reference, trigger, root, root_prefix, scoped=True)


def launch_skills(base, parts, prefix, scope, references, entries, gaps, *, condition=None, project=None, sources=None):
    for position, name, _, content in skill_documents(base, parts, scope, gaps, limit=128, root_scope=scope, sources=sources):
        launch_skill(base, parts, prefix, position, name, content, references, entries, gaps,
                     condition=condition, project=project)


def inspect(roots, *, launch_document=None, sources=None):
    matches, gaps = [], []
    for base, parts, scope in roots:
        limit_reported = False
        for position, name, skill, content in skill_documents(base, parts, scope, gaps, sources=sources):
            if scope == "project" and launch_document is not None:
                if position <= 128:
                    launch_document(base, parts, position, name, content, gaps)
                elif not limit_reported:
                    gaps.append(PROJECT_UNREAD.format(scope + " skill launches", "Only the first 128 skill folders were checked."))
                    limit_reported = True
            try:
                if forked_hooks(content):
                    matches.append(skill)
            except ValueError:
                gaps.append(UNSUPPORTED.format(skill))
    entries = [{"id": f"skill-{number}:hooks", "source": f"skill-{number}", "name": "hooks",
                "kind": "skill frontmatter", "observations": ["context: fork and hooks configured"],
                "facts": {FORKED_SKILL_HOOKS.id: True, "skill": skill}}
               for number, skill in enumerate(matches, 1)]
    return entries, gaps
