import os
from pathlib import Path
import re

from .git_objects import metadata

SYSTEM_CONFIG = Path("/etc/gitconfig")
LIMIT = 1024 * 1024
NAME = re.compile(r"([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9._-]{1,100})")
ORIGIN = re.compile(r"https://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?", re.IGNORECASE | re.ASCII)
KEY = re.compile(r"[A-Za-z][A-Za-z0-9-]*")
LINES = {"match": "Expected repository: the configured origin matches.",
         "mismatch": "Expected repository: the configured origin differs.",
         "unknown": "Expected repository: not compared."}
GAP = "Expected repository: "
NO_CHECKOUT = "there is no Git checkout here."
NO_ORIGIN = "the checkout's Git configuration has no origin URL."
MANY = "origin has more than one URL."
PUSH = "Git pushes to a different address."
ADDRESS = "origin isn't a plain GitHub HTTPS address."
INCLUDE = "a Git configuration file includes another file."
REWRITE = "a Git configuration file rewrites URLs."
UNREADABLE = "a Git configuration file couldn't be read or parsed."
WORKTREE = "the checkout has a worktree configuration file."
ENVIRONMENT = "Git configuration environment variables are set."
OUTSIDE = "user or system Git configuration sets origin."


class Unknown(Exception):
    pass


def expected_name(value):
    match = NAME.fullmatch(value)
    if not match or match[2] in (".", "..") or match[2].lower().endswith(".git"):
        return None
    return value.lower()


def entries(path):
    try:
        data = metadata(path.resolve(strict=True), LIMIT)
    except (FileNotFoundError, NotADirectoryError):
        return None
    except (OSError, ValueError, RuntimeError):
        raise Unknown(UNREADABLE)
    try:
        text = data.decode("utf-8").removeprefix("\ufeff").replace("\r\n", "\n")
        return list(parse(text))
    except (UnicodeDecodeError, ValueError):
        raise Unknown(UNREADABLE)


def parse(text):
    section, position, size = None, 0, len(text)
    while position < size:
        char = text[position]
        if char in " \t\n":
            position += 1
        elif char in "#;":
            position = text.find("\n", position)
            position = size if position == -1 else position
        elif char == "[":
            section, position = header(text, position + 1)
        elif char.isascii() and char.isalpha():
            if section is None:
                raise ValueError
            key = KEY.match(text, position)[0]
            position += len(key)
            while position < size and text[position] in " \t":
                position += 1
            if position < size and text[position] == "=":
                value, position = parse_value(text, position + 1)
            elif position == size or text[position] == "\n":
                value = None
            else:
                raise ValueError
            yield section, key.lower(), value
        else:
            raise ValueError


def header(text, position):
    end = position
    while end < len(text) and (text[end].isascii() and text[end].isalnum() or text[end] in "-."):
        end += 1
    name = text[position:end].lower()
    if not name:
        raise ValueError
    if end < len(text) and text[end] == "]":
        base, _, sub = name.partition(".")
        return (base, sub if "." in name else None), end + 1
    while end < len(text) and text[end] in " \t":
        end += 1
    if end >= len(text) or text[end] != '"':
        raise ValueError
    sub, end = [], end + 1
    while end < len(text) and text[end] != '"':
        char = text[end]
        if char == "\n":
            raise ValueError
        if char == "\\":
            end += 1
            if end >= len(text) or text[end] == "\n":
                raise ValueError
            char = text[end]
        sub.append(char)
        end += 1
    if text[end + 1:end + 2] != "]":
        raise ValueError
    return (name, "".join(sub)), end + 2


def parse_value(text, position):
    value, spaces, quoted = [], 0, False
    escapes = {"t": "\t", "n": "\n", "b": "\b", "\\": "\\", '"': '"'}
    while position < len(text):
        char = text[position]
        position += 1
        if char == "\n":
            if quoted:
                raise ValueError
            break
        if not quoted and char in " \t":
            spaces += any(value)
            continue
        if not quoted and char in "#;":
            end = text.find("\n", position)
            position = len(text) if end == -1 else end + 1
            break
        value.append(" " * spaces)
        spaces = 0
        if char == "\\":
            following = text[position:position + 1]
            position += 1
            if following == "\n":
                continue
            if following not in escapes:
                raise ValueError
            value.append(escapes[following])
        elif char == '"':
            quoted = not quoted
        else:
            value.append(char)
    if quoted:
        raise ValueError
    return "".join(value), position


def check(items, local):
    for (name, sub), key, _ in items:
        if name in ("include", "includeif"):
            raise Unknown(INCLUDE)
        if name == "url" and key in ("insteadof", "pushinsteadof"):
            raise Unknown(REWRITE)
        if not local and name == "remote" and sub == "origin":
            raise Unknown(OUTSIDE)


def user_configs():
    home = os.environ.get("HOME") or (str(Path.home()) if os.name == "nt" else "")
    xdg = os.environ.get("XDG_CONFIG_HOME")
    places = [Path(home) / ".gitconfig", Path(home) / ".config" / "git" / "config"] if home else []
    if xdg:
        places[1:] = [Path(xdg) / "git" / "config"]
    return [*places, SYSTEM_CONFIG]


def origin_urls(git_checkout):
    if any(name.startswith("GIT_CONFIG") or name in ("GIT_DIR", "GIT_COMMON_DIR") for name in os.environ):
        raise Unknown(ENVIRONMENT)
    try:
        checkout = git_checkout(Path(".").resolve(strict=True))
    except (OSError, ValueError, RuntimeError):
        raise Unknown(UNREADABLE)
    if checkout is None:
        raise Unknown(NO_CHECKOUT)
    _, gitdir, common = checkout[:3]
    for folder in {gitdir, common}:
        try:
            (folder / "config.worktree").lstat()
        except FileNotFoundError:
            continue
        except OSError:
            raise Unknown(UNREADABLE)
        raise Unknown(WORKTREE)
    local = entries(common / "config") or []
    check(local, True)
    for path in user_configs():
        check(entries(path) or [], False)
    origin = [(key, value) for (name, sub), key, value in local if (name, sub) == ("remote", "origin")]
    urls = [value for key, value in origin if key == "url"]
    if len(urls) == 1:
        for key, value in reversed(origin):
            if key != "pushurl":
                continue
            if value == "":
                break
            if value != urls[0]:
                raise Unknown(PUSH)
    return urls


def compare(expected, git_checkout):
    try:
        urls = origin_urls(git_checkout)
        if not urls:
            raise Unknown(NO_ORIGIN)
        if len(urls) > 1:
            raise Unknown(MANY)
        match = ORIGIN.fullmatch(urls[0] or "")
        if not match or not expected_name(f"{match[1]}/{match[2]}"):
            raise Unknown(ADDRESS)
    except Unknown as reason:
        return "unknown", GAP + reason.args[0]
    return ("match" if f"{match[1]}/{match[2]}".lower() == expected else "mismatch"), None


def record(runs, expected, git_checkout):
    result, gap = compare(expected, git_checkout)
    report = runs[0][0]
    report["expected_repository"] = result
    if gap:
        report["inspection_gaps"].append(gap)
        report["file_inspection"] = "incomplete"
    return result


def result_line(report):
    return LINES.get(report.get("expected_repository"))


def short_lines(runs):
    line = result_line(runs[0][0]) if runs else None
    if line and GAP + PUSH in runs[0][0]["inspection_gaps"]:
        return [f"{line} {PUSH}", ""]
    if line and GAP + ADDRESS in runs[0][0]["inspection_gaps"]:
        return [line, "We check only plain https://github.com addresses.", ""]
    return [line, ""] if line else []


def paragraph(report):
    line = result_line(report)
    return f"{line}\n\n" if line else ""


def with_result(text, report):
    if not result_line(report):
        return text
    title = 0 if text.startswith("# ") else text.find("\n# ") + 1
    summary = text.find("\n\n", title) if title or text.startswith("# ") else -1
    end = text.find("\n\n", summary + 2) if summary != -1 else -1
    if end == -1:
        return paragraph(report) + text
    return text[:end + 2] + paragraph(report) + text[end + 2:]
