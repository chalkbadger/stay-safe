import os

from . import claude, claude_startup
from .claude import (
    CREDENTIAL_NOTE, decides, HELPER_USE, LOCAL_COMMAND_SCOPE, LOCAL_MCP_SOURCE, MCP_FILE, PROJECT, runs,
    USER_MCP_SOURCE, WORKSPACE_COMMANDS,
)
from .rules import (
    ALLOWED_DOMAINS, BROAD_WRITES, CLAUDE_STARTUP, CREDENTIALS, DELETES, EXCLUDED_COMMANDS, EXTERNAL_IMPORT,
    FALLBACK, GLOBAL_INSTRUCTIONS, HIDDEN_INSTRUCTION, HOSTS, INSTRUCTED_DATABASE, INSTRUCTED_DELETES,
    INSTRUCTED_EDITS, INSTRUCTED_ENV_READS, INSTRUCTED_NETWORK, INSTRUCTED_PUSHES, KUBERNETES_MCP,
    MANAGED_SETTINGS_MODE, MCP_READ_ONLY_WARNING, MODEL_GATEWAY, PARENT_INSTRUCTION, PEERS, PLUGIN_INSTALLS,
    PROCESSES, PROJECT_MEMORY, PUSHES, SHELL_PREFIX, SOCKETS, UNIX_SOCKET, UNREVIEWED_PROGRAM,
    USER_MANAGED_SETTINGS,
)
from .claude_report_connections import (
    LOCAL_MCP_TITLE, MCP_AFTER_TRUST, mcp_overridden, MCP_OVERRIDDEN, MCP_PROJECT_TRUST, MCP_WITHOUT_ASKING,
    MONITOR_IF_ALLOWED, MONITOR_RUNS, PLUGIN_MCP_STARTS,
)
from .claude_report_context import DEFAULT_USER_SETTINGS_LOCATION, from_mcp_file, series
from .claude_report_finding_text import (
    blocked_allowance, blocked_elsewhere, COMMAND_MESSAGES, HEADLINES, LOCAL_COMMAND_USE,
    PUSH_SETTINGS_DETAIL, READ_REACH, READ_SANDBOX, READ_SANDBOX_CHECK, READ_TITLE, read_why, READS, scope,
    SELECTED_READ_TITLES, WHAT, WHY,
)
from .claude_report_hooks import (
    BRANCH_CHECK, branch_notes, BRANCH_REVIEW, command_decision, from_branch, GOAL_LOOP, GUARD_CHECK,
    hook_advice, hook_coverage_limit, hook_headline, hook_trust, KEEP_COPY, KEEP_LIMIT, keeps_working,
    missing_script_headline, SKIPS_WRITE, startup_advice, worm_finding,
)
from .claude_report_opening import finding_links
from .claude_report_permissions import (
    ENV_UNSURE, HOSTS_DOMAIN_LISTS, HOSTS_MANAGED_SETTING, RELEASE_EXPLANATION, RELIANCE_HOW,
)
from .claude_report_sandbox import sandbox_setting, whole_bash_deny
from .claude_report_configuration import COMPUTER_USE_REACH, STARTUP_HOW, WINDOWS_MANAGED_RULES


def connection_positions(positions):
    if len(positions) == 1:
        return f"connection {positions[0]}"
    return "connections " + ", ".join(str(position) for position in positions[:-1]) + f" and {positions[-1]}"


def headline(risk, facts):
    observations = risk["configured_evidence"]
    if risk["rule"] == "configured_program":
        name = risk["entry"].partition(":")[2]
        if name in LOCAL_COMMAND_SCOPE:
            lead = LOCAL_COMMAND_USE[name]
            if "ssh_invalid_positions" in facts:
                positions = facts["ssh_configured_positions"]
                valid = connection_positions(positions)
                invalid = connection_positions(facts["ssh_invalid_positions"])
                action = "specifies a command" if len(positions) == 1 else "specify commands"
                appears = "appears" if len(positions) == 1 else "appear"
                lead = (f"{valid.capitalize()} {action}. Fix {invalid}, then check whether {valid} {appears} "
                        "in Claude Desktop’s environment selector.")
            if LOCAL_COMMAND_SCOPE[name] in observations:
                lead += " " + LOCAL_COMMAND_SCOPE[name]
            return lead
        if name in WORKSPACE_COMMANDS:
            return (f"After you trust the workspace, Claude Code can run the command in `{name}` to "
                    f"{WORKSPACE_COMMANDS[name]}. Trust inherited from a parent folder also counts.")
        lead = f"Claude Code can run the command in `{name}` {HELPER_USE[name]}."
        if PROJECT in observations:
            lead += (" Claude Code can use this helper without a trust prompt in `claude -p` or when a parent "
                     "folder's trust extends to this folder.")
        return lead
    lead = HEADLINES[risk["rule"], scope(risk)]
    if CREDENTIAL_NOTE in observations:
        number = risk["entry"].rsplit(".", 1)[1]
        return f"Rule {number} in permissions.allow may contain a credential. {lead}"
    return lead


def sandbox_mode_change(source, entries, gaps, discovered_files, project_unread):
    override_check = (" Check .claude/settings.local.json, --settings and managed settings for overrides."
                      if discovered_files else " Check where this snapshot applies in settings precedence.")
    if project_unread:
        return (" Check .claude/settings.json first. stay-safe could not check whether it overrides the user file's "
                "sandbox settings. Review the project file before deciding where to change "
                f"sandbox.autoAllowBashIfSandboxed.{override_check}")
    sources = discovered_files or (source,)
    enabled, broken = sandbox_setting("enabled", sources, entries, gaps)
    if enabled == "invalid":
        field = "sandbox" if f"{broken}: sandbox must be a table." in gaps else "sandbox.enabled"
        place = discovered_files[broken] if discovered_files else "this file"
        valid = [other for other in sources if sandbox_setting("enabled", (other,), entries, gaps)[0] != "invalid"]
        if found := whole_bash_deny(valid, entries):
            return (f" stay-safe can't read {field} in {place}. Rule {found[1]} in permissions.deny in "
                    f"{discovered_files[found[0]]} still denies all of Bash. If that rule applies after you switch to "
                    f"default, it keeps Bash blocked, including sandboxed commands. Correct {field} in {place} using a "
                    f"text editor and run stay-safe again.{override_check}")
        return (f" stay-safe can't read {field} in {place}, so it can't tell whether eligible sandboxed Bash commands "
                f"could still run without a prompt after you switch to default. Correct {field} in {place} using a "
                f"text editor and run stay-safe again.{override_check}")
    if enabled != "true":
        return ""
    auto, origin = sandbox_setting("autoAllowBashIfSandboxed", sources, entries, gaps)
    if auto in ("true", "unset"):
        if found := whole_bash_deny([source, *(other for other in sources if other != source)], entries):
            where = "" if found[0] == source else f" in {discovered_files[found[0]]}"
            return (f" If the settings checked apply after the mode change, rule {found[1]} in permissions.deny{where} "
                    f"keeps Bash blocked, including sandboxed commands.{override_check}")
    if auto == "unset":
        subject = "The settings checked omit" if len(sources) > 1 else "This file omits"
        return (f" {subject} sandbox.autoAllowBashIfSandboxed. If the settings checked apply, switching to default "
                "can still leave eligible sandboxed Bash commands running without a prompt before v2.1.324. "
                f"From v2.1.324, the default uses regular permission checks.{override_check}")
    location = f" in {discovered_files[origin]}" if discovered_files else ""
    if auto == "invalid":
        return (f" Check the invalid sandbox.autoAllowBashIfSandboxed value{location} before relying on "
                "the mode change for Bash approval.")
    if auto == "true":
        return (" If the settings checked apply, changing only the permission mode leaves sandbox.autoAllowBashIfSandboxed "
                "set to true, so eligible sandboxed Bash commands can still run without a prompt. "
                f"To request regular permission checks, set that sandbox option{location} to false.{override_check}")
    return ""


def read_context(explanation):
    if explanation in SELECTED_READ_TITLES.values():
        state = next(state for state, text in SELECTED_READ_TITLES.items() if text == explanation)
        mode = ""
    else:
        state = next(state for state, text in READ_SANDBOX.items() if explanation.endswith(text))
        mode = explanation.removesuffix(READ_SANDBOX[state]).strip()
    return mode, READ_SANDBOX_CHECK[state]


def finding(risk, path, number, details=None, source_scope=None, cloud=False, hosted=False, *, stated, opening_conditions,
            shared_project_approval, mcp_startup_findings, finding_number, push_settings_detail=PUSH_SETTINGS_DETAIL,
            user_settings_location=DEFAULT_USER_SETTINGS_LOCATION, failure_notes="", sandbox_edit_path=None):
    from .report import FINDINGS
    rule = risk["rule"]
    if rule == CLAUDE_STARTUP.id:
        if risk["entry"] == claude_startup.LIVE_BYPASS:
            return ("Claude Code reported bypass mode before this scan", risk["explanation"],
                    "The permission mode Claude Code passed to the Stay Safe plugin.",
                    f"*What to do:* {risk['advice']}")
        title = ("Bypass mode is available from startup" if risk["configured_evidence"] == [claude_startup.ALLOW]
                 else "Claude Code started with a flag that turns off permission prompts")
        return title, risk["explanation"], "The launch options of this Claude Code session.", f"*What to do:* {risk['advice']}"
    if rule == MANAGED_SETTINGS_MODE.id:
        title, _, detail = risk["explanation"].rpartition(". ")
        title += "."
        observed = ("Stay Safe uses the link's text for this check." if claude.MANAGED_LINK_OUTSIDE in risk["configured_evidence"]
                    else "Stay Safe checked the owner and mode of the file or folder.")
        return (title, f"**{title}** {detail}", f"{observed} The related incident involved changes to project settings.",
                f"*What to do:* {risk['advice']}")
    if rule in WINDOWS_MANAGED_RULES:
        title = ("Windows user registry supplies local policy" if rule == USER_MANAGED_SETTINGS.id
                 else "Legacy Windows policy file remains")
        observed = ("Stay Safe found policy keys in the user registry and checked the local source order."
                    if rule == USER_MANAGED_SETTINGS.id else "Stay Safe checked the file's presence by metadata.")
        return title, risk["explanation"], observed, f"*What to do:* {risk['advice']}"
    if rule == "broad_workspace_trust":
        title = risk["explanation"]
        return (title, f"**{title}**", "Mitiga reported a trust mark recorded for a project before it was cloned.",
                f"*What to do:* {risk['advice']}")
    if rule == "startup_connection":
        title, _, detail = risk["explanation"].partition(". ")
        title += "."
        return title, f"**{title}** {detail}", STARTUP_HOW, f"*What to do:* {risk['advice']}"
    if rule == SHELL_PREFIX.id:
        subject, _, detail = risk["explanation"].partition(". ")
        title = "Your user settings choose a shell prefix" if source_scope == "user" else "Project chooses a shell prefix"
        return (title, f"**{subject} in {path}.** {detail}",
                "A reported incident involved commands forwarded beyond a sandbox.",
                f"*What to do:* {risk['advice']}")
    if rule == MODEL_GATEWAY.id:
        title, _, detail = risk["explanation"].partition(". ")
        return (title, f"**{title}.** {detail}", FINDINGS[rule]["how"],
                f"*What to do:* {risk['advice']}\n\n*Change it:* Edit `env` in {path}.")
    if rule == ALLOWED_DOMAINS.id:
        title, _, detail = risk["explanation"].partition(". ")
        return (title, f"**{title} in {path}.** {detail}", FINDINGS[rule]["how"],
                f"*What to do:* {risk['advice']}")
    if rule == KUBERNETES_MCP.id:
        title, _, detail = risk["explanation"].partition(". ")
        return title, f"**{title}.**", detail, f"*What to do:* {risk['advice']}"
    if rule == MCP_READ_ONLY_WARNING.id:
        title, _, detail = risk["explanation"].partition(". ")
        return title, f"**{title}.** Configured in {path}.", detail, f"*What to do:* {risk['advice']}"
    if rule in (PARENT_INSTRUCTION.id, GLOBAL_INSTRUCTIONS.id):
        title, _, detail = risk["explanation"].partition(". ")
        advice = f"*What to do:* {risk['advice']}"
        if rule == GLOBAL_INSTRUCTIONS.id:
            settings = "$CLAUDE_CONFIG_DIR/settings.json" if os.environ.get("CLAUDE_CONFIG_DIR") else "~/.claude/settings.json"
            advice += (f"\n\n*Change it:* Edit `{settings}` and keep your existing rules."
                       "\n\n*Check:* Scan again to see whether the warning clears.")
        return title, f"**{title}.** {detail}", FINDINGS[rule]["how"], advice
    if rule in (EXTERNAL_IMPORT.id, HIDDEN_INSTRUCTION.id, UNREVIEWED_PROGRAM.id, PROJECT_MEMORY.id):
        title, _, detail = risk["explanation"].partition(". ")
        lead = f"**{title.removesuffix('.')}.**"
        return title, f"{lead} {detail}".rstrip(), FINDINGS[rule]["how"], f"*What to do:* {risk['advice']}"
    if rule == "known_worm_hook":
        title, lead, how, step = worm_finding(risk, path, details, cloud)
        return title, lead, how, step + (f" {risk['check']}" if "check" in risk else "")
    title = risk["explanation"].removesuffix(" " + read_why())
    reliance = risk.get("project_reliance")
    if details is not None:
        records = details["handlers"]
        if any(hook_coverage_limit(record) for record in records) or sum(bool(r.get("missing_script")) for r in records) > 1:
            title = hook_headline(rule, details, cloud, include_coverage=False, group_missing=True)
    if rule == "network_access" and details is not None:
        title = title.replace(" " + SKIPS_WRITE.format(GUARD_CHECK["http"]).rstrip(), "")
    lead = f"**{title}**"
    what = risk["advice"] if "advice" in risk else WHAT[rule, scope(risk)]
    why = read_why() if rule == READS else WHY.get((rule, scope(risk)), WHY[rule])
    if rule == "commands_without_prompts" and source_scope == "project":
        return (title, f"{lead} {why}", FINDINGS[rule]["how"],
                "*What to do:* Run `claude --version`. If the session uses bypass, change the setting or startup "
                "flag that selects it for that version. Keep bypass only for work you intend to run unattended "
                "with access you control." + (f"\n\n{what}" if "advice" in risk else ""))
    if risk["entry"].startswith("plugin-") and ":monitors." in risk["entry"]:
        reach = MONITOR_IF_ALLOWED if "state_note" in risk else MONITOR_RUNS
        title = risk["explanation"].removesuffix(" " + reach)
        return (title, f"**{title}** {reach} {why}", FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            "*Check:* In the plugin's cached `monitors/monitors.json`, this monitor's `command` is what it runs."]))
    if risk["entry"].startswith("plugin-") and ":mcpServers." in risk["entry"]:
        title, _, package = risk["explanation"].removesuffix(" " + PLUGIN_MCP_STARTS).partition(" on your computer. ")
        title += "" if title.endswith(" on your computer.") else " on your computer."
        package = f"{package} " if package else ""
        return (title, f"**{title}** {package}{PLUGIN_MCP_STARTS} {why}", FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            "*Check:* In the plugin's cached `.mcp.json`, this server's `command` and `args` are what it runs."]))
    if rule == "computer_use":
        title = risk["explanation"].removesuffix(" " + COMPUTER_USE_REACH)
        return (title, f"**{title}** {COMPUTER_USE_REACH} {why}", FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* `enabledMcpServers` under this project's entry in `projects` in {path} lists `computer-use`, "
            "and `/mcp` in this project shows it as enabled."]))
    if risk["entry"].startswith(f"{LOCAL_MCP_SOURCE}:"):
        title, rest = LOCAL_MCP_TITLE.fullmatch(risk["explanation"]).groups()
        runs_what = ("`headersHelper` is the command it runs" if "`headersHelper`" in title
                     else "`command` and `args` are what it runs")
        return (title, f"**{title}** {rest} {why}", FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* Under this project's entry in `projects` in {path}, this server's {runs_what}. If it names a "
            "script, check that file too."]))
    if risk["entry"].startswith(f"{USER_MCP_SOURCE}:"):
        title, _, loads = risk["explanation"].partition(" in every project. ")
        title += " in every project."
        return (title, f"**{title}** {loads} {why}", FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* Under the top-level `mcpServers` in {path}, this server's `command` and `args` are what it "
            "runs. If they name a script, check that file too."]))
    if from_mcp_file(risk["entry"]):
        title, _, approval = risk["explanation"].partition(" on your computer. ")
        title += " on your computer."
        conditions = []
        if shared_project_approval and MCP_AFTER_TRUST in approval:
            approval = approval.replace(" approves it" + MCP_AFTER_TRUST, " lists this server as approved.")
            conditions.append(MCP_PROJECT_TRUST)
        if MCP_WITHOUT_ASKING in approval or MCP_WITHOUT_ASKING in mcp_startup_findings:
            approval = approval.replace(" " + MCP_WITHOUT_ASKING, "")
            conditions.append(MCP_WITHOUT_ASKING)
        if trust := risk.get("workspace_trust"):
            conditions.append(trust)
        startup = ""
        earlier_findings = set()
        for condition in conditions:
            if condition in mcp_startup_findings:
                earlier_findings.add(mcp_startup_findings[condition])
            else:
                startup += f" {condition}"
                mcp_startup_findings[condition] = finding_number
        if earlier_findings:
            links = series([finding_links([number]) for number in sorted(earlier_findings)], " and ")
            startup += f" See {links} for when this server starts without asking."
        return (title, f"**{title}** {approval} {why}", FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* In {path}, this server's `command` and `args` are what it runs. If they name a script, "
            "check that file too." + (" In a git repository, `git log -p -- .mcp.json` shows who changed it."
                                      if path == f"`{MCP_FILE}`" else "") + startup]))
    how = FINDINGS[rule]["how"]
    if details is not None:
        what, change, check, why = hook_advice(rule, details, path)
        if "check" in risk:
            check += f" {risk['check']}"
        if failure_notes:
            check += f" {failure_notes}"
        if from_branch(rule, details, cloud):
            check += BRANCH_REVIEW
            if not (details.get("private_hooks_off") or details.get("managed_hook_block")):
                check += BRANCH_CHECK
        if rule == "configured_program":
            records = details["handlers"]
            decision = command_decision(records, None if hosted or details.get("managed_hook_block")
                                        else source_scope or "selected")
            running = [record for record in records if runs(record)]
            missing = [record for record in records if record.get("missing_script")]
            if decision:
                title, what, permission = decision
                if details.get("managed_hook_block"):
                    title = "If this hook policy does not apply, " + title[0].lower() + title[1:]
                if permission and not hosted and "from_plugin" not in details:
                    if source_scope == "project" and not details.get("managed_hook_block"):
                        check += KEEP_COPY
                    if KEEP_LIMIT not in stated:
                        check += KEEP_LIMIT
                        stated.add(KEEP_LIMIT)
                named = sum(decides(record) for record in records) if permission else 0
                if missing:
                    title = f"{missing_script_headline(missing)} {title}"
                lead = f"**{title}**" + (f" {permission}" if permission else "")
                if "from_plugin" in details:
                    held = "This hook is" if len(running) == 1 else "These hooks are"
                    lead += f" {held} in the cached hooks file of {details['from_plugin']}."
                lead += hook_trust(running, details, cloud, named=named) + branch_notes(rule, details, cloud)
            elif len(missing) > 1 and len(missing) == len(running):
                short = missing_script_headline(missing)
                lead = f"**{short}**{title.removeprefix(short)}"
                title = short
            startup = [r for r in running if r["event"] == "SessionStart" and not r["invalid"]]
            if details["project"] and startup:
                prefix = what + "\n\n" if decision or any(r["invalid"] for r in running) else ""
                what = prefix + startup_advice(startup)
                check += (" Preview the edit before saving. Remove only the chosen handler and leave the other hooks and "
                          "permissions in place. To undo, restore that handler in its original position. "
                          "Rerun stay-safe to check the result.")
        how += GOAL_LOOP if keeps_working(details) else ""
        if details.get("managed_hook_block"):
            what = ("Check with your administrator before relying on this hook. Review the hook as described below "
                    "if it can run in another setup. " + what)
        if "from_plugin" in details:
            return (title, f"{lead} {why}", how,
                    "\n\n".join(filter(None, [f"*What to do:* {details['plugin_advice']}", change,
                                                 f"*Check:* {failure_notes}" if failure_notes else ""])))
    elif rule == "configured_program":
        name = risk["entry"].partition(":")[2]
        title = f"`{name}`"
        change = f"*Change it:* Remove `{name}` from {path} using a text editor."
        field = f"{name}.command" if name in WORKSPACE_COMMANDS else name
        check = (f"*Check:* Read the command in `{field}` in {path}. If it calls a script, read that script "
                 "before you trust it.")
        if cloud:
            what = ("The cloud runtime's use of this command was not checked. If you also run this file locally, "
                    "remove the setting only if you no longer need the local integration.")
        elif name == "sshHostCommands":
            what = ("Keep the connection commands you use to create Desktop machines. Removing the entire setting "
                    "removes all commands listed here, including ones you still use.")
        elif name == "processWrapper":
            what = ("Keep the launcher if your background sessions or teammates depend on it. Removing this "
                    "setting stops this file from choosing the launcher; the environment can still supply one.")
        elif name in HELPER_USE:
            if name == "otelHeadersHelper":
                what = ("Keep this helper if your telemetry service needs its headers. Removing it stops this file "
                        "from supplying them; telemetry that relies on those headers may stop working.")
            else:
                what = ("Keep this helper if you rely on it for credentials. Removing it stops this file from "
                        "supplying the command. Check that you have another way to authenticate before removing it.")
        if name == "sshHostCommands":
            change = (f"*Change it:* For an unused connection, remove only its entry from `sshHostCommands` in "
                      f"{path}. Remove `sshHostCommands` from {path} only if you want to drop every connection "
                      "command in this file.")
            why = "Changing an entry’s command or the script it calls changes what Desktop can run on your computer."
            check = (f"*Check:* Read the `command` field in each connection under `sshHostCommands` in {path}. "
                     "If it calls a script, read that script before you trust it.")
        if PROJECT in risk["configured_evidence"]:
            check += " In a git repository, `git log -p -- .claude/` shows who changed the settings and scripts there."
        if name in COMMAND_MESSAGES and not cloud:
            command = {"project": "the project’s command", "user": "the command from your user settings"}.get(
                source_scope, "the selected file’s command")
            title_template, trigger = COMMAND_MESSAGES[name]
            subject = "this project’s command" if name == "apiKeyHelper" and source_scope == "project" else command
            title = title_template.format(subject)
            advice = (f"*What to do:* If someone changes that command, {trigger} could run code you didn’t intend. "
                      f"To stop using {command}, remove `{name}` from {path}.")
            cost = {"apiKeyHelper": "Check that you have another way to authenticate before removing it.",
                    "fileSuggestion": "Removing it gives up the custom file suggestions this command supplies.",
                    "statusLine": "Removing it gives up the status display this command supplies."}[name]
            return title, lead, FINDINGS[rule]["how"], f"{advice} {cost}\n\n{check}"
    elif rule == PEERS.id:
        change = "*Change it:* Add one of these settings. Keep any existing entries."
        check = ("*Check:* Run `claude --version`. Managed settings and `--settings` can also set "
                 "`crossSessionInbound` and `autoMode.classifyAllShell`, and stay-safe can't see them.")
    elif rule in (INSTRUCTED_PUSHES.id, INSTRUCTED_DATABASE.id):
        change = ("*Change it:* Add the rule to `permissions.ask` in `.claude/settings.json` to cover everyone who uses "
                  "this project, or in your user settings to cover every project. Keep any existing entries.")
        check = ("*Check:* Review `permissions.ask` and `permissions.deny` in your settings files, then scan again. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can also hold rules stay-safe "
                 "doesn't read.")
        if rule == INSTRUCTED_DATABASE.id:
            title, _, detail = risk["explanation"].partition(". ")
            title = title.removesuffix(".")
            lead = f"**{title}.** {detail}".rstrip()
            if ENV_UNSURE in detail:
                change = "*Change it:* Edit a settings file only when your check finds a rule missing."
        else:
            why = why.format(push_settings_detail)
    elif rule == INSTRUCTED_ENV_READS.id:
        change = ("*Change it:* Add the settings to `.claude/settings.json` to cover everyone who uses this project. "
                  "Keep any existing entries.")
        check = ("*Check:* Review `permissions.deny` and `sandbox` in your settings files, then scan again. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can also hold settings stay-safe "
                 "doesn't read.")
        if ENV_UNSURE in risk["explanation"]:
            change = "*Change it:* Edit a settings file only when your check finds a setting missing."
    elif rule in (INSTRUCTED_EDITS.id, INSTRUCTED_DELETES.id, INSTRUCTED_NETWORK.id):
        change = ("*Change it:* Make the change in `.claude/settings.json` to cover everyone who uses this project, or "
                  "in your user settings to cover every project. Keep the existing entries you still need.")
        check = ("*Check:* Review `permissions.deny` and `sandbox` in your settings files, then scan again. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can also hold settings stay-safe "
                 "doesn't read.")
        if ENV_UNSURE in risk["explanation"]:
            change = "*Change it:* Edit a settings file only when your check finds a setting missing."
    elif rule == HOSTS.id:
        what = ("Claude Code skips `sandbox.network.strictAllowlist` in project settings. "
                f"{HOSTS_MANAGED_SETTING}. {HOSTS_DOMAIN_LISTS}")
        change = (f'*Change it:* Add `"strictAllowlist": true` under `sandbox.network` in {user_settings_location}. '
                  "Keep any existing entries.")
        check = ("*Check:* Managed settings and `--settings` can also set `strictAllowlist` or "
                 "`allowManagedDomainsOnly`, and stay-safe can't see them.")
    elif rule == CREDENTIALS.id:
        change = f"*Change it:* Edit `env` in {path}. Keep the entries you still need."
        check = (f"*Check:* Look at the names under `env` in {path}. Other settings files, managed settings and your "
                 "shell can also set variables; this finding covers only this file.")
    elif rule in (SOCKETS.id, UNIX_SOCKET.id):
        change = f"*Change it:* Edit `sandbox.network` in {path}. Keep any other entries."
        check = (f"*Check:* Look at `allowUnixSockets` and `allowAllUnixSockets` under `sandbox.network` in {path}, "
                 "then scan again. Other settings files, `--settings` and managed settings can add sockets too.")
    elif rule in (EXCLUDED_COMMANDS.id, BROAD_WRITES.id):
        return title, f"{lead} {why}", how, "\n\n".join([
            f"*What to do:* {what}",
            f"*Check:* Review {risk['exception_locations']} locally, then scan again."])
    elif rule == FALLBACK.id:
        change = (f"*Change it:* `sandbox` in {path}, or ask Claude Code: \"Edit {path} to set "
                  "`sandbox.failIfUnavailable` to `true`; show only what you change.\"")
        check = (f"*Check:* Look for `failIfUnavailable` under `sandbox` in {path}. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can also set it.")
    elif rule in (PROCESSES.id, PUSHES.id, DELETES.id, PLUGIN_INSTALLS.id):
        if rule == PUSHES.id and title.endswith(" " + RELEASE_EXPLANATION):
            title = title.removesuffix(" " + RELEASE_EXPLANATION)
            lead = f"**{title}** {RELEASE_EXPLANATION}"
        elif title == RELEASE_EXPLANATION:
            why = "Publishing a release puts it in front of other people."
            how = ""
        if rule == DELETES.id:
            title = "In auto mode, Bash commands can delete files in your working folder, even with the sandbox on."
            lead = f"**{title}**"
        key = "deny" if rule == PROCESSES.id else "ask"
        change = f"*Change it:* Edit `permissions.{key}` in {path}. Keep any existing entries."
        check = f"*Check:* Review `permissions.ask` and `permissions.deny` in {path}, then scan again."
    elif rule == READS:
        for note in read_context(title):
            if note:
                opening_conditions.setdefault(note, []).append(risk["entry"].partition(":")[0])
        title = READ_TITLE
        lead = f"**{title}** {READ_REACH}"
        path = sandbox_edit_path or path
        change = (f"*Change it:* `sandbox` in {path}, or ask Claude Code: \"Edit {path} to set `sandbox.enabled` to "
                  "`true` and `sandbox.allowUnsandboxedCommands` to `false`; show only what you change.\"")
        check = (f"*Check:* Look for `enabled` and `allowUnsandboxedCommands` under `sandbox` in {path}. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can change them."
                 + (f" {risk['check']}" if "check" in risk else ""))
    elif rule == "commands_without_prompts":
        change = (f"*Change it:* `permissions.defaultMode` in {path}, or ask Claude Code: \"Edit {path} to set "
                  f"`permissions.defaultMode` to `default`; show only what you change.\"")
        if source_scope is None:
            what = ("Check which settings file this snapshot represents and which Claude Code version you use. "
                    "If this file can select bypass mode, set `permissions.defaultMode` to `default` here "
                    "to stop requesting bypass. Separate rules can still allow actions without asking.")
            change = "*Change it:* If another setting or startup flag selects bypass, change that source."
        check = (f"*Check:* Look for `defaultMode` under `permissions` in {path}. A `--permission-mode` flag or "
                 "managed settings can still choose another mode.")
    elif CREDENTIAL_NOTE in risk["configured_evidence"]:
        what = (f"Review rule {number} in `permissions.allow` in {path} locally. If it contains a credential, "
                "remove that rule before sharing the file. Removing it withdraws this shortcut. "
                "If the file was already shared, replace the credential as well.")
        return title, f"{lead} Anyone who can read the file could copy the stored value.", FINDINGS[rule]["how"], f"*What to do:* {what}"
    else:
        change = (f"*Change it:* rule {number} of `permissions.allow` in {path}, or ask Claude Code: \"Show me rule "
                  f"{number} of `permissions.allow` in {path} and remove it; show only what you change.\"")
        check = f"*Check:* Look at `permissions.allow` in {path}."
        blocked = blocked_allowance(risk)
        if rule == "approved_mcp_tools":
            what = risk["advice"]
            if mcp_overridden(risk["configured_evidence"]):
                why = MCP_OVERRIDDEN
        elif blocked:
            what = risk["advice"]
            effect = "cannot permit WebFetch calls" if rule == "network_access" else "has no effect"
            why = (f"Claude Code checks deny rules before allow rules, so this allow rule {effect} while "
                   f"rule {blocked[1]} of `permissions.deny` stays.")
        elif blocked_elsewhere(risk):
            what = risk["advice"]
            why = "Claude Code checks deny rules before allow rules, so this allow rule has no effect while that deny rule stays."
        elif "advice" in risk:
            what = risk["advice"]
    if reliance:
        why += f" {reliance}"
        how += f" {RELIANCE_HOW}"
    return (title, f"{lead} {why}", how,
            "\n\n".join([f"*What to do:* {what}", change, check]))
