"""Match loaded Bash asks before the settings reader groups unchecked positions."""

from . import claude
from .claude_web import LABELS, SHELL, approvals, table


def identity(rule):
    # Compare the complete checked command, never the actions its prefix covers.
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
        if scope == "managed" and table(data.get("hooks")).get("PermissionRequest"):
            return False
    if mode == "dontAsk":
        return False
    locked = resolution and resolution.hook_lock_source()
    forced = resolution.force_enabled_plugins() if locked else set()
    for entry in entries:
        facts = entry["facts"]
        if locked and facts.get("plugin_id", facts.get("plugin")) not in forced:
            continue
        if facts.get("active_modules"):
            return False
        if not facts.get("turned_off") and any(
                record["event"] == "PermissionRequest" and record["bash_match"] and claude.decides(record)
                and not record.get("http_blocked") for record in facts.get("handlers", ())):
            return False
    return True


def sandbox_auto(layers, release):
    enabled, auto = False, release is None or release < claude.BASH_DEFAULT_OFF
    for _, data in layers:
        sandbox = table(data.get("sandbox"))
        enabled = sandbox.get("enabled", enabled)
        auto = sandbox.get("autoAllowBashIfSandboxed", auto)
    return enabled is not False and auto is not False


def covered_approvals(readers, scopes, files, entries, resolution, excluded, uncertain, release):
    if resolution and resolution.uncertain:
        return set()
    managed = [("managed", policy.data) for policy in reversed(resolution.chosen)] if resolution else []
    locked = resolution and resolution.lock_source(claude.MANAGED_PERMISSION_RULES)
    covered = set()
    snapshots = [readers] if files is not None else [[key] for key in readers]
    for snapshot in snapshots:
        loaded = {}
        for key in snapshot:
            scope = scopes.get(key)
            if files and files.get(key) == ".claude/settings.local.json":
                scope = "local"
            if scope not in excluded and key not in uncertain:
                loaded[key] = readers[key]
        layers = [(scopes.get(key), reader.web_settings) for key, reader in loaded.items()] + managed
        asks = {}
        sources = [] if locked else [(reader, reader.web_settings) for reader in loaded.values()]
        sources.extend((None, data) for _, data in managed)
        for reader, data in sources:
            for position, rule in enumerate(claude.read_list(table(data.get("permissions")).get("ask")), 1):
                if name := identity(rule):
                    asks.setdefault(name, []).append((reader, position))
        if sandbox_auto(layers, release):
            asks.pop("*", None)
        relevant = entries if files is not None else readers[snapshot[0]].entries
        if not asks or not can_prompt(layers, relevant, resolution):
            continue
        matched = set()
        for key, reader in loaded.items():
            for position, rule in approvals(reader.web_settings):
                name = identity(rule)
                if name in asks:
                    covered.add(f"{key}:permissions.allow.{position}")
                    matched.add(name)
        for name in matched:
            for reader, position in asks[name]:
                if reader is not None:
                    reader.checked_rules.add(("ask", position))
    return covered
