import os
import re
import sys
from pathlib import Path, PureWindowsPath

from . import approval_decision as answers
from . import claude_env, claude_web, disclosure, message_text, other_projects
from .selected_file import absolute
from .save import quote_path
from . import chalkbadger_data, claude, claude_asks, claude_decisions, claude_instruction_state, claude_launcher, claude_skills, claude_startup, financial_services, mcp_advisories, mcp_read_only, mcp_read_only_warnings
from .claude import (
    AUTO_ELIGIBLE, DOTTED, AUTO_APPROVAL_UNSET, AUTO_MODE_GAP, BUILT_IN_MCP, COLON_TEXT, DISABLE_AUTO_GAP,
    GLOBAL_CONFIG_SOURCE, hook_notes, install_records, LOCAL_MCP_SOURCE, MCP_FILE, McpCoverage,
    MISSING_FILE_MODE, PLUGIN_CACHE_SET, read_file, read_global_config, read_mcp_json, resolve, resolve_mcp,
    TRUST_KEY, TRUST_SOURCE, USER_MCP_SOURCE,
)
from .instructions import (
    HIDDEN_TEXT_ADVICE, INSTRUCTION_SOURCE, OTHER_INSTRUCTIONS, RECOGNIZED, read_instruction, unreviewed_program_explanation, within,
)
from .claims import secrets, skills
from .claims.secrets import CREDENTIALS
from .claims.skills import FORKED_SKILL_HOOKS
from .model_shell import MODEL_CREDENTIALS
from .project_launches import (
    AUTO_SCRIPT_SCOPE, GEMINI_SETTINGS, LAUNCH_ACCESS, RESTORED_SCRIPT_ALLOWANCE, SCRIPT_ALLOWANCE, ScriptReferences,
    describe_gemini_signature, describe_launch, describe_launch_gateway, hook_launches, launch_entries,
)
from .launcher_guard import LOCAL_SETUP
from .provenance import (
    fingerprints, GAP, identify, INSTALLED, Inventory, MCP_READ_ONLY_CATALOG, read_catalog, REPOSITORY, ROOT, source_link,
)
from .rules import (
    RULE_SOURCES,
    ACCEPT_EDITS, ALLOWED_DOMAINS, BRANCH_INCIDENT, BROAD_WRITES, cite, CLAUDE_RELEASE_ADVISORY, CLAUDE_STARTUP, DELETES, evaluate,
    EXCLUDED_COMMANDS, EXTERNAL_IMPORT, FALLBACK, GLOBAL_INSTRUCTIONS, GOAL_INCIDENT, HIDDEN_INSTRUCTION,
    CONFIRMATION_INSTRUCTION_RULES, HOSTS, INSTRUCTED_DATABASE, INSTRUCTED_DELETES, INSTRUCTED_EDITS, INSTRUCTED_ENV_READS,
    INSTRUCTED_NETWORK, INSTRUCTED_PUSHES, KUBERNETES_MCP, MANAGED_SETTINGS_MODE, MCP_PACKAGE_ADVISORY, MCP_READ_ONLY_WARNING,
    MODEL_GATEWAY, MODEL_SHELL, PARENT_INSTRUCTION, PEERS, PLUGIN_INSTALLS, PROCESSES, PROJECT_LAUNCH, PROJECT_MEMORY, PUSHES,
    READ_TOOL_ENV, RELIANCE_INCIDENTS, SHELL_PREFIX, SOCKETS, UNIX_SOCKET, UNREVIEWED_PROGRAM,
)
from .claude_report_connections import (
    asks_note, bypass_turned_off, GRANT_LOCAL, granted_note, granting_hook, kubernetes_mcp_messages,
    match_installs, MCP_AFTER_TRUST, mcp_allow_text, MCP_ASKS_CORE, mcp_asks_wording, mcp_exception,
    mcp_overridden, MCP_OVERRIDDEN, MCP_PROJECT_TRUST,
    mcp_finding_text, mcp_unread_names, MCP_WITHOUT_ASKING, monitor_headline, plugin_hooks,
)
from .claude_report_context import (
    CHOOSE_MODE, DEFAULT_USER_SETTINGS_LOCATION, from_mcp_file, HARNESS, LOCAL_COPY_GAPS, LOCAL_GAPS,
    LOCAL_LOCATION_GAP, MISSING_FILE_KNOWN, MODE_OMITTED, PROJECT_FOLDER_GAP, PROJECT_LOCAL_GAP, ROOT_LOCAL_GAPS,
    LOCAL_HOOK_COMMAND, LOCAL_PLACES, PRIVATE_INCLUDED, PRIVATE_SKIPPED, series, SKIPPED_LOCAL_HOOK_NOTE, STARTING_FOLDER,
)
from .claude_report_finding_text import (
    blocked_allowance, blocked_elsewhere, COLON_EDIT, COMMAND_MESSAGES, competing_rule_note, DATABASE_INSTRUCTION,
    deny_headline, finding_sentences, heading_id, PUSH_SETTINGS_DETAIL, READS, scope, SCOPED_DENY, WHAT, WHY, WINDOWS_SANDBOX,
)
from .claude_report_findings import approval_edit, finding, headline, helper_words, sandbox_mode_change
from .claude_report_hooks import (
    effect_entries, from_branch, goal_loop_hooks, hook_coverage, hook_conditions, hook_finding_text,
    HOOK_FAILURE_RELEASE, keeps_working, LOCAL_FAILURE_CONTEXT, recommends_failure_block, SELECTED_WORM_GAP,
    SELECTED_WORM_STEP,
    explain_guard_limits, pretool_guards, warn_about_hook_ask, worm_headline, worm_run,
)
from .claude_report_opening import (
    approval_summary, change_location, changes_markdown, finding_target, group_claude_findings, GROUP_LABELS, grouped_changes,
    individual_change, NOTE, NPM_CACHE, SettingsProposal, SharedConditions,
)
from .claude_report_permissions import (
    FeaturePushes, auto_mode_risks, bash_ask_notes, bash_allowance_reminder, confirmation_mode, database_instruction_risks, env_instruction_risks,
    ENV_OBSERVED, fallback_risks, flag_bypass_setting, instruction_risks, layered_instruction_risks,
    read_tool_risks, subagent_launch_notes, SPENDING, UNREAD_LAUNCHES,
    edit_subject, LAYERED_KINDS, mode_omission, NO_ENV_OBSERVED, NO_PUSH_INSTRUCTION, peer_setup, project_reliance,
    write_limit_notes, saved_approval_title, selected_default_risks, SERVERS_BYPASS, SERVERS_UNASKED, SERVERS_UNREAD, subagent_workflow_advice, helper_decisions,
)
from .claude_report_sandbox import (
    allowed_domain_risks, configured_sandbox_exceptions, instruction_sandbox, known_sandbox_snapshots,
    project_place, protection_notes, sandbox_off_sources, sandbox_project_env, sandbox_read_blocks, sandbox_setting,
    socket_risks, unread_settings, whole_bash_deny,
)
from .claude_report_configuration import (
    auto_continue, AUTO_CONTINUE_ON, auto_memory, background_bypass_risk, CLOUD_CONTEXT, CLOUD_SCOPE, COMPUTER_USE_ADVICE, computer_use_headline,
    explain_workspace_trust, gap_blocks, INHERITED_CREDENTIALS_INCIDENT, INSTRUCTION_GAP, managed_access_risk,
    managed_path_label, MANAGED_HELPER_LIMIT, managed_policy_markdown, managed_policy_report, managed_settings_readers, MANAGED_POLICY_SCOPE,
    MCP_HIGHER_PARENTS_UNCHECKED, MCP_PARENT_GAP, MCP_PARENT_UNCHECKED, MCP_PARENTS_UNKNOWN,
    memory_destination, named_gap, NO_SETTINGS_READ, NOT_CHECKED, parent_note, PEER_DELIVERY,
    PEER_HOLD_ADVICE, PROJECT_AUTO_EDIT, PROJECT_BYPASS, PROJECT_BYPASS_VERSION, project_memory_finding, PROJECT_SETTINGS_NOTE, resolved_memory_path, sandbox_mcp_scope,
    account_scope, account_advice, remote_control_choice, SCOPE, setup_line, startup_connection, UNLOADED_SETTINGS_NOTE, windows_managed_policy_risks,
    WINDOWS_MANAGED_POLICY_SCOPE, WINDOWS_MANAGED_RULES,
)


TERMINAL_MODES = {"plan": "Plan", "default": "Default", "manual": "Manual",
                  "acceptEdits": "Accept Edits", "dontAsk": "Don't Ask"}
BYPASS_ELSEWHERE = "User bypass can apply in VS Code or other projects."
AUTO_MCP_ADVICE = ("In auto mode, the classifier can approve MCP write tools without asking. "
                   "Add `mcp__<server>__<tool>` to `permissions.ask` for a tool that changes shared records, "
                   "using its full name from Claude Code.")
SETTINGS_MAY_NOT_LOAD = claude.NULL_PROXY_PORT_GAP


def github_servers(entries):
    servers = {}
    eligible = set()
    seen = set()
    for entry in entries:
        if entry["kind"] != "MCP server":
            continue
        server = claude.mcp_tool_name(entry["facts"]["mcp_toggle_name"])
        unique = server not in seen
        seen.add(server)
        if not unique:
            eligible.discard(server)
        if not entry["facts"]["mcp_named"]:
            continue
        tool = entry.get("tool", {})
        if (tool.get("id") == "remote:api.githubcopilot.com" or
                (tool.get("ecosystem"), tool.get("package")) in (
                    ("docker", "ghcr.io/github/github-mcp-server"), ("npm", "@modelcontextprotocol/server-github"))):
            name = entry["facts"]["mcp_label"]
            if (unique and not entry.get("state_note") and
                    entry.get("read_only", {}).get("status") in (None, "not_turned_on")):
                eligible.add(server)
            servers.setdefault(f"`{name}` (`mcp__{server}__<tool>`)", (server, entry["source"]))
    return servers, eligible


def github_write_advice(templates, prompted):
    servers = {label: source for label, (server, source) in templates.items() if server not in prompted}
    if prompted and not servers:
        return None, "Stay Safe sees server settings, not the tool list."
    if not servers:
        return None, ""
    advice = ("For GitHub MCP " + ", ".join(servers) +
              ", add each write tool to `permissions.ask`, replacing `<tool>` with its name from Claude Code. "
              "Stay Safe sees server settings, not the tool list.")
    return next(iter(servers.values())), advice


def hook_in_project(candidate, project):
    if ".." in candidate.parts or within(candidate, project):
        return True
    home = claude.user_home()
    if home is None or not home.is_absolute():
        return False
    for parent in (home, *home.parents):
        if parent != parent.parent and within(candidate, parent):
            try:
                return within(parent.resolve(strict=True) / candidate.relative_to(parent), project)
            except (OSError, RuntimeError):
                return False
    return False


def hook_launch_entries(hook, label, references, gaps, *, project=None, conditions=()):
    facts = hook["facts"]
    if facts.get("kind") != "command":
        return []
    roots = {}
    if project is not None:
        root, prefix = project
        roots["CLAUDE_PROJECT_DIR"] = root, prefix
    if plugin := facts.get("hook_launch_root"):
        roots["CLAUDE_PLUGIN_ROOT"] = plugin, hook["source"] + "/"
    hooks = []
    for handler in facts["handlers"]:
        if not (launch := handler.get("hook_launches")):
            continue
        _, detail = claude.hook_state(handler, facts.get("hook_switch", False))
        notes = list(conditions)
        if detail:
            notes.append(detail[0].upper() + detail[1:])
        if facts.get("project") or facts.get("from_project"):
            notes.append("Subject to project trust")
        if facts.get("from_plugin"):
            notes.append("Requires the plugin to be enabled")
        if hook.get("state_note"):
            notes.append(hook["state_note"].rstrip("."))
        event, group, position = (handler[key] for key in ("event", "group", "position"))
        key = f"`hooks.{event}` group {group}, hook {position}"
        matches, scripts = launch
        if matches:
            handler["recognized_launch"] = True
        if scripts:
            references.hook_handlers[hook["id"], key] = handler
        scoped = []
        for script in scripts:
            candidate = Path(script)
            if script.startswith("/") or PureWindowsPath(script).is_absolute():
                if project is None or not hook_in_project(candidate, project[0]):
                    continue
            scoped.append(script)
        hooks.append((key, matches, scoped, ". ".join(notes), roots))
    return hook_launches(hook["id"], label, hooks, references, gaps, private=facts.get("private", False))


def managed_hook_launches(documents, resolution, references, gaps, project, deciding=None):
    entries = []
    for position, document in enumerate(documents, 1):
        if not document.data or document.source == claude.MANAGED_MCP_SOURCE or "hooks" not in document.data:
            continue
        source = f"managed-hooks-{position}"
        reader = claude.SettingsReader(source)
        reader.add_hooks(document.data["hooks"])
        label = document.source if document.source in {"HKLM", "HKCU"} else document.path.name
        chosen = next((source for source in resolution.chosen if source.data.get("hooks") is document.data["hooks"]), None)
        if chosen is None and not resolution.uncertain:
            condition = "This managed hook block is overridden by the policy sources inspected"
        else:
            condition = f"Managed hook, if the {document.source} policy applies"
        effective = chosen.data if chosen is not None else document.data
        switch = claude.managed_boolean(effective.get("disableAllHooks"))
        if switch is None and "disableAllHooks" in effective:
            switch = "invalid"
        for hook in reader.entries:
            hook["facts"]["hook_switch"] = switch
            if deciding is not None and "handlers" in hook["facts"] and switch is not True:
                deciding[f"{label}:{hook['name']}"] = {"handlers": hook["facts"]["handlers"]}
            entries.extend(hook_launch_entries(hook, label, references, gaps, project=project, conditions=(condition,)))
    return entries


MANAGED_LABELS = {"drop-ins": "Managed drop-in folder",
                  "file": "managed-settings.json", "plist": "Claude Code managed preferences",
                  "HKLM": "HKLM managed settings", "HKCU": "HKCU managed settings",
                  claude.MANAGED_MCP_SOURCE: "managed-mcp.json"}
MANAGED_DROP_IN = "Managed drop-in {} (name withheld)"


def managed_settings_label(label):
    return (label in MANAGED_LABELS.values() and label != MANAGED_LABELS[claude.MANAGED_MCP_SOURCE]
            or re.fullmatch(re.escape(MANAGED_DROP_IN).replace(r"\{\}", r"\d+"), label) is not None)


def managed_sources(inputs, documents, windows, opened):
    labels = {}
    number = 0
    for document in documents:
        if document.source == "drop-ins" and document.path.name != claude.MANAGED_DROP_INS:
            number += 1
            label = MANAGED_DROP_IN.format(number)
        else:
            label = MANAGED_LABELS[document.source]
        labels[document.path] = label
        if document.gap:
            inputs.skipped(label, document.gap)
            if not windows and document.source == "file" and document.path.parent not in opened:
                inputs.skipped(MANAGED_LABELS[claude.MANAGED_MCP_SOURCE], document.gap)
        elif document.source == claude.MANAGED_MCP_SOURCE:
            inputs.skipped(label, "Only file metadata was checked.")
        else:
            inputs.add(label)
    return labels


def powershell_path(path):
    return "'" + re.sub("['‘’‚‛]", lambda match: match[0] * 2, path) + "'"


def local_copy_opening(gaps, command, launcher=None):
    places = [place for gap, place in LOCAL_PLACES.items() if gap in gaps]
    folder = series(places, " and the ")
    notice = f"{PRIVATE_SKIPPED} File in the {folder}: `.claude/settings.local.json`."
    if launcher and (launcher == "stay-safe" or launcher.startswith("uvx ")):
        return f"{notice} Run:\n\n`{launcher} {command}`\n\n"
    path = sys.executable if INSTALLED else str(ROOT / "stay_safe")
    windows = sys.platform == "win32"
    if not path.isprintable() or "`" in path or windows and (not sys.executable.isprintable() or "`" in sys.executable):
        return f"{notice} Rerun your scan with `{command}`.\n\n"
    if windows:
        target = "-m stay_safe" if INSTALLED else powershell_path(path)
        launcher = f"& {powershell_path(sys.executable)} -I -B {target}"
    else:
        home = os.environ.get("HOME", "").rstrip("/")
        quoted = next(('"$HOME"/' + quote_path(path[len(folder) + 1:]) for folder in (home, str(resolved_memory_path(Path(home))))
                       if home and path.startswith(folder + "/")), quote_path(path))
        launcher = f"{quoted} -I -B -m stay_safe" if INSTALLED else f"python3 -I -B {quoted}"
    return f"{notice} Run:\n\n`{launcher} {command}`\n\n"


def gateway_route(facts):
    endpoints = facts["endpoints"]
    proxy = facts["proxy_settings"]
    route = ""
    if endpoints:
        names = series([f"`{name}`" for name in endpoints])
        verb = "sets" if len(endpoints) == 1 else "set"
        route = f"{names} {verb} where Claude Code sends model requests. "
    if proxy:
        names = series([f"`{name}`" for name in proxy])
        route += f"With {names}, a project proxy could intercept model requests. A gateway or proxy can"
    else:
        route += "When that address is a gateway or proxy, it can"
    return route


def login_warnings(risks, paths, files):
    from .cli import tracked_settings
    from .report import count
    groups = {}
    for risk in risks:
        if risk["rule"] == "saved_approval" and (note := claude.credential_note(risk["configured_evidence"])):
            source = risk["entry"].partition(":")[0]
            groups.setdefault(source, {}).setdefault(note, []).append(risk)
    tracked = [source for source in groups if source in paths and tracked_settings(paths[source])]
    all_tracked = len(tracked) == len(groups) > 1
    lines, short = [], []
    total = 0
    for source, kinds in groups.items():
        label = files.get(source) or source
        if not all_tracked and len(tracked) > 1 and source in tracked:
            label = f"Git: {label}"
        known = len(kinds.get(claude.KNOWN_CREDENTIAL, ()))
        possible = len(kinds.get(claude.CREDENTIAL_NOTE, ()))
        verb = "contains" if known == 1 else "contain" if known else "may contain"
        extra = f", {possible} more may" if known and possible else ""
        short.append(f"{label}: {count(known or possible, 'rule', 'rules')} {verb} a login{extra}.")
        start = len(lines)
        for note, group in kinds.items():
            total += len(group)
            if len(group) > 1 and note == claude.KNOWN_CREDENTIAL:
                note = "contain a credential"
            lines.append(f"{label}: {count(len(group), 'rule', 'rules')} {note}.")
        first = next(iter(kinds.values()))[0]
        first["advice"] = ("Git: " if all_tracked else "") + " ".join(lines[start:])
        first["_login_advice"] = True
        if tracked and source == tracked[-1]:
            lines.append("Git tracks this file. Its logins may already be shared." if len(tracked) == 1 else
                         "Git tracks these files. Their logins may already be shared." if all_tracked else
                         "Logins in files marked Git may already be shared.")
            short.append(lines[-1])
            first["_export_notes"] = (*first.get("_export_notes", ()), lines[-1])
    if lines:
        advice = "Revoke logins with the issuer. Remove those allow rules by hand."
        lines.append(advice)
        short.append(advice)
        first["advice"] += " " + advice
    return total, lines, short


def selected_layers(readers, scopes, resolution):
    layers = claude_web.permission_layers(readers, scopes, resolution)[0]
    locked = bool(resolution and resolution.lock_source(claude.MANAGED_PERMISSION_RULES))
    return layers, locked


def selected_file_place(selected, plugin_home):
    cwd = absolute(".")
    user = plugin_home[0] if plugin_home and plugin_home[0] is not None else None
    home = claude.user_home()
    return (cwd + tuple(selected) if cwd else None, cwd, absolute(user) if user is not None else None,
            absolute(home) if home is not None else None)


def selected_file_result(place, readers, scopes, resolution, hosted, discovered_files, gaps, sources_read,
                         project_unread, may_not_load, implicit_auto, uncertain_mode, hooks):
    layers, locked = selected_layers(readers, scopes, resolution)
    web = claude_web.context(readers, scopes, resolution, hosted)[3]
    settings = {source: name for source, name in (discovered_files or {}).items() if source.startswith("settings-")}
    unread = bool(unread_settings(settings, gaps, sources_read) or project_unread
                  or (resolution and resolution.uncertain) or may_not_load)
    permissions = claude_web.permission_layers(readers, scopes, resolution)[1]
    approved = any(rule not in claude_web.FETCH and claude_decisions.limiting(rule, permissions) is None for rule in web)
    mode = disclosure.claude_mode(layers, implicit_auto, uncertain_mode)
    if hosted and mode == "dontAsk":
        mode = None
    item = disclosure.claude_result(layers, locked, *place, unread=unread, mode=mode, hooks=hooks,
                                    network_approved=approved, placed=[])
    return item, mode, unread, permissions


def other_project_items(others, place, readers, scopes, resolution, discovered_files, gaps, sources_read,
                        project_unread, may_not_load, implicit_auto, uncertain_mode, hooks, release, hosted):
    layers, locked = selected_layers(readers, scopes, resolution)
    trusted = selected_layers({k: r for k, r in readers.items() if k not in may_not_load}, scopes, resolution)[0]
    settings = {source: name for source, name in (discovered_files or {}).items() if source.startswith("settings-")}
    mode = disclosure.claude_mode(trusted, implicit_auto, uncertain_mode)
    unread = bool(unread_settings(settings, gaps, sources_read) or project_unread
                  or (resolution and resolution.uncertain) or mode not in disclosure.ASK_MODES or hosted and mode == "dontAsk")
    _, cwd, user, home = place
    folders = [cwd[:-1] + (name,) if cwd and len(cwd) > 1 else None for name in others]
    return [other_projects.claude_item(number, trusted, layers, locked, folder, cwd, user, home, unread, mode, hooks, release)
            for number, folder in enumerate(folders, 1)]


def inspect(paths, *, discovered=False, gaps=(), scopes=(), discovered_files=None, cloud=False,
            plugin_home=None, mcp_files=(), hosted=False, instructions=(), account_file=None,
            has_local=False, memory_project=None, unloaded_settings=(), skill_entries=(), skill_commands=(), skill_grants=(), project_entries=(),
            check_launcher=False, advisories=None, launch_references=None, sources=None, private_starts=None, fixing=False, private=None, rerun=None,
            selected=None, others=None):
    private = private or {}
    inputs = sources or Inventory()
    entries, gaps, sources_read = [*project_entries, *skill_entries], list(gaps), []
    references = launch_references if launch_references is not None else ScriptReferences(inputs.reader(read_instruction, "Referenced script"))
    http_inputs = claude.HttpHookInputs()
    project_unread = PROJECT_FOLDER_GAP in gaps
    scopes = list(scopes) + [None] * (len(paths) - len(scopes))
    catalog = read_catalog()
    read_only_bytes, read_only_catalog = mcp_read_only.load_catalog(gaps)
    hashes = fingerprints(catalog=catalog, snapshots={MCP_READ_ONLY_CATALOG: read_only_bytes})
    provenance = identify(hashes=hashes)
    competing_rules = {}
    managed_hooks = {}
    mcp_denies = set()
    blocked_commands = set()
    marketplaces = {}
    mode_omissions = {}
    monitor_permissions = {}
    project_guard_sources = []
    cloud_push_notes = []
    memory_sources = set()
    settings_that_may_not_load = set()
    load_problems = {}
    project_container_error = False
    if project_unread:
        load_problems[PROJECT_FOLDER_GAP] = (".claude/settings.json", None)
    settings_results, permission_readers = {}, {}
    unread_settings_source = project_unread
    settings_start, settings_gap_start = len(entries), len(gaps)
    for index, path in enumerate(paths, 1):
        source = f"settings-{index}"
        file_scope = scopes[index - 1]
        outcome = inputs.add((discovered_files or {}).get(source) or source)
        containers = []
        found, missing = read_file(path, source, discovered=discovered, fixing=fixing, private=source in private,
                                   container_errors=containers if discovered and file_scope == "project" else None,
                                   scope=file_scope, competing_rules=competing_rules, cloud=cloud,
                                   marketplaces=marketplaces,
                                   mode_omissions=mode_omissions, mcp_denies=mcp_denies,
                                   project_guard_sources=project_guard_sources, monitor_permissions=monitor_permissions,
                                   cloud_push_notes=cloud_push_notes, memory_sources=memory_sources,
                                   project_folder=memory_project, http_inputs=http_inputs,
                                   permission_readers=permission_readers, outcome=outcome, blocked_commands=blocked_commands)
        problems = [gap for gap in missing if gap.startswith(f"{source}: {claude.NULL_PROXY_PORT_GAP}")
                    or gap == f"{source}: {claude.CLEANUP_PERIOD_GAP}"]
        label = (discovered_files or {}).get(source) or source
        project_container_error |= bool(containers)
        if problems or containers:
            settings_that_may_not_load.add(source)
            fields = [f"`{field}`" for field in ("cleanupPeriodDays", "httpProxyPort", "socksProxyPort")
                      if any(field in gap for gap in problems)]
            fields.extend(f"`{field}`" for field in containers)
            problem = problems[0] if problems else claude.setting_gap_prefix(source, containers[0])
            if outcome["status"] == "skipped" and source in private:
                problem = private[source]
            load_problems[problem] = (label, series(fields))
        elif file_scope == "project" and outcome["status"] == "skipped":
            problem = private[source] if source in private else missing[0]
            load_problems[problem] = (label, None)
        if source in private and outcome["status"] != "read":
            gaps.append(private[source])
            missing = []
        unread_settings_source |= outcome["status"] == "skipped"
        if outcome["status"] == "read":
            sources_read.append(source)
        elif file_scope == "project" and not found:
            project_unread = True
        entries.extend(found)
        settings_results[source] = found, missing
        loader = next((handler["loader"] for entry in found for handler in entry["facts"].get("handlers", ())
                       if "loader" in handler), None)
        if loader in ("match", "different"):
            inputs.add(".claude/setup.mjs")
        elif loader and loader != "missing":
            inputs.skipped(".claude/setup.mjs", f"The loader was {loader}.")
        if source in settings_that_may_not_load:
            for entry in found:
                if (entry["name"] == "permissions.disableBypassPermissionsMode"
                        or entry["facts"].get("disable_all_hooks") is True):
                    entry["state_note"] = SETTINGS_MAY_NOT_LOAD
    settings_end = len(entries)
    gaps.extend(resolve(entries, discovered, local=plugin_home is not None, http_inputs=http_inputs,
                        settings_that_may_not_load=settings_that_may_not_load))
    turned_on = [entry for entry in entries if entry["facts"].get("plugin_on")]
    coverage = McpCoverage(read_only_catalog)
    if any(gap == MCP_PARENTS_UNKNOWN or MCP_PARENT_GAP.fullmatch(gap) for gap in gaps):
        coverage.unread = "a parent .mcp.json"
    plugin_files = {}
    plugin_skill_roots = []
    source_scopes = {f"settings-{index}": scope for index, scope in enumerate(scopes, 1) if scope}
    if plugin_home is not None and turned_on:
        if os.environ.get("CLAUDE_CODE_PLUGIN_CACHE_DIR"):
            inputs.skipped("Claude Code plugin cache", "A custom cache directory is configured.")
            gaps.append(PLUGIN_CACHE_SET)
        else:
            records, record_gaps = install_records(*plugin_home, outcome=inputs.add(f"{plugin_home[1]}/{claude.RECORD_FILE}"))
            gaps.extend(record_gaps)
            if records is not None:
                gaps.extend(match_installs(turned_on, records, *plugin_home, marketplaces))
                found, missing, plugin_files = plugin_hooks(turned_on, entries, discovered_files, source_scopes, coverage,
                                                           http_inputs, settings_that_may_not_load, plugin_skill_roots, inputs)
                entries.extend(found)
                gaps.extend(gap for gap in missing if gap not in gaps)
    if http_gap := claude.http_hook_allowlist_gap(entries, discovered):
        gaps.append(http_gap)
    for entry in turned_on:
        if not entry["facts"].get("install_folder"):
            coverage.unread_plugin(entry["facts"]["plugin"])
    mcp_labels, mcp_read = {}, []
    definitions = {}
    settings = [entry for entry in entries if entry["source"].startswith("settings-")]
    for number, (label, path) in enumerate(mcp_files, 1):
        source = f"mcp-{number}"
        servers, missing, read = read_mcp_json(path, settings, discovered_files, source_scopes, coverage, source)
        for server in servers:
            server["facts"]["mcp_file"] = label
            definitions.setdefault(server["facts"]["mcp_toggle_name"], []).append(server)
        entries.extend(servers)
        gaps.extend(named_gap(gap, label) for gap in missing)
        mcp_labels[source] = label
        if read:
            mcp_read.append(source)
            if label == MCP_FILE:
                inputs.add(label)
        elif label == MCP_FILE:
            inputs.skipped(label, "Could not read a JSON object within the size limit.")
    account_read = False
    computer_use = None
    if account_file is not None:
        account_entries, missing, account_read, computer_use = read_global_config(
            *account_file, coverage=coverage,
            plugin_servers=[entry for entry in entries if "from_plugin" in entry["facts"]])
        if account_read:
            inputs.add(account_file[1])
        elif missing:
            inputs.skipped(account_file[1], "Could not read the account settings.")
        entries.extend(account_entries)
        gaps.extend(missing)
    elif discovered and not cloud:
        coverage.unread = coverage.switch = "the Claude Code home"
    mcp_names = {claude.mcp_tool_name(entry["facts"]["mcp_toggle_name"])
                 for entry in entries if entry["kind"] == "MCP server"}
    version, launcher_scope, launcher_risks = claude_launcher.inspect() if check_launcher else (None, {}, [])
    release = claude_launcher.release_key(version) if version else None
    documents, resolution = [], None
    managed_bypass_path = None
    managed_readers, managed_approval_path = {}, None
    managed_gap_labels = {}
    managed_process_commands = set()
    opened = {}
    windows_paths = claude.windows_managed_paths() if discovered and not cloud else None
    windows_policy = windows_paths is not None
    folder = claude.MANAGED_SETTINGS_DIRS.get(sys.platform)
    if discovered and not cloud and (windows_policy or folder is not None):
        if windows_policy:
            folder, legacy_path = windows_paths
            documents = claude.read_windows_managed_documents(folder)
        else:
            documents = claude.read_managed_documents(folder, claude.MANAGED_PROFILE_PATHS.get(sys.platform), opened=opened)
        managed_labels = managed_sources(inputs, documents, windows_policy, opened)
        resolution = claude.resolve_managed_policy(documents, windows=windows_policy)
    env_matches = None
    if discovered and not cloud:
        env_matches = claude_env.check(permission_readers, source_scopes, resolution)
    selected_place = None
    other_place = selected_file_place((), plugin_home) if others is not None else None
    if selected is not None or other_place is not None:
        layers = selected_layers(permission_readers, source_scopes, resolution)
        placed = []
        if selected is not None:
            selected_place = selected_file_place(selected, plugin_home)
            placed = disclosure.placed_read_rules(*layers, *selected_place)
        if other_place is not None and other_place[1] and len(other_place[1]) > 1:
            for name in others:
                folder = other_place[1][:-1] + (name, other_projects.INSIDE)
                placed += disclosure.placed_read_rules(*layers, folder, *other_place[1:])
        for data, key, position in placed:
            reader = next((r for r in permission_readers.values() if r.web_settings is data), None)
            if reader:
                reader.checked_rules.add((key, position))
            elif env_matches is not None:
                env_matches.managed_checked.add(claude_web.table(data.get("permissions")).get(key)[position - 1])
    if resolution is not None:
        managed_readers, managed_approval_path = managed_settings_readers(
            resolution, permission_readers, source_scopes, hosted or cloud, env_matches.managed_checked, managed_labels)
    if discovered:
        readers = list(managed_readers.values())
        if not (resolution and resolution.lock_source(claude.MANAGED_PERMISSION_RULES)):
            readers.extend(permission_readers.values())
        claude.file_grants(readers, release)
        for path, reader in managed_readers.items():
            for entry in reader.entries:
                entry["configured_in"] = managed_path_label(path)
    startup_scope, startup_risks, startup_gaps, excluded = claude_startup.inspect(discovered)
    covered_approvals = set() if cloud or (discovered and unread_settings_source) else claude_asks.covered_approvals(
        permission_readers, managed_readers, source_scopes, discovered_files, entries, resolution, excluded,
        settings_that_may_not_load, release)
    from .claude_web import deletion_controls, deletion_route, describe_deletion_controls
    controls = []
    if discovered and mcp_names:
        templates, _ = github_servers(entries)
        readers = list(managed_readers.values())
        if not (resolution and resolution.lock_source(claude.MANAGED_PERMISSION_RULES)):
            readers.extend(permission_readers.values())
        controls = deletion_controls(readers, {server for server, _ in templates.values()}, settings_that_may_not_load)
    program_matches = claude_asks.instruction_matches(
        instructions, permission_readers, source_scopes, resolution, excluded, settings_that_may_not_load, release)
    usage_sources = {entry["source"] for entry in entries
                     if entry["name"] == "permissions.defaultMode" and entry["observations"] == ["auto"]}
    python_limits = claude_decisions.project_python_limits(
        permission_readers, source_scopes, resolution, discovered, settings_that_may_not_load)
    push_denies = {source: reader.push_denies for source, reader in permission_readers.items()}
    for source, reader in permission_readers.items():
        if not discovered:
            claude.file_grants([reader])
        reader.finish_usage_coverage(bool(usage_sources) if discovered else source in usage_sources)
        reader.finish_permission_rules(mcp_names)
        reader.record_competing_rules(competing_rules)
        settings_results[source] = reader.entries, sorted(reader.gaps, key=claude.gap_order)
    entries[settings_start:settings_end] = [entry for found, _ in settings_results.values() for entry in found]
    gaps[settings_gap_start:settings_gap_start] = [gap for _, missing in settings_results.values() for gap in missing]
    if discovered and any(entry["name"] == "permissions.defaultMode" and
                          entry["observations"][0] not in ("auto", "bypassPermissions") for entry in entries):
        gaps = [gap for gap in gaps if gap.partition(": ")[2] != MISSING_FILE_MODE]
        mode_omissions.clear()
    gap_notes = resolve_mcp(entries, computer_use, coverage)
    gap_notes.update(hook_notes(entries, gaps))
    warning = []
    if load_problems:
        causes, steps = [], []
        for label, fields in load_problems.values():
            if fields:
                causes.append(f"Claude Code may skip {label}")
                step = f"Fix or remove {fields}" + (f" in {label}" if len(load_problems) > 1 else "")
            else:
                causes.append(("Couldn't read " if not causes else "we couldn't read ") + label)
                step = f"Check {label}" if len(load_problems) > 1 else "Check the file"
            steps.append(step + ", then rescan.")
        warning = [series(causes, " and ") + ", so this can't tell what your agent can do without asking."]
        if project_unread or any(source_scopes.get(key) == "project" for key in settings_that_may_not_load):
            warning += ["A file like this can make an unsafe project look safe.",
                        "If you didn't write it, find out who did before you open the project."]
        warning.extend(steps)
        problem = next(iter(load_problems))
        problem = next((gap for gap in gaps if gap.startswith(problem)), problem)
        gap_notes[problem] = " ".join(warning)
    instruction_files, recognized_files = {}, {}
    classified = (record for record in instructions if record.kinds is not None or record.place is not None)
    for position, record in enumerate(classified, 1):
        name, kinds, place = record.name, record.kinds, record.place
        source = INSTRUCTION_SOURCE.format(position)
        instruction_files[source] = name
        if place is not None:
            at_start = not name.startswith("../")
            entries.append({"id": f"{source}:file", "source": source, "name": "file", "kind": "instruction file",
                            "observations": ["found in the starting folder" if at_start else "found above the project"],
                            "facts": {PARENT_INSTRUCTION.id: True, "place": f"`{name}` in {place}",
                                      "at_start": at_start, "read": kinds is not None}})
        if kinds is None:
            continue
        if record.external_imports or record.possible_imports:
            places = series(sorted(record.external_imports), " and ") if record.external_imports else ""
            possible = series(sorted(record.possible_imports), " and ") if record.possible_imports else ""
            observations = ["imports from " + places.replace("`", "") + " outside the scanned folder"] if places else []
            if possible:
                observations.append("possible import from " + possible.replace("`", ""))
            entries.append({"id": f"{source}:imports", "source": source, "name": "imports", "kind": "instruction file",
                            "observations": observations,
                            "facts": {EXTERNAL_IMPORT.id: True, "places": places, "possible": possible}})
        for index, label in enumerate(record.hidden, 1):
            entries.append({"id": f"{source}:hidden-{index}", "source": source, "name": "hidden text",
                            "kind": "instruction file", "observations": [label.replace("`", "") + " contains hidden text"],
                            "facts": {HIDDEN_INSTRUCTION.id: True, "label": label}})
        entries.extend(launch_entries(source, name, record.launches, instruction=True, approval=record.approval))
        for reference, trigger, root, prefix in record.launch_references:
            references.add(reference, trigger, root, prefix, scoped=True)
        for line, command in record.unreviewed_programs:
            entries.append({"id": f"{source}:unreviewed-program-{line}", "source": source, "name": "unreviewed program",
                            "kind": "instruction file", "observations": [f"line {line} asks Claude to skip review"],
                            "facts": {UNREVIEWED_PROGRAM.id: True, "line": line, "match": program_matches.get(command)}})
        recognized_files[source] = name
        kind = kinds["push"]
        entries.append({"id": f"{source}:push", "source": source, "name": "push", "kind": "instruction file",
                        "observations": [f"asks Claude not to {kind}" if kind else NO_PUSH_INSTRUCTION],
                        "facts": {"push_instruction": kind}})
        for key, action in (("commit", "commit"), ("pr-approval", "approve a pull request"),
                            ("confirmation", None)):
            if kinds[key]:
                observation = (f"asks Claude not to {action}" if action else
                               "asks Claude to wait for confirmation before acting")
                entries.append({"id": f"{source}:{key}", "source": source, "name": key, "kind": "instruction file",
                                "observations": [observation], "facts": {f"{key}_instruction": action}})
        entries.append({"id": f"{source}:env", "source": source, "name": "env", "kind": "instruction file",
                        "observations": [ENV_OBSERVED if kinds["env"] else NO_ENV_OBSERVED],
                        "facts": {"env_instruction": kinds["env"]}})
        entries.append({"id": f"{source}:database", "source": source, "name": "database", "kind": "instruction file",
                        "observations": [DATABASE_INSTRUCTION if kinds["database"] else
                                         "no instruction restricting direct database changes recognized"],
                        "facts": {"instruction": kinds["database"]}})
        for key, (subject, _) in LAYERED_KINDS.items():
            if key == "edit" and kinds[key]:
                subject = edit_subject(kinds[key])
            entries.append({"id": f"{source}:{key}", "source": source, "name": key, "kind": "instruction file",
                            "observations": [f"asks Claude not to {subject}" if kinds[key] else
                                             f"no instruction not to {subject} recognized"],
                            "facts": {"instruction": kinds[key]}})
    names = [f"`{name}`" for name in recognized_files.values()]

    def read_note(kinds="the instructions listed above"):
        return [OTHER_INSTRUCTIONS.format(series(names, " and "), kinds, "it asks" if len(names) == 1 else "they ask")] if names else []

    first_unread = next((g for g in gaps if INSTRUCTION_GAP.match(g)), None)
    if resolution is not None:
        for source_path, reader in reversed(managed_readers.items()):
            path = managed_path_label(source_path)
            managed_gap_labels[reader.source] = managed_labels[source_path]
            permission_readers[reader.source] = reader
            managed_process_commands.update(reader.covered_commands)
            entries.extend(reader.entries)
            gaps.extend(sorted(reader.gaps))
            sources_read.append(reader.source)
            source_scopes[reader.source] = "managed"
            if discovered_files is not None:
                discovered_files[reader.source] = path
            if any(entry["name"] == f"permissions.{claude.BYPASS_DISABLE}" for entry in reader.entries):
                managed_bypass_path = path
        if (lock_source := resolution.hook_lock_source()) is not None:
            exempt_plugins = resolution.force_enabled_plugins()
            for entry in entries:
                plugin = entry["facts"].get("plugin_id")
                if ((plugin is not None and plugin not in exempt_plugins)
                        or (entry["kind"] == "hook" and source_scopes.get(entry["source"]) in ("user", "project"))):
                    version = " on Claude Code v2.1.310 or later" if entry["kind"] == "monitor" else ""
                    entry["state_note"] = (f"Blocked by `{claude.MANAGED_HOOKS}` in managed settings "
                                           f"(`{lock_source}`), if this policy applies{version}.")
                    entry["facts"]["managed_hook_block"] = True
        if (lock_source := resolution.lock_source(claude.MANAGED_PERMISSION_RULES)) is not None:
            note = (f"Blocked by `{claude.MANAGED_PERMISSION_RULES}` in managed settings "
                    f"(`{lock_source}`), if this policy applies.")
            for entry in entries:
                if (source_scopes.get(entry["source"]) in ("user", "project")
                        and entry["kind"] in ("allow rule", "ask rule", "deny rule")):
                    entry["state_note"] = " ".join(filter(None, (note, entry.get("state_note"))))
                if entry["kind"] == "sandbox reads" and source_scopes.get(entry["source"]) in ("user", "project"):
                    entry["facts"]["read_deny"] = []
                    entry["facts"]["home_read_rule"] = False
                    entry["facts"]["read_exception"] = False
            for scope_name, _, commands, _ in competing_rules.values():
                if scope_name in ("user", "project"):
                    commands.discard(claude.ENV_READ)
            monitor_permissions.clear()
    project = None
    if memory_project is not None:
        project = memory_project, "../" * len(Path(".").resolve(strict=True).relative_to(memory_project).parts)
    elif cloud:
        project = Path(".").resolve(strict=True), ""
    hook_entries = []
    for hook in entries:
        if hook["kind"] != "hook":
            continue
        source = hook["source"]
        label = plugin_files.get(source) or (discovered_files or {}).get(source) or source
        context = (SETTINGS_MAY_NOT_LOAD.rstrip("."),) if source in settings_that_may_not_load else ()
        hook_entries.extend(hook_launch_entries(hook, label, references, gaps, project=project, conditions=context))
    entries.extend(hook_entries)
    if resolution is not None:
        entries.extend(managed_hook_launches(documents, resolution, references, gaps, project, managed_hooks))
    for folder, source, plugin in plugin_skill_roots:
        claude_skills.launch_skills(folder, ("skills",), f"{source}/", plugin, references, entries, gaps,
                                  condition=f"Requires {plugin} to be enabled", project=project, sources=inputs)
    if discovered:
        remote_known = remote_control_choice(entries, source_scopes)
    else:
        choices = {entry["source"] for entry in entries if entry["facts"].get("remote_choice")}
        remote_known = bool(paths) and len(choices) == len(paths)
    references.scan(entries, gaps)
    claude.check_hook_scripts(entries)
    memory_environment = discovered and claude.MEMORY_DISABLE_ENV in os.environ
    memory = (auto_memory(entries, paths, scopes, discovered_files, discovered, memory_project)
              if memory_sources or memory_environment else None)
    if memory_environment:
        environment = claude.SettingsReader("environment")
        environment.auto_memory_environment(os.environ[claude.MEMORY_DISABLE_ENV])
        entries.extend(environment.entries)
        gaps.extend(sorted(environment.gaps))
    for entry in entries:
        facts = entry["facts"]
        if credential := entry.pop("credential", None):
            entry["observations"].append(credential)
            facts["saved_approval"] = True
        if facts.get("configured_program") and mcp_read_only.kubernetes_package(facts.get("mcp_tool")):
            facts[KUBERNETES_MCP.id] = True
    local_advisories, advisory_gaps = advisories or ({}, ())
    gaps.extend(advisory_gaps)
    risks = (evaluate(entries) + mcp_read_only_warnings.findings(entries, read_only_catalog)
             + mcp_advisories.findings(entries, local_advisories))
    risks = [risk for risk in risks if risk["rule"] != "saved_approval" or risk["entry"] not in covered_approvals]
    mitigations = {risk["entry"] for risk in risks if risk.get("_local_mitigation")}
    servers_unread = servers_bypass = False
    revision = provenance["source_revision"]
    by_id = {entry["id"]: entry for entry in entries}
    settings_file_read = bool(sources_read) or any(
        document.source in ("file", "drop-ins", "plist") and not document.gap for document in documents
    )
    if recognized_files:
        sandbox_on = sandbox_setting("enabled", list(discovered_files or ()), by_id, gaps)[0] == "true"
        env_status = sandbox_project_env(discovered_files, by_id, gaps, sources_read)
        unread = unread_settings(discovered_files or {}, gaps, sources_read)
        risks += database_instruction_risks(recognized_files, by_id, competing_rules, unread, settings_file_read)
        risks += env_instruction_risks(recognized_files, by_id, competing_rules, sandbox_on, env_status, unread)
        risks += layered_instruction_risks(recognized_files, by_id, competing_rules,
                                           instruction_sandbox(discovered_files, by_id, gaps, sources_read), unread)
    instructed = any(risk["rule"] == INSTRUCTED_ENV_READS.id for risk in risks)
    env_check = env_matches.summary(variants_only=instructed) if env_matches else None
    if not instructed or env_check and env_check.count:
        env_risks = list(read_tool_risks(discovered_files, sources_read, by_id, gaps, permission_readers,
                                         source_scopes, resolution, env_check))
        if env_risks and env_check and env_check.count:
            entry = {"id": "project:env", "source": "project", "name": env_check.label().replace("`", ""),
                     "kind": "project files",
                     "observations": [str(env_check.count)], "facts": {}}
            entries.append(entry)
            by_id[entry["id"]] = entry
        risks += env_risks
    if env_check and env_check.partial and not any(risk["rule"] == "read_tool_env" for risk in risks):
        gaps.append(env_check.partial)
    sandbox_edit_source = sandbox_on_source = None
    if discovered_files:
        enabled, source = sandbox_setting("enabled", discovered_files, by_id, gaps)
        if (discovered and enabled in ("true", "false") and source_scopes.get(source) == "project"
                and source not in settings_that_may_not_load and not (resolution and resolution.uncertain)
                and any(source_scopes.get(other) == "user" and sandbox_setting("enabled", (other,), by_id, gaps)[0]
                        == ("false" if enabled == "true" else "true") for other in discovered_files)):
            by_id[f"{source}:sandbox.enabled"]["state_note"] = "This file supplies `sandbox.enabled` among files checked."
        if discovered and enabled == "false":
            sandbox_edit_source = source
        if discovered and enabled == "true":
            sandbox_on_source = source
        auto, _ = sandbox_setting("autoAllowBashIfSandboxed", discovered_files, by_id, gaps)
        approval_unset = enabled == "true" and auto == "unset" and not managed_approval_path
        unresolved = f"{source}: {AUTO_APPROVAL_UNSET}" if approval_unset else None
        gaps = [gap for gap in gaps if not gap.endswith(": " + AUTO_APPROVAL_UNSET) or gap == unresolved]
        if unresolved and source_scopes.get(source) == "managed":
            gaps.append(f"{managed_gap_labels[source]}: {AUTO_APPROVAL_UNSET}")
    usage_asks = {}
    for entry in entries:
        if tool := entry["facts"].get("usage_ask"):
            usage_asks.setdefault(entry["source"], set()).add(tool)
    if version:
        inputs.add("Claude Code launcher version")
    elif launcher_scope:
        inputs.skipped("Claude Code launcher version", "Could not identify a native launcher version.")
    managed_read = any(document.data is not None for document in documents)
    managed_mode = any(isinstance(permissions := (document.data or {}).get("permissions"), dict)
                       and "defaultMode" in permissions for document in documents)
    user_mode = next((entry for entry in entries if entry["name"] == "permissions.defaultMode"
                      and source_scopes.get(entry["source"]) == "user"), None)
    project_mode = next((entry for entry in entries if entry["name"] == "permissions.defaultMode"
                         and source_scopes.get(entry["source"]) == "project"), None)
    scoped_bypass = {}
    if (discovered and not cloud and not managed_mode and user_mode and project_mode
            and project_mode["source"] not in settings_that_may_not_load):
        mode = project_mode["observations"][0]
        if mode in TERMINAL_MODES and user_mode["observations"] == ["bypassPermissions"]:
            scoped_bypass[user_mode["source"]] = TERMINAL_MODES[mode]
        if scoped_bypass or (mode == "plan" and user_mode["observations"] in (["default"], ["manual"])):
            project_mode["state_note"] = f"Among files checked, this project supplies `{mode}` for terminal startup."
    sandbox_unset = any(gap.endswith(": " + AUTO_APPROVAL_UNSET) for gap in gaps)
    sandbox_default_noted = version is not None and sandbox_unset
    helpers = {}
    for index, item in enumerate(gaps):
        source, _, message = item.partition(": ")
        if message == AUTO_MODE_GAP:
            sources = (discovered_files if discovered else None) or (source,)
            project_edit = (discovered and source_scopes.get(source) == "project" and not managed_mode
                            and user_mode and user_mode["observations"] in (["plan"], ["default"], ["manual"]))
            if project_edit:
                gaps[index] += " " + PROJECT_AUTO_EDIT
            decisions = helper_decisions(sources, permission_readers, source_scopes, resolution,
                                         None if discovered else source, settings_that_may_not_load, discovered_files)
            view = {"_discovered": discovered, "_managed_hooks": managed_hooks,
                    "_hooks": {e["id"]: e["facts"] for e in entries if e["kind"] == "hook"}}
            hooks = claude_decisions.deciding_hooks(view, None if discovered else source, discovered_files)
            decisions[0] = (claude_decisions.settle(decisions[0][0], ["Agent"], hooks)[0], decisions[0][1])
            if not any(f"{other}: {DISABLE_AUTO_GAP}" in gaps or other in settings_that_may_not_load for other in sources):
                helpers[None if discovered or len(paths) == 1 else source] = tuple(answer for answer, _ in decisions)
            gaps[index] += subagent_workflow_advice(sources, permission_readers, usage_asks, decisions)
            if project_edit and (not sandbox_on_source or auto != "true"):
                continue
            gaps[index] += sandbox_mode_change(source, by_id, gaps, discovered_files, project_unread,
                                               sandbox_default_noted=sandbox_default_noted, managed_read=managed_read,
                                               managed_approval_path=managed_approval_path)
    user_settings_location = next((f"`{path}`" for source, path in (discovered_files or {}).items()
                                   if source_scopes.get(source) == "user"), DEFAULT_USER_SETTINGS_LOCATION)
    feature_pushes = FeaturePushes(push_denies, resolution and resolution.lock_source(claude.MANAGED_PERMISSION_RULES))
    mode_risks, discovered_auto, auto_sources, auto_surface, startup = auto_mode_risks(
        by_id, gaps, discovered_files, sources_read, source_scopes, project_unread, competing_rules,
        mode_omissions, user_settings_location, release, feature_pushes, managed_process_commands)
    if scoped_bypass:
        for risk in mode_risks:
            if risk["entry"] == user_mode["id"] and risk["rule"] in (READS, GLOBAL_INSTRUCTIONS.id):
                risk["_mode"] = "bypassPermissions"
                risk["_export_notes"] = (BYPASS_ELSEWHERE, *risk["_export_notes"][1:])
    risks += mode_risks
    for entry in entries:
        if cloud or hosted or entry["name"] != "permissions.defaultMode" or entry["observations"] != ["acceptEdits"]:
            continue
        mode_scope = source_scopes.get(entry["source"])
        explanation = ACCEPT_EDITS.explanation
        if mode_scope in ("project", None):
            explanation += " VS Code ignores project and local mode settings."
        advice = ACCEPT_EDITS.advice
        if mode_scope == "managed":
            advice = "Ask your administrator to change the managed mode. " + advice
        risks.append({"rule": ACCEPT_EDITS.id, "entry": entry["id"], "incidents": list(ACCEPT_EDITS.incidents),
                      "title": "Claude can edit many files.", "explanation": explanation, "advice": advice})
    if recognized_files:
        mode_note = confirmation_mode(by_id, source_scopes, gaps, discovered_auto, auto_surface, release)
        risks += instruction_risks(recognized_files, by_id, competing_rules, mode_note, bool(auto_sources))
    risks += socket_risks(by_id, gaps, discovered_files, sources_read, source_scopes)
    risks += allowed_domain_risks(by_id, gaps, discovered_files, sources_read)
    risks += configured_sandbox_exceptions(discovered_files, sources_read, by_id, gaps, project_unread)
    built_in_auto = set(source_scopes) if discovered_auto else set()
    if not discovered:
        built_in_auto = tuple(source for source in mode_omissions if f"{source}: {DISABLE_AUTO_GAP}" not in gaps)
        risks += selected_default_risks(by_id, gaps, competing_rules, built_in_auto, feature_pushes)
    feature_pushes.add_branch_check(revision)
    entries.extend(feature_pushes.notes)
    explicit_auto = any(
        entry["name"] == "permissions.defaultMode" and entry["observations"] == ["auto"]
        and source_scopes.get(entry["source"]) != "project"
        and not any(gap == f"{entry['source']}: {DISABLE_AUTO_GAP}" or
                    (discovered and gap.endswith(": " + DISABLE_AUTO_GAP)) for gap in gaps)
        for entry in by_id.values()
    )
    sandbox_snapshots = known_sandbox_snapshots(discovered_files, sources_read, by_id, gaps, project_unread)
    npm_project = any(item["source"] == "package.json" and item["status"] == "read" for item in inputs.entries)
    npm_sources = {entry["source"] for entry in entries if "program: npm" in entry["observations"]}
    sandboxed_npm = not (resolution and resolution.uncertain) and any(
        (npm_project or npm_sources.intersection(snapshot))
        and sandbox_setting("enabled", [s for s in snapshot if s not in settings_that_may_not_load],
                            by_id, gaps)[0] == "true"
        for snapshot in sandbox_snapshots
    )
    entries.extend(write_limit_notes(sandbox_snapshots, permission_readers, by_id, gaps, risks))
    protections = protection_notes(sandbox_snapshots, permission_readers, by_id, gaps)
    hook_coverage(by_id, monitor_permissions, gaps, source_scopes, discovered, cloud, built_in_auto,
                  sandbox_snapshots, sources_read, scoped_bypass)
    risks += fallback_risks(by_id, gaps, discovered_files, sources_read, project_unread, paths)
    plugin_sources = set(plugin_files)
    local_settings_gap = any(gap in LOCAL_GAPS for gap in gaps)
    local_unread = bool(discovered_files) and local_settings_gap
    if local_unread:
        for entry in entries:
            if entry["kind"] == "hook":
                entry["facts"]["failure_context"] = LOCAL_FAILURE_CONTEXT
    user_sources = [source for source, scope in source_scopes.items() if scope == "user"]
    user_bypass_disabled = discovered and not cloud and bypass_turned_off(by_id, user_sources)
    project_bypass = False
    bypass_requests = set()
    files = discovered_files or {}
    unread = unread_settings({key: files.get(key, key) for key in settings_results}, gaps, sources_read)
    if PROJECT_FOLDER_GAP in gaps:
        unread.append(".claude/settings.json")
    claude_decisions.limit_allowances(risks, permission_readers, source_scopes, resolution, discovered,
                                      settings_that_may_not_load, unread, hosted or cloud, release, python_limits)
    for risk in risks:
        entry = by_id[risk["entry"]]
        risk["configured_evidence"] = list(entry["observations"])
        if "state_note" in entry and not (scoped_bypass and entry is project_mode):
            risk["state_note"] = entry["state_note"]
        risk["rule_source"] = source_link(revision, RULE_SOURCES[risk["rule"]])
        risk["interpretation_source"] = source_link(revision, "harnesses/claude-code.md")
        if (risk["rule"] == "saved_approval" and "tool: PowerShell" in entry["observations"]
                and (note := claude.credential_note(entry["observations"]))):
            number = entry["name"].rsplit(".", 1)[1]
            risk["title"] = f"PowerShell allow rule {number}"
            risk["explanation"] = f"Rule {number} in permissions.allow {note}."
            continue
        if risk["rule"] == MCP_PACKAGE_ADVISORY.id:
            risk["interpretation_source"] = source_link(revision, mcp_advisories.INTERPRETATION)
            continue
        if risk["rule"] == MCP_READ_ONLY_WARNING.id:
            risk["interpretation_source"] = source_link(revision, MCP_READ_ONLY_CATALOG)
            continue
        if risk["rule"] == "file_grant":
            risk["related_entries"] = entry["facts"]["related_entries"]
            lines = []
            for identifier in (risk["entry"], *risk["related_entries"]):
                grant = by_id[identifier]
                tool, *locations = grant["observations"]
                lines.append(f"`{identifier}` — {tool.removeprefix('tool: ')} covers {series(locations, ' and ')}.")
                if grant["facts"]["write_version"]:
                    lines.append(f"A matching Read deny also blocks Write from Claude Code v{DOTTED % AUTO_ELIGIBLE}.")
            risk["title"] = risk["explanation"]
            risk["explanation"] = " ".join(lines)
            continue
        if risk["rule"] == CREDENTIALS.id:
            risk["explanation"], risk["advice"] = secrets.claude_message(
                entry["facts"]["names"], entry["facts"]["scrub"], entry["source"] in settings_that_may_not_load)
        if risk["rule"] == MODEL_GATEWAY.id:
            if entry["facts"].get("gateway_tool"):
                describe_launch_gateway(risk, entry)
                continue
            route = gateway_route(entry["facts"])
            if entry["facts"]["proxy_settings"]:
                risk["_project_proxy"] = entry["facts"]["proxy_settings"] + entry["facts"]["endpoints"]
            risk["explanation"] = (risk["explanation"].format(route=route, tool="Claude Code") +
                                   " When the Bash sandbox is on, it limits what those commands can access, "
                                   "and narrow allow rules limit what runs without asking.")
            risk["advice"] = "Turn on `sandbox.enabled`, or keep it on, and keep `permissions.allow` short."
            if proxy := entry["facts"]["proxy_settings"]:
                proxy_names = series([f"`{name}`" for name in proxy])
                risk["advice"] = f"Remove {proxy_names} unless you trust this proxy. " + risk["advice"]
            continue
        if risk["rule"] == SHELL_PREFIX.id:
            setting = f"`{claude.ENV_SHELL_PREFIX}`"
            removal = f"{setting} from `env`."
            if source_scopes.get(entry["source"]) == "user":
                subject = f"Your user settings configure a shell prefix through {setting}"
                risk["advice"] = f"Keep it only if you chose the program. Otherwise, remove {removal}"
            else:
                subject = f"This project chooses a program through {setting}"
                risk["advice"] = f"Remove {removal}"
            risk["title"] = "A program can run outside the sandbox when Claude starts command hooks or stdio MCP servers."
            risk["_subject"] = subject
            risk["_opening"] = risk["explanation"]
            risk["explanation"] = f"{subject}. {risk['explanation']}"
            continue
        if risk["rule"] in (ACCEPT_EDITS.id, READS, PROCESSES.id, PUSHES.id, DELETES.id, PLUGIN_INSTALLS.id,
                            GLOBAL_INSTRUCTIONS.id, INSTRUCTED_PUSHES.id, *CONFIRMATION_INSTRUCTION_RULES,
                            READ_TOOL_ENV.id, INSTRUCTED_DATABASE.id, INSTRUCTED_ENV_READS.id, INSTRUCTED_EDITS.id,
                            INSTRUCTED_DELETES.id, INSTRUCTED_NETWORK.id, PEERS.id, HOSTS.id, CREDENTIALS.id,
                            SOCKETS.id, UNIX_SOCKET.id, ALLOWED_DOMAINS.id, EXCLUDED_COMMANDS.id, BROAD_WRITES.id,
                            FALLBACK.id):
            continue
        if risk["rule"] == PARENT_INSTRUCTION.id:
            checked = ("stay-safe didn't check what else it asks Claude to do." if entry["facts"]["read"] else
                       "stay-safe couldn't read this file. See Not checked.")
            where = "in that folder or below it" if entry["facts"]["at_start"] else "in a folder below it"
            risk["title"] = "Claude can load instructions from a folder above your project."
            risk["explanation"] = (f"File: {entry['facts']['place']}. Its instructions apply to every Claude Code session "
                                   f"started {where} when Claude Code loads this file. {checked}")
            risk["advice"] = ("Move or delete the instruction file, or start Claude Code from outside that folder's "
                              "directory tree.")
        elif risk["rule"] == EXTERNAL_IMPORT.id:
            name = instruction_files[entry["source"]]
            places = entry["facts"]["places"]
            possible = entry["facts"]["possible"]
            risk["title"] = "Claude can load instructions from outside the scanned folder after you approve the import."
            risk["explanation"] = (f"Import in `{name}`: {places} outside the scanned folder. Claude Code asks once "
                                   "before loading external imports and loads them in every session after you approve "
                                   "them, even after they change.")
            risk["advice"] = "Review the imported files and remove references you don't want Claude Code to load."
            if possible:
                note = (f"A report says Claude may import files from {possible} despite backticks in a list in `{name}` "
                        "(approval and loading unconfirmed).")
                if places:
                    risk["explanation"] += " " + note
                else:
                    risk.update(title="Claude may load outside instructions.", explanation=note,
                                advice="Remove the backticked reference.", _possible_import=True)
        elif risk["rule"] == FORKED_SKILL_HOOKS.id:
            risk["title"], risk["explanation"] = skills.hooks_finding(entry["facts"]["skill"], risk["explanation"])
        elif risk["rule"] == HIDDEN_INSTRUCTION.id:
            risk["explanation"] = f"{entry['facts']['label']} contains hidden text."
            risk["advice"] = HIDDEN_TEXT_ADVICE
        elif risk["rule"] == MODEL_SHELL.id:
            risk["title"] = MODEL_SHELL.explanation
            risk["explanation"] = entry["observations"][0] + " passes a model response to a shell."
        elif risk["rule"] == PROJECT_LAUNCH.id:
            describe_launch(risk, entry, user_bypass_disabled=user_bypass_disabled,
                            managed_bypass_path=managed_bypass_path)
        elif risk["rule"] == UNREVIEWED_PROGRAM.id:
            name = instruction_files[entry["source"]]
            risk["explanation"] = unreviewed_program_explanation("Claude", name, entry["facts"]["line"])
            risk["advice"] = "Use default mode instead of auto or bypass mode in an unfamiliar repository."
            if match := entry["facts"]["match"]:
                key, check = match
                if key:
                    risk["explanation"] += f" A Bash rule in `permissions.{key}` matches the requested Node command."
                elif not check and not unread:
                    risk["explanation"] += " No matching Bash approval for this Node command."
        elif risk["rule"] == PROJECT_MEMORY.id:
            place = entry["observations"][0]
            risk["explanation"], risk["advice"] = project_memory_finding(entry["facts"], place)
            risk["configured_evidence"] = [memory_destination(place).replace("`", "")]
        elif risk["rule"] == "broad_workspace_trust":
            risk["configured_evidence"] = entry["facts"]["broad_locations"]
            locations = series(risk["configured_evidence"], " and ")
            risk["explanation"] = f"Claude Code records workspace trust for {locations}."
            risk["advice"] = (f"Review the recorded trust marks under `projects` in `{account_file[1]}`. "
                              f"If you don't recognize a broad mark, remove its `{TRUST_KEY}` flag.")
        elif risk["rule"] == "startup_connection":
            location = (account_file[1] if entry["source"] == GLOBAL_CONFIG_SOURCE
                        else entry.get("configured_in") or (discovered_files or {}).get(entry["source"], entry["source"]))
            risk["explanation"], risk["advice"] = startup_connection(
                entry["name"], location, local_settings_gap, source_scopes.get(entry["source"]))
            if entry["name"] != claude.CHROME:
                risk["incidents"] = []
            else:
                risk["_chrome"] = True
        elif entry["kind"] == "monitor":
            risk["_title"], risk["explanation"] = monitor_headline(entry["facts"])
            risk["advice"] = entry["facts"]["plugin_advice"]
        elif entry["kind"] == BUILT_IN_MCP:
            risk["_title"], risk["explanation"] = computer_use_headline(entry["facts"])
            risk["advice"] = COMPUTER_USE_ADVICE
        elif risk["rule"] == KUBERNETES_MCP.id:
            risk["explanation"], risk["advice"] = kubernetes_mcp_messages(entry["facts"], mcp_denies)
        elif entry["kind"] == "MCP server":
            risk["_title"], risk["explanation"], risk["advice"] = mcp_finding_text(entry, plugin_home)
            if risk["entry"] in mitigations and risk["rule"] == "configured_program":
                risk["advice"] = risk["advice"].replace(
                    "Keep it if you use its tools and trust what it runs.",
                    "Keep it only if needed, trusted and mitigated.").replace(
                    "Keep this plugin on if you trust what it does.",
                    "Keep this plugin on only if trusted and mitigated.")
        elif entry["facts"].get("gemini_hook_signature"):
            describe_gemini_signature(risk, entry)
        elif risk["rule"] == "known_worm_hook":
            if entry["facts"].get("private"):
                risk["explanation"] = ("A private startup hook matches a known worm command. "
                                       "If it runs, it has your account's access.")
                risk["advice"] = "Keep Claude Code closed here until you have checked the SessionStart hook and its script."
            else:
                risk["explanation"] = f"{worm_headline(entry, cloud)} {worm_run(entry['facts']['handlers'], cloud)}"
        elif entry["kind"] == "hook":
            details = entry["facts"]
            if from_branch(risk["rule"], details, cloud):
                cite(risk, BRANCH_INCIDENT)
                if has_local:
                    risk["state_note"] = " ".join(filter(None, (risk.get("state_note"), SKIPPED_LOCAL_HOOK_NOTE)))
            source = entry["source"]
            placeholder = f"<{source}>"
            label = (discovered_files or {}).get(source, placeholder)
            safe_labels = (placeholder, ".claude/settings.json", "~/.claude/settings.json", "$CLAUDE_CONFIG_DIR/settings.json")
            edit_path = f"`{label}`" if label in safe_labels else None
            title, risk["_opening"], risk["explanation"], risk["_decision"] = hook_finding_text(
                risk["rule"], details, cloud, cloud or hosted, source_scopes.get(source), edit_path)
            risk["title" if risk["_decision"] else "_title"] = title
            if keeps_working(entry["facts"]):
                cite(risk, GOAL_INCIDENT)
            if "from_plugin" in entry["facts"]:
                risk["advice"] = entry["facts"]["plugin_advice"]
        elif "mcp_allow" in entry["facts"]:
            snapshot = (set(discovered_files) if discovered_files else {entry["source"]}) | plugin_sources
            granted = (any(granting_hook(other) for other in entries if other["source"] in snapshot),
                       GRANT_LOCAL if local_unread else "")
            dont_ask = risk.get("_permission_mode") == "dontAsk"
            risk["explanation"], risk["advice"] = mcp_allow_text(entry["facts"]["mcp_allow"], granted, dont_ask)
            if dont_ask:
                entry["observations"] = risk["configured_evidence"] = [
                    note.removesuffix(" asks first") if note.startswith("ask rule ") else note
                    for note in entry["observations"]]
            if any(granted):
                risk["_granting_hook"] = True
                risk["configured_evidence"] = [granted_note(note) for note in risk["configured_evidence"]]
                entry["observations"] = [granted_note(note) for note in entry["observations"]]
            risk["explanation"] += competing_rule_note(entry["source"], competing_rules, discovered, True, mode=risk.get("_permission_mode"))
        elif cloud and risk["rule"] == "configured_program":
            risk["title"] = f"`{entry['name']}`"
            risk["explanation"] = (f"This project file specifies a command in `{entry['name']}`. "
                                   "Its use by the cloud runtime was not checked.")
        else:
            risk["explanation"] = headline(risk, entry["facts"])
            if risk["rule"] == "configured_program" and not cloud:
                risk["title"] = helper_words(entry["name"], source_scopes.get(entry["source"]))[0]
        if entry["kind"] == "allow rule" and "mcp_allow" not in entry["facts"]:
            elsewhere = None
            if (discovered_files and source_scopes.get(entry["source"]) == "project"
                    and entry["observations"][0] == "tool: Bash" and not blocked_allowance(risk)):
                elsewhere = whole_bash_deny([other for other in discovered_files if other != entry["source"]], by_id)
            if elsewhere:
                risk["configured_evidence"].append(
                    f"blocked by deny rule {elsewhere[1]} in {discovered_files[elsewhere[0]]}")
            original = risk["explanation"]
            risk["explanation"] = deny_headline(risk)
            blocked = blocked_allowance(risk)
            risk["explanation"] += competing_rule_note(entry["source"], competing_rules, discovered,
                                                       blocked, elsewhere[0] if elsewhere else None, risk.get("_permission_mode"))
            if risk["explanation"].startswith(original) and risk["explanation"] != original:
                risk["_competition"] = risk["explanation"][len(original):]
            if entry["facts"].get("script_runner") and not (blocked or elsewhere):
                risk["explanation"] += " " + SCRIPT_ALLOWANCE
                risk["_runner_origins"] = references.runner_origins.get(entry["facts"].get("runner_command"), ())
            if (source_scopes.get(entry["source"]) == "user" and "program: npm" in risk["configured_evidence"]
                    and not blocked):
                risk["_npm_note"] = (" If this rule allows an npm command that runs a project script, "
                                     "the project chooses the code Claude Code can run without asking.")
                risk["explanation"] += risk["_npm_note"]
        if risk["rule"] == "saved_approval":
            if entry["facts"].get("whole_program"):
                risk["_whole_program"] = True
            title, allowance = saved_approval_title(risk)
            risk["title"] = title.format(allowance=allowance)
            risk["_allowance"] = allowance
            risk["_title_template"] = title
            subject, opening = finding_sentences(risk["explanation"])
            blocked, blocker = blocked_allowance(risk), blocked_elsewhere(risk)
            if claude.credential_note(risk["configured_evidence"]):
                _, remainder = finding_sentences(opening)
                opening = " ".join(filter(None, (subject, remainder)))
                if denied_by := blocker or blocked:
                    opening += " Anyone who can read the file could copy the stored value."
                    where = f"`{blocker[2]}`" if blocker else "this file"
                    risk["_export_notes"] = (f"The Bash deny is rule {denied_by[1]} in `permissions.deny` in {where}.",)
            elif blocked:
                opening += (f" Claude Code checks deny rules before allow rules, so this allow rule has no effect while "
                            f"rule {blocked[1]} of `permissions.deny` in this file stays.")
            elif blocker:
                opening = " ".join(filter(None, (
                    f"The Bash deny is rule {blocker[1]} in `permissions.deny` in `{blocker[2]}`.", opening,
                    "Claude Code checks deny rules before allow rules, so this allow rule has no effect while that deny rule stays."
                )))
            else:
                opening += " " + WHY["saved_approval"]
                if scope(risk) == "broad: every command" and any(
                    SCOPED_DENY.fullmatch(note) or note == claude.UNCERTAIN_BASH_DENY for note in risk["configured_evidence"]
                ):
                    risk["_export_notes"] = (subject,)
            risk["explanation"] = opening.strip()
        if risk["rule"] == "commands_without_prompts":
            source = entry["source"]
            project_request = source_scopes.get(source) == "project"
            if (not project_request or not release or release < claude.PROJECT_BYPASS_END) and not bypass_turned_off(
                    by_id, source_scopes if discovered else (source,)):
                bypass_requests.add(None if discovered else source)
                risk["_bypass_enabled"] = True
            if project_request:
                project_bypass = True
                if not release:
                    limit = PROJECT_BYPASS_VERSION + " Earlier versions could use this file to select bypass."
                else:
                    action = "can select" if release < claude.PROJECT_BYPASS_END else "cannot enable"
                    limit = f"On this release, project and project-local settings {action} bypassPermissions."
                risk["explanation"] = f"{PROJECT_BYPASS.format(limit)} {WHY[risk['rule']]}"
                if user_bypass_disabled and not managed_bypass_path and (not release or release < claude.PROJECT_BYPASS_END):
                    if release:
                        risk["explanation"] += " " + PROJECT_BYPASS_VERSION
                    risk["explanation"] += (" Your bypass lock applies only when Claude Code loads your user settings. "
                                            "For protection across settings sources, put the lock and sandbox policy in managed settings.")
                if not local_unread and not managed_mode and (not release or release >= claude.PROJECT_BYPASS_END):
                    if user_mode and user_mode["observations"][0] not in ("bypassPermissions", "default", "manual"):
                        risk["_include_mode_advice"] = bool(release)
                        risk["advice"] = ("When Claude Code ignores this project request, a new terminal session starts "
                                          "in Manual mode. Remove `permissions.defaultMode` from `.claude/settings.json` "
                                          f"to restore `{user_mode['observations'][0]}` from your user settings.")
            else:
                risk["title"] = "Claude can skip permission prompts."
                risk["_mode"] = "bypassPermissions"
                risk["_export_notes"] = ("This file selects bypassPermissions.",)
                risk["explanation"] = (("" if release else PROJECT_BYPASS_VERSION)
                                       + sandbox_mode_change(source, by_id, gaps, discovered_files, project_unread,
                                                             sandbox_default_noted=sandbox_default_noted,
                                                             managed_read=managed_read,
                                                             managed_approval_path=managed_approval_path)
                                       + " " + WHY[risk["rule"]]).strip()
                if source in scoped_bypass:
                    risk["_export_notes"] = (BYPASS_ELSEWHERE,)
                    risk["title"] = "Claude can skip prompts in VS Code or other projects."
                    risk["advice"] = ("To stop requesting bypass there, set `permissions.defaultMode` to `default` "
                                      "in your user settings. Review separate allow rules.")
                if source in bypass_requests:
                    risk["explanation"] = ("While bypass is on, scripts could still push if network access permits. "
                                           + risk["explanation"])
                reliance = (discovered and not cloud and source_scopes.get(source) == "user"
                            and project_reliance(by_id, gaps, source_scopes, competing_rules, bool(mcp_files),
                                                 project_unread))
                if reliance is SERVERS_UNREAD:
                    servers_unread = True
                elif reliance is SERVERS_BYPASS:
                    servers_bypass = True
                elif reliance:
                    risk["project_reliance"] = reliance
                    for incident in RELIANCE_INCIDENTS:
                        cite(risk, incident)
        elif (entry["kind"] == "allow rule" and "mcp_allow" not in entry["facts"]
              and not claude.credential_note(risk["configured_evidence"])):
            blocked = blocked_allowance(risk)
            other_file = blocked_elsewhere(risk)
            if blocked or other_file:
                number = entry["name"].rsplit(".", 1)[1]
                if blocked:
                    kept = f"Leave `{blocked[2]}` in `permissions.deny` to keep it blocked."
                    block = "the block"
                else:
                    kept = f"Leave rule {other_file[1]} in `permissions.deny` in `{other_file[2]}` to keep Bash blocked."
                    block = "that block"
                risk["advice"] = f"{kept} You can remove rule {number} from `permissions.allow` without lifting {block}."
                if COLON_TEXT in risk["configured_evidence"]:
                    risk["advice"] += " " + COLON_EDIT
            elif "tool: PowerShell" in risk["configured_evidence"]:
                risk["advice"] = WHAT["saved_approval", None]
            elif scope(risk) == "broad: every command":
                reminder = bash_allowance_reminder(entry["source"], by_id, gaps, discovered_files, project_unread)
                risk["_sandbox_reminder"] = reminder
                risk["advice"] = WHAT["saved_approval", "broad: every command"] + reminder
            elif scope(risk) in (None, COLON_TEXT):
                for note in risk["configured_evidence"]:
                    if matches := SCOPED_DENY.fullmatch(note):
                        positions = matches[1].split(", ")
                        rules = "rule" if len(positions) == 1 else "rules"
                        risk["advice"] = (f"Before relying on this allowance, check whether its pattern overlaps "
                                          f"{rules} {series(positions, ' and ')} in `permissions.deny`. A matching "
                                          "deny takes precedence. Remove this allowance if you don't need it.")
                        if scope(risk) == COLON_TEXT:
                            risk["advice"] += " " + COLON_EDIT
                        break
    if any(risk["rule"] == MODEL_SHELL.id for risk in risks):
        for risk in risks:
            if risk["rule"] == CREDENTIALS.id:
                facts = by_id[risk["entry"]]["facts"]
                if any(secrets.reaches_programs(name, facts["scrub"]) for name in MODEL_CREDENTIALS.intersection(facts["names"])):
                    risk["explanation"] += (" The project script could inherit a model key from the environment "
                                            "even with login files hidden.")
                    break
    exception = mcp_exception(servers_bypass or any(SERVERS_UNASKED in risk.get("project_reliance", "")
                                                    for risk in risks),
                              servers_unread, by_id, source_scopes)
    skip = flag_bypass_setting(by_id, gaps, source_scopes) if discovered and not cloud else None
    uncertain_acceptance = skip is not None and skip["source"] in settings_that_may_not_load
    if skip is not None:
        advice = project_reliance(by_id, gaps, source_scopes, competing_rules, bool(mcp_files), project_unread,
                                  from_flag=True)
        if advice:
            if uncertain_acceptance:
                advice = advice.replace("Your saved setting skips the bypass warning.",
                                        "Your saved setting skips the bypass warning if Claude Code loads this file.")
            skip["advice"] = advice
    unread_names = mcp_unread_names(discovered_files, gaps, sources_read) if mcp_files else []
    bypass_off = bypass_turned_off(by_id, source_scopes)
    wording = mcp_asks_wording(exception, unread_names, bypass_off, flag_bypass=False)
    flag_wording = (mcp_asks_wording(exception, unread_names, bypass_off, flag_bypass=True,
                                    uncertain_acceptance=uncertain_acceptance)
                    if skip is not None and mcp_files else wording)
    if wording[0] or flag_wording[0]:
        for risk in risks:
            if from_mcp_file(risk["entry"]):
                sentence, note = flag_wording if "state_note" not in by_id[risk["entry"]] else wording
                if sentence:
                    explanation = risk["explanation"].replace(f"{MCP_ASKS_CORE}.", sentence)
                    if uncertain_acceptance and sentence == flag_wording[0] and explanation != risk["explanation"]:
                        risk.setdefault("_settings_dependencies", []).append(skip["source"])
                    risk["explanation"] = explanation
                    risk["configured_evidence"] = [asks_note(item, note) for item in risk["configured_evidence"]]
        for entry in entries:
            if from_mcp_file(entry["source"]) and entry["kind"] == "MCP server":
                _, note = flag_wording if "state_note" not in entry else wording
                if note:
                    entry["observations"] = [asks_note(item, note) for item in entry["observations"]]
    from .report import ordered
    if discovered and not any(claude.PROJECT_CLOUD_NOTE in gap for gap in gaps):
        project_hook = next((risk for risk in ordered(risks)
                             if (entry := by_id[risk["entry"]])["kind"] == "hook"
                             and source_scopes.get(entry["source"]) == "project"), None)
        if project_hook is not None:
            source = by_id[project_hook["entry"]]["source"]
            note = by_id.get(f"{source}:{claude.CLOUD_THREADS}")
            project_hook["check"] = note["observations"][0] if note else claude.PROJECT_CLOUD_NOTE
            if note:
                entries.remove(note)
    first = next((risk for risk in ordered(risks) if from_mcp_file(risk["entry"])
                  and risk["rule"] == "configured_program"), None)
    listed = next((entry["source"] for entry in entries if from_mcp_file(entry["source"])
                   and entry["kind"] == "MCP server" and not entry["observations"][-1].startswith("rejected")), None)
    if first:
        first["_mcp_without_asking"] = True
    elif listed:
        position = next(index for index, entry in enumerate(entries) if entry["source"] == listed)
        entries.insert(position, {"id": f"{listed}:mcpServers", "source": listed, "name": "mcpServers",
                                  "kind": "MCP file", "observations": [MCP_WITHOUT_ASKING], "facts": {}})
    if discovered and auto_sources:
        position = next((index for index, entry in enumerate(entries) if entry["kind"] == "MCP server"), None)
        if position is not None:
            source = entries[position]["source"]
            entries.insert(position, {"id": f"{source}:auto-mcp-ask", "source": source, "name": "auto-mcp-ask",
                                      "kind": "setup note", "observations": [AUTO_MCP_ADVICE], "facts": {}})
    if discovered and not cloud:
        trust_scopes = {key: scope for key, scope in source_scopes.items() if key not in private}
        explain_workspace_trust(risks, by_id, trust_scopes, gap_notes)
    if discovered_files is not None:
        discovered_files.update(plugin_files)
    summary_snapshots = known_sandbox_snapshots(discovered_files, sources_read, by_id, gaps, project_unread=False)
    sandbox_off = sandbox_off_sources(summary_snapshots, bool(discovered_files), by_id, gaps, sources_read)
    sandbox_off = [item for item in sandbox_off if item[1] not in settings_that_may_not_load]
    if mcp_files:
        discovered_files.update(mcp_labels)
        sources_read.extend(mcp_read)
    if account_file is not None:
        discovered_files[USER_MCP_SOURCE] = discovered_files[LOCAL_MCP_SOURCE] = account_file[1]
        discovered_files[GLOBAL_CONFIG_SOURCE] = account_file[1]
        if account_read:
            sources_read += [USER_MCP_SOURCE, LOCAL_MCP_SOURCE, GLOBAL_CONFIG_SOURCE]
        if any(entry["source"] == TRUST_SOURCE for entry in account_entries):
            discovered_files[TRUST_SOURCE] = account_file[1]
            sources_read.append(TRUST_SOURCE)
    auto_continue(entries, scopes, sources_read, project_unread, gaps)
    peer_sources = [source for index in range(1, len(paths) + 1)
                    if ((source := f"settings-{index}") in sources_read
                        or by_id.get(f"{source}:settings", {}).get("observations") == ["absent"])]
    peer_warning_sources = {by_id[risk["entry"]]["source"] for risk in risks if risk["rule"] == PEERS.id}
    peer_defaults = {}
    for sources in ([peer_sources] if discovered else [(source,) for source in peer_sources]):
        warned = bool(peer_warning_sources.intersection(sources))
        note = PEER_DELIVERY + ("." if warned else PEER_HOLD_ADVICE)
        if peer_setup(sources, by_id, note) and (warned or any(
                by_id.get(f"{source}:permissions.defaultMode", {}).get("observations", [None])[0] == "bypassPermissions"
                for source in sources)):
            peer_defaults[sources[0]] = note
    goal_loop_hooks(entries)
    if mode_omissions:
        offer_edit = not discovered or (
            not any(gap in LOCAL_GAPS for gap in gaps)
            and not any(entry["name"] == "permissions.defaultMode" for entry in entries))
        entries.extend(mode_omission(source, discovered, explains_auto, offer_edit, release)
                       for source, explains_auto in mode_omissions.items())
    if claude_startup.UNREADABLE in startup_gaps:
        inputs.skipped("Claude Code process", "Could not read the launch options.")
    elif discovered and claude_startup.OUTSIDE not in startup_scope and claude_startup.NO_PROCESS not in startup_gaps:
        inputs.add("Claude Code process")
    risks.extend(startup_risks)
    gaps.extend(startup_gaps)
    launcher_notes = []
    if release:
        gaps = [gap.removesuffix(MISSING_FILE_MODE) + MISSING_FILE_KNOWN
                if gap.endswith(": " + MISSING_FILE_MODE) else gap for gap in gaps]
        if startup:
            launcher_notes.append(startup)
        if (release < claude_launcher.release_key(HOOK_FAILURE_RELEASE)
                and any(risk["rule"] in ("configured_program", "network_access")
                        and by_id[risk["entry"]]["kind"] == "hook"
                        and recommends_failure_block(by_id[risk["entry"]]["facts"]) for risk in risks)):
            upgrade = claude_launcher.upgrade_advice(HOOK_FAILURE_RELEASE)
            if launcher_risks:
                advisory, = launcher_risks
                advisory["advice"] = upgrade
                advisory["explanation"] += f" The advisory fix shipped in `{claude_launcher.FIXED}`."
            else:
                launcher_notes.append(f"{upgrade} Then set the hook to block on failure.")
        if sandbox_default_noted:
            gaps = [gap for gap in gaps if not gap.endswith(": " + AUTO_APPROVAL_UNSET)]
            effect = ("`true` and automatically approves eligible sandboxed Bash commands" if release < claude.BASH_DEFAULT_OFF
                      else "`false` and uses regular permission checks")
            launcher_notes.append(f"With the sandbox enabled, unset `sandbox.autoAllowBashIfSandboxed` defaults to {effect} "
                                  f"in `{version}`.")
    elif check_launcher and (project_bypass or discovered_auto):
        mode = "project bypass" if project_bypass else "startup mode"
        request = f"Check your Claude Code version for {mode}"
        if sandbox_unset:
            approval_check = f"{claude.AUTO_APPROVAL_CHANGE} {request} and sandboxed Bash approvals."
            gaps = [gap.removesuffix(AUTO_APPROVAL_UNSET) + approval_check
                    if gap.endswith(": " + AUTO_APPROVAL_UNSET) else gap for gap in gaps]
        else:
            launcher_notes.append(request + ".")
    if check_launcher and (version or sandbox_unset or project_bypass or discovered_auto):
        for risk in risks:
            if risk["rule"] == PEERS.id:
                risk["_version_covered"] = True
    risks.extend(launcher_risks)
    report_scope = [*(CLOUD_SCOPE if cloud else SCOPE if discovered else SCOPE[1:]), *startup_scope, *launcher_notes]
    account_position = len(report_scope)
    report_scope.append("The auto memory check reports the settings it reads and includes the scanner's environment "
                        "switch during discovery. Memory files, managed memory settings and Claude Code's `--settings` "
                        "are outside that check.")
    local_copy_advice = None
    if private and any(source in sources_read for source in private):
        report_scope.append(PRIVATE_INCLUDED)
        local_copy_advice = {"opening": PRIVATE_INCLUDED + "\n\n", "link": "", "text": PRIVATE_INCLUDED}
    if not private and LOCAL_COPY_GAPS.intersection(gaps):
        usage = source_link(revision, "docs/usage.md") or f"{REPOSITORY}/blob/main/docs/usage.md"
        url = f"{usage}#check-git-status-for-local-settings"
        label = "Check Git tracking and ignore status in Usage"
        launcher, command = rerun or ("stay-safe", "--include-private")
        scan = f"{PRIVATE_SKIPPED} Run: {launcher} {command}"
        markdown_link = f"[{label}]({url})."
        local_copy_advice = {
            "opening": local_copy_opening(gaps, command, launcher),
            "link": markdown_link,
            "text": f"{scan}. {label}: {url}",
        }
        report_scope.append(f"{scan}. {markdown_link}")
    if discovered and not cloud and (
        background_bypass := background_bypass_risk(by_id, source_scopes, user_settings_location, documents, gaps,
                                                   settings_that_may_not_load=settings_that_may_not_load)
    ):
        risks.append(background_bypass)
    managed_policy = {}
    if resolution is not None:
        if windows_policy:
            risks.extend(windows_managed_policy_risks(documents, resolution, legacy_path, gaps))
        else:
            for path, causes, is_folder in claude.managed_access_findings(folder, opened, documents, gaps):
                risks.append(managed_access_risk(folder, path, causes, is_folder, managed_labels))
        if documents:
            managed_policy = managed_policy_report(documents, resolution, gaps, managed_labels)
        report_scope.append(WINDOWS_MANAGED_POLICY_SCOPE if windows_policy else MANAGED_POLICY_SCOPE)
        if any("policyHelper" in source.data for source in resolution.chosen):
            report_scope.append(MANAGED_HELPER_LIMIT)
        base = next((document for document in documents if document.source == "file" and not document.gap), None)
        if base is not None:
            managed_source = claude.MANAGED_SETTINGS_SOURCE
            sources_read.append(managed_source)
            if discovered_files is not None:
                discovered_files[managed_source] = str(base.path)
            value = claude.managed_boolean(base.data.get(claude.MANAGED_HOOKS))
            if value is not None:
                observations = ["true", claude.MANAGED_HOOKS_ON] if value else ["false"]
                entries.append({"id": f"{managed_source}:{claude.MANAGED_HOOKS}", "source": managed_source,
                                "name": claude.MANAGED_HOOKS, "kind": "setting", "observations": observations})
    if discovered_files is not None:
        discovered_files.update(instruction_files)
    from .report import INCIDENT_STATUS, cited_links, mcp_server_tests, mcp_server_withholding
    settings_read = any(source.startswith("settings-") or source == claude.MANAGED_SETTINGS_SOURCE
                        for source in sources_read)
    hook_auto_sources = auto_sources if discovered else list(dict.fromkeys([*auto_sources, *built_in_auto]))
    guards = list(pretool_guards(ordered(risks), by_id))
    if guards:
        if hook_auto_sources:
            warn_about_hook_ask(guards, hook_auto_sources, discovered_files)
        explain_guard_limits(guards)
    for risk in risks:
        entry = by_id.get(risk["entry"])
        if entry is not None:
            qualify_settings_load(risk, entry, settings_that_may_not_load)
    own_loads = claude_skills.command_warning(skill_commands, permission_readers, source_scopes, resolution, risks,
                                              discovered_files, skill_grants)
    from .claude_web import GITHUB_ACTIONS, permission_layers, promote, strings, table
    templates, eligible = github_servers(entries if discovered else ())
    recognized = {server for server, _ in templates.values()}
    for risk in risks:
        if risk["rule"] != "approved_mcp_tools":
            continue
        facts = by_id[risk["entry"]]["facts"]
        allowance = facts["mcp_allow"]
        server, tool = allowance["server"], allowance["tool"]
        if facts["mcp_delete"]:
            server, tool = facts["mcp_allow_name"], "delete_file"
        if server in recognized and tool in GITHUB_ACTIONS:
            if facts["mcp_delete"]:
                risk["_github_route"] = deletion_route(server, recognized, allowance["server"] is None, risk["entry"])
            risk["_github_action"] = GITHUB_ACTIONS[tool]
            risk["_unchecked_rule"] = any(item[3] == "unchecked" for item in allowance["competing"])
    if controls:
        readable = {key: reader for key, reader in permission_readers.items() if key not in settings_that_may_not_load}
        layers, permissions, _ = permission_layers(readable, source_scopes, resolution)
        all_layers, all_permissions, _ = permission_layers(permission_readers, source_scopes, resolution)
        controls = describe_deletion_controls(controls, permissions, layers, all_permissions, all_layers,
                                              recognized, eligible, resolution, entries, local_unread)
    chrome = next((r for r in risks if r.get("_chrome")), None)
    chrome_route = False
    if chrome:
        readable = {source: reader for source, reader in permission_readers.items()
                    if source not in settings_that_may_not_load}
        _, permission_settings, _ = permission_layers(readable, source_scopes, resolution)
        chrome_denies = {parts for data in permission_settings
                         for rule in strings(table(data.get("permissions")).get("deny"))
                         if (parts := claude.mcp_rule(rule)) and parts[0] == "claude-in-chrome"}
        if ("claude-in-chrome", None) in chrome_denies:
            risks.remove(chrome)
            chrome = None
    if chrome:
        mode = (user_mode["observations"] if user_mode and not managed_mode
                and user_mode["source"] not in settings_that_may_not_load else None)
        prompts = "Chrome site approval applies."
        if mode == ["auto"] and user_mode["source"] in auto_sources:
            prompts += (" In auto mode, the extension can skip site approval for a call the classifier approves,"
                        " unless rules deny any site.")
            chrome_route = not chrome_denies
        elif mode == ["bypassPermissions"] and not bypass_off:
            prompts += " In VS Code bypass mode, most browser actions can run without asking."
            chrome_route = True
        chrome["explanation"] += " " + prompts
    implicit_auto = discovered_auto and not auto_surface and (not release or release >= claude.AUTO_DEFAULT)
    uncertain_mode = bool((discovered_auto and (auto_surface or release and release < claude.AUTO_DEFAULT))
                          or (not discovered and mode_omissions)
                          or (startup and not discovered_auto and (not release or release >= claude.AUTO_ELIGIBLE))
                          or (mode_omissions and any(gap in LOCAL_GAPS for gap in gaps)))
    hook_fields = ("handlers", "allowlist", "project", "private", "from_plugin", "from_project", "plugin_advice",
                   "failure_context", "managed_hook_block", "turned_off", "http_list_matched")
    decision_context = {
        "_managed_hooks": managed_hooks, "_discovered": discovered, "inspection_gaps": gaps,
        "sources": inputs.entries, "_settings_that_may_not_load": sorted(settings_that_may_not_load),
        "_hooks": {entry["id"]: {key: entry["facts"][key] for key in hook_fields if key in entry["facts"]}
                   for entry in entries if entry["kind"] == "hook"}}
    selected_results, messages = [], []
    if selected_place is not None or discovered:
        hooks = (claude_decisions.deciding_hooks(decision_context, None, files)
                 + claude_decisions.unread_evidence(decision_context, None, files))
    if selected_place is not None:
        item, mode, uncertain, permissions = selected_file_result(
            selected_place, permission_readers, source_scopes, resolution, hosted or cloud, discovered_files,
            gaps, sources_read, project_unread, settings_that_may_not_load, implicit_auto, uncertain_mode, hooks)
        gaps.extend(disclosure.gaps(item))
        if disclosure.discloses(item):
            risks.append(disclosure.finding(item, disclosure.entry_id()))
        item.pop("_how", None)
        selected_results.append(item)
        messages = list(message_text.routes(entries, eligible, coverage, permissions, item["read"], mode, uncertain, gaps, hooks))
        for route in messages:
            if route["send"] == disclosure.UNDECIDED:
                gaps.append(f"Check the server and permission rules for {route['rule']}.")
        possible = [route for route in messages if disclosure.discloses(route)]
        if possible:
            risks.append(message_text.finding(possible, disclosure.entry_id()))
    other_results = []
    if discovered:
        other_results = other_project_items(others or [other_projects.INSIDE], other_place or selected_file_place((), plugin_home),
                                            permission_readers, source_scopes, resolution,
                                            discovered_files, gaps, sources_read, project_unread,
                                            settings_that_may_not_load, implicit_auto, uncertain_mode, hooks, release, hosted or cloud)
    if others is not None:
        gaps.extend(other_projects.gaps(other_results))
        if risk := other_projects.finding(other_results, other_projects.entry_id()):
            risks.append(risk)
        other_projects.public(other_results)
    citations = [*risks, *(entry for entry in entries if "incidents" in entry)]
    prompted, edit_tools, skill_actions, skill_details, skill_commands = promote(
        risks, permission_readers, source_scopes, resolution, discovered, hosted or cloud, eligible,
        unread, settings_that_may_not_load, bypass_requests, skill_grants, entries, gaps, chrome_route)
    limit = account_advice(risks, entries, paths, discovered, remote_known, settings_that_may_not_load, chrome, local_unread)
    if limit:
        report_scope.insert(account_position, limit)
    skill_note = ""
    if skill_details:
        skill_note = skills.approval_note(skill_details, any(risk.get("_skill_grant") for risk in risks))
    if own_loads:
        skill_note = f"{skills.own_load_warning(own_loads)} {skill_note}".rstrip()
    if skill_note:
        report_scope.append(skill_note)
    links = cited_links(citations, revision, gaps, catalog,
                        additional=(INHERITED_CREDENTIALS_INCIDENT,) if settings_read else ())
    if settings_read:
        incident = INHERITED_CREDENTIALS_INCIDENT
        citation = f"[{incident}]({links[incident]})" if incident in links else incident
        report_scope.append("API keys in the environment Claude Code starts with can reach its commands. "
                            "To check which names a command receives, run stay-safe with only `--check-env` "
                            f"in an interactive terminal in the Claude Code session you want to check. See {citation} "
                            f"({INCIDENT_STATUS}).")
    gaps.extend(f"Incomplete fingerprint: {name} could not be read." for name, value in hashes.items() if value is None)
    if revision is None:
        gaps.append(GAP)
    gap_advice = {gap: SELECTED_WORM_STEP for gap in gaps if SELECTED_WORM_GAP.search(gap)}
    unloaded_note = UNLOADED_SETTINGS_NOTE.format(", ".join(f"`{path}`" for path in unloaded_settings))
    server_source, github = github_write_advice(templates, prompted)
    sharing = [risk for risk in risks if risk["rule"] == claude.PUSHES.id or risk.get("_sharing")]
    if github and not sharing:
        entries.append({"id": f"{server_source}:github-mcp-ask", "source": server_source, "name": "github-mcp-ask",
                        "kind": "setup note", "observations": [github], "facts": {}})
    option_note = claude.PUSH_OPTIONS_NOTE
    mcp_note = github or "Bash rules don't cover MCP tools."
    for risk in sharing:
        rules = risk.get("_permission_change", (None, None, ()))[2]
        notes = []
        if option_note and any(rule.startswith("Bash(git -") for rule in rules):
            notes.append(option_note)
            option_note = ""
        if mcp_note:
            notes.append(mcp_note)
            mcp_note = ""
        for field in ("advice", "_change_outcome", "_web_detail"):
            if field in risk and notes:
                risk[field] += " " + " ".join(notes)
    changes = grouped_changes(risks, source_scopes, sandbox_edit_source, feature_pushes.remaining_asks, option_note)
    if not cloud and not hosted:
        implicit_source = user_sources[0] if implicit_auto and not uncertain_mode and not (
            resolution and resolution.uncertain) else None
        entries.extend(subagent_launch_notes(permission_readers, source_scopes, resolution, discovered, implicit_source))
        entries.extend(bash_ask_notes(hook_auto_sources, discovered, permission_readers, changes, feature_pushes.managed_only, risks))
    proposal = SettingsProposal(changes, permission_readers, source_scopes, settings_that_may_not_load,
                                feature_pushes.managed_only, resolution and resolution.uncertain)
    sandbox_reads = sandbox_read_blocks(summary_snapshots, discovered, by_id, gaps, proposal,
                                        "project" in source_scopes.values() and project_place(),
                                        settings_that_may_not_load=settings_that_may_not_load)
    if not scoped_bypass:
        proposal.replace_bypass()
    shared_project_approval = sum(from_mcp_file(risk["entry"]) and MCP_AFTER_TRUST in risk["explanation"]
                                  for risk in risks) > 1
    for risk in risks:
        if risk.get("_mode") == "auto" and risk.get("_permission_change"):
            risk["_short_asks"] = risk["_permission_change"][2]
        risk.pop("_permission_change", None)
        if missing := risk.pop("_home_denies", None):
            paste = changes.get("paste", {})
            if discovered or paste.get("file") == risk["entry"].partition(":")[0]:
                proposed = paste.get("settings", {}).get("permissions", {}).get("deny", [])
                missing = [rule for rule in missing if rule not in proposed]
            if missing:
                action = "ask your administrator to include" if proposal.locked else "add"
                rules = series([f"`{rule}`" for rule in missing])
                risk["advice"] += f" If starting in your home folder, {action} {rules}."
        if from_mcp_file(risk["entry"]) and shared_project_approval and MCP_AFTER_TRUST in risk["explanation"]:
            risk["explanation"] = risk["explanation"].replace(" approves it" + MCP_AFTER_TRUST, " lists this server as approved.")
            risk["_shared_project_approval"] = True
        if "_title" in risk and "title" not in risk and "_opening" not in risk:
            risk["_opening"] = risk["explanation"]
            risk["explanation"] = f"{risk['_title']} {risk['_opening']}"
        elif "title" not in risk and "_title" not in risk:
            risk["_title"], risk["_opening"] = finding_sentences(risk["explanation"])
        if risk["rule"] == ALLOWED_DOMAINS.id:
            risk["_title"] = risk["_title"].rstrip(".")
        append_finding_explanation(risk, settings_file_read, cloud)
        if risk.get("_shared_project_approval"):
            risk["explanation"] += " " + MCP_PROJECT_TRUST
        if risk.get("_mcp_without_asking"):
            risk["explanation"] += " " + MCP_WITHOUT_ASKING
    if any(risk["rule"] == PROJECT_LAUNCH.id for risk in risks):
        report_scope.append(LAUNCH_ACCESS)
    parent_mcp_note = parent_note(mcp_labels)
    login_count, warnings, short_logins = login_warnings(risks, {f"settings-{i}": path for i, path in enumerate(paths, 1)}, files)
    report = {"format_version": 3, "harness": HARNESS, "_auto_sources": hook_auto_sources, **decision_context, "provenance": provenance, "scope": report_scope + read_note() + parent_mcp_note + protections,
            "_broad_reads": others is None and any(value == answers.ALREADY_APPROVED for row in other_results
                                                    for key, value in row["decisions"].items() if key != "Read tool"),
            "_sandboxed_npm": sandboxed_npm,
            "_protection_notes": protections,
            "_helper_decisions": helpers,
            "_selection_count": 0 if discovered else len(paths),
            "_edit_tools": edit_tools,
            "_login_warnings": warnings,
            "_short_logins": short_logins,
            "_login_count": login_count,
            "_skill_actions": skill_actions,
            "_skill_file": skill_grants[0][0] if len(skill_grants) == 1 else None,
            "_skill_commands": skill_commands,
            "_github_controls": controls,
            "_skill_note": skill_note,
            "_skill_loads": bool(own_loads),
            "_implicit_auto": implicit_auto,
            "_uncertain_mode": uncertain_mode,
            **({"selected_file": selected_results} if selected is not None else {}),
            **({"other_projects": other_results} if others is not None else {}),
            "_new_user_asks": bool(discovered and not (cloud or hosted or proposal.locked or resolution and resolution.uncertain)
                                   and any(scope == "user" and by_id.get(f"{source}:settings", {}).get("observations") == ["absent"]
                                           for source, scope in source_scopes.items())),
            "_ask_targets": [source for source, settings in proposal.files.items()
                             if not proposal.locked and isinstance(settings.get("permissions", {}), dict)
                             and isinstance(settings.get("permissions", {}).get("ask", []), list)
                             and all(isinstance(rule, str) for rule in settings.get("permissions", {}).get("ask", []))],
            "_custom_home": bool(os.environ.get("CLAUDE_CONFIG_DIR")),
            "_managed_bypass_path": managed_bypass_path,
            "_managed_gap_labels": managed_gap_labels,
            "_scoped_bypass": scoped_bypass,
            **launcher_scope,
            "_launcher_notes": launcher_notes,
            "_first_unread_instruction": first_unread,
            "_scope_file_notes": (read_note() if first_unread else read_note(RECOGNIZED)) + parent_mcp_note,
            "_startup_scope": startup_scope,
            "_local_copy_advice": local_copy_advice,
            "_private_included": bool(private and local_copy_advice),
            "_private_requested": bool(private),
            "_private_sources": tuple(private),
            "_sandbox_off": sandbox_off,
            "_sandbox_on_source": sandbox_on_source,
            "_sandbox_reads": sandbox_reads,
            "_configured_blocks": [entry["id"] for entry in entries if entry["kind"] == "MCP server"
                                   and (start := entry["facts"].get("literal_start"))
                                   and tuple(start["serverCommand"]) in blocked_commands],
            "_blockable": claude.blockable_servers(entries, coverage, private_starts),
            "_duplicate_mcp_notes": duplicate_mcp_notes(definitions),
            "_uncertain_mcp_disables": [
                entry["id"] for entry in entries if (disables := entry.get("facts", {}).get("mcp_disables"))
                and settings_that_may_not_load.issuperset(disables) and not entry["facts"].get("mcp_disabled")
                and entry["facts"]["mcp_toggle_name"] not in (claude.COMPUTER_USE, *claude.OTHER_RESERVED_MCP_NAMES)],
            "_uncertain_mcp_approvals": [
                entry["id"] for entry in entries if (facts := entry.get("facts", {})).get("mcp_approval")
                and settings_that_may_not_load.intersection(facts.get("settings_dependencies", ()))],
            "_uncertain_project_auto": discovered_auto and any(
                source_scopes.get(source) == "project" and source in settings_that_may_not_load for source in auto_sources),
            "_sandbox_edit_source": sandbox_edit_source,
            "_cloud": cloud,
            "_hosted": cloud or hosted,
            **({"auto_memory": memory} if memory else {}),
            **({"unloaded_parent_settings": unloaded_note} if unloaded_settings else {}),
            **({"cross_session_inbound_defaults": peer_defaults} if peer_defaults else {}),
            **({"project_settings_note": {"source": project_guard_sources[0], "message": PROJECT_SETTINGS_NOTE}}
               if project_guard_sources else {}),
            "file_inspection": "incomplete" if gaps else "complete for supported fields", "sources_read": sources_read,
            "catalog": [{k: v for k, v in entry.items() if k != "facts"} for entry in entries
                        if entry["kind"] != "sandbox reads"],
            **mcp_server_tests(entries),
            **mcp_server_withholding(entries, revision),
            **financial_services.report_field(entries),
            "_source_scopes": source_scopes,
            "_skill_labels": {entry["source"]: entry["facts"]["skill"] for entry in skill_entries},
            "_user_settings_location": user_settings_location,
            "risks": risks, "grouped_changes": changes, "incident_status": INCIDENT_STATUS,
            "incident_links": links, **({"gap_notes": gap_notes} if gap_notes else {}),
            **({"auto_mode_script_scope": AUTO_SCRIPT_SCOPE} if explicit_auto or discovered_auto else {}),
            **({"gap_advice": gap_advice} if gap_advice else {}),
            **({"managed_policy": managed_policy} if managed_policy else {})}
    report["_load_warning"] = warning
    report["_project_container_error"] = project_container_error
    report["_cloud_load_gap"] = problem if project_container_error and claude.PROJECT_CLOUD_NOTE in problem else None
    claude_decisions.label(report, discovered_files)
    mode = "default"
    unsupported_mode = False
    if discovered:
        layers, _ = selected_layers(permission_readers, source_scopes, resolution)
        mode = disclosure.claude_mode(layers, implicit_auto, False)
        unsupported_mode = mode not in disclosure.ASK_MODES or mode == "dontAsk" and (hosted or cloud)
    for risk in risks:
        if unsupported_mode and risk["rule"] == "saved_approval" and "tool: Bash" in risk["configured_evidence"]:
            report["_unsupported_shell_mode"] = True
            risk["_base_decision"] = risk["decision"] = answers.UNKNOWN
            risk.setdefault("_who_check", ("the permission mode", "the permission mode"))
        if risk["rule"] != UNREVIEWED_PROGRAM.id or not (match := by_id[risk["entry"]]["facts"]["match"]):
            continue
        if unsupported_mode:
            report["_unsupported_shell_mode"] = True
        key, check = match
        if unread:
            check = unread[0]
        elif hosted or cloud or report["_implicit_auto"] or report["_uncertain_mode"]:
            check = "the session permission mode"
        base = {"allow": answers.ALREADY_APPROVED, "deny": answers.BLOCKED}.get(key, answers.YOU)
        if unsupported_mode or uncertain_mode or (check and key != "deny"):
            check = check or "the permission mode"
            base = answers.UNKNOWN
            risk["_who_check"] = (check, check)
        source = risk["entry"].partition(":")[0]
        decision, hook = claude_decisions.settle(base, ["Bash"], report["_deciding"][source], mode)
        risk["_base_decision"], risk["decision"] = base, decision
        if hook:
            risk["_who_check"] = hook
        if decision == answers.ALREADY_APPROVED and not proposal.locked:
            effect = "block" if mode == "dontAsk" else "require approval for"
            risk["advice"] += f" To {effect} Node commands, add `Bash(node *)` to `permissions.ask`."
    if local_copy_advice and any(claude_decisions.local_answer(report, risk) for risk in risks):
        name = "`.claude/settings.local.json`."
        local_copy_advice["opening"] = local_copy_advice["opening"].replace(name, name + " It can change who decides.", 1)
    claude_instruction_state.add_states(report, feature_pushes.global_instructions, permission_readers, discovered_files,
                                        unsupported_mode, mode)
    disclosure.settle_claude(report, discovered_files)
    if messages:
        message_text.settle_routes(report, messages, discovered_files)
    for risk in risks:
        if risk["rule"] == CREDENTIALS.id and "DATABASE_URL" in by_id[risk["entry"]]["facts"]["names"]:
            claude_decisions.database_client(report, risk, permission_readers, source_scopes, resolution, files,
                                             unread or unread_settings_source or local_unread, excluded)
    return report


def duplicate_mcp_notes(definitions):
    notes = {}
    compared = False
    for first, *others in definitions.values():
        if not others:
            continue
        closest = first["facts"]["mcp_file"]
        paths = [f"`{closest}` (closest)"]
        for other in others:
            facts = other["facts"]
            position = "" if facts["mcp_named"] else f" (server {other['name'].split('#')[1]})"
            paths.append(f"`{facts['mcp_file']}`{position}")
        notes[first["id"]] = "  - Duplicate: " + ", ".join(paths) + "."
        if not compared and closest == MCP_FILE and len(others) == 1 and others[0]["facts"]["mcp_file"] == "../.mcp.json":
            notes[first["id"]] += "\n- Claude Code 2.1.348 chose this folder over its parent in a two-file Linux test."
            compared = True
    return notes


def qualify_settings_load(risk, entry, uncertain_sources):
    if not uncertain_sources:
        return
    dependencies = set(risk.get("_settings_dependencies", ()))
    dependencies.update(risk.get("_hook_ask_sources", ()))
    dependencies.update(entry["facts"].get("settings_dependencies", ()))
    dependencies.add(entry["facts"].get("plugin_settings_source"))
    observation = next(iter(entry["observations"]), "absent")
    if observation != "absent" and not observation.endswith(" (default)"):
        dependencies.add(entry["source"])
    if sources := sorted(dependencies & uncertain_sources):
        risk["_uncertain_settings"] = sources
        note = risk.get("state_note")
        risk["state_note"] = " ".join(filter(None, (SETTINGS_MAY_NOT_LOAD, note)))


def append_finding_explanation(risk, settings_file_read, cloud):
    if "_web_group" in risk or answers.UNKNOWN in risk.get("_github_limits", ""):
        return
    rule = risk["rule"]
    if rule in (INSTRUCTED_PUSHES.id, INSTRUCTED_DATABASE.id, INSTRUCTED_ENV_READS.id,
                INSTRUCTED_EDITS.id, INSTRUCTED_DELETES.id, INSTRUCTED_NETWORK.id, HOSTS.id,
                "approved_mcp_tools", "network_access", "configured_program", "computer_use"):
        if "_decision" in risk:
            return
        name = risk["entry"].partition(":")[2]
        why = WHY[rule]
        if "_edit_paths" in risk:
            why = ("This applies when Claude Code loads this file. An `Edit` deny limits file tools. "
                   "Project `denyWrite` entries limit sandboxed commands.")
        elif rule == INSTRUCTED_PUSHES.id:
            why = why.format(PUSH_SETTINGS_DETAIL if settings_file_read else ".")
        elif rule == "network_access" and (blocked := blocked_allowance(risk)):
            why = ("Claude Code checks deny rules before allow rules, so this allow rule cannot permit WebFetch calls while "
                   f"rule {blocked[1]} of `permissions.deny` stays.")
        elif rule == "approved_mcp_tools" and mcp_overridden(risk["configured_evidence"]):
            why = MCP_OVERRIDDEN
        elif rule == "configured_program":
            if name in COMMAND_MESSAGES and not cloud:
                return
            if name == "sshHostCommands":
                why = "Changing an entry’s command or the script it calls changes what Desktop can run on your computer."
        risk["explanation"] = f"{risk['explanation']} {why}"
        if "_opening" in risk:
            risk["_opening"] = " ".join(filter(None, (risk["_opening"], why)))


EDIT_DETAIL_LIMIT = 350


def compact_edit_finding(risk, number, revision, shared):
    paths = risk["_edit_paths"]
    source = risk["_edit_source"]
    url = source_link(revision, f"docs/rules.md#{risk['rule']}")
    rule = f"[Rule]({url})" if url else f"Rule `{risk['rule']}`"
    advice = risk["advice"]
    setup = risk["_edit_shared"]
    lead = f"Claude may still edit files despite `{source}`."
    if risk["_edit_unread"]:
        lead = f"Edit limits in `{source}` could not be confirmed."
    if len(advice) <= EDIT_DETAIL_LIMIT:
        unlisted = [f"`{path}`" for path in paths
                    if f"`./{path.rstrip('/')}`" not in advice and f"Edit(./{path}{'**' if path.endswith('/') else ''})" not in advice]
        if unlisted:
            lead += " Paths: " + series(unlisted) + "."
    summary = len(advice) + len(lead) > EDIT_DETAIL_LIMIT
    if summary:
        count = f"{len(paths)} paths" if len(paths) > 1 else "one path"
        lead = f"`{source}` asks Claude not to edit {count}."
        status = "Some settings were unread." if risk["_edit_unread"] else "Settings leave gaps."
        setup = f"{status} For the full list and settings advice, use JSON (`--format json`)."
        advice = setup
    if setup:
        first = shared.setdefault(setup, number)
        if first != number:
            advice = advice.removesuffix(setup).rstrip()
            if not advice:
                label = "JSON command" if summary else "settings advice"
                advice = f"See the {label} in [finding {first}](#{finding_target(first)})."
    return f"### {HARNESS} finding {number}\n\n{lead} {rule}\n\n*What to do:* {advice}"


def markdown(report, files=None, *, launch_context=None, share_script_allowance=True, summary=None, stories=None):
    from .report import (
        PLACE, compact_project_finding, compact_project_title, compact_scheduled_launch, count, finding_evidence,
        group_markdown_launches, group_mcp_warnings, launch_source_links, launch_access_markdown, launch_markdown,
        launch_markdown_heading, launch_overview_note, local_setup_lines, made_by,
        mcp_server_tests_markdown, mcp_server_withholding_markdown, mcp_warning_details, ordered, server_warning,
        overview_label, separate_launch_rows, shared_launch_guidance, shares_numbered_launch_guidance, summary_line, titled_lead,
    )
    stories = {} if stories is None else stories
    files = {source: path for source, path in (files or {}).items() if path is not None}
    grouped, mcp_warnings = group_mcp_warnings(ordered(report["risks"]))
    flags, risks, approvals = group_claude_findings(grouped)
    finding_count = len(report["risks"]) - len(flags) - sum(len(group) - 1 for group in approvals.values())
    risks, grouped_launches = group_markdown_launches(risks)
    gaps = report["inspection_gaps"]
    script_scope = report.get("auto_mode_script_scope")
    not_checked = len(gaps) + bool(script_scope)
    sources = report["sources_read"]
    settings = [source for source in sources if source.startswith("settings-") or source == claude.MANAGED_SETTINGS_SOURCE]
    multiple_settings = len(settings) > 1
    uncertain_sources = set(report.get("_settings_that_may_not_load", ()))
    uncertain_sandbox_findings = {number for number, risk in enumerate(risks, 1)
                                  if uncertain_sources.intersection(risk.get("_sandbox_dependencies", ()))}
    skill_note = report.get("_skill_note")
    assessed = bool(sources or risks or flags or skill_note)
    if assessed:
        lines = [f"# {HARNESS} configuration diagnostic", "",
                 f"{count(finding_count, 'finding', 'findings')}, {count(not_checked, 'thing', 'things')} not checked.", ""]
    else:
        lines = [f"# {HARNESS}: not assessed.", ""]
    if skill_note:
        if not finding_count:
            lines[2] = f"{count(len(report['_skill_actions']), 'skill action', 'skill actions')}, {count(not_checked, 'thing', 'things')} not checked."
        lines.extend([skill_note, ""])
    if summary is None and (advice := report.get("_local_copy_advice")):
        lines[2:2] = advice["opening"].splitlines()
    logins = report.get("_login_warnings")
    if logins:
        lines.extend([*logins, ""])
    after_counts = len(lines)
    paste_settings = report["grouped_changes"].get("paste", {}).get("settings", {})
    if report.get("_sandboxed_npm") and not paste_settings.get("sandbox"):
        lines.extend([NPM_CACHE, ""])
    windows = sys.platform == "win32" and all(risk["rule"] != "unsandboxed_reads" for risk in risks)
    sandbox_off = report.get("_sandbox_off", [])
    sandbox_edits = {edit["file"] for edit in report["grouped_changes"]["edits"] if edit["setting"] == "sandbox"}
    sandbox_paragraphs = [label for label, source in sandbox_off
                          if source not in sandbox_edits and (source is not None or not sandbox_edits)]
    managed_switch = next((entry for entry in report["catalog"]
                           if entry["name"] == "sandbox.enabled" and entry.get("configured_in")), None)
    for number, source in enumerate(sandbox_paragraphs):
        note = f" {WINDOWS_SANDBOX}" if windows and number == 0 else ""
        if managed_switch and managed_switch["observations"] == ["false"]:
            action = "" if any(risk["rule"] == READS for risk in risks) else (
                " Ask your administrator to set `sandbox.enabled` to `true`.")
            lines += [f"Managed policy in `{managed_switch['configured_in']}` leaves the Bash sandbox off as configured."
                      f"{action}{note}", ""]
            continue
        if source is not None:
            subject = f"`{source}` leaves"
        elif multiple_settings:
            names = series([f"`{files.get(setting, setting)}`" for setting in settings], " and ")
            subject = f"The settings in {names} leave"
        else:
            subject = "These settings leave"
        lines += [f"{subject} the Bash sandbox off. If a command runs, this sandbox won't limit which files it can change. "
                  f"To enable the Bash sandbox, set `sandbox.enabled` to `true`.{note}", ""]
    for sentence in report.get("_sandbox_reads", []):
        lines += [sentence, ""]
    if sources:
        names = series(list(dict.fromkeys(f"`{files.get(s) or s}`" for s in sources)), " and ")
        lines += [f"stay-safe read your Claude Code settings in {names} without starting Claude Code.", ""]
    elif gaps:
        lines += [f"{NO_SETTINGS_READ} See Not checked for the reason.", ""]
    else:
        lines += ["stay-safe found no Claude Code settings file to read.", ""]
    if launcher_status := report.get("launcher_version_status"):
        lines += [launcher_status, ""]
    for note in report.get("_launcher_notes", ()):
        lines += [note, ""]
    cloud = report.get("_cloud", False)
    user_settings_location = report.get("_user_settings_location", DEFAULT_USER_SETTINGS_LOCATION)
    if cloud:
        lines += [CLOUD_CONTEXT, ""]
    blocks, titles = [], []
    hook_mode_edits = {}
    conditions = SharedConditions()
    hooks = report.get("_hooks", {})
    for number, risk in enumerate(risks, 1):
        if mode := risk.get("_mode"):
            conditions.add(mode, risk["entry"].partition(":")[0], number)
        if risk["rule"] in ("configured_program", "network_access") and risk["entry"] in hooks:
            for condition in hook_conditions(hooks[risk["entry"]]):
                conditions.add("hook", condition, number)
    first_launch = next((number for number, risk in enumerate(risks, 1) if risk["rule"] == PROJECT_LAUNCH.id), None)
    separate = separate_launch_rows(risks)
    compact_launches = {number for number, risk in enumerate(risks, 1)
                        if compact_scheduled_launch(risk, number, first_launch)
                        or (separate and number != first_launch and risk.get("_alias_repair"))}
    shared_guidance = shared_launch_guidance(report["risks"])
    shared_launches = {number for number, risk in enumerate(risks, 1)
                       if shared_guidance and risk["rule"] == PROJECT_LAUNCH.id and not risk.get("_scheduled_launch")}
    shared = shared_guidance and shares_numbered_launch_guidance(risks)
    shared_fixes = shared_launches if len(shared_launches) > 1 else set()
    proposal_lines = "paste" in report["grouped_changes"] or "manual" in report["grouped_changes"]
    change_lines, change_references = (
        changes_markdown(report, risks, files, conditions, compact_launches, shared_fixes, separate, multiple_settings)
        if proposal_lines or any(risk["rule"] != READ_TOOL_ENV.id for risk in risks) else ([], {}))
    sandbox_edit_source = report.get("_sandbox_edit_source")
    sandbox_edit_path = change_location(sandbox_edit_source, files) if sandbox_edit_source else None
    claude_launches = [number for number, risk in enumerate(risks, 1)
                       if risk["rule"] == PROJECT_LAUNCH.id and risk.get("_claude_launch")]
    load_notes = {}
    null_proxy_sources = {source for source, _, message in (gap.partition(": ") for gap in gaps)
                          if message.startswith(claude.NULL_PROXY_PORT_GAP)}
    script_notes_shown = set()
    gateway_check_shown = False
    bypass_version_finding = None
    launch_links = launch_source_links(risks, finding_target, grouped_launches, approvals=report["risks"])
    session = []
    explanations = set()
    first_keychain = None
    token_rules = {}
    for item in report["risks"]:
        if item.get("_github_token"):
            origin, _, key = item["entry"].partition(":")
            token_rules.setdefault(origin, []).append(key.rsplit(".", 1)[-1])
    keychain_fixes = set()
    shortcut = WHAT["saved_approval", None]
    shared_shortcut = sum(1 for risk in report["risks"] if risk["rule"] == "saved_approval"
                          and "advice" not in risk and scope(risk) is None
                          and not claude.credential_note(risk["configured_evidence"])) > 1
    approval_scope_shown = shortcut_shown = False
    approval_rows = []
    shared_edit_advice = {}
    rows = ((number, risk, member) for number, risk in enumerate(risks + flags, 1)
            for member in approvals.get(id(risk), (risk,)))
    for number, representative, risk in rows:
        grouped = grouped_launches.get(risk["entry"], ())
        if "_edit_paths" in risk:
            titles.append(risk["title"])
            blocks.append(compact_edit_finding(risk, number, report["provenance"]["source_revision"], shared_edit_advice))
            continue
        if risk["rule"] == MODEL_SHELL.id or risk.get("_gemini_hook_signature") or number in shared_launches:
            titles.append(compact_project_title(risk, grouped, shared))
            guidance = finding_target(first_launch) if first_launch and number != first_launch else None
            blocks.append(compact_project_finding(report, risk, f"{HARNESS} finding {number}", risks,
                                                  guidance=guidance, shared=shared,
                                                  grouped=grouped, separate=separate, stories=stories))
            continue
        source, _, name = risk["entry"].partition(":")
        path = f"`{files[source]}`" if source in files else f"`<{source}>`"
        title, lead, how, step = finding(risk, path, name.rsplit(".", 1)[-1],
                                         hooks.get(risk["entry"]),
                                         report.get("_source_scopes", {}).get(source), cloud,
                                         report.get("_hosted", cloud), conditions=conditions,
                                         finding_number=number,
                                         user_settings_location=user_settings_location,
                                         sandbox_edit_path=sandbox_edit_path,
                                         change_reference=change_references.get(number))
        if risk["rule"] == MODEL_GATEWAY.id and "_launch_location" not in risk and not gateway_check_shown:
            step += ("\n\n*Check:* In a project you trust, type `/status` in Claude Code "
                     "to see the address and proxy it's using.")
            gateway_check_shown = True
        if risk.get("_possible_import"):
            how = ""
        if advice := risk.get("_hook_ask_advice"):
            shared = next((reference for previous, reference in change_references.items()
                           if individual_change(risks[previous - 1], report, files) == advice), None)
            reference = f"See {shared} to select default mode." if shared else (
                f"See [finding {number}](#{finding_target(number)}) to select default mode.")
            step = step.replace("*What to do:* ", f"*What to do:* {reference if shared else advice} ", 1)
            hook_mode_edits.update(dict.fromkeys(risk["_hook_ask_sources"], reference))
        step = conditions.bash_advice(step, number)
        if report.get("_discovered") and risk["rule"] == "commands_without_prompts" and PROJECT_BYPASS_VERSION in lead:
            if bypass_version_finding is None:
                bypass_version_finding = number
            else:
                target = finding_target(bypass_version_finding)
                lead = lead.replace(PROJECT_BYPASS_VERSION,
                                    f"See [finding {bypass_version_finding}](#{target}) for the version limit.", 1)
        script_note = RESTORED_SCRIPT_ALLOWANCE if risk.get("_auto_code") else SCRIPT_ALLOWANCE
        if share_script_allowance and risk["rule"] == "saved_approval" and script_note in lead:
            if script_note in script_notes_shown:
                lead = lead.replace(script_note + " ", "", 1)
            script_notes_shown.add(script_note)
        if multiple_settings and (allowance := risk.get("_allowance")):
            title = risk["_title_template"].format(allowance=f"{allowance} in `{files.get(source, source)}`")
        if "workspace_trust" in risk and not from_mcp_file(risk["entry"]):
            lead += f"\n\n{risk['workspace_trust']}"
        if state_note := risk.get("state_note"):
            for dependency in risk.get("_uncertain_settings", ()):
                if dependency in load_notes:
                    first = load_notes[dependency]
                    if first == number:
                        continue
                    label = files.get(dependency, dependency)
                    lead += f"\n\nSee [finding {first}](#{finding_target(first)}) about loading `{label}`."
                else:
                    load_notes[dependency] = number
                    label = f" File: `{files.get(dependency, dependency)}`." if multiple_settings else ""
                    lead += f"\n\n**{SETTINGS_MAY_NOT_LOAD}**{label}"
            remaining = state_note.removeprefix(SETTINGS_MAY_NOT_LOAD).strip() if risk.get("_uncertain_settings") else state_note
            remaining = remaining.removesuffix(LOCAL_HOOK_COMMAND)
            if remaining:
                lead += f"\n\n**{remaining}**"
        if risk["rule"] == PROJECT_LAUNCH.id:
            title = launch_markdown_heading(risk, number in compact_launches)
            lead, how, step = launch_markdown(risk, number, first_launch, finding_target, risks,
                                              grouped, shared_bypass=shared_guidance and not separate)
        observation = risk["rule"] in ("startup_connection", CLAUDE_STARTUP.id, KUBERNETES_MCP.id, MCP_READ_ONLY_WARNING.id, PROJECT_MEMORY.id,
                                       MANAGED_SETTINGS_MODE.id, *WINDOWS_MANAGED_RULES)
        kind = "instruction file" if source.startswith(INSTRUCTION_SOURCE.format('')) else "setting"
        if risk["entry"] == "project:env":
            kind = "file count"
        elif risk["rule"] == FORKED_SKILL_HOOKS.id or source == "skill-grant":
            kind = "skill frontmatter"
        elif risk["rule"] == CLAUDE_STARTUP.id:
            kind = "permission mode" if risk["entry"] == claude_startup.LIVE_BYPASS else "start-up option"
        elif risk["rule"] == CLAUDE_RELEASE_ADVISORY.id:
            kind = "launcher"
        elif risk["rule"] in (MANAGED_SETTINGS_MODE.id, *WINDOWS_MANAGED_RULES):
            kind = "policy access"
        if risk["rule"] in ("configured_program", "saved_approval"):
            lead += launch_links.get(risk["entry"], "")
        warnings = mcp_warnings.get(risk["entry"], ()) if risk["rule"] == "configured_program" else ()
        details, step = mcp_warning_details(warnings, report, step)
        lead = lead.strip()
        target = f"{HARNESS} finding {number}"
        evidence, footer = finding_evidence(report, risk, kind, how, stories, target,
                                           number in compact_launches, separate and risk["rule"] == PROJECT_LAUNCH.id, observation)
        if "_web_group" in risk and not risk.get("_skill_grant"):
            position = name.rsplit(".", 1)[-1]
            if report.get("_source_scopes", {}).get(source) == "managed":
                location = next(row["configured_in"] for row in report["catalog"] if row["id"] == risk["entry"])
                footer = (f"*Change it:* Ask your administrator to remove rule {position} of `permissions.allow` "
                          f"in `{location}`.\n\n*Check:* Confirm the change with your administrator.\n\n{footer}")
            else:
                change, check = approval_edit(position, path)
                footer = f"{change}\n\n{check}\n\n{footer}"
        if note := risk.get("_github_token"):
            lead = lead.removesuffix(" " + note)
            if positions := token_rules.pop(source, None):
                if len(positions) > 1:
                    numbers = series(sorted(positions, key=int), " and ")
                    note = f"Allow rules {numbers} cover `gh auth token`, which can print your GitHub token."
                footer = f"{note}\n\n{footer}"
        if fix := risk.get("_keychain"):
            from .claude_web import ITEM_PROMPTS, KEYCHAIN, KEYCHAIN_NOTE
            note = KEYCHAIN_NOTE
            advice = fix + ITEM_PROMPTS
            if first_keychain is None:
                first_keychain = number
                if (risk is not representative or KEYCHAIN not in evidence) and KEYCHAIN in report["incident_links"]:
                    note = note.replace(KEYCHAIN, f"[{KEYCHAIN}]({report['incident_links'][KEYCHAIN]})")
            else:
                note = ("Same Keychain risk." if first_keychain == number else
                        f"See [finding {first_keychain}](#{finding_target(first_keychain)}) for the Keychain risk.")
                advice = "" if fix in keychain_fixes else fix
                step = step.replace(f"*What to do:* {fix}{ITEM_PROMPTS}",
                                    f"*What to do:* {advice}" if advice else "").strip()
            keychain_fixes.add(fix)
            if "_web_group" in risk and risk is not representative:
                footer = f"{note} {advice}".rstrip() + "\n\n" + footer
            else:
                lead = lead.replace(KEYCHAIN_NOTE, note)
                if "_web_group" in risk:
                    step += " " + advice
        if number > len(risks):
            option, _, explanation = lead.partition(". ")
            if explanation in explanations:
                lead = option + "."
            explanations.add(explanation)
            session += [lead, "", *chalkbadger_data.finding_warning_lines(risk), step, "", footer, ""]
            if risk is flags[-1]:
                session += [evidence, ""]
            continue
        if warning := risk.get("_skill_warning"):
            warning = warning.replace(" run unprompted ", " run without asking ")
            link = claude_skills.incident_link(report["incident_links"])
            if risk is not representative or link not in evidence:
                warning += f" See {link}."
            footer = f"{footer}\n\n{warning}" if "_web_group" in risk else f"{warning}\n\n{footer}"
        if WHY["saved_approval"] in lead:
            if approval_scope_shown:
                lead = lead.replace(WHY["saved_approval"], "").strip()
            elif risk.get("_web_evidence") and not shared_shortcut:
                lead = lead.replace(WHY["saved_approval"], "Check its scope.")
            else:
                approval_scope_shown = True
        if shortcut in step:
            if shortcut_shown:
                step = step.removeprefix(f"*What to do:* {shortcut}\n\n").replace(" " + shortcut, "")
            shortcut_shown = True
        lead = titled_lead(title, lead)
        if note := risk.get("_github_token"):
            lead = lead.replace(" " + note, "", 1)
        if "_server_warnings" in risk:
            lead, step = server_warning(risk, lead, step)
            title = overview_label(risk, title)
        if risk is not representative:
            approval_rows.extend([footer] if "_web_group" in risk else filter(None, (lead, step, footer)))
            if risk is approvals[id(representative)][-1]:
                blocks[-1] += "\n\n" + "\n\n".join(approval_rows)
                approval_rows.clear()
            continue
        group = approvals.get(id(risk))
        if "_web_group" not in risk and group:
            location = f" in `{files.get(source, source)}`" if multiple_settings else ""
            title = approval_summary(group, location)
        titles.append(title)
        blocks.append("\n\n".join([
            f"### {target}", *filter(None, (lead, evidence)),
            *chalkbadger_data.finding_warning_lines(risk, group=group), *details, *filter(None, (step, footer))]))
    if summary is not None:
        heading = lines[0][2:]
        if assessed:
            prefix, title, rule = summary_line(HARNESS, lines, titles[0] if titles else "",
                                               risks[0]["rule"] if risks else "", len(flags))
            if logins:
                prefix += f" Check {count(report['_login_count'], 'rule', 'rules')} for saved credentials."
            summary.append((prefix, title, rule))
        else:
            summary.append((f"- [{HARNESS}](#{heading_id(heading)}) — not assessed.", "", ""))
    overview = []
    labels = ["Sharing through your account and Chrome startup" if risk.get("_chrome") and "_web_group" in risk
              else title if id(risk) in approvals or "_web_group" in risk
              else overview_label(risk, title, cloud=cloud, separate=separate)
              for risk, title in zip(risks, titles)]
    label_counts = {}
    for label in labels:
        label_counts[label] = label_counts.get(label, 0) + 1
    invalid_program = any(risk["rule"] == "configured_program" and
                          any(record["invalid"] for record in report.get("_hooks", {}).get(risk["entry"], {}).get("handlers", []))
                          for risk in risks)
    group = None
    file_access = any(risk["rule"] in (MANAGED_SETTINGS_MODE.id, READ_TOOL_ENV.id, "file_grant") for risk in risks)
    for number, (risk, title) in enumerate(zip(risks, titles), 1):
        if "_web_group" not in risk and PLACE[risk["rule"]][0] != group:
            group = PLACE[risk["rule"]][0]
            if number > 1:
                overview.append("")
            label = "Configured programs" if group == 3 and invalid_program else GROUP_LABELS[group]
            if group == 1 and file_access:
                label = "Command permissions and file access"
            if group == 2 and any(other["rule"] in ("approved_mcp_tools", "computer_use", "startup_connection",
                                                   KUBERNETES_MCP.id, MCP_READ_ONLY_WARNING.id, MCP_PACKAGE_ADVISORY.id) for other in risks):
                label = ("Network access and connected tools" if any(
                    other["rule"] in ("network_access", ALLOWED_DOMAINS.id) for other in risks) else "Connected tools")
            overview += [f"**{label}**", ""]
        status = risk.get("state_note", "").removesuffix(LOCAL_HOOK_COMMAND)
        if risk.get("_uncertain_settings"):
            status = status.removeprefix(SETTINGS_MAY_NOT_LOAD).lstrip()
        status = f" {status}" if status else ""
        label = ""
        needs_label = "_web_group" in risk or label_counts[labels[number - 1]] > 1 or re.search(r"\bThis file\b", title)
        if multiple_settings and number not in compact_launches | shared_launches and needs_label:
            source = risk["entry"].partition(":")[0]
            label = f" In `{files.get(source, source)}`."
        suffix = launch_overview_note(grouped_launches.get(risk["entry"], ()), separate)
        overview.append(f"{number}. [{labels[number - 1]}](#{finding_target(number)}){label}{status}{suffix}")
    if risks:
        overview.append("")
        if separate and not proposal_lines and all(risk["rule"] == PROJECT_LAUNCH.id for risk in risks):
            if shared_fixes:
                overview[0] = "**Launches**"
            else:
                change_lines = ["## What to change", "", *overview[2:]]
                overview = ["Launches request fewer prompts.", ""]
        heading = "## What Claude can do without asking you"
        if any(answers.ALREADY_APPROVED not in row["decisions"].values() for row in report.get("other_projects", ())):
            heading = "## What Claude can do and what needs approval"
        lines[after_counts:after_counts] = [heading, "",
                                            *conditions.opening(files, settings, sandbox_paragraphs,
                                                                report["catalog"], sandbox_edit_source,
                                                                selected=report.get("_discovered") is False,
                                                                scoped_bypass=report.get("_scoped_bypass", {}),
                                                                sandbox_on_source=report.get("_sandbox_on_source"),
                                                                uncertain_sources=uncertain_sources,
                                                                uncertain_project_auto=report.get("_uncertain_project_auto", False),
                                                                uncertain_sandbox_findings=uncertain_sandbox_findings),
                                            *overview,
                                            *change_lines]
    elif change_lines:
        lines[after_counts:after_counts] = change_lines
    if flags:
        lines[after_counts:after_counts] = [f"## This session's start-up flags ({len(flags)})", "", *session]
    if not_checked:
        link = f"[Not checked](#{heading_id(f'{HARNESS} not checked')})"
        lines += [f"{link}: {not_checked}." if mcp_warnings else
                  f"{count(not_checked, 'thing', 'things')} not checked: see {link}.", ""]
    if risks:
        lines += [f"## {HARNESS} findings", ""]
        note = ("Review the named setting in the cloud checkout. If you change it, rerun stay-safe from the "
                "repository root." if cloud else NOTE)
        lines += [note, "", "\n\n---\n\n".join(blocks), ""]
    elif assessed and not skill_note:
        lines += [f"## {HARNESS} findings", "",
                  "None of stay-safe's rules matched your Claude Code settings. That doesn't mean your setup is safe: "
                  "see what stay-safe didn't check and what this report can't see, below.", ""]
    continuation = next((entry for entry in report["catalog"] if entry["name"] == claude.AUTO_CONTINUE
                         and AUTO_CONTINUE_ON in entry["observations"]), None)
    with_spending = any(SPENDING in gap for gap in gaps)
    moved = continuation and (with_spending or any(entry["kind"] == "allow rule" for entry in report["catalog"]))
    if moved:
        link = report["incident_links"].get("I73")
        incident = f"[I73]({link})" if link else "I73"
        reminder = ('On a claude.ai subscription, an open interactive session can resume your task automatically '
                    'after a usage limit resets unless you set `"autoContinueAtUsageLimit": false`. '
                    'Claude Code v2.1.234 or later · up to three times · still asks for permissions as usual · '
                    f'{incident} (unapproved workflow resumed) ({report["incident_status"]})')
        if not with_spending:
            lines += [reminder, ""]
    lines += [f"## {HARNESS} not checked", ""]
    if gaps:
        by_id = {entry["id"]: entry for entry in report["catalog"]}
        gap_files = {**files, **report.get("_managed_gap_labels", {})}
        gap_details = gap_blocks(gaps, gap_files, by_id, report.get("gap_notes", {}), mode_edits=hook_mode_edits,
                                 first_unread=report.get("_first_unread_instruction"), load_notes=load_notes)
        gap_details = [conditions.bash_advice(detail, gap) for gap, detail in enumerate(gap_details, 1)]
        details = "\n\n---\n\n".join(gap_details)
        if moved and with_spending:
            details = details.replace(SPENDING, f"{SPENDING} {reminder}", 1)
        lines += [NOT_CHECKED, "", details, ""]
        if (advice := report.get("_local_copy_advice")) and advice["link"]:
            lines += [advice["link"], ""]
    elif not script_scope:
        lines += ["stay-safe checked every Claude Code setting it supports in the files it read.", ""]
    if script_scope:
        lines += ["### Scripts started in auto mode", "", script_scope, ""]
    lines += [f"## {HARNESS} setup", "", *local_setup_lines(report)]
    if protections := report.get("_protection_notes"):
        lines.extend(f"- {line}" for line in protections)
        lines.append("")
    if unloaded := report.get("unloaded_parent_settings"):
        lines += [unloaded, ""]
    if memory := report.get("auto_memory"):
        directory = memory.get("directory", {})
        lines += [memory["default"]]
        if source := directory.get("source"):
            label = ("Highest-priority directory in the files checked" if source in files
                     else "Directory in the selected settings file")
            file = memory["sources"][source]
            if file == "file selected with --config":
                file = source
            lines += [f"{label}: {memory_destination(directory['place'])} from `{file}`."]
        elif directory:
            lines += [f"Default directory for this project: `{directory['place']}`."]
        lines.append(memory["advice"])
        for entry in report["catalog"]:
            if entry["source"] == "environment" and entry["name"] == claude.MEMORY_DISABLE_ENV:
                lines += [f"Environment variable `{entry['name']}` is set to `{entry['observations'][0]}` "
                          "in the scanner's environment."]
        lines.append("")
    groups = {}
    mcp_scope = sandbox_mcp_scope(report["catalog"])
    for entry in report["catalog"]:
        if entry["id"] == "project:env":
            continue
        if entry["name"] in ("agent launch", "shell call") or entry["source"] == LOCAL_SETUP:
            continue
        if entry["source"] == "environment" and entry["name"] == claude.MEMORY_DISABLE_ENV:
            continue
        if "managed_policy" in report and (entry["source"] == claude.MANAGED_SETTINGS_SOURCE
                                           or entry.get("configured_in")):
            continue
        group = groups.setdefault(entry["source"], [])
        if moved and entry is continuation:
            value = "on (default)" if entry["observations"][0] == "true (default)" else "on"
            line = f"- Continue after a usage limit: {value}."
        else:
            line = setup_line(entry, files, cloud, report)
        if entry["name"] == claude.BYPASS_ACCEPTANCE and entry.get("advice") and claude_launches:
            links = series([f"[project launch {number}](#{finding_target(number)})" for number in claude_launches], " and ")
            line = line.replace(UNREAD_LAUNCHES,
                                f"See {links} for requests stay-safe read.")
        if entry["source"] in uncertain_sources:
            value = entry["observations"][:1]
            if entry["name"] == "sandbox.enabled" and value in (["true"], ["false"]):
                line = line.replace("- Sandbox:", "- Sandbox configured:", 1)
            if entry["name"] == "disableAllHooks" and value == ["true"]:
                line = line.replace("`disableAllHooks`: on", "`disableAllHooks`: configured on", 1)
        if managed_switch and entry["name"] == "sandbox.enabled":
            line = line.replace("- Sandbox:", "- Sandbox in this file:", 1)
        if entry["id"] in report.get("_uncertain_mcp_approvals", ()):
            line = line.replace("approved by ", "configured approval by ", 1)
        if entry["name"] == MODE_OMITTED and (reference := hook_mode_edits.get(entry["source"])):
            line = line.replace(CHOOSE_MODE, reference)
        sandbox_on = entry["name"] == "sandbox.enabled" and entry["observations"][0] == "true"
        group.append(line + mcp_scope if sandbox_on else line)
        group.extend(chalkbadger_data.server_lines(entry))
        if sandbox_on:
            group.append("- On macOS, sandboxed commands may still be able to script other apps through Apple Events, "
                         "even with `sandbox.allowAppleEvents` set to `false`.")
        state_note = entry.get("state_note")
        if (conditions.project_mode_shown and entry["name"] == "permissions.defaultMode"
                and report["_source_scopes"].get(entry["source"]) == "project"):
            state_note = None
        mixed_http = entry["name"] == "hooks.http" and "\n  - " in line
        if state_note == SETTINGS_MAY_NOT_LOAD:
            if number := load_notes.get(entry["source"]):
                state_note = f"See [finding {number}](#{finding_target(number)}) about loading this file."
            elif entry["source"] in null_proxy_sources:
                state_note = "See [Not checked](#claude-code-not-checked) for the warning about loading this file."
        if state_note and not (mixed_http and state_note.endswith(" is turned off by disableAllHooks.")):
            prefix = "\n  " if "\n  - " in line else "  - "
            group.append(f"{prefix}{state_note}")
        groups[entry["source"]] += effect_entries(entry, report.get("_hooks", {}), files, report)
        if duplicate := report.get("_duplicate_mcp_notes", {}).get(entry["id"]):
            group.append(duplicate)
    if note := report.get("project_settings_note"):
        message = note["message"].replace("~/.claude/settings.json", "`~/.claude/settings.json`")
        groups.setdefault(note["source"], []).append(f"- {message}")
    for source, note in report.get("cross_session_inbound_defaults", {}).items():
        groups.setdefault(source, []).append(f"- `{claude.INBOUND}`: unset. {note}")
    skill_labels = report.get("_skill_labels", {})
    for source, entries in groups.items():
        if source == "skill-grant":
            lines += ["**Skill approvals**", *entries, ""]
            continue
        if source in skill_labels:
            lines += [f"**Discovered {skill_labels[source]} frontmatter (`{source}`)**", *entries, ""]
            continue
        if claude.plugin_mcp_reference_number(source):
            lines += [f"**Plugin {files[source]} (`{source}`)**", *entries, ""]
            continue
        file = files.get(source)
        if file is None and report.get("_discovered") and source.startswith("project-") and source.endswith(GEMINI_SETTINGS):
            file = source.removeprefix("project-")
        where = f"`{file}` (`{source}`)" if file is not None else f"`{source}`, the file you passed with `--config`"
        kind = ("Plugin" if source.startswith("plugin-") else "MCP" if (from_mcp_file(source) or source in (USER_MCP_SOURCE, LOCAL_MCP_SOURCE))
                else "Instruction" if source.startswith(INSTRUCTION_SOURCE.format(""))
                else "Global config" if source == GLOBAL_CONFIG_SOURCE else "Account" if source == TRUST_SOURCE
                else "System managed settings" if source == claude.MANAGED_SETTINGS_SOURCE else "Settings")
        lines += [f"**{kind} file {where}**", *entries, ""]
    if not groups:
        lines += ["stay-safe found no settings to list.", ""]
    lines.extend(financial_services.markdown_lines(report, stories))
    lines.extend(mcp_server_withholding_markdown(report))
    lines.extend(mcp_server_tests_markdown(report))
    if report.get("managed_policy"):
        lines.extend(managed_policy_markdown(report["managed_policy"], report["catalog"]))
    revision = report["provenance"]["source_revision"]
    meanings = source_link(revision, "harnesses/claude-code.md")
    lines += [f"## {HARNESS} sources", "",
              f"- [Setting definitions]({meanings})"
              if meanings else "Source links are left out because stay-safe couldn't tell which commit it's running from.",
              "", f"## What the {HARNESS} report can't see", ""]
    startup_scope = report.get("_startup_scope", ())
    mode_limit = " This report cannot see mode changes after startup." if claude_startup.LIMIT[1] in startup_scope else ""
    lines += [
        "- Flags (`--settings`, `--permission-mode`, `--allowedTools` "
        f"and `--mcp-config`), unchecked managed settings and other files can override your config.{mode_limit}",
        "- Live access. Stay-safe reads files. Watch what Claude Code asks before it acts.",
        "- We hide sensitive data. "
        "Plugin, marketplace, MCP server and package names can identify a project or a person, so check them before sharing.",
    ]
    if account := account_scope(report):
        lines.append(f"- {account}")
    if first_launch and launch_context != "":
        lines.append(f"- {launch_context or launch_access_markdown([report])}")
    if cloud:
        lines.append(f"- {CLOUD_SCOPE[1]}")
    elif report.get("_discovered"):
        lines.append("- Discovery checks user and project settings together.")
    else:
        lines.append("- Files selected with `--config` are independent snapshots. This scan excludes project skills.")
    if report.get("_discovered"):
        if any(item["source"].startswith("Claude Code project skill") for item in report["sources"]):
            lines.append("- Project skills get checks for hooks, launches and approved inline commands, not a safety review.")
        lines.extend(f"- {line}" for line in startup_scope if line not in claude_startup.LIMIT)
    if launcher_note := report.get("launcher_version_note"):
        lines.append(f"- {launcher_note}")
    if MANAGED_HELPER_LIMIT in report["scope"]:
        lines.append(f"- {MANAGED_HELPER_LIMIT}")
    lines.extend(f"- {line}" for line in report.get("_scope_file_notes", ()))
    lines += conditions.limits()
    guide = source_link(revision, "docs/report.md")
    lines += ["", f"[Full scope of this report]({guide}#full-scope)" if guide
              else "Full scope of this report: see the Full scope section of stay-safe's docs/report.md."]
    lines += ["", *chalkbadger_data.provenance_lines(report), "---", "",
              f"Made by stay-safe {made_by(report['provenance']) if meanings else '(commit unknown)'} · report format "
              f"{report['format_version']} · [Report a problem or suggest an idea]({REPOSITORY}/issues/new/choose)"]
    text = "\n".join(lines) + "\n"
    if report.get("_private_requested"):
        for place in ROOT_LOCAL_GAPS:
            text = text.replace(f"`{place}: .claude/settings.local.json`", f"`.claude/settings.local.json` at the {place}")
    return text
