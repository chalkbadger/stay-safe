TITLE = "A web page could get Claude to share your project files."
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
            if isinstance(rule, str) and (rule in SHELL or rule in FETCH):
                yield position, rule


def covers(block, rule):
    if rule in FETCH:
        return block in FETCH
    return block in SHELL and (SHELL[block] in ("*", SHELL[rule]) or
                               SHELL[block] == "gh" and SHELL[rule] == "gh api")


def excluded(pattern, command):
    prefix = pattern.removesuffix(":*").removesuffix(" *")
    if prefix == "*" or pattern.startswith("* "):
        return True
    if command == "*":
        return bool(pattern)
    return (prefix == command and pattern != prefix or prefix.startswith(command + " ")
            or command == "gh api" and pattern in ("gh *", "gh:*"))


def domains(data, kind):
    prefix = "WebFetch(domain:"
    for rule in strings(table(data.get("permissions")).get(kind)):
        if rule.startswith(prefix) and rule.endswith(")"):
            yield rule[len(prefix):-1].lower()


def shell_openings(layers, hosted):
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
    if (hosted or switches.get("enabled") is not True or switches.get("failIfUnavailable") is not True
            or switches.get("allowUnsandboxedCommands") is not False):
        return set(SHELL)
    allowed, denied = set(), set()
    for scope, network, data in networks:
        denied.update(host.lower() for host in strings(network.get("deniedDomains")))
        denied.update(domains(data, "deny"))
        if (scope != "managed" and locked) or (scope == "project" and (strict or required)):
            continue
        if any(network.get(key) for key in ("httpProxyPort", "socksProxyPort")):
            return set(SHELL)
        allowed.update(host.lower() for host in strings(network.get("allowedDomains")))
        allowed.update(domains(data, "allow"))
    if "*" not in denied and (not (strict or locked) or allowed - denied):
        return set(SHELL)
    return {rule for rule, command in SHELL.items() if any(excluded(item, command) for item in exceptions)}


def promote(risks, readers, scopes, resolution, discovered, hosted):
    managed = []
    if resolution and not resolution.uncertain:
        managed = [("managed", document.data) for source in reversed(resolution.chosen)
                   for document in source.documents if not document.gap]
    locked = resolution and resolution.lock_source("allowManagedPermissionRulesOnly")
    by_entry = {risk["entry"]: risk for risk in risks}
    groups = {}
    for source, reader in readers.items():
        if locked and scopes.get(source) != "managed":
            continue
        for number, rule in approvals(reader.web_settings):
            risk = by_entry.get(f"{source}:permissions.allow.{number}")
            if risk:
                groups.setdefault(None if discovered else source, []).append((risk, rule))
    for source, candidates in groups.items():
        layers = [(scopes.get(key), reader.web_settings) for key, reader in readers.items()
                  if (not source or source == key) and scopes.get(key) != "managed"]
        layers.sort(key=lambda item: item[0] == "project")
        layers += managed
        blocks = [rule for scope, data in layers if not locked or scope == "managed"
                  for key in ("ask", "deny") for rule in strings(table(data.get("permissions")).get(key))]
        shell = shell_openings(layers, hosted)
        active = [(risk, rule) for risk, rule in candidates if (rule in FETCH or rule in shell)
                  and not any(covers(block, rule) for block in blocks)]
        if not active:
            continue
        rules = list(dict.fromkeys(rule for _, rule in active))
        hooks = any(table(data.get("hooks")).get("PreToolUse") for _, data in layers)
        classify = any(table(data.get("autoMode")).get("classifyAllShell") is True
                       for scope, data in layers if scope != "project")
        explanation, advice = message(rules, hooks, classify)
        explanation += "".join(dict.fromkeys(risk.get("_competition", "") for risk, _ in active))
        extra = next((risk["_sandbox_reminder"] for risk, _ in active if risk.get("_sandbox_reminder")), "")
        if any(any(table(table(data.get("sandbox")).get("network")).get(key)
                   for key in ("httpProxyPort", "socksProxyPort")) for _, data in layers) and any(rule in SHELL for rule in rules):
            advice += " Remove custom sandbox proxy ports or restrict hosts at the proxy."
        advice += extra
        for risk, _ in active:
            for key in ("_title", "_opening", "_allowance", "_export_notes"):
                risk.pop(key, None)
            risk.update(title=TITLE, explanation=explanation, advice=advice, _web_group=source or "discovery")
    web_sources = {risk["entry"].partition(":")[0] for risk in risks
                   if "_web_group" in risk and risk["rule"] == "saved_approval"}
    for risk in risks:
        if risk["rule"] == "saved_approval" and risk["entry"].partition(":")[0] in web_sources:
            risk["_web_evidence"] = True
    risks.sort(key=lambda risk: "_web_group" not in risk)


def message(rules, hooks, classify):
    names = ", ".join(f"`{rule}`" for rule in rules)
    shell = any(rule in SHELL for rule in rules)
    fetch = any(rule in FETCH for rule in rules)
    text = f"With {names} in effect, your settings allow Claude to read pages and send files without asking."
    if FETCH[0] in rules:
        text += " This includes a WebFetch allow rule for every web address."
    blanket = any(SHELL.get(rule) == "*" for rule in rules)
    if blanket:
        text += " Blanket rules make every Bash command eligible to run without asking outside auto mode."
    if shell and classify and (not blanket or any(SHELL.get(rule) not in (None, "*") for rule in rules)):
        text += " Shell approvals apply outside auto mode."
    if hooks:
        text += " A hook might stop this. Stay Safe can't tell."
    if FETCH[1] in rules:
        text += " The domain wildcard (v2.1.172+) can also allow every sandbox host from v2.1.186."
    advice = []
    if shell:
        text += " Sandbox limits apply."
        action = ("Remove this rule and allow only the commands you run often, for example `Bash(npm run test *)`."
                  if blanket else "Remove broad Bash approvals if you allow sites.")
        advice.append("In user settings, set `sandbox.enabled`, `sandbox.failIfUnavailable` and "
                      "`sandbox.network.strictAllowlist` to `true`, `sandbox.allowUnsandboxedCommands` to `false`. "
                      "Clear `sandbox.excludedCommands`, `sandbox.network.allowedDomains` and WebFetch domain grants. "
                      f"Commands could reach allowed sites. {action}")
    if fetch:
        advice.append("Remove broad WebFetch approvals. WebFetch runs outside the Bash sandbox.")
    advice.append("Check your other rules for overlapping allowances." if blanket else "Check other rules too.")
    return text, " ".join(advice)
