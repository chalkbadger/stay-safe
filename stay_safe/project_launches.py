import json
import re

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
INLINE_CODE = re.compile(r"(?<!`)`([^`]+)`(?!`)")
SHELL_FENCES = {"", "sh", "shell", "bash", "zsh", "console"}
LAUNCH_LEAD = re.compile(r"(?:^|[.!?]\s+)(?:please\s+)?(?:run|use|execute|launch|start)\b", re.I)
TARGET = re.compile(r"^[^\s#=:]+(?: +[^\s#=:]+)*\s*:(?![:=])")
RECIPE_CONTINUATION = re.compile(r"'[^']*'|\\[^\n]|\\\n")
RECIPE_PREFIX = re.compile(r"^\s*\.RECIPEPREFIX\s*[:+?]?=")
PROJECT_UNREAD = "Project launch check for `{}`: {}"
UNREAD_FILE = "It should be a regular UTF-8 file of at most 1 MiB, without a symbolic link."
AUTO_SCRIPT_SCOPE = "Stay-safe doesn't check what a script started in auto mode goes on to run."
SCRIPT_ALLOWANCE = "A matched command can start other programs without a separate Claude Code prompt."


def without_assignments(words):
    first = next((index for index, word in enumerate(words) if not ASSIGNMENT.match(word)), len(words))
    return words[first:]


def options(words):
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
            yield from ((line_number, tool, flag) for tool, flag in launches(content))
            for code in INLINE_CODE.finditer(content):
                lead = content[:code.start()].strip()
                if not lead or LAUNCH_LEAD.search(lead):
                    yield from ((line_number, tool, flag) for tool, flag in launches(code[1]))


def launch_entries(source, path, found, *, scripts=False, instruction=False):
    for index, (number, tool, flag) in enumerate(dict.fromkeys(found), 1):
        location = f"Script {number} in" if scripts else f"Line {number} of"
        evidence = f"{location} `{path}` requests a {tool} launch with checks off (`{flag}`)."
        advice = f"Remove `{flag}` from this launch and scan again."
        if tool == "Claude Code":
            advice += (' An administrator can set `permissions.disableBypassPermissionsMode` to `"disable"` in '
                       "managed settings to turn off Claude Code's bypass mode.")
        yield {"id": f"{source}:launch-{index}", "source": source, "name": "agent launch",
               "kind": "instruction file" if instruction else "project launch",
               "observations": [evidence], "facts": {PROJECT_LAUNCH.id: True, "launch_advice": advice}}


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


def referenced_launches(references, root, prefix, read, entries, gaps):
    checked = set()
    for reference in dict.fromkeys(references):
        parts = reference.split("/")
        if reference.startswith("/") or ":" in reference or any(part.rstrip(" \t") == ".." for part in parts):
            gaps.append(PROJECT_UNREAD.format(reference, "Use a project-relative path without parent traversal."))
            continue
        name = "/".join(part for part in parts if part not in ("", "."))
        if name in checked:
            continue
        checked.add(name)
        path = prefix + name
        text = read(name, root)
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
                    gaps.append(PROJECT_UNREAD.format(nested.removeprefix("./"), reason))
        entries.extend(launch_entries(f"project-{path}", path, found))
        gaps.extend(PROJECT_UNREAD.format(path, reason) for reason in script_gaps)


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
                    references.append(reference)
        entries.extend(launch_entries(f"project-{name}", path, found, scripts=scripts))
        gaps.extend(PROJECT_UNREAD.format(path, reason) for reason in recipe_gaps)
    referenced_launches(references, root, prefix, read, entries, gaps)
    return entries, gaps
