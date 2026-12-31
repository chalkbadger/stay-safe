from . import approval_decision as answers, claude
from .claude_web import FETCH, approvals, excluded, permission_layers, prefix, sharing_gaps, strings, table


def limiting(rule, permissions):
    allowed = claude.mcp_rule(rule)
    for key in ("deny", "ask"):
        for data in permissions:
            for block in strings(table(data.get("permissions")).get(key)):
                if allowed:
                    other = claude.mcp_rule(block)
                    if other and claude.mcp_reach(other, allowed) == "all":
                        return key
                elif fully_covers(block, rule):
                    return key
    return None


def fully_covers(block, rule):
    if rule in FETCH:
        return block in FETCH
    match, other = claude.RULE.fullmatch(rule), claude.RULE.fullmatch(block)
    if not (match and other and match[1] == other[1]):
        return False
    allowed, denied = match[2], other[2]
    if denied in (None, "*") or denied == allowed:
        return True
    if allowed in (None, "*") or match[1] != "Bash":
        return False
    stem = prefix(allowed)
    if denied.endswith(":*"):
        denied = denied[:-2] + " *"
    if "*" not in allowed:
        return claude.bash_matches(denied, allowed)
    if "*" in stem:
        return False
    return claude.bash_matches(denied, stem) and claude.bash_matches(denied, stem + " covered")


def limit_allowances(risks, readers, scopes, resolution, discovered):
    by_entry = {risk["entry"]: risk for risk in risks}
    for source in [None] if discovered else list(readers):
        _, permissions, _ = permission_layers(readers, scopes, resolution, source)
        for name, reader in readers.items():
            if source and name != source:
                continue
            for number, rule in approvals(reader.web_settings):
                risk = by_entry.get(f"{name}:permissions.allow.{number}")
                if risk and (limit := limiting(rule, permissions)):
                    risk["_limit"] = limit


def hook_name(record):
    return f"{record['event']}: matcher group {record['group']}, hook {record['position']}"


def short_name(record):
    return f"{record['event']} group {record['group']}, hook {record['position']}"


def place(source, files):
    label = (files or {}).get(source)
    return f"`{label}`" if label else f"`<{source}>`"


def deciding_hooks(report, source, files):
    found = []
    for entry_id, facts in report.get("_hooks", {}).items():
        origin = entry_id.partition(":")[0]
        if facts.get("turned_off") or facts.get("managed_hook_block"):
            continue
        if source is not None and not report["_discovered"] and origin != source:
            continue
        for record in facts.get("handlers", ()):
            if (record["event"] in claude.DECISION_EVENTS and not record["background"]
                    and record["if_state"] != "never_runs" and not record.get("http_blocked")
                    and claude.supported(record)):
                found.append((record, f"{hook_name(record)} in {place(origin, files)}", short_name(record)))
    return found


def receives(record, tools):
    if "matcher" in record["invalid"] or tools == "any":
        return True
    if tools == "mcp":
        return record["mcp_match"]
    if isinstance(tools, tuple):
        names = record.get("mcp_names")
        return names is None or tools[1] in names
    return any(tool in record.get("receives", ()) for tool in tools)


def risk_tools(risk):
    notes = risk.get("configured_evidence", ())
    if risk.get("_mcp_grant") or "_github_action" in risk or risk.get("rule") == "approved_mcp_tools":
        return exact_tool(risk) or "mcp"
    tools = [note.removeprefix("tool: ") for note in notes if note.startswith("tool: ")]
    if any(risk.get(key) for key in ("_approved_commands", "_delete_grant", "_install_grant", "_web_command")):
        tools.append("Bash")
    return tools or "any"


def exact_tool(risk):
    return ("mcp", risk["_mcp_tool"]) if risk.get("_mcp_tool") else None


BASH_TITLES = {"Run any code", "Publish code", "Merge code", "Publish and merge code", "Install packages",
               "Send your files out", "Delete files", "Share code", "Install plugins", "Run any command"}
TITLE_TOOLS = {"Edit files": ["Edit", "Write"], "Read your SSH keys": ["Read"], "Read credential files": ["Read"],
               "Fetch web pages": ["WebFetch"]}


def action_decision(risk, title, report):
    if "decision" not in risk:
        return None, None
    if risk.get("_base_decision") == answers.UNKNOWN or risk["decision"] == answers.BLOCKED:
        return risk["decision"], risk.get("_who_check")
    tools = ["Bash"] if title in BASH_TITLES and title != "Run any command" else TITLE_TOOLS.get(title, risk_tools(risk))
    if title == "Run any command":
        tools = "any"
    return settle(risk["_base_decision"], tools, report["_deciding"].get(risk["entry"].partition(":")[0], []))


def settle(base, tools, hooks):
    if base in (None, answers.BLOCKED):
        return base, None
    for record, full, short in hooks:
        if receives(record, tools):
            return answers.UNKNOWN, (full, short)
    return base, None


def base_answer(risk, report):
    rule = risk["rule"]
    notes = risk.get("configured_evidence", ())
    if limit := risk.get("_limit"):
        return answers.BLOCKED if limit == "deny" else answers.YOU
    if "_github_limits" in risk:
        state = risk["_github_limits"]
        if state.startswith("blocked by deny"):
            return answers.BLOCKED
        if state.startswith("ask rule, hook may approve") or "policy uncertain" in state:
            return answers.UNKNOWN
        if state.startswith("asks first"):
            return answers.YOU
        return answers.ALREADY_APPROVED if not state else None
    if rule == "configured_program" and risk["entry"] in report.get("_hooks", {}):
        handlers = report["_hooks"][risk["entry"]].get("handlers", ())
        if any(claude.decision_hook(record) for record in handlers):
            return answers.UNKNOWN
        return answers.ALREADY_APPROVED if any(note.startswith("SessionStart:") for note in notes) else None
    if rule == "auto_mode_peer_messages":
        return answers.AI if risk.get("_classified") else answers.ALREADY_APPROVED
    if rule == "network_access" and "HTTP hook" in notes:
        return answers.ALREADY_APPROVED
    if rule != "commands_without_prompts" and (notes == ["auto"] or report["_implicit_auto"] and (
            risk.get("_mode") == "auto" or rule == "unsandboxed_reads")):
        return answers.AI
    if risk.get("_bypass_enabled") or notes == ["bypassPermissions"] or rule == "accept_edits":
        return answers.ALREADY_APPROVED
    if ".permissions.allow." in "." + risk["entry"].partition(":")[2] or risk.get("_skill_grant"):
        return answers.ALREADY_APPROVED
    return None


PLUGIN_HOOKS = {"event": "PreToolUse", "invalid": ["matcher"], "mcp_match": True, "receives": []}


def unread_plugins(report, source, files):
    gaps = [gap.partition(": ")[0] for gap in report["inspection_gaps"] if gap.endswith(claude.UNREAD_PLUGINS)]
    if source in gaps or report["_discovered"] and gaps:
        return [(PLUGIN_HOOKS, f"enabled plugin hooks for {place(source, files)}", "enabled plugin hooks")]
    return []


def label(report, files=None):
    hooks = {}
    for risk in report["risks"]:
        source = risk["entry"].partition(":")[0]
        if source not in hooks:
            hooks[source] = deciding_hooks(report, source, files) + unread_plugins(report, source, files)
        base = base_answer(risk, report)
        risk["_base_decision"] = base
        decision, check = settle(base, risk_tools(risk), hooks[source])
        if decision == answers.UNKNOWN and check is None and base == answers.UNKNOWN and risk["rule"] == "configured_program":
            record = next(record for record in report["_hooks"][risk["entry"]]["handlers"] if claude.decision_hook(record))
            check = (f"{hook_name(record)} in {place(source, files)}", short_name(record))
        if decision:
            risk["decision"] = decision
        if check:
            risk["_who_check"] = check
    report["_deciding"] = hooks
    if report.get("_edit_tools"):
        report["_edit_decision"] = settle(answers.ALREADY_APPROVED, ["Edit", "Write"],
                                          deciding_hooks(report, None, files) + unread_plugins(report, None, files))


def with_decision(risk):
    if "decision" not in risk or risk["rule"] in ("codex_ai_approval_reviewer", "commands_without_prompts"):
        return ""
    check = risk.get("_who_check")
    return f"*Who decides:* {risk['decision']}" + (f" Check {check[0].rsplit(' in `', 1)[0]}." if check else "")


def screen_reason(decision, reason):
    if not decision:
        return reason
    return f"{reason}. {decision}" if reason else decision


def merge(decisions):
    found = set(filter(None, decisions))
    for decision in (answers.UNKNOWN, answers.ALREADY_APPROVED):
        if decision in found:
            return decision
    return next(iter(found), None) if len(found) == 1 else (answers.UNKNOWN if found else None)


PSQL_RULES = ("Bash(psql *)", "Bash(psql:*)", "Bash(psql*)")


def database_client(report, risk, readers, scopes, resolution, files, unread, skipped):
    source = risk["entry"].partition(":")[0]
    snapshot = None if report["_discovered"] else source
    layers, permissions, blocks = permission_layers(readers, scopes, resolution, snapshot)
    envs = [table(data.get("env")) for _, data in reversed(layers)]
    env = next((values for values in envs if "DATABASE_URL" in values), None)
    if env is None or source not in readers:
        return
    routes = [(key, field, number) for field in ("allow", "ask", "deny") for key, reader in readers.items()
              if any(data is reader.web_settings for data in permissions)
              for number, rule in enumerate(claude.read_list(table(reader.web_settings.get("permissions")).get(field)), 1)
              if rule in PSQL_RULES]
    if not routes:
        return
    address = env["DATABASE_URL"]
    scrub = next((values[claude.ENV_SCRUB] for values in envs if claude.ENV_SCRUB in values), "0")
    inherited = (env is readers[source].web_settings.get("env") and scrub == "0"
                 and isinstance(address, str) and bool(address.strip()))
    uncertain = report["_settings_that_may_not_load"]
    gap = (snapshot is None and (unread or skipped)) or sharing_gaps(
        readers, scopes, snapshot, layers, False, resolution, (), uncertain)
    if (not inherited or gap) and readers[source].web_settings["env"].get(claude.ENV_SCRUB) != "1":
        risk["_opening"] = "Check which value commands receive. Other settings can override this file."
        risk["explanation"] = f"{risk['_title']} {risk['_opening']}"
    if not inherited or source in uncertain:
        return
    key, field, number = routes[0]
    limit = limiting(PSQL_RULES[0], permissions)
    partial = any((match := claude.RULE.fullmatch(block)) and match[1] == "Bash" and match[2]
                  and not fully_covers(block, PSQL_RULES[0]) and (match[2] == "psql" or excluded(match[2], PSQL_RULES[0]))
                  for block in blocks)
    grants = {f"{origin}:permissions.allow.{position}" for origin, kind, position in routes if kind == "allow"}
    matches = [item for item in report["risks"] if item["entry"] in grants and item["rule"] == "saved_approval"]
    if gap or partial:
        for grant in matches:
            grant["_base_decision"] = grant["decision"] = answers.UNKNOWN
    if matches:
        answer, check = action_decision(matches[0], "Run psql", report)
    else:
        base = answers.UNKNOWN if gap or partial or not limit else base_answer({"rule": "saved_approval", "_limit": limit}, report)
        answer, check = settle(base, ["Bash"], report["_deciding"].get(source, ()))
    for grant in matches:
        grant.pop("_unrated", None)
    location = place(key, files)
    note = f" Direct `psql` (rule {number} of `permissions.{field}` in {location}): {answer}"
    if check:
        note += f" Check {check[0]}."
    if answer != answers.BLOCKED:
        condition = "After approval, a" if answer == answers.YOU else "A"
        note += f" {condition} command could pass `DATABASE_URL` to the client. Whether the database accepts changes is unknown."
    if answer == answers.ALREADY_APPROVED:
        change = "Ask your administrator to add" if scopes.get(key) == "managed" else "Add"
        matches[0]["advice"] = (f"{change} `Bash(psql *)` to `permissions.ask` in {location} "
                                "to ask before direct psql commands. Other programs can still use the address.")
    risk["_database_client"] = answer
    risk["explanation"] += note
    risk["_opening"] += note
