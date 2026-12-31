from . import approval_decision as answers, claude
from .claude_report_context import LOCAL_GAPS
from .claude_web import approval_effects, approvals, covers, permission_layers, strings, table

LOCAL_FILE = ".claude/settings.local.json"


def action_titles(rule, evidence):
    from .short_report import claude_actions
    probe = {"rule": "saved_approval", "configured_evidence": evidence}
    approval_effects(probe, rule, [])
    return [(rank, title) for rank, title, _, _ in claude_actions(probe, {}, False)]


def rule_evidence(rule):
    match = claude.RULE.fullmatch(rule)
    if not match or match[1] != "Bash":
        return ["tool: " + (match[1] if match else rule)]
    words = (match[2] or "").removesuffix(":*").split()
    return ["tool: Bash", *(["program: " + words[0]] if words else [])]


def limiting(rule, permissions):
    allowed = claude.mcp_rule(rule)
    for key in ("deny", "ask"):
        for data in permissions:
            for block in strings(table(data.get("permissions")).get(key)):
                if allowed:
                    other = claude.mcp_rule(block)
                    if other and claude.mcp_reach(other, allowed) == "all":
                        return key
                elif covers(block, rule) or bash_overlap(block, rule):
                    return key
    return None


def bash_overlap(block, rule):
    match, other = claude.RULE.fullmatch(rule), claude.RULE.fullmatch(block)
    if not (match and other and match[1] == other[1] == "Bash" and match[2]):
        return False
    return claude.bash_matches(other[2], match[2].removesuffix(":*").removesuffix(" *"))


def limit_allowances(risks, readers, scopes, resolution, discovered):
    by_entry = {risk["entry"]: risk for risk in risks}
    rule_actions = []
    snapshots = {None: None} if discovered else {source: source for source in readers}
    for key, source in snapshots.items():
        _, permissions, _ = permission_layers(readers, scopes, resolution, source)
        limited = set()
        for name, reader in readers.items():
            if source and name != source:
                continue
            for number, rule in approvals(reader.web_settings):
                risk = by_entry.get(f"{name}:permissions.allow.{number}")
                if not risk or not (limit := limiting(rule, permissions)):
                    continue
                risk["_limit"] = limit
                risk["_limited_actions"] = action_titles(rule, risk["configured_evidence"])
                limited.update(title for _, title in risk["_limited_actions"])
        for name, reader in readers.items():
            if source and name != source:
                continue
            rules = table(reader.web_settings.get("permissions"))
            for kind in ("deny", "ask"):
                for number, rule in enumerate(strings(rules.get(kind)), 1):
                    if not isinstance(rule, str) or not rule.startswith("Bash"):
                        continue
                    if kind == "ask" and limiting(rule, [{"permissions": {"deny": [
                            block for data in permissions for block in strings(table(data.get("permissions")).get("deny"))]}}]):
                        continue
                    for rank, title in action_titles(rule, rule_evidence(rule)):
                        if title not in limited:
                            limited.add(title)
                            rule_actions.append((name, kind, number, rank, title))
    return rule_actions


def hook_name(record):
    return f"{record['event']}: matcher group {record['group']}, hook {record['position']}"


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
                found.append((record, f"{hook_name(record)} in {place(origin, files)}", hook_name(record)))
    return found


def receives(record, tools):
    if "matcher" in record["invalid"] or tools == "any":
        return True
    if tools == "mcp":
        return record["mcp_match"]
    return any(tool in record.get("receives", ()) for tool in tools)


def risk_tools(risk):
    notes = risk.get("configured_evidence", ())
    if risk.get("_mcp_grant") or "_github_action" in risk or risk.get("rule") == "approved_mcp_tools":
        return "mcp"
    tools = [note.removeprefix("tool: ") for note in notes if note.startswith("tool: ")]
    return tools or "any"


def settle(base, tools, hooks, unread):
    if base in (None, answers.BLOCKED):
        return base, None
    for record, full, short in hooks:
        if receives(record, tools):
            return answers.UNKNOWN, (full, short)
    if unread:
        return answers.UNKNOWN, (f"`{LOCAL_FILE}`", LOCAL_FILE)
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


def label(report, files=None):
    unread = report["_discovered"] and bool(LOCAL_GAPS.intersection(report["inspection_gaps"]))
    hooks = {}
    for risk in report["risks"]:
        source = risk["entry"].partition(":")[0]
        if source not in hooks:
            hooks[source] = deciding_hooks(report, source, files)
        base = base_answer(risk, report)
        decision, check = settle(base, risk_tools(risk), hooks[source], unread)
        if decision == answers.UNKNOWN and check is None and base == answers.UNKNOWN and risk["rule"] == "configured_program":
            record = next(record for record in report["_hooks"][risk["entry"]]["handlers"] if claude.decision_hook(record))
            check = (f"{hook_name(record)} in {place(source, files)}", hook_name(record))
        if decision:
            risk["decision"] = decision
        if check:
            risk["_decision_check"] = check
    notes = []
    for source, kind, number, rank, title in report.pop("_rule_actions", ()):
        if source not in hooks:
            hooks[source] = deciding_hooks(report, source, files)
        base = answers.BLOCKED if kind == "deny" else answers.YOU
        decision, check = settle(base, ["Bash"], hooks[source], unread)
        text = f"{title} under rule {number} in `permissions.{kind}`: {decision}"
        if check:
            text += f" Check {check[0]}."
        notes.append({"id": f"{source}:permissions.{kind}.{number}:decision", "source": source,
                      "name": "decision", "kind": "setup note", "observations": [text], "decision": decision})
        report.setdefault("_rule_decisions", []).append((rank, title, decision, check))
    report["catalog"].extend(notes)
    if report.get("_edit_tools"):
        report["_edit_decision"] = settle(answers.ALREADY_APPROVED, ["Edit", "Write"], deciding_hooks(report, None, files), unread)


def decision_text(risk):
    check = risk.get("_decision_check")
    return f"{risk['decision']} Check {check[0]}." if check else risk["decision"]


def with_decision(text, risk):
    if "decision" not in risk or risk["decision"] in (text or ""):
        return text
    return f"*Who decides:* {decision_text(risk)}\n\n{text}" if text else f"*Who decides:* {decision_text(risk)}"


def screen_reason(decision, reason):
    if not decision:
        return reason
    return f"{decision} {reason[:1].upper()}{reason[1:]}".rstrip()


def merge(decisions):
    found = set(filter(None, decisions))
    for decision in (answers.UNKNOWN, answers.ALREADY_APPROVED):
        if decision in found:
            return decision
    return next(iter(found), None) if len(found) == 1 else (answers.UNKNOWN if found else None)
