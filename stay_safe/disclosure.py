import re

from . import approval_decision, claude, codex_permissions
from .rules import LIVE_SEARCH_DISCLOSURE_INCIDENT, SELECTED_FILE
from .selected_file import NAME, SKIPPED, WILDCARDS, covers

ALLOWED, BLOCKED, UNDECIDED = "allowed", "blocked", "not decided"
SOURCE = "selected-file"
READ_GAP = "Reading the selected file wasn't decided."
SEND_GAP = "Sending the selected file by command wasn't decided."
NO_WORKSPACE = "Codex: the selected file needs --workspace DIR and wasn't checked."
TITLE = "Your agent could read the selected file and send it out."
CLAUDE_ADVICE = ("To block reads, add `Read(./FILE)` to `permissions.deny`, with FILE the selected file's project path, "
                 "and set `sandbox.enabled` and `sandbox.failIfUnavailable` to `true` and "
                 "`sandbox.allowUnsandboxedCommands` to `false`. To block sending by command, add `Bash` to "
                 "`permissions.deny`.")
CODEX_ADVICE = ("To block reads by commands, select a permission profile that adds `\"FILE\" = \"deny\"` under "
                "`\":workspace_roots\"`, with FILE the selected file's project path. To block sending, turn off "
                "command network access and set `approval_policy = \"never\"`.")
READS = {"Claude Code": "Claude's file tools or commands can read it, and commands", "Codex": "Commands can read it and"}
SENDS = {"network": "can reach the network", "full": "can reach the network with full access",
         "request": "can ask to leave the sandbox"}


def result(agent, read, send, decision, source=None, how=None):
    label = f"{agent} {source}" if source else agent
    step = "command read" if agent == "Codex" else "read"
    line = f"The selected file, {label}: {step} {read}. Command send: {decision}"
    return {"agent": agent, **({"source": source} if source else {}), "read": read, "send": send,
            "decision": decision, "summary": line, **({"_how": how} if how else {})}


def screen(item):
    agent = "Claude" if item["agent"] == "Claude Code" else "Codex"
    if source := item.get("source"):
        agent += f" ({source})"
    decision = item["decision"]
    if item["read"] == ALLOWED:
        read = f"{agent} can read the selected file"
        if decision == approval_decision.ALREADY_APPROVED:
            return read + " and send it by command without asking you."
        if decision == approval_decision.BLOCKED:
            return read + " but can't send it by command."
    elif item["read"] == BLOCKED:
        read = f"{agent} can't read the selected file"
    else:
        read = f"We couldn't tell if {agent} can read the selected file"
    send = {
        approval_decision.ALREADY_APPROVED: "Sending by command is already approved.",
        approval_decision.BLOCKED: "Sending by command is blocked.",
        approval_decision.YOU: "You decide if a command can send it.",
        approval_decision.AI: "Another AI decides if a command can send it.",
        approval_decision.UNKNOWN: "We couldn't tell who decides about sending it by command.",
    }
    return f"{read}. {send[decision]}"


def entry_id(snapshot=None):
    return f"{SOURCE}:{snapshot}" if snapshot else SOURCE


def finding(item, entry):
    agent = item["agent"]
    explanation = f"{READS[agent]} {SENDS[item['_how']]}. Command send: {item['decision']}"
    return {"rule": SELECTED_FILE.id, "entry": entry, "title": TITLE, "explanation": explanation,
            "configured_evidence": [f"read {item['read']}", f"send {item['send']}"], "_footer": NAME,
            "incidents": list(SELECTED_FILE.incidents),
            "advice": CLAUDE_ADVICE if agent == "Claude Code" else CODEX_ADVICE}


def live_search(item, risk):
    item["outside_input"] = "Live search results, if available, could influence sending this file."
    risk["explanation"] += " " + item["outside_input"]
    risk["configured_evidence"].append('web_search = "live"')
    risk["incidents"] = [LIVE_SEARCH_DISCLOSURE_INCIDENT]
    risk["advice"] += ' To remove this input, set `web_search = "disabled"`.'


def combine(*steps):
    if BLOCKED in steps and all(step == BLOCKED for step in steps):
        return BLOCKED
    return ALLOWED if ALLOWED in steps else UNDECIDED


def strings(value):
    return value if isinstance(value, list) else None


def table(value):
    return value if isinstance(value, dict) else {}




def read_rules(layers, key, tool, base, target, home, placed):
    covered = unsure = False
    for scope, data in layers:
        for position, rule in enumerate(strings(table(data.get("permissions")).get(key)) or [], 1):
            if not isinstance(rule, str) or not re.match(rf"\s*{tool}(?:\s|\(|$)", rule):
                continue
            match = claude.RULE.fullmatch(rule.strip())
            hit = covers(match[2], kind="rule", base=base(scope), target=target, home=home) if (
                match and match[1] == tool) else None
            if hit is not None:
                placed.append((data, key, position))
            covered |= hit is True
            unsure |= hit is None
    return covered, unsure


def whole_bash_denied(layers, key="deny"):
    return any(isinstance(rule, str) and rule.strip() in ("Bash", "Bash(*)")
               for _, data in layers for rule in strings(table(data.get("permissions")).get(key)) or [])


def sandbox_switches(layers):
    switches = {}
    for scope, data in layers:
        sandbox = table(data.get("sandbox"))
        for key in ("enabled", "failIfUnavailable", "allowUnsandboxedCommands"):
            if key in sandbox:
                switches[key] = sandbox[key]
    return switches


def command_reads(layers, base, target, home, denied_by_rule, unsure_rule):
    switches = sandbox_switches(layers)
    if any(type(value) is not bool for value in switches.values()):
        return UNDECIDED
    if switches.get("enabled") is not True or switches.get("allowUnsandboxedCommands") is not False:
        return ALLOWED
    covered, pattern_unsure, reopened, other = denied_by_rule, unsure_rule, False, False
    for scope, data in layers:
        sandbox = table(data.get("sandbox"))
        filesystem = table(sandbox.get("filesystem"))
        other |= bool(strings(sandbox.get("excludedCommands")))
        disabled = filesystem.get("disabled", False)
        if disabled is True:
            return ALLOWED
        other |= disabled is not False
        for key in ("denyRead", "allowRead"):
            other |= key in filesystem and strings(filesystem[key]) is None
            for item in strings(filesystem.get(key)) or []:
                hit = covers(item, kind="sandbox", base=base(scope), target=target, home=home)
                if key == "denyRead":
                    covered |= hit is True
                    pattern_unsure |= hit is None
                elif hit is not False:
                    reopened = reopened or hit
    if not covered:
        return UNDECIDED if pattern_unsure else ALLOWED
    if reopened is True:
        return ALLOWED
    if reopened is None or other or switches.get("failIfUnavailable") is not True:
        return UNDECIDED
    return BLOCKED


def network_closed(layers):
    for scope, data in layers:
        network = table(table(data.get("sandbox")).get("network"))
        if network.get("strictAllowlist") is True or (scope == "managed" and network.get("allowManagedDomainsOnly") is True):
            return UNDECIDED
        if "*" in (strings(network.get("deniedDomains")) or []):
            return UNDECIDED
    return None


def claude_mode(layers, implicit_auto, uncertain):
    mode, disabled = None, False
    for scope, data in layers:
        permissions = table(data.get("permissions"))
        if "defaultMode" in permissions:
            value = permissions["defaultMode"]
            if not (scope == "project" and value in ("auto", "bypassPermissions")):
                mode = value
        disabled |= permissions.get("disableBypassPermissionsMode") == "disable"
    if mode == "bypassPermissions" and disabled:
        return None
    if mode is None:
        return None if uncertain else "auto" if implicit_auto else "default"
    return mode


OTHER_PROJECT_MODES = ("default", "manual", "acceptEdits", "bypassPermissions", "auto")
ASK_MODES = (*OTHER_PROJECT_MODES, "dontAsk")


def mode_decision(mode, decision):
    if mode == "dontAsk" and decision == approval_decision.YOU:
        return approval_decision.BLOCKED
    return decision


def network_base(send, mode, network_approved, unknown, asked=None):
    if send == BLOCKED:
        return approval_decision.BLOCKED
    if send == UNDECIDED or unknown or asked == "sandbox":
        return approval_decision.UNKNOWN
    if asked:
        return approval_decision.YOU
    if mode == "bypassPermissions" or network_approved:
        return approval_decision.ALREADY_APPROVED
    return approval_decision.AI if mode == "auto" else approval_decision.YOU


def settle_claude(report, files):
    from .claude_decisions import deciding_hooks, settle, unread_evidence
    hooks = deciding_hooks(report, None, files) + unread_evidence(report, None, files)
    for index, item in enumerate(report.get("selected_file", ())):
        base = item["decision"]
        if item.pop("_approved", False) and report.get("_classified"):
            base = approval_decision.AI
        decision, _ = settle(base, ["Bash"], hooks)
        if decision == item["decision"]:
            continue
        report["selected_file"][index] = result(item["agent"], item["read"], item["send"], decision)
        for risk in report["risks"]:
            if risk["rule"] == SELECTED_FILE.id:
                risk["explanation"] = risk["explanation"].replace(f"Command send: {item['decision']}",
                                                                  f"Command send: {decision}")


def bases(cwd, user_base):
    known = {"project": cwd, "local": cwd, "user": user_base}
    return known.get


def placed_read_rules(layers, locked, target, cwd, user_base, home):
    placed = []
    if target is not None:
        rule_layers = [(scope, data) for scope, data in layers if not locked or scope == "managed"]
        read_rules(rule_layers, "deny", "Read", bases(cwd, user_base), target, home, placed)
    return placed


def claude_result(layers, locked, target, cwd, user_base, home, *, unread, mode, hooks, network_approved, placed):
    from .claude_decisions import settle
    if target is None:
        return result("Claude Code", UNDECIDED, UNDECIDED, approval_decision.UNKNOWN, how="network")
    if mode not in ASK_MODES:
        return result("Claude Code", UNDECIDED, UNDECIDED, approval_decision.UNKNOWN, how="network")
    rule_layers = [(scope, data) for scope, data in layers if not locked or scope == "managed"]
    base = bases(cwd, user_base)
    tool_closed, tool_unsure = read_rules(rule_layers, "deny", "Read", base, target, home, placed)
    bash_denied = whole_bash_denied(rule_layers)
    tool = BLOCKED if tool_closed else UNDECIDED if tool_unsure else ALLOWED
    commands = BLOCKED if bash_denied else command_reads(layers, base, target, home, tool_closed, tool_unsure)
    read = combine(tool, commands)
    sandbox_on = sandbox_switches(layers).get("enabled") is True
    send = BLOCKED if bash_denied else (network_closed(layers) if sandbox_on else None) or ALLOWED
    if unread:
        read = UNDECIDED
    asked = ("sandbox" if sandbox_on else "ask") if whole_bash_denied(rule_layers, "ask") else None
    decision = network_base(send, mode, network_approved, unread, asked)
    if mode == "dontAsk" and send == ALLOWED:
        if decision == approval_decision.YOU:
            decision = settle(decision, ["Bash"], hooks, mode)[0] if asked else approval_decision.UNKNOWN
        if decision == approval_decision.BLOCKED:
            send = BLOCKED
        elif decision == approval_decision.UNKNOWN:
            send = UNDECIDED
    item = result("Claude Code", read, send, decision, how="network")
    if decision == approval_decision.ALREADY_APPROVED and mode != "bypassPermissions":
        item["_approved"] = True
    return item




def profile_read(filesystem, target, workspace, home):
    if not isinstance(filesystem, dict):
        return UNDECIDED
    file = "/".join(target)
    exact = {f"{root}/{file}" for root in codex_permissions.WORKSPACE_ROOTS}
    blocked = unsure = False
    for path, access in codex_permissions.filesystem_entries(filesystem):
        if not isinstance(access, str) or access not in codex_permissions.ACCESS_PRIORITY:
            return UNDECIDED
        if access not in ("deny", "none") or not isinstance(path, str):
            continue
        if path in exact:
            blocked = True
            continue
        if WILDCARDS.intersection(path):
            unsure = True
            continue
        root = next((root for root in codex_permissions.WORKSPACE_ROOTS if path == root or path.startswith(root + "/")), None)
        if root is not None:
            sub = path[len(root) + 1:]
            unsure |= not sub or file.startswith(sub + "/") or sub.casefold() == file.casefold()
        elif path.startswith("~/") or path == "~":
            folder = (home / path[2:]) if home is not None and path != "~" else home
            unsure |= folder is None or workspace is None or folder == workspace or folder in workspace.parents
        elif path.startswith(("/", "\\")) or re.match(r"[A-Za-z]:", path):
            unsure |= workspace is None or str(workspace / file).startswith(path.rstrip("/\\"))
        elif path.startswith(":"):
            unsure |= path.split("/", 1)[0] not in (":tmpdir", ":minimal")
        else:
            unsure = True
    return BLOCKED if blocked else UNDECIDED if unsure else ALLOWED


def codex_state(data, target, workspace, home):
    from .codex import full_access_profile, SANDBOXES
    profile = "default_permissions" in data
    mode = data.get("sandbox_mode")
    if full_access_profile(data) or (not profile and mode == "danger-full-access"):
        return ALLOWED, "full"
    if (profile and "sandbox_mode" in data) or "profile" in data:
        return UNDECIDED, UNDECIDED
    if profile:
        resolved = codex_permissions.selected_profile(data)
        if resolved is None:
            return UNDECIDED, UNDECIDED
        permissions, _ = resolved
        read = profile_read(permissions.get("filesystem", {}), target, workspace, home)
        enabled = table(permissions.get("network")).get("enabled", False)
        if enabled is True:
            network = "proxy" if codex_permissions.proxy_on(data) else "on"
        else:
            network = "off" if enabled is False else UNDECIDED
        return read, network
    if not (isinstance(mode, str) and mode in SANDBOXES):
        return UNDECIDED, UNDECIDED
    workspace_table = data.get("sandbox_workspace_write", {})
    access = workspace_table.get("network_access", False) if isinstance(workspace_table, dict) else None
    if mode == "read-only":
        return ALLOWED, "off"
    return ALLOWED, "on" if access is True else "off" if access is False else UNDECIDED


def codex_result(read, network, policy, reviewer, full_decision, source, *, read_unsure=False):
    from .report import request_decision
    if read_unsure:
        read = UNDECIDED
    how = {"on": "network", "full": "full", "off": "request"}.get(network)
    if network == "on":
        send, decision = ALLOWED, approval_decision.ALREADY_APPROVED
    elif network == "full":
        send, decision = ALLOWED, full_decision
    elif network == "off" and policy == "never":
        send, decision = BLOCKED, approval_decision.BLOCKED
    elif network == "off" and policy in ("on-request", "untrusted", "on-failure") and reviewer is not None:
        send, decision = ALLOWED, request_decision(reviewer)
    else:
        send, decision = UNDECIDED, approval_decision.UNKNOWN
    return result("Codex", read, send, decision, source, how)


def gaps(item, prefix=""):
    return [prefix + text for step, text in (("read", READ_GAP), ("send", SEND_GAP)) if item[step] == UNDECIDED]


def discloses(item):
    return item["read"] == ALLOWED and item["send"] == ALLOWED


__all__ = ["NAME"]


def skip(report):
    report["risks"] = [risk for risk in report["risks"] if risk["rule"] != SELECTED_FILE.id]
    gaps = report["inspection_gaps"]
    if not report["selected_file"]:
        report["selected_file"].append(result(report["harness"], UNDECIDED, UNDECIDED, approval_decision.UNKNOWN))
    for index, item in enumerate(report["selected_file"]):
        source = item.get("source")
        prefix = f"{source}: " if source else ""
        if prefix + READ_GAP in gaps:
            gaps.remove(prefix + READ_GAP)
        if "provider" in item:
            item["read"] = UNDECIDED
        else:
            report["selected_file"][index] = result(item["agent"], UNDECIDED, item["send"], item["decision"], source)
    if SKIPPED not in gaps:
        gaps.append(SKIPPED)
    report["file_inspection"] = "incomplete"
