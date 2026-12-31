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


def elements(text, offset, *, include_keys=False):
    decoder = json.JSONDecoder()
    mapping = text[offset] == "{"
    while True:
        start = SPACE.match(text, offset + 1).end()
        if text[start] in "]}":
            return
        key_start = start
        key, end = decoder.raw_decode(text, start)
        if mapping:
            start = SPACE.match(text, text.index(":", end) + 1).end()
            _, end = decoder.raw_decode(text, start)
        yield key, key_start if include_keys else start, end
        offset = SPACE.match(text, end).end()
        if text[offset] != ",":
            return


def member(text, offset, key):
    return next((start, end) for name, start, end in elements(text, offset) if name == key)


def append_rules(text, data, rules):
    root = text.index("{")
    gap = text[root + 1:SPACE.match(text, root + 1).end()]
    unit = gap.split("\n")[-1] if "\n" in gap else ""
    newline = "\r\n" if "\r\n" in gap else "\n"
    permissions = data.get("permissions", {})
    if "permissions" not in data:
        offset, depth, field, value = root, 1, "permissions", {"ask": rules}
    else:
        first, _ = member(text, root, "permissions")
        if "ask" not in permissions:
            offset, depth, field, value = first, 2, "ask", rules
        else:
            offset, _ = member(text, first, "ask")
            depth, field, value = 3, None, rules
    last = next(reversed(list(elements(text, offset))), None)
    start = last[2] if last else offset + 1
    prefix = newline + unit * depth if unit else ""
    if field:
        rendered = json.dumps(value, indent=unit or None, separators=(", ", ": ") if not unit else None)
        change = json.dumps(field) + (": " if unit or ": " in text else ":") + rendered.replace("\n", prefix)
    else:
        change = ("," + (prefix or " ")).join(map(json.dumps, rules))
    suffix = newline + unit * (depth - 1) if unit and not last and text[start] in "]}" else ""
    return text[:start] + ("," if last else "") + prefix + change + suffix + text[start:]


def omit(text, offset, removed):
    items = list(elements(text, offset, include_keys=True))
    retained = [(index, start, end) for index, (name, start, end) in enumerate(items) if name not in removed]
    result = [text[:offset + 1]]
    for position, (index, start, end) in enumerate(retained):
        if position:
            result.append(text[items[index - 1][2]:start])
        else:
            result.append(text[offset + 1:items[0][1]])
        result.append(text[start:end])
    end = items[-1][2]
    if not retained:
        end = SPACE.match(text, end).end()
    return "".join(result) + text[end:]


def edit(raw, rules, *, before=None):
    text, data = parse(raw or b"{}")
    existing = asks(data)
    if before is None:
        result = append_rules(text, data, rules)
        data.setdefault("permissions", {})["ask"] = existing + rules
    else:
        root = text.index("{")
        first, _ = member(text, root, "permissions")
        removed = set(rules)
        kept = [r for r in existing if r not in removed]
        if kept or "ask" in before.get("permissions", {}):
            left, _ = member(text, first, "ask")
            result = omit(text, left, removed)
            data["permissions"]["ask"] = kept
        elif len(data["permissions"]) == 1 and "permissions" not in before:
            result = omit(text, root, {"permissions"})
            del data["permissions"]
        else:
            result = omit(text, first, {"ask"})
            del data["permissions"]["ask"]
    encoded = result.encode("utf-8")
    if len(encoded) > MAX_BYTES or parse(encoded)[1] != data:
        raise ValueError
    return encoded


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
