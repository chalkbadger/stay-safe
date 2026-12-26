from bisect import bisect_right
import json
import os
import re
import stat

TASK_FILE = ".vscode/tasks.json"
TASK_LABEL = "VS Code folder-open task"
GIT_LABEL = "Git hook"
HUSKY_LABEL = "Husky hook candidate"
HOOK_ACTIVATION = "Hook activation was not checked."
PUSH_HOOKS = {"pre-receive", "update", "proc-receive", "post-receive", "post-update", "push-to-checkout"}
HOOK_NAMES = (
    "applypatch-msg", "pre-applypatch", "post-applypatch", "pre-commit", "pre-merge-commit",
    "prepare-commit-msg", "commit-msg", "post-commit", "pre-rebase", "post-checkout", "post-merge",
    "pre-push", "pre-receive", "update", "proc-receive", "post-receive", "post-update",
    "reference-transaction", "push-to-checkout", "pre-auto-gc", "post-rewrite", "sendemail-validate",
    "fsmonitor-watchman", "p4-changelist", "p4-prepare-changelist", "p4-post-changelist",
    "p4-pre-submit", "post-index-change",
)
HUSKY_HOOKS = {
    "pre-commit", "pre-merge-commit", "prepare-commit-msg", "commit-msg", "post-commit", "applypatch-msg",
    "pre-applypatch", "post-applypatch", "pre-rebase", "post-rewrite", "post-checkout", "post-merge", "pre-push", "pre-auto-gc",
}
PLATFORMS = ("windows", "linux", "osx")
GIT_CONFIG = ".git/config"
DEFAULT_HOOKS = ".git/hooks"
JSON_STRING = r'"(?:[^"\\]|\\[\s\S])*"'
JSONC_COMMENTS = re.compile(rf'{JSON_STRING}|//[^\n]*|/\*[\s\S]*?\*/')
JSONC_TRAILING_COMMAS = re.compile(rf'{JSON_STRING}|,(?=\s*[\]}}])')
JSON_SPACE = re.compile(r"[ \r\n\t]*")
DECODER = json.JSONDecoder()
CONFIG_SECTION = re.compile(r'\[([A-Za-z0-9.-]+)(?:\s+"(?:[^"\\]|\\.)*")?\]')
CONFIG_VARIABLE = re.compile(r'([A-Za-z][A-Za-z0-9-]*)\s*(=\s*)?')
CONFIG_VALUE = re.compile(r'(?:[^"\\;#]|"(?:[^"\\]|\\[ntb"\\])*"|\\[ntb"\\])*')
PORTABLE_DIRECTORY = re.compile(r"[\w./@+ -]+")
WINDOWS_DEVICE_NAME = re.compile(r"(?:CON|PRN|AUX|NUL|(?:COM|LPT)[1-9¹²³]) *(?:\.|$)", re.I)
SHELL_SHEBANG = re.compile(r"^#!\s*(?:\S*/)?(?:env\s+(?:-S\s+)?(?:\S*/)?)?(?:sh|bash|dash|zsh|ksh)(?:\s|$)")
SHELL_TASK_WORD = re.compile(r"[A-Za-z0-9_./+=:-]+")


def plain_mode(path):
    info = path.lstat()
    if os.name == "nt" and info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return stat.S_IFLNK
    return info.st_mode


def project_mode(root, name):
    path = root
    for part in name.split("/")[:-1]:
        path /= part
        if not stat.S_ISDIR(plain_mode(path)):
            raise NotADirectoryError()
    return plain_mode(root / name)


def identified_input(root, name, read, unread, sources):
    try:
        if not stat.S_ISREG(project_mode(root, name)):
            raise OSError()
    except FileNotFoundError:
        sources.add(name, "missing")
        return None
    except OSError as error:
        sources.outcome(name, error)
        unread(name)
        return None
    text = read(name, root)
    if isinstance(text, Exception):
        unread(name)
        return None
    return text


def jsonc(text):
    def blank(token):
        return re.sub(r"[^\r\n]", " ", token[0]) if not token[0].startswith('"') else token[0]

    return JSONC_TRAILING_COMMAS.sub(blank, JSONC_COMMENTS.sub(blank, text))


def json_items(text, start):
    offset = JSON_SPACE.match(text, start + 1).end()
    while text[offset] not in "]}":
        value, end = DECODER.raw_decode(text, offset)
        if text[start] == "{":
            colon = JSON_SPACE.match(text, end).end()
            position = JSON_SPACE.match(text, colon + 1).end()
            item, end = DECODER.raw_decode(text, position)
            yield value, (item, position, offset)
        else:
            yield value, offset
        offset = JSON_SPACE.match(text, end).end()
        if text[offset] == ",":
            offset = JSON_SPACE.match(text, offset + 1).end()


def task_payload(task, config):
    kind = task.get("type", config.get("type", "process"))
    command = task.get("command")
    args = task.get("args", [])
    if (kind not in ("shell", "process") or not isinstance(command, str) or not command.strip()
            or not isinstance(args, list) or not all(isinstance(arg, str) for arg in args)
            or any("${" in word for word in (command, *args))
            or "isShellCommand" in task or "isShellCommand" in config
            or any(key in task for key in PLATFORMS)
            or any(key in config for key in PLATFORMS)):
        return None
    if kind == "shell" and args:
        if "=" in command or not all(SHELL_TASK_WORD.fullmatch(word) for word in (command, *args)):
            return None
    options = (config.get("options", {}), task.get("options", {}))
    if any(not isinstance(item, dict) or "shell" in item for item in options):
        return None
    known_root = all(item.get("cwd", "${workspaceFolder}") == "${workspaceFolder}" for item in options)
    literal = kind == "process" or bool(args)
    return [command, *args] if literal else command, literal, known_root


def vscode_tasks(root, read, unread, sources):
    raw = identified_input(root, TASK_FILE, read, unread, sources)
    if raw is None:
        return
    text = jsonc(raw.removeprefix("\ufeff"))
    try:
        config = json.loads(text)
        if not isinstance(config, dict) or not isinstance(config.get("tasks", []), list):
            raise ValueError()
    except (ValueError, RecursionError):
        unread(TASK_FILE, "It should be a JSONC object with a tasks array.")
        return
    if not config.get("tasks"):
        return
    _, start, _ = dict(json_items(text, JSON_SPACE.match(text).end()))["tasks"]
    newlines = [match.start() for match in re.finditer(r"\n", text)]
    for index, (task, offset) in enumerate(json_items(text, start)):
        run_options = task.get("runOptions", {}) if isinstance(task, dict) else {}
        if not isinstance(run_options, dict) or run_options.get("runOn") != "folderOpen":
            continue
        label = task.get("label", task.get("taskName"))
        if not isinstance(label, str) or not label.strip():
            unread(TASK_FILE, f"tasks[{index}] needs a task label.")
            continue
        payload = task_payload(task, config)
        if payload is None:
            unread(TASK_FILE, f"tasks[{index}] needs a literal command. Shell commands with args need simple words.")
            continue
        _, _, command_key = dict(json_items(text, offset))["command"]
        yield bisect_right(newlines, command_key) + 1, *payload


def configured_hook_path(text):
    section = None
    path = DEFAULT_HOOKS
    bare, worktree = False, False
    for line in text.removeprefix("\ufeff").splitlines():
        line = line.strip()
        if line.startswith("["):
            match = CONFIG_SECTION.match(line)
            if not match:
                raise ValueError("The local Git config syntax is unsupported.")
            section = match[1].lower()
            if section in ("include", "includeif") or section.startswith("includeif."):
                raise ValueError("Git config includes are outside this check.")
            if line[1:match.end() - 1].lower() != section:
                section = ""
            line = line[match.end():].strip()
        if not line or line.startswith(("#", ";")):
            continue
        key = CONFIG_VARIABLE.match(line)
        if key is None or section is None:
            raise ValueError("The local Git config syntax is unsupported.")
        value = CONFIG_VALUE.match(line, key.end()) if key[2] else None
        tail = line[value.end() if value else key.end():]
        if tail and not tail.startswith(("#", ";")):
            raise ValueError("The local Git config syntax is unsupported.")
        if section != "core":
            continue
        variable = key[1].lower()
        literal = value[0].rstrip().replace('"', "") if value else ""
        if variable == "hookspath":
            path = literal
        elif variable == "bare":
            bare = value is None or literal.lower() not in ("", "false", "no", "off", "0")
        elif variable == "worktree":
            worktree = True
    if bare or worktree:
        raise ValueError("Git hook paths in bare repositories or with core.worktree are outside this check.")
    return normalize_hook_path(path)


def normalize_hook_path(path):
    parts = path.split("/")
    if (len(path.encode("utf-8")) > 4096 or not PORTABLE_DIRECTORY.fullmatch(path) or path.startswith("/")
            or any(part not in ("", ".") and part.endswith((" ", ".")) for part in parts)
            or (os.name == "nt" and any(WINDOWS_DEVICE_NAME.match(part) for part in parts))):
        raise ValueError("core.hooksPath should be a literal project-relative directory without parent traversal.")
    return "/".join(part for part in parts if part not in ("", ".")) or "."


def git_hook_directory(root, read, unread):
    try:
        mode = plain_mode(root / ".git")
    except FileNotFoundError:
        return None
    except OSError:
        unread(".git", "The Git metadata directory could not be checked.")
        return None
    if not stat.S_ISDIR(mode):
        unread(".git", "Git hooks were not checked because Git metadata indirection is outside this check.")
        return None
    text = read(GIT_CONFIG, root)
    if isinstance(text, FileNotFoundError):
        return DEFAULT_HOOKS
    if isinstance(text, Exception):
        unread(GIT_CONFIG)
        return None
    try:
        return configured_hook_path(text)
    except ValueError as error:
        unread(GIT_CONFIG, str(error))
        return None


def hook_files(root, directory, label, read, unread, checked, sources):
    if directory is None:
        return
    directory_prefix = "" if directory == "." else directory + "/"
    try:
        if directory != "." and not stat.S_ISDIR(project_mode(root, directory)):
            raise NotADirectoryError()
    except FileNotFoundError:
        if directory not in (DEFAULT_HOOKS, ".husky"):
            unread(directory, "The directory selected by core.hooksPath is missing.")
        return
    except OSError:
        unread(directory, "It should be a directory inside the project without a symbolic link.")
        return
    for hook in HOOK_NAMES:
        if label == HUSKY_LABEL and hook not in HUSKY_HOOKS:
            continue
        name = directory_prefix + hook
        if name in checked:
            continue
        item = f"{label}: {hook}"
        try:
            mode = project_mode(root, name)
        except FileNotFoundError:
            sources.add(item, "missing")
            continue
        except OSError as error:
            sources.outcome(item, error)
            unread(name)
            continue
        if not stat.S_ISREG(mode):
            sources.skipped(item, "Not a regular file.")
            unread(name)
            continue
        if label == GIT_LABEL and os.name != "nt" and not mode & 0o111:
            sources.skipped(item, "The hook is not executable.")
            continue
        checked.add(name)
        text = read(name, root, source_label=item)
        if isinstance(text, Exception):
            unread(name)
        elif label == GIT_LABEL and text.startswith("#!") and not SHELL_SHEBANG.match(text.split("\n", 1)[0]):
            unread(name, "The hook uses an unsupported interpreter.")
        else:
            yield name, text, label == GIT_LABEL and hook not in PUSH_HOOKS
