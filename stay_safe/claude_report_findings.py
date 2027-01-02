import os

from . import claude, claude_startup
from .claude import (
    BASH_DEFAULT_OFF, DOTTED, decides, HELPER_USE, LOCAL_COMMAND_SCOPE, LOCAL_MCP_SOURCE, MCP_FILE, PROJECT, runs,
    USER_MCP_SOURCE, WORKSPACE_COMMANDS,
)
from .claude_skills import UPSTREAM as FORKED_SKILL_REPORT
from .project_launches import GEMINI_SIGNATURE_HISTORY
from .rules import (
    ACCEPT_EDITS, ALLOWED_DOMAINS, BACKGROUND_BYPASS, BROAD_WRITES, CLAUDE_RELEASE_ADVISORY, CLAUDE_STARTUP, CREDENTIALS,
    DELETES, EXCLUDED_COMMANDS, EXTERNAL_IMPORT,
    FALLBACK, FORKED_SKILL_HOOKS, GLOBAL_INSTRUCTIONS, HIDDEN_INSTRUCTION, HOSTS, INSTRUCTED_DATABASE, INSTRUCTED_DELETES,
    CONFIRMATION_INSTRUCTION_RULES, INSTRUCTED_CONFIRMATION, INSTRUCTED_EDITS, INSTRUCTED_ENV_READS, INSTRUCTED_NETWORK, INSTRUCTED_PUSHES, KUBERNETES_MCP,
    MANAGED_SETTINGS_MODE, MCP_PACKAGE_ADVISORY, MCP_READ_ONLY_WARNING, MODEL_GATEWAY, PARENT_INSTRUCTION, PEERS, PLUGIN_INSTALLS,
    PROCESSES, PROJECT_LAUNCH, PROJECT_MEMORY, PUSHES, SHELL_PREFIX, SOCKETS, UNIX_SOCKET, UNREVIEWED_PROGRAM,
    USER_MANAGED_SETTINGS,
)
from .claude_report_connections import (
    MCP_PROJECT_TRUST, MCP_WITHOUT_ASKING,
)
from .claude_report_context import DEFAULT_USER_SETTINGS_LOCATION, from_mcp_file, series
from .claude_report_finding_text import (
    COMMAND_MESSAGES, HEADLINES, LOCAL_COMMAND_USE,
    READS, scope, WHAT,
)
from .claude_report_hooks import (
    BRANCH_CHECK, BRANCH_REVIEW, from_branch, GOAL_LOOP, hook_advice, KEEP_COPY, KEEP_LIMIT, keeps_working,
    startup_advice, worm_finding,
)
from .claude_report_permissions import (
    ENV_UNSURE, HOSTS_DOMAIN_LISTS, HOSTS_MANAGED_SETTING, RELEASE_EXPLANATION, RELIANCE_HOW,
)
from .claude_report_sandbox import sandbox_setting, whole_bash_deny
from .claude_report_configuration import STARTUP_HOW, WINDOWS_MANAGED_RULES


def connection_positions(positions):
    if len(positions) == 1:
        return f"connection {positions[0]}"
    return "connections " + series(list(map(str, positions)))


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
    if note := claude.credential_note(observations):
        number = risk["entry"].rsplit(".", 1)[1]
        return f"Rule {number} in permissions.allow {note}. {lead}"
    return lead


def sandbox_mode_change(source, entries, gaps, discovered_files, project_unread, *, sandbox_default_noted=False,
                        managed_read=False, managed_approval_path=None):
    policy = "unchecked managed settings" if managed_read else "managed settings"
    override_check = (f" Check .claude/settings.local.json, --settings and {policy} for overrides."
                      if discovered_files else " Check where this snapshot applies in settings precedence.")
    if managed_approval_path:
        override_check = (f" Check sandbox.autoAllowBashIfSandboxed in `{managed_approval_path}` "
                          "(value unchecked), .claude/settings.local.json and --settings.")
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
        if sandbox_default_noted:
            return (f" Before switching to default, check .claude/settings.local.json, --settings and {policy} "
                    "for sandbox.autoAllowBashIfSandboxed overrides.")
        subject = "The settings checked omit" if len(sources) > 1 else "This file omits"
        return (f" {subject} sandbox.autoAllowBashIfSandboxed. If the settings checked apply, switching to default "
                f"can still leave eligible sandboxed Bash commands running without a prompt before v{DOTTED % BASH_DEFAULT_OFF}. "
                f"From v{DOTTED % BASH_DEFAULT_OFF}, the default uses regular permission checks.{override_check}")
    location = f" in {discovered_files[origin]}" if discovered_files else ""
    if auto == "invalid":
        return (f" Check the invalid sandbox.autoAllowBashIfSandboxed value{location} before relying on "
                "the mode change for Bash approval.")
    if auto == "true":
        return (" If the settings checked apply, changing only the permission mode leaves sandbox.autoAllowBashIfSandboxed "
                "set to true, so eligible sandboxed Bash commands can still run without a prompt. "
                f"To request regular permission checks, set that sandbox option{location} to false.{override_check}")
    return ""


def helper_words(name, source_scope):
    if name not in COMMAND_MESSAGES:
        return f"`{name}`", "", ""
    command = {"project": "the project’s command", "user": "the command from your user settings"}.get(
        source_scope, "the selected file’s command")
    title, trigger = COMMAND_MESSAGES[name]
    subject = "this project’s command" if name == "apiKeyHelper" and source_scope == "project" else command
    return title.format(subject), command, trigger


def approval_edit(number, path):
    change = (f"*Change it:* rule {number} of `permissions.allow` in {path}, or ask Claude Code: \"Show me rule "
              f"{number} of `permissions.allow` in {path} and remove it; show only what you change.\"")
    check = f"*Check:* Look at `permissions.allow` in {path}."
    return change, check


def finding(risk, path, number, details=None, source_scope=None, cloud=False, hosted=False, *, conditions,
            finding_number,
            user_settings_location=DEFAULT_USER_SETTINGS_LOCATION, sandbox_edit_path=None, change_reference=None):
    from .report import AUTO_MODE_DEPLOY, FINDINGS
    rule = risk["rule"]
    title = risk.get("_title") or risk["title"]
    lead = risk.get("_opening", risk["explanation"])
    if "_web_group" in risk:
        advice = risk["_web_detail"]
        return title, lead, FINDINGS.get(rule, {}).get("how", ""), f"*What to do:* {advice}"
    if rule in ("file_grant", "read_tool_env", "other_project_reads"):
        return title, lead, "", f"*What to do:* {risk['advice']}"
    if rule == "selected_file_disclosure":
        from .report import INJECTION
        return title, lead, INJECTION, f"*What to do:* {risk['advice']}"
    if rule == CLAUDE_RELEASE_ADVISORY.id:
        return title, lead, "", f"*What to do:* {risk['advice']}"
    if rule == CLAUDE_STARTUP.id:
        evidence = ("The permission mode Claude Code passed to the Stay Safe plugin."
                    if risk["entry"] == claude_startup.LIVE_BYPASS else "The launch options of this Claude Code session.")
        return title, lead, evidence, f"*What to do:* {risk['advice']}"
    if rule in (BACKGROUND_BYPASS.id, ACCEPT_EDITS.id):
        return title, lead, "", f"*What to do:* {risk['advice']}"
    if rule == MANAGED_SETTINGS_MODE.id:
        observed = ("Stay Safe uses the link's text for this check." if claude.MANAGED_LINK_OUTSIDE in risk["configured_evidence"]
                    else "Stay Safe checked the owner and mode of the file or folder.")
        return title, lead, f"{observed} The related incident involved changes to project settings.", f"*What to do:* {risk['advice']}"
    if rule in WINDOWS_MANAGED_RULES:
        observed = ("Stay Safe found policy keys in the user registry and checked the local source order."
                    if rule == USER_MANAGED_SETTINGS.id else "Stay Safe checked the file's presence by metadata.")
        return title, lead, observed, f"*What to do:* {risk['advice']}"
    if rule == "broad_workspace_trust":
        return title, lead, "Mitiga reported a trust mark recorded for a project before it was cloned.", f"*What to do:* {risk['advice']}"
    if rule == "startup_connection":
        return title, lead, STARTUP_HOW, f"*What to do:* {risk['advice']}"
    if rule == SHELL_PREFIX.id:
        return (title, f"**{risk['_subject']} in {path}.** {lead}",
                "A reported incident involved commands forwarded beyond a sandbox.", f"*What to do:* {risk['advice']}")
    if rule == MODEL_GATEWAY.id:
        if "_launch_location" in risk:
            return title, lead, FINDINGS[rule]["how"], f"*What to do:* {risk['advice']}"
        return title, lead, FINDINGS[rule]["how"], f"*What to do:* {risk['advice']}\n\n*Change it:* Edit `env` in {path}."
    if rule == ALLOWED_DOMAINS.id:
        return title, f"Configured in {path}. {lead}", FINDINGS[rule]["how"], f"*What to do:* {risk['advice']}"
    if rule == MCP_PACKAGE_ADVISORY.id:
        return title, lead, "", f"*What to do:* {risk['advice']}"
    if rule in (KUBERNETES_MCP.id, MCP_READ_ONLY_WARNING.id):
        source = f"Configured in {path}." if rule == MCP_READ_ONLY_WARNING.id else ""
        return title, source, lead, f"*What to do:* {risk['advice']}"
    if rule in (PARENT_INSTRUCTION.id, GLOBAL_INSTRUCTIONS.id):
        advice = f"*What to do:* {risk['advice']}"
        if rule == GLOBAL_INSTRUCTIONS.id and change_reference:
            advice = f"*What to do:* Use {change_reference} {risk['_change_outcome']}"
        elif rule == GLOBAL_INSTRUCTIONS.id and not risk.get("_managed_advice"):
            settings = "$CLAUDE_CONFIG_DIR/settings.json" if os.environ.get("CLAUDE_CONFIG_DIR") else "~/.claude/settings.json"
            advice += (f"\n\n*Change it:* Edit `{settings}` and keep your existing rules."
                       "\n\n*Check:* Scan again to see whether the warning clears.")
        return title, lead, FINDINGS[rule]["how"], advice
    if rule == FORKED_SKILL_HOOKS.id:
        return title, lead, f"[Claude Code issue #120102]({FORKED_SKILL_REPORT})", f"*What to do:* {risk['advice']}"
    if rule in (EXTERNAL_IMPORT.id, HIDDEN_INSTRUCTION.id, UNREVIEWED_PROGRAM.id, PROJECT_LAUNCH.id, PROJECT_MEMORY.id):
        return title, lead, FINDINGS[rule]["how"], f"*What to do:* {risk['advice']}"
    if risk.get("_gemini_hook_signature"):
        return title, f"**{title}** {lead}", GEMINI_SIGNATURE_HISTORY, f"*What to do:* {risk['advice']}"
    if rule == "known_worm_hook":
        title, lead, how, step = worm_finding(risk, path, details, cloud)
        return title, lead, how, step + (f" {risk['check']}" if "check" in risk else "")
    reliance = risk.get("project_reliance")
    what = risk["advice"] if "advice" in risk else WHAT[rule, scope(risk)]
    if rule == "commands_without_prompts" and source_scope == "project":
        return (title, lead, FINDINGS[rule]["how"],
                "*What to do:* If the session uses bypass, change the setting or startup flag that selects it. "
                "Keep bypass only for work you intend to run unattended "
                "with access you control." + (f"\n\n{what}" if "advice" in risk else ""))
    if risk["entry"].startswith("plugin-") and ":monitors." in risk["entry"]:
        return (title, lead, FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            "*Check:* In the plugin's cached `monitors/monitors.json`, this monitor's `command` is what it runs."]))
    if risk["entry"].startswith("plugin-") and ":mcpServers." in risk["entry"]:
        location = claude.plugin_mcp_place(risk["entry"].partition(":")[0], "the plugin's cached ")
        return (title, lead, FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* In {location}, this server's `command` and `args` are what it runs."]))
    if rule == "computer_use":
        return (title, lead, FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* `enabledMcpServers` under this project's entry in `projects` in {path} lists `computer-use`, "
            "and `/mcp` in this project shows it as enabled."]))
    if risk["entry"].startswith(f"{LOCAL_MCP_SOURCE}:"):
        runs_what = ("`headersHelper` is the command it runs" if "`headersHelper`" in title
                     else "`command` and `args` are what it runs")
        return (title, lead, FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* Under this project's entry in `projects` in {path}, this server's {runs_what}. If it names a "
            "script, check that file too."]))
    if risk["entry"].startswith(f"{USER_MCP_SOURCE}:"):
        return (title, lead, FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* Under the top-level `mcpServers` in {path}, this server's `command` and `args` are what it "
            "runs. If they name a script, check that file too."]))
    if from_mcp_file(risk["entry"]):
        approval = lead
        startup = []
        if risk.get("_shared_project_approval"):
            startup.append(MCP_PROJECT_TRUST)
        if risk.get("_mcp_without_asking") or conditions.has_first(MCP_WITHOUT_ASKING):
            startup.append(MCP_WITHOUT_ASKING)
        if trust := risk.get("workspace_trust"):
            startup.append(trust)
        check = conditions.linked_check(startup, finding_number)
        return (title, approval, FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* In {path}, this server's `command` and `args` are what it runs. If they name a script, "
            "check that file too." + (" In a git repository, `git log -p -- .mcp.json` shows who changed it."
                                      if path == f"`{MCP_FILE}`" else "") + check]))
    how = FINDINGS[rule]["how"]
    if details is not None:
        what, change, check = hook_advice(rule, details, path)
        if "check" in risk:
            check += f" {risk['check']}"
        failure_note = conditions.hook_check(finding_number)
        check += failure_note
        if from_branch(rule, details, cloud):
            check += BRANCH_REVIEW
            if not details.get("managed_hook_block"):
                check += BRANCH_CHECK
        if rule == "configured_program":
            records = details["handlers"]
            decision = risk["_decision"]
            running = [record for record in records if runs(record)]
            if decision:
                _, what, permission = decision
                if permission and not hosted and "from_plugin" not in details:
                    if source_scope == "project" and not details.get("managed_hook_block"):
                        check += KEEP_COPY
                    check += conditions.first(KEEP_LIMIT.strip(), finding_number)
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
            return (title, lead, how,
                    "\n\n".join(filter(None, [f"*What to do:* {details['plugin_advice']}", change,
                                                 f"*Check:*{failure_note}" if failure_note else ""])))
    elif rule == "configured_program":
        name = risk["entry"].partition(":")[2]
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
            check = (f"*Check:* Read the `command` field in each connection under `sshHostCommands` in {path}. "
                     "If it calls a script, read that script before you trust it.")
        if PROJECT in risk["configured_evidence"]:
            check += " In a git repository, `git log -p -- .claude/` shows who changed the settings and scripts there."
        if name in COMMAND_MESSAGES and not cloud:
            _, command, trigger = helper_words(name, source_scope)
            advice = (f"*What to do:* If someone changes that command, {trigger} could run code you didn’t intend. "
                      f"To stop using {command}, remove `{name}` from {path}.")
            cost = {"apiKeyHelper": "Check that you have another way to authenticate before removing it.",
                    "fileSuggestion": "Removing it gives up the custom file suggestions this command supplies.",
                    "statusLine": "Removing it gives up the status display this command supplies."}[name]
            return title, lead, FINDINGS[rule]["how"], f"{advice} {cost}\n\n{check}"
    elif rule == PEERS.id:
        change = "*Change it:* Add one of these settings. Keep any existing entries."
        version = "" if risk.get("_version_covered") else "Run `claude --version`. "
        check = (f"*Check:* {version}Unchecked in managed policy and `--settings`: "
                 "`crossSessionInbound` and `autoMode.classifyAllShell`.")
    elif rule in (INSTRUCTED_PUSHES.id, INSTRUCTED_DATABASE.id, *CONFIRMATION_INSTRUCTION_RULES):
        rule_word = "rules" if rule == INSTRUCTED_CONFIRMATION.id else "rule"
        change = (f"*Change it:* Add the {rule_word} to `permissions.ask` in `.claude/settings.json` to cover everyone who uses "
                  "this project, or in your user settings to cover every project. Keep any existing entries.")
        check = ("*Check:* Review `permissions.ask` and `permissions.deny` in your settings files, then scan again. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can also hold rules stay-safe "
                 "doesn't read.")
        if rule == INSTRUCTED_DATABASE.id and ENV_UNSURE in lead:
            change = "*Change it:* Edit a settings file only when your check finds a rule missing."
    elif rule == INSTRUCTED_ENV_READS.id:
        change = ("*Change it:* Add the settings to `.claude/settings.json` to cover everyone who uses this project. "
                  "Keep any existing entries.")
        check = ("*Check:* Review `permissions.deny` and `sandbox` in your settings files, then scan again. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can also hold settings stay-safe "
                 "doesn't read.")
        if "`sandbox.filesystem.disabled`" in risk["advice"] or "`sandbox.filesystem.allowRead`" in risk["advice"]:
            change = "*Change it:* Check the file that sets the sandbox exception, including managed policy."
        elif ENV_UNSURE in risk["explanation"]:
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
        check = ("*Check:* Unchecked in managed policy and `--settings`: "
                 "`strictAllowlist` and `allowManagedDomainsOnly`.")
    elif rule == CREDENTIALS.id:
        change = f"*Change it:* Edit `env` in {path}. Keep the entries you still need."
        check = (f"*Check:* Look at the names under `env` in {path}. Other settings files, managed settings and your "
                 "shell can also set variables; this finding covers only this file.")
    elif rule in (SOCKETS.id, UNIX_SOCKET.id):
        change = f"*Change it:* Edit `sandbox.network` in {path}. Keep any other entries."
        check = (f"*Check:* Look at `allowUnixSockets` and `allowAllUnixSockets` under `sandbox.network` in {path}, "
                 "then scan again. Other settings files, `--settings` and managed settings can add sockets too.")
    elif rule in (EXCLUDED_COMMANDS.id, BROAD_WRITES.id):
        return title, lead, how, "\n\n".join([
            f"*What to do:* {what}",
            f"*Check:* Review {risk['exception_locations']} locally, then scan again."])
    elif rule == FALLBACK.id:
        if risk.get("_managed_advice"):
            return title, lead, how, f"*What to do:* {risk['advice']}"
        change = (f"*Change it:* `sandbox` in {path}, or ask Claude Code: \"Edit {path} to set "
                  "`sandbox.failIfUnavailable` to `true`; show only what you change.\"")
        check = (f"*Check:* Look for `failIfUnavailable` under `sandbox` in {path}. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can also set it.")
    elif rule in (PROCESSES.id, PUSHES.id, DELETES.id, PLUGIN_INSTALLS.id):
        if rule == PUSHES.id:
            if not risk["incidents"]:
                how = ""
            elif risk["incidents"] == ["I64"]:
                how = f"A user reported that {AUTO_MODE_DEPLOY}"
        if risk.get("_managed_advice"):
            return title, lead, how, f"*What to do:* {what}"
        if change_reference and rule != PROCESSES.id:
            what = f"Follow {change_reference}. {risk['_change_outcome']}"
            change, check = None, None
        else:
            fields = "`permissions.ask`"
            if risk.get("_process_deny"):
                fields = "`permissions.deny` and `permissions.ask`" if risk["_process_ask"] else "`permissions.deny`"
            change = f"*Change it:* Edit {fields} in {path}. Keep any existing entries."
            check = f"*Check:* Review `permissions.ask` and `permissions.deny` in {path}, then scan again."
    elif rule == READS:
        for note in risk["_conditions"]:
            conditions.add("read", note, (finding_number, risk["entry"].partition(":")[0]))
        if risk.get("_managed_advice"):
            return title, lead, how, f"*What to do:* {risk['advice']}"
        path = sandbox_edit_path or path
        change = f"*Change it:* Use {change_reference} in {path}."
        what = ("With this fix, the sandbox applies `Read` deny rules to commands (Windows: WSL2 only), "
                "and Claude Code can't retry outside it or start without it.")
        check = (f"*Check:* Look for `enabled` and `allowUnsandboxedCommands` under `sandbox` in {path}. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can change them."
                 + (f" {risk['check']}" if "check" in risk else ""))
    elif rule == "commands_without_prompts":
        change = (f"*Change it:* `permissions.defaultMode` in {path}, or ask Claude Code: \"Edit {path} to set "
                  f"`permissions.defaultMode` to `default`; show only what you change.\"")
        if "advice" in risk:
            change = None
        if source_scope is None:
            what = ("Check which settings file this snapshot represents and which Claude Code version you use. "
                    "If this file can select bypass mode, set `permissions.defaultMode` to `default` here "
                    "to stop requesting bypass. Separate rules can still allow actions without asking.")
            change = "*Change it:* If another setting or startup flag selects bypass, change that source."
        check = (f"*Check:* Look for `defaultMode` under `permissions` in {path}. A `--permission-mode` flag or "
                 "managed settings can still choose another mode.")
    elif source_scope == "managed" and (risk.get("_keychain") or risk.get("_managed_advice")):
        return title, lead, how, f"*What to do:* {what} Review rule {number} in `permissions.allow` in {path}."
    elif claude.credential_note(risk["configured_evidence"]):
        what = f"Check rule {number} in `permissions.allow` in {path} privately."
        return title, lead, FINDINGS[rule]["how"], f"*What to do:* {what}"
    else:
        change, check = approval_edit(number, path)
    if reliance:
        lead += f" {reliance}"
        how += f" {RELIANCE_HOW}"
    return (title, lead, how,
            "\n\n".join(part for part in (f"*What to do:* {what}", change, check) if part is not None))
