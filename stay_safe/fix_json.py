import json
import re
import stat
from pathlib import Path

from .codex import MAX_BYTES, bounded_descriptor, invalid_json_constant, open_input
from .mcp_advisories import unique_object


def document(raw):
    text = raw.decode("utf-8")
    data = json.loads(text, parse_constant=invalid_json_constant, object_pairs_hook=unique_object)
    if not isinstance(data, dict):
        raise ValueError
    return text, data


def parse(raw):
    text, data = document(raw)
    if not isinstance(data.get("permissions", {}), dict):
        raise ValueError
    for key in ("allow", "ask", "deny"):
        rules = data.get("permissions", {}).get(key, [])
        if not isinstance(rules, list) or not all(isinstance(rule, str) and rule.isprintable() and rule.strip()
                                                  for rule in rules):
            raise ValueError
    return text, data


def asks(data):
    return data.get("permissions", {}).get("ask", [])


SPACE = re.compile(r"[ \n\r\t]*")


def elements(text, offset):
    decoder = json.JSONDecoder()
    mapping = text[offset] == "{"
    while True:
        start = SPACE.match(text, offset + 1).end()
        if text[start] in "]}":
            return
        key, end = decoder.raw_decode(text, start)
        if mapping:
            start = SPACE.match(text, text.index(":", end) + 1).end()
            _, end = decoder.raw_decode(text, start)
        yield key, start, end
        offset = SPACE.match(text, end).end()
        if text[offset] != ",":
            return


def member(text, offset, key):
    return next((start, end) for name, start, end in elements(text, offset) if name == key)


def edit(raw, rules, undo=False):
    text, data = parse(raw or b"{}")
    permissions = data.get("permissions", {})
    existing = asks(data)
    additions = ", ".join(map(json.dumps, rules))
    if "permissions" not in data:
        start = end = text.rindex("}")
        change = ("," if data else "") + '"permissions":{"ask":[' + additions + ']}'
    else:
        first, last = member(text, text.index("{"), "permissions")
        if "ask" not in permissions:
            start = end = last - 1
            change = ("," if permissions else "") + '"ask":[' + additions + ']'
        else:
            left, right = member(text, first, "ask")
            start = end = right - 1
            change = ("," if existing else "") + additions
            if undo:
                start = left + 1
                change = ",".join(text[a:b] for rule, a, b in elements(text, left) if rule not in rules)
    result = (text[:start] + change + text[end:]).encode("utf-8")
    if len(result) > MAX_BYTES:
        raise ValueError
    updated = parse(result)[1]
    data.setdefault("permissions", {})["ask"] = [r for r in existing if r not in rules] if undo else existing + rules
    if data != updated:
        raise ValueError
    return result


def check_home(home):
    if (not home.is_absolute() or ".." in home.parts or home.resolve() != home
            or not str(home).isprintable() or home == home.parent):
        raise ValueError
    project = Path(".claude").resolve()
    if home == project or project in home.parents:
        raise ValueError


def safe_target(home):
    if home is None:
        return False
    try:
        check_home(home)
        if not home.is_dir():
            return home.parent.is_dir()
        if home.lstat().st_mode & 0o022:
            return False
        try:
            fd = open_input(home / "settings.json")
        except FileNotFoundError:
            return True
        raw, info, reason = bounded_descriptor(fd, MAX_BYTES, single_link=True, check_size=True)
        if reason or not info.st_mode & stat.S_IRUSR or not info.st_mode & stat.S_IWUSR:
            return False
        parse(raw)
        return True
    except (ValueError, RuntimeError, OSError):
        return False
