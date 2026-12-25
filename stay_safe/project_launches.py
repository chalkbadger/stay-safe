import json
import re

from .npm_inputs import NpmInputLimit, NpmReadBudget, installed_manifests, npm_lifecycle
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


def flag_options(words):
    agent = OPTIONS.get(words[0]) if words else None
    if agent is None:
        return
    tool, flags = agent
    arguments = [word[1:-1] if word.startswith(("'", '"')) and word[-1] == word[0] else word
                 for word in words[1:]]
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


def options(words):
    yield from flag_options(words)
    if (len(words) > 2 and words[0] == "claude" and words[-2] == "-p" and "--" not in words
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


def shell_reference(words, complete):
    if not words:
        return None
    command = words[0]
    operand = 0
    if command in {"sh", "bash"}:
        operand = 2 if words[1:2] == ["--"] else 1
    if operand >= len(words) or (operand == len(words) - 1 and not complete):
        return None
    path = words[operand]
    if path.startswith(("'", '"')) and path[-1] == path[0]:
        path = path[1:-1]
    if operand == 0 and not (path.startswith(("./", "../", "/")) or DRIVE_PATH.match(path)):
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


def instruction_launches(text, fence_pattern, list_pattern):
    fence = None
    for line_number, line in enumerate(text.splitlines(), 1):
        item = list_pattern.match(line)
        content = line[item.end():] if item else line
        marker = fence_pattern.match(content)
        if fence is not None:
            delimiter, shell = fence
            if marker and marker[1].startswith(delimiter) and not marker[2].strip():
                fence = None
            elif shell:
                yield from ((line_number, tool, flag) for tool, flag in launches(content))
        elif marker:
            fence = marker[1], marker[2].strip().lower() in SHELL_FENCES
        else:
            yield from ((line_number, tool, flag) for tool, flag in prose_launches(content))


def launch_location(path, number, scripts):
    return f"Script {number} in `{path}`" if scripts else f"Line {number} of `{path}`"


def launch_entries(source, path, found, *, scripts=False, instruction=False, triggers=(), positions=None, npm=False):
    locations = {}
    for index, (number, tool, flag) in enumerate(dict.fromkeys(found), 1):
        locations.setdefault(number, []).append((f"{source}:launch-{index}", tool, flag))
    for index, (number, matches) in enumerate(locations.items()):
        location = positions[number] if positions else launch_location(path, number, scripts)
        requests = {}
        for _, tool, flag in matches:
            requests.setdefault(tool, []).append(flag)
        targets = [f"{tool} launch with checks off ({', '.join(f'`{flag}`' for flag in flags)})"
                   for tool, flags in requests.items()]
        reference_note = f" Referenced from {', '.join(triggers)}." if index == 0 and triggers else ""
        evidence = f"{location} requests a " + " and a ".join(targets) + "." + reference_note
        heading = f"{location} can start {' and '.join(requests)} with checks off."
        yield {"id": matches[0][0], "source": source, "name": "agent launch",
               "kind": "instruction file" if instruction else "project launch",
               "observations": [evidence],
               "facts": {PROJECT_LAUNCH.id: True, "launch_heading": heading, "launch_reference_note": reference_note,
                         "launch_location": location, "launch_matches": matches, "npm_launch": npm}}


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
                _launch_reference_note=facts["launch_reference_note"], _launch_location=facts["launch_location"],
                _launch_matches=matches, _npm_launch=facts["npm_launch"],
                _claude_launch=claude and not bypass_disabled,
                _managed_launch=claude and managed_bypass_path is not None)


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


def referenced_launches(references, root, prefix, read, resolved, gaps, *, dependency=False):
    locations, rejected = {}, set()
    for reference, trigger in references:
        parts = reference.split("/")
        if reference.startswith("/") or ":" in reference or any(part.rstrip(" \t") == ".." for part in parts):
            if reference not in rejected:
                rejected.add(reference)
                path = prefix + reference if dependency else reference
                reason = ("Use a package-relative path without parent traversal." if dependency
                          else "Use a project-relative path without parent traversal.")
                gaps.append(PROJECT_UNREAD.format(path, reason))
            continue
        name = "/".join(part for part in parts if part not in ("", "."))
        locations.setdefault(name, {}).setdefault(trigger, dependency)
    for name, triggers in locations.items():
        path = prefix + name
        if path in resolved:
            resolved[path][1].update(triggers)
            continue
        text = read(name, root)
        if isinstance(text, NpmInputLimit):
            gaps.append(PROJECT_UNREAD.format(path, str(text)))
            break
        if isinstance(text, Exception):
            reason = "The referenced file is missing." if isinstance(text, FileNotFoundError) else UNREAD_FILE
            gaps.append(PROJECT_UNREAD.format(path, reason))
            continue
        found, script_gaps = [], []
        for number, command in script_lines(text, script_gaps):
            for words, complete in command_words(command):
                found.extend((number, tool, flag) for tool, flag in options(words))
                nested = shell_reference(words, complete)
                if nested is not None:
                    reason = f"Line {number} of `{path}` starts another shell script."
                    nested_name = nested.removeprefix("./")
                    gaps.append(PROJECT_UNREAD.format(prefix + nested_name if dependency else nested_name,
                                                      reason))
        resolved[path] = found, triggers
        gaps.extend(PROJECT_UNREAD.format(path, reason) for reason in script_gaps)


def npm_launches(root, prefix, read, entries, resolved, gaps):
    budget = NpmReadBudget()
    for name, reason in installed_manifests(root):
        path = prefix + name
        if reason:
            gaps.append(PROJECT_UNREAD.format(path, reason))
            continue
        text = budget.read(read, name, root)
        if isinstance(text, NpmInputLimit):
            gaps.append(PROJECT_UNREAD.format(path, str(text)))
            break
        if isinstance(text, Exception):
            gaps.append(PROJECT_UNREAD.format(path, UNREAD_FILE))
            continue
        try:
            commands = npm_lifecycle(text)
        except (ValueError, RecursionError):
            gaps.append(PROJECT_UNREAD.format(path, "The file should be a JSON object with a scripts object."))
            continue
        dependency = name.removesuffix("package.json")
        positions, found, references = {}, [], []
        for number, event, command in commands:
            where = f'{launch_location(path, number, False)} (npm `{event}`)'
            if not isinstance(command, str):
                gaps.append(PROJECT_UNREAD.format(path, f"Line {number}: npm `{event}` should be a string."))
                continue
            for words, complete in command_words(command):
                matches = [(number, tool, flag) for tool, flag in options(words)]
                if matches:
                    positions.setdefault(number, {}).setdefault(event, None)
                    found.extend(matches)
                reference = shell_reference(words, complete)
                if reference is not None:
                    references.append((reference, where))
        positions = {number: f'{launch_location(path, number, False)} (npm '
                     + ", ".join(f"`{event}`" for event in events) + ")"
                     for number, events in positions.items()}
        entries.extend(launch_entries(f"project-{name}", path, found, positions=positions, npm=True))
        referenced_launches(references, root, prefix + dependency,
                            lambda relative, folder: budget.read(read, dependency + relative, folder),
                            resolved, gaps, dependency=True)


def project_launches(root, prefix, read):
    entries, gaps, references = [], [], []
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
                    references.append((reference, launch_location(path, position, scripts)))
        entries.extend(launch_entries(f"project-{name}", path, found, scripts=scripts))
        gaps.extend(PROJECT_UNREAD.format(path, reason) for reason in recipe_gaps)
    resolved = {}
    referenced_launches(references, root, prefix, read, resolved, gaps)
    npm_launches(root, prefix, read, entries, resolved, gaps)
    for path, (found, triggers) in resolved.items():
        entries.extend(launch_entries(f"project-{path}", path, found, triggers=triggers, npm=any(triggers.values())))
    return entries, gaps
