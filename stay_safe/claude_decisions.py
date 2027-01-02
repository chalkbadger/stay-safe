from .claims.secrets import ENV_SCRUB, reaches_programs
from . import approval_decision as answers, claude, claude_asks, disclosure
from .claude_report_context import LOCAL_GAPS
from .claude_report_permissions import classifies_all_shell
from .claude_web import PSQL_RULES, approvals, excluded, permission_layers, sharing_gaps, table


def limiting(rule, permissions, *, checked=None):
    for key in ("deny", "ask"):
        for data in permissions:
            rules = claude.read_list(table(data.get("permissions")).get(key))
            for position, block in enumerate(rules, 1):
                if isinstance(block, str) and covers(block, rule):
                    if checked is not None and id(data) in checked and claude.code_approval(block) == claude.PROJECT_PYTHON:
                        checked[id(data)].add((key, position))
                    return key
    return None


def trailing(spec):
    return spec[:-2] + " *" if spec.endswith(":*") else spec


def covers(block, rule):
    if block == rule:
        return True
    allowed, other = claude.mcp_rule(rule), claude.mcp_rule(block)
    if allowed and other:
        return other[1] is None and other[0] == allowed[0]
    match, other = claude.RULE.fullmatch(rule), claude.RULE.fullmatch(block)
    if not (match and other and match[1] == other[1]):
        return False
    denied, approved = other[2], match[2]
    if denied in (None, "*"):
        return True
    denied = trailing(denied)
    if approved is None or not denied.endswith("*") or "*" in denied[:-1]:
        return False
    return trailing(approved).startswith(denied[:-1])


def project_python_limits(readers, scopes, resolution, discovered, may_not_load):
    limits = {}
    if resolution and resolution.lock_source(claude.MANAGED_PERMISSION_RULES):
        return limits
    checked = {id(reader.web_settings): reader.checked_rules for reader in readers.values()}
    permissions = None
    for source, reader in readers.items():
        if source in may_not_load:
            continue
        if not discovered:
            permissions = None
        for number, rule in approvals(reader.web_settings):
            if rule.startswith("Bash(/") or claude.code_approval(rule) != claude.PROJECT_PYTHON:
                continue
            if permissions is None:
                _, permissions, _ = permission_layers(readers, scopes, resolution, None if discovered else source, may_not_load)
            limits[f"{source}:permissions.allow.{number}"] = limiting(rule, permissions, checked=checked)
    return limits


def limit_allowances(risks, readers, scopes, resolution, discovered, may_not_load, unread, hosted, release, python_limits):
    by_entry = {risk["entry"]: risk for risk in risks}
    for source in [None] if discovered else list(readers):
        layers, permissions, blocks = permission_layers(readers, scopes, resolution, source, may_not_load)
        mode = disclosure.claude_mode(layers, False, False)
        unchecked = any(not reader.hooks_checked for name, reader in readers.items() if not source or name == source)
        uncertain_bash = any((match := claude.RULE.fullmatch(block)) and match[1] == "Bash"
                             and claude.uncertain_bash_pattern(match[2]) for block in blocks)
        sandbox_ask = claude_asks.sandbox_auto(layers, release) and disclosure.whole_bash_denied(layers, "ask")
        for name, reader in readers.items():
            if source and name != source:
                continue
            for number, rule in approvals(reader.web_settings):
                risk = by_entry.get(f"{name}:permissions.allow.{number}")
                if not risk:
                    continue
                limit = python_limits[risk["entry"]] if risk["entry"] in python_limits else limiting(rule, permissions)
                if limit:
                    risk["_limit"] = limit
                if mode == "dontAsk":
                    risk["_permission_mode"] = mode
                    bash_gap = rule.startswith("Bash") and (uncertain_bash or limit == "ask" and sandbox_ask)
                    if (hosted or name in may_not_load or resolution and resolution.uncertain
                            or limit != "deny" and (unchecked or discovered and unread or bash_gap)):
                        risk["_mode_gap"] = True


def hook_name(record):
    return f"{record['event']}: matcher group {record['group']}, hook {record['position']}"


def short_name(record):
    return f"{record['event']} group {record['group']}, hook {record['position']}"


def place(source, files):
    label = (files or {}).get(source)
    return f"`{label}`" if label else f"`<{source}>`"


def deciding_hooks(report, source, files):
    found = []
    managed = report.get("_managed_hooks", {})
    for entry_id, facts in {**report.get("_hooks", {}), **managed}.items():
        origin = entry_id.partition(":")[0]
        if facts.get("turned_off") or facts.get("managed_hook_block"):
            continue
        if source is not None and not report["_discovered"] and origin != source and entry_id not in managed:
            continue
        for record in facts.get("handlers", ()):
            if (record["event"] in claude.DECISION_EVENTS and not record["background"]
                    and record["if_state"] != "never_runs" and not record.get("http_blocked")
                    and claude.supported(record)):
                where = f"managed `{origin}`" if entry_id in managed else place(origin, files)
                found.append((record, f"{hook_name(record)} in {where}", short_name(record)))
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
    commands = risk.get("_approved_commands", {})
    if "PowerShell" in commands:
        tools.append("PowerShell")
    if commands.keys() - {"PowerShell"} or any(risk.get(key) for key in ("_delete_grant", "_install_grant", "_web_command")):
        tools.append("Bash")
    return tools or "any"


def exact_tool(risk):
    return ("mcp", risk["_mcp_tool"]) if risk.get("_mcp_tool") else None


BASH_TITLES = {"Run any code", "Publish code", "Merge code", "Publish and merge code", "Install packages",
               "Send your files out", "Read your GitHub login", "Delete files", "Share code", "Install plugins", "Run any command"}
TITLE_TOOLS = {"Edit files": ["Edit", "Write"], "Read your SSH keys": ["Read"], "Read credential files": ["Read"],
               "Fetch web pages": ["WebFetch"]}


def action_decision(risk, title, report):
    if "decision" not in risk:
        return None, None
    if risk.get("_base_decision") == answers.UNKNOWN or risk["decision"] == answers.BLOCKED:
        return risk["decision"], risk.get("_who_check")
    tools = ["Bash"] if title in BASH_TITLES and title != "Run any command" else TITLE_TOOLS.get(title, risk_tools(risk))
    if title == "Run any code" and "PowerShell" in risk.get("_approved_commands", {}):
        tools = risk_tools(risk)
    if title == "Run any command":
        tools = "any"
    return settle(risk["_base_decision"], tools, report["_deciding"].get(risk["entry"].partition(":")[0], []))


def settle(base, tools, hooks, mode=None):
    if base in (None, answers.BLOCKED):
        return base, None
    for record, full, short in hooks:
        if receives(record, tools):
            return answers.UNKNOWN, (full, short)
    return disclosure.mode_decision(mode, base), None


def base_answer(risk, report):
    rule = risk["rule"]
    notes = risk.get("configured_evidence", ())
    state = risk.get("_github_limits", "")
    if answers.UNKNOWN in state:
        return answers.UNKNOWN
    if limit := risk.get("_limit"):
        return answers.BLOCKED if limit == "deny" else answers.YOU
    if "_github_limits" in risk:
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
        tools = risk_tools(risk)
        if risk["entry"].partition(":")[0] in report["_classified"] and isinstance(tools, list) and (
                "Bash" in tools or "PowerShell" in tools):
            return answers.AI
        return answers.ALREADY_APPROVED
    return None


UNREAD = {"event": "PreToolUse", "invalid": ["matcher"], "mcp_match": True, "receives": []}
UNREAD_GAPS = ((claude.UNREAD_PLUGINS, "enabled plugin hooks"), ("hooks stay unchecked", "enabled plugin hooks"),
               *((gap, ".claude/settings.local.json") for gap in LOCAL_GAPS))


def unread_evidence(report, source, files):
    from .claude_report import managed_settings_label
    labels = [label for gap in report["inspection_gaps"] for text, label in UNREAD_GAPS
              if text in gap
              and (report["_discovered"] or gap.partition(": ")[0] in (source, gap))]
    labels += [f"managed settings ({entry['source']})" for entry in report["sources"]
               if entry["status"] == "skipped" and managed_settings_label(entry["source"])]
    labels += [f"`{(files or {}).get(name, name)}`" for name in report["_settings_that_may_not_load"]
               if report["_discovered"] or name == source]
    return [(UNREAD, f"{label} (may not load)" if label.startswith("`") else f"{label} (not read)", label)
            for label in dict.fromkeys(labels)]


def classified_sources(report):
    entries = {entry["id"]: entry for entry in report["catalog"]}
    scopes = report.get("_source_scopes", {})
    if report["_discovered"]:
        sources = list(scopes) or sorted({entry_id.partition(":")[0] for entry_id in entries})
        on = bool(report["_auto_sources"]) and classifies_all_shell(sources, entries, scopes)
        return {risk["entry"].partition(":")[0] for risk in report["risks"]} if on else set()
    return {source for source in report["_auto_sources"] if classifies_all_shell((source,), entries, {})}


def label(report, files=None):
    report["_classified"] = sorted(classified_sources(report))
    hooks = {}
    for risk in report["risks"]:
        source = risk["entry"].partition(":")[0]
        if source not in hooks:
            hooks[source] = deciding_hooks(report, source, files) + unread_evidence(report, source, files)
        if (risk["rule"] == "saved_approval" and "tool: PowerShell" in risk["configured_evidence"]
                and claude.credential_note(risk["configured_evidence"])):
            continue
        base = answers.UNKNOWN if risk.get("_mode_gap") else base_answer(risk, report)
        risk["_base_decision"] = base
        decision, check = settle(base, risk_tools(risk), hooks[source], risk.get("_permission_mode"))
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
                                          deciding_hooks(report, None, files) + unread_evidence(report, None, files))


def local_answer(report, risk):
    check = risk.get("_who_check")
    if not check or check[0] != ".claude/settings.local.json (not read)" or risk.get("_base_decision") == answers.UNKNOWN:
        return False
    source = risk["entry"].partition(":")[0]
    if not report.get("_local_copy_advice") or report.get("_private_requested"):
        return False
    tools = risk_tools(risk)
    return all(full == check[0] for record, full, _ in report["_deciding"][source] if receives(record, tools))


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


def unread_plugins(report, source, files):
    return unread_evidence(report, source, files)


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
    scrub = next((values[ENV_SCRUB] for values in envs if ENV_SCRUB in values), "0")
    inherited = (env is readers[source].web_settings.get("env") and reaches_programs("DATABASE_URL", scrub == "1")
                 and isinstance(address, str) and bool(address.strip()))
    uncertain = report["_settings_that_may_not_load"]
    gap = (snapshot is None and (unread or skipped)) or sharing_gaps(
        readers, scopes, snapshot, layers, False, resolution, (), uncertain)
    if not inherited and readers[source].web_settings["env"].get(ENV_SCRUB) != "1":
        risk["_opening"] = "Check which value commands receive. Other settings can override this file."
        risk["explanation"] = f"{risk['_title']} {risk['_opening']}"
    if not inherited or source in uncertain:
        return
    key, field, number = routes[0]
    limit = limiting(PSQL_RULES[0], permissions)
    partial = any((match := claude.RULE.fullmatch(block)) and match[1] == "Bash" and match[2]
                  and not covers(block, PSQL_RULES[0]) and (match[2] == "psql" or excluded(match[2], PSQL_RULES[0]))
                  for block in blocks)
    grants = {f"{origin}:permissions.allow.{position}" for origin, kind, position in routes if kind == "allow"}
    matches = [item for item in report["risks"] if item["entry"] in grants and item["rule"] == "saved_approval"]
    mode = disclosure.claude_mode(layers, report["_implicit_auto"], False)
    unsupported = mode not in disclosure.ASK_MODES or mode == "dontAsk" and report["_hosted"]
    if gap or partial or unsupported:
        for grant in matches:
            grant["_base_decision"] = grant["decision"] = answers.UNKNOWN
    if unsupported:
        answer, check = answers.UNKNOWN, ("the permission mode", "the permission mode")
    elif matches and not limit:
        answer, check = action_decision(matches[0], "Run psql", report)
    else:
        base = answers.UNKNOWN if gap or partial or not limit else base_answer({"rule": "saved_approval", "_limit": limit}, report)
        answer, check = settle(base, ["Bash"], report["_deciding"].get(source, ()), mode)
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
        effect = "block" if mode == "dontAsk" else "ask before"
        matches[0]["advice"] = (f"{change} `Bash(psql *)` to `permissions.ask` in {location} "
                                f"to {effect} direct psql commands. Other programs can still use the address.")
    risk["_database_client"] = answer
    risk["explanation"] += note
    risk["_opening"] += note
