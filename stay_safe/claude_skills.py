import os
import re
import stat

from .provenance import Inventory
from .claude import close_folder, folder_entry_metadata, open_folder
from .codex import MAX_BYTES, bounded_descriptor, open_input, public_name
from .instructions import FENCE, LIST_ITEM
from .project_launches import PROJECT_UNREAD, instruction_launches, launch_entries, launch_location
from .rules import FORKED_SKILL_HOOKS, SKILL_INCIDENT, cite
from . import claude
from .claude_web import approvals, auto_mode, permission_layers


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


def unquote(value):
    if value.startswith(("'", '"')):
        if len(value) < 2 or value[-1] != value[0] or value[0] in value[1:-1] or "\\" in value:
            raise ValueError()
        return value[1:-1]
    return value


def grant_rules(value, lines):
    value = literal(value).strip()
    if lines:
        items = unindent(lines)
        if value or any(not line.startswith("- ") for line in items):
            raise ValueError()
        rules = [unquote(literal(line[2:].strip())) for line in items]
    elif value.startswith("[") and value.endswith("]"):
        if not value[1:-1].strip():
            return []
        rules = [unquote(item.strip()) for item in value[1:-1].split(",")]
    else:
        value = unquote(value).strip()
        rules = []
        position = 0
        while position < len(value):
            match = GRANT.match(value, position)
            if not match:
                raise ValueError()
            rules.append(match[0])
            position = match.end()
            if position < len(value):
                delimiter = SEPARATOR.match(value, position)
                if not delimiter or delimiter.end() == len(value):
                    raise ValueError()
                position = delimiter.end()
    if not rules:
        raise ValueError()
    for rule in rules:
        match = claude.RULE.fullmatch(rule)
        if (not match or not GRANT.fullmatch(rule) or not rule.isprintable()
                or match[1] not in TOOLS and not claude.mcp_rule(rule)
                or match[1] == "WebFetch" and not claude.webfetch_scope(match[2])
                or match[1] == "Bash" and claude.uncertain_bash_pattern(match[2])):
            raise ValueError()
    return rules


GRANT = re.compile(r"mcp__[A-Za-z0-9_.-]+__\*|[A-Za-z][A-Za-z0-9_-]*(?:\([^()]+\))?")
SEPARATOR = re.compile(r"[ \t]*,[ \t]*|[ \t]+")
TOOLS = {"Bash", "Edit", "Write", "WebFetch", "Read", "Glob", "Grep", "WebSearch", "Agent", "Task",
         "NotebookEdit", "Skill", "TodoWrite", "AskUserQuestion", "EnterPlanMode", "ExitPlanMode"}


def skill_fields(text):
    lines = text.split("\n")
    if lines[0].strip(" \r\t") != "---":
        return {}
    lines = [line.removesuffix("\r") for line in lines]
    end = next((index for index, line in enumerate(lines[1:], 1) if line.rstrip(" \t") == "---"), None)
    if end is None or lines[0].startswith((" ", "\t")):
        raise ValueError()
    return fields(lines[1:end], indentless=True)


def forked_hooks(frontmatter):
    value, nested = frontmatter.get("context", ("inline", []))
    context = CONTEXT.fullmatch(literal(value))
    if nested or context is None or not {"inline", "fork"}.intersection(context.groups()):
        raise ValueError()
    hooks = hook_map(*frontmatter["hooks"]) if "hooks" in frontmatter else False
    return "fork" in context.groups() and hooks


def read_skill(folder):
    fd = open_input("SKILL.md", dir_fd=folder)
    try:
        content, _, reason = bounded_descriptor(fd, MAX_BYTES, single_link=True, check_size=True)
    except ValueError as error:
        raise OSError() from error
    if reason:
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
    sources = sources or Inventory()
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


def skill_body(text, *, bash=False):
    lines = text.splitlines(keepends=True)
    if lines and lines[0].strip() == "---":
        end = next((index for index, line in enumerate(lines[1:], 1) if line.rstrip() == "---"), len(lines) - 1)
        if bash:
            for line in lines[1:end]:
                key, _, value = line.partition(":")
                if (key.strip() in ("shell", "'shell'", '"shell"')
                        and literal(value.strip()) in ("powershell", "'powershell'", '"powershell"')):
                    return ""
        return "\n" * (end + 1) + "".join(lines[end + 1:])
    return text


def skill_folder(parts, position, name):
    label = name if public_name(name) else f"skill {position} (name withheld)"
    return "/".join((*parts, label)) + "/"


def launch_skill(base, parts, prefix, position, name, content, references, entries, gaps, *, condition=None,
                 project=None):
    prefix += skill_folder(parts, position, name)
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


def inline_commands(content):
    for number, line in enumerate(skill_body(content, bash=True).splitlines(), 1):
        for match in re.finditer(r"(?<!\S)!`([^`\r]+)`", line):
            command = match[1].strip()
            if re.fullmatch(r"""[\w./+-][\w ./+:,@%='"\t-]*(?:>>?[ \t]*[\w./-]+)?""", command):
                yield number, command


def incident_link(links):
    return f"[{SKILL_INCIDENT}]({links[SKILL_INCIDENT]})" if SKILL_INCIDENT in links else SKILL_INCIDENT


def command_warning(commands, readers, scopes, resolution, risks, files):
    if not commands:
        return
    layers, permissions, blocks = permission_layers(readers, scopes, resolution)
    for scope, data in reversed(layers):
        disabled = data.get(claude.DISABLE_SKILL_SHELL)
        if scope == "managed":
            disabled = claude.managed_boolean(disabled)
        if disabled is True:
            return
        if disabled is False:
            break
    by_entry = {risk["entry"]: risk for risk in risks if risk["rule"] == "saved_approval"}
    auto = auto_mode(layers)
    allows = []
    for source, reader in readers.items():
        if not any(reader.web_settings is data for data in permissions):
            continue
        for number, rule in approvals(reader.web_settings):
            if claude.dropped_code(rule, auto):
                continue
            risk = by_entry.get(f"{source}:permissions.allow.{number}")
            if risk and (match := claude.RULE.fullmatch(rule)) and match[1] == "Bash":
                allows.append((match[2], risk, number, files[source]))
    if not allows:
        return
    stops = [match[2] for rule in blocks if (match := claude.RULE.fullmatch(rule)) and match[1] == "Bash"]
    count = 0
    for path, lines in commands:
        previous = None
        for line, command in lines:
            command = command.partition(">")[0].rstrip()
            if line == previous or any(claude.bash_matches(pattern, command) for pattern in stops):
                continue
            for pattern, risk, number, source in allows:
                if claude.bash_matches(pattern, command):
                    if not count:
                        anchor = risk
                        location = f"{path}:{line}"
                        rule = f"Bash allow rule {number}"
                        anchor["_skill_source"] = source
                    count += 1
                    previous = line
                    break
    if count:
        cite(anchor, SKILL_INCIDENT)
        extra = " 1 more line matches." if count == 2 else f" {count - 1} more lines." if count > 2 else ""
        anchor["_skill_warning"] = (f"{rule}: {location} may run unprompted when the skill loads. "
                                    f"Remove or reword.{extra}")


def inspect(roots, *, launch_document=None, sources=None, commands=None, grants=None):
    matches, gaps = [], []
    start = None
    for base, parts, scope in roots:
        if scope == "project":
            start = start or base
            depth = len(start.relative_to(base).parts)
            prefix = "../" * depth if depth <= 32 else f"({depth} folders up)/"
        else:
            prefix = "$CLAUDE_CONFIG_DIR/" if os.environ.get("CLAUDE_CONFIG_DIR") else "~/.claude/"
        limit_reported = False
        for position, name, skill, content in skill_documents(base, parts, scope, gaps, sources=sources):
            if commands is not None and "!`" in content and (lines := list(inline_commands(content))):
                commands.append((prefix + skill_folder(parts, position, name) + "SKILL.md", lines))
            if scope == "project" and launch_document is not None:
                if position <= 128:
                    launch_document(base, parts, position, name, content, gaps)
                elif not limit_reported:
                    gaps.append(PROJECT_UNREAD.format(scope + " skill launches", "Only the first 128 skill folders were checked."))
                    limit_reported = True
            try:
                frontmatter = skill_fields(content)
                if forked_hooks(frontmatter):
                    matches.append(skill)
            except ValueError:
                gaps.append(UNSUPPORTED.format(skill))
                continue
            if grants is not None and "allowed-tools" in frontmatter:
                path = prefix + skill_folder(parts, position, name) + "SKILL.md"
                try:
                    rules = grant_rules(*frontmatter["allowed-tools"])
                except ValueError:
                    gaps.append(f"Unsupported `allowed-tools` in `{path}`.")
                else:
                    if rules:
                        grants.append((path, rules))
    entries = [{"id": f"skill-{number}:hooks", "source": f"skill-{number}", "name": "hooks",
                "kind": "skill frontmatter", "observations": ["context: fork and hooks configured"],
                "facts": {FORKED_SKILL_HOOKS.id: True, "skill": skill}}
               for number, skill in enumerate(matches, 1)]
    return entries, gaps
