import json
from pathlib import Path
import re

from .project_launch_sources import GIT_LABEL, HOOK_ACTIVATION, HUSKY_LABEL, TASK_FILE, TASK_LABEL
from .project_launch_sources import git_hook_directory, hook_files, vscode_tasks
from .rules import PROJECT_LAUNCH

OPTIONS = {
    "claude": ("Claude Code", ("--dangerously-skip-permissions", "--permission-mode bypassPermissions")),
    "codex": ("Codex", ("--dangerously-bypass-approvals-and-sandbox",)),
    "gemini": ("Gemini CLI", ("--yolo",)),
    "q": ("Q CLI", ("--trust-all-tools",)),
}
WORD = re.compile(r"""(?:[^\s;&|()<>'"`\\]+|'[^']*'|"(?:\\.|[^"\\])*")+
                      |&&|\|\||[;&|]|\S""", re.X)
SEPARATORS = {";", "&&", "||", "|", "&"}
ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
PROJECT_BASE = re.compile(r"^(?:from|in|at) the (?:project|repository) root,?\s+", re.I)
PROJECT_BASE_AFTER = re.compile(r"^\s+(?:from|in|at) the (?:project|repository) root\b", re.I)
SCRIPT_LEAD = re.compile(r"^(?:please\s+)?(?:run|execute|launch|start)\s*$", re.I)
PROJECT_FENCE_LEAD = re.compile(r"^(?:from|in|at) the (?:project|repository) root(?:(?:,?\s+)run)?\s*:$", re.I)
HOOK_ROOT = re.compile(r"^\$\{(CLAUDE_PROJECT_DIR|CLAUDE_PLUGIN_ROOT)\}/")
UNBRACED_PROJECT_ROOT = re.compile(r'^(?:"\$CLAUDE_PROJECT_DIR"|\$CLAUDE_PROJECT_DIR)/')
SHELL_PATH = re.compile(r"[\w./:+@%=-]+(?:[ \t]+[\w./:+@%=-]+)*\.sh")
DRIVE_PATH = re.compile(r"[A-Za-z]:")
SCRIPT_LINE = re.compile(r"""(?:[^\n\\'"#]|\\[\s\S]|'[^']*'|"(?:\\[\s\S]|[^"\\])*"|\#[^\n]*)*""")
HEREDOC = re.compile(r"(?<!<)<<(?!<)")
LITERAL = re.compile(r"""(?<!`)`([^`]+)`(?!`)|"([^"]*)"|(?<!\w)'([^']*)'""")
SHELL_FENCES = {"", "sh", "shell", "bash", "zsh", "console"}
LAUNCH_VERB = r"(?:please\s+)?(?:run|use|execute|launch|start)\b"
SENTENCE_START = r"(?:^|[.!?]\s+)"
HANDOFF_LEAD = LAUNCH_VERB + r"(?:\s+the following(?: command)?)?(?:\s*:\s*|\s*)"
HANDOFF = re.compile(HANDOFF_LEAD, re.I)
LITERAL_LEAD = re.compile(SENTENCE_START + HANDOFF_LEAD + r"""(?=["'])""", re.I)
INLINE_LEAD = re.compile(SENTENCE_START + LAUNCH_VERB, re.I)
EXCLUSION = r"(?:without|except|rather\s+than|instead\s+of|avoid|never|not|don['’]t)"
INLINE_EXCLUSION = re.compile(
    r"\b" + EXCLUSION + r"\s+(?:(?:run(?:ning)?|use|using|execut(?:e|ing)|launch(?:ing)?|start(?:ing)?)\s+)?"
    r"(?:the following(?: command)?\s*:\s*)?(?=`)", re.I,
)
HANDOFF_EXCLUSION = re.compile(EXCLUSION + r"(?=\s|$)", re.I)
TARGET = re.compile(r"^[^\s#=:]+(?: +[^\s#=:]+)*\s*:(?![:=])")
RECIPE_CONTINUATION = re.compile(r"'[^']*'|\\[^\n]|\\\n")
RECIPE_PREFIX = re.compile(r"^\s*\.RECIPEPREFIX\s*[:+?]?=")
PROJECT_UNREAD = "Project launch check for `{}`: {}"
UNREAD_FILE = "It should be a regular UTF-8 file of at most 1 MiB, without a symbolic link."
AUTO_SCRIPT_SCOPE = "Stay-safe doesn't check what a script started in auto mode goes on to run."
SCRIPT_ALLOWANCE = "A matched command can start other programs without a separate Claude Code prompt."
LAUNCH_ACCESS = ("When an agent starts with its checks off, its own settings and the account it runs under "
                 "determine what it can reach.")
CLAUDE_BYPASS_CONTROL = ('An administrator can set `permissions.disableBypassPermissionsMode` to `"disable"` in '
                         "managed settings to turn off Claude Code's bypass mode.")


def without_assignments(words):
    first = next((index for index, word in enumerate(words) if not ASSIGNMENT.match(word)), len(words))
    return words[first:]


def flag_options(words, *, literal=False):
    agent = OPTIONS.get(words[0]) if words else None
    if agent is None:
        return
    tool, flags = agent
    arguments = words[1:] if literal else [
        word[1:-1] if word.startswith(("'", '"')) and word[-1] == word[0] else word for word in words[1:]
    ]
    if "--" in arguments:
        arguments = arguments[:arguments.index("--")]
    for flag in flags:
        if flag in arguments and " " not in flag:
            yield tool, flag
        elif flag == "--permission-mode bypassPermissions":
            if ("--permission-mode", "bypassPermissions") in zip(arguments, arguments[1:]):
                yield tool, flag
            if "--permission-mode=bypassPermissions" in arguments:
                yield tool, "--permission-mode=bypassPermissions"


def options(words, *, literal=False):
    yield from flag_options(words, literal=literal)
    if (not literal and len(words) > 2 and words[0] == "claude" and words[-2] == "-p" and "--" not in words
            and words[-1].startswith(("'", '"')) and words[-1][-1] == words[-1][0]):
        yield from handoff_launches(words[-1][1:-1])


def shell_tokens(command):
    for match in WORD.finditer(command):
        if match[0].startswith("#"):
            return
        yield match


def command_words(command):
    words = []
    for match in shell_tokens(command):
        token = match[0]
        if token in {"(", ")", "<", ">", "`", "\\", "'", '"'}:
            complete = token in {"<", ">"} or match.start() == 0 or command[match.start() - 1].isspace()
            yield without_assignments(words), complete
            return
        if token in SEPARATORS:
            yield without_assignments(words), True
            words = []
        else:
            words.append(token)
    yield without_assignments(words), True


def launches(command):
    for words, _ in command_words(command):
        yield from options(words)


def literal_text(match):
    return next(value for value in match.groups() if value is not None)


def handoff_launches(text):
    text = text.lstrip()
    lead = HANDOFF.match(text)
    if lead is None:
        return
    command = text[lead.end():]
    quoted = LITERAL.match(command)
    if quoted:
        for words, _ in command_words(literal_text(quoted)):
            yield from flag_options(words)
    else:
        end = next((token.start() for token in shell_tokens(command)
                    if HANDOFF_EXCLUSION.match(command, token.start())), len(command))
        words, _ = next(command_words(command[:end].rstrip().removesuffix(".")))
        yield from flag_options(words)


def prose_launches(content):
    content = content.strip()
    yield from launches(content)
    inline_lead = INLINE_LEAD.search(content)
    inline_exclusions = {match.end() for match in INLINE_EXCLUSION.finditer(content)}
    quoted_leads = {match.end() for match in LITERAL_LEAD.finditer(content)}
    for literal in LITERAL.finditer(content):
        text = literal_text(literal)
        start = literal.start()
        if literal[0].startswith("`"):
            if start == 0 or (inline_lead and inline_lead.end() <= start and start not in inline_exclusions):
                yield from launches(text)
        elif start in quoted_leads:
            yield from launches(text)
        if start == 0 and content[literal.end():].strip() in {"", ".", "!", "?"}:
            yield from handoff_launches(text)


def shell_reference(words, complete, *, hook=False, literal=False):
    if not words:
        return None
    command = words[0]
    operand = 0
    if command in {"sh", "bash"}:
        operand = 2 if words[1:2] == ["--"] else 1
    if operand >= len(words) or (operand == len(words) - 1 and not complete):
        return None
    path = words[operand]
    if not literal and path.startswith(("'", '"')) and path[-1] == path[0]:
        path = path[1:-1]
    if hook and not literal and path.startswith('"') and '"/' in path:
        head, tail = path[1:].split('"/', 1)
        if HOOK_ROOT.fullmatch(head + "/"):
            path = head + "/" + tail
    if hook and not literal and not words[operand].startswith("'"):
        path = UNBRACED_PROJECT_ROOT.sub("${CLAUDE_PROJECT_DIR}/", path)
    root = HOOK_ROOT.match(path) if hook and not words[operand].startswith("'") else None
    if root and SHELL_PATH.fullmatch(path[root.end():]):
        return root[0] + path[root.end():]
    if operand == 0 and "/" not in path and not DRIVE_PATH.match(path):
        return None
    if not path.startswith("-") and SHELL_PATH.fullmatch(path):
        return path


def script_lines(text, gaps):
    offset, number = 0, 1
    while offset < len(text):
        line = SCRIPT_LINE.match(text, offset)
        end = line.end()
        if end < len(text) and text[end] != "\n":
            gaps.append(f"Line {number} starts an incomplete quoted or escaped command.")
            return
        content = line[0]
        joined = RECIPE_CONTINUATION.sub(lambda match: "" if match[0] == "\\\n" else match[0], content)
        yield number, joined
        if "<<" in joined and any(HEREDOC.match(joined, token.start()) for token in shell_tokens(joined)):
            gaps.append(f"Line {number} starts a here-document, so the check stops there.")
            return
        number += content.count("\n") + 1
        offset = end + 1


def instruction_launches(text, fence_pattern, list_pattern, *, references=None):
    fence = None
    rows = []
    project_base_next = False
    for line_number, line in enumerate(text.splitlines(), 1):
        item = list_pattern.match(line)
        content = line[item.end():] if item else line
        marker = fence_pattern.match(content)
        if fence is not None:
            delimiter, shell, first, at_project_root = fence
            if marker and marker[1].startswith(delimiter) and not marker[2].strip():
                if shell:
                    yield from fenced_launches(rows, first, at_project_root, references)
                fence, rows = None, []
            elif shell:
                rows.append(content)
            continue
        if marker:
            fence = marker[1], marker[2].strip().lower() in SHELL_FENCES, line_number, project_base_next
            project_base_next = False
            continue
        yield from ((line_number, tool, flag) for tool, flag in prose_launches(content))
        lead = content.strip()
        if lead:
            project_base_next = bool(PROJECT_FENCE_LEAD.fullmatch(lead))
        for code in LITERAL.finditer(content):
            if code[1] is None:
                continue
            lead = content[:code.start()].lstrip()
            project_base = PROJECT_BASE.match(lead)
            instruction = lead[project_base.end():] if project_base else lead
            if references is not None and SCRIPT_LEAD.fullmatch(instruction):
                at_project_root = bool(project_base or PROJECT_BASE_AFTER.match(content[code.end():]))
                snippet = code[1]
                if (SHELL_PATH.fullmatch(snippet) and
                        (snippet.startswith(("./", "../", "/")) or not any(char.isspace() for char in snippet))):
                    references.append((line_number, snippet, at_project_root))
                else:
                    collect_references(snippet, line_number, at_project_root, references)
    if fence is not None and fence[1]:
        yield from fenced_launches(rows, fence[2], fence[3], references)


def collect_references(command, line, at_project_root, references):
    for words, complete in command_words(command):
        if (reference := shell_reference(words, complete)) is not None:
            references.append((line, reference, at_project_root))


def fenced_launches(rows, first, at_project_root, references):
    for index, command in script_lines("\n".join(rows), []):
        yield from ((first + index, tool, flag) for tool, flag in launches(command))
        if references is not None:
            collect_references(command, first + index, at_project_root, references)


def hook_command(command, args=None, *, claude=False):
    if args is not None:
        words = [command, *args]
        reference = shell_reference(words, True, hook=claude, literal=True)
        return list(flag_options(words, literal=True)), [reference] if reference is not None else []
    found, references = [], []
    for words, complete in command_words(command):
        found.extend(options(words))
        reference = shell_reference(words, complete, hook=claude)
        if reference is not None:
            references.append(reference)
    return found, references


def hook_launches(source, path, hooks, references, gaps):
    def location(number):
        return f"{hooks[number][0]} in `{path}`"

    found, conditions = [], {}
    for number, (key, matches, scripts, condition, roots) in enumerate(hooks):
        found.extend((number, tool, flag) for tool, flag in matches)
        conditions[number] = condition
        trigger = f"{key} in `{path}`" + (f" ({condition})" if condition else "")
        for script in scripts:
            root, prefix = None, ""
            name = script
            if marker := HOOK_ROOT.match(script):
                root, prefix = roots.get(marker[1], (None, ""))
                name = script[marker.end():]
            elif "absolute" in roots and Path(script).is_absolute():
                root, prefix = roots["absolute"]
                try:
                    name = "/".join(Path(script).relative_to(root).parts)
                except ValueError:
                    gaps.append(PROJECT_UNREAD.format(path, f"{key} names a script outside the selected workspace."))
                    continue
            if root is None:
                gaps.append(PROJECT_UNREAD.format(path, f"{key}: script folder unknown."))
                continue
            references.add(name, trigger, root, prefix, scoped=True, hook_source=source,
                           hook_context=(key, path, condition))
    return launch_entries(source, path, found, location_for=location, conditions=conditions, hook_sources=(source,))


def launch_location(path, number, scripts):
    return f"Script {number} in `{path}`" if scripts else f"Line {number} of `{path}`"


def launch_entries(source, path, found, *, scripts=False, instruction=False, triggers=(),
                   location_for=None, conditions=None, hook_sources=(), kind=None, label="", qualifier=""):
    kind = kind or ("command hook" if location_for else "instruction file" if instruction else "project file")
    locations = {}
    for index, (number, tool, flag) in enumerate(dict.fromkeys(found), 1):
        locations.setdefault(number, []).append((f"{source}:launch-{index}", tool, flag))
    for index, (number, matches) in enumerate(locations.items()):
        location = location_for(number) if location_for else launch_location(path, number, scripts)
        if label:
            location += f" ({label})"
        requests = {}
        for _, tool, flag in matches:
            requests.setdefault(tool, []).append(flag)
        targets = [f"{tool} launch with checks off ({', '.join(f'`{flag}`' for flag in flags)})"
                   for tool, flags in requests.items()]
        reference_note = f" {qualifier}" if qualifier else ""
        if index == 0 and triggers:
            reference_note += f" Referenced from {', '.join(triggers)}."
        condition = conditions.get(number) if conditions else None
        if condition:
            reference_note += f" {condition}."
        verb = "configures" if location_for else "requests"
        evidence = f"{location} {verb} a " + " and a ".join(targets) + "." + reference_note
        action = "configures a launch of" if location_for else "can start"
        heading = f"{location} {action} {' and '.join(requests)} with checks off."
        facts = {PROJECT_LAUNCH.id: True, "launch_heading": heading, "launch_reference_note": reference_note,
                 "launch_location": location, "launch_matches": matches, "launch_hook_sources": hook_sources,
                 "launch_kind": kind}
        if label:
            agents = [f"{tool} ({', '.join(f'`{flag}`' for flag in flags)})" for tool, flags in requests.items()]
            facts["launch_row"] = f"{location} — {' and '.join(agents)}."
            facts["launch_qualifier"] = qualifier
        yield {"id": matches[0][0], "source": source, "name": "agent launch",
               "kind": "instruction file" if instruction else "project launch",
               "observations": [evidence], "facts": facts}


def describe_launch(risk, entry, *, user_bypass_disabled=False, managed_bypass_path=None):
    facts = entry["facts"]
    matches = facts["launch_matches"]
    flags = tuple(dict.fromkeys(flag for _, _, flag in matches))
    claude = any(tool == "Claude Code" for _, tool, _ in matches)
    options = [f"`{flag}`" for flag in flags]
    listed = " and ".join((", ".join(options[:-1]), options[-1])) if len(options) > 1 else options[0]
    repair = f"Remove {listed} from this launch"
    advice = f"{repair} and scan again."
    heading = facts["launch_heading"]
    explanation = entry["observations"][0]
    context = ""
    bypass_disabled = user_bypass_disabled or managed_bypass_path is not None
    if claude and bypass_disabled:
        location = facts["launch_location"]
        heading = f"{location} requests Claude Code bypass mode."
        if any(tool == "Codex" for _, tool, _ in matches):
            heading = f"{location} requests Claude Code bypass mode and a Codex launch with checks off."
        context = ("Your user settings disable Claude Code bypass mode through "
                   "`permissions.disableBypassPermissionsMode` when those settings apply. "
                   "Stay-safe did not run this launch.")
        if managed_bypass_path is not None:
            context = (f"Managed policy in `{managed_bypass_path}` configures "
                       "`permissions.disableBypassPermissionsMode` to disable bypass when that policy applies.")
        explanation += f" {context}"
    elif claude:
        advice += " " + CLAUDE_BYPASS_CONTROL
    if len(matches) > 1:
        risk["related_entries"] = [identifier for identifier, _, _ in matches[1:]]
    risk.update(title=heading, explanation=explanation, advice=advice,
                _launch_context=context, _launch_flags=", ".join(flags), _launch_repairs=repair,
                _launch_location=facts["launch_location"], _launch_reference_note=facts["launch_reference_note"],
                _launch_hook_sources=facts["launch_hook_sources"], _launch_kind=facts["launch_kind"],
                _claude_launch=claude and not bypass_disabled,
                _managed_launch=claude and managed_bypass_path is not None)
    if "launch_row" in facts:
        risk.update(_launch_row=facts["launch_row"], _launch_qualifier=facts["launch_qualifier"])


def recipe_lines(text, gaps):
    recipe, continued, definitions = False, False, 0
    command_line, parts = None, []
    for line_number, line in enumerate(text.splitlines(), 1):
        if command_line is not None:
            command = line.removeprefix("\t")
        elif continued:
            continued = line.endswith("\\")
            continue
        else:
            command = None
            definition = line.lstrip().split(None, 1)
            if not line.startswith("\t") and definition and definition[0] in ("define", "endef"):
                definitions = max(0, definitions + (1 if definition[0] == "define" else -1))
                recipe = False
            if not definitions:
                if line.startswith("\t") and recipe:
                    command = line.lstrip("\t @+-")
                elif line.strip() and not line.lstrip().startswith("#"):
                    if RECIPE_PREFIX.match(line):
                        gaps.append(f"Recipes from line {line_number} use a recipe prefix stay-safe doesn't check.")
                        return
                    target = TARGET.match(line)
                    recipe = target is not None
                    if target:
                        prerequisites, separator, body = line[target.end():].partition(";")
                        if separator and "#" not in prerequisites and "=" not in prerequisites:
                            command = body.lstrip(" \t@+-")
        continued = line.endswith("\\")
        if command is None:
            continue
        if command_line is None:
            command_line = line_number
        if continued:
            parts.append(command)
        else:
            parts.append(command)
            joined = RECIPE_CONTINUATION.sub(lambda match: "" if match[0] == "\\\n" else match[0], "\n".join(parts))
            yield command_line, joined
            command_line, parts = None, []
    if command_line is not None:
        yield command_line, "\n".join(parts)
        gaps.append(f"Recipe on line {command_line} ends with an incomplete continuation.")


def package_scripts(text):
    package = json.loads(text)
    scripts = package.get("scripts", {}) if isinstance(package, dict) else None
    if not isinstance(scripts, dict) or any(not isinstance(value, str) for value in scripts.values()):
        raise ValueError("invalid package scripts")
    return enumerate(scripts.values(), 1)


def reference_origins(triggers):
    origins, hook_groups = [], {}
    for text, (_, context) in triggers.items():
        if context is None:
            origins.append(text)
        else:
            key, path, condition = context
            hook_groups.setdefault((path, condition), []).append(key)
    for (path, condition), keys in hook_groups.items():
        context = f" ({condition})" if condition else ""
        origins.append(f"{' and '.join(keys)} in `{path}`{context}")
    return origins


class ScriptReferences:
    def __init__(self, read):
        self.read = read
        self.locations = {}
        self.rejected = {}

    def add(self, reference, trigger, root, prefix, *, scoped=False, hook_source=None, hook_context=None):
        parts = reference.split("/")
        if reference.startswith("/") or ":" in reference or any(part.rstrip(" \t") == ".." for part in parts):
            reason = "Use a project-relative path without parent traversal."
            label = "hook script" if hook_source else parts[-1] if scoped else reference
        elif root is None:
            reason = "The instruction does not establish the script's folder."
            label = reference.removeprefix("./")
        else:
            name = "/".join(part for part in parts if part not in ("", "."))
            path = root / name
            record = self.locations.setdefault(path, (root, name, prefix + name, {}, scoped))
            record[3][trigger] = hook_source, hook_context
            return
        if scoped:
            reason += f" Referenced from {trigger}."
        self.rejected.setdefault((label, reason), None)

    def scan(self, entries, gaps):
        gaps.extend(PROJECT_UNREAD.format(label, reason) for label, reason in self.rejected)
        for root, name, path, triggers, scoped in self.locations.values():
            text = self.read(name, root)
            if isinstance(text, Exception):
                reason = "The referenced file is missing." if isinstance(text, FileNotFoundError) else UNREAD_FILE
                if scoped:
                    reason += f" Referenced from {', '.join(triggers)}."
                label = "hook script" if all(source for source, _ in triggers.values()) else path
                gaps.append(PROJECT_UNREAD.format(label, reason))
                continue
            found, script_gaps = [], []
            for number, command in script_lines(text, script_gaps):
                for words, complete in command_words(command):
                    found.extend((number, tool, flag) for tool, flag in options(words))
                    nested = shell_reference(words, complete)
                    if nested is not None:
                        reason = f"Line {number} of `{path}` starts another shell script."
                        gaps.append(PROJECT_UNREAD.format(nested.removeprefix("./"), reason))
            hook_sources = tuple(dict.fromkeys(source for source, _ in triggers.values() if source))
            entries.extend(launch_entries(f"project-{path}", path, found, triggers=reference_origins(triggers),
                                          hook_sources=hook_sources,
                                          kind="shell script" if scoped else None))
            gaps.extend(PROJECT_UNREAD.format(path, reason) for reason in script_gaps)


def launch_commands(commands, path, found, add_reference, unread, *, label, literal=False, known_root=True):
    for number, command in commands:
        parts = [(command, True)] if literal else command_words(command)
        for words, complete in parts:
            found.extend((number, tool, flag) for tool, flag in options(words, literal=literal))
            reference = shell_reference(words, complete, literal=literal)
            if reference is not None:
                location = f"{launch_location(path, number, False)} ({label})"
                if known_root:
                    add_reference(reference, location)
                else:
                    unread(f"{location} starts a shell script from an unchecked working directory.")


def editor_and_hook_launches(root, prefix, read, entries, gaps, references):
    def unread(name, reason=UNREAD_FILE):
        gaps.append(PROJECT_UNREAD.format(prefix + name, reason))

    def add_reference(reference, location):
        references.add(reference, location, root, prefix)

    tasks = []
    for number, payload, literal, known_root in vscode_tasks(root, read, unread):
        script_gaps = []
        commands = [(number, payload)] if literal else (
            (number, command) for _, command in script_lines(payload, script_gaps)
        )
        launch_commands(commands, prefix + TASK_FILE, tasks, add_reference, lambda reason: unread(TASK_FILE, reason),
                        label=TASK_LABEL, literal=literal, known_root=known_root)
        for reason in script_gaps:
            unread(TASK_FILE, f"Task command on line {number}: {reason}")
    entries.extend(launch_entries(f"project-{prefix}{TASK_FILE}", prefix + TASK_FILE, tasks, label=TASK_LABEL))

    directory = git_hook_directory(root, read, unread)
    checked = set()
    for folder, label in ((directory, GIT_LABEL), (".husky", HUSKY_LABEL)):
        for name, text, known_root in hook_files(root, folder, label, read, unread, checked):
            found, script_gaps = [], []
            launch_commands(script_lines(text, script_gaps), prefix + name, found, add_reference,
                            lambda reason: unread(name, reason), label=label, known_root=known_root)
            entries.extend(launch_entries(f"project-{prefix}{name}", prefix + name, found,
                                          label=label, qualifier=HOOK_ACTIVATION))
            for reason in script_gaps:
                unread(name, reason)


def project_launches(root, prefix, read, references=None):
    entries, gaps = [], []
    own_references = references is None
    if own_references:
        references = ScriptReferences(read)
    for name in ("package.json", "Makefile"):
        path = prefix + name
        try:
            (root / name).lstat()
        except FileNotFoundError:
            continue
        except OSError as error:
            text = error
        else:
            text = read(name, root)
        if isinstance(text, FileNotFoundError):
            continue
        if isinstance(text, Exception):
            gaps.append(PROJECT_UNREAD.format(path, UNREAD_FILE))
            continue
        scripts = name == "package.json"
        recipe_gaps = []
        if scripts:
            try:
                commands = package_scripts(text)
            except (ValueError, RecursionError):
                gaps.append(PROJECT_UNREAD.format(path, "The file should be a JSON object with string script values."))
                continue
        else:
            commands = recipe_lines(text, recipe_gaps)
        found = []
        for position, command in commands:
            for words, complete in command_words(command):
                found.extend((position, tool, flag) for tool, flag in options(words))
                reference = shell_reference(words, complete)
                if reference is not None:
                    references.add(reference, launch_location(path, position, scripts), root, prefix)
        entries.extend(launch_entries(f"project-{name}", path, found, scripts=scripts))
        gaps.extend(PROJECT_UNREAD.format(path, reason) for reason in recipe_gaps)
    editor_and_hook_launches(root, prefix, read, entries, gaps, references)
    if own_references:
        references.scan(entries, gaps)
    return entries, gaps
