from . import approval_decision, claude, claude_decisions, claude_web, disclosure

TOOLS = {
    "Gmail": {"send_message": "email", "reply": "reply to an existing message",
              "forward": "forward an existing message with new text"},
    "GitHub": {"add_issue_comment": "issue comment", "add_reply_to_pull_request_comment": "PR reply to an existing comment"},
}
POLICY = "Gmail asks by default. Actual policy and account access are unchecked."
AUTHORITY = "GitHub account access is unchecked."


def rules(settings):
    for data in settings:
        permissions = claude_web.table(data.get("permissions"))
        for key in ("deny", "ask", "allow"):
            for text in claude_web.strings(permissions.get(key)):
                if text.startswith("mcp__") or ("*" in text and "(" not in text):
                    yield key, claude.mcp_rule(text), text


def matches(key, parts, text, server, tool):
    if parts:
        return claude.mcp_reach(parts, (server, tool)) == "all"
    if key == "allow" and not text.startswith(f"mcp__{server}__"):
        return False
    if "*" not in text or "(" in text:
        return False
    name = f"mcp__{server}__{tool}"
    first, *middle, last = text.split("*")
    if not name.startswith(first) or not name.endswith(last):
        return False
    start, end = len(first), len(name) - len(last)
    for piece in middle:
        position = name.find(piece, start, end)
        if position < 0:
            return False
        start = position + len(piece)
    return start <= end


def permission(keys, mode, pending, uncertain, hooks, tool):
    if uncertain or mode not in disclosure.ASK_MODES:
        send = disclosure.UNDECIDED
    elif "deny" in keys:
        send = disclosure.BLOCKED
    else:
        send = disclosure.ALLOWED
    decision = disclosure.network_base(send, mode, "allow" in keys, False, pending or "ask" in keys)
    if mode == "dontAsk" and pending and send == disclosure.ALLOWED:
        return disclosure.UNDECIDED, approval_decision.UNKNOWN
    if mode == "dontAsk" and decision == approval_decision.YOU:
        decision, _ = claude_decisions.settle(decision, ("mcp", claude.name_digest(tool)), hooks, mode)
        send = disclosure.BLOCKED if decision == approval_decision.BLOCKED else disclosure.UNDECIDED
    return send, decision


def routes(entries, eligible, coverage, settings, read, mode, uncertain, gaps, hooks):
    servers = {}
    for entry in entries:
        if entry["kind"] == "MCP server":
            name = claude.mcp_tool_name(entry["facts"]["mcp_toggle_name"])
            servers.setdefault(name, []).append(entry)
    configured = list(rules(settings))
    for key, parts, _ in configured:
        if not parts or key == "deny":
            continue
        server, tool = parts
        if not any(tool in tools for tools in TOOLS.values()):
            continue
        group = servers.get(server, [])
        provider = group[0]["facts"].get("message_provider") if len(group) == 1 else None
        if tool not in TOOLS.get(provider, {}):
            gap = f"Check the server identity for {tool} before relying on it to send text."
            if gap not in gaps:
                gaps.append(gap)
    for server, group in servers.items():
        if len(group) != 1:
            continue
        entry, = group
        facts = entry["facts"]
        provider = facts.get("message_provider")
        if not provider or not facts["mcp_named"] or entry.get("state_note") or "__" in server or server.endswith("_"):
            continue
        if provider == "GitHub" and server not in eligible:
            continue
        approval = facts["mcp_approval"]
        pending = "mcp_file" in facts and (not approval or approval[3])
        for tool, label in TOOLS[provider].items():
            keys = {key for key, parts, text in configured if matches(key, parts, text, server, tool)}
            unchecked = any(not parts and key != "allow" and text.startswith(f"mcp__{server}__")
                            and ("*" not in text or "(" in text) for key, parts, text in configured)
            unsure = coverage.duplicate_keys or coverage.reason(server) or uncertain or unchecked
            send, decision = permission(keys, mode, pending, unsure, hooks, f"mcp__{server}__{tool}")
            name = f"{provider} {label} ({server})"
            yield {"agent": "Claude Code", "read": read, "send": send, "decision": decision,
                   "provider": provider, "provider_check": POLICY if provider == "Gmail" else AUTHORITY,
                   "server": server, "tool": tool, "name": name, "rule": f"mcp__{server}__{tool}"}


def notes(items):
    providers = {item.get("provider") for item in items}
    return [note for provider, note in (("Gmail", POLICY), ("GitHub", AUTHORITY)) if provider in providers]


def settle_routes(report, items, files):
    hooks = claude_decisions.deciding_hooks(report, None, files) + claude_decisions.unread_evidence(report, None, files)
    for item in items:
        tool = ("mcp", claude.name_digest(item["rule"]))
        item["decision"], _ = claude_decisions.settle(item["decision"], tool, hooks)
        item["summary"] = f"{item['name']} in Claude Code: {item['decision']}"
    report["selected_file"].extend(items)
    for risk in report["risks"]:
        if risk.get("_message_text"):
            possible = [item for item in items if disclosure.discloses(item)]
            risk["_export_notes"] = [*(item["summary"] for item in possible), *notes(possible)]


def finding(items, entry):
    names = ", ".join(item["name"] for item in items)
    blocks = ", ".join(f"`{item['rule']}`" for item in items)
    return {"rule": disclosure.SELECTED_FILE.id, "entry": entry,
            "title": "Claude Code could send the selected file as text.",
            "explanation": f"File tools or commands can read it. No attachment is needed for {names}.",
            "configured_evidence": ["read allowed", *(item["rule"] for item in items)],
            "_footer": disclosure.NAME, "_message_text": True,
            "incidents": list(disclosure.SELECTED_FILE.incidents),
            "advice": f"To block these tools, add their rules to `permissions.deny`: {blocks}."}


SHORT = {"send_message": "email", "reply": "reply", "forward": "forward",
         "add_issue_comment": "issue comment", "add_reply_to_pull_request_comment": "PR reply"}


def screen(items):
    groups = {}
    for item in items:
        if "provider" in item:
            key = item["provider"], item["server"]
            decisions = groups.setdefault(key, {})
            decisions.setdefault(item["decision"], []).append(SHORT[item["tool"]])
    for (provider, server), decisions in groups.items():
        if len(decisions) == 1:
            (decision, tools), = decisions.items()
            yield f"Claude: {provider} {', '.join(tools)} ({server}): {decision}"
        else:
            choices = " ".join(f"{', '.join(tools)}: {decision}" for decision, tools in decisions.items())
            yield f"Claude: {provider} ({server}) {choices}"
    if any(provider == "Gmail" for provider, _ in groups):
        yield POLICY
    elif groups:
        yield AUTHORITY


def compact(items):
    providers = list(dict.fromkeys(item["provider"] for item in items if "provider" in item))
    if providers:
        yield f"Claude: {', '.join(providers)} text permissions and decisions in --full."
        yield POLICY if "Gmail" in providers else AUTHORITY
