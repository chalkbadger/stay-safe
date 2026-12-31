import re

from . import claude
from .claude_web import LABELS, SHELL, approvals, permission_layers, table


def identity(rule):
    if rule in ("Bash", "Bash(*)"):
        return "*"
    if not isinstance(rule, str) or not rule.startswith("Bash(") or not rule.endswith(")"):
        return None
    spec = rule[5:-1]
    if spec in claude.OPTION_PATTERNS:
        return spec
    if not spec.endswith((" *", ":*")):
        return None
    name = spec[:-2]
    if name in claude.OPTION_PATTERNS or name == "Bash":
        return None
    if (rule in LABELS or rule in SHELL or name in claude.CHECKED_COMMANDS or name == "rm -rf"
            or name.startswith("env ") and claude.code_approval(f"Bash({spec[4:]})")):
        return name
    return None


def can_prompt(layers, entries, resolution):
    mode = None
    for scope, data in layers:
        perms = table(data.get("permissions"))
        mode = perms.get("defaultMode", mode)
        if scope != "project" and perms.get("denyInsteadOfPrompting") is True:
            return False
        if scope == "managed":
            if table(data.get("hooks")).get("PermissionRequest") or any(table(data.get("enabledPlugins")).values()):
                return False
    if mode == "dontAsk":
        return False
    locked = resolution and resolution.hook_lock_source()
    forced = resolution.force_enabled_plugins() if locked else set()
    for entry in entries:
        facts = entry["facts"]
        if locked and facts.get("plugin_id", facts.get("plugin")) not in forced:
            continue
        if facts.get("plugin_on") and not facts.get("hooks_checked"):
            return False
        if not facts.get("turned_off") and any(
                record["event"] == "PermissionRequest" and record["bash_match"]
                for record in facts.get("handlers", ())):
            return False
    return True


def sandbox_auto(layers, release):
    enabled, auto = False, release is None or release < claude.BASH_DEFAULT_OFF
    for _, data in layers:
        sandbox = table(data.get("sandbox"))
        enabled = sandbox.get("enabled", enabled)
        auto = sandbox.get("autoAllowBashIfSandboxed", auto)
    return enabled is not False and auto is not False


def covered_approvals(readers, managed_readers, scopes, files, entries, resolution, excluded, uncertain, release):
    if "managed" in excluded or resolution and resolution.uncertain:
        return set()
    managed = [("managed", policy.data) for policy in reversed(resolution.chosen)] if resolution else []
    locked = resolution and resolution.lock_source(claude.MANAGED_PERMISSION_RULES)
    covered = set()
    snapshots = [readers] if files is not None else [[key] for key in readers]
    for snapshot in snapshots:
        loaded = {}
        for key in snapshot:
            scope = scopes.get(key)
            if readers[key].private:
                scope = "local"
            if scope not in excluded and key not in uncertain:
                loaded[key] = readers[key]
        if any(not reader.hooks_checked for reader in loaded.values()):
            continue
        layers = [(scopes.get(key), reader.web_settings) for key, reader in loaded.items()] + managed
        asks = {}
        if locked:
            loaded.clear()
        sources = [(reader, reader.web_settings) for reader in loaded.values()]
        sources.extend((None, data) for _, data in managed)
        denied = set()
        for reader, data in sources:
            permissions = table(data.get("permissions"))
            denied.update(identity(rule) for rule in claude.read_list(permissions.get("deny")))
            for position, rule in enumerate(claude.read_list(permissions.get("ask")), 1):
                if name := identity(rule):
                    asks.setdefault(name, []).append((reader, position))
        if "*" in denied:
            continue
        for name in denied:
            asks.pop(name, None)
        if sandbox_auto(layers, release):
            asks.pop("*", None)
        relevant = entries if files is not None else readers[snapshot[0]].entries
        if not asks or not can_prompt(layers, relevant, resolution):
            continue
        matched = set()
        for reader in (*loaded.values(), *managed_readers.values()):
            saved = {entry["id"] for entry in reader.entries if entry["facts"].get("saved_approval")}
            for position, rule in approvals(reader.web_settings):
                name = identity(rule)
                entry_id = f"{reader.source}:permissions.allow.{position}"
                if name in asks and entry_id in saved:
                    covered.add(entry_id)
                    matched.add(name)
        for name in matched:
            for reader, position in asks[name]:
                if reader is not None:
                    reader.checked_rules.add(("ask", position))
    return covered


def instruction_matches(instructions, readers, scopes, resolution, excluded, uncertain, release):
    commands = {target for record in instructions for _, target in record.unreviewed_programs
                if re.fullmatch(r"node (?!-)[\w./-]+(?: [\w./=-]+)*", target)}
    if not commands:
        return {}
    if "managed" in excluded or resolution and resolution.uncertain:
        return {command: (None, "managed settings") for command in commands}
    loaded = {source: reader for source, reader in readers.items()
              if source not in uncertain and ("local" if reader.private else scopes.get(source)) not in excluded}
    layers, permissions, _ = permission_layers(loaded, scopes, resolution)
    sources = [(data, next((reader for reader in loaded.values() if reader.web_settings is data), None))
               for data in permissions]
    matches = {}
    check = None
    if uncertain:
        check = "settings that may not load"
    elif any(not reader.hooks_checked for reader in loaded.values()):
        check = "unchecked hooks"
    elif any(table(data.get("permissions")).get("defaultMode", "default") != "default"
             or table(data.get("permissions")).get("denyInsteadOfPrompting") for _, data in layers):
        check = "the permission mode"
    elif sandbox_auto(layers, release):
        check = "automatic sandbox approval"
    for key in ("deny", "ask", "allow"):
        for data, reader in sources:
            rules = table(data.get("permissions")).get(key, [])
            if not isinstance(rules, list) or not isinstance(data.get("permissions", {}), dict):
                check = check or f"permissions.{key}"
                continue
            for position, rule in enumerate(rules, 1):
                match = isinstance(rule, str) and claude.RULE.fullmatch(rule)
                if not match or match[1] == "Bash" and claude.uncertain_bash_pattern(match[2]):
                    check = check or f"rule {position} in permissions.{key}"
                elif match[1] == "Bash":
                    for command in commands:
                        if claude.bash_matches(match[2], command):
                            if key != "allow" and reader:
                                reader.checked_rules.add((key, position))
                            matches.setdefault(command, (key, check))
    return {command: matches.get(command, (None, check)) for command in commands}
