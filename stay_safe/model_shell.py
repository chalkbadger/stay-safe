import ast
import re
import warnings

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


def attribute(expr, module, field):
    return (isinstance(expr, ast.Attribute) and expr.attr == field
            and isinstance(expr.value, ast.Name) and expr.value.id == module)


def literal(expr):
    if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
        return expr.value
    return ""


def environment(expr, names):
    if isinstance(expr, ast.Subscript) and attribute(expr.value, "os", "environ"):
        return literal(expr.slice) in names
    return (isinstance(expr, ast.Call) and attribute(expr.func, "os", "getenv")
            and len(expr.args) == 1 and literal(expr.args[0]) in names)


def model_request(expr):
    if not isinstance(expr, ast.Call) or not attribute(expr.func, "requests", "post") or not expr.args:
        return False
    url = expr.args[0]
    if MODEL_URL.fullmatch(literal(url)) or environment(url, BASES):
        return True
    for option in expr.keywords:
        if option.arg == "headers" and isinstance(option.value, ast.Dict):
            for name, value in zip(option.value.keys, option.value.values):
                if literal(name).lower() in ("x-api-key", "authorization") and environment(value, KEYS):
                    return True
    return False


def response_text(expr, bindings):
    if isinstance(expr, ast.Name):
        return bindings.get(expr.id) == "text"
    if isinstance(expr, ast.Attribute) and expr.attr == "text":
        value = expr.value
        return model_request(value) or (isinstance(value, ast.Name) and bindings.get(value.id) == "response")
    return False


def python_calls(statements):
    bindings = {}
    for statement in statements:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield from python_calls(statement.body)
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name):
            name = statement.targets[0].id
            if response_text(statement.value, bindings):
                bindings[name] = "text"
            elif model_request(statement.value):
                bindings[name] = "response"
            else:
                bindings.clear()
            continue
        if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call):
            call = statement.value
            if call.args and response_text(call.args[0], bindings):
                shell = any(arg.arg == "shell" and isinstance(arg.value, ast.Constant)
                            and arg.value.value is True for arg in call.keywords)
                if attribute(call.func, "os", "system") or (attribute(call.func, "subprocess", "run") and shell):
                    yield call.lineno
                    continue
        bindings.clear()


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


def node_calls(text):
    if any(token in text for token in ("/*", "`", "\\\n")):
        return
    bindings = {}
    for number, line in enumerate(text.split("\n"), 1):
        for token in COMMENT.finditer(line):
            if token[0].startswith("//"):
                line = line[:token.start()]
                break
        line = line.strip().removesuffix(";").strip()
        if not line:
            continue
        if assignment := ASSIGN.fullmatch(line):
            name, value = assignment.groups()
            if node_text(value, bindings):
                bindings[name] = "text"
                continue
            if fetch(value):
                bindings[name] = "response"
                continue
        if call := EXEC.fullmatch(line):
            if node_text(call[1].strip(), bindings):
                yield number
                continue
        bindings.clear()


def model_entries(path, text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if path.endswith(".py"):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                statements = ast.parse(text).body
            except (SyntaxError, ValueError, RecursionError, OverflowError):
                return
        calls = python_calls(statements)
    else:
        calls = node_calls(text)
    source = f"project-{path}"
    for line in dict.fromkeys(calls):
        where = f"Line {line} of `{path}`"
        yield {"id": f"{source}:shell-{line}", "source": source, "name": "shell call", "kind": "project launch",
               "observations": [where], "facts": {MODEL_SHELL.id: True}}
