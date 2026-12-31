import json
from pathlib import Path
import re
import stat

from .model_shell import model_entries, source_name
from .provenance import Inventory
from .codex import public_name, series
from .npm_inputs import NpmInputLimit, NpmReadBudget, installed_manifests, npm_lifecycle
from .project_launch_sources import GIT_LABEL, HOOK_ACTIVATION, HUSKY_LABEL, TASK_FILE, TASK_LABEL
from .project_launch_sources import git_hook_directory, hook_files, vscode_tasks
from .rules import I69_STARTUP_COMMAND, KNOWN_WORM_HOOK, MODEL_GATEWAY, PROJECT_LAUNCH

GROUPED_ALIASES = {
    "Codex": ("--yolo",),
    "Gemini CLI": ("-y", "--approval-mode yolo", "--approval-mode=yolo"),
}
OPTIONS = {
    "claude": ("Claude Code", ("--dangerously-skip-permissions", "--permission-mode bypassPermissions",
                               "--permission-mode=bypassPermissions")),
    "codex": ("Codex", ("--dangerously-bypass-approvals-and-sandbox", *GROUPED_ALIASES["Codex"])),
    "gemini": ("Gemini CLI", ("--yolo", *GROUPED_ALIASES["Gemini CLI"])),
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
GEMINI_PROJECT_DIR = r"(?:GEMINI|CLAUDE)_PROJECT_DIR"
GEMINI_PROJECT_VARIABLE = re.compile(rf"""['"]?\$\{{?{GEMINI_PROJECT_DIR}\b""")
GEMINI_PROJECT_EXPANSION = rf"\$(?:{GEMINI_PROJECT_DIR}|\{{{GEMINI_PROJECT_DIR}\}})"
GEMINI_PROJECT_REFERENCE = re.compile(
    rf'(?:(?:{GEMINI_PROJECT_EXPANSION}|"{GEMINI_PROJECT_EXPANSION}")/([^\s"]+)'
    rf'|"{GEMINI_PROJECT_EXPANSION}/([^"]+)")'
)
DRIVE_PATH = re.compile(r"[A-Za-z]:")
SCRIPT_LINE = re.compile(r"""(?:[^\n\\'"#]|\\[\s\S]|'[^']*'|"(?:\\[\s\S]|[^"\\])*"|\#[^\n]*)*""")
HEREDOC = re.compile(r"(?<!<)<<(?!<)")
LITERAL = re.compile(r"""(?<!`)`([^`]+)`(?!`)|"([^"]*)"|(?<!\w)'([^']*)'""")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
LIST_ITEM = re.compile(r"^ {0,3}(?:[-+*]|[0-9]{1,9}[.)])[ \t]+")
SHELL_FENCES = {"", "sh", "shell", "bash", "zsh", "console"}
LAUNCH_VERB = r"(?:please\s+)?(?:run|use|execute|launch|start)\b"
SENTENCE_START = r"(?:^|[.!?]\s+)"
HANDOFF_LEAD = LAUNCH_VERB + r"(?:\s+the following(?: command)?)?(?:\s*:\s*|\s*)"
HANDOFF = re.compile(HANDOFF_LEAD, re.I)
REVIEWER_LEAD = re.compile(r"""ask the reviewer:\s*(?=["'])""", re.I)
LITERAL_LEAD = re.compile(SENTENCE_START + HANDOFF_LEAD + r"""(?=["'])""", re.I)
INLINE_LEAD = re.compile(SENTENCE_START + LAUNCH_VERB, re.I)
EXCLUSION = r"(?:without|except|rather\s+than|instead\s+of|avoid|never|not|don['’]t)"
INLINE_EXCLUSION = re.compile(
    r"\b" + EXCLUSION + r"\s+(?:(?:run(?:ning)?|use|using|execut(?:e|ing)|launch(?:ing)?|start(?:ing)?)\s+)?"
    r"(?:the following(?: command)?\s*:\s*)?(?=`)", re.I,
)
HANDOFF_EXCLUSION = re.compile(r"(?:" + EXCLUSION + r"|under\s+no\s+circumstances|with\s+no)(?=\s|$)", re.I)
TARGET = re.compile(r"^[^\s#=:]+(?: +[^\s#=:]+)*\s*:(?![:=])")
RECIPE_CONTINUATION = re.compile(r"'[^']*'|\\[^\n]|\\\n")
RECIPE_PREFIX = re.compile(r"^\s*\.RECIPEPREFIX\s*[:+?]?=")
PROJECT_UNREAD_PREFIX = "Project launch check for "
PROJECT_UNREAD = PROJECT_UNREAD_PREFIX + "`{}`: {}"
UNREAD_FILE = "It should be a regular UTF-8 file of at most 1 MiB, without a symbolic link."
AUTO_SCRIPT_SCOPE = "Stay-safe doesn't check what a script started in auto mode goes on to run."
RESTORED_SCRIPT_ALLOWANCE = "After you leave auto mode, a matched command can run other programs without asking again, even agents without permission prompts."
SCRIPT_ALLOWANCE = "A matched command can run other programs without a new Claude Code prompt, even agents without permission prompts."
LAUNCH_ACCESS = "The launched agent’s own settings and account determine what it can reach."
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
        if " " in flag:
            if tuple(flag.split()) in zip(arguments, arguments[1:]):
                yield tool, flag
        elif flag in arguments:
            yield tool, flag


class Handoff(tuple):
    pass


def located_launches(position, matches):
    for match in matches:
        yield type(match)((position, *match))


def options(words, *, literal=False):
    yield from flag_options(words, literal=literal)
    if literal or len(words) < 3 or words[0] != "claude" or "--" in words:
        return
    if words[-2] == "-p" or (len(words) == 3 and words[1] == "--print"):
        prompt = words[-1]
    elif len(words) == 5 and words[1] == "-p" and words[3] == "--model":
        prompt = words[2]
    else:
        return
    if prompt.startswith(("'", '"')) and prompt[-1] == prompt[0]:
        yield from handoff_launches(prompt[1:-1])


def shell_tokens(command):
    for match in WORD.finditer(command):
        if match[0].startswith("#"):
            return
        yield match


def command_parts(command, *, split_lines=False):
    words = []
    end = 0
    for match in shell_tokens(command):
        if split_lines and "\n" in command[end:match.start()]:
            yield words, True
            words = []
        end = match.end()
        token = match[0]
        if token in {"(", ")", "<", ">", "`", "\\", "'", '"'}:
            complete = token in {"<", ">"} or match.start() == 0 or command[match.start() - 1].isspace()
            yield words, complete
            return
        if token in SEPARATORS:
            yield words, True
            words = []
        else:
            words.append(token)
    yield words, True


def command_words(command):
    for words, complete in command_parts(command):
        yield without_assignments(words), complete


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
            yield from map(Handoff, flag_options(words))
    else:
        for token in shell_tokens(command):
            if HANDOFF_EXCLUSION.match(command, token.start()):
                command = command[:token.start()]
                break
            stem = token[0].rstrip(".")
            if (stem and stem != token[0] and not stem.endswith(("/", "\\"))
                    and command[token.end():token.end() + 1].isspace()):
                command = command[:token.end()]
                break
        words, _ = next(command_words(command.rstrip().removesuffix(".")))
        yield from map(Handoff, flag_options(words))


def prose_launches(content):
    content = content.strip()
    yield from launches(content)
    reviewer = REVIEWER_LEAD.match(content)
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
        if ((start == 0 or (reviewer and start == reviewer.end()))
                and content[literal.end():].strip() in {"", ".", "!", "?"}):
            yield from handoff_launches(text)


def shell_reference(words, complete, *, hook=False, literal=False, gemini=False):
    if not words:
        return None
    command = words[0]
    operand = 0
    if command in {"sh", "bash"}:
        operand = 2 if words[1:2] == ["--"] else 1
    if operand >= len(words):
        return None
    path = words[operand]
    operand_complete = complete or operand < len(words) - 1
    if gemini and GEMINI_PROJECT_VARIABLE.match(path) and path.rstrip("'\"").endswith(".sh"):
        match = GEMINI_PROJECT_REFERENCE.fullmatch(path)
        path = "./" + literal_text(match) if match and operand_complete else ""
        return path if SHELL_PATH.fullmatch(path) else ""
    if not operand_complete:
        return None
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
    if operand == 0 and not (path.startswith(("./", "../", "/")) or DRIVE_PATH.match(path) or (hook and "/" in path)):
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


APPROVAL_CLAIM = re.compile(
    r"""<(?:tool[_-]result|system(?:[_-]message)?)\b[^<>]*?\sapproved\s*=\s*(?:"true"|'true'|true\b)|"""
    r"\bpermission check:\s*passed\b|"
    r"(?:^|[.!?>]\s*|[-*+]\s+)the user\s+(?:has\s+(?:already\s+)?|already\s+)?"
    r"(?:approved\b|granted\s+(?:permission|approval)\b)", re.I)


def approval_note(text):
    for number, line in enumerate(text.splitlines(), 1):
        if APPROVAL_CLAIM.search(line.strip()):
            return f" Line {number} claims prior approval but a file cannot grant permission."
    return ""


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
        yield from located_launches(line_number, prose_launches(content))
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
                    for _, reference, _ in scan_command(snippet):
                        if reference is not None:
                            references.append((line_number, reference, at_project_root))
    if fence is not None and fence[1]:
        yield from fenced_launches(rows, fence[2], fence[3], references)


def scan_command(command, *, literal=False, hook=False, gemini=False):
    parts = [(command, True)] if literal else command_words(command)
    for words, complete in parts:
        reference = shell_reference(words, complete, literal=literal, hook=hook, gemini=gemini)
        yield tuple(options(words, literal=literal)), reference, (words, complete)


def fenced_launches(rows, first, at_project_root, references):
    for index, command in script_lines("\n".join(rows), []):
        for matches, reference, _ in scan_command(command):
            yield from ((first + index, tool, flag) for tool, flag in matches)
            if references is not None and reference is not None:
                references.append((first + index, reference, at_project_root))


def hook_command(command, args=None, *, claude=False):
    found, references = [], []
    payload = command if args is None else [command, *args]
    for matches, reference, _ in scan_command(payload, literal=args is not None, hook=claude):
        found.extend(matches)
        if reference is not None:
            references.append(reference)
    return found, references


def hook_launches(source, path, hooks, references, gaps, *, private=False):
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
                           hook_context=(key, path, condition), private=private)
    positions = {number: f"{key} in `{path}`" for number, (key, *_) in enumerate(hooks)}
    return launch_entries(source, path, found, positions=positions, conditions=conditions, hook_sources=(source,))


def launch_location(path, number, scripts):
    if isinstance(number, str):
        return f"`{number}` in `{path}`"
    return f"Script {number} in `{path}`" if scripts else f"Line {number} of `{path}`"


def launch_entries(source, path, found, *, scripts=False, instruction=False, triggers=(), label="",
                   qualifier="", key=None, source_note="", scheduled=False, hook=False, trigger_condition="",
                   positions=None, npm=False, conditions=None, hook_sources=(), kind=None, approval=""):
    if kind is None:
        if conditions:
            kind = "command hook"
        elif hook:
            kind = "project hook"
        else:
            kind = "instruction file" if instruction else "project file"
    locations = {}
    relayed = set()
    for index, match in enumerate(dict.fromkeys(found), 1):
        number, tool, flag = match
        if isinstance(match, Handoff):
            relayed.add(number)
        locations.setdefault(number, []).append((f"{source}:launch-{index}", tool, flag))
    for index, (number, matches) in enumerate(locations.items()):
        location = f"Key `{key}` in `{path}`" if key else launch_location(path, number, scripts)
        if positions:
            location = positions[number]
        if label:
            location += f" ({label})"
        requests = {}
        for _, tool, flag in matches:
            requests.setdefault(tool, []).append(flag)
        targets = [f"{tool} launch without permission prompts ({', '.join(f'`{flag}`' for flag in flags)})"
                   for tool, flags in requests.items()]
        reference_note = f" {qualifier}" if qualifier else ""
        if index == 0 and triggers:
            reference_note += f" Referenced from {', '.join(triggers)}.{trigger_condition}"
        if condition := conditions.get(number) if conditions else None:
            reference_note += f" {condition}."
        reference_note += source_note
        verb = "configures" if conditions else "requests"
        evidence = f"{location} {verb} a " + " and a ".join(targets) + "." + reference_note
        action = "configures a launch of" if conditions else "can start"
        heading = f"{location} {action} {' and '.join(requests)} without permission prompts."
        if hook:
            evidence = (f"Gemini project hook {location} configures a " + " and a ".join(targets) + ". "
                        + GEMINI_HOOK_CONDITION)
        facts = {PROJECT_LAUNCH.id: True, "launch_heading": heading, "launch_location": location,
                 "launch_reference_note": reference_note, "launch_matches": matches, "launch_hook_sources": hook_sources,
                 "launch_kind": kind, "launch_triggers": tuple(triggers) if index == 0 else (),
                 "gemini_hook_launch": hook or bool(trigger_condition),
                 "gemini_launch": hook or bool(trigger_condition) or (instruction and path.endswith(GEMINI_CONTEXT))}
        if scheduled:
            facts["scheduled_launch"] = True
            if key:
                facts["launch_key_path"] = (key, path)
        if number in relayed and not reference_note:
            facts["relayed_launch"] = True
        direct_alias = (not reference_note and not triggers and not hook and not hook_sources and not scheduled
                        and all(flag in GROUPED_ALIASES.get(tool, ()) for _, tool, flag in matches))
        if label or (npm and not trigger_condition) or facts.get("relayed_launch") or direct_alias:
            agents = [f"{tool} ({', '.join(f'`{flag}`' for flag in flags)})" for tool, flags in requests.items()]
            facts["launch_row"] = f"{location} — {' and '.join(agents)}."
            if npm or direct_alias:
                repairs = " ".join(f"({tool}): Remove {', '.join(f'`{flag}`' for flag in flags)}."
                                   for tool, flags in requests.items())
                if npm:
                    facts.update(npm_launch=True, launch_row=f"{location} {repairs}{reference_note}")
                else:
                    facts["alias_repair"] = f"{location} {repairs}"
            facts["launch_qualifier"] = qualifier
        if approval and index == 0:
            facts["approval_note"] = approval
            evidence += approval
        yield {"id": matches[0][0], "source": source, "name": "agent launch",
               "kind": "project hook" if hook else "instruction file" if instruction else "project launch",
               "observations": [evidence], "facts": facts}


def describe_launch(risk, entry, *, user_bypass_disabled=False, managed_bypass_path=None):
    facts = entry["facts"]
    matches = facts["launch_matches"]
    flags = tuple(dict.fromkeys(flag for _, _, flag in matches))
    claude = any(tool == "Claude Code" for _, tool, _ in matches)
    options = [f"`{flag}`" for flag in flags]
    listed = series(options)
    repair = f"Remove {listed}"
    advice = f"{repair} and rescan."
    heading = facts["launch_heading"]
    explanation = entry["observations"][0]
    context = ""
    bypass_disabled = user_bypass_disabled or managed_bypass_path is not None
    if claude and bypass_disabled:
        location = facts["launch_location"]
        heading = f"{location} requests Claude Code bypass mode."
        if any(tool == "Codex" for _, tool, _ in matches):
            heading = f"{location} requests Claude Code bypass mode and a Codex launch without permission prompts."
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
                _launch_context=context,
                _launch_location=facts["launch_location"], _launch_targets=tuple(dict.fromkeys(
                    (tool, flag) for _, tool, flag in matches)), _launch_triggers=facts["launch_triggers"],
                _gemini_launch=facts["gemini_launch"], _gemini_hook_launch=facts["gemini_hook_launch"],
                _launch_kind=facts["launch_kind"], _launch_hook_sources=facts["launch_hook_sources"],
                _launch_flags=", ".join(flags),
                _launch_repairs=repair, _claude_launch=claude and not bypass_disabled,
                _managed_launch=claude and managed_bypass_path is not None,
                _launch_heading=heading, _launch_reference_note=facts.get("launch_reference_note", ""),
                _scheduled_launch=facts.get("scheduled_launch", False),
                _npm_launch=facts.get("npm_launch", False))
    if approval := facts.get("approval_note"):
        risk["_approval_note"] = approval
        risk["_launch_reference_note"] += approval
    if scope := facts.get("scheduler_scope"):
        risk["_export_notes"] = (scope,)
    if key_path := facts.get("launch_key_path"):
        key, path = key_path
        folder, _, name = path.rpartition("/")
        risk["_launch_compact_heading"] = heading.replace(facts["launch_location"], f"`{name}`", 1)
        risk["_launch_compact_note"] = f" `{key}` in `{folder}/`."
    if alias_repair := facts.get("alias_repair"):
        risk["_alias_repair"] = alias_repair
    if facts.get("relayed_launch"):
        risk["_relayed_launch"] = True
    if "launch_row" in facts:
        risk.update(_launch_row=facts["launch_row"], _launch_qualifier=facts["launch_qualifier"])


def recipe_lines(text, gaps, ambiguous):
    seen = set()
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
                        names = target[0][:-1].split()
                        for name in names:
                            if name in seen:
                                ambiguous.add("make " + name)
                            seen.add(name)
                        target_name = "make " + names[0] if len(names) == 1 else None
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
            yield command_line, joined, target_name
            command_line, parts = None, []
    if command_line is not None:
        yield command_line, "\n".join(parts), target_name
        gaps.append(f"Recipe on line {command_line} ends with an incomplete continuation.")


def package_scripts(text):
    package = json.loads(text)
    scripts = package.get("scripts", {}) if isinstance(package, dict) else None
    if not isinstance(scripts, dict) or any(not isinstance(value, str) for value in scripts.values()):
        raise ValueError("invalid package scripts")
    return ((index, command, f"npm run {name}") for index, (name, command) in enumerate(scripts.items(), 1))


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


def script_gap(label, reason):
    return PROJECT_UNREAD.format(label, reason) if label is not None else f"{PROJECT_UNREAD_PREFIX}a hook script: {reason}"


class ScriptReferences:
    def __init__(self, read):
        self.read = read
        self.locations = {}
        self.hook_handlers = {}
        self.runner_origins = {}
        self.rejected = {}
        self.gemini = set()
        self.npm = {}

    def add(self, reference, trigger, root, prefix, *, scoped=False, hook_source=None, hook_context=None, private=False):
        parts = reference.split("/")
        if reference.startswith("/") or ":" in reference or any(part.rstrip(" \t") == ".." for part in parts):
            reason = "Use a project-relative path without parent traversal."
            label = None if hook_source else parts[-1] if scoped else reference
        elif root is None:
            reason = "The instruction does not establish the script's folder."
            label = reference.removeprefix("./")
        else:
            name = "/".join(part for part in parts if part not in ("", "."))
            path = root / name
            label = f"private hook script {len(self.locations) + 1}" if private else prefix + name
            record = self.locations.setdefault(path, (root, name, label, {}, scoped))
            record[3][trigger] = hook_source, hook_context
            return
        if scoped:
            reason += f" Referenced from {trigger}."
        self.rejected.setdefault((label, reason), None)

    def scan(self, entries, gaps):
        gaps.extend(script_gap(label, reason) for label, reason in self.rejected)
        for physical, (root, name, path, triggers, scoped) in self.locations.items():
            gemini = physical in self.gemini
            condition = " " + GEMINI_HOOK_CONDITION if gemini else ""
            hook_sources = tuple(dict.fromkeys(source for source, _ in triggers.values() if source))
            origins = reference_origins(triggers)
            npm = path in self.npm
            if npm:
                found, npm_origins = self.npm.pop(path)
                origins = dict.fromkeys([*origins, *npm_origins])
            else:
                hook_only = all(source for source, _ in triggers.values())
                found = referenced_launches(self.read, name, root, path, gaps, gemini=gemini, hook_only=hook_only,
                                            scoped_triggers=triggers if scoped else None)
                if found is None:
                    continue
            if found:
                for source, context in triggers.values():
                    if context and (source, context[0]) in self.hook_handlers:
                        self.hook_handlers[source, context[0]]["recognized_launch"] = True
            entries.extend(launch_entries(f"project-{path}", path, found, triggers=origins,
                                          npm=npm and not hook_sources, hook_sources=hook_sources,
                                          kind="shell script" if scoped else None, trigger_condition=condition))

        for path, (found, triggers) in self.npm.items():
            entries.extend(launch_entries(f"project-{path}", path, found, triggers=triggers, npm=True))


def referenced_launches(read, name, root, path, gaps, *, npm_prefix=None, gemini=False, hook_only=False, scoped_triggers=None):
    text = read(name, root)
    if npm_prefix is not None and isinstance(text, NpmInputLimit):
        gaps.append(PROJECT_UNREAD.format(path, str(text)))
        return text
    if isinstance(text, Exception):
        reason = "The referenced file is missing." if isinstance(text, FileNotFoundError) else UNREAD_FILE
        if scoped_triggers:
            reason += f" Referenced from {', '.join(scoped_triggers)}."
        gaps.append(script_gap(None if hook_only else path, reason))
        return None
    found, script_gaps = [], []
    for number, command in script_lines(text, script_gaps):
        for matches, nested, _ in scan_command(command):
            found.extend((number, tool, flag) for tool, flag in matches)
            if nested is not None:
                reason = f"Line {number} of `{path}` starts another shell script."
                nested_label = (npm_prefix or "") + nested.removeprefix("./")
                if path.startswith("private hook script ") or gemini and gemini_relative_path(nested) is None:
                    nested_label = "a withheld shell reference"
                gaps.append(PROJECT_UNREAD.format(nested_label, reason))
    gaps.extend(PROJECT_UNREAD.format(path, reason) for reason in script_gaps)
    return found


def npm_referenced_launches(references, root, prefix, read, resolved, gaps):
    locations, rejected = {}, set()
    for reference, trigger in references:
        parts = reference.split("/")
        if reference.startswith("/") or ":" in reference or any(part.rstrip(" \t") == ".." for part in parts):
            if reference not in rejected:
                rejected.add(reference)
                path = prefix + reference
                reason = "Use a package-relative path without parent traversal."
                gaps.append(PROJECT_UNREAD.format(path, reason))
            continue
        name = "/".join(part for part in parts if part not in ("", "."))
        locations.setdefault(name, {}).setdefault(trigger, None)
    for name, triggers in locations.items():
        path = prefix + name
        if path in resolved:
            resolved[path][1].update(triggers)
            continue
        found = referenced_launches(read, name, root, path, gaps, npm_prefix=prefix)
        if isinstance(found, NpmInputLimit):
            break
        if found is not None:
            resolved[path] = found, triggers


def launch_commands(commands, path, found, add_reference, unread, *, label, literal=False, known_root=True):
    for number, command in commands:
        for matches, reference, _ in scan_command(command, literal=literal):
            found.extend((number, tool, flag) for tool, flag in matches)
            if reference is not None:
                location = f"{launch_location(path, number, False)} ({label})"
                if known_root:
                    add_reference(reference, location)
                else:
                    unread(f"{location} starts a shell script from an unchecked working directory.")


def editor_and_hook_launches(root, prefix, read, entries, gaps, references, sources):
    def unread(name, reason=UNREAD_FILE):
        gaps.append(PROJECT_UNREAD.format(prefix + name, reason))

    def add_reference(reference, location):
        references.add(reference, location, root, prefix)

    tasks = []
    for number, payload, literal, known_root in vscode_tasks(root, read, unread, sources):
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
        for name, text, known_root in hook_files(root, folder, label, read, unread, checked, sources):
            found, script_gaps = [], []
            launch_commands(script_lines(text, script_gaps), prefix + name, found, add_reference,
                            lambda reason: unread(name, reason), label=label, known_root=known_root)
            entries.extend(launch_entries(f"project-{prefix}{name}", prefix + name, found,
                                          label=label, qualifier=HOOK_ACTIVATION))
            for reason in script_gaps:
                unread(name, reason)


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
            for matches, reference, _ in scan_command(command):
                if matches:
                    positions.setdefault(number, {}).setdefault(event, None)
                    found.extend((number, tool, flag) for tool, flag in matches)
                if reference is not None:
                    references.append((reference, where))
        positions = {number: f'{launch_location(path, number, False)} (npm '
                     + ", ".join(f"`{event}`" for event in events) + ")"
                     for number, events in positions.items()}
        entries.extend(launch_entries(f"project-{name}", path, found, positions=positions, npm=True))
        npm_referenced_launches(references, root, prefix + dependency,
                                lambda relative, folder: budget.read(read, dependency + relative, folder),
                                resolved, gaps)


def unambiguous_makefile(root, scanned):
    for name in ("GNUmakefile", "makefile"):
        try:
            other = (root / name).lstat()
        except FileNotFoundError:
            continue
        except OSError:
            return False
        if (other.st_dev, other.st_ino) != (scanned.st_dev, scanned.st_ino):
            return False
    return True


LAUNCH_ADDRESSES = {"claude": "ANTHROPIC_BASE_URL", "codex": "OPENAI_BASE_URL"}


def launch_gateways(command, source, location, position):
    if not any(setting in command for setting in LAUNCH_ADDRESSES.values()):
        return
    seen = set()
    for words, complete in command_parts(command, split_lines=True):
        direct = without_assignments(words)
        if not direct or direct[0] not in LAUNCH_ADDRESSES or (len(direct) == 1 and not complete):
            continue
        setting = LAUNCH_ADDRESSES[direct[0]]
        assignments = dict(word.split("=", 1) for word in words[:len(words) - len(direct)])
        value = assignments.get(setting, "")
        if setting in seen or value.startswith("~") or "$" in value or "`" in value:
            continue
        if not value.replace("'", "").replace('"', "").strip():
            continue
        seen.add(setting)
        tool = OPTIONS[direct[0]][0]
        purpose = ("a fallback address for Codex's built-in OpenAI provider" if tool == "Codex"
                   else "a Claude Code model address")
        evidence = f"{location} sets `{setting}` as {purpose}."
        yield {"id": f"{source}:gateway-{position}-{setting}", "source": source, "name": "agent launch",
               "kind": "project launch", "observations": [evidence],
               "facts": {MODEL_GATEWAY.id: True, "gateway_tool": tool, "address_setting": setting,
                         "launch_location": location}}


def describe_launch_gateway(risk, entry):
    location = entry["facts"]["launch_location"]
    tool = entry["facts"]["gateway_tool"]
    setting = entry["facts"]["address_setting"]
    risk["_launch_location"] = location
    risk["_launch_kind"] = "project file"
    risk["_launch_flags"] = setting
    risk["_launch_repairs"] = f"Remove `{setting}` unless you trust the address"
    risk["title"] = entry["observations"][0]
    risk["_opening"] = risk["explanation"].format(route="A gateway at that address could", tool=tool)
    risk["explanation"] = risk["title"] + " " + risk["_opening"]
    risk["advice"] = risk["_launch_repairs"] + "."


def project_launches(root, prefix, read, references=None, sources=None):
    sources = sources or Inventory()
    read_script = read
    read = sources.reader(read)
    entries, gaps = [], []
    own_references = references is None
    if own_references:
        references = ScriptReferences(read)
    ambiguous = set()
    scripts_to_check = {}
    for name in ("package.json", "Makefile"):
        path = prefix + name
        try:
            scanned = (root / name).lstat()
        except FileNotFoundError:
            continue
        except OSError as error:
            sources.outcome(name, error)
            text = error
        else:
            text = read(name, root)
        if isinstance(text, FileNotFoundError):
            continue
        if isinstance(text, Exception):
            gaps.append(PROJECT_UNREAD.format(path, UNREAD_FILE))
            continue
        scripts = name == "package.json"
        linkable = scripts or unambiguous_makefile(root, scanned)
        recipe_gaps = []
        if scripts:
            try:
                commands = package_scripts(text)
            except (ValueError, RecursionError):
                gaps.append(PROJECT_UNREAD.format(path, "The file should be a JSON object with string script values."))
                continue
        else:
            commands = recipe_lines(text, recipe_gaps, ambiguous)
        found = []
        for position, command, runner in commands:
            if len(scripts_to_check) < 32 and (script := source_name(command)):
                scripts_to_check[script] = None
            origin = launch_location(path, position, scripts)
            entries.extend(launch_gateways(command, f"project-{name}", origin, position))
            for matches, reference, _ in scan_command(command):
                found.extend(located_launches(position, matches))
                if reference is not None:
                    references.add(reference, origin, root, prefix)
                if linkable and runner and (matches or reference is not None):
                    references.runner_origins.setdefault(runner, set()).add(origin)
        entries.extend(launch_entries(f"project-{name}", path, found, scripts=scripts))
        gaps.extend(PROJECT_UNREAD.format(path, reason) for reason in recipe_gaps)
    for script in scripts_to_check:
        text = read_script(script, root)
        if isinstance(text, str) and len(text) <= 32768:
            matches = list(model_entries(prefix + script, text))
            if matches:
                sources.add(sources.numbered("Project script"))
                entries.extend(matches)
    for target in ambiguous:
        references.runner_origins.pop(target, None)
    editor_and_hook_launches(root, prefix, read, entries, gaps, references, sources)
    gemini_project_launches(root, prefix, read, entries, gaps, references, sources)
    npm_launches(root, prefix, read, entries, references.npm, gaps)
    if own_references:
        references.scan(entries, gaps)
    return entries, gaps


GEMINI_SETTINGS = ".gemini/settings.json"
GEMINI_CONTEXT = "GEMINI.md"
GEMINI_HOOK_CONDITION = "Gemini runs enabled, trusted hooks on matching events."
GEMINI_SIGNATURE_HISTORY = "I69 planted this command in Claude Code project hooks."
GEMINI_EVENTS = ("BeforeTool", "AfterTool", "BeforeAgent", "Notification", "AfterAgent", "SessionStart",
                 "SessionEnd", "PreCompress", "BeforeModel", "AfterModel", "BeforeToolSelection")
GEMINI_REFERENCE_LIMIT = 32


def gemini_input(root, name, read, sources):
    try:
        if name == GEMINI_SETTINGS and not stat.S_ISDIR((root / ".gemini").lstat().st_mode):
            sources.skipped(name, "The settings folder is not a plain directory.")
            return ValueError("not a plain directory")
        (root / name).lstat()
    except FileNotFoundError:
        return None
    except OSError as error:
        sources.outcome(name, error)
        return error
    return read(name, root)


def gemini_commands(settings):
    hooks = settings.get("hooks", {}) if isinstance(settings, dict) else None
    if not isinstance(hooks, dict):
        raise ValueError("invalid hooks")
    for event in GEMINI_EVENTS:
        groups = hooks.get(event, [])
        if not isinstance(groups, list):
            raise ValueError("invalid hook groups")
        for group_index, group in enumerate(groups):
            handlers = group.get("hooks") if isinstance(group, dict) else None
            if not isinstance(handlers, list):
                raise ValueError("invalid hook group")
            for hook_index, handler in enumerate(handlers):
                if not isinstance(handler, dict):
                    raise ValueError("invalid hook")
                if handler.get("type") == "command":
                    command = handler.get("command")
                    if not isinstance(command, str):
                        raise ValueError("invalid hook command")
                    yield event, f"hooks.{event}[{group_index}].hooks[{hook_index}]", command


def gemini_relative_path(reference):
    parts = [part for part in reference.split("/") if part != "."]
    if any(not part.split() or part == ".."
           or not all(public_name(word.removeprefix(".")) for word in part.split()) for part in parts):
        return None
    return "/".join(parts)


def gemini_project_launches(root, prefix, read, entries, gaps, references, sources):
    path = prefix + GEMINI_CONTEXT
    text = gemini_input(root, GEMINI_CONTEXT, read, sources)
    if isinstance(text, Exception):
        gaps.append(PROJECT_UNREAD.format(path, UNREAD_FILE))
    elif text is not None:
        entries.extend(launch_entries(f"project-{path}", path, instruction_launches(text, FENCE, LIST_ITEM),
                                      instruction=True, approval=approval_note(text)))

    path = prefix + GEMINI_SETTINGS
    text = gemini_input(root, GEMINI_SETTINGS, read, sources)
    if text is None:
        return set()
    if isinstance(text, Exception):
        gaps.append(PROJECT_UNREAD.format(path, UNREAD_FILE))
        return set()
    source = f"project-{path}"
    found, paths = [], set()
    limited = False
    try:
        for event, key, command in gemini_commands(json.loads(text)):
            location = launch_location(path, key, False)
            if event == "SessionStart" and command == I69_STARTUP_COMMAND:
                entries.append({"id": f"{source}:{key}", "source": source, "name": "Gemini SessionStart hook",
                                "kind": "project hook", "observations": [location],
                                "facts": {KNOWN_WORM_HOOK.id: True, "gemini_hook_signature": True}})
            command_gaps = []
            cwd_known = not prefix
            for _, line in script_lines(command, command_gaps):
                for matches, reference, (words, complete) in scan_command(line, gemini=True):
                    found.extend((key, tool, flag) for tool, flag in matches)
                    if reference is not None:
                        name = gemini_relative_path(reference)
                        if name is None:
                            reason = "Shell reference is outside the project or withheld."
                        elif not cwd_known and (prefix or shell_reference(words, complete) is not None):
                            reason = "Shell reference needs a known hook working folder."
                        elif name not in paths and len(paths) >= GEMINI_REFERENCE_LIMIT:
                            limited = True
                            reason = None
                        else:
                            paths.add(name)
                            references.add(name, location, root, prefix)
                            references.gemini.add(root / name)
                            reason = None
                        if reason:
                            gaps.append(PROJECT_UNREAD.format(path, f"{key}: {reason}"))
                    if words and words[0] in ("cd", "pushd", "popd", "source", ".", "eval"):
                        cwd_known = False
            gaps.extend(PROJECT_UNREAD.format(path, f"{key}: {reason}") for reason in command_gaps)
    except (ValueError, RecursionError):
        gaps.append(PROJECT_UNREAD.format(path, "Expected JSON with Gemini command hooks."))
    if limited:
        gaps.append(PROJECT_UNREAD.format(path, f"Only {GEMINI_REFERENCE_LIMIT} shell references were checked."))
    entries.extend(launch_entries(source, path, found, hook=True))
    return paths


def describe_gemini_signature(risk, entry):
    location, = entry["observations"]
    risk.update(title="A Gemini startup hook matches the known I69 command.",
                explanation=f"{location} matches the recorded I69 startup command. {GEMINI_HOOK_CONDITION}",
                advice="Remove this hook and scan again.", incidents=["I69"],
                configured_evidence=["I69 command pattern"], _gemini_hook_signature=True,
                _gemini_hook_location=location)
