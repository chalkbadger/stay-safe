import re

from .rules import MODEL_SHELL


SOURCE = re.compile(r"""(python3?|node)[ \t]+(['"]?)([\w./@+-]+(?: +[\w./@+-]+)*\.(?:py|m?js|cjs))\2""")
MODEL_URL = re.compile(r"https?://api\.(?:openai|anthropic)\.com(?:/[^\s]*)?", re.I | re.ASCII)
BASES = {"OPENAI_BASE_URL", "ANTHROPIC_BASE_URL"}
KEYS = {"OPENAI_API_KEY", "ANTHROPIC_API_KEY"}
MODEL_CREDENTIALS = KEYS | {"ANTHROPIC_AUTH_TOKEN", "GEMINI_API_KEY", "GOOGLE_API_KEY"}


def source_name(command):
    match = SOURCE.fullmatch(command.strip())
    if not match:
        return None
    runner, quote, path = match.groups()
    if (not quote and " " in path) or path.startswith(("-", "/")):
        return None
    if any(part.rstrip() == ".." for part in path.split("/")):
        return None
    if (runner == "node") == path.endswith(".py"):
        return None
    return "/".join(part for part in path.split("/") if part not in ("", "."))


PY_STRING = r"""(?:"[^"\\]*"|'[^'\\]*')"""
LOOKUP = rf"os\.(?:environ\[\s*{PY_STRING}\s*\]|getenv\(\s*{PY_STRING}\s*\))"
POST = re.compile(rf"requests\.post\(\s*({PY_STRING}|{LOOKUP}|[A-Za-z_]\w*)"
                  rf"(?:\s*,\s*headers\s*=\s*\{{\s*({PY_STRING})\s*:\s*({LOOKUP})\s*\}})?\s*\)")
PY_ASSIGN = re.compile(r"([A-Za-z_]\w*)\s*=\s*(.+)")
SYSTEM = re.compile(r"os\.system\((.+)\)")
RUN = re.compile(r"subprocess\.run\((.+),\s*shell\s*=\s*True\s*\)")
PY_COMMENT = re.compile(r"""'[^']*'|"[^"]*"|#.*""")


def environment(expr, names):
    return expr.startswith("os.") and re.search(PY_STRING, expr)[0][1:-1] in names


def model_request(expr):
    match = POST.fullmatch(expr)
    if not match:
        return False
    url, header, value = match.groups()
    if (url.startswith(("'", '"')) and MODEL_URL.fullmatch(url[1:-1])) or environment(url, BASES):
        return True
    return (header and header[1:-1].lower() in ("x-api-key", "authorization")
            and environment(value, KEYS))


def response_text(expr, bindings):
    if expr.endswith(".text"):
        value = expr[:-5]
        return model_request(value) or bindings.get(value) == "response"
    return bindings.get(expr) == "text"


IDENTIFIER = r"[A-Za-z_$][\w$]*"
FETCH = re.compile(r"""await\s+fetch\(\s*(?:process\.env\.(\w+)|"([^"]*)"|'([^']*)')\s*\)""")
TEXT = re.compile(rf"await\s+(?:\((.+)\)|({IDENTIFIER}))\.text\(\)")
ASSIGN = re.compile(rf"(?:(?:let|const|var)\s+)?({IDENTIFIER})\s*=\s*(.+)")
EXEC = re.compile(r"child_process\.exec(?:Sync)?\((.+)\)")
COMMENT = re.compile(r"""'[^']*'|"[^"]*"|//.*""")


def fetch(expr):
    match = FETCH.fullmatch(expr)
    return match and (match[1] in BASES or MODEL_URL.fullmatch(match[2] or match[3] or ""))


def node_text(expr, bindings):
    if bindings.get(expr) == "text":
        return True
    match = TEXT.fullmatch(expr)
    return match and (fetch(match[1] or "") or bindings.get(match[2]) == "response")


def shell_calls(text, python):
    if python:
        excluded = ("'" * 3, '"' * 3)
        comment, assignments, request, argument = PY_COMMENT, PY_ASSIGN, model_request, response_text
    else:
        excluded = ("/*", "`")
        comment, assignments, request, argument = COMMENT, ASSIGN, fetch, node_text
    if any(token in text for token in (*excluded, "\\\n")):
        return
    bindings = {}
    indent = ""
    for number, line in enumerate(text.split("\n"), 1):
        for token in comment.finditer(line):
            if token[0].startswith(("#", "//")):
                line = line[:token.start()]
                break
        if not line.strip():
            continue
        margin = line[:len(line) - len(line.lstrip())]
        if python and margin != indent:
            bindings.clear()
            indent = margin
        line = line.strip().removesuffix(";").strip()
        if assignment := assignments.fullmatch(line):
            name, value = assignment.groups()
            if argument(value, bindings):
                bindings[name] = "text"
                continue
            if request(value):
                bindings[name] = "response"
                continue
        call = (SYSTEM.fullmatch(line) or RUN.fullmatch(line)) if python else EXEC.fullmatch(line)
        if call and argument(call[1].strip(), bindings):
            yield number
            continue
        bindings.clear()


def model_entries(path, text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    calls = shell_calls(text, path.endswith(".py"))
    source = f"project-{path}"
    for line in calls:
        where = f"Line {line} of `{path}`"
        yield {"id": f"{source}:shell-{line}", "source": source, "name": "shell call", "kind": "project launch",
               "observations": [where], "facts": {MODEL_SHELL.id: True}}
