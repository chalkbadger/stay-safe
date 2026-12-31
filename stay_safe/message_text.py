from . import claude, claude_web, disclosure

TOOLS = {
    "Gmail": {"send_message": "email", "reply": "reply to an existing message",
              "forward": "forward an existing message with new text"},
    "GitHub": {"add_issue_comment": "issue comment", "add_reply_to_pull_request_comment": "PR reply to an existing comment"},
}
POLICY = "Gmail asks by default. Its actual policy and account access are unchecked."
AUTHORITY = "GitHub account access is unchecked."


def rules(settings):
    for data in settings:
        permissions = claude_web.table(data.get("permissions"))
        for key in ("deny", "ask", "allow"):
            for text in claude_web.strings(permissions.get(key)):
                rule = text
                if rule.startswith("mcp__"):
                    yield key, claude.mcp_rule(rule), rule


def routes(entries, eligible, coverage, settings, read, uncertain, hook, gaps):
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
            keys = {key for key, parts, _ in configured if parts and claude.mcp_reach(parts, (server, tool))}
            if not keys:
                continue
            unchecked = any(not parts and key != "allow" and text.startswith((f"mcp__{server}__", "mcp__*"))
                            for key, parts, text in configured)
            if coverage.duplicate_keys or coverage.reason(server) or uncertain:
                send = disclosure.UNDECIDED
            elif "deny" in keys:
                send = disclosure.BLOCKED
            elif unchecked:
                send = disclosure.UNDECIDED
            else:
                send = disclosure.ALLOWED
            ask = "ask" in keys or pending
            decision = disclosure.stand_in_network_decision(send, "default", not ask, hook)
            name = f"{provider} {label} ({server})"
            summary = f"{name} in Claude Code: {decision}"
            yield {"agent": "Claude Code", "read": read, "send": send, "decision": decision, "summary": summary,
                   "provider": provider, "provider_check": POLICY if provider == "Gmail" else AUTHORITY,
                   "server": server, "tool": tool, "name": name, "rule": f"mcp__{server}__{tool}"}


def notes(items):
    providers = {item.get("provider") for item in items}
    return [note for provider, note in (("Gmail", POLICY), ("GitHub", AUTHORITY)) if provider in providers]


def finding(items, entry):
    names = ", ".join(item["name"] for item in items)
    blocks = ", ".join(f"`{item['rule']}`" for item in items)
    return {"rule": disclosure.SELECTED_FILE.id, "entry": entry,
            "title": "Claude Code could send the selected file as text.",
            "explanation": f"File tools or commands can read it. No attachment is needed for {names}.",
            "configured_evidence": ["read allowed", *(item["rule"] for item in items)],
            "_export_notes": [*(item["summary"] for item in items), *notes(items)],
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
        yield "Gmail asks by default. Actual policy and all account access are unchecked."
    elif groups:
        yield AUTHORITY
