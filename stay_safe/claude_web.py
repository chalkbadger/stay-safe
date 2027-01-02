import re

from . import approval_decision, claude, disclosure
from .claims import saved_approvals, skills
from .claims.saved_approvals import FILE_GRANT
from .claude_report_connections import granting_hook
from .claude_report_context import series
from .claude_report_finding_text import READS, SCOPED_DENY, WHY, blocked_allowance, blocked_elsewhere
from .project_launches import RESTORED_SCRIPT_ALLOWANCE, SCRIPT_ALLOWANCE
from .rules import SKILL_INCIDENT, cite, evaluate


TITLE = "A web page could get Claude to share your project files."
GITHUB_TITLE = "Text on GitHub could get Claude to share your project files."
FETCH_TITLE = "A web page could get Claude to share project information in a request."
SHELL = {"Bash": "*", "Bash(*)": "*", **{
    f"Bash({prefix}{end})": prefix for prefix in ("curl", "wget", "gh", "gh api") for end in (":*", " *")
}}
FETCH = ("WebFetch", "WebFetch(domain:*)")


def table(value):
    return value if isinstance(value, dict) else {}


def strings(value):
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def approvals(data):
    allow = table(data.get("permissions")).get("allow")
    if isinstance(allow, list):
        for position, rule in enumerate(allow, 1):
            if isinstance(rule, str):
                yield position, rule


def web_command(rule):
    if rule in SHELL:
        return SHELL[rule]
    match = claude.RULE.fullmatch(rule)
    if match and match[1] == "Bash" and (spec := match[2]) and spec.endswith("*"):
        for command in ("curl", "wget", "gh api"):
            if spec == command + "*" or spec.startswith(command + " "):
                return command
    return None


def prefix(pattern):
    return pattern.removesuffix(":*").removesuffix("*").rstrip()


def covers(block, rule):
    if rule in FETCH:
        return block in FETCH
    other = claude.RULE.fullmatch(block)
    if not other or other[1] != "Bash":
        return False
    return block == rule or bool(claude.covered_commands(other[2], [prefix(rule[5:-1]) or "*"]))


def excluded(pattern, rule):
    if pattern.startswith("* ") or rule in ("Bash", "Bash(*)"):
        return bool(pattern)
    spec = rule[5:-1]
    if "*" not in pattern:
        return pattern.startswith(prefix(spec) + " ")
    return bool(claude.covered_commands(pattern, [prefix(spec)]) or
                claude.covered_commands(spec, [prefix(pattern)]))


def domains(data, kind):
    prefix = "WebFetch(domain:"
    for rule in strings(table(data.get("permissions")).get(kind)):
        if rule.startswith(prefix) and rule.endswith(")"):
            yield rule[len(prefix):-1].lower()


def new_host_check(layers):
    mode = None
    disabled = False
    for scope, data in layers:
        permissions = table(data.get("permissions"))
        if "defaultMode" in permissions:
            mode = permissions["defaultMode"]
            if scope == "project" and mode in ("auto", "bypassPermissions"):
                mode = None
        disabled |= permissions.get("disableBypassPermissionsMode") == "disable"
    if mode in ("default", "manual", "acceptEdits", "dontAsk"):
        return None
    if mode == "plan":
        return None if disabled else "In plan mode new hosts need approval unless bypass is available."
    if mode == "auto":
        return "In auto mode the classifier can approve new hosts."
    if mode == "bypassPermissions" and not disabled:
        return "In bypassPermissions mode new hosts need no prompt."
    return "Your session mode decides whether new hosts need approval."


def github_allowed(hosts):
    return any(host.partition(":")[0].rstrip(".") in ("github.com", "api.github.com", "*.github.com") for host in hosts)


def shell_openings(layers, hosted, shell):
    sandboxes = [(scope, table(data.get("sandbox")), data) for scope, data in layers]
    managed = {key: value for scope, sandbox, _ in sandboxes if scope == "managed" for key, value in sandbox.items()}
    networks = [(scope, table(sandbox.get("network")), data) for scope, sandbox, data in sandboxes]
    locked = any(network.get("allowManagedDomainsOnly") is True for scope, network, _ in networks if scope == "managed")
    strict = any(network.get("strictAllowlist") is True for scope, network, _ in networks if scope != "project")
    required = managed.get("enabled") is True and (locked or managed.get("allowUnsandboxedCommands") is False)
    switches, exceptions = {}, []
    for scope, sandbox, _ in sandboxes:
        if scope == "project" and required:
            continue
        for key in ("enabled", "failIfUnavailable", "allowUnsandboxedCommands"):
            if key in sandbox:
                if scope == "project" and key == "allowUnsandboxedCommands" and switches.get(key) is False:
                    continue
                switches[key] = sandbox[key]
        exceptions.extend(strings(sandbox.get("excludedCommands")))
    enabled = switches.get("enabled") is True
    if hosted or not enabled:
        return set(shell), "", enabled
    if switches.get("failIfUnavailable") is not True or switches.get("allowUnsandboxedCommands") is not False:
        return set(shell), "Network prompts may still apply inside the sandbox.", enabled
    allowed, denied = set(), set()
    for scope, network, data in networks:
        denied.update(host.lower() for host in strings(network.get("deniedDomains")))
        denied.update(domains(data, "deny"))
        if (scope != "managed" and locked) or (scope == "project" and (strict or required)):
            continue
        if any(network.get(key) for key in ("httpProxyPort", "socksProxyPort")):
            return set(shell), "The proxy decides which sites are reachable.", enabled
        allowed.update(host.lower() for host in strings(network.get("allowedDomains")))
        allowed.update(domains(data, "allow"))
    outside = {rule for rule in shell if any(excluded(item, rule) for item in exceptions)}
    if "*" in denied:
        return outside, "", enabled
    hosts = allowed - denied
    if "*" in hosts:
        return set(shell), "", enabled
    if not (strict or locked) and (condition := new_host_check(layers)):
        return set(shell), condition, enabled
    if github_allowed(hosts):
        outside.update(rule for rule, prefix in shell.items() if prefix in ("gh", "gh api", "*"))
    return outside, "", enabled


SHARE = saved_approvals.WORK_TOGETHER.what_we_claim
HURT = saved_approvals.HIJACK_HURTS_YOU
SHORT = "Outside text could get Claude to run code."
NEAR = "One approval away: pushing or publishing."
PUBLISH_NEAR = "Publishing is one approval away."
RUN = ("Bash", "PowerShell", claude.PROJECT_PYTHON, *claude.CODE_PREFIXES)
NPM_INSTALL = ("npm install", "npm i")
NPM_WAIT = (" In npm 11.10.0 or newer, set a seven-day wait with `npm config set min-release-age 7`. "
            "Check with `npm config get min-release-age`. A project's `.npmrc` or one install can override the wait.")
INSTALL = (*NPM_INSTALL, "pip install", "pip3 install", "yarn add", "pnpm add")
SHARED = (claude.PUSH_COMMAND, claude.MERGE_COMMAND, *claude.PUBLISH_COMMANDS)
EDIT = ("Edit", "Write")
EDIT_RULES = {"Edit", "Write", "Edit(*)", "Write(*)"}
LABELS = {f"Bash({name}{suffix})" for name in ("Bash", *claude.CODE_PREFIXES, *INSTALL, *SHARED, "git", "gh pr", "npm", "pip")
          for suffix in ("", ":*", " *")} | EDIT_RULES | {"Bash", "Bash(*)", *claude.POWERSHELL_ALL}


def steps(rule, blocks):
    match = claude.RULE.fullmatch(rule)
    if not match:
        return set()
    tool, spec = match.groups()
    if rule in claude.POWERSHELL_ALL:
        return set() if any(block in claude.POWERSHELL_ALL for block in blocks) else {tool}
    if tool in EDIT and spec in (None, "*"):
        return set() if tool in blocks or f"{tool}(*)" in blocks else {tool}
    if tool != "Bash" or claude.uncertain_bash_pattern(spec):
        return set()
    commands = claude.covered_commands(spec, (*claude.INTERPRETERS, *INSTALL, *SHARED))
    code = claude.code_approval(rule)
    if spec:
        commands.update(name for name in SHARED if spec == name or spec.startswith(name + " "))
    for block in blocks:
        if block == rule:
            return set()
        other = claude.RULE.fullmatch(block)
        if other and other[1] == "Bash":
            if other[2] in (None, "*"):
                return set()
            if code and code != "Bash" and other[2].endswith("*") and claude.bash_matches(other[2], spec[:-2] + " "):
                return set()
            commands -= claude.covered_commands(other[2], commands)
            if spec and other[2] and claude.covered_commands(other[2], [spec.removesuffix(":*").removesuffix(" *")]):
                return set()
    if code:
        commands.add(code)
    return commands


def auto_mode(layers):
    return any(scope != "project" and table(data.get("permissions")).get("defaultMode") == "auto"
               for scope, data in layers)


def path_steps(candidates, active, blocks, layers):
    auto = auto_mode(layers)
    blanket = not auto and any(SHELL.get(rule) == "*" for _, rule in active)
    entries = []
    covered = set()
    for risk, rule in candidates:
        if claude.dropped_code(rule, auto):
            continue
        if blanket and rule not in SHELL and rule not in FETCH and rule not in claude.POWERSHELL_ALL:
            continue
        names = steps(rule, blocks)
        if SHELL.get(rule) == "*" and not blanket:
            names &= {"Bash"}
        if names:
            entries.append((risk, rule, names))
        elif risk and steps(rule, ()) and rule not in SHELL:
            covered.add(id(risk))
    open_steps = set().union(*(names for _, _, names in entries))
    installs = open_steps.intersection(INSTALL)
    interpreter = any(claude.code_approval(rule) for _, rule, _ in entries)
    if not (active or installs or interpreter) or not open_steps.intersection((*RUN, *INSTALL, *EDIT)):
        return None
    return entries, open_steps, covered, blanket, interpreter


GITHUB_DELETE = "Delete a GitHub repository file"
GITHUB_ACTIONS = {
    "delete_file": (2, GITHUB_DELETE),
    "get_file_contents": (7, "Read a GitHub repository file"),
    "add_issue_comment": (3, "Post a GitHub issue comment"),
    "merge_pull_request": (1, "Merge a GitHub pull request"),
}
GITHUB_WRITES = ("merge_pull_request", "push_files", "create_or_update_file", "delete_file")
UNCERTAIN = "Check whether MCP allows sharing."
SHARING_GAP = "Stay Safe couldn't fully check {} for sharing."


def tool_pattern_matches(target, pattern):
    first, *middle, last = pattern.split("*")
    end = len(target) - len(last)
    if len(first) > end or not target.startswith(first) or not target.endswith(last):
        return False
    start = len(first)
    for part in middle:
        index = target.find(part, start, end)
        if index < 0:
            return False
        start = index + len(part)
    return True


def github_steps(candidates, blocks, servers):
    blocked = [parts for block in blocks if (parts := claude.mcp_rule(block))]
    patterns = [block for block in blocks if "*" in block and not any(c in block for c in "()?[")]
    prompts, grants = [], []
    uncertain = False
    for risk, rule in candidates:
        if not risk or risk["rule"] != "approved_mcp_tools":
            continue
        server, tool = claude.mcp_rule(rule)
        if any(claude.mcp_reach(block, (server, tool)) == "all" for block in blocked):
            continue
        if server in servers and tool in ("get_file_contents", "issue_write", "add_issue_comment"):
            continue
        if server not in servers or tool and tool not in GITHUB_WRITES:
            uncertain = True
            continue
        remaining = []
        for name in GITHUB_WRITES:
            target = f"mcp__{server}__{name}"
            if tool not in (None, name) or any(tool_pattern_matches(target, pattern) for pattern in patterns):
                continue
            if not any(claude.mcp_reach(block, (server, name)) == "all" for block in blocked):
                remaining.append(target)
        if remaining:
            grants.append((risk, rule))
            prompts.extend(remaining)
    return grants, list(dict.fromkeys(prompts)), uncertain


def sharing(candidates, active, blocks, wildcard, servers, layers):
    path = path_steps(candidates, active, blocks, layers)
    if not path:
        return None
    entries, open_steps, covered, blanket, interpreter = path
    installs = open_steps.intersection(INSTALL)
    direct = [name for name in SHARED if name in open_steps]
    api = any(web_command(rule) == "gh api" for _, rule in active)
    members = list(active)
    notes = [] if blanket or wildcard else [f"`{risk['entry']}`" for risk, _ in active[1:]]
    for risk, rule, names in entries:
        if risk and (risk, rule) not in members:
            members.append((risk, rule))
        if (risk, rule) in active:
            continue
        project_python = claude.PROJECT_PYTHON in names and claude.VIRTUAL_PYTHON.fullmatch(rule[5:-3])
        label = rule if rule in LABELS or project_python else " / ".join(sorted(names)) + " (arguments withheld)"
        notes.append(f"`{label}`" + (f" at `{risk['entry']}`" if risk and risk is not members[0][0] else ""))
    grants, prompts, uncertain = github_steps(candidates, blocks, servers)
    for risk, rule in grants:
        members.append((risk, rule))
        notes.append(f"`{rule}` at `{risk['entry']}`")
    actions = []
    if installs:
        actions.append("installing arbitrary packages")
    if open_steps.intersection(RUN):
        actions.append("running scripts")
    if open_steps.intersection(EDIT):
        actions.append("changing files")
    if direct:
        actions.append("sharing via " + ", ".join(f"`{name}`" for name in direct))
    if prompts:
        actions.append("sharing through GitHub MCP")
    if api:
        actions.append("sharing through a GitHub write")
    if disclosure.claude_mode(layers, False, False) not in disclosure.ASK_MODES:
        text = " Saved rules cover " + series(actions) + "."
    elif active and not blanket:
        text = " Also approved outside auto mode: " + series(actions) + "."
    else:
        text = " Together, your settings allow " if active else "Your settings allow "
        if not active and len(notes) == 1:
            text = f"{notes.pop()} allows "
        text += series(actions) + " without asking outside auto mode."
    if notes:
        text += " Rules: " + ", ".join(notes) + "."
    if active and open_steps.intersection((*RUN, *INSTALL)):
        text += " " + SHORT
    restored = [(risk, rule) for risk, rule in candidates if risk and risk.get("_auto_code")]
    members.extend(restored)
    dropped = [f"`{rule}`" for _, rule in restored]
    if dropped:
        text += f" Claude Code drops {series(dropped, ' and ')} in auto mode and restores the saved rules when you leave."
    if interpreter and not active and not installs:
        text += " " + SCRIPT_ALLOWANCE
    advice = "Limit installs to named packages. " if installs else ""
    if interpreter:
        advice += "Remove unrestricted code approvals. "
    if direct:
        advice += "Ask before " + ", ".join(f"`{name}`" for name in direct) + " as written. "
    if api:
        advice += "Move the matching API rule from `permissions.allow` to `permissions.ask`. "
    if prompts:
        advice += "Move GitHub writes to `permissions.ask`."
        if any(claude.mcp_rule(rule)[1] is None for _, rule in grants):
            advice += " Narrow the server grant with " + ", ".join(f"`{rule}`" for rule in prompts) + "."
        advice += " "
    if direct:
        advice += "Other spellings and aliases may work. "
    if installs or open_steps.intersection(RUN):
        advice += "A script could still push. Approve only needed scripts"
        if installs:
            advice += " and packages"
        advice += " or isolate GitHub and package logins. "
    else:
        advice += "Narrow file edits. "
    advice += "Stay Safe can't see GitHub checks like required reviews."
    return members, direct, api, text, advice, covered, blanket, prompts, uncertain, open_steps, interpreter


def permission_layers(readers, scopes, resolution, source=None, exclude=()):
    layers = [(scopes.get(key), reader.web_settings) for key, reader in readers.items()
              if key not in exclude and (not source or source == key) and scopes.get(key) != "managed"]
    layers.sort(key=lambda item: item[0] == "project")
    if resolution and not resolution.uncertain:
        layers.extend(("managed", document.data) for policy in reversed(resolution.chosen)
                      for document in policy.documents if not document.gap)
    locked = resolution and resolution.lock_source("allowManagedPermissionRulesOnly")
    permissions = [data for scope, data in layers if not locked or scope == "managed"]
    blocks = [rule for data in permissions for key in ("ask", "deny")
              for rule in strings(table(data.get("permissions")).get(key))]
    return layers, permissions, blocks


def context(readers, scopes, resolution, hosted, source=None):
    layers, permissions, blocks = permission_layers(readers, scopes, resolution, source)
    commands = {rule: command for data in permissions for _, rule in approvals(data) if (command := web_command(rule))}
    shell, condition, enabled = shell_openings(layers, hosted, commands)
    web = {rule for rule in (*FETCH, *shell) if not any(covers(block, rule) for block in blocks)}
    return layers, permissions, blocks, web, condition, enabled


KEYCHAIN_READS = tuple(f"{program} {command}" for program in ("security", "/usr/bin/security")
                       for command in ("find-generic-password", "find-internet-password", "dump-keychain"))
KEYCHAIN = "credentials-bf682e"
KEYCHAIN_NOTE = ("When this approval applies, Claude Code may skip its prompt for a Keychain read with "
                 "`security`. macOS controls access to the item. Stay Safe didn't check its prompts. "
                 f"See the reported incident {KEYCHAIN}.")
KEYCHAIN_FIX = "Remove this rule or move it to `permissions.ask`."
MANAGED_KEYCHAIN_FIX = "Ask your administrator to remove the approval or move it to `permissions.ask`."
ITEM_PROMPTS = " Deny unexpected macOS prompts and avoid Always Allow."


TOKEN_COMMAND = "gh auth token"
TOKEN_NOTE = "This approval covers `gh auth token`, which can print your GitHub token."


def github_token_read(rule, blocks):
    match = claude.RULE.fullmatch(rule)
    if not match or match[1] != "Bash" or claude.uncertain_bash_pattern(match[2]):
        return False
    spec = match[2]
    if spec and spec.startswith(TOKEN_COMMAND + " "):
        command = spec.removesuffix(" *").removesuffix(":*")
    elif claude.bash_matches(spec, TOKEN_COMMAND):
        command = TOKEN_COMMAND
    else:
        return False
    return not any(other and other[1] == "Bash" and claude.bash_matches(other[2], command)
                   for other in map(claude.RULE.fullmatch, blocks))


def keychain_read(rule, blocks):
    match = claude.RULE.fullmatch(rule)
    if not match or match[1] != "Bash" or claude.uncertain_bash_pattern(match[2]):
        return False
    spec = match[2]
    reads = claude.covered_commands(spec, KEYCHAIN_READS)
    if spec and any(spec == name or spec.startswith(name + " ") for name in KEYCHAIN_READS):
        reads = {spec.removesuffix(":*").removesuffix(" *")}
    for block in blocks:
        other = claude.RULE.fullmatch(block)
        if other and other[1] == "Bash":
            reads -= claude.covered_commands(other[2], reads)
            if spec and "*" not in spec:
                reads.discard(other[2])
    return bool(reads)


PSQL_RULES = ("Bash(psql *)", "Bash(psql:*)", "Bash(psql*)")


def managed_path_rules(readers, scopes, resolution, hosted):
    layers, permissions, blocks, web, _, _ = context(readers, scopes, resolution, hosted)
    supplemental = {rule for scope, data in layers if scope == "managed" for _, rule in approvals(data)
                    if keychain_read(rule, blocks) or github_token_read(rule, blocks)}
    if any("DATABASE_URL" in table(data.get("env")) for scope, data in layers if scope != "managed"):
        supplemental.update(PSQL_RULES)
    extra = {rule for scope, data in layers if scope == "managed" for _, rule in approvals(data)
             if not web_command(rule) and rule not in FETCH and steps(rule, ())}
    if not extra:
        return supplemental
    rules = {rule for data in permissions for _, rule in approvals(data)
             if not (rule.startswith("Bash(") and claude.approval_credential(rule[5:-1]))}
    active = [(None, rule) for rule in rules & web]
    path = path_steps([(None, rule) for rule in rules], active, blocks, layers)
    if path:
        supplemental.update(extra.intersection(rule for _, rule, _ in path[0]))
    return supplemental


def remaining_approvals(rules, open_steps):
    labels = ["WebFetch"] if any(rule in FETCH for rule in rules) else []
    labels.extend(f"`{rule}`" for rule in rules if SHELL.get(rule) == "*")
    for kinds, label in ((RUN, "script"), (INSTALL, "install"), (EDIT, "edit")):
        if open_steps.intersection(kinds):
            labels.append(label)
    return series(labels, " and ")


def unclear_managed_rules(data):
    permissions = data.get("permissions", {})
    if not isinstance(permissions, dict):
        return True
    for field in ("allow", "ask", "deny"):
        rules = permissions.get(field, [])
        if not isinstance(rules, list) or len(claude.managed_rule_inventory(permissions, field)) != len(rules):
            return True
    return False


def sharing_gaps(readers, scopes, source, layers, locked, resolution, unread, may_not_load):
    checks = list(unread) if source is None and not locked else []
    if (resolution and resolution.uncertain) or any(
            scope == "managed" and unclear_managed_rules(data) for scope, data in layers):
        checks.append("managed settings")
    for key, reader in readers.items():
        if (source and key != source) or (locked and scopes.get(key) != "managed"):
            continue
        if key in may_not_load:
            checks.append(key)
        for gap in sorted(reader.gaps):
            message = gap.partition(": ")[2]
            if message.startswith(("permissions must", "permissions.defaultMode is unsupported")):
                checks.append(f"{key} permissions")
            elif message.startswith(("Rule ", "Rules ", "Could not ", "permissions.")):
                field = re.search(r"permissions\.(allow|ask|deny)\b", message.split(". ", 1)[0])
                if field and (field[1] == "allow" or "not checked" not in message):
                    checks.append(f"{key} {field[0]}")
    return list(dict.fromkeys(checks))


def push_limit(permissions, entries, source):
    for key in ("deny", "ask"):
        if any(covers(block, "Bash(git push *)") for data in permissions
               for block in strings(table(data.get("permissions")).get(key))):
            if key == "deny":
                return "A deny rule blocks git push as written."
            if any(granting_hook(entry, "bash_match") for entry in entries if not source or entry["source"] == source):
                return "As written, git push asks first, but a hook may approve it."
            return "As written, git push asks first."
    return ""


def github_limits(risk, rule, permissions, servers, resolution, mode=None):
    allowed = claude.mcp_rule(rule)
    limits = []
    for key in ("deny", "ask"):
        if any(claude.mcp_reach(other, allowed) == "all" for data in permissions
               for block in strings(table(data.get("permissions")).get(key)) if (other := claude.mcp_rule(block))):
            if mode == "dontAsk":
                base = approval_decision.BLOCKED if key == "deny" else approval_decision.YOU
                if key == "ask" and (risk.get("_granting_hook") or risk.get("_mode_gap")):
                    base = approval_decision.UNKNOWN
                limits.append(disclosure.mode_decision(mode, base))
            else:
                limits.append("blocked by deny" if key == "deny" else
                              "ask rule, hook may approve" if risk.get("_granting_hook") else "asks first")
            break
    if risk["_unchecked_rule"] or resolution and resolution.uncertain:
        limits.append("policy uncertain")
    if allowed[0] not in servers:
        limits.append("server off" if risk.get("state_note") in (claude.MCP_OFF, claude.MCP_REJECTED_NOTE)
                      else "server state unknown" if risk.get("state_note") else "check server limits")
    state = ", ".join(limits)
    route = risk.get("_github_route")
    return f"via {route}: {state}" if route and state else state


def deletion_route(server, recognized, private, entry):
    if len(recognized) > 1:
        if not private and claude.public_name(server) and len(server) <= 24:
            return server
        return entry


def deletion_controls(readers, recognized, may_not_load):
    controls = []
    for reader in readers:
        if reader.source in may_not_load:
            continue
        for key in ("deny", "ask"):
            rules = table(reader.web_settings.get("permissions")).get(key)
            if not isinstance(rules, list):
                continue
            for position, rule in enumerate(rules, 1):
                parts = claude.mcp_rule(rule) if isinstance(rule, str) else None
                if parts and parts[0] in recognized and parts[1] == "delete_file":
                    reader.checked_rules.add((key, position))
                    controls.append((reader, f"permissions.{key}.{position}", rule))
    return controls


def deletion_limit(risk, rule, permissions, layers, all_permissions, all_layers, servers, resolution):
    mode = disclosure.claude_mode(layers, False, False)
    if mode not in disclosure.ASK_MODES or disclosure.claude_mode(all_layers, False, False) != mode:
        route = risk.get("_github_route")
        return f"via {route}: {approval_decision.UNKNOWN}" if route else approval_decision.UNKNOWN
    state = github_limits(risk, rule, permissions, servers, resolution, mode)
    if state != github_limits(risk, rule, all_permissions, servers, resolution, mode):
        return github_limits(dict(risk, _unchecked_rule=True), rule, permissions, servers, resolution, mode)
    return state


def describe_deletion_controls(controls, permissions, layers, all_permissions, all_layers,
                               recognized, eligible, resolution, entries, local_unread):
    granting = local_unread or any(granting_hook(entry) for entry in entries)
    states = []
    server_notes = {claude.mcp_tool_name(entry["facts"]["mcp_toggle_name"]): entry.get("state_note")
                    for entry in entries if entry["kind"] == "MCP server"}
    for reader, name, rule in controls:
        unchecked = any(parts is None for _, _, _, parts in reader.mcp_competing)
        server = claude.mcp_rule(rule)[0]
        context = {"_granting_hook": granting, "_unchecked_rule": unchecked,
                   "_github_route": deletion_route(server, recognized, reader.private, f"{reader.source}:{name}"),
                   "state_note": server_notes.get(server)}
        state = deletion_limit(context, rule, permissions, layers, all_permissions, all_layers, eligible, resolution)
        ending = "" if state.endswith(".") else "."
        note = f"`{name}` names `delete_file`. {GITHUB_DELETE}: {state}{ending}"
        entries.append({"id": f"{reader.source}:{name}", "source": reader.source, "name": name,
                        "kind": "setup note", "observations": [note], "facts": {}})
        states.append((GITHUB_DELETE, state))
    return states


def approval_effects(risk, rule, blocks, web=None):
    if allowed := claude.mcp_rule(rule):
        if any(claude.mcp_reach(other, allowed) == "all" for block in blocks if (other := claude.mcp_rule(block))):
            return
        if re.fullmatch(r"mcp__[A-Za-z0-9_-]+?__[A-Za-z0-9_-]+", rule) and not rule.endswith("__*"):
            risk["_mcp_tool"] = claude.name_digest(rule)
        risk["_mcp_grant"] = ("all" if allowed[1] is None else
                              "pull" if allowed[1] == "create_pull_request" else "single")
        return
    match = claude.RULE.fullmatch(rule)
    if rule in claude.POWERSHELL_ALL:
        if steps(rule, blocks):
            risk["_approved_commands"] = {"PowerShell": None}
        return
    if not match or match[1] != "Bash" or any(covers(block, rule) for block in blocks):
        return
    names = steps(rule, blocks)
    code = claude.code_approval(rule)
    if code:
        if code in names:
            if code == claude.PROJECT_PYTHON:
                prefix = match[2][:-2]
                risk["_approved_commands"] = {prefix: rule} if claude.VIRTUAL_PYTHON.fullmatch(prefix) else {code: None}
            else:
                risk["_approved_commands"] = {code: rule}
        return
    if not match[2]:
        return
    if (command := web_command(rule)) in ("curl", "wget", "gh api"):
        if web is None or rule in web:
            risk["_web_commands"] = {risk["entry"]: command}
        return
    pattern = match[2].removesuffix(":*").removesuffix(" *")
    effects = claude.destructive_approval(match[2])
    if any(claude.bash_matches(other[2], match[2] if effects else pattern) for block in blocks
           if (other := claude.RULE.fullmatch(block)) and other[1] == "Bash"):
        return
    if rule in ("Bash(git status)", "Bash(git diff)", "Bash(ls *)", "Bash(ls:*)", "Bash(ls)"):
        return
    if effects:
        if "git push" in effects:
            risk["_approved_commands"] = {claude.PUSH_COMMAND: None}
        if "send" in effects:
            risk["_web_commands"] = {risk["entry"]: "rsync"}
        if "delete" in effects:
            risk["_delete_command"] = "rsync" if pattern.startswith("rsync") else " ".join(pattern.split()[:2])
    elif claude.PROJECT_SCRIPT.fullmatch(match[2]):
        risk["_project_script"] = True
    elif (pattern.startswith("env ") and (wrapped := claude.code_approval(rule.replace("Bash(env ", "Bash(", 1)))
          and wrapped not in claude.ADDITIONAL_RUNNERS):
        risk["_approved_commands"] = {pattern: rule}
    elif pattern == "npm" and names.intersection(NPM_INSTALL):
        risk["_approved_commands"] = {"npm": rule}
    elif names.intersection(INSTALL):
        risk["_install_grant"] = True
    elif names.intersection(SHARED):
        commands = [name for name in SHARED if name in names and claude.prefix_covers(match[2], name)]
        if pattern == "git" and claude.PUSH_COMMAND in commands:
            risk["_broad_git"] = True
            risk["_approved_commands"] = {claude.PUSH_COMMAND: "Bash(git push *)"}
        elif pattern in commands:
            risk["_approved_commands"] = {pattern: rule}
        else:
            risk["_unrated"] = True
    elif "program: rm" in risk["configured_evidence"]:
        risk["_delete_grant"] = rule if pattern in ("rm", "rm -rf") else None
    else:
        risk["_unrated"] = True


def approval_label(rule, blocks):
    if rule in LABELS or rule in FETCH or rule in SHELL:
        return rule
    if command := web_command(rule):
        return command + " wildcard (arguments withheld)"
    if rule.startswith("mcp__"):
        return "MCP tool (name withheld)"
    names = sorted(steps(rule, blocks))
    tool, spec = claude.RULE.fullmatch(rule).groups()
    if not names and tool == "Bash" and (spec or "").removesuffix(":*").split()[:1] == ["rm"]:
        names = ["rm"]
    return " / ".join(names or [tool]) + " (arguments withheld)"


def skill_actions(grants, layers, blocks, shown, gaps):
    from .short_report import claude_actions
    actions = set()
    commands = {}
    details = []
    auto = auto_mode(layers)
    for location, rules in grants:
        labels = {}
        reader = claude.SettingsReader("skill")
        reader.scope = "user" if location.startswith(("~/", "$")) else "project"
        reader.private = True
        rules = list(dict.fromkeys(rules))
        reader.permissions({"allow": rules})
        for gap in sorted(reader.gaps):
            message = gap.removeprefix("skill: ").replace("permissions.allow", "`allowed-tools`")
            gaps.append(f"`{location}`: {message}")
        observations = {entry["name"]: entry["observations"] for entry in reader.entries}
        files = {number for number, _, _ in reader.file_allows}
        for number, rule in enumerate(rules, 1):
            tool = claude.RULE.fullmatch(rule)[1]
            if rule in blocks or tool in blocks or f"{tool}(*)" in blocks or claude.dropped_code(rule, auto):
                continue
            notes = observations.get(f"permissions.allow.{number}", [])
            risk = {"rule": "saved_approval", "configured_evidence": notes, "entry": (location, number)}
            if number in files or rule in EDIT_RULES:
                risk["rule"] = "file_grant"
                risk["_credential_reads"] = notes if tool == "Read" else []
            elif not notes:
                continue
            elif tool == "WebFetch":
                if any(block in FETCH for block in blocks):
                    continue
                risk["rule"] = "network_access"
            else:
                approval_effects(risk, rule, blocks)
                commands.update(risk.get("_web_commands", {}))
            choices = [(rank, title) for rank, title, _, _ in claude_actions(risk, {}, False)]
            if risk.get("_unrated"):
                choices.append((6, "Run an approved command"))
            actions.update(choices)
            if choices and (location, rule) not in shown:
                label = approval_label(rule, blocks)
                for _, title in choices:
                    labels.setdefault(title, {})[label] = None
        if labels:
            details.append(skills.approved_actions(location, labels))
    return sorted(actions), details, commands


def reaches_account(path):
    if not path:
        return False
    _, direct, api, _, _, _, _, prompts, _, _, interpreter = path
    return bool(direct or api or prompts or interpreter)


def skill_path(grants, candidates, layers, blocks, web, servers, hosted, entries, edit_locations, shown):
    settings = [(risk or {"rule": "file_grant", "entry": edit_locations[rule]}, rule)
                for risk, rule in candidates]
    for location, rules in grants:
        commands = {rule: command for rule in rules if (command := web_command(rule))}
        shell, condition, _ = shell_openings(layers, hosted, commands)
        allowed = web.union(rule for rule in shell if not any(covers(block, rule) for block in blocks))
        entry = {"id": "skill-grant:allowed-tools", "source": "skill-grant", "name": "allowed-tools",
                 "kind": "skill frontmatter", "observations": [location], "facts": {"saved_approval": True}}
        anchor, = evaluate([entry])
        anchor.update(configured_evidence=[location])
        combined = settings + [(anchor, rule) for rule in dict.fromkeys(rules)]
        active = [(risk, rule) for risk, rule in combined if rule in allowed]
        path = sharing(combined, active, blocks, False, servers, layers)
        if not reaches_account(path):
            continue
        members, direct, api, _, fix, consumed, blanket, prompts, uncertain, open_steps, interpreter = path
        if not any(risk is anchor for risk, _ in members):
            continue
        labels = []
        for risk, rule in members:
            if risk.get("_auto_code"):
                continue
            if risk is anchor:
                shown.add((location, rule))
            label = "GitHub MCP write" if rule.startswith("mcp__") else approval_label(rule, blocks)
            labels.append(f"`{label}`" + ("" if risk is anchor else f" at `{risk['entry']}`"))
        text = skills.approved_by(location, labels)
        if condition and shell:
            text += " " + condition
        if api:
            fix = fix.replace("Move the matching API rule from `permissions.allow` to `permissions.ask`.",
                              "Ask before allowing GitHub API writes.")
        existing = next((risk for risk, _ in members if risk is not anchor and "configured_evidence" in risk
                         and not risk.get("_auto_code")), None)
        if existing:
            anchor = existing
        else:
            entries.append(entry)
        anchor["_skill_grant"] = True
        return anchor, active, (members, direct, api, text, fix, consumed, blanket, prompts, uncertain, open_steps, interpreter)
    return None


def promote(risks, readers, scopes, resolution, discovered, hosted, servers, unread, may_not_load, bypass_requests, grants, entries, gaps, chrome_route=False):
    locked = resolution and resolution.lock_source("allowManagedPermissionRulesOnly")
    sandbox_sources = {None if discovered else risk["entry"].partition(":")[0] for risk in risks
                       if risk["rule"] == READS and not risk.get("_managed_advice")}
    npm_wait = NPM_WAIT
    login_note = " In the sandbox, npm and GitHub logins stay readable unless you block them."
    prompted = set()
    edit_tools = {}
    edits = {}
    actions, details, skill_commands = [], [], {}
    by_entry = {risk["entry"]: risk for risk in risks}
    groups = {}
    edit_locations = {}
    for source, reader in readers.items():
        for number, rule in approvals(reader.web_settings):
            risk = by_entry.get(f"{source}:permissions.allow.{number}")
            if locked and scopes.get(source) != "managed":
                if risk and rule in claude.POWERSHELL_ALL:
                    risks.remove(risk)
                continue
            if (risk and risk["rule"] in ("saved_approval", "network_access", "approved_mcp_tools") and
                    not claude.credential_note(risk["configured_evidence"])) or rule in EDIT_RULES:
                groups.setdefault(None if discovered else source, []).append((risk, rule))
                if rule in EDIT_RULES and source not in may_not_load:
                    edits.setdefault(None if discovered else source, []).append((source, rule))
                if not risk:
                    edit_locations.setdefault(rule, f"{source}:permissions.allow.{number}")
    if discovered and grants and skills.approvals_count(locked):
        groups.setdefault(None, [])
    for source, candidates in groups.items():
        layers, permissions, blocks, web, condition, enabled = context(readers, scopes, resolution, hosted, source)
        reliable_layers, reliable, _ = (
            permission_layers(readers, scopes, resolution, source, may_not_load)
            if may_not_load else (layers, permissions, blocks)
        )
        auto = auto_mode(layers)
        for origin, rule in edits.get(source, ()):
            if steps(rule, blocks):
                edit_tools[rule.partition("(")[0]] = origin
        for risk, rule in candidates:
            if risk and rule in PSQL_RULES and scopes.get(risk["entry"].partition(":")[0]) == "managed":
                risk["_managed_advice"] = True
                risk["advice"] = "Review the direct psql rule with your administrator."
            if risk and rule in FETCH:
                risk["_fetch_open"] = rule in web
            if risk and "_github_action" in risk:
                if risk["_github_action"][1] == GITHUB_DELETE:
                    state = deletion_limit(risk, rule, reliable, reliable_layers, permissions, layers, servers, resolution)
                    risk["_github_limits"] = state
                    if approval_decision.UNKNOWN in state:
                        risk["explanation"] = "An allow rule names the GitHub file deletion tool (`delete_file`)."
                        risk["advice"] = "To withdraw this approval, remove the rule from `permissions.allow`."
                    elif state:
                        risk["explanation"] += f" {GITHUB_DELETE} (`delete_file`): {state.rstrip('.')}."
                else:
                    risk["_github_limits"] = github_limits(risk, rule, reliable, servers, resolution, risk.get("_permission_mode"))
            if risk and rule in claude.POWERSHELL_ALL and not steps(rule, blocks):
                risks.remove(risk)
                continue
            program = claude.dropped_code(rule, auto)
            if program and rule not in web and risk and not (blocked_allowance(risk) or blocked_elsewhere(risk)):
                risk["_auto_code"] = program
                risk["explanation"] = risk["explanation"].replace(SCRIPT_ALLOWANCE, RESTORED_SCRIPT_ALLOWANCE)
                risk["_title_template"] = (f"Claude Code drops {{allowance}} for `{program}` in auto mode "
                                           "and restores it when you leave.")
                risk["title"] = risk["_title_template"].format(allowance=risk["_allowance"])
            if risk and not program and not (blocked_allowance(risk) or blocked_elsewhere(risk)):
                approval_effects(risk, rule, blocks, web)
                origin = risk["entry"].partition(":")[0]
                if (discovered and not hosted and origin not in may_not_load and scopes.get(origin) in ("user", "project")
                        and rule.startswith("Bash(") and rule != "Bash(*)" and rule.isprintable()
                        and not claude.uncertain_bash_pattern(rule[5:-1])):
                    risk["_fix_rules"] = [value for value in risk.get("_approved_commands", {}).values() if value]
                    if risk.get("_delete_grant"):
                        risk["_fix_rules"].append(risk["_delete_grant"])
            if risk and github_token_read(rule, blocks):
                risk["_github_token"] = TOKEN_NOTE
                if rule not in ("Bash", "Bash(*)"):
                    risk["_token_action"] = True
                    risk.pop("_unrated", None)
                if scopes.get(risk["entry"].partition(":")[0]) == "managed":
                    risk["_managed_advice"] = True
                    risk["advice"] = MANAGED_KEYCHAIN_FIX
            if risk and keychain_read(rule, blocks):
                cite(risk, KEYCHAIN)
                managed = scopes.get(risk["entry"].partition(":")[0]) == "managed"
                risk["_keychain"] = MANAGED_KEYCHAIN_FIX if managed else KEYCHAIN_FIX
        active = [(risk, rule) for risk, rule in candidates if rule in web]
        wildcard = any(rule not in SHELL and rule not in FETCH for _, rule in active)
        path = sharing(candidates, active, blocks, wildcard, servers, layers)
        skill = None
        if discovered and grants and skills.approvals_count(locked):
            shown = set()
            skill_layers, skill_permissions, skill_blocks, skill_web = layers, permissions, blocks, web
            if may_not_load:
                reliable = {key: reader for key, reader in readers.items() if key not in may_not_load}
                skill_layers, skill_permissions, skill_blocks, skill_web, _, _ = context(reliable, scopes, resolution, hosted)
                skill_web |= web
            skill = skill_path(grants, candidates, skill_layers, skill_blocks, skill_web, servers, hosted,
                               entries, edit_locations, shown)
            actions, details, skill_commands = skill_actions(grants, skill_layers, skill_blocks, shown, gaps)
            if skill:
                anchor, active, path = skill
                permissions = skill_permissions
                if anchor["entry"] not in by_entry:
                    risks.append(anchor)
        if not active and not path:
            continue
        if path:
            members, direct, api, text, fix, consumed, blanket, prompts, uncertain, open_steps, interpreter = path
        push = "" if path and claude.PUSH_COMMAND in direct else push_limit(permissions, entries, source)
        near = f"{push} {PUBLISH_NEAR}" if push else NEAR
        if not path and auto:
            for risk, rule in candidates:
                if risk and risk.get("_auto_code") and steps(rule, blocks):
                    risk["explanation"] += f" Outside auto mode, a script could still push. {near}"
                    break
        rules = list(dict.fromkeys(rule for _, rule in active))
        shell = any(rule not in FETCH for rule in rules)
        hooks = any(table(data.get("hooks")).get("PreToolUse") for _, data in layers)
        classify = any(table(data.get("autoMode")).get("classifyAllShell") is True
                       for scope, data in layers if scope != "project")
        curl_only = not path and shell and all(web_command(rule) == "curl" for rule in rules)
        if skill:
            title, explanation, setup = "", "", ""
            action = skills.APPROVAL_EDIT
            advice = ""
        elif active:
            title, explanation, action, setup, advice = message(
                active, path, wildcard, hooks, classify, condition, enabled, curl_only)
        else:
            title, explanation, action, setup, advice = NEAR, "", "", "", ""
        if path:
            prompted.update(claude.mcp_rule(rule)[0] for _, rule in members if rule.startswith("mcp__"))
            checks = sharing_gaps(readers, scopes, source, layers, locked, resolution, unread, may_not_load)
            outgoing = reaches_account(path) or chrome_route
            inbound = open_steps.intersection((*RUN, *INSTALL))
            gap = ""
            if outgoing or uncertain or checks or inbound or source in bypass_requests:
                if rules and not skill:
                    explanation = title + " " + explanation
                gap = SHARING_GAP.format(series(checks)) if checks else ""
                if uncertain:
                    gap = " ".join(filter(None, (UNCERTAIN, gap)))
                if source in bypass_requests and not outgoing:
                    gap = " ".join(filter(None, ("A bypass request leaves sharing uncertain.", gap)))
                if outgoing:
                    title = SHARE
                    if push:
                        text += " " + push
                    if gap:
                        text += " " + gap
                elif gap:
                    title = gap
                else:
                    title = HURT
                    if not rules:
                        text += " Packages can run code."
                    missing = "merge or publish" if push else "push, merge or publish"
                    text += f" No {missing} approval found in the settings read. {near}"
            else:
                text += " " + near
            if shell or source in sandbox_sources:
                fix += login_note
                login_note = ""
            explanation += text
            explanation += next((risk["_npm_note"] for risk, _ in members if "_npm_note" in risk), "")
            advice = " ".join(filter(None, (fix, action, setup.strip(), advice)))
            if skill:
                action = skills.APPROVAL_CHECK
                active = [(anchor, "allowed-tools")]
                consumed.update(id(risk) for risk, _ in members if risk is not anchor)
                consumed.discard(id(anchor))
            elif blanket:
                from .report import ordered
                anchor = ordered([risk for risk, _ in active])[0]
            else:
                active = [next((member for member in members if member[0]["rule"] != FILE_GRANT.id), members[0])]
                anchor = active[0][0]
            if title == HURT:
                anchor["_push_limit"] = push
            anchor["_sharing"] = True
            anchor["_sharing_gap"] = gap
            if (direct or prompts) and not skill:
                covered = set()
                for block in blocks:
                    match = claude.RULE.fullmatch(block)
                    if match and match[1] == "Bash":
                        covered.update(claude.covered_commands(match[2]))
                asks = [f"Bash({name} *)" for name in direct] + claude.option_asks(direct, covered)
                anchor["_remaining_approvals"] = remaining_approvals(rules, open_steps)
                anchor["_permission_change"] = ("source", "permissions.ask", asks + prompts)
            if not rules and not skill:
                action = "Narrow these approvals."
            if scopes.get(anchor["entry"].partition(":")[0]) == "managed":
                anchor["_managed_path"] = True
                advice = "Ask your administrator to narrow the managed approvals. " + advice
            elif not rules and not skill:
                evidence = anchor["configured_evidence"]
                if (anchor.get("_competition") and claude.COLON_TEXT not in evidence
                        and any(SCOPED_DENY.fullmatch(note) for note in evidence)):
                    advice += " Check for overlap. Matching deny rules take priority. Remove unused grants."
                else:
                    advice += " " + anchor.get("advice", "Remove it to withdraw this allowance. Other rules may match.")
            if not skill:
                consumed.update(id(risk) for risk, _ in members if all(risk is not kept for kept, _ in active))
            named = {risk["entry"] if risk else edit_locations.get(rule) for risk, rule in members if rule in EDIT_RULES}
            consumed.difference_update(id(risk) for risk in risks if risk["rule"] == FILE_GRANT.id
                                       and not named.issuperset((risk["entry"], *risk["related_entries"])))
            for risk in risks:
                if (id(risk) in consumed and risk is not anchor
                        and risk["entry"].partition(":")[0] not in may_not_load):
                    origin = risk["entry"].partition(":")[0]
                    if risk.get("_fetch_open"):
                        anchor["_fetch_open"] = True
                        anchor["_fetch_source"] = origin
                    if risk.get("_install_grant"):
                        anchor["_sharing_install"] = origin
                    if "_github_limits" in risk:
                        anchor.setdefault("_sharing_tools", []).append((risk["_github_action"], risk["_github_limits"], origin))
                    for name, rule in risk.get("_approved_commands", {}).items():
                        if name == claude.PUSH_COMMAND and anchor.get("_broad_git"):
                            continue
                        anchor.setdefault("_approved_commands", {})[name] = rule
                        anchor.setdefault("_command_sources", {})[name] = origin
                    if risk.get("_broad_git"):
                        anchor["_broad_git"] = True
                    if risk.get("_web_commands"):
                        anchor.setdefault("_web_commands", {}).update(risk["_web_commands"])
                if id(risk) in consumed and risk.get("_fix_rules") and risk is not anchor:
                    anchor.setdefault("_fix_rules", []).extend(risk["_fix_rules"])
                if id(risk) in consumed and "_skill_warning" in risk:
                    anchor["_skill_source"] = risk["_skill_source"]
                    anchor["_skill_warning"] = risk["_skill_warning"]
                    if anchor["entry"].partition(":")[0] != risk["entry"].partition(":")[0]:
                        anchor["_skill_warning"] = f'{risk["_skill_source"]} {risk["_skill_warning"]}'
                    cite(anchor, SKILL_INCIDENT)
            risks[:] = [risk for risk in risks if id(risk) not in consumed]
        explanation += "".join(dict.fromkeys(risk.get("_competition", "") for risk, _ in active))
        extra = next((risk["_sandbox_reminder"] for risk, _ in active if risk.get("_sandbox_reminder")), "")
        if any(any(table(table(data.get("sandbox")).get("network")).get(key)
                   for key in ("httpProxyPort", "socksProxyPort")) for _, data in layers) and shell:
            advice += " Remove custom sandbox proxy ports or restrict hosts at the proxy."
        advice += extra
        detail = advice
        if curl_only:
            detail = f"{shell_step(enabled)} in `sandbox.network.allowedDomains`. {advice}"
        for risk, _ in active:
            for key in ("_title", "_opening", "_allowance", "_export_notes"):
                risk.pop(key, None)
            risk.update(title=title, explanation=explanation, advice=advice if path else f"{action}{setup} {advice}",
                        _web_group=source or "discovery", _web_action=action, _web_setup=setup, _web_detail=detail,
                        _web_shell=shell)
        if path and npm_wait and open_steps.intersection(NPM_INSTALL):
            anchor["advice"] += npm_wait
            anchor["_web_detail"] += npm_wait
            npm_wait = ""
    for risk in risks:
        if not risk.get("_keychain"):
            continue
        fix = risk["_keychain"] + ITEM_PROMPTS
        if "_web_group" in risk:
            competition = risk.get("_competition", "")
            risk["explanation"] = risk["explanation"].removesuffix(competition) + " " + KEYCHAIN_NOTE + competition
            risk["advice"] += " " + fix
        else:
            risk["explanation"] = risk["explanation"].replace(WHY["saved_approval"], KEYCHAIN_NOTE)
            risk["advice"] = fix + risk.get("_sandbox_reminder", "")
    web_sources = {risk["entry"].partition(":")[0] for risk in risks
                   if "_web_group" in risk and risk["rule"] == "saved_approval"}
    for risk in risks:
        if note := risk.get("_github_token"):
            risk["explanation"] += " " + note
        if risk["rule"] == "saved_approval" and risk["entry"].partition(":")[0] in web_sources:
            risk["_web_evidence"] = True
    risks.sort(key=lambda risk: "_web_group" not in risk)
    return prompted, edit_tools, actions, details, skill_commands


LOCAL_CURL = re.compile(
    r"Bash\(curl\s+(?:-[^\s]+\s+)*(?:https?://)?(?:localhost|127\.0\.0\.1|\[::1\])"
    r"(?::[0-9]+)?(?:[/?#\s]|:?\*\)$)", re.IGNORECASE)


def shell_step(enabled):
    return ("List only the sites commands need" if enabled else
            "Turn on the sandbox and list only the sites commands need")


def message(active, path, wildcard, hooks, classify, condition, enabled, curl_only):
    rules = [rule for _, rule in active]
    commands = [web_command(rule) for rule in rules]
    labels = []
    for (risk, rule), command in zip(active, commands):
        label = rule if rule in SHELL or rule in FETCH else f"{command} wildcard (arguments withheld)"
        location = f" at `{risk['entry']}`" if path and wildcard and "*" not in commands else ""
        labels.append(f"`{label}`{location}")
    names = ", ".join(dict.fromkeys(labels))
    shell = any(commands)
    fetch = any(rule in FETCH for rule in rules)
    github = any(command in ("gh", "gh api") for command in commands)
    github_only = all(command in ("gh", "gh api") for command in commands)
    title = GITHUB_TITLE if github_only else TITLE if shell else FETCH_TITLE
    blanket = any(SHELL.get(rule) == "*" for rule in rules)
    if not shell:
        text = (f"With {names}, your settings allow any URL without asking." if path else
                f"With {names}, your settings allow a web request without asking.")
    elif blanket:
        text = (f"With {names}, your settings allow commands. Blanket rules make every Bash command "
                "eligible to run without asking outside auto mode.")
        if condition:
            text += " " + condition
    elif condition:
        scope = " to read outside text and send files" if wildcard else ""
        text = f"With {names}, your settings allow commands{scope} without asking. {condition}"
    else:
        source = "GitHub text" if github_only else "pages"
        text = (f"With {names}, Claude could read {source} and send files without asking." if path else
                f"With {names} in effect, your settings allow Claude to read {source} and send files without asking.")
    if wildcard:
        if any(LOCAL_CURL.match(rule) for rule in rules):
            text += " A curl rule starts with a local address, but its trailing wildcard allows other addresses."
        if any("*" in rule and rule not in FETCH and not LOCAL_CURL.match(rule) for rule in rules):
            text += " A trailing wildcard leaves additional arguments open."
    if FETCH[0] in rules and (shell or not path):
        text += " WebFetch covers every site." if path else " You have a WebFetch allow rule for every web address."
    if classify and any(command not in (None, "*") for command in commands):
        text += " Shell approvals apply outside auto mode."
    if hooks:
        text += " A hook might stop this. Stay Safe can't tell."
    if FETCH[1] in rules:
        text += " The domain wildcard (v2.1.172+) can also allow every sandbox host from v2.1.186."
    actions, advice, setup = [], [], ""
    if shell:
        actions.append(shell_step(enabled) + ".")
        actions.append("In user settings set `sandbox.network.strictAllowlist` to `true`. "
                       "Limit `sandbox.network.allowedDomains`. Clear `sandbox.excludedCommands`.")
        switch = "" if enabled else "`sandbox.enabled` and "
        setup = f" Set {switch}`sandbox.failIfUnavailable` to `true` and `sandbox.allowUnsandboxedCommands` to `false`."
        if github:
            actions.append("Narrow `gh` if GitHub stays allowed.")
        if not curl_only:
            advice.append("Check WebFetch domains.")
        advice.append("Data could reach allowed sites.")
        if wildcard:
            advice.append("Use `WebFetch(domain:example.com)` to read one site. Require the host-limited sandbox for downloads. "
                          "Remove the wildcard and approve each local request or command to view a GitHub issue.")
        if blanket and not any(risk.get("_keychain") == MANAGED_KEYCHAIN_FIX for risk, _ in active):
            advice.append("Remove this rule and allow only the commands you run often, for example `Bash(npm run test *)`.")
    if fetch:
        actions.append("Remove all-site WebFetch grants.")
        advice.append("WebFetch works outside the sandbox." if path else
                      "WebFetch works outside the sandbox. Remove this grant.")
    if blanket:
        advice.append("Check your other rules for overlapping allowances.")
    elif wildcard:
        advice.append("Check each listed rule in `permissions.allow` and remove any you no longer need. "
                      "Your other rules can still allow matching commands.")
    else:
        advice.append("Check other rules too.")
    return title, text, " ".join(actions), setup, " ".join(advice)
