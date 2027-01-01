import re

from . import claude, mcp_read_only
from .claude import (
    PROJECT_BYPASS_END, DOTTED, cached_folder, COLON_TEXT, decides, ECOSYSTEM_NAMES, list_plugin_bin, MCP_ASKS, MCP_SERVER_GAPS,
    OUTSIDE_CACHE, plugin_label, PLUGIN_MCP_HELPER, PLUGIN_WITHHELD, project_record, read_plugin_hooks,
    read_plugin_manifest, read_plugin_mcp, read_plugin_monitors, RECORD_FILE, resolve, unread_origin, without_trailing_slash,
)
from .mcp_read_only import KUBECONFIG_EVIDENCE, KUBECONFIG_TOOL
from pathlib import Path
from .claude_report_context import PROJECT_FOLDER_GAP, series
from .claude_report_hooks import disabled_hook
from .claude_report_sandbox import unread_settings


MCP_WITHOUT_ASKING = ("`claude -p`, the Agent SDK and cloud sessions start the servers in `.mcp.json` without asking, "
                      "approved or not. The SDK loads these servers only when `settingSources` includes project settings.")
MCP_SERVER_PATTERNS = {key: re.compile(re.escape(text).replace(re.escape("{}"), "(.+)"))
                       for key, text in {**MCP_SERVER_GAPS, "plugin_helper": PLUGIN_MCP_HELPER}.items()}
MCP_DECISION = re.compile(r"(rejected|approved) by (\w+) in (\S+)")
MCP_TOGGLE = re.compile(r"\b(enabledMcpServers|disabledMcpServers) in ([^\s,]+)")
WORDS = {"default": "`default` (asks before most actions)", "manual": "`manual` (asks before most actions)",
         "acceptEdits": "`acceptEdits` (accepts file edits without asking)",
         "plan": "`plan` (holds file edits until you approve the plan; shell commands can still change files)",
         "auto": "`auto` (a classifier decides what runs without asking)",
         "dontAsk": "`dontAsk` (refuses anything that would ask)",
         "bypassPermissions": "`bypassPermissions` (skips permission prompts)",
         "false (default)": "off (Claude Code's default)", "true": "on", "false": "off", "absent": "none found",
         "broad: every command": "every command", "every address": "every address",
         "addresses withheld": "some addresses (left out)",
         claude.HTTP_LIST_BLOCK: claude.HTTP_LIST_BLOCK.replace("allowedHttpHookUrls", "`allowedHttpHookUrls`"),
         COLON_TEXT: "Claude Code reads its `:*` as text"}


def mcp_advice(entry, user_file):
    label = entry["name"].partition(".")[2]
    example = f' For example, `"disabledMcpjsonServers": ["{label}"]`.' if not label.startswith("#") else ""
    return (f"To stop Claude Code starting this server in every kind of session, add its name to "
            f"`disabledMcpjsonServers` in `{user_file}` using a text editor.{example} Keep it if you use its tools "
            "and trust what it runs.")


MCP_OVERRIDDEN = ("Claude Code checks deny and ask rules before allow rules, so this allow rule has no effect while "
                  "that rule stays.")


def mcp_overridden(observations):
    return any(note.startswith("blocked by ") or note.endswith((" asks first", " asks first" + ASK_GRANTED_NOTE))
               for note in observations)


ASK_GRANTED = ", unless a `PermissionRequest` hook grants the permission first"
ASK_GRANTED_NOTE = " unless a PermissionRequest hook grants it"
GRANT_FOUND = " stay-safe found such a hook."
GRANT_LOCAL = " `.claude/settings.local.json`, which stay-safe didn't read, can add one."


def granting_hook(entry, match="mcp_match"):
    return entry["kind"] == "hook" and not disabled_hook(entry) and any(
        record["event"] == "PermissionRequest" and decides(record) and record.get(match, True)
        for record in entry["facts"].get("handlers", ()))


def mcp_allow_text(facts, granted=(False, ""), dont_ask=False):
    number, server, tool = facts["number"], facts["server"], facts["tool"]
    competing = facts["competing"]
    full = next((rule for rule in competing if rule[3] == "all"), None)
    if full:
        key, position, shown, _ = full
        effect = "blocks" if key == "deny" else "makes Claude Code ask before"
        kept = "keep these tools blocked" if key == "deny" else "keep Claude Code asking"
        lifted = "lifting the block" if key == "deny" else "changing that"
        if dont_ask and key == "ask":
            return (f"Rule {position} in `permissions.ask`{shown} takes priority over MCP allow rule {number}.",
                    f"Remove rule {number} from `permissions.allow` to withdraw the approval.")
        unless = ASK_GRANTED + "." + grant_reasons(granted) if key == "ask" and any(granted) else "."
        return (f"Rule {position} in `permissions.{key}`{shown} {effect} the MCP tools that allow rule {number} covers"
                + unless,
                f"Leave rule {position} in `permissions.{key}` to {kept}. You can remove rule {number} from "
                f"`permissions.allow` without {lifted}.")
    if facts["every"]:
        lead = (f"This file lets Claude Code use every tool on the `{server}` MCP server without asking." if server else
                "This file lets Claude Code use every tool on an MCP server without asking. stay-safe withheld the "
                "server's name.")
        example = f", such as `mcp__{server}__<tool>`" if server else ""
        advice = (f"Move tools that can write or delete data to `permissions.ask`{example}, or replace this rule "
                  "with rules for the read-only tools you use.")
    else:
        lead = (f"This file lets Claude Code use the `{tool}` tool on the `{server}` MCP server without asking."
                if server else "This file lets Claude Code use one MCP tool without asking. stay-safe withheld its name.")
        advice = f"If this tool can write or delete data, move rule {number} from `permissions.allow` to `permissions.ask`."
    for key, position, shown, reach in competing:
        if reach == "some":
            effect = "blocks" if key == "deny" else "makes Claude Code ask before"
            if dont_ask and key == "ask":
                effect = "takes priority for"
            unless = ASK_GRANTED if key == "ask" and any(granted) and not dont_ask else ""
            lead += f" Rule {position} in `permissions.{key}`{shown} {effect} some of these tools{unless}."
    unchecked = [f"rule {position} in `permissions.{key}`" for key, position, _, reach in competing
                 if reach == "unchecked"]
    if unchecked:
        lead += f" stay-safe didn't check whether {series(unchecked, ' and ')} match these tools."
    if any(key == "ask" and reach == "some" for key, _, _, reach in competing):
        lead += grant_reasons(granted)
    return lead, advice


def grant_reasons(granted):
    found, local = granted
    return (GRANT_FOUND if found else "") + local


def granted_note(note):
    if note.startswith("ask rule ") and note.endswith((" asks first", " asks before some of these tools")):
        return note + ASK_GRANTED_NOTE
    return note


MCP_ASKS_CORE = "asks you before starting it"
MCP_ASKS_YOU = f"An interactive session {MCP_ASKS_CORE}."
FLAG_BYPASS = "start Claude Code with `--dangerously-skip-permissions` and enter bypass mode"
MCP_EXCEPTIONS = {
    "user bypass": (", except in bypass mode with `skipDangerousModePermissionPrompt` on, as your user settings set it",
                    ", except in bypass mode with skipDangerousModePermissionPrompt on"),
    "unread bypass": (" unless the bypass mode your user settings select, with `skipDangerousModePermissionPrompt` "
                      "on, applies here. stay-safe couldn't read every setting that decides this",
                      " unless bypass mode with skipDangerousModePermissionPrompt on applies, which stay-safe couldn't "
                      "fully check"),
    "project bypass": (f", except before v{DOTTED % PROJECT_BYPASS_END} in the bypass mode your project's settings select, with "
                       "`skipDangerousModePermissionPrompt` on, as your user settings set it",
                       f", except before v{DOTTED % PROJECT_BYPASS_END} in the bypass mode the project selects with "
                       "skipDangerousModePermissionPrompt on")}
PROJECT_FOLDER_NAME = "a settings file in the project's `.claude` folder"


def mcp_exception(user_bypass, unread, entries, scopes):
    if user_bypass:
        return "user bypass"
    if unread:
        return "unread bypass"
    users = [source for source, scope in scopes.items() if scope == "user"]
    projects = [source for source, scope in scopes.items() if scope == "project"]
    skips = any(entries.get(f"{source}:skipDangerousModePermissionPrompt", {}).get("observations") == ["true"]
                for source in users)
    user_bypass_mode = any(entries.get(f"{source}:permissions.defaultMode", {}).get("observations", [None])[0]
                           == "bypassPermissions" for source in users)
    project_bypass = any(entries.get(f"{source}:permissions.defaultMode", {}).get("observations", [None])[0]
                         == "bypassPermissions" for source in projects)
    if skips and project_bypass and not user_bypass_mode and not bypass_turned_off(entries, scopes):
        return "project bypass"
    return None


def bypass_turned_off(entries, scopes):
    return any((entry := entries.get(f"{source}:permissions.{claude.BYPASS_DISABLE}"))
               and not entry.get("state_note") for source in scopes)


def mcp_unread_names(discovered_files, gaps, sources_read):
    if not discovered_files:
        return []
    names = [f"`{name}`" for name in unread_settings(discovered_files, gaps, sources_read)]
    return names + ([PROJECT_FOLDER_NAME] if PROJECT_FOLDER_GAP in gaps else [])


def mcp_asks_wording(exception, unread_names, bypass_off, flag_bypass, *, uncertain_acceptance=False):
    suffix, note = MCP_EXCEPTIONS.get(exception, ("", ""))
    if flag_bypass:
        join = ", or " if exception else ", except "
        condition = f"after you trust the folder if you {FLAG_BYPASS}"
        if uncertain_acceptance:
            condition += " and Claude Code loads the saved acceptance"
        suffix += join + condition
        note += join + condition.replace("`", "")
    if not unread_names:
        return (f"{MCP_ASKS_CORE}{suffix}.", note) if suffix else (None, None)
    files = series(unread_names, " or ")
    if not suffix:
        verb = "approves it" if bypass_off else "approves it or selects bypass mode"
        return (f"{MCP_ASKS_CORE} unless {files}, which stay-safe didn't read, {verb}.",
                f" unless a settings file stay-safe didn't read {verb}")
    also = f"{files[0].upper()}{files[1:]}, which stay-safe didn't read, can also approve it or select bypass mode."
    if exception != "unread bypass":
        note += ", or when a settings file stay-safe didn't read approves it or selects bypass mode"
    return f"{MCP_ASKS_CORE}{suffix}. {also}", note


def asks_note(item, note):
    if item == MCP_ASKS or item.startswith("approved by enableAllProjectMcpServers") and item.endswith(", then asks first"):
        return item + note
    return item


PIN_MEANS = {"exact": "", "range or tag": ", so a session may fetch a newer version that matches it",
             "none": ", so each session may fetch whatever version the registry has"}


def package_sentence(tool):
    if tool is None:
        return ""
    if tool["ecosystem"] == "remote":
        return f" Its tool ID is `{tool['id']}`."
    pin = f"pin `{tool['pin']}`{PIN_MEANS[tool['pin']]}."
    if tool["id"]:
        return f" Its tool ID is `{tool['id']}`, {pin}"
    return f" Its {ECOSYSTEM_NAMES[tool['ecosystem']]} package is withheld, {pin}"


MCP_AFTER_TRUST = ", so once you trust this folder, an interactive session starts it without asking."
MCP_PROJECT_TRUST = "When you trust this folder, an interactive session starts the servers your project approves without asking."


def mcp_headline(facts):
    label = facts["mcp_label"]
    subject = f"The `{label}` MCP server" if facts["mcp_named"] else f"MCP server {label}"
    program = facts["mcp_program"]
    starts = f"starts `{program}`" if program else "starts a program"
    title = f"{subject} in `{facts['mcp_file']}` {starts} on your computer."
    approval = facts["mcp_approval"]
    if approval is None:
        return title, MCP_ASKS_YOU
    setting, file, project, overriding = approval
    if overriding:
        return title, (f"`{setting}` in `{file}` approves it until you trust this folder. Once you do, `false` in "
                       f"`{overriding}` takes over, and an interactive session asks you before starting it.")
    startup = MCP_AFTER_TRUST if project else ", so an interactive session starts it without asking."
    return title, f"`{setting}` in `{file}` approves it{startup}"


STARTED_MONITOR = ("Turning the plugin off doesn't stop a monitor that is already running; it stops when that session "
                   "ends, so exit any Claude Code session that is running.")
MONITOR_EXECUTION = ("Claude Code runs its command in the background with your user permissions and outside the "
                     "sandbox until the session ends, and what it prints reaches Claude. It doesn't start in "
                     "`claude -p` runs.")
MONITOR_RUNS = f"{MONITOR_EXECUTION} Managed settings can stop monitors from plugins they don't force-enable."
MONITOR_IF_ALLOWED = f"When policy allows it, {MONITOR_EXECUTION}"


def monitor_headline(facts):
    name = facts["monitor_name"]
    who = f"the `{name}` monitor" if name else f"monitor {facts['monitor_position']}"
    skill = facts["monitor_skill"]
    when = ("at session start" if not facts["monitor_on_skill"] else
            f"the first time the `{skill}` skill runs" if skill else "the first time a skill runs")
    subject = f"The cached monitors file of {facts['from_plugin']}"
    if facts.get("managed_hook_block"):
        return f"{subject} configures {who} to start {when}.", MONITOR_IF_ALLOWED
    return f"{subject} starts {who} {when}.", MONITOR_RUNS


PLUGIN_MCP_STARTS = ("Claude Code starts it automatically while the plugin is on, even when `disableAllHooks` is "
                     "`true`. A `/mcp` toggle can turn it off for one project.")


def plugin_mcp_headline(facts, source):
    label = facts["mcp_label"]
    subject = f"The `{label}` MCP server" if facts["mcp_named"] else f"MCP server {label}"
    program = facts["mcp_program"]
    starts = f"starts `{program}`" if program else "starts a program"
    location = claude.plugin_mcp_place(source, "the cached ")
    title = f"{subject} in {location} of {facts['from_plugin']} {starts} on your computer."
    return title, PLUGIN_MCP_STARTS


USER_MCP_LOADS = ("{} records it, and Claude Code loads user-scope servers with no approval step. A `/mcp` toggle "
                  "can turn it off for one project.")


def user_mcp_headline(facts):
    label, file = facts["mcp_label"], facts["user_scope"]
    subject = f"The `{label}` MCP server" if facts["mcp_named"] else f"MCP server {label}"
    program = facts["mcp_program"]
    starts = f"starts `{program}`" if program else "starts a program"
    return (f"{subject} at user scope in `{file}` {starts} on your computer in every project.",
            USER_MCP_LOADS.format(f"`{file}`"))


def user_mcp_advice(facts):
    name = facts["mcp_label"] if facts["mcp_named"] else "<name>"
    return (f"Keep it if you use its tools and trust what it runs. To remove it, run "
            f"`claude mcp remove {name} --scope user`" + ("." if facts["mcp_named"] else
                                                          ", with the server's name in place of `<name>`."))


LOCAL_MCP_LOADS = ("{} records it, and Claude Code loads local-scope servers with no approval step. A `/mcp` toggle "
                   "can turn it off for this project.")


def local_mcp_headline(facts):
    label, file = facts["mcp_label"], facts["local_scope"]
    subject = (f"The `{label}` MCP server" if facts["mcp_named"] else f"MCP server {label}") + \
        f" at local scope for this project in `{file}`"
    loads = LOCAL_MCP_LOADS.format(f"`{file}`")
    if facts["mcp_helper"]:
        return (f"{subject} sets a `headersHelper` that Claude Code runs on your computer when it connects, once "
                "this folder is trusted.", f"stay-safe withheld the command. {loads}")
    program = facts["mcp_program"]
    starts = f"starts `{program}`" if program else "starts a program"
    return f"{subject} {starts} on your computer in this project.", loads


def local_mcp_advice(facts):
    name = facts["mcp_label"] if facts["mcp_named"] else "<name>"
    return (f"Keep it if you use its tools and trust what it runs. To remove it, run "
            f"`claude mcp remove {name} --scope local` in this project" + ("." if facts["mcp_named"] else
                                                                            ", with the server's name in place of "
                                                                            "`<name>`."))


NPM_LOOKALIKE_SCOPES = {"@anthropic": ("Anthropic", "@anthropic-ai"), "@context7": ("Context7", "@upstash")}


def kubernetes_mcp_messages(facts, denies):
    server = claude.mcp_tool_name(facts["mcp_toggle_name"])
    subject = f"the `{facts['mcp_label']}` Kubernetes MCP server" if facts["mcp_named"] else "a Kubernetes MCP server"
    evidence = KUBECONFIG_EVIDENCE
    if any(claude.mcp_reach(deny, (server, KUBECONFIG_TOOL)) == "all" for deny in denies):
        return (f"A configured rule in `permissions.deny` already covers `{KUBECONFIG_TOOL}` on {subject}. {evidence}",
                "Keep the matching deny rule in the settings Claude Code loads for this project.")
    target = server if facts["mcp_named"] else "<server>"
    rule = f"mcp__{target}__{KUBECONFIG_TOOL}"
    if "__" in target or target.endswith("_"):
        rule = f"mcp__{target}__*"
    return (f"The `{KUBECONFIG_TOOL}` tool on {subject} can expose kubeconfig credentials even in read-only mode "
            f"when the `config` toolset enables it. {evidence}",
            f"Add `{rule}` to `permissions.deny`, turn off the `config` toolset, and give the server a kubeconfig "
            "for an identity with read-only cluster permissions.")


def mcp_finding_text(entry, plugin_home):
    facts = entry["facts"]
    if "local_scope" in facts:
        title, details = local_mcp_headline(facts)
        advice = local_mcp_advice(facts)
    elif "user_scope" in facts:
        title, details = user_mcp_headline(facts)
        advice = user_mcp_advice(facts)
    elif "from_plugin" in facts:
        title, details = plugin_mcp_headline(facts, entry["source"])
        advice = facts["plugin_advice"]
    else:
        title, details = mcp_headline(facts)
        advice = mcp_advice(entry, f"{plugin_home[1]}/settings.json")

    tool = facts.get("mcp_tool")
    package_details = package_sentence(tool)
    if tool and tool["ecosystem"] == "npm" and tool["pin"] != "exact" and tool["package"]:
        package = tool["package"]
        scope = package.partition("/")[0]
        if scope in NPM_LOOKALIKE_SCOPES:
            vendor, documented_scope = NPM_LOOKALIKE_SCOPES[scope]
            if facts["mcp_credential_configured"]:
                package_details += " Check before running. This server has a credential configured."
            package_details += f" The npm scope `{scope}` for `{package}` may belong to someone else."
            advice = (f"Check {vendor}’s documented package (scope `{documented_scope}`), "
                      f"then pin a reviewed version to limit future changes. {advice}")
    if read_only := entry.get("read_only"):
        details = f"{details} {mcp_read_only.markdown(read_only)}"
    return title, f"{package_details.strip()} {details}".strip(), advice


def match_installs(turned_on, records, home, label, origins):
    try:
        folder = without_trailing_slash(str(Path(".").resolve(strict=True)))
    except OSError:
        folder = None
    problems = []
    for entry in turned_on:
        plugin = entry["facts"]["plugin"]
        found = records.get(plugin, [])
        if found is None:
            continue
        if problem := unread_origin(plugin, origins):
            problems.append(problem)
            continue
        record, problem = project_record(found, folder, plugin, f"{label}/{RECORD_FILE}")
        entry["facts"]["install_record"] = record
        if record:
            entry["facts"]["install_folder"] = cached_folder(record["installPath"], home)
            if entry["facts"]["install_folder"] is None:
                problem = OUTSIDE_CACHE.format(plugin_label(plugin), label)
        if problem:
            problems.append(problem)
    return list(dict.fromkeys(problems))


def plugin_advice(plugin, label, file):
    if label == PLUGIN_WITHHELD:
        change = f"set the plugin's entry under `enabledPlugins` to `false` in `{file}`."
    else:
        change = f'set `"{plugin}": false` under `enabledPlugins` in `{file}`.'
    return (f"Keep this plugin on if you trust what it does. To turn it off, {change} "
            "If the plugin still loads, check which settings enable it.")


def plugin_hooks(turned_on, entries, files, scopes, coverage, http_inputs, settings_that_may_not_load, skill_roots, inputs):
    found, gaps, labels = [], [], {}
    readable = [entry for entry in turned_on if entry["facts"].get("install_folder")]
    flags = [entry for entry in entries if "disable_all_hooks" in entry["facts"]]
    off = None
    if flags and flags[-1]["facts"]["disable_all_hooks"] is True and flags[-1]["source"] not in settings_that_may_not_load:
        off = flags[-1]["source"]
    for number, entry in enumerate(readable, 1):
        source, plugin = f"plugin-{number}", entry["facts"]["plugin"]
        folder = entry["facts"]["install_folder"]
        skill_roots.append((folder, source, plugin_label(plugin)))
        manifest_read = read_plugin_manifest(folder, inputs.add(f"{source}/.claude-plugin/plugin.json"))
        hooks, missing = read_plugin_hooks(folder, source, plugin, off, http_inputs=http_inputs,
                                           plugin_facts=entry["facts"], manifest_read=manifest_read,
                                           outcome=inputs.add(f"{source}/hooks/hooks.json"))
        advice = plugin_advice(plugin, plugin_label(plugin), files[entry["source"]])
        for hook in hooks:
            hook["facts"]["plugin_advice"] = advice
            hook["facts"]["hook_launch_root"] = folder
            hook["facts"]["from_project"] = scopes.get(entry["source"]) == "project"
        servers, unread, server_files = read_plugin_mcp(folder, f"{source}-mcp", plugin, coverage, manifest_read, inputs)
        for server in servers:
            server["facts"]["plugin_advice"] = advice
        monitors, skipped = read_plugin_monitors(folder, f"{source}-monitors", plugin, manifest_read,
                                                inputs.add(f"{source}/monitors/monitors.json"))
        for monitor in monitors:
            monitor["facts"]["plugin_advice"] = f"{advice} {STARTED_MONITOR}"
        for trigger in hooks + monitors:
            trigger["facts"]["plugin_id"] = plugin
        programs, unlisted = list_plugin_bin(folder, f"{source}-bin", plugin, inputs.add(f"{source}/bin"))
        additions = hooks + servers + monitors + programs
        for addition in additions:
            addition["facts"]["plugin_settings_source"] = entry["source"]
        found.extend(additions)
        gaps.extend(missing + unread + skipped + unlisted)
        copy = f"(cached copy of {plugin_label(plugin).removeprefix('the plugin ').strip('`')})"
        if hooks or missing:
            labels[source] = f"hooks/hooks.json {copy}"
        labels.update({origin: f"{file} {copy}" for origin, file in server_files.items()})
        if monitors or skipped:
            labels[f"{source}-monitors"] = f"monitors/monitors.json {copy}"
        if programs or unlisted:
            labels[f"{source}-bin"] = f"bin/ {copy}"
    switches = [entry for entry in entries if "disable_all_hooks" in entry["facts"]]
    gaps.extend(resolve([*switches, *found], True, http_inputs=http_inputs,
                        settings_that_may_not_load=settings_that_may_not_load))
    return found, gaps, labels
