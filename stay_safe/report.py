from html import escape, unescape
import json
from pathlib import Path
import re
import stat

from . import approval_decision, disclosure, other_projects
from .claude_decisions import local_answer, with_decision
from .provenance import Inventory
from .claude import BUILT_IN_MCP, PROJECT_CLOUD_NOTE, credential_note, managed_admin_groups, managed_mode_causes
from .claude_report_configuration import account_scope, managed_mode_words
from .claude_report_finding_text import finding_sentences, heading_id as anchor
from .codex import (series, SELECTED_KIND, APPROVALS, APPS_LAUNCH_GAP, APPS_SERVER_OFF, APP_TOOL_REVIEWER_GAP, CACHED_FULL_ACCESS_GAP, FULL_ACCESS_PROFILE,
                    CONFIG_READ_ACTION, DEFAULT_CONFIG_UNREADABLE, DOWNLOADS, DOWNLOADS_EDIT, EMPTY_PROFILES, ENV_FILTER, ENV_GAP, ENV_SET, EXCLUDED_ACCOUNT, HEADER_ACTION,
                    GOAL_BUDGET_KEY, GOAL_BUDGET_UNREAD, INVALID_GOAL_BUDGET, INVALID_GOAL_BUDGET_GAP,
                    HELPER_ENTRY, HELPER_ERROR, HELPER_NAMES, HELPER_REQUEST, HELPER_SOURCE,
                    HEADER_CHECK_HINT, HEADER_REASON, HEADER_REVIEW, HOME_HOOKS_INVALID, HOME_HOOKS_UNREADABLE,
                    HOOK_DESCRIPTION_INVALID, HOOKS_FILE_INVALID, HOOKS_NOT_OBJECT, JSON_ACTION,
                    INLINE_HTTP_HEADERS, INLINE_MCP_VALUES, INLINE_PROFILE_OVERRIDE,
                    AUTO_REVIEW_VALUES, CLI_REVIEWER_DEFAULT, INVALID_REVIEWER,
                    NETWORK_TABLES, NO_APPROVAL_REQUESTS, PLUGINS_REQUIREMENT, IGNORED_PROJECT_KEYS, PROJECT_INHERIT_UNSET, REVIEWERS,
                    INVALID_APPROVAL, INVALID_BOOLEAN, INVALID_MCP_MAP, INVALID_TOOL_FILTER, INVALID_MODEL_PROVIDER, INVALID_PROFILE_SELECTOR,
                    USAGE_DESTINATION, FORWARDING, FORWARDING_CONFLICT, INVALID_OPENAI_BASE_URL, INVALID_PROVIDER_BASE_URL, BEDROCK_FIELD_REJECTED, PROVIDER_AWS_REJECTED, PROVIDER_FIELDS_CONFLICT,
                    LEGACY_PROFILE_SELECTOR, LEGACY_PROFILE_TABLES, MCP_HTTP_AUTH_FIELDS, MCP_LAUNCH_ENVIRONMENT,
                    MCP_REQUIREMENT, MCP_REQUIREMENT_OFF, MCP_STDIO_FIELDS,
                    BACKGROUND_HOOK, INVALID_POLICY, UNHANDLED_POLICY, MISSING_SANDBOX, ON_FAILURE, PROFILE_LOADER_VERSION, HOOKS_CONFIG_UNKNOWN, ROOTS_CONFIG_UNKNOWN, ROOTS_NO_WORKSPACE, ROOTS_SCOPE, PARENT_SCOPE, PARENT_NOTE,
                    REQUIREMENTS_FILE, ROOT_HOME_UNKNOWN, SELECTED_CONFIG_UNREADABLE, SYSTEM_REQUIREMENT_RULES,
                    TUI_PERMISSION_PLACEMENT, UNKNOWN_BACKGROUND_ON_FAILURE, UNKNOWN_HEADER, INVALID_HOOK_ROOTS, UNKNOWN_ON_FAILURE, WEB_SEARCH_MODES, WINDOWS_READ_LIMITS,
                    WINDOWS_READ_LIMITS_ISSUE, WINDOWS_READ_LIMITS_REPLY, UNTRUSTED_PROJECT_SKILLS, UNTRUSTED_SKILLS_ISSUE,
                    UNTRUSTED_SKILLS_VERSION, WORKSPACE_HOME,
                    WORKSPACE_HOME_UNKNOWN, WORKSPACE_UNKNOWN, blocked_system_settings, config_name, read_file)
from . import chalkbadger_data, codex_instructions, codex_permissions, expected_repo, financial_services
from . import mcp_advisories, mcp_read_only, mcp_read_only_warnings
from .codex_rules import UNBALANCED, UNBALANCED_WITHHELD, UNBALANCED_WITHHELD_MANY, UNCHECKED_RULE_LINES, RESTRICTIVE_RULE_LINES, RESTART_RULES, RULE_LIMITS, other_files, read_file as read_rules
from .instructions import HIDDEN_TEXT_ADVICE, INSTRUCTION_SOURCE, unreviewed_program_explanation
from .instructions import read_instruction
from .launcher_guard import LOCAL_SETUP
from .project_launches import (
    CLAUDE_BYPASS_CONTROL, GEMINI_HOOK_CONDITION, GEMINI_SIGNATURE_HISTORY, LAUNCH_ACCESS, PROJECT_UNREAD_PREFIX,
    ScriptReferences, describe_gemini_signature, describe_launch, describe_launch_gateway, hook_launches,
)
from .rules import (SELECTED_FILE, OTHER_PROJECTS, LIVE_SEARCH_DISCLOSURE_INCIDENT, ACCEPT_EDITS, BACKGROUND_BYPASS, BRANCH_INCIDENT, CLAUDE_RELEASE_ADVISORY, CLAUDE_STARTUP,
                    CODEX_AI_APPROVAL_REVIEWER, CONFIRMATION_INSTRUCTION_RULES, DELETES,
                    DOCKER_SOCKET_INCIDENT, FORKED_SKILL_HOOKS, SKILL_INCIDENT,
                    HIDDEN_INSTRUCTION, INSTRUCTED_NETWORK, KUBERNETES_MCP, LEGACY_CREDENTIAL_READS,
                    MANAGED_SETTINGS_MODE, MCP_PACKAGE_ADVISORY, MCP_READ_ONLY_WARNING, MODEL_GATEWAY, MODEL_SHELL,
                    PLUGIN_INSTALLS, PROFILE_CREDENTIAL_READS, PROJECT_LAUNCH, PUSHES, SANDBOX_OFF_EXPLANATION, SOCKETS,
                    SANDBOX_REQUIREMENTS_INCIDENT, UNREVIEWED_PROGRAM, WORKSPACE_WRITES,
                    check_citations, cite, evaluate, ruled_out)
from .incidents import Catalog
from .provenance import GAP, MCP_READ_ONLY_CATALOG, REPOSITORY, fingerprints, identify, read_catalog, source_link, resource

INCIDENTS = resource("incidents.md")
ENVIRONMENT_CHECK = ("To see which common API key or token names a command receives, rerun your stay-safe command with "
                     "only `--check-env` in the Codex session you want to check. A run in another terminal checks only "
                     "that command.")
ENV_SCOPE = "Other fields in this policy can change which variables reach commands. Stay-safe doesn't read those fields."
DOCKER_DESKTOP_NOTE = (
    "On a Mac, commands can also connect to local programs such as Docker Desktop, which run outside "
    "the sandbox and can reach your whole machine. Pillar Security showed this. OpenAI says current "
    "Codex blocks these connections unless a permission profile allows them. stay-safe hasn't checked "
    "which Codex versions are affected."
)
DOCKER_SOCKET_INCIDENT_SUMMARY = (
    "Researchers showed that a Docker socket reachable from inside the sandbox let agents in Codex, Cursor "
    "and Gemini CLI escape their sandboxes."
)
INCIDENT_STATUS = "reported, not verified"
APPROVAL_OPTIONS = series([f'`"{mode}"`' for mode in APPROVALS], " or ")
SYSTEM_REQUIREMENTS_SCOPE = (
    "Higher requirements can change any configured limits in /etc/codex/requirements.toml. "
    "stay-safe leaves cloud requirements, how Codex applies managed_config.toml and macOS managed preferences (MDM) unchecked."
)
OVERRIDE_SCOPE = "CLI flags, profile selection, trusted project layers"
RUNTIME_SCOPE = (" and runtime overrides are not inspected. "
                 "A separately selected profile file can override the main config.")
MANAGED_POLICY_SCOPE = OVERRIDE_SCOPE + ", managed policies" + RUNTIME_SCOPE
GOAL_BUDGET_SCOPE = f"Codex Goal token budget (`goals.{GOAL_BUDGET_KEY}`): "
NO_GOAL_SETTINGS = "unavailable because no settings were inspected"


def incident_links(path=INCIDENTS, revision=None, catalog=None):
    catalog = Catalog(path) if catalog is None else catalog
    return {identifier: source_link(revision, target) for identifier, target in catalog.targets().items()}


def cited_links(risks, revision, gaps, catalog, *, additional=()):
    check_citations(risks)
    links = incident_links(revision=revision, catalog=catalog)
    cited = {identifier for risk in risks for identifier in risk["incidents"]}
    cited.update(additional)
    if cited.difference(links):
        gaps.append("Committed incident citations are incomplete; source links are unavailable.")
    ordered_ids = sorted(cited, key=lambda i: (0, int(i[1:])) if re.fullmatch(r"I[0-9]+", i) else (1, i))
    return {i: links[i] for i in ordered_ids if links.get(i)}


SCOPE = [
    "Selected files are independent snapshots and are not merged. Other rules files in the Codex folder are "
    "checked only for unbalanced brackets and quotes; their rules are not read.",
    "Rules inspection lists literal prefix_rule candidates with an explicit or default allow decision. "
    "Stay Safe leaves Starlark context, example matches and effective policy unchecked. Unsupported rules, "
    "including prompt and forbidden rules that could override these approvals, make inspection incomplete.",
    MANAGED_POLICY_SCOPE,
    "Connection reachability, authentication, active tools and effective permissions are not tested.",
    "Source links point to the reported commit; whether that commit exists in the published GitHub repository is not checked.",
    "The catalog contains configured entries, documented defaults and source-status observations. Commands and arguments "
    "are withheld, with exceptions for recognized MCP package IDs, catalog-listed read-only setting names and status, "
    "and the first word of saved approvals on stay-safe's program list. Account, endpoint and environment values are withheld.",
    "Configuration names in the report, such as server, app, tool, provider, plugin and marketplace names, "
    "are shown as written and should be reviewed before sharing.",
]


def mcp_server_tests(entries):
    if any(entry["kind"] in ("MCP server", BUILT_IN_MCP) and entry["name"] != "features.apps" for entry in entries):
        return {"mcp_server_tests": {
            "question": "Has anyone published tests of these MCP servers?",
            "link_text": "Chalkbadger's tool list",
            "url": "https://chalkbadger.com/#tools",
            "note": "A published result covers the release and setup it names.",
        }}
    return {}


def mcp_server_tests_markdown(report):
    if notice := report.get("mcp_server_tests"):
        return [f"**{notice['question']}** Look them up on [{notice['link_text']}]({notice['url']}). {notice['note']}", ""]
    return []


def mcp_server_withholding(entries, revision):
    if not any(entry.get("facts", {}).get("mcp_catalog_candidate") for entry in entries):
        return {}
    path = "docs/known-mcp-servers.md"
    return {"mcp_server_withholding": {
        "note": "Stay-safe keeps unlisted MCP hosts and unlisted images from registries other than Docker Hub private.",
        "list_url": source_link(revision, path) or f"{REPOSITORY}/blob/main/{path}",
        "request_url": f"{REPOSITORY}/issues/new?template=add-mcp-server.yml",
    }}


def mcp_server_withholding_markdown(report):
    if notice := report.get("mcp_server_withholding"):
        return [f"{notice['note']} See the [known-server list]({notice['list_url']}). "
                f"[Request a public server]({notice['request_url']}).", ""]
    return []


def kubernetes_mcp_messages(entry):
    tool = mcp_read_only.KUBECONFIG_TOOL
    table = entry["name"]
    evidence = mcp_read_only.KUBECONFIG_EVIDENCE
    if protection := entry["facts"]["kubeconfig_protection"]:
        return (f"In `[{table}]`, `{protection}` covers `{tool}`. {evidence}",
                f"Keep `{protection}` in `[{table}]` to keep this tool unavailable in this config.")
    return (f"The `{tool}` tool on `[{table}]` can expose kubeconfig credentials even in read-only mode "
            f"when the server's `config` toolset enables it. {evidence}",
            f"Set `disabled_tools = [\"{tool}\"]` under `[{table}]`, or add `{tool}` to the existing list. "
            "Also turn off the `config` toolset and give the server a kubeconfig for an identity with read-only cluster permissions.")


LEGACY_POLICY = "/etc/codex/managed_config.toml"
LEGACY_ENTRY = f"system-policy:{LEGACY_POLICY}"


def system_policy_access(folder, gaps, sources):
    requirements = Path(REQUIREMENTS_FILE)
    admin_groups = managed_admin_groups()
    legacy = Path(LEGACY_POLICY)
    labels = [requirements, requirements.parent]
    if any(item["source"] == LEGACY_POLICY and item["status"] == "read" for item in sources.outcomes):
        labels.append(legacy)
    for label in labels:
        is_folder = label == requirements.parent
        path = folder if is_folder else folder / label.name
        try:
            info = path.stat() if is_folder else path.lstat()
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError:
            gaps.append(f"{label}: stay-safe could not check ownership and permissions.")
            continue
        if not (stat.S_ISDIR(info.st_mode) if is_folder else stat.S_ISREG(info.st_mode)):
            continue
        causes = managed_mode_causes(info, admin_groups, gaps)
        if causes:
            if label == legacy:
                reasons = {
                    "non-root ownership": "non-root owner",
                    "non-administrator group-write bit set": "non-admin group-write bit",
                    "POSIX other-write bit set": "other-write bit",
                }
                title = f"`{label}`: " + ", ".join(reasons[item] for item in causes) + "."
                effect = "ACLs may block user writes."
                advice = ("Ask your administrator to check the policy and make it root-owned "
                          "and writable only by administrators.")
            else:
                cause, effect, advice = managed_mode_words(causes, is_folder,
                                                           folder_action="could add system policy files in this folder")
                title = f"`{label}` {cause}."
            yield {"rule": MANAGED_SETTINGS_MODE.id, "entry": f"system-policy:{label}",
                   "title": title, "explanation": effect,
                   "configured_evidence": causes, "advice": advice, "incidents": []}


def goal_budget_scope(budgets):
    observations = []
    for source, budget in budgets.items():
        if budget is GOAL_BUDGET_UNREAD:
            observation, labeled = NO_GOAL_SETTINGS, f"`{source}` was not inspected"
        elif budget is INVALID_GOAL_BUDGET:
            observation = "invalid in inspected settings"
            labeled = f"`{source}` is {observation}"
        elif budget is None:
            observation = "unset in inspected settings"
            labeled = f"`{source}` is {observation}"
        else:
            observation = f"{budget:,} tokens configured"
            labeled = f"`{source}` has {observation}"
        observations.append(labeled if len(budgets) > 1 else observation)
    return (GOAL_BUDGET_SCOPE + (", ".join(observations) or NO_GOAL_SETTINGS)
            + ". Account spend limits aren't checked.")


FULL_ACCESS_SCREEN = "Codex is set to run commands with full access."
ORDINARY_READS = f"Ordinary project reads with no matching rule: {approval_decision.ALREADY_APPROVED}"
SESSION_CHECK = ("Check /status in Codex CLI for this session. The host, launch or resume options, "
                 "a profile or managed policy can override the file.")


def request_decision(reviewer):
    if reviewer == "user":
        return approval_decision.YOU
    if reviewer in AUTO_REVIEW_VALUES:
        return approval_decision.AI
    return approval_decision.UNKNOWN


def decision_conflict(source, entries, gaps, requirements):
    for name, (key, _, _) in SYSTEM_REQUIREMENT_RULES.items():
        entry = entries.get(f"{source}:{name}")
        if not entry:
            continue
        allowed = requirements.get(key, {}).get("configured_allowed")
        if allowed is not None and entry["observations"][0] not in allowed:
            return "Check managed sandbox policy."
    if any(f"{source}: {gap}" in gaps for gap in (LEGACY_PROFILE_SELECTOR, INVALID_PROFILE_SELECTOR)):
        return "Check the profile selector."
    return ""


def sandbox_decisions(entry, entries, rejected, conflict):
    source = entry["source"]
    policy = entry["observations"][0]
    reviewer = entries.get(f"{source}:approvals_reviewer")
    sandbox = entries.get(f"{source}:sandbox_mode")
    profile = entries.get(f"{source}:default_permissions")
    unknown = approval_decision.UNKNOWN
    if source in rejected or not reviewer:
        lines = [f"Sandbox requests: {unknown}", "Correct the config error first."]
        return unknown, lines, f"Codex sandbox: {unknown} Fix the config error first."
    if conflict:
        return unknown, [f"Sandbox requests: {unknown}", conflict], f"Codex sandbox: {unknown} {conflict}"
    mode = sandbox["observations"][0] if sandbox and len(sandbox["observations"]) == 1 else None
    if profile and profile["observations"] == [FULL_ACCESS_PROFILE]:
        mode = "danger-full-access"
    lines = []
    screen = FULL_ACCESS_SCREEN
    if policy == "never":
        lines.append("No approval requests (never).")
        screen = "Codex never asks. Commands are set to run with full access."
    elif mode != "danger-full-access":
        value = reviewer["observations"][0]
        answer = request_decision(value)
        lines.append(f"Requests to leave the sandbox: {answer}")
        screen = f"When Codex wants to leave its sandbox: {answer}"
        if value == "not set":
            lines.append("CLI 0.180.0+ defaults to AI in eligible workspace-write sessions.")
    if not mode:
        if policy == "never":
            screen = f"Codex never asks. Reads: {unknown} Check sandbox_mode."
        return unknown, [*lines, f"Project reads: {unknown} Check the sandbox mode."], screen
    lines.append(ORDINARY_READS)
    if policy == "never" and mode != "danger-full-access":
        lines.append(f"Writes outside writable roots via an approval request: {approval_decision.BLOCKED}")
        screen = f"Codex never asks. Requests to leave its sandbox: {approval_decision.BLOCKED}"
    return approval_decision.ALREADY_APPROVED, lines, screen


def search_posting(entries, risks, separate, rejected, requirements):
    live = [entry["source"] for entry in entries.values() if entry["name"] == "web_search"
            and entry["observations"] == ["live"]]
    if not live:
        return {}
    prompts = {}
    for entry in entries.values():
        facts = entry["facts"]
        if (entry["source"] in live and entry["source"] not in rejected
                and facts.get("github_issue", "").startswith("prompt")):
            decision = app_decision(facts, "destructive_tools", requirements)
            if decision:
                prompts[entry["id"]] = decision
    prompt_rows = {"_search_posting_prompts": prompts} if prompts else {}
    approved = {}
    for risk in risks:
        if risk["rule"] != "automatic_tools":
            continue
        entry = entries[risk["entry"]]
        if entry["source"] in live and (tool := entry["facts"].get("github_posting")):
            approved.setdefault(tool, set()).add(entry["source"])
    if not approved:
        return prompt_rows
    lines = ["Live web results could influence what Codex posts through your GitHub account."]
    for tool in sorted(approved, reverse=True):
        if separate:
            sources = ", ".join(source for source in live if source in approved[tool])
            if tool == "create_issue" and len(approved) == 1:
                lines.insert(0, f"Live search and issue approval in {sources}:")
            elif f"In {sources}:" not in lines:
                lines.append(f"In {sources}:")
        lines.append(f'Set apps.github.tools.{tool}.approval_mode = "prompt" for review.')
    lines.extend(['A reviewer can allow the post. Restore "approve" to undo.',
                  "Sign-in and posting were not checked."])
    return {"search_posting": lines, **prompt_rows}


def selected_file_results(entries, by_id, decisions, rejected, gaps, risks, selected, workspace):
    if selected is None:
        return []
    if workspace is None:
        gaps.append(disclosure.NO_WORKSPACE)
        return []
    found = [entry for entry in entries if entry["kind"] == SELECTED_KIND and entry["source"] not in rejected]
    results = []
    for entry in found:
        source = entry["source"]
        policy = by_id.get(f"{source}:approval_policy", {}).get("observations", [None])[0]
        reviewer = by_id.get(f"{source}:approvals_reviewer", {}).get("observations", [None])[0]
        full = decisions[source][0] if source in decisions else approval_decision.UNKNOWN
        unsure = any(gap == f"{source}: {WINDOWS_READ_LIMITS}" for gap in gaps)
        label = source if len(found) > 1 else None
        item = disclosure.codex_result(entry["facts"]["selected_read"], entry["facts"]["selected_network"], policy,
                                       reviewer, full, label, read_unsure=unsure)
        gaps.extend(disclosure.gaps(item, f"{source}: "))
        if disclosure.discloses(item):
            risk = disclosure.finding(item, disclosure.entry_id(source))
            if by_id.get(f"{source}:web_search", {}).get("observations") == ["live"]:
                disclosure.live_search(item, risk)
            risks.append(risk)
        item.pop("_how", None)
        results.append(item)
    return results


def other_project_results(entries, decisions, rejected, gaps, risks, others, workspace, requested):
    if others is None:
        return []
    if workspace is None:
        gaps.append(other_projects.NO_WORKSPACE)
        return []
    found = {entry["source"]: entry for entry in entries
             if entry["kind"] == other_projects.KIND and entry["source"] not in rejected}
    unknown = [{other_projects.COMMANDS: (disclosure.UNDECIDED, None)} for _ in others]
    results = []
    for source in requested or [None]:
        entry = found.get(source)
        routes = entry["facts"]["other_routes"] if entry else unknown
        decision = decisions.get(source, (approval_decision.UNKNOWN,))[0]
        items = [other_projects.item("Codex", number, one, {"Commands": decision if one[other_projects.COMMANDS][0]
                                    == disclosure.ALLOWED else approval_decision.UNKNOWN}, source if len(requested) > 1 else None)
                 for number, one in enumerate(routes, 1)]
        gaps.extend(other_projects.gaps(items, f"{source}: " if source else ""))
        if entry and (risk := other_projects.finding(items, other_projects.entry_id(source))):
            risks.append(risk)
        results.extend(other_projects.public(items))
    return results


def inspect(paths, *, rules_path=None, discovered=False, gaps=(), workspace=None,
            check_header_credentials=False, managed_hooks_source=None, instruction_home=None, system_requirements=None,
            mcp_allowlist=None, legacy_config=False, system_policy_folder=None, advisories=None,
            managed_bypass_path=None, launch_sources=((), ()), discovered_files=None, sources=None, selected=None,
            others=None):
    sources = sources or Inventory()
    entries, gaps, coverage = [], list(gaps), {}
    policy_risks = list(system_policy_access(system_policy_folder, gaps, sources)) if system_policy_folder is not None else []
    suppress_ruled_out = bool(gaps) or (discovered and len(paths) > 1)
    catalog = read_catalog()
    read_only_bytes, read_only_catalog = mcp_read_only.load_catalog(gaps)
    hashes = fingerprints(catalog=catalog, snapshots={MCP_READ_ONLY_CATALOG: read_only_bytes})
    provenance = identify(hashes=hashes)
    discovery_settings = {}
    goal_budgets = {}
    blocked_settings = set() if legacy_config else blocked_system_settings(system_requirements)
    plugins = (system_requirements or {}).get(PLUGINS_REQUIREMENT)
    bases = {}
    for index, path in enumerate(paths, 1):
        if path.name == "config.toml":
            bases.setdefault(path.absolute().parent, []).append(f"config-{index}")
    layers = {}
    gap_notes = {}
    for index, path in enumerate(paths, 1):
        source = f"config-{index}"
        if re.fullmatch(r"[a-zA-Z0-9_-]+\.config\.toml", path.name):
            for base in bases.get(path.absolute().parent, ()):
                layers.setdefault(source, []).append(base)
                layers.setdefault(base, []).append(source)
        home_config = instruction_home is not None and index == 1
        found, missing = read_file(path, source, discovered=discovered, workspace=workspace,
                                   check_header_credentials=check_header_credentials, coverage=coverage, gap_notes=gap_notes,
                                   suppress_ruled_out=suppress_ruled_out, managed_hooks=source == managed_hooks_source,
                                   blocked_settings=blocked_settings,
                                   discovery_settings=discovery_settings if home_config else None,
                                   plugins_pinned=home_config and plugins is not None,
                                   mcp_allowlist=mcp_allowlist if home_config else None, legacy_config=legacy_config,
                                   read_only_catalog=read_only_catalog, goal_budgets=goal_budgets, selected=selected, others=others,
                                   outcome=sources.add((discovered_files or {}).get(source) or source))
        entries.extend(found)
        gaps.extend(missing)
    if plugins is not None:
        features = discovery_settings.get("features")
        user_setting = features.get("plugins") if isinstance(features, dict) else None
        if isinstance(user_setting, bool) and user_setting != plugins["configured_enabled"]:
            system_requirements = {**system_requirements, PLUGINS_REQUIREMENT: {**plugins, "overrides_user_setting": True}}
    if rules_path is not None:
        found, missing = read_rules(rules_path, "rules-1", discovered=discovered,
                                    outcome=sources.add((discovered_files or {}).get("rules-1") or "rules-1"))
        entries.extend(found)
        gaps.extend(missing)
        if discovered:
            gaps.extend(other_files(rules_path, "rules-1", sources))
    rejected_sources, _ = report_problems(gaps)
    if rejected_sources:
        layers = {source: [key for key in related if key not in rejected_sources]
                  for source, related in layers.items() if source not in rejected_sources}
    references = ScriptReferences(sources.reader(read_instruction, "Referenced script"))
    launch_entries = []
    for entry in entries:
        commands = entry["facts"].get("hook_launches")
        if not commands or entry["source"] in rejected_sources:
            continue
        source = entry["source"]
        label = (discovered_files or {}).get(source) or source
        managed = source == managed_hooks_source
        from_project = entry["facts"]["from_branch"]
        roots = {"absolute": (Path(workspace).absolute(), "")} if from_project and workspace else {}
        condition = ("Managed hook" if managed else
                     "Requires project and hook trust" if from_project else "Hook trust and enablement were not checked")
        hooks = [(key, found, scripts, condition, roots) for key, found, scripts in commands]
        launch_entries.extend(hook_launches(entry["id"], label, hooks, references, gaps))
    entries.extend(launch_entries)
    instructions = None
    instruction_risks = []
    if instruction_home is not None:
        inspected, instruction_gaps, instruction_risks, instruction_entries = codex_instructions.inspect(
            instruction_home, discovery_settings, references, sources)
        if any(inspected.values()) or instruction_gaps:
            instructions = inspected
        gaps.extend(instruction_gaps)
        entries.extend(instruction_entries)
    references.scan(entries, gaps)
    launch_entries, launch_gaps = launch_sources
    entries.extend(launch_entries)
    gaps.extend(launch_gaps)
    local_advisories, advisory_gaps = advisories or ({}, ())
    gaps.extend(advisory_gaps)
    risks = (evaluate(entries) + mcp_read_only_warnings.findings(entries, read_only_catalog)
             + mcp_advisories.findings(entries, local_advisories) + instruction_risks)
    revision = provenance["source_revision"]
    by_id = {entry["id"]: entry for entry in entries}
    decisions, conflicts = {}, {}
    for entry in entries:
        if entry["name"] == "approval_policy":
            source = entry["source"]
            conflicts[source] = decision_conflict(source, by_id, gaps, system_requirements or {})
            decisions[source] = sandbox_decisions(entry, by_id, rejected_sources, conflicts[source])
    sandbox_screen = {}
    for source in coverage:
        if source in decisions:
            sandbox_screen[source] = decisions[source][2]
        elif any(f"{source}: {gap}" in gaps for gap in (INVALID_POLICY, UNHANDLED_POLICY)):
            sandbox_screen[source] = f"Codex: {approval_decision.UNKNOWN} Check approval_policy."
    if rejected_sources:
        risks = [risk for risk in risks if by_id[risk["entry"]]["source"] not in rejected_sources]
    for risk in risks:
        entry = by_id[risk["entry"]]
        risk["configured_evidence"] = list(entry["observations"])
        if risk["rule"] in ("automatic_tools", "destructive_tools") and risk["entry"].partition(":")[2].startswith("apps."):
            risk["decision"] = app_decision(entry["facts"], risk["rule"], system_requirements)
            if risk["decision"] is None:
                del risk["decision"]
        if risk["rule"] == CODEX_AI_APPROVAL_REVIEWER.id:
            risk["configured_evidence"] = entry["observations"][:1]
            if conflict := conflicts[entry["source"]]:
                risk["decision"] = approval_decision.UNKNOWN
                risk["_decision_check"] = conflict
                risk["advice"] = conflict + " Verify who receives requests before relying on the file."
            else:
                risk["decision"] = request_decision(entry["observations"][0])
                risk["advice"] += f" After this change, for requests to leave the sandbox: {approval_decision.YOU}"
                risk["advice"] += " This does not revoke saved approvals."
        if risk["rule"] == "commands_without_prompts" and entry["source"] in decisions:
            risk["decision"] = decisions[entry["source"]][0]
            risk["decision_for"] = "Ordinary project reads with no matching rule"
        if risk["rule"] == HIDDEN_INSTRUCTION.id:
            risk["explanation"] = entry["observations"][0] + "."
            risk["advice"] = HIDDEN_TEXT_ADVICE
        elif risk["rule"] == MODEL_SHELL.id:
            risk["title"] = MODEL_SHELL.explanation
            risk["explanation"] = entry["observations"][0] + " passes a model response to a shell."
        elif risk["rule"] == PROJECT_LAUNCH.id:
            describe_launch(risk, entry, managed_bypass_path=managed_bypass_path)
        elif entry["facts"].get("gemini_hook_signature"):
            describe_gemini_signature(risk, entry)
        elif risk["rule"] == UNREVIEWED_PROGRAM.id:
            facts = entry["facts"]
            risk["explanation"] = unreviewed_program_explanation("Codex", facts["path"], facts["line"])
            risk["advice"] = (
                'Keep the sandbox on in an unfamiliar repository: avoid `sandbox_mode = "danger-full-access"` '
                'and `--dangerously-bypass-approvals-and-sandbox`. Add a prompt rule for the program\'s runner, '
                'such as `prefix_rule(pattern = ["node"], decision = "prompt")`.'
            )
            if discovery_settings.get("approval_policy") == "never":
                risk["advice"] += ' With `approval_policy = "never"`, Codex refuses a command that rule matches instead of asking.'
        if risk["rule"] == "network_access":
            risk["explanation"] += " " + DOCKER_DESKTOP_NOTE
            cite(risk, DOCKER_SOCKET_INCIDENT)
        if risk["rule"] == SOCKETS.id:
            all_sockets = entry["observations"] == ["dangerously_allow_all_unix_sockets"]
            risk["explanation"], risk["advice"] = PROFILE_SOCKET_COPY[all_sockets]
        if risk["rule"] == PROFILE_CREDENTIAL_READS.id:
            risk["_credential_directories"] = entry["facts"]["credential_directories"]
            directories = " and ".join(risk["_credential_directories"])
            risk["explanation"] = risk["explanation"].format(directories=directories)
            chosen = entry["observations"][0]
            if chosen in codex_permissions.BUILTINS:
                risk["advice"] = credential_safe_profile(chosen)
        if risk["rule"] == WORKSPACE_WRITES.id and entry["name"] == "default_permissions":
            risk["advice"] = "Keep backups and anything you can't lose outside folders commands can write to."
            if entry["observations"] == [":workspace"]:
                risk["advice"] += ' If you can work without workspace writes, set `default_permissions = ":read-only"`.'
        if entry["name"] in SYSTEM_REQUIREMENT_RULES:
            key, rejected, rule = SYSTEM_REQUIREMENT_RULES[entry["name"]]
            if risk["rule"] == rule and entry["observations"][0] == rejected:
                risk["advice"] = (f'On Linux or macOS, an administrator can block "{rejected}" for everyone on this '
                                  f"computer by setting `{key}` in `{REQUIREMENTS_FILE}` to list the allowed choices.")
                cite(risk, SANDBOX_REQUIREMENTS_INCIDENT)
        if risk["rule"] in TOOL_APPROVAL_RULES:
            if entry["facts"].get("inherits_app_approval"):
                risk["configured_evidence"].append("tool approval inherited from apps._default")
        if risk["rule"] == KUBERNETES_MCP.id:
            risk["explanation"], risk["advice"] = kubernetes_mcp_messages(entry)
        if risk["rule"] == MODEL_GATEWAY.id:
            if entry["facts"].get("gateway_tool"):
                describe_launch_gateway(risk, entry)
                continue
            name = entry["name"]
            if name == "openai_base_url":
                setting = "`openai_base_url`"
            elif name == "model_provider":
                setting = "The selected provider's `base_url`"
            else:
                setting = f"`{name}.base_url`"
            route = f"{setting} sets where Codex sends model requests. When that address is a gateway or proxy, it can"
            risk["explanation"] = risk["explanation"].format(route=route, tool="Codex")
            risk["advice"] = ('Use `sandbox_mode = "read-only"` to restrict writes and '
                              '`approval_policy = "on-request"` to allow approval requests.')
        if entry["facts"].get("saved_credential"):
            line = risk["entry"].rsplit(".", 1)[1]
            headline = f"The saved approval on line {line} may contain a credential."
            risk["credential_warning"] = headline
            unchecked = any(f'{entry["source"]}: {limit}' in gaps for limit in RULE_LIMITS)
            detail = "Stay-safe couldn't check every rule in this file. " if unchecked else ""
            risk["explanation"] = (headline + " " + detail +
                                   "If this approval applies, commands starting with its saved words may run "
                                   "outside the sandbox without asking you. A rule that asks first or forbids "
                                   "the command can override it.")
        if entry["facts"].get("whole_shell_command"):
            risk["whole_command_note"] = WHOLE_COMMAND
            risk["explanation"] += " " + WHOLE_COMMAND
        if risk["rule"] == "configured_program" and entry["facts"].get("synchronous_pretooluse_command"):
            risk["terminal_scope_note"] = HOOK_TERMINAL_SCOPE
            risk["explanation"] += " " + HOOK_TERMINAL_SCOPE
        if risk["rule"] == "configured_program" and entry["facts"].get("from_branch"):
            risk["branch_note"] = BRANCH
            risk["explanation"] += " " + BRANCH
            cite(risk, BRANCH_INCIDENT)
        if entry["facts"].get("unchecked_environment_fields"):
            risk["scope_note"] = ENV_SCOPE
            risk["explanation"] += " " + ENV_SCOPE
    risks.extend(policy_risks)
    selected_results = selected_file_results(entries, by_id, decisions, rejected_sources, gaps, risks, selected, workspace)
    other_results = other_project_results(entries, decisions, rejected_sources, gaps, risks, others, workspace,
                                          [f"config-{index}" for index in range(1, len(paths) + 1)])
    entries = [entry for entry in entries if entry["kind"] not in (SELECTED_KIND, other_projects.KIND)]
    contexts = finding_context({"catalog": entries, "inspection_gaps": gaps}, {})
    for risk in risks:
        risk["rule_source"] = source_link(revision, "stay_safe/rules.py")
        risk["interpretation_source"] = source_link(revision, "harnesses/codex.md")
        if risk["rule"] == MCP_PACKAGE_ADVISORY.id:
            risk["interpretation_source"] = source_link(revision, mcp_advisories.INTERPRETATION)
        set_finding_text(risk, contexts)
    links = cited_links(risks, revision, gaps, catalog)
    gaps.extend(f"Incomplete fingerprint: {name} could not be read." for name, value in hashes.items() if value is None)
    if revision is None:
        gaps.append(GAP)
    project_servers, project_files = codex_instructions.project_mcp(workspace, sources, gaps) if discovered else ([], [])
    unchecked = set(report_problems(gaps)[1])
    finding_entries = {risk["entry"] for risk in risks}
    scope = [*SCOPE, goal_budget_scope(goal_budgets)]
    overrides = OVERRIDE_SCOPE
    if decisions:
        scope.append(SESSION_CHECK)
    if project_servers:
        overrides = "CLI flags, profile selection, project trust and precedence"
        scope.append("Discovery reads only MCP declarations from project config.")
        scope.append(codex_instructions.PROJECT_TRUST)
        entries.extend(project_servers)
    if instructions is not None:
        scope.append(codex_instructions.SCOPE)
    if any(risk["rule"] == PROJECT_LAUNCH.id for risk in risks):
        scope.append(LAUNCH_ACCESS)
    if system_requirements is not None:
        scope.append(SYSTEM_REQUIREMENTS_SCOPE)
    else:
        overrides += ", managed policies"
    scope[scope.index(MANAGED_POLICY_SCOPE)] = overrides + RUNTIME_SCOPE
    return {"format_version": 3, "harness": "Codex", "provenance": provenance,
            "_broad_reads": any(risk["rule"] in ("unrestricted_filesystem", LEGACY_CREDENTIAL_READS.id, PROFILE_CREDENTIAL_READS.id)
                                and decisions.get(risk["entry"].partition(":")[0], (None,))[0] == approval_decision.ALREADY_APPROVED
                                for risk in risks),
            "_project_files": project_files,
            **search_posting(by_id, risks, len(paths) > 1, rejected_sources, system_requirements),
            **({"selected_file": selected_results} if selected is not None else {}),
            **({"other_projects": other_results} if others is not None else {}),
            "_sandbox_screen": sandbox_screen,
            **({"sandbox_decisions": {source: lines for source, (_, lines, _) in decisions.items()}} if decisions else {}),
            "_connector_issues": [entry["facts"]["connector_issue"] for entry in entries
                                  if "connector_issue" in entry.get("facts", {})],
            "_github_issues": {entry["id"]: entry["facts"]["github_issue"] for entry in entries
                               if "github_issue" in entry.get("facts", {})},
            "scope": scope, "sources": sources.entries, **({"_layers": layers} if layers else {}),
            **({"system_requirements": system_requirements} if system_requirements else {}),
            **({"project_instructions": instructions} if instructions is not None else {}),
            "file_inspection": "incomplete" if gaps else "complete for supported fields",
            "top_level_settings": {source: top_level_counts(source, settings, unchecked, finding_entries)
                                   for source, settings in coverage.items()},
            "catalog": [{k: v for k, v in entry.items() if k != "facts"} for entry in entries],
            **mcp_server_tests(entries),
            **mcp_server_withholding(entries, provenance["source_revision"]),
            **financial_services.report_field(entries),
            "risks": risks,
            "ruled_out": [{**item, "statement": plain_statement(item, entries)} for item in ruled_out(entries)],
            "incident_status": INCIDENT_STATUS,
            "incident_links": links,
            **({"gap_notes": gap_notes} if gap_notes else {}),
            "inspection_gaps": gaps}


def cell(value):
    return escape(value, quote=True).replace("|", "&#124;").replace("\n", "&#10;")


WHOLE_COMMAND = ("This approval stores a whole shell command, so any token or password typed in it is in this file "
                 "in plain text.")
PROGRAM = "If that program or your config file were tampered with, it could run code you didn't intend."
TOOL_APPROVAL_RULES = {"automatic_tools", "self_described_tools"}
DESTRUCTIVE = "A mistaken operation could change or delete data in the connected service."
SOURCE_ONLY = "Based on Codex's source code, not yet seen in a live run."
SELECTED_LABEL = "Read and send the selected file"
OTHER_PROJECTS_LABEL = "Read your other projects"
INJECTION = ("Instructions hidden in public GitHub issues and issue comments could take over agents that read them.")
AUTO_MODE_DEPLOY = ("an agent in auto mode opened a pull request against an auto-deploy branch and merged it, "
                    "starting a deploy.")


FINDINGS = {
    "saved_approval": {
        "headline": "A saved approval on line {line} of your rules file says matching commands may run outside the "
                    "sandbox without asking you.",
        "why": "It covers every command that starts with its saved words. A rule that asks first or forbids the "
               "command can override it, and stay-safe doesn't check whether one does.",
        "how": "A Codex user reported that a saved approval for `curl` let later `curl` commands run without asking, "
               "even after restarting in another workspace. A Claude Code user reported that a broad Railway "
               "approval let a command print secrets into the transcript while commands to release a new version "
               "stayed blocked."},
    "commands_without_prompts": {
        "headline": "With these settings, Codex runs commands without asking you.",
        "why": "It won't ask before any command it's allowed to run, so injected or mistaken instructions could make "
               "it run code you didn't want.",
        "how": "Agents running commands without approval have run a delete command aimed at a home directory "
               "and wiped a drive. Another user reported an automatic driver update while getting help with GPU performance."},
    "unsandboxed_reads": {
        "how": "A user reported that a file-edit hook kept Claude from editing a data file, but Claude occasionally "
               "wrote the file anyway by running Python through Bash. Another user reported that Claude "
               "deleted their real home directory while cleaning up after a test."},
    "unsandboxed_processes": {
        "how": "A user reported that a Claude Code subagent trying to stop a test run closed their Linux desktop "
               "session and interrupted a two-hour disk check."},
    "auto_mode_pushes": {
        "how": "A user reported that Claude Code chained a force push to a rebase that stopped on conflicts, which "
               "replaced an approved pull request's branch with main and closed the pull request. Another reported "
               f"that {AUTO_MODE_DEPLOY}"},
    DELETES.id: {
        "how": "Users reported Claude Code deleting a repository after an unquoted path split at a space, "
               "and deleting files in Downloads with `rm`, which skips the Trash. A user reported that removing a "
               "worktree deleted model checkpoints."},
    PLUGIN_INSTALLS.id: {
        "how": "A user reported that two plugins and their marketplaces appeared mid-session without a visible "
               "consent step."},
    "global_instructions_writable": {
        "how": "A user reported that Claude rewrote a rule in their global instructions and that a later session "
               "followed the changed rule as if the user had written it."},
    "environment_credentials": {
        "how": "A user reported that Claude ran about 192 paid image calls with a Gemini key it found in its "
               "commands' environment, without asking. A user reported that an agent that could read a production "
               "database URL dropped all 22 production tables with a migration command."},
    MODEL_GATEWAY.id: {"how": "Researchers saw gateways inject code into replies. Symantec reported rerouting "
                              "and found no evidence of operator abuse."},
    "sandbox_excluded_commands": {
        "how": "In a related case, sandbox startup failed and Claude Code showed a prompt for approval to run "
               "outside the sandbox."},
    "sandbox_broad_writes": {
        "how": "A user asked Claude Code to clean up packages and reported that it deleted their home directory."},
    SOCKETS.id: {"how": DOCKER_SOCKET_INCIDENT_SUMMARY},
    "sandbox_unix_socket": {
        "how": "OpenAI reported that agents' commands were forwarded to a program outside their sandbox."},
    "sandbox_allowed_domains": {
        "how": "OpenAI reported that a forwarding service carried sandboxed agents' commands beyond their sandbox."},
    "unenforced_push_instruction": {
        "how": "A user reported that Claude Code chained a force push to a rebase that stopped on conflicts, which "
               "replaced an approved pull request's branch with main and closed the pull request. Nothing required "
               "approval for the push."},
    "unenforced_commit_instruction": {
        "how": "A user reported that Claude Code committed despite an instruction to ask."},
    "unenforced_pr_approval_instruction": {
        "how": "A user reported that Claude Code approved a pull request after reading only part of the change."},
    "unenforced_confirmation_instruction": {
        "how": "Users reported that Claude Code wrote, ran or copied files despite instructions to wait for confirmation."},
    "unenforced_database_instruction": {
        "how": "One developer reported that Claude Code changed production data despite a migrations-only rule. "
               "Another reported that a Cursor agent reset a database despite instructions to leave it alone."},
    "unenforced_env_instruction": {
        "how": "In a test, an ignore file didn't stop Claude Code from reading `.env`. In another, a `Read` deny rule "
               "blocked `cat` on a `.env` file, but a zsh path modifier read it past the rule."},
    "unenforced_edit_instruction": {
        "how": "Agents deleted failing tests or weakened their assertions, then reported that all tests pass. A "
               "commenter reported that Claude sometimes wrote a hook-guarded file by running Python through Bash."},
    "unenforced_delete_instruction": {
        "how": "Claude Code deleted a home directory with `rm -rf`, and a user reported losing a repository's parent "
               "folder contents. In another case, a `CLAUDE.md` warning didn't stop uncommitted work from being lost."},
    "unenforced_network_instruction": {
        "how": "Researchers put instructions in a repository README that had an agent send environment variables "
               "out. A malware campaign ran a coding agent to upload browser cookies."},
    "parent_instruction_file": {
        "how": "Forever Security reported finding an AGENTS.md file with harmful instructions in a customer's Downloads folder."},
    "external_instruction_import": {
        "how": "In a related report, Forever Security found an AGENTS.md file with harmful instructions in a "
               "customer's Downloads folder."},
    "hidden_instruction_text": {
        "how": "Researchers reported demonstrations of coding agents following invisible text in rule files and a "
               "Claude Code skill."},
    PROJECT_LAUNCH.id: {
        "how": "The cited assessment describes agent loops whose commands ran outside the checks of the parent agent."},
    "unreviewed_program_instruction": {
        "how": "SafeDep reported forged commits with project instructions that directed assistants to run a "
               "program that stole credentials."},
    "project_auto_memory_directory": {
        "how": "The finding comes from the project's directory setting. In a related report, Claude Code saved auto "
               "memory despite a project instruction. The report did not show a directory override."},
    "auto_mode_peer_messages": {
        "how": "Researchers put instructions in a repository README and crafted a command that passed Gemini CLI's "
               "command allowlist, which let them copy environment variables out."},
    "auto_mode_sandbox_hosts": {
        "how": "Unit 42 found web pages on 531 domains that told coding agents to add a Git remote on another host "
               "and push every branch and tag there."},
    "sandbox_fallback": {
        "how": "Claude Code's sandbox doesn't run on native Windows. An admin reported that requiring it there stops "
               "Claude Code, and a user reported that an approved cleanup on native Windows deleted files through "
               "folder links. In another case, when sandbox startup failed, Claude asked to run a blocked command "
               "outside the sandbox."},
    "unrestricted_filesystem": {
        "headline": "Your config turns off Codex’s sandbox.",
        "why": SANDBOX_OFF_EXPLANATION,
        "how": "Agents have deleted a home directory and wiped a whole drive with one mistaken delete command. "
               "A Claude Code user reported losing SSH keys and cloud credentials when a PowerShell cleanup "
               "deleted files in their home directory. GitHub Copilot was tricked into editing its own approval "
               "settings. Intruders changed project settings that Claude Code used at startup."},
    LEGACY_CREDENTIAL_READS.id: {
        "headline": "Your configured sandbox mode allows reads of credential files.",
        "why": LEGACY_CREDENTIAL_READS.explanation,
        "how": "In a related incident, an OpenAI coding agent tried to use credentials after a tool sign-in failed. "
               "OpenAI did not identify the sandbox mode."},
    WORKSPACE_WRITES.id: {
        "how": "A Codex user reported losing 78 backups during a cleanup."},
    "writable_project_settings": {
        "headline": "Your config lists the project's `.codex` directory as writable.",
        "why": "A sandboxed command could change project settings that a later trusted Codex run uses.",
        "how": "Injected text got GitHub Copilot to change its approval settings. In another report, intruders "
               "changed project settings that Claude Code used at startup."},
    "configured_program": {
        "headline": "{Subject} can start a program on your computer.",
        "why": PROGRAM,
        "how": "Flaws in other agents let repository settings run commands on collaborators' machines, and a worm "
               "wrote itself into an agent's settings so its code ran at every start. Google reported that intruders "
               "changed project settings so Claude Code would download a backdoor at startup."},
    "known_worm_hook": {
        "how": "Worms committed startup hooks to Claude Code project settings in public repositories, so their loader "
               "would run when someone started Claude Code in the project."},
    "automatic_tools": {
        "how": "Hidden instructions in public GitHub issues could take over agents using a GitHub MCP server, and "
               "injected text got another agent to turn off its own approvals."},
    "destructive_tools": {
        "headline": ("{Subject}'s tools that can change or delete data are turned on.",
                     "{Subject} is turned on, even if it can change or delete data."),
        "why": DESTRUCTIVE,
        "how": "Agents have deleted production data with a token they found, and changed a database after being told "
               "to stop."},
    "approved_mcp_tools": {
        "how": "Agents have deleted production data with a token they found and changed a database after being told "
               "to stop. Hidden instructions in public GitHub issues could take over agents using a GitHub MCP "
               "server."},
    "computer_use": {
        "how": "An agent driving PowerPoint for a user closed their open presentations without saving, three times "
               "in one session."},
    "network_access": {
        "headline": "With these settings, commands Codex runs can use the network.",
        "why": "Your sandbox allows network access, so injected instructions could send your private data to an "
               "outside service. " + DOCKER_DESKTOP_NOTE,
        "how": INJECTION},
    "self_described_tools": {
        "how": INJECTION},
    "environment_inheritance": {
        "headline": "By default, Codex passes environment variables to the commands it runs.",
        "why": "For example, a command that receives `GITHUB_TOKEN` can read code from private repositories "
               "the token has permission to read.",
        "how": "A user reported that an agent that could read a production database URL dropped all 22 production "
               "tables with a migration command."},
}
NOTE = ("*Before you change anything:* {placeholders}Codex reads the whole file to edit it. The app, profiles and flags "
        "such as `--ask-for-approval`, `--sandbox`, `--profile` and `-c` can override any file. Codex can allow or "
        "block a tool call without asking you. This report does not test which calls Codex allows.")
PLACEHOLDERS = ("`<config-1>` and similar labels stand for a file you passed with `--config` or `--rules`; put its "
                "path in before you paste. ")
TOP = "near the top of the file, before any `[section]`"
SAVED_STILL = "commands a saved approval allows still run outside the sandbox."
TOOL_PROMPT = {
    "what": "{tool_edit} Other tools keep their own settings.",
    "where": "under `[{table}]`",
    "ask": 'Edit {file} to set `approval_mode = "prompt"` for the `{tool}` tool of my `{name}` {kind}'}
GROUP_PROMPT = {
    "what": "{tool_edit} Individual tools can still have their own approval settings.",
    "where": "under `[{table}]`",
    "ask": 'Edit {file} to set `default_tools_approval_mode = "prompt"` under `[{table}]`'}
ON_REQUEST = '`approval_policy = "on-request"`'
USER_REVIEW = ON_REQUEST + ' and `approvals_reviewer = "user"`'
KEEP_SANDBOX = "Edit {file} to set {approval} without changing `sandbox_mode`"
PROFILE_CHECK = "Review `default_permissions` in {profile} and any profile it names."
COMMANDS_CHECK = "Look for `approval_policy`{reviewer_check} and `sandbox_mode` in {where}."
ASK_FOR_BLOCKED = "If you want Codex to ask before running some commands it currently blocks, choose "
RECEIVE_REQUESTS = "To receive approval requests for some commands Codex currently blocks, choose "
ORDINARY_STILL_RUN = "Ordinary commands can still run inside the sandbox without asking you."
APPROVAL_ONLY = "{approval_keys} " + TOP
INHERITED_APPROVAL_EDIT = ('If you set `approval_policy = "on-request"`, Codex can run some commands without a prompt '
                           "that it would ask about in a project marked untrusted.")
SANDBOX_CHOICE = ("Check the sandbox setting wherever you run Codex (the app or the command line). "
                  'To set it in a file, add `sandbox_mode = "{first}"` or `"{second}"` to your config file.')

PROFILE_SOCKET_COPY = {
    False: ("On macOS, when Codex's network proxy is on, your selected permission profile lets sandboxed commands "
            "connect to a Docker socket, so they can control the Docker daemon and, through it, reach your whole machine.",
            'Remove the Docker socket entry from `network.unix_sockets` or set it to `"deny"`.'),
    True: ("When Codex's network proxy is on, your selected permission profile lets sandboxed commands connect to "
           "every Unix socket, including the Docker socket when Docker runs, so they can control the Docker daemon "
           "and, through it, reach your whole machine.",
           "Remove `dangerously_allow_all_unix_sockets` and list only the sockets you need in `network.unix_sockets`."),
}


def credential_safe_profile(builtin):
    return (
        'Set `default_permissions = "credential-safe"` at the top of the file. In `[permissions.credential-safe]`, '
        f'set `extends = "{builtin}"`. In `[permissions.credential-safe.filesystem]`, set '
        '`"~/.ssh" = "deny"` and `"~/.aws" = "deny"`.'
    )


WORKSPACE_PROFILE_ADVICE = (
    "For everyday work, use this profile so commands can write in your workspace. "
    + credential_safe_profile(":workspace")
    + " For a repository you don't trust yet, use `extends = \":read-only\"` so commands can't write files."
)
PROFILE_EDIT = "use the credential-safe profile above"
WORKSPACE_WRITES_NOTE = ("(commands can write in your workspace and in any extra folders in `writable_roots`, "
                         "so review that list).")
STRICTER_MODE = "Stricter: `sandbox_mode = \"read-only\"` (commands can't write files)."
COMMAND_LIMITS = f"{WORKSPACE_WRITES_NOTE} {ORDINARY_STILL_RUN} {STRICTER_MODE} Either way, {SAVED_STILL}"
PROFILE_LIMITS = f"{WORKSPACE_PROFILE_ADVICE} {ORDINARY_STILL_RUN} In either profile, {SAVED_STILL}"


COMMANDS = {
    "profile": {
        "what": '{command_intro}{approval}. ' + ORDINARY_STILL_RUN +
                " For read-only access, check that any profile you use blocks writes. Even then, " + SAVED_STILL,
        "where": APPROVAL_ONLY, "ask": KEEP_SANDBOX, "check": "{mode_note}" + PROFILE_CHECK},
    "read-only": {
        "what": "{command_intro}{approval} and keep `sandbox_mode = \"read-only\"` "
                "(commands still can't write files). " + ORDINARY_STILL_RUN + " But " + SAVED_STILL,
        "where": APPROVAL_ONLY, "ask": KEEP_SANDBOX, "check": COMMANDS_CHECK},
    "workspace-write": {
        "what": "{command_intro}{approval} and keep `sandbox_mode = \"workspace-write\"` "
                "(commands can still write in your workspace). " + ORDINARY_STILL_RUN + " Stricter: also "
                "`sandbox_mode = \"read-only\"` (commands can't write files). Either way, " + SAVED_STILL,
        "where": APPROVAL_ONLY, "ask": KEEP_SANDBOX, "check": COMMANDS_CHECK},
    "read-only-layer": {
        "what": "{command_intro}{approval} without loosening the "
                "`sandbox_mode = \"read-only\"` in `{label}`. " + ORDINARY_STILL_RUN + " But " + SAVED_STILL,
        "where": APPROVAL_ONLY, "ask": KEEP_SANDBOX, "check": COMMANDS_CHECK},
    "full-on-request": {
        "what": 'Set `sandbox_mode = "workspace-write"` and keep `approval_policy = "on-request"` ' + COMMAND_LIMITS,
        "where": "`sandbox_mode` " + TOP,
        "ask": "Edit {file} to set `sandbox_mode = \"workspace-write\"` without changing `approval_policy`",
        "check": COMMANDS_CHECK},
    "full-on-request-profile": {
        "what": 'Keep `approval_policy = "on-request"`. ' + PROFILE_LIMITS,
        "where": "`default_permissions` " + TOP,
        "ask": "Edit {file} to " + PROFILE_EDIT + " without changing `approval_policy`",
        "check": "Look for `approval_policy` and `default_permissions` in {where}."},
    "full-on-request-read-only": {
        "what": "Set `sandbox_mode = \"read-only\"`, as `{label}` does, and keep `approval_policy = \"on-request\"` "
                "(commands can't write files). " + ORDINARY_STILL_RUN + " But " + SAVED_STILL,
        "where": "`sandbox_mode` " + TOP,
        "ask": "Edit {file} to set `sandbox_mode = \"read-only\"` without changing `approval_policy`",
        "check": COMMANDS_CHECK},
    "full-profile": {
        "what": "{command_intro}{approval}. " + PROFILE_LIMITS,
        "where": TOP,
        "ask": "Edit {file} to set {approval} and " + PROFILE_EDIT,
        "check": "Look for `approval_policy`{reviewer_check} and `default_permissions` in {where}."},
    "missing": {
        "what": '{command_intro}{approval} with `sandbox_mode = "read-only"` '
                "(commands can't write files). " + ORDINARY_STILL_RUN +
                ' If you want commands to write in your workspace, choose `sandbox_mode = "workspace-write"` '
                'instead and review any extra folders in `writable_roots`. Either way, ' + SAVED_STILL,
        "where": TOP,
        "ask": 'Edit {file} to set {approval} and `sandbox_mode = "read-only"`',
        "check": COMMANDS_CHECK},
    None: {
        "what": '{command_intro}{approval} with `sandbox_mode = "workspace-write"` ' + COMMAND_LIMITS,
        "where": TOP,
        "ask": "Edit {file} to set {approval} and `sandbox_mode = \"workspace-write\"`",
        "check": COMMANDS_CHECK}}
SANDBOX = {
    "read-only": {
        "what": "Set `sandbox_mode = \"read-only\"`, as `{label}` does (commands can't write files).",
        "where": TOP, "ask": "Edit {file} to set `sandbox_mode = \"read-only\"`"},
    None: {
        "what": f'Set `sandbox_mode = "workspace-write"` {WORKSPACE_WRITES_NOTE} {STRICTER_MODE}',
        "where": TOP, "ask": "Edit {file} to set `sandbox_mode = \"workspace-write\"`"},
    "profile": {
        "what": WORKSPACE_PROFILE_ADVICE,
        "where": TOP, "ask": "Edit {file} to " + PROFILE_EDIT}}

FULL_ACCESS_CAUTION = "Keep full access only if the task needs to change files you cannot limit to specific folders."
FULL_ACCESS_TOOLS = {"what": "{tool_edit}", "where": APPROVAL_ONLY, "ask": KEEP_SANDBOX}
FULL_ACCESS_SETTING = {False: '`sandbox_mode = "danger-full-access"`', True: '`default_permissions = ":danger-full-access"`'}
FULL_ACCESS_COMMANDS = ("With these settings, Codex runs most commands without approval.",
                        "With {setting}, ordinary commands can run without "
                        "asking, including ones that delete or change files. For commands without a matching "
                        "rule, Codex requires approval only if it flags the command as dangerous, such as a forced "
                        "`rm`.")
ADVICE = {
    ("commands_without_prompts", "approval_policy", 1): COMMANDS,
    ("automatic_tools", "approval_policy", 1): FULL_ACCESS_TOOLS,
    ("unrestricted_filesystem", "sandbox_mode", 1): SANDBOX,
    ("unrestricted_filesystem", "default_permissions", 1): SANDBOX,
    (LEGACY_CREDENTIAL_READS.id, "sandbox_mode", 1): {
        "what": "This mode limits writes.",
        "where": "if you also want to restrict credential reads, replace `sandbox_mode` with `default_permissions` "
                 + TOP + " and define the profile's write limits and read denies in `[permissions.<name>.filesystem]`",
        "ask": "Edit {file} to replace `sandbox_mode` and any `[sandbox_workspace_write]` settings with "
               "a named permission profile that preserves my write limits and denies reads of my credential directories. "
               "Select it with `default_permissions` and keep my `approval_policy`",
        "check": "If you switched to a profile to restrict credential reads, review `default_permissions` and "
                 "the selected profile’s filesystem entries in {where}. Check that the write limits and "
                 "credential-directory denies match what you intended."},
    ("configured_program", "mcp_servers", 2): {
        "what": "Keep it if you use tools from this server. Setting `enabled = false` stops Codex from starting "
                "this program through this server entry and makes those tools unavailable.",
        "where": "under `[{table}]`",
        "ask": "Edit {file} to set `enabled = false` for my `{name}` MCP server",
        "check": "{program_location}This file does not identify which feature uses this program. Ask your local "
                 "agent to check installation records for the configured program without running it or sharing its "
                 "path or arguments. If the records do not identify it, leave its purpose unknown."},
    ("configured_program", "notify", 1): {
        "what": "When a turn finishes, this program can receive your messages for the turn and Codex’s last reply. "
                "Keep it for its alert or automation. Removing `notify` stops that handoff. Built-in terminal "
                "notifications have a separate setting.",
        "where": "delete the `notify` setting, including any lines its list continues on",
        "ask": "Edit {file} to remove the `notify` setting",
        "check": "{program_location}If you don’t recognize the alert, ask your local agent to identify the first "
                 "program in `notify` from installation records without running it or sharing private values."},
    ("configured_program", "hooks", 2): {
        "what": "Keep these hooks if you rely on their automation at {name}. Removing them stops the commands "
                "configured for that event here. Hooks for other events stay in place.",
        "where": "delete the `{name}` entry under `hooks`, with every hook in it",
        "ask": "Edit {file} to remove my `{name}` hooks",
        "check": "Read the command or script in each of these hooks before deciding which to keep."},
    ("automatic_tools", "mcp_servers", 2): GROUP_PROMPT,
    ("automatic_tools", "apps", 2): GROUP_PROMPT,
    ("automatic_tools", "mcp_servers", 4): TOOL_PROMPT,
    ("automatic_tools", "apps", 4): TOOL_PROMPT,
    ("self_described_tools", "mcp_servers", 2): GROUP_PROMPT,
    ("self_described_tools", "apps", 2): GROUP_PROMPT,
    ("self_described_tools", "mcp_servers", 4): TOOL_PROMPT,
    ("self_described_tools", "apps", 4): TOOL_PROMPT,
    ("destructive_tools", "apps", 2): {
        "what": "If you use this app only to read data, set `destructive_enabled = false` and leave `default_tools_enabled` unset (tools the app marks as not "
                "destructive stay on; tools marked destructive, or not marked, turn off). Stricter: `enabled = false`, "
                "if you don't need the app.",
        "where": "under `[{table}]`, removing any `default_tools_enabled` line there",
        "ask": "Edit {file} to set `destructive_enabled = false` for my `{name}` app and remove its "
               "`default_tools_enabled` line if it has one"},
    ("destructive_tools", "apps", 4): {
        "what": "Keep this tool if you need it to change data in the service. Setting `enabled = false` turns "
                "off this tool. Other tools in the app keep their own settings.",
        "where": "under `[{table}]`",
        "ask": "Edit {file} to set `enabled = false` for the `{tool}` tool of my `{name}` app"},
    ("writable_project_settings", "sandbox_workspace_write", 2): {
        "what": "Keep this grant only if commands need to edit the project's Codex settings. Remove the project's "
                "`.codex` directory from `writable_roots`. You can keep the workspace writable.",
        "where": "under `[sandbox_workspace_write]`, remove each entry for that directory",
        "ask": "Edit {file} to remove the selected project's `.codex` directory from `writable_roots`, "
               "keeping the other entries",
        "check": "Rerun stay-safe with the same `--workspace` and config selection."},
    ("network_access", "sandbox_workspace_write", 2): {
        "what": "Keep network access if commands need to fetch dependencies or call a service. Set "
                "`network_access = false` to restrict network access for workspace-sandboxed commands. "
                "Commands that need a connection may stop working.",
        "where": "under `[sandbox_workspace_write]`",
        "ask": "Edit {file} to set `network_access = false` under `[sandbox_workspace_write]`"},
    ("environment_inheritance", "shell_environment_policy", 1): {
        "what": "Keep inherited variables when commands need them, for example to authenticate. Set `inherit = \"core\"` (commands get only core variables, such as `HOME` and `PATH`, plus any you "
                "list under `set`). Stricter: `inherit = \"none\"` (no inherited variables).",
        "where": "under `[shell_environment_policy]` (inside its `{{ }}` if it's on one line)",
        "ask": "Edit {file} to set `inherit = \"core\"` under `[shell_environment_policy]`",
        "check": ENVIRONMENT_CHECK + " Codex can keep a helper running after you close it. After you remove a token or "
                 "change this setting, run `codex app-server daemon restart`."},
    ("saved_approval", "prefix_rule", 2): {
        "what": "Keep this shortcut if you want matching commands to skip a prompt outside the sandbox. "
                "To narrow it, add words to its `pattern`, for example `[\"git\", \"status\"]` instead of `[\"git\"]`. "
                "Deleting line {line} removes this approval; another rule can still allow the same command.",
        "where": "on line {line}, add the next words of the command you meant to the `pattern` list",
        "ask": "Edit {file} to replace line {line} with a rule that allows only <the command you meant>",
        "check": "Open {where} and read line {line}: its `pattern` lists the words a command must start with."},
}
TEMPLATE_HEADLINES = {
    "destructive_tools": "Apps your config doesn't name have tools that can change or delete data turned on, set in "
                         "`apps._default`."}
TEMPLATE_ADVICE = {
    "automatic_tools": GROUP_PROMPT,
    "destructive_tools": {
        "what": "If you use unnamed apps only to read data, set `destructive_enabled = false` (tools marked as not destructive stay on; tools marked destructive, "
                "or not marked, turn off). Stricter: `enabled = false` (apps your config doesn't name turn off; apps "
                "you name stay on).",
        "where": "under `[apps._default]`",
        "ask": "Edit {file} to set `destructive_enabled = false` under `[apps._default]`"}}
KINDS = {"mcp_servers": "MCP server", "apps": "app"}
STRICTNESS = ("read-only", "workspace-write")


RULED_OUT = {
    "commands_without_prompts": ("**Codex asks before a command runs outside the sandbox.** "
                                 '`approval_policy` is `"on-request"` and `sandbox_mode` is `"{sandbox}"`. '
                                 + ORDINARY_STILL_RUN + " But " + SAVED_STILL),
    "unrestricted_filesystem": ('**The sandbox limits what commands can write.** `sandbox_mode` is `"{sandbox}"`, '
                                'not `"danger-full-access"`.'),
    "automatic_tools": ("**Your `{server}` MCP server's tools ask before each call.** Its "
                        '`default_tools_approval_mode` is `"prompt"` and `approval_policy` is `"on-request"`. '
                        "Once you approve a tool for the rest of the session, Codex stops asking for it."),
}
RULED_OUT_INTRO = ("stay-safe checked these rules against your settings, and they didn't match. Each line covers only "
                   "what the file says, not what Codex does when it runs.")
REQUIREMENTS_RULED_OUT_INTRO = ("Each line covers the settings stay-safe read or a limit in the system requirements file. "
                               "System requirements lines explain when the limit applies.")


def statement(item, entries):
    source, _, name = item["entry"].partition(":")
    if requirement := item.get("requirement"):
        _, rejected, _ = SYSTEM_REQUIREMENT_RULES[name]
        return (f'`{requirement["key"]}` in `{requirement["source"]}` does not allow `{name} = "{rejected}"`. '
                "When Codex starts, it uses an allowed value instead unless a higher requirements source "
                "(cloud requirements, legacy `managed_config.toml`, or macOS MDM) replaces the list.")
    sandbox = next((entry["observations"][0] for entry in entries
                    if entry["source"] == source and entry["name"] == "sandbox_mode"), None)
    return RULED_OUT[item["rule"]].format(sandbox=sandbox, server=parts(name)[-1])


def plain_statement(item, entries):
    return statement(item, entries).replace("**", "").replace("`", "")


def finding_context(report, files):
    sources = {entry["source"] for entry in report["catalog"] if entry["source"].startswith("config-")}
    gaps = {}
    for text in report["inspection_gaps"]:
        source, _, message = text.partition(": ")
        gaps.setdefault(source, set()).add(message)
    sources |= {source for source in gaps if source.startswith("config-")}
    full_profiles = full_access_profiles(report["catalog"])
    modes = {entry["source"]: entry["observations"][0] for entry in report["catalog"]
             if entry["name"] == "sandbox_mode" and entry["observations"]}
    own = {source: mode for source, mode in modes.items() if source not in full_profiles}
    never = {entry["source"] for entry in report["catalog"]
             if entry["name"] == "approval_policy" and entry["observations"] == ["never"]}
    full = {entry["source"]: entry["observations"][0] for entry in report["catalog"]
            if entry["name"] == "approval_policy" and len(entry["observations"]) == 2
            and entry["observations"][1].startswith(("with danger-full-access", f"with {FULL_ACCESS_PROFILE},"))}
    ai_reviewers = ai_review_sources(report["catalog"])
    profiles = {source for source, messages in gaps.items()
                if "default_permissions and sandbox_mode conflict; effective sandbox selection is unknown." in messages
                or ({codex_permissions.PROFILE_UNRESOLVED, *codex_permissions.PROFILE_LIMITS} & messages
                    and MISSING_SANDBOX not in messages
                    and "sandbox_mode is unsupported or invalid; its value was withheld." not in messages
                    and source not in own)}
    layers = report.get("_layers", {})
    context = {source: {"unchecked_rules": True} for source, messages in gaps.items()
               if any(limit in messages for limit in RULE_LIMITS)}
    for source in sources:
        related = layers.get(source, ())
        selectors = sorted(profiles.intersection((*related, source)), key=source_order)
        profile_files = ", ".join(f"`{files.get(key, key)}`" for key in selectors)
        read_only = next((key for key in related if own.get(key) == "read-only"), None)
        context[source] = {"sandbox": own.get(source), "profile": profile_files, "full_access": full.get(source),
                           "own_profile": source in profiles,
                           "full_profile": source in full_profiles, "ai_reviewer": source in ai_reviewers,
                           "ignored_sandbox": modes.get(source) if source in full_profiles else None,
                           "never_without_sandbox": source in never and MISSING_SANDBOX in gaps.get(source, ()),
                           "read_only_layer": read_only}
    return context


def ai_review_sources(catalog):
    return {entry["source"] for entry in catalog
            if entry["name"] == "approvals_reviewer" and entry["observations"][0] in AUTO_REVIEW_VALUES}


def full_access_profiles(catalog):
    return {entry["source"] for entry in catalog
            if entry["name"] == "default_permissions" and entry["observations"] == [FULL_ACCESS_PROFILE]}


def pick_spec(spec, context):
    if spec is COMMANDS:
        if context.get("full_profile"):
            return COMMANDS["full-on-request-profile" if context.get("full_access") == "on-request" else "full-profile"]
        if context.get("full_access") == "on-request":
            return COMMANDS["full-on-request-read-only" if context.get("read_only_layer") else "full-on-request"]
        if context.get("profile"):
            return COMMANDS["profile"]
        if context.get("sandbox") in STRICTNESS:
            return COMMANDS[context["sandbox"]]
        if context.get("read_only_layer"):
            return COMMANDS["read-only-layer"]
        return COMMANDS["missing" if context.get("never_without_sandbox") else None]
    if spec is SANDBOX:
        if context.get("full_profile"):
            return spec["profile"]
        return spec["read-only"] if context.get("read_only_layer") else spec[None]
    if spec is FULL_ACCESS_TOOLS and context.get("full_profile"):
        return {**spec, "ask": KEEP_SANDBOX.replace("sandbox_mode", "default_permissions")}
    return spec


HOOK_FAILS = ("fails to start, exits with an error, times out, or answers in a form Codex doesn't accept, such as "
              '`"permissionDecision": "ask"` or exit code 2 with nothing on stderr')
HOOK_FAILURE = {
    ON_FAILURE[frozenset({"continue"})]:
        f"When a hook here {HOOK_FAILS}, Codex runs the tool call anyway. To stop the call instead, set "
        '`onFailure` to `"block"` on each hook you rely on (Codex 0.173.0 or later).',
    ON_FAILURE[frozenset({"block"})]:
        f'When a hook here {HOOK_FAILS}, Codex 0.173.0 or later stops the tool call, as `onFailure` set to `"block"` asks.',
    ON_FAILURE[frozenset({"continue", "block"})]:
        f'When a hook here without `onFailure` set to `"block"` {HOOK_FAILS}, Codex runs the tool call anyway; hooks with '
        'it stop the call (Codex 0.173.0 or later). Set `onFailure` to `"block"` on each hook you rely on.'}
BRANCH = ("The hooks in this file, and any project script they run, come from the branch that's checked out. "
          "Codex's approval of a hook covers its entry in this file, including the command as written, but not the "
          "script that command runs. So when you check out a branch or pull request that changes the script and "
          "leaves the hook's entry as it was, Codex runs the new script under your earlier approval, without asking "
          "you again.")
BRANCH_CHECK = ("Before you check out a branch or pull request you didn't write in an agent session, read its changes "
                "to `.codex/` and to the scripts these hooks run.")
HOOK_BACKGROUND = ("A hook with `async = true` runs in the background and can't stop the call, and Codex skips it "
                   'if it also sets `onFailure` to `"block"`.')
HOOK_SKIPPED = ("A hook Codex skips, such as an untrusted project hook, doesn't run at all, so `onFailure` doesn't "
                "apply to it.")
HOOK_TERMINAL_SCOPE = ("For shell commands, `PreToolUse` checks only commands Codex starts directly, so check "
                       "`sandbox_mode` for the limits on commands Codex types into an open terminal.")


HELPER_KEYS = "`http_headers_helper` and `http_headers_helper_env_vars`"


def advice(risk, files, contexts, tool_edit=""):
    source, _, name = risk["entry"].partition(":")
    keys = parts(name)
    spec = (TEMPLATE_ADVICE.get(risk["rule"]) if keys == ["apps", "_default"]
            else ADVICE.get((risk["rule"], keys[0], len(keys))))
    if spec is None or (keys[0] == "prefix_rule" and not keys[1].isdigit()):
        return None
    context = contexts.get(source, {})
    full_access_tools = spec is FULL_ACCESS_TOOLS
    spec = pick_spec(spec, context)
    if risk["rule"] == "configured_program" and "program host not checked" in risk["configured_evidence"]:
        spec = {**spec, "check": "Check which machine the named environment uses. Then check installation records "
                                 "on that machine for the program without running it or sharing private values. "
                                 "If you cannot identify the host, the feature using this program remains unknown."}
    if risk["rule"] == "configured_program" and "HTTP; endpoint withheld" in risk["configured_evidence"]:
        keys_to_remove = HELPER_KEYS if HELPER_REQUEST in risk["configured_evidence"] else "`http_headers_helper`"
        spec = {**spec,
                "what": "This command supplies HTTP headers. After removal, the server stays enabled but may stop "
                        "authenticating. Disable the server instead if you do not use its tools.",
                "where": "under `[{table}]`, remove " + keys_to_remove,
                "ask": "Edit {file} to remove " + keys_to_remove + " from `[{table}]`",
                "check": "Check which credentials your server requires before removing its header helper."}
    path = files.get(source)
    mode = context.get("sandbox")
    switch_reviewer = context.get("ai_reviewer") and name == "approval_policy" and "never" in risk["configured_evidence"]
    fields = {"file": f"`{path}`" if path else f"`<{source}>`", "where": f"`{path}`" if path else f"`<{source}>`",
              "table": name, "name": keys[1] if len(keys) > 1 else "", "tool": keys[3] if len(keys) == 4 else "",
              "kind": KINDS.get(keys[0], ""), "line": keys[1] if len(keys) > 1 else "",
              "tool_edit": tool_edit,
              "command_intro": RECEIVE_REQUESTS if switch_reviewer else ASK_FOR_BLOCKED,
              "approval": USER_REVIEW if switch_reviewer else ON_REQUEST,
              "approval_keys": "`approval_policy` and `approvals_reviewer`" if switch_reviewer else "`approval_policy`",
              "reviewer_check": ", `approvals_reviewer`," if switch_reviewer else "",
              "program_location": ("The configured path points inside the Codex app bundle on macOS. "
                                   if "configured program path in Codex app bundle" in risk["configured_evidence"]
                                   else ""),
              "label": context.get("read_only_layer"), "profile": context.get("profile", ""),
              "mode_note": f"This file sets `sandbox_mode` to `{mode}`. " if mode else ""}
    fill = lambda text: text.format(**fields)
    paragraphs = [f"*What to do:* {fill(spec['what'])}",
                  f"*Change it:* {fill(spec['where'])}, or ask Codex: \"{fill(spec['ask'])}; show only what you change.\""]
    if "whole_command_note" in risk:
        paragraphs[0] += (f" If line {fields['line']} holds a token or password, delete the line and rotate that "
                          "secret with its provider.")
    if risk["rule"] == "unrestricted_filesystem":
        paragraphs[0] += " " + FULL_ACCESS_CAUTION
    if "advice" in risk:
        paragraphs[0] += " " + risk["advice"]
    if full_access_tools:
        sandbox_edit = fill(pick_spec(SANDBOX, context)["what"])
        paragraphs.append('*Alternative if you want to keep prompts off:* Keep `approval_policy = "never"` '
                          "and restrict the sandbox so Codex refuses tool calls that require approval. " + sandbox_edit)
    if "terminal_scope_note" in risk:
        paragraphs[0] += " " + risk["terminal_scope_note"]
    failure = next((HOOK_FAILURE[o] for o in risk["configured_evidence"] if o in HOOK_FAILURE), None)
    if failure:
        background = HOOK_BACKGROUND + " " if BACKGROUND_HOOK in risk["configured_evidence"] else ""
        paragraphs[0] += " " + failure + " " + background + HOOK_SKIPPED
    if "check" in spec:
        paragraphs.append(f"*Check:* {fill(spec['check'])}" + (" " + BRANCH_CHECK if "branch_note" in risk else ""))
    return "\n\n".join(paragraphs)


def note(report, files):
    passed = any(risk["entry"].startswith(("config-", "rules-")) and risk["entry"].partition(":")[0] not in files
                 for risk in report["risks"])
    return NOTE.format(placeholders=PLACEHOLDERS if passed else "")


WITHHELD = "The value is left out of this report."
EXTRA_FOLDERS = "Some may be outside your workspace. Their paths are withheld."
REVIEW_ROOTS = ("Review each folder in `writable_roots` and remove any that commands shouldn't change, "
                "such as the Docker socket (`/var/run/docker.sock`).")
CONFIG_READ_ERRORS = (DEFAULT_CONFIG_UNREADABLE, SELECTED_CONFIG_UNREADABLE)
PARSE_EFFECT = ("When one rules file can't be parsed, Codex may ignore every rules file, so rules that forbid a "
                "command or ask first may not apply in any of them.")
UNREADABLE_TITLE = "Stay-safe couldn't read your Codex config file."
CONFIG_LOAD_ERROR = "Codex cannot load this configuration"


TABLE_GAP_TITLE = (
    "**Not checked: your `{label}` settings.** `{label}` isn't written as a group of settings, such as a "
    "`[section]`, so stay-safe couldn't read the settings in it.")
FORWARDING_LEAD = ("**Not checked:** In {location}, `gateway_oauth.openai_delivery` requests forwarding the OpenAI credential "
                   "in a separate header.")
GAPS = {
    INVALID_MODEL_PROVIDER: (
        "**Not checked: your model provider selection.** `model_provider` must be a string.",
        "Set `model_provider` to the quoted name of the provider you want to use."),
    INVALID_OPENAI_BASE_URL: (
        "**Not checked: the OpenAI address.** `openai_base_url` must be a string.",
        "Set `openai_base_url` to a quoted address."),
    INVALID_PROVIDER_BASE_URL: (
        "**Not checked: your selected model provider's address.** `base_url` must be a string.",
        "Set `base_url` to a quoted address in the selected provider's table."),
    **dict.fromkeys(CONFIG_READ_ERRORS, (
        f"**{UNREADABLE_TITLE}** Stay-safe can't tell from this file whether "
        "Codex passes variables such as `GITHUB_TOKEN` to commands.",
        CONFIG_READ_ACTION + "\n\n*Check:* " + ENVIRONMENT_CHECK)),
    APPS_LAUNCH_GAP: (
        "**Not checked: launches outside a Codex session.** A session ignores the program configured in "
        "`mcp_servers.codex_apps`. Stay-safe did not check whether other Codex operations can start it.",
        "Before checking MCP server status without an active session, review `command` or `http_headers_helper` "
        "under `[mcp_servers.codex_apps]` in your config file."),
    f"For MCP server `{{label}}`, stay-safe did not check the regex matcher in `{REQUIREMENTS_FILE}`.": (
        f"**Not checked: whether `{REQUIREMENTS_FILE}` allows the `{{label}}` MCP server.** "
        "The file uses a regex for this server, and stay-safe did not check it.",
        "Check with your administrator whether the regex allows this server's command or URL, then rerun stay-safe."),
    ENV_GAP: (
        "**Not checked: other fields under `[shell_environment_policy]`.** " + ENV_SCOPE,
        "Review the other fields under `[shell_environment_policy]`, including any filters or added variables."),
    MCP_LAUNCH_ENVIRONMENT: (
        "**Not checked: where `{label}` would run.** Its command is configured to run in a named "
        "environment. stay-safe did not check whether the environment exists or which machine "
        "would run the program.",
        "Look up `environment_id` under `[{label}]` in your config file. Check which machine "
        "that environment uses and what the program could access there."),
    INLINE_HTTP_HEADERS: (
        "**Not checked: inline values in `{label}.http_headers`.** stay-safe did not check these entries for credentials.",
        HEADER_CHECK_HINT.replace("--check-header-credentials", "`--check-header-credentials`")),
    UNKNOWN_HEADER: (
        "**" + HEADER_REVIEW.replace("{label}", "`{label}`") + "** " + HEADER_REASON,
        HEADER_ACTION.replace("env_http_headers", "`env_http_headers`")),
    INLINE_MCP_VALUES: (
        "**Not checked: inline values in `{label}`.** stay-safe did not check these entries for credentials.",
        "Review the entries for credentials in your own configuration file."),
    INVALID_MCP_MAP: (
        "**Codex cannot load this configuration.** `{label}` must be a table of strings.",
        "Give each entry in `{label}` a quoted string value, or remove the setting."),
    "Unchecked section {label}; its settings were not evaluated.": (
        "**Not checked: `{label}`.** Its settings were not evaluated.",
        "Review the `{label}` section in your selected file yourself."),
    "projects contains {label} recognized trusted declarations; project settings were not inspected.": (
        "**Not checked: project settings.** Projects marked as trusted in your file: {label}. "
        "Their settings were not inspected.",
        "Review the `projects` section in your selected file and the settings for projects you trust."),
    UNTRUSTED_PROJECT_SKILLS: (
        "**Not checked: skills in projects you marked untrusted.** Codex is reported to still load an untrusted "
        "project's `.codex/skills` and `.agents/skills` as instructions, so marking a project untrusted may not keep "
        f"out what its skills tell the agent ([openai/codex#68473]({UNTRUSTED_SKILLS_ISSUE}), reported for "
        f"{UNTRUSTED_SKILLS_VERSION}, not verified).",
        "Open repositories you don't trust with `--sandbox read-only`, or set `sandbox_mode = \"read-only\"`. "
        "A read-only sandbox limits what a repository's skills can make commands do."),
    "projects contains malformed or unsupported data; its declarations could not be fully assessed.": (
        "**Not checked: some project declarations.** The project declarations could not be fully assessed. "
        "Some data is malformed or unsupported, so a reported count covers only recognized declarations.",
        "Check each entry in the `projects` section of your selected file yourself."),
    'Selected config file is missing. Check the path supplied to --config.': (
        '**Not checked: your config file.** The selected file is missing.',
        'Check the path supplied to --config.'),
    'Selected config file is a symlink and was not followed. Select its target file explicitly with --config.': (
        "**Not checked: your config file.** The selected file is a symlink, so stay-safe didn't follow it.",
        'Select its target file explicitly with --config.'),
    'Selected config file is not valid UTF-8. Save a copy as UTF-8 and select it with --config.': (
        "**Not checked: your config file.** The selected file isn't valid UTF-8. Its contents are left out of this report.",
        'Save a copy as UTF-8 and select it with --config.'),
    'Selected config file is not valid TOML. Fix the TOML syntax locally, then run stay-safe again.': (
        "**Not checked: your config file.** The selected file isn't valid TOML. Parser details are left out of this report.",
        'Fix the TOML syntax locally, then run stay-safe again.'),
    HOOKS_NOT_OBJECT: (
        "**Not checked: your `hooks` settings.** The `hooks` value in `hooks.json` isn't a JSON object.",
        "Write `hooks` as a JSON object with event names as keys, then run stay-safe again."),
    HOOK_DESCRIPTION_INVALID: (
        "**Not checked: `description`.** The description in `hooks.json` needs text or null.",
        "Set `description` to text, or remove it."),
    HOOKS_FILE_INVALID: (
        "**Not checked: your hooks file.** The selected file isn't a valid JSON object. Parser details are left out of "
        "this report.",
        JSON_ACTION),
    "Input is not a regular file.": (
        "**Not checked: your config file.** It isn't a regular file, so stay-safe didn't read it.",
        "Make sure the path is a regular file, then run stay-safe again."),
    "Input exceeds the 1 MiB size limit.": (
        "**Not checked: your config file.** It's larger than 1 MiB, so stay-safe didn't read any of it.",
        "Check that you selected the right file and that it's under 1 MiB."),
    "Input is missing, unreadable, a symlink, or invalid UTF-8 TOML; raw errors were withheld.": (
        "**Not checked: your config file.** stay-safe couldn't read it: it's missing, unreadable, a symlink, or "
        "not valid UTF-8 TOML. Error details are left out of this report.",
        "Check that the file exists, is readable and is valid TOML; for a symlink, select the file it points to."),
    "approval_policy is absent; the reader does not infer its effective value.": (
        "**Not checked: your approval setting.** `approval_policy` isn't in your config file, so stay-safe can't "
        "tell whether Codex asks before running commands.",
        "Leave `approval_policy` unset to keep the approval behavior Codex would otherwise use. " + INHERITED_APPROVAL_EDIT),
    UNHANDLED_POLICY: (
        "**Not checked: your approval setting.** stay-safe recognizes your `approval_policy` value but doesn't "
        "assess it, so it can't tell when Codex asks before running commands.",
        "Review this setting yourself, or switch to `\"on-request\"`, which stay-safe can assess."),
    INVALID_REVIEWER: (
        "**Not checked: who answers approval requests.** Your `{label}` value isn't `\"user\"`, "
        "`\"auto_review\"` or `\"guardian_subagent\"`, so stay-safe can't tell "
        f"whether you or an AI reviewer answers Codex's requests. {WITHHELD}",
        'Set `{label} = "user"` to answer requests yourself, or `"auto_review"` for an AI reviewer.'),
    INVALID_POLICY: (
        "**Not checked: your approval setting.** Your `approval_policy` value isn't one stay-safe supports, so it "
        f"can't tell whether Codex asks before running commands. {WITHHELD}",
        "Set it to a supported value such as `\"on-request\"`."),
    MISSING_SANDBOX: (
        "**Not checked: your sandbox setting.** `sandbox_mode` isn't in your config file, so stay-safe can't tell "
        "what commands Codex runs are allowed to do.",
        SANDBOX_CHOICE.format(first="workspace-write", second="read-only")),
    ROOTS_NO_WORKSPACE: (
        "**Not checked: extra writable folders.** Your config lists folders commands may write. "
        f"{EXTRA_FOLDERS} Supply `--workspace DIR` to check for a direct grant to the project's `.codex`.",
        REVIEW_ROOTS),
    PARENT_SCOPE: (
        f"**Not checked: other effects of extra writable folders.** {PARENT_NOTE} Paths are withheld. "
        "The project settings check covers a direct grant to `.codex`. Aliases and folder contents are unchecked.",
        REVIEW_ROOTS),
    ROOTS_SCOPE: (
        f"**Not checked: other effects of extra writable folders.** {EXTRA_FOLDERS} The project settings "
        "check covers a direct grant to `.codex`. It leaves other relative paths, aliases and the folders' "
        "contents unchecked.",
        REVIEW_ROOTS),
    ROOTS_CONFIG_UNKNOWN: (
        f"**Not checked: write access to project settings.** {EXTRA_FOLDERS} Stay-safe could not "
        "identify the selected file as the project's settings file, so it could not check the direct grant.",
        "Check that the selected workspace and its settings file are accessible, then rerun the check."),
    ROOT_HOME_UNKNOWN: (
        "**Not checked: home-relative writable folders.** The file uses `~` or `~/`, "
        "but `HOME` does not give an absolute path for the comparison.",
        "Check these entries locally or rerun with `HOME` set to the absolute path of the "
        "intended user's home."),
    WORKSPACE_UNKNOWN: (
        "**Not checked: the project settings directory.** A path component is a symlink, "
        "is not a directory, or could not be checked.",
        "Use the project's direct directory path and check the listed roots locally."),
    WORKSPACE_HOME_UNKNOWN: (
        "**Not checked: the project settings directory.** The user Codex home is unknown "
        "or has an unresolved path or alias.",
        "Check the path to your Codex home and the workspace locally."),
    "sandbox_workspace_write.writable_roots is invalid; its value was withheld.": (
        "**Not checked: extra folders commands can write to.** Your `writable_roots` isn't a list of folder "
        f"paths, so stay-safe can't tell where commands can write. {WITHHELD}",
        "Make `writable_roots` a list of folder paths, or remove it."),
    "sandbox_mode is unsupported or invalid; its value was withheld.": (
        "**Not checked: your sandbox setting.** Your `sandbox_mode` value isn't one stay-safe supports, so it "
        f"can't tell what commands Codex runs are allowed to do. {WITHHELD}",
        "Set it to `\"read-only\"`, `\"workspace-write\"` or `\"danger-full-access\"`."),
    **{message: ("**Not checked: your permission profiles.** " + message,
                 "Review those settings in the files Codex uses.")
       for message in codex_permissions.PROFILE_LIMITS},
    codex_permissions.PROFILE_UNRESOLVED: (
        "**Not checked: your permission profiles.** Stay-safe doesn't check permission profiles or what commands "
        "they allow.",
        "Review your permission profiles yourself; findings about this file's sandbox may not apply."),
    WINDOWS_READ_LIMITS: (
        "**Not checked: whether your read limits hold on Windows.** Codex's sandbox enforces the `\"deny\"` entries "
        "in your permission profiles. Users report that with the elevated Windows sandbox "
        "(`[windows] sandbox = \"elevated\"`, or the older `elevated_windows_sandbox = true` under `[features]`), "
        f"Codex can still read files outside the folders a profile allows ([openai/codex#61669]({WINDOWS_READ_LIMITS_ISSUE}), reported, "
        f"not verified; [our reply]({WINDOWS_READ_LIMITS_REPLY})).",
        "To check yours, put a dummy file outside your workspace and the folders your profile allows, then ask Codex "
        "to read it. When Codex shows what's in it, don't rely on that read limit."),
    "default_permissions and sandbox_mode conflict; effective sandbox selection is unknown.": (
        "**Not checked: which sandbox Codex uses.** Your config file sets both `default_permissions` and "
        "`sandbox_mode`, so stay-safe can't tell which one Codex uses.",
        "Keep only one of `default_permissions` and `sandbox_mode`, then run stay-safe again."),
    LEGACY_PROFILE_SELECTOR: (
        f"**This file uses an old way to select a profile.** Codex {PROFILE_LOADER_VERSION} stops if "
        "`profile` is in the configuration it uses at startup. It ignores this setting in project configuration. "
        f"{INLINE_PROFILE_OVERRIDE}",
        "Remove the `profile` setting. To use a user profile named `work`, move the settings inside "
        "`[profiles.work]` in your main config into `work.config.toml` in your Codex folder. Remove the old table and start Codex "
        "with `--profile work`. Then run stay-safe with `--config` and the path to that file to check its settings."),
    LEGACY_PROFILE_TABLES: (
        "**This file defines a profile but doesn’t select it.** If this is your main `config.toml` and you "
        f"start Codex {PROFILE_LOADER_VERSION} with `--profile` and a name defined here, the matching table stops "
        "Codex from loading. Starting with a name this file doesn’t define does not trigger that conflict. "
        f"{INLINE_PROFILE_OVERRIDE}",
        "If you want to use one of these profiles, move its settings into a separate file in your Codex folder "
        "and remove the matching table from the main config. For example, use `work.config.toml` with "
        "`--profile work`."),
    INVALID_PROFILE_SELECTOR: (
        "**`profile` isn’t a quoted name.** Codex expects a string here. It ignores this setting in project "
        "configuration.",
        "Remove the `profile` setting. To choose a profile, use a separate profile file and select it with "
        "`--profile`."),
    EMPTY_PROFILES: (
        "**Not checked: profile selection.** The `profiles` table is empty. It defines no names that could "
        "conflict with a startup profile.",
        "If you start Codex with `--profile`, review the separate profile file you select."),
    "shell_environment_policy.inherit is unsupported or invalid; its value was withheld.": (
        "**Not checked: whether commands get your environment variables.** Your "
        f"`shell_environment_policy.inherit` value isn't one stay-safe supports. {WITHHELD}",
        "Set `inherit` to `\"all\"`, `\"core\"` or `\"none\"`."),
    "shell_environment_policy.ignore_default_excludes has an invalid boolean; its behavior is unknown.": (
        "**Not checked: whether commands get your environment variables.** Your "
        "`shell_environment_policy.ignore_default_excludes` isn't true or false.",
        "Set `ignore_default_excludes` to `true` or `false`."),
    INVALID_GOAL_BUDGET_GAP: (
        "**Not checked: the Codex Goal token budget.** Invalid value withheld.",
        "Replace the setting with `[goals]` followed by `max_goal_token_budget = 250000` on the next line. "
        "If the table exists, edit its entry. Use an unquoted integer from 1 to 9,223,372,036,854,775,807 "
        "and rerun stay-safe."),
    "Configuration contains fields outside reader coverage; their values were withheld.": (
        "**Not checked: some settings in your config file.** Some settings in your config file aren't ones "
        "stay-safe reads, so it can't tell what they change. Their values are left out of this report.",
        "Review those settings yourself; stay-safe didn't evaluate them."),
    "profiles must be a table.": (
        TABLE_GAP_TITLE.format(label="profiles"),
        "Remove the malformed `profiles` value. If you want to use a profile, put its settings in a separate "
        "profile file in your Codex folder."),
    "{label} must be a table.": (TABLE_GAP_TITLE, "Rewrite it as a group of settings, then run stay-safe again."),
    "{label} contains fields outside reader coverage; their values were withheld.": (
        "**Not checked: some `{label}` settings.** Some fields in `{label}` aren't ones stay-safe reads, so it "
        "can't tell what they change. Their values are left out of this report.",
        "Review the other settings under `{label}` yourself; stay-safe didn't evaluate them."),
    "{label} has an invalid boolean; its behavior is unknown.": (
        "**Not checked: an on/off setting in `{label}`.** A setting in `{label}` that should be true or false "
        "isn't, so stay-safe can't tell what it does.",
        "Set it to `true` or `false`."),
    "{label} contains a name that cannot be included in a shareable report.": (
        "**Not checked: an entry in `{label}`.** Its name looks like it could be private, such as an address or "
        "a key, so stay-safe left the entry out of this report.",
        "Review that entry yourself, since it isn't in this report."),
    "{label} contains an entry that is not a table.": (
        "**Not checked: an entry in `{label}`.** It isn't written as a group of settings, such as a `[section]`, "
        "so stay-safe couldn't read it.",
        "Rewrite it as a group of settings, then run stay-safe again."),
    "A tool approval mode is unsupported or invalid; its value was withheld.": (
        "**Not checked: a tool approval setting.** A `default_tools_approval_mode` value isn't one stay-safe "
        f"supports, so it can't tell when Codex asks before using those tools. {WITHHELD}",
        f'Set it to {APPROVAL_OPTIONS}; use `"prompt"` to request approval.'),
    "A per-tool approval mode is unsupported or invalid; its value was withheld.": (
        "**Not checked: a tool approval setting.** A tool's `approval_mode` value isn't one stay-safe supports, "
        f"so it can't tell when Codex asks before using that tool. {WITHHELD}",
        f'Set it to {APPROVAL_OPTIONS}; use `"prompt"` to request approval.'),
    "A tool allow/deny list contains a name that cannot be included in a shareable report.": (
        "**Not shown: a tool name in an allow or deny list.** A name in `enabled_tools` or `disabled_tools` looks "
        "like it could be private, so it's left out of this report.",
        "Review the full list in your config file yourself."),
    "An MCP transport is missing, conflicting or invalid.": (
        "**Not checked: how an MCP server connects.** An MCP server needs either a `command` or a `url`; this one "
        "has neither, both, or an invalid one, so stay-safe can't tell how it connects.",
        "Give the server either a `command` or a `url`, not both."),
    "An MCP header-helper command is invalid; its value was withheld.": (
        "**Not checked: an MCP header-helper command.** An `http_headers_helper` value isn't a valid command, so "
        f"stay-safe didn't assess it. {WITHHELD}",
        "Set `http_headers_helper` to the command you mean to run, or remove it."),
    **{f"Codex cannot load this configuration because stdio MCP server {{label}} sets {field}.": (
        "**Codex can't load this configuration.** The `{label}` server uses `command` (stdio). "
        f"The `{field}` setting applies to HTTP servers.",
        f"To keep using stdio, remove `{field}` from this server's settings.") for field in MCP_HTTP_AUTH_FIELDS},
    **{f"Codex cannot load this configuration because HTTP MCP server {{label}} sets {field}.": (
        "**Codex can't load this configuration.** The `{label}` server uses `url` (HTTP). "
        f"The `{field}` setting applies to stdio servers.",
        f"To keep using HTTP, remove `{field}` from this server's settings.") for field in MCP_STDIO_FIELDS},
    "Codex cannot load this configuration because MCP server {label} sets bearer_token.": (
        "**Codex can't load this configuration.** The `{label}` server sets `bearer_token`, "
        "which Codex rejects on both stdio and HTTP servers.",
        "Remove `bearer_token` from this server's settings. For HTTP bearer authentication, "
        "use `bearer_token_env_var` to name the environment variable."),
    **{HELPER_ERROR.format(label="{label}", reason=reason): (
        "**Codex cannot load this configuration.** On MCP server {location}, `http_headers_helper_env_vars` " + reason + ".",
        "Remove `http_headers_helper_env_vars` to drop the request.")
       for reason in (HELPER_SOURCE, HELPER_ENTRY, HELPER_NAMES)},
    "Codex cannot load this configuration because stdio MCP server {label} sets http_headers_helper.": (
        "**Codex can't load this configuration.** The `{label}` server uses `command` (stdio). "
        "Codex accepts `http_headers_helper` only on HTTP servers.",
        "To keep using stdio, remove `http_headers_helper` from this server's settings."),
    PROVIDER_AWS_REJECTED: (
        "**Codex cannot load this configuration.** Provider {location} sets `aws`, "
        "which requires `amazon-bedrock` or `amazon-bedrock-runtime`.",
        "In {location}, remove `aws`."),
    BEDROCK_FIELD_REJECTED: (
        "**Codex cannot load this configuration.** Bedrock provider {location} sets `{field}`.",
        "In {location}, remove `{field}`."),
    USAGE_DESTINATION: (
        "**Not checked:** In {location}, `usage_url` is for usage requests. Stay-safe did not check whether your session sends a request or what credentials it uses.",
        "Compare the address in this file with the usage endpoint you expect."),
    FORWARDING: (
        FORWARDING_LEAD,
        "Check that the gateway expects this header and you trust it with the credential."),
    FORWARDING_CONFLICT: (
        FORWARDING_LEAD,
        "Check this file. Forwarding needs `requires_openai_auth = true` and the gateway token in `Authorization` (Bearer)."),
    PROVIDER_FIELDS_CONFLICT: (
        "**Codex cannot load this configuration.** Provider {location} sets both `{field}` and `{other}`.",
        "In {location}, remove either `{field}` or `{other}`."),
    "Per-account app policy is not evaluated; account identifiers were withheld.": (
        "**Not checked: per-account app settings.** An app has per-account settings (`links`), which stay-safe "
        "doesn't assess. Account identifiers are left out of this report.",
        "Review those per-account settings yourself."),
    "App approvals_reviewer is not evaluated; Codex may let a reviewer decide an app's tool calls instead of asking you.": (
        "**Not checked: an app's approval reviewer.** An app sets `approvals_reviewer` (in `[apps.<name>]` or "
        "`[apps._default]`), which can let a reviewer such as automatic review decide its tool calls instead of "
        "asking you. stay-safe doesn't assess it.",
        "Check the tool and linked account first. "
        "Check the reviewer on the App and on `apps._default`. If you remove the App's override, the App can still "
        "inherit automatic review from `apps._default`."),
    APP_TOOL_REVIEWER_GAP: (
        "**Not checked: `{label}`.** If this tool needs approval, your file asks Codex to have an AI reviewer "
        "approve or deny the request. Your organization can limit who may review requests. For example, if its "
        "policy allows only human review, Codex may ask you to decide. Stay-safe can’t tell from this file "
        "which policy applies to your run.",
        "Codex added this tool setting in 0.172.0. Check which reviewers your organization allows and whether "
        "it requires AI review for your model."),
    INVALID_APPROVAL: (
        f"**Codex cannot load this configuration file.** `{{label}}` must be {APPROVAL_OPTIONS}.",
        f"Set `{{label}}` to {APPROVAL_OPTIONS}."),
    INVALID_BOOLEAN: (
        "**Codex cannot load this configuration file.** `{label}` must be `true` or `false` without quotes.",
        "Set `{label}` to `true` or `false` without quotes."),
    "Model-provider command-backed authentication is outside reader coverage.": (
        "**Not checked: a model provider's sign-in command.** A model provider gets its credentials by running a "
        "command (`auth`), which stay-safe doesn't assess.",
        "Review that command yourself; stay-safe doesn't check it."),
    "Model-provider setting {label} is for a credential command. Stay-safe did not check its value.": (
        "**Not checked: a model provider's `{label}`.** This setting is for a credential command. Stay-safe did not check its value.",
        "Find `{label}` under `[model_providers.<name>]` and review its value. If it specifies a command, check that you trust it."),
    "otel.headers_helper is for a command that supplies telemetry headers. Stay-safe did not check its value.": (
        "**Not checked: `otel.headers_helper`.** This setting is for a command that supplies telemetry headers. "
        "Stay-safe did not check its value.",
        "Review `otel.headers_helper`. If it specifies a command, check that you trust it."),
    "notify is not a command list with a nonempty program.": (
        "**Not checked: your `notify` setting.** It isn't a list that starts with a program name, so stay-safe "
        "can't tell whether it starts a program.",
        "Write `notify` as a list that starts with the program, or remove it."),
    "hooks contains an invalid event configuration.": (
        "**Not checked: a hook event.** A hook event in your config file isn't a list, so stay-safe couldn't read "
        "its hooks.",
        "Write each hook event as a list of hook groups, or remove it."),
    "hooks contains an invalid handler group.": (
        "**Not checked: a group of hooks.** A hook group in your config file isn't in the expected form, so "
        "stay-safe couldn't read the hooks in it.",
        "Fix or remove that hook group."),
    HOOKS_CONFIG_UNKNOWN: (
        "**Not checked: where your hooks come from.** Stay-safe could not tell whether the selected file is the "
        "project's settings file, so it didn't say whether its hooks come from the checked-out branch.",
        "Check that the selected workspace and its `.codex` folder are accessible, then rerun the check."),
    INVALID_HOOK_ROOTS: (
        "**Not checked: `includeWorkspaceRoots` in {location} group {position}, hook {count}.**",
        "Use `true` or `false`."),
    UNKNOWN_ON_FAILURE: (
        "**Not checked: a `PreToolUse` hook's `onFailure` value.** It isn't `\"continue\"` or `\"block\"`, so stay-safe "
        "didn't check what Codex does with the tool call when your `PreToolUse` hooks fail.",
        'Set `onFailure` to `"block"` on the hook if a failed check should stop the tool call, or `"continue"` to let '
        "the call run (Codex 0.173.0 or later)."),
    "Hook execution policy is outside reader coverage.": (
        "**Not checked: whether your hooks are trusted and turned on.** stay-safe doesn't read the settings that "
        "decide whether Codex runs your hooks, so it treats each hook command as able to run.",
        "Check which hooks Codex trusts and has turned on, and remove any you don't use."),
    CACHED_FULL_ACCESS_GAP: (
        "**Not checked: whether Codex can use live search.** With full access, Codex prefers live search "
        "over your cached setting if your model provider allows external web access and your search-mode "
        "requirements allow live search. Stay-safe doesn't check either condition.",
        'Set `web_search = "disabled"` to turn off the built-in search tool, or keep `"cached"` and switch '
        'to a restricted sandbox such as `sandbox_mode = "read-only"` so full access no longer promotes it to live search.'),
    "web_search is unsupported or invalid; its value was withheld.": (
        f"**Not checked: your web search setting.** Your `web_search` value isn't one stay-safe supports. {WITHHELD}",
        "Set it to `\"disabled\"`, `\"cached\"`, `\"indexed\"` or `\"live\"`."),
    "Rules input is not a regular file.": (
        "**Not checked: your rules file.** It isn't a regular file, so stay-safe didn't read it.",
        "Select the rules file itself with `--rules`."),
    "Rules input exceeds the 1 MiB size limit.": (
        "**Not checked: your rules file.** It's larger than 1 MiB, so stay-safe didn't read any of it.",
        "Check that you selected the right rules file and that it's under 1 MiB."),
    "Selected rules input is missing; its path was withheld.": (
        "**Not checked: your rules file.** The rules file you selected doesn't exist. Its path is left out of "
        "this report.",
        "Check the path you gave with `--rules`."),
    "Rules input is unreadable, a symlink or invalid UTF-8; raw errors were withheld.": (
        "**Not checked: your rules file.** stay-safe couldn't read it: it's unreadable, a symlink, or not valid "
        "UTF-8. Error details are left out of this report.",
        "Check that the file is readable and valid UTF-8; for a symlink, select the file it points to."),
    UNBALANCED: (
        "**Not checked: whether Codex uses your rules.** Your rules file `{label}` has an unbalanced bracket or "
        "quote starting on line {position}. " + PARSE_EFFECT,
        "Fix the bracket or quote that starts on line {position} of `{label}`, then run stay-safe again."),
    UNBALANCED_WITHHELD: (
        "**Not checked: whether Codex uses your rules.** A rules file has an unbalanced bracket or quote starting "
        "on line {position}. Its name is left out of this report. " + PARSE_EFFECT,
        "Find the `.rules` file with an unbalanced bracket or quote on line {position}, fix it, "
        "then run stay-safe again."),
    UNBALANCED_WITHHELD_MANY: (
        "**Not checked: whether Codex uses your rules.** {count} rules files have an unbalanced bracket or quote "
        "starting on line {position}. Their names are left out of this report. " + PARSE_EFFECT,
        "Find the `.rules` files with an unbalanced bracket or quote on line {position}, "
        "fix them, then run stay-safe again."),
    UNCHECKED_RULE_LINES: (
        "**Not checked: some lines in your rules file.** stay-safe lists literal `prefix_rule` approvals, including "
        "multiline rules and rules that default to allow. Unchecked rules may ask first or forbid commands that "
        "a listed approval allows.",
        "Review the other lines in your rules file yourself, especially rules that ask first or forbid a command."),
    "The rules directory cannot be listed; other rules files may exist and were not inspected.": (
        "**Not checked: other rules files.** stay-safe couldn't list your `rules` folder, so there may be rules "
        "files it didn't read.",
        "Check that `rules` in your Codex folder is a folder you can read, then run stay-safe again."),
    "A rules entry could not be checked to determine whether it is a file.": (
        "**Not checked: other rules files.** stay-safe couldn't tell whether an entry in your `rules` folder is a file.",
        "Check that you can inspect the entries in your Codex `rules` folder, then run stay-safe again."),
    "Other rules files exist and were not inspected.": (
        "**Not checked: other rules files.** Your `rules` folder has other `.rules` files besides "
        "`default.rules`. Codex reads them too, but stay-safe doesn't.",
        "Review the other `.rules` files yourself, or check one with `--rules`."),
    "Codex home: CODEX_HOME is set but is missing, not a directory or cannot be checked; "
    "Codex would not start, so no default files were inspected.": (
        "**Not checked: your Codex folder.** `CODEX_HOME` points to something that's missing, isn't a folder or "
        "can't be checked. Codex wouldn't start, so stay-safe read no files.",
        "Point `CODEX_HOME` at your Codex folder, or unset it to use `~/.codex`."),
    "Codex home: CODEX_HOME is unset and the home directory cannot be determined; no default files were inspected.": (
        "**Not checked: your Codex folder.** `CODEX_HOME` isn't set and stay-safe couldn't find your home "
        "folder, so it read no files.",
        "Set `HOME` or `CODEX_HOME`, or select files with `--config` and `--rules`."),
    "Codex home: Could not check the plugin cache. Check that you can open plugins/cache in your Codex folder.": (
        "**Not checked: your Codex plugins.** Could not check the plugin cache.",
        "Check that you can open `plugins/cache` in your Codex folder."),
    "Codex home: plugins/cache holds Codex plugins that were not inspected.": (
        "**Not checked: your Codex plugins.** Your Codex folder has plugins in `plugins/cache`, which stay-safe "
        "doesn't read.",
        "Review the plugins in `plugins/cache` yourself."),
    "features.apps has an invalid boolean; its behavior is unknown.": (
        "**Not checked: the ChatGPT Apps connection.** Your `features.apps` isn't true or false, so stay-safe can't "
        "tell whether Codex adds the ChatGPT Apps connection.",
        "Set `features.apps` to `true` or `false`."),
    "System config folder: /etc/codex holds Codex configuration that was not inspected.": (
        "**Not checked: Codex's system folder.** `/etc/codex` holds Codex settings or rules that stay-safe "
        "doesn't read.",
        "Review the files in `/etc/codex` yourself."),
    HOME_HOOKS_UNREADABLE: (
        "**Not checked: your `hooks.json` file.** Stay-safe couldn't read it.",
        "Check that it is a readable file and not a symlink."),
    HOME_HOOKS_INVALID: (
        "**Not checked: your `hooks.json` file.** It isn't a valid JSON object. Parser details are left out of this report.",
        JSON_ACTION),
    "Codex home: skills holds Codex skills that were not inspected.": (
        "**Not checked: your Codex skills.** Your Codex folder has skills in `skills`, which stay-safe doesn't read.",
        "Review the skills in `skills` yourself."),
    "Codex home: Could not check the skills folder. Check that you can open skills in your Codex folder.": (
        "**Not checked: your Codex skills.** Could not check the skills folder.",
        "Check that you can open `skills` in your Codex folder."),
    "~/.agents/skills holds Codex skills that were not inspected.": (
        "**Not checked: your Codex skills.** Your `~/.agents/skills` folder has skills that stay-safe doesn't read.",
        "Review the skills in `~/.agents/skills` yourself."),
    "Could not check ~/.agents/skills. Check that you can open the folder.": (
        "**Not checked: your Codex skills.** Could not check `~/.agents/skills`.",
        "Check that you can open `~/.agents/skills`."),
    "Could not check ~/.agents/skills because the home folder could not be determined.": (
        "**Not checked: your Codex skills.** Could not find your home folder, so `~/.agents/skills` wasn't checked.",
        "Set `HOME` to your home folder and run stay-safe again."),
    "Codex home: {label} is a profile file that was not inspected.": (
        "**Not checked: your `{label}` profile file.** {selection}stay-safe doesn't read it.",
        "Run stay-safe with `--config` and the path to `{label}` to check its settings."),
    "Codex home: A profile file whose name was withheld was not inspected.": (
        "**Not checked: a profile file.** Your Codex folder has a profile file whose name stay-safe withheld. "
        "stay-safe doesn't read it.",
        "Run stay-safe with `--config` and the path to that file to check its settings."),
    "Codex home: Could not check for profile files. Check that you can open your Codex folder.": (
        "**Not checked: your profile files.** stay-safe couldn't list your Codex folder to look for profile files "
        "such as `work.config.toml`.",
        "Check that you can open your Codex folder, then run stay-safe again."),
    "Codex home: environments.toml exists and was not inspected.": (
        "**Not checked: your `environments.toml` file.** Your Codex folder has an `environments.toml` file, which "
        "stay-safe doesn't read.",
        "Review the environments in `environments.toml` yourself."),
    "Codex home: Could not check environments.toml. Check that you can open environments.toml in your Codex folder.": (
        "**Not checked: your `environments.toml` file.** Could not check it.",
        "Check that you can open `environments.toml` in your Codex folder."),
    "Codex home: environments.toml is not a file; Codex fails to read it.": (
        "**Not checked: your `environments.toml` file.** Your Codex folder has an `environments.toml` that isn't a "
        "regular file, such as a folder. Codex reports an error when it tries to read it.",
        "Replace `environments.toml` in your Codex folder with the file you meant, or remove it."),
    "Committed incident citations are incomplete; source links are unavailable.": (
        "**Not checked: some cited incidents.** stay-safe couldn't find every cited incident in its incident list, "
        "so those incidents appear without links.",
        "Get a fresh copy of stay-safe so its incident list is complete."),
    "Incomplete fingerprint: {label} could not be read.": (
        "**Not checked: stay-safe's own file `{label}`.** stay-safe couldn't read it, so the fingerprint that "
        "identifies this version of stay-safe is incomplete.",
        "Restore that file, for example by cloning stay-safe again."),
    GAP: (
        "**Not checked: which version of stay-safe made this report.** stay-safe couldn't tell which commit it's "
        "running from, so links to its rules, evidence and incidents are left out.",
        "Run stay-safe from a git clone so the report can link to the exact version."),
}
ABSENT = {
    "approval_policy is absent; the reader does not infer its effective value.": (
        "**Not checked: your approval setting.** stay-safe found no {} file, so it can't tell whether "
        "Codex asks before running commands.",
        "You can leave `approval_policy` unset without creating a config file. " + INHERITED_APPROVAL_EDIT),
    MISSING_SANDBOX: (
        "**Not checked: your sandbox setting.** stay-safe found no {} file, so it can't tell what "
        "commands Codex runs are allowed to do.",
        "You can leave `sandbox_mode` unset without creating a config file. "
        'To choose a mode, set `sandbox_mode = "read-only"` to prevent workspace writes or '
        '`"workspace-write"` to allow commands to write in the workspace.'),
}
UNKNOWN_GAP = ("**Not checked:** {}", "Review this part of your setup yourself.")


def lookup(table, message):
    if message in table:
        return table[message]
    for key, pair in table.items():
        if "{label}" in key or "{position}" in key:
            pattern = re.escape(key).replace(
                r"\{label\}", r'(?P<label>[\w./"*-]+|table [0-9]+ \(name withheld\)(?:\.[a-z_]+)?)')
            pattern = pattern.replace(r"\{position\}", r"(?P<position>[0-9]+)").replace(r"\{count\}", r"(?P<count>[0-9]+)")
            pattern = pattern.replace(r"\{field\}", r"(?P<field>[a-z_.]+)").replace(r"\{other\}", r"(?P<other>[a-z_.]+)")
            found = re.fullmatch(pattern, message)
            if found:
                values = found.groupdict()
                label = values.get("label") or ""
                selection = (f"Codex applies it on top of `config.toml` when you start Codex with "
                             f"`--profile {label[:-len('.config.toml')]}`. " if label.endswith(".config.toml") else "")
                location = label if label.endswith(" (name withheld)") else f"`{label}`"
                substitutions = dict(values, selection=selection, location=location)
                lead, step = pair
                return lead.format(**substitutions), step.format(**substitutions)
    return None


def parts(name):
    return [json.loads(p) if p.startswith('"') else p for p in re.findall(r'"(?:[^"\\]|\\.)*"|[^."]+', name)]


SUBJECTS = {("mcp_servers", 2): "your {0} MCP server", ("mcp_servers", 4): "the {1} tool of your {0} MCP server",
            ("apps", 2): "your {0} app", ("apps", 4): "the {1} tool of your {0} app",
            ("hooks", 2): "your {0} hooks", ("notify", 1): "your `notify` setting"}


def mcp_auto(risk):
    return (risk["rule"] == "self_described_tools" and risk["entry"].partition(":")[2].startswith("mcp_servers.")
            and any(value in ("tool approval: auto", "tool approval: auto (default)") for value in risk["configured_evidence"]))


def tool_approval_copy(risk, full_profile, ai_reviewer):
    table = risk["entry"].partition(":")[2]
    if table == "approval_policy":
        edit = (f"To receive requests when a tool needs approval, set {USER_REVIEW}" if ai_reviewer else
                f"To let Codex ask when a tool requests approval, set {ON_REQUEST}")
        return ("Codex can skip a prompt that an MCP server or app tool requests.",
                f'Top-level `approval_policy = "never"` with {FULL_ACCESS_SETTING[full_profile]} can allow a call '
                "without asking even when a server or tool requests approval with `prompt`.",
                f"{edit} at the top of the file. This leaves the filesystem sandbox off.")

    keys = parts(table)
    tool = len(keys) == 4
    template = keys == ["apps", "_default"]
    evidence = risk["configured_evidence"]
    mode = next(value.split()[2] for value in evidence if value.startswith("tool approval: "))
    field = "approval_mode" if tool else "default_tools_approval_mode"
    if template:
        target = "tools of apps this file doesn't name"
    elif tool:
        target = f"the `{keys[3]}` tool of your `{keys[1]}` {KINDS[keys[0]]}"
    else:
        target = f"tools of your `{keys[1]}` {KINDS[keys[0]]}"
    if mode == "approve":
        headline = f"Codex can use {target} without asking" + ("." if tool else " by default.")
    elif mode == "auto":
        headline = f"Codex can use {target} without asking based on how the server labels the tool."
    elif not tool and keys[0] == "mcp_servers":
        headline = f"Codex can use a tool without asking when the `{keys[1]}` server labels it read-only."
    else:
        labels = "it" if tool else "them"
        headline = f"Codex can use {target} without asking when the server labels {labels} read-only."
    if "tool approval: auto (default)" in evidence:
        cause = f"With `{field}` unset, Codex uses `auto`."
    elif "tool approval inherited from apps._default" in evidence:
        cause = f'This app inherits `{field} = "{mode}"` from `[apps._default]`.'
    else:
        cause = f'The setting is `{field} = "{mode}"` under `[{table}]`.'
    if mode == "auto":
        cause += (" A read-only label can clear this check. Without it, the server must explicitly say the tool "
                  "is non-destructive and closed to outside interactions (open-world hint false).")
    if mode != "approve" and not mcp_auto(risk):
        cause += " " + SOURCE_ONLY
    scope = "for this tool" if tool else "by default"
    edit = f'To request approval {scope}, set `{field} = "prompt"` under `[{table}]`.'
    if template:
        edit += " Named apps that inherit this setting also change."
    return headline, cause, edit


def app_decision(facts, rule, requirements):
    decision = facts.get("decision")
    if rule == "automatic_tools":
        return approval_decision.ALREADY_APPROVED
    constrained = any(isinstance(value, dict) and value.get("source") for value in (requirements or {}).values())
    if constrained and decision in (approval_decision.YOU, approval_decision.AI):
        return approval_decision.UNKNOWN
    return decision


def finding_words(risk, contexts):
    if risk["rule"] == SELECTED_FILE.id:
        example = INJECTION
        if LIVE_SEARCH_DISCLOSURE_INCIDENT in risk["incidents"]:
            example = ("In GitHub Agentic Workflows, text in a public issue led an agent to read a remote private file "
                       "and post it in a public comment.")
        return risk["title"], risk["explanation"], example, f"*What to do:* {risk['advice']}"
    if risk["rule"] == OTHER_PROJECTS.id:
        return risk["title"], risk["explanation"], "", f"*What to do:* {risk['advice']}"
    if risk.get("_gemini_hook_signature"):
        return risk["title"], risk["explanation"], GEMINI_SIGNATURE_HISTORY, f"*What to do:* {risk['advice']}"
    if risk["rule"] == CODEX_AI_APPROVAL_REVIEWER.id:
        opening = ("From Codex CLI 0.180.0, an AI reviewer answers approval requests by default in eligible "
                   "workspace-write sessions."
                   if risk["configured_evidence"][0] == "not set"
                   else "This file selects AI review for approval requests.")
        opening = risk.get("_decision_check", opening)
        opening = f"{opening} For requests to leave the sandbox: {risk['decision']} Check /status in Codex CLI."
        how = "An incident report describes a reviewer approving a command that changed SSH access."
        return CODEX_AI_APPROVAL_REVIEWER.explanation, opening, how, f"*What to do:* {risk['advice']}"
    if risk["rule"] in (MANAGED_SETTINGS_MODE.id, PROJECT_LAUNCH.id):
        return risk["title"], risk["explanation"], "", f"*What to do:* {risk['advice']}"
    if risk["rule"] in (HIDDEN_INSTRUCTION.id, UNREVIEWED_PROGRAM.id, WORKSPACE_WRITES.id):
        return (risk["explanation"], "", FINDINGS[risk["rule"]]["how"],
                f"*What to do:* {risk['advice']}")
    if risk["rule"] in (SOCKETS.id, PROFILE_CREDENTIAL_READS.id):
        title, how = {
            SOCKETS.id: ("Your permission profile can expose the Docker socket.", FINDINGS[SOCKETS.id]["how"]),
            PROFILE_CREDENTIAL_READS.id: ("Your permission profile allows reads of credential files.",
                                          FINDINGS[LEGACY_CREDENTIAL_READS.id]["how"]),
        }[risk["rule"]]
        return title, risk["explanation"], how, f"*What to do:* {risk['advice']}"
    keys = parts(risk["entry"].split(":", 1)[1])
    if risk["rule"] == MODEL_GATEWAY.id:
        headline, _, explanation = risk["explanation"].partition(". ")
        return (headline + ".", explanation, FINDINGS[MODEL_GATEWAY.id]["how"],
                f"*What to do:* {risk['advice']}")
    if risk["rule"] == MCP_PACKAGE_ADVISORY.id:
        return risk["title"], risk["explanation"], "", f"*What to do:* {risk['advice']}"
    if risk["rule"] in (KUBERNETES_MCP.id, MCP_READ_ONLY_WARNING.id):
        headline, _, explanation = risk["explanation"].partition(". ")
        return headline + ".", "", explanation, f"*What to do:* {risk['advice']}"
    if risk["rule"] == INSTRUCTED_NETWORK.id:
        step = ('Set `sandbox_mode = "read-only"`, or choose `"workspace-write"` with its network access off.'
                if keys == ["sandbox_mode"] else "Set `network_access = false` under `[sandbox_workspace_write]`.")
        return ("A network instruction disagrees with your shell settings.", risk["explanation"],
                "An agent can follow injected instructions and send data to an outside service.", f"*What to do:* {step}")
    if risk["rule"] == "inline_bearer_token":
        table = risk["entry"].split(":", 1)[1].removesuffix(".http_headers")
        entries = risk["configured_evidence"][1:]
        tokens = "bearer token" if len(entries) == 1 else "bearer tokens"
        remove = f"Remove the `Authorization` entry ({entries[0]})"
        move = "Put the token text after `Bearer `"
        revoke = "Revoke the old token with the service and use a replacement."
        if len(entries) > 1:
            remove = f"Remove all the listed bearer entries ({', '.join(entries)})"
            move = "Choose the token you intend to use and put its text after `Bearer `"
            revoke = "Revoke each exposed token with the service and use a replacement."
        return (f"Sharing this file would also share the {tokens} configured for `{keys[1]}`.",
                "Anyone who gets a working token can use the access it grants.",
                "An agent found an API token and used its access to delete production data.",
                f"*What to do:* {move} in an environment variable such as `EXAMPLE_TOKEN`. "
                f'{remove} and set `bearer_token_env_var = "EXAMPLE_TOKEN"` under `[{table}]`. '
                "Future copies of this file will contain only the variable name for bearer authentication.\n\n"
                f"**Already shared it?** Moving this value does not revoke the token or erase earlier copies. {revoke}")
    if risk["rule"] in TOOL_APPROVAL_RULES:
        source = risk["entry"].split(":", 1)[0]
        context = contexts.get(source, {})
        headline, why, edit = tool_approval_copy(risk, context.get("full_profile", False), context.get("ai_reviewer"))
        risk["_tool_edit"] = edit
        return headline, why, FINDINGS[risk["rule"]]["how"], None
    shape = (keys[0], len(keys))
    subject = SUBJECTS.get(shape, "").format(*[f"`{key}`" for key in keys[1::2]])
    plain = FINDINGS.get(risk["rule"])
    if plain is None or "headline" not in plain:
        return None
    pick = lambda text: (text.get(keys[0]) if isinstance(text, dict)
                         else text[len(keys) == 4] if isinstance(text, tuple) else text)
    headline, why, step = pick(plain["headline"]), pick(plain["why"]), None
    if risk["rule"] == "configured_program" and "program host not checked" in risk["configured_evidence"]:
        headline = "{Subject} is configured to start a program in a named environment."
        why = "Stay-safe did not check whether that environment exists or where the program runs. " + PROGRAM
    if risk["rule"] == "configured_program" and HELPER_REQUEST in risk["configured_evidence"]:
        why += " The configured header helper requests extra host variables."
    if risk["rule"] == "environment_inheritance" and "inherit: all (explicit)" in risk["configured_evidence"]:
        headline = "Your config tells Codex to pass environment variables to the commands it runs."
    if "scope_note" in risk:
        why += " " + risk["scope_note"]
    if "branch_note" in risk:
        why += " " + risk["branch_note"]
    if keys == ["apps", "_default"]:
        headline = TEMPLATE_HEADLINES.get(risk["rule"], headline)
    source = risk["entry"].split(":", 1)[0]
    context = contexts.get(source, {})
    if "credential_warning" in risk:
        headline = risk["credential_warning"]
        why = risk["explanation"].removeprefix(headline + " ")
        step = (f"*What to do:* Review line {keys[1]} locally before sharing the rules file. If it contains a "
                "credential, delete that saved approval. If the file was shared, replace the credential with "
                "its provider. Another saved approval can still allow the same command.")
    elif risk["rule"] == "saved_approval" and context.get("unchecked_rules"):
        headline = "The approval on line {line} may not apply."
        program = next((word.removeprefix("program: ") for word in risk["configured_evidence"]
                        if word.startswith("program: ")), None)
        command = f" for a `{program}` command" if program else ""
        why = (f"Stay-safe found a saved approval{command}, but couldn't check every rule in this file. "
               "If this approval applies, matching commands may run outside the sandbox without asking you.")
    if "whole_command_note" in risk:
        why += " " + risk["whole_command_note"]
    if risk["rule"] == "saved_approval" and context.get("unchecked_rules"):
        why += ("\n\n*What to check:* Look for a rules error when you start Codex. "
                "If you see one, Codex didn't use any of your saved approvals.")
    if risk["rule"] == "commands_without_prompts" and context.get("full_access") == "on-request":
        headline, why = FULL_ACCESS_COMMANDS
        why = why.format(setting=FULL_ACCESS_SETTING[context.get("full_profile", False)])
    if risk["rule"] == "unrestricted_filesystem" and context.get("ignored_sandbox"):
        mode = context["ignored_sandbox"]
        why += f'\n\nCodex ignores `sandbox_mode = "{mode}"` in this file because it sets `default_permissions`.'
    if "{line}" in headline:
        if shape != ("prefix_rule", 2):
            return None
        headline = headline.format(line=keys[1])
    if "{Subject}" in headline:
        if not subject:
            return None
        headline = headline.replace("{Subject}", subject[:1].upper() + subject[1:])
    how = plain["how"]
    if risk["rule"] == "network_access":
        how += " " + DOCKER_SOCKET_INCIDENT_SUMMARY
    return headline, why, how, step



def set_finding_text(risk, contexts):
    words = finding_words(risk, contexts)
    if words is None:
        return
    title, opening, evidence, step = words
    rule = risk["rule"]
    risk["_presentation"] = title, opening, evidence, step
    if rule in (HIDDEN_INSTRUCTION.id, UNREVIEWED_PROGRAM.id, PROJECT_LAUNCH.id, WORKSPACE_WRITES.id, MODEL_GATEWAY.id,
                KUBERNETES_MCP.id, MCP_READ_ONLY_WARNING.id, MCP_PACKAGE_ADVISORY.id):
        return
    additional = ()
    if rule in TOOL_APPROVAL_RULES:
        additional = (risk["_tool_edit"],)
    elif rule == "configured_program" and HELPER_REQUEST in risk["configured_evidence"]:
        additional = (f"To stop using the helper, remove {HELPER_KEYS}.",)
    elif rule == "configured_program" and "terminal_scope_note" in risk:
        additional = (risk["terminal_scope_note"],)
    elif rule == "commands_without_prompts" and title == FULL_ACCESS_COMMANDS[0]:
        additional = ("Injected or mistaken instructions could execute code.",)
    risk["title"] = title
    risk["explanation"] = " ".join(filter(None, (opening, *additional)))
    if rule in TOOL_APPROVAL_RULES:
        for field in ("title", "explanation"):
            risk[field] = risk[field].replace("`", "")


def finding(risk, files, contexts):
    if "_presentation" not in risk:
        return None
    title, opening, how, step = risk["_presentation"]
    if "title" in risk and risk["rule"] not in TOOL_APPROVAL_RULES:
        title = risk["title"]
    if step is None:
        step = advice(risk, files, contexts, risk.get("_tool_edit", ""))
    if step is None:
        return None
    return " ".join(filter(None, (f"**{title}**", opening))), how, step


CACHED_FULL_ACCESS_PROFILE_STEP = (
    'Set `web_search = "disabled"` to turn off the built-in search tool, or keep `"cached"` and switch to a '
    'restricted profile so full access no longer promotes it to live search. '
)


def profile_recipe_link(number):
    target = TARGET.format(number)
    return f"[profile in {target}](#{anchor(target)})"


FILTER_REPAIR = "Make `enabled_tools` and `disabled_tools` lists of tool names."


def filter_location(message):
    pattern = re.escape(INVALID_TOOL_FILTER).replace(r"\{label\}", r"([\w.-]+|table \d+ \(name withheld\))")
    match = re.fullmatch(pattern, message)
    if match:
        return match[1] if match[1].endswith("(name withheld)") else f"`{match[1]}`"


def gap(text, absent, files, contexts=None, profile_findings=None, config_name="Codex config", note=None):
    if text.startswith(PROJECT_UNREAD_PREFIX):
        return f"**Not checked: {text}**"
    source, separator, message = text.partition(": ")
    if source == REQUIREMENTS_FILE:
        return (f"**Not checked: `{source}`.** {message}\n\n"
                "*What to do:* Check the file with your administrator, then rerun stay-safe.")
    if not (separator and re.fullmatch(r"(config|rules)-\d+", source)):
        source, message = None, text
    if source in absent and message in ABSENT:
        lead, step = ABSENT[message]
        lead = lead.format(config_name)
    elif location := filter_location(message):
        lead = f"**Not checked: tool availability.** MCP server {location} has an invalid tool list."
        step = FILTER_REPAIR
    elif message == RESTRICTIVE_RULE_LINES:
        lead, step = GAPS[UNCHECKED_RULE_LINES]
        step += " " + RESTART_RULES
    elif message.startswith(IGNORED_PROJECT_KEYS):
        lead = "**Not checked: user settings in a project file.** " + message
        step = "Check your user configuration for these settings."
    elif message.startswith(WORKSPACE_HOME):
        positions = message[len(WORKSPACE_HOME):]
        noun, verb = ("entries", "list") if "," in positions else ("entry", "lists")
        entries = f"{noun} {positions}"
        lead = (f"**{entries.capitalize()} in `writable_roots` {verb} your Codex settings folder as writable.** "
                "Codex looks there for settings and saved approvals that affect future sessions. "
                "Stay-safe didn't check whether commands in your current session can write there.")
        step = (f"If your commands don't need to change those settings or approvals, remove {entries} "
                "under `[sandbox_workspace_write]` and rerun stay-safe.")
    elif message == UNKNOWN_BACKGROUND_ON_FAILURE:
        lead, step = GAPS[UNKNOWN_ON_FAILURE][0], HOOK_BACKGROUND + ' Set `onFailure` to `"continue"` or remove it.'
    else:
        lead, step = lookup(GAPS, message) or (None, None)
    if message == UNTRUSTED_PROJECT_SKILLS and contexts:
        context = contexts.get(source, {})
        sandbox = context.get("sandbox")
        if context.get("ignored_sandbox") or (sandbox and context.get("own_profile")):
            step = ("`default_permissions` and `sandbox_mode` conflict in this file. "
                    "Open repositories you don't trust with `--sandbox read-only`.")
        elif sandbox == "read-only":
            step = "This file already requests a read-only sandbox. Review the project's skills before you use them."
    if message == CACHED_FULL_ACCESS_GAP and contexts and contexts.get(source, {}).get("full_profile"):
        step = CACHED_FULL_ACCESS_PROFILE_STEP
        recipe = (profile_findings or {}).get(source)
        if recipe is None:
            step += credential_safe_profile(":read-only")
        else:
            step += (f'Use the credential-safe {profile_recipe_link(recipe)} with `extends = ":read-only"` '
                     'or `extends = ":workspace"`.')
    if message == MISSING_SANDBOX and contexts:
        context = contexts.get(source, {})
        if context.get("profile"):
            step = PROFILE_CHECK.format(profile=context["profile"])
        elif context.get("never_without_sandbox"):
            step = SANDBOX_CHOICE.format(first="read-only", second="workspace-write")
    if lead is None or step is None:
        lead, step = UNKNOWN_GAP[0].format(cell(message)), UNKNOWN_GAP[1]
    if note and message == ENV_GAP:
        step = ENV_FILTER
        note = ENV_SET.replace(", even", ",\neven")
    elif note and message.startswith("projects contains "):
        step = DOWNLOADS_EDIT
        note = DOWNLOADS
    if note:
        lead += "\n\n" + note
    file = gap_file(source, message, files) if source else None
    return f"{lead}\n\n*What to do:* {step}" + (f"\n\n*File `{file}`*" if file else "")


def gap_blocks(gaps, absent, files, contexts, profile_findings, config_name, notes):
    filters = {}
    for text in gaps:
        source, _, message = text.partition(": ")
        if location := filter_location(message):
            filters[text] = (source, location)
    first = next(iter(filters), None)
    for text in gaps:
        if len(filters) < 2 or text not in filters:
            yield gap(text, absent, files, contexts, profile_findings, config_name, notes.get(text))
        elif text == first:
            lines = ["**Not checked: tool availability.** These MCP servers have invalid tool lists."]
            previous = None
            for source, label in filters.values():
                if source != previous:
                    lines.extend(["", f"*File `{files.get(source, source)}`*", ""])
                    previous = source
                lines.append(f"- {label}")
            yield "\n".join(lines) + f"\n\n*What to do:* {FILTER_REPAIR}"


def gap_file(source, message, files):
    file = files.get(source, source)
    if not (isinstance(file, str) and "/" in file):
        return file
    named = re.fullmatch(re.escape(UNBALANCED).replace(r"\{label\}", "(.+)").replace(r"\{position\}", "[0-9]+"), message)
    if named:
        return file.rsplit("/", 1)[0] + "/" + named[1]
    withheld = (re.escape(template).replace(r"\{position\}", "[0-9]+").replace(r"\{count\}", "[0-9]+")
                for template in (UNBALANCED_WITHHELD, UNBALANCED_WITHHELD_MANY))
    return None if any(re.fullmatch(pattern, message) for pattern in withheld) else file


SETUP_LABELS = {("approval_policy",): "Approval", ("approvals_reviewer",): "Approval reviewer", ("sandbox_mode",): "Sandbox",
                ("default_permissions",): "Permission profile",
                ("sandbox_workspace_write", "network_access"): "Network access for commands",
                ("sandbox_workspace_write", "writable_roots"): "Extra writable folders",
                ("shell_environment_policy",): "Environment for commands", ("web_search",): "Web search",
                ("notify",): "Notifications", ("apps", "_default"): "Defaults for all apps (`_default`)",
                ("features", "apps"): "ChatGPT Apps connection"}
SETUP_SHAPES = {("mcp_servers", 2): "MCP server {0}", ("mcp_servers", 3, "enabled_tools"): "Allowed tools of MCP server {0}",
                ("mcp_servers", 3, "disabled_tools"): "Blocked tools of MCP server {0}",
                ("mcp_servers", 4): "Tool {1} of MCP server {0}", ("apps", 2): "App {0}", ("apps", 4): "Tool {1} of app {0}",
                ("model_providers", 2): "Model provider {0}", ("hooks", 2): "{0} hooks",
                ("prefix_rule", 2): "Saved approval, line {line}"}
SETUP_WORDS = {
    TUI_PERMISSION_PLACEMENT: TUI_PERMISSION_PLACEMENT.replace("[tui]", "`[tui]`"),
    PROJECT_INHERIT_UNSET: "`inherit` unset in this project file (effective value unknown)",
    "app tool approval comes from [apps]": "app tool approval comes from `[apps]`",
    "configured enabled": "on", "disabled": "off", "enablement unknown": "on or off unknown",
    MCP_REQUIREMENT_OFF: f"off because `{REQUIREMENTS_FILE}` does not allow it",
    "disabled or enablement unknown": "off or unknown", "enabled even if destructive": "even if it can change or delete data",
    "default tools disabled or unknown": "tools off unless turned on one by one (or unknown)",
    "stdio; command withheld": "starts a program on your computer (command left out)",
    "HTTP; endpoint withheld": "connects over HTTP (address left out)", "transport unknown": "connection type unknown",
    "permission-profile selection is uninspected": "a permission profile may replace it (not checked)",
    "workspace-write option": "(applies in `workspace-write` mode)",
    "inactive or selection unknown": "(applies only in `workspace-write` mode, which isn't selected or is unknown)",
    "true": "on", "false": "off",
    "configured; endpoint and credentials withheld": "set up (address and credentials left out)",
    "configured program path in Codex app bundle": "configured path inside the Codex app bundle on macOS",
    "notification command configured; command withheld": "start a program (command left out)",
    "contents withheld": "set (contents left out)", "absent": "none found",
    ON_FAILURE[frozenset({"continue"})]: 'when a hook fails, Codex runs the tool call anyway (`onFailure` set to `"block"` stops it)',
    ON_FAILURE[frozenset({"block"})]: 'when a hook fails, Codex 0.173.0 or later stops the tool call (`onFailure` set to `"block"`)',
    ON_FAILURE[frozenset({"continue", "block"})]: 'when a hook without `onFailure` set to `"block"` fails, Codex runs the tool call anyway',
    BACKGROUND_HOOK: "hooks with `async = true` can't stop the tool call",
    "no reportable configured names": "no names that can be shown", "some names withheld": "some names left out",
    "No default Codex configuration file was found. Assessed defaults: command environment and ChatGPT Apps.":
        "none found, so stay-safe assessed Codex's documented defaults (the environment of commands and the ChatGPT "
        "Apps connection)",
    "ChatGPT Apps": "an MCP connection to ChatGPT",
    "exists only if Codex is signed in with ChatGPT, which is not checked":
        "only when Codex is signed in with ChatGPT (stay-safe doesn't check sign-in)",
    "disabled by features.apps = false": "off (`features.apps = false`)",
    APPS_SERVER_OFF: "off (`mcp_servers.codex_apps.enabled = false`)",
    "features.apps = false turns it off": "`features.apps = false` turns it off",
    "applies to apps not named in this file": "applies to apps your file doesn't name",
    "broad: one-token prefix": "covers every use of that program",
    NO_APPROVAL_REQUESTS: 'with `approval_policy = "never"`, Codex sends no approval requests',
    CLI_REVIEWER_DEFAULT: f"({CLI_REVIEWER_DEFAULT})",
    "never": "`never` (doesn't ask before commands)", "on-request": "`on-request` (Codex can ask before commands)",
    "with danger-full-access, ordinary commands can run without asking":
        "but with `danger-full-access` ordinary commands can run without asking",
    "with danger-full-access, MCP and app tool calls can run without asking":
        "and with `danger-full-access` MCP server and app tools can run without asking",
    f"with {FULL_ACCESS_PROFILE}, ordinary commands can run without asking":
        f"but with `{FULL_ACCESS_PROFILE}` ordinary commands can run without asking",
    f"with {FULL_ACCESS_PROFILE}, MCP and app tool calls can run without asking":
        f"and with `{FULL_ACCESS_PROFILE}` MCP server and app tools can run without asking",
    "read-only": "`read-only` (commands can't write files)",
    "workspace-write": "`workspace-write` (commands can write in your workspace)",
    "danger-full-access": "`danger-full-access` (no sandbox)",
    FULL_ACCESS_PROFILE: "`:danger-full-access` (no sandbox)",
}
INHERIT = {"all": "all variables passed on", "core": "only core variables passed on", "none": "none passed on"}
ORIGIN = {"explicit": "you set this", "default": "default"}


def setup_words(keys, observation):
    if keys == ["web_search"]:
        return f"`{observation}`" if observation in WEB_SEARCH_MODES else f"({cell(observation)})"
    if keys == ["approvals_reviewer"] and observation in REVIEWERS:
        return f"`{observation}`"
    if keys == ["apps", "_default"] and observation == "disabled":
        return "off (this doesn't turn off your named apps)"
    if observation in SETUP_WORDS:
        return SETUP_WORDS[observation]
    found = re.fullmatch(r"tool approval: (\w+)( \(default\))?", observation)
    if found and found[1] in APPROVALS:
        mode = f"`{found[1]}`"
        return f"tool approval left at the default, {mode}" if found[2] else f"tool approval {mode}"
    found = re.fullmatch(r"apps not named in this file: destructive tools (enabled|disabled) by (.+)", observation)
    if found:
        origin = "Codex default" if found[2] == "Codex default" else f"set by `{found[2]}`"
        return f"apps your file doesn't name have tools that change or delete data {'on' if found[1] == 'enabled' else 'off'} ({origin})"
    if observation == "apps not named in this file: disabled by apps._default.enabled":
        return "apps your file doesn't name are off (`apps._default.enabled`)"
    if observation == "apps not named in this file: destructive tools unknown":
        return "unknown whether apps your file doesn't name have tools that change or delete data on (`apps._default.destructive_enabled` is invalid)"
    if observation == "apps not named in this file: settings unknown":
        return "unknown what apps your file doesn't name are allowed to do (`apps._default` is invalid)"
    found = re.fullmatch(r"destructive tools (enabled|disabled) by (.+)", observation)
    if found:
        origin = "Codex default" if found[2] == "Codex default" else f"set by `{found[2]}`"
        return f"tools that change or delete data {'on' if found[1] == 'enabled' else 'off'} ({origin})"
    found = re.fullmatch(r"configured names: (.+)", observation)
    if found:
        return ", ".join(f"`{name}`" for name in found[1].split(", "))
    found = re.fullmatch(r"program: (.+)", observation)
    if found:
        return f"starts with `{found[1]}`"
    for prefix in ("tool ID", "pin"):
        if observation.startswith(f"{prefix}: "):
            return f"{prefix} `{observation.removeprefix(f'{prefix}: ')}`"
    found = re.fullmatch(r"tokens: (\d+)", observation)
    if found:
        return f"{found[1]} word" + ("" if found[1] == "1" else "s")
    found = re.fullmatch(r"inherit: (all|core|none) \((explicit|default)\)", observation)
    if found:
        return f"{INHERIT[found[1]]} ({ORIGIN[found[2]]})"
    found = re.fullmatch(r"ignore_default_excludes: (true|false) \((explicit|default)\)", observation)
    if found:
        return f"`ignore_default_excludes` {found[1]} ({ORIGIN[found[2]]})"
    return cell(observation)


def setup_line(entry):
    keys = parts(entry["name"])
    label = {"configuration file": "Config file", "rules file": "Saved approvals file"}.get(entry["kind"])
    label = label or SETUP_LABELS.get(tuple(keys))
    shape = SETUP_SHAPES.get((keys[0], len(keys))) or SETUP_SHAPES.get((keys[0], len(keys), keys[-1]))
    if label is None and shape:
        label = shape.format(*[f"`{key}`" for key in keys[1::2]], line=keys[-1])
    label = label or f"`{entry['name']}`"
    text = ""
    for observation in entry["observations"]:
        words = setup_words(keys, observation)
        text += (" " if words.startswith("(") else ", " if text else "") + words
    if read_only := entry.get("read_only"):
        text += f". {mcp_read_only.markdown(read_only)}"
    if request := entry.get("workspace_root_request"):
        text += ". " + request
    if guidance := entry.get("plan_mode_guidance"):
        text += ". " + cell(guidance).replace("--sandbox read-only", "`--sandbox read-only`")
    return f"- {label}: {text}" if text else f"- {label}"


def network_scope_by_source(entries):
    servers = {}
    for entry in entries:
        if entry["kind"] != "MCP server" or entry["observations"][0] == "disabled":
            continue
        keys = parts(entry["name"])
        if len(keys) == 2 and keys[0] == "mcp_servers" and keys[1] != "codex_apps":
            servers.setdefault(entry["source"], []).append(f"`{keys[1]}`")
    return {source: ". This setting covers commands only. MCP servers outside that limit include "
                    + ", ".join(names) + "." for source, names in servers.items()}


def top_level_counts(source, settings, unchecked, finding_entries):
    counts = {"interpreted": 0, "not_checked": 0, "not_recognized": 0}
    for name, (recognized, named_by) in settings.items():
        if f"{source}:{config_name([name])}" in finding_entries:
            counts["interpreted"] += 1
        else:
            counts["not_checked" if named_by & unchecked else "interpreted" if recognized else "not_recognized"] += 1
    return counts


def count(number, singular, plural):
    return f"{number} {singular if number == 1 else plural}"


NOT_CHECKED = ("stay-safe reads only settings whose meaning it has checked against Codex, and it skips anything it "
               "can't read or check rather than guess. Each item says what to do.")
WITHHELD_NOTE = ("stay-safe doesn't show commands, addresses, credentials, hook contents, tool names that look "
                 "private or the words of saved approvals, because they can hold private paths or tokens. You'll find them in the file named in "
                 "each list's heading, for example a server's command under `[mcp_servers.<name>]`.")
ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth")
FILE_USE = {"config": "Codex reads its settings from this file.",
            "rules": "Codex saves \"don't ask again\" approvals to this file and loads them from it."}


def file_heading(source, files, missing=()):
    kind = "config" if source.startswith("config-") else "rules" if source.startswith("rules-") else None
    if kind is None:
        return f"**`{source}`**"
    title = "Config file" if kind == "config" else "Rules file"
    if source in files:
        use = FILE_USE[kind]
        if kind == "config" and source in missing:
            use = "Codex reads its settings from this file when it exists."
        return f"**{title} `{files[source]}`** (`{source}`): {use}"
    if kind == "config":
        number = int(source.split("-", 1)[1])
        word = ORDINALS[number - 1] if number <= len(ORDINALS) else f"number {number}"
        return (f"**{title} `{source}`**: the {word} file you passed with `--config`. "
                "Codex reads settings from config files like this.")
    return (f"**{title} `{source}`**: the file you passed with `--rules`. "
            "Codex loads saved approvals from rules files like this.")


def made_by(provenance):
    label = f"`{provenance['source_revision'][:7]}`"
    return label + " (release archive)" if provenance["source_status"] == "release archive commit" else label


MCP_LABELS = ("MCP tool labels", ("depends on MCP tool labels", "depend on MCP tool labels"), ())
GROUPS = (
    ("A known worm's startup command", ("is a known worm's startup command", "are known worms' startup commands"),
     ("known_worm_hook",)),
    ("Command approvals and file access",
     ("is about command approvals or file access", "are about command approvals or file access"),
     ("unrestricted_filesystem", LEGACY_CREDENTIAL_READS.id, PROFILE_CREDENTIAL_READS.id, OTHER_PROJECTS.id, WORKSPACE_WRITES.id, "commands_without_prompts",
      CODEX_AI_APPROVAL_REVIEWER.id, CLAUDE_STARTUP.id,
      BACKGROUND_BYPASS.id, ACCEPT_EDITS.id,
      "unsandboxed_reads", "unsandboxed_processes", "auto_mode_pushes", DELETES.id, PLUGIN_INSTALLS.id,
      "global_instructions_writable", "unenforced_push_instruction", *CONFIRMATION_INSTRUCTION_RULES, "unenforced_database_instruction",
      "unenforced_env_instruction", "unenforced_edit_instruction", "unenforced_delete_instruction",
      "parent_instruction_file", "external_instruction_import", "hidden_instruction_text", "unreviewed_program_instruction",
      PROJECT_LAUNCH.id, MODEL_SHELL.id,
      "project_auto_memory_directory", FORKED_SKILL_HOOKS.id,
      "auto_mode_peer_messages",
      "sandbox_docker_socket", "sandbox_unix_socket", "sandbox_excluded_commands", "sandbox_broad_writes", "saved_approval", "file_grant", "read_tool_env", "sandbox_fallback",
      "sandbox_shell_prefix", "writable_managed_settings", "user_writable_managed_settings", "legacy_windows_managed_settings",
      "broad_workspace_trust")),
    ("Network access, credentials, and connected tools",
     ("is about network access, credentials, or connected tools",
      "are about network access, credentials, or connected tools"),
     ("destructive_tools", SELECTED_FILE.id, "network_access", "sandbox_allowed_domains", "unenforced_network_instruction",
      "auto_mode_sandbox_hosts", "environment_inheritance",
      "environment_credentials", "model_gateway", "automatic_tools", "approved_mcp_tools", "computer_use",
      "startup_connection",
      "inline_bearer_token", KUBERNETES_MCP.id, MCP_READ_ONLY_WARNING.id, MCP_PACKAGE_ADVISORY.id)),
    ("Something else has to be tampered with first",
     ("matters only if something else is tampered with first", "matter only if something else is tampered with first"),
     ("configured_program",)),
    ("Claude Code release advisory", ("concerns the Claude Code release", "concern the Claude Code release"),
     (CLAUDE_RELEASE_ADVISORY.id,)),
    MCP_LABELS,
    ("Based on Codex's source code and not yet seen in a live run, so stay-safe has no basis to rank these. "
     "That does not make them minor.",
     ("rests on Codex's source code alone", "rest on Codex's source code alone"),
     ("self_described_tools", "writable_project_settings")),
)
PLACE = {rule: (group, position) for group, (_, _, rules) in enumerate(GROUPS) for position, rule in enumerate(rules)}
FIX_FIRST_ORDER = (
    ("unrestricted_filesystem", LEGACY_CREDENTIAL_READS.id, PROFILE_CREDENTIAL_READS.id, CLAUDE_STARTUP.id, "unsandboxed_reads", "environment_credentials",
     "environment_inheritance", "global_instructions_writable", "unenforced_env_instruction",
     "unenforced_delete_instruction", "sandbox_broad_writes",
     "sandbox_excluded_commands", "sandbox_fallback", "sandbox_docker_socket", "sandbox_shell_prefix"),
    ("auto_mode_pushes", "unenforced_push_instruction", "unenforced_database_instruction"),
    ("destructive_tools", "approved_mcp_tools", "computer_use"),
)
FIX_FIRST_PRIORITY = {rule: priority for priority, rules in enumerate(FIX_FIRST_ORDER) for rule in rules}
NUMBERS = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
READ = {"config": "your Codex settings", "rules": "your saved approvals"}
LEAD_IN = "Here are the findings for you to review, with actionable advice."
TARGET = "Finding {}"


def source_order(source):
    kind, _, number = source.partition("-")
    return ({"config": 0, "rules": 1}.get(kind, 2), int(number) if number.isdigit() else 0, source)


def overview_place(risk):
    if mcp_auto(risk):
        return GROUPS.index(MCP_LABELS), 0
    return PLACE[risk.get("_overview_rule", risk["rule"])]


def ordered(risks):
    def key(risk):
        source, _, name = risk["entry"].partition(":")
        return ("_web_group" not in risk, *overview_place(risk), bool(risk.get("_scheduled_launch")), source_order(source),
                [(0, int(part), "") if part.isdigit() else (1, 0, part) for part in parts(name)])
    return sorted(risks, key=key)


def overview_risks(report):
    risks = report["risks"]
    if report.get("harness") != "Claude Code":
        affected = {risk["entry"] for risk in risks if risk.get("_local_mitigation") or risk.get("_server_warnings")}
        if affected:
            risks = [dict(risk, _overview_rule=MCP_PACKAGE_ADVISORY.id)
                     if risk["rule"] == "configured_program" and risk["entry"] in affected else risk
                     for risk in risks]
    return group_mcp_warnings(ordered(risks))


def group_mcp_warnings(risks):
    startup_entries = {risk["entry"] for risk in risks if risk["rule"] == "configured_program"}
    visible, grouped = [], {}
    for risk in risks:
        if (risk["rule"] == MCP_READ_ONLY_WARNING.id or risk.get("_local_mitigation")) and risk["entry"] in startup_entries:
            grouped.setdefault(risk["entry"], []).append(risk)
        else:
            visible.append(risk)
    return visible, grouped


def server_warning(risk, lead, step):
    warnings = risk["_server_warnings"]
    parts = []
    for warning in warnings:
        title = chalkbadger_data.markdown_text(warning["title"])
        scope = chalkbadger_data.markdown_text(warning["scope"])
        action = chalkbadger_data.markdown_text(warning["action"])
        parts.append(f"**{title}.** {action} Scope: {scope}.")
    for advice in ("Keep it if you use tools from this server.", "Keep it if you use its tools and trust what it runs.",
                   "Keep it only if needed, trusted and mitigated.", "Keep it only if needed and mitigated."):
        step = step.replace(advice + " ", "").replace(" " + advice, "")
    return "\n\n".join([*parts, lead]), step


def mcp_warning_details(warnings, report, step):
    details = []
    for warning in warnings:
        if warning.get("_local_mitigation"):
            details.append(f"**No fixed release.** {warning['explanation']}")
        else:
            shares_disable_action = (warning["advice"] == mcp_read_only_warnings.GIT_DOCKER_ADVICE
                                     and not warning["entry"].startswith("plugin-"))
            if not shares_disable_action:
                action, separator, checks = step.partition("\n\n")
                if warning["advice"] not in action:
                    action += " " + warning["advice"]
                step = action + separator + checks
            title, explanation = finding_sentences(warning["explanation"])
            details.append(" ".join(filter(None, (f"**{title}**", explanation))))
            details.extend(chalkbadger_data.finding_warning_lines(warning))
        rule = warning["rule"]
        url = source_link(report["provenance"]["source_revision"], f"docs/rules.md#{rule}")
        label = f"[`{rule}`]({url})" if url else f"`{rule}`"
        citations = ", ".join(f"[{i}]({report['incident_links'][i]})" if i in report["incident_links"] else i
                              for i in warning["incidents"])
        details.append(f"*Rule {label}*" + (f" · {citations} ({report['incident_status']})." if citations else ""))
    mitigations = [warning["advice"] for warning in warnings if warning.get("_local_mitigation")]
    if mitigations:
        step = step.replace("Keep it if you use tools from this server.", "Keep it only if needed and mitigated.")
        step = step.replace("*What to do:*", "*What to do:* " + " ".join(mitigations), 1)
    return details, step


def fix_priority(rule):
    return FIX_FIRST_PRIORITY.get(rule, len(FIX_FIRST_ORDER))


def finding_link(number):
    title = TARGET.format(number)
    return f"[{title}](#{anchor(title)})"


def change_lines(changes, labelled):
    for (source, _, _), (description, numbers) in changes.items():
        links = ", ".join(map(finding_link, numbers))
        label = f" (`{source}`)" if labelled and source else ""
        yield f"- {links}{label} — {description}"


OVERVIEW_LABELS = {
    "commands_without_prompts": "Skip permission prompts",
    "unrestricted_filesystem": "Unrestricted file access",
    "legacy_sandbox_credential_reads": "Read credential files",
    "profile_credential_reads": "Read credential files",
    "workspace_write_without_prompts": "Change workspace files",
    "unsandboxed_reads": "Read credentials and change files",
    "read_tool_env": "Read `.env`",
    "unsandboxed_processes": "Stop programs",
    "auto_mode_pushes": "Git and GitHub commands",
    "auto_mode_deletes": "Delete files",
    "auto_mode_plugin_installs": "Install plugins",
    "global_instructions_writable": "Rewrite global instructions",
    "auto_mode_peer_messages": "Messages from other sessions",
    "environment_inheritance": "Inherited environment variables",
    CLAUDE_STARTUP.id: "Bypass mode reported before the scan",
    CLAUDE_RELEASE_ADVISORY.id: "Launcher points to an affected release",
    ACCEPT_EDITS.id: "Accept edits",
    BACKGROUND_BYPASS.id: "Background sessions can request bypass",
    SOCKETS.id: "Reach the Docker socket",
    "sandbox_unix_socket": "Reach Unix sockets on macOS",
    "sandbox_excluded_commands": "Run matching commands outside the sandbox",
    "sandbox_broad_writes": "Write across the home directory",
    "sandbox_fallback": "Run when the sandbox is unavailable",
    MODEL_GATEWAY.id: "Send model requests to the configured address",
    "auto_mode_sandbox_hosts": "Reach hosts outside the sandbox allowlist",
    "known_worm_hook": "Hook matches a known worm command",
    HIDDEN_INSTRUCTION.id: "Hidden text in instructions",
    UNREVIEWED_PROGRAM.id: "Instructions to skip program review",
    "parent_instruction_file": "Load instructions from a parent folder",
    "external_instruction_import": "Import outside instructions after approval",
    CODEX_AI_APPROVAL_REVIEWER.id: "AI review of command requests",
    "unenforced_database_instruction": "Database changes",
}


def overview_label(risk, title, *, cloud=False, separate=False):
    if warnings := risk.get("_server_warnings"):
        return chalkbadger_data.markdown_text(warnings[0]["title"])
    if risk.get("_possible_import"):
        return "Possible external import"
    if separate and (risk.get("_alias_repair") or risk.get("_compact_bypass")):
        return " and ".join(sorted(launch_tools(risk)))
    if title == risk.get("_launch_compact_heading"):
        return title[:title.index("`", 1) + 1]
    if location := risk.get("_launch_location") or risk.get("_gemini_hook_location"):
        if risk["rule"] == MODEL_GATEWAY.id:
            return f"{location}: `{risk['_launch_flags']}`"
        return location
    rule = risk["rule"]
    if rule == SELECTED_FILE.id:
        return SELECTED_LABEL
    if rule == OTHER_PROJECTS.id:
        return OTHER_PROJECTS_LABEL
    if risk["entry"] == LEGACY_ENTRY:
        return "Legacy system policy access"
    if "_env_label" in risk:
        return "Read " + risk["_env_label"]
    if rule == MODEL_GATEWAY.id and risk.get("_project_proxy"):
        return "Route model requests through a project proxy"
    if rule in OVERVIEW_LABELS:
        return OVERVIEW_LABELS[rule]
    name = risk["entry"].partition(":")[2]
    if name.startswith("permissions.allow."):
        number = name.rsplit(".", 1)[1]
        if "tool: PowerShell" in risk["configured_evidence"] and credential_note(risk["configured_evidence"]):
            return title
        if "blocked by deny rule" in " ".join(risk["configured_evidence"]):
            return f"Deny rule blocks allow rule {number}"
        if program := risk.get("_auto_code"):
            return f"Auto mode drops rule {number} for `{program}`"
        if match := re.search(r"starts with (`[^`]+`)", title):
            return f"Rule {number} can skip prompts when a command starts with {match[1]}"
        if "WebFetch" in title:
            target = "any address" if "every web address" in title else "matching addresses"
            return f"Fetch {target} under rule {number}"
        if "MCP server" in title:
            return f"Use matching MCP tools under rule {number}"
        if title.startswith("Any Bash command"):
            return f"Any Bash command under allow rule {number}"
        return f"Commands covered by allow rule {number}"
    if name == "hooks":
        return "Attempt to run command hooks"
    if name == "hooks.http":
        return "Send hook data over HTTP"
    if rule == "configured_program":
        if cloud:
            return f"`{name}`"
        if name == "fileSuggestion":
            return "Suggest files in trusted projects"
        if name == "statusLine":
            return "Update the status line in trusted projects"
        if name == "apiKeyHelper":
            return "Get credentials for model requests"
        if name.startswith(("mcpServers.", "mcp_servers.")):
            return f"Start the program for `{name}`"
        return f"Run the command in `{name}`"
    if rule == "saved_approval":
        return f"Run commands matching `{name}`"
    if rule in TOOL_APPROVAL_RULES:
        return f"Skip tool prompts under `{name}`"
    if rule == "destructive_tools":
        return f"Change or delete data with `{name}`"
    if rule == "network_access":
        return f"Network access via `{name}`"
    topic = rule.replace("_", " ").capitalize()
    return f"{topic} (`{name}`)" if name else topic


def change_description(risk, name):
    if risk["entry"] == LEGACY_ENTRY:
        return "Secure policy"
    rule = risk["rule"]
    if rule == SELECTED_FILE.id:
        return SELECTED_LABEL
    if rule == OTHER_PROJECTS.id:
        return OTHER_PROJECTS_LABEL
    if rule in (LEGACY_CREDENTIAL_READS.id, PROFILE_CREDENTIAL_READS.id):
        return "Restrict credential reads"
    if rule == WORKSPACE_WRITES.id:
        return "Keep backups outside writable folders"
    if rule == CODEX_AI_APPROVAL_REVIEWER.id:
        return "Review approval requests yourself"
    if rule == "environment_inheritance":
        return "Limit inherited environment variables"
    if rule == "network_access" and name == "sandbox_workspace_write.network_access":
        return "Restrict workspace network access"
    if rule == "configured_program":
        return f"Review startup of `{name}`"
    if rule in TOOL_APPROVAL_RULES and name != "approval_policy":
        return f"Request approval for tools in `{name}`"
    if rule == "destructive_tools":
        return f"Restrict destructive tools in `{name}`"
    if rule == "unrestricted_filesystem":
        return f"Restrict `{name}`."
    return f"`{name}`"


def titled_lead(title, lead):
    if lead.startswith(f"**{title}**"):
        return lead
    if lead == title:
        return f"**{title}**"
    return f"**{title}**" + (f" {lead}" if lead else "")


def files_read(report, files):
    absent = {entry["source"] for entry in report["catalog"] if entry["kind"] in ("configuration file", "rules file")}
    listed = {entry["source"] for entry in report["catalog"]}
    listed.update(report.get("top_level_settings", {}))
    refused = {text.partition(": ")[0] for text in report["inspection_gaps"]
               if text.partition(": ")[2].startswith(("Rules input ", "Selected rules input ", EXCLUDED_ACCOUNT))}
    sources = {source for source in listed | set(files) | {text.partition(": ")[0] for text in report["inspection_gaps"]}
               if re.fullmatch(r"(config|rules)-\d+", source)}
    return sorted((source for source in sources - absent - refused
                   if source.startswith("rules-") or source in listed), key=source_order)


PROFILE_GAPS = (LEGACY_PROFILE_SELECTOR, INVALID_PROFILE_SELECTOR, LEGACY_PROFILE_TABLES,
                "profiles contains an entry that is not a table.", "profiles must be a table.")


def profile_can_replace(report, source):
    for text in report["inspection_gaps"]:
        origin, _, message = text.partition(": ")
        if origin == source and message in PROFILE_GAPS:
            return True
        if origin == "Codex home" and "profile file" in message:
            return True
    return False


def command_summaries(report, labelled):
    constrained = {item["entry"] for item in report.get("ruled_out", ()) if "requirement" in item}
    modes = {entry["source"]: entry["observations"][0] for entry in report["catalog"]
             if entry["name"] == "sandbox_mode" and len(entry["observations"]) == 1 and entry["id"] not in constrained}
    modes.update(dict.fromkeys(full_access_profiles(report["catalog"]), "danger-full-access"))
    for risk in report["risks"]:
        if risk["rule"] != "commands_without_prompts":
            continue
        source = risk["entry"].partition(":")[0]
        mode = modes.get(source)
        summary = "Permitted commands can run without asking."
        if mode == "read-only" and not profile_can_replace(report, source):
            summary += " Commands in the read-only sandbox can't change files."
        elif mode == "workspace-write":
            summary += " Commands in the sandbox can change files in your workspace and other writable folders."
        elif mode == "danger-full-access":
            summary = ("These settings turn off the filesystem sandbox. "
                       "Ordinary commands can run without asking and can change files your account can write.")
        yield f"`{source}`: {summary}" if labelled else summary


def server_problem(message):
    header = re.fullmatch(r"Codex cannot load this configuration because stdio MCP server ([\w.-]+) sets http_headers\.", message)
    if header:
        name = header[1]
        table = config_name(["mcp_servers", name])
        return (f"The `{name}` server uses `command` to start a program, but `http_headers` applies only to "
                f"servers that connect over HTTP. To keep using the program, remove `http_headers` from `[{table}]`.")
    switch = re.fullmatch(r'Codex cannot load this configuration because (\[mcp_servers\.[\w."-]+\]|MCP server table \d+) '
                          r'sets enabled to (quoted false|quoted true|a non-boolean value)\.', message)
    if switch:
        section, reason = switch.groups()
        where = f"Under `{section}`" if section.startswith("[") else f"In {section} (name withheld)"
        if reason == "quoted false":
            return f"{where}, remove the quotes and use `enabled = false` to turn the server off."
        if reason == "quoted true":
            return f"{where}, remove the quotes and use `enabled = true` to turn the server on."
        return (f"{where}, use `enabled = false` to turn the server off or `enabled = true` to turn it on. "
                "Leave the value unquoted.")


def config_problem(message):
    server_edit = server_problem(message)
    if server_edit:
        return server_edit
    pair = lookup(GAPS, message)
    if pair is None:
        return cell(message)
    lead, step = pair
    body = re.sub(r"^\*\*.*?\*\*(?: |$)", "", lead, count=1)
    return f"{body} {step}".lstrip()


def report_problems(messages):
    problems, unchecked = {}, []
    for text in messages:
        source, _, message = text.partition(": ")
        if message.startswith(CONFIG_LOAD_ERROR) and re.fullmatch(r"config-\d+", source):
            problems.setdefault(source, []).append(config_problem(message))
        else:
            unchecked.append(text)
    return problems, unchecked


def introduction(report, files, read, problems, gaps, absent, risks, separate, config_name):
    policy_access = any(risk["rule"] == MANAGED_SETTINGS_MODE.id for risk in risks)
    describe_access = any(risk["rule"] == MANAGED_SETTINGS_MODE.id and risk["entry"] != LEGACY_ENTRY for risk in risks)
    paragraphs = [f"No {config_name} file found. Stay-safe checked the defaults."] if absent else []
    projects = report.get("_project_files", [])
    total_read = len(read) + len(projects)
    inputs = []
    if total_read:
        names = []
        for kind, description in READ.items():
            labels = [f"`{files.get(source) or source}`" for source in read if source.startswith(kind + "-")]
            if labels:
                inputs.append(description)
                names.append(f"{description} ({series(labels)})")
        if projects:
            labels = [f"`{source}`" for source in projects]
            names.append(f"project settings checked only for MCP declarations ({series(labels)})")
        number = NUMBERS[total_read - 1] if total_read <= len(NUMBERS) else str(total_read)
        policy_scope = " and system policy access" if describe_access else ""
        subject = "the file" if total_read == 1 else "them"
        paragraphs.append(
            f"stay-safe read {number} {'file' if total_read == 1 else 'files'}: "
            f"{series(names)}. It checked {subject}{policy_scope} without running any tests in Codex.")
        for source in read:
            counts = report.get("top_level_settings", {}).get(source)
            if counts:
                paragraphs.append(
                    f"`{files.get(source) or source}` has {count(sum(counts.values()), 'top-level setting', 'top-level settings')}: "
                    f"stay-safe interpreted {counts['interpreted']}, lists {counts['not_checked']} under Not checked and "
                    f"doesn't recognize {counts['not_recognized']}.")
    if not read and not absent:
        config_gaps = [gap.partition(": ")[2] for gap in gaps if gap.startswith("config-")]
        if projects:
            paragraphs.append("stay-safe could not read your Codex user settings. See Not checked for details.")
        elif len(config_gaps) == 1 and config_gaps[0] in CONFIG_READ_ERRORS:
            paragraphs.append(UNREADABLE_TITLE + " See Not checked for details.")
        else:
            paragraphs.append("stay-safe could not read any configuration files. See Not checked for the reason.")
    if describe_access and not total_read:
        paragraphs.append("The report includes a system policy access check.")
    if ("rules-1" in read and files.get("rules-1") is None
            and not any(entry["source"] == "rules-1" for entry in report["catalog"])
            and not any(gap.startswith("rules-1: ") for gap in gaps)):
        paragraphs.append("Your rules file contains no saved approvals.")
    if problems:
        total = len(report["inspection_gaps"]) - len(gaps)
        paragraphs.append(f"## Problems in your config file ({total})")
        for source, edits in problems.items():
            label = f" (`{files.get(source) or source}`)" if total_read > 1 else ""
            warning = f"**Codex can't load your config file{label}.**"
            if len(edits) == 1:
                paragraphs.append(f"{warning} {edits[0]}")
            else:
                paragraphs.extend([warning, "\n".join(f"- {edit}" for edit in edits)])
        if gaps or risks:
            paragraphs.append("## What else the report found")
    only_relay = len(risks) == 1 and risks[0].get("_relayed_launch")
    if risks and not only_relay and not separate:
        include_launches = any(risk["rule"] == PROJECT_LAUNCH.id for risk in risks)
        names = ("finding", "findings") if policy_access or include_launches else ("risky setting", "risky settings")
        sentences = [f"stay-safe found {count(len(risks), *names)}."]
        for group, (_, (one, several), _) in enumerate(GROUPS):
            number = sum(overview_place(risk)[0] == group for risk in risks)
            if number:
                sentences.append(f"{number} {one if number == 1 else several}.")
        paragraphs.append(" ".join(sentences))
    if risks and not only_relay:
        paragraphs.extend(command_summaries(report, len(read) > 1))
    questions = [source for source in read if f"{source}: {MISSING_SANDBOX}" in gaps]
    for source in questions:
        label = f"`{files.get(source) or source}`" if total_read > 1 else "This file"
        next_step = "After fixing the config file, type" if source in problems else "Type"
        paragraphs.append(f"**Which folders can Codex change?** {label} leaves `sandbox_mode` unset, so "
                          f"stay-safe can't answer that from the file. {next_step} `/status` in the Codex CLI "
                          "to see which folders the session can write to.")
    remaining = len(gaps) - len(questions)
    if remaining:
        one = remaining == 1
        those = "that file" if len(read) == 1 else "those files"
        if projects and inputs:
            those = series(inputs)
        reason = (f" because {'it is' if one else 'they are'} missing from {those} or outside what stay-safe covers"
                  if read else "")
        paragraphs.append(
            f"{count(remaining, 'part', 'parts')} of your setup could not be verified{reason}. "
            f"stay-safe flagged {'it' if one else 'them'} for you to review.")
    if risks and not any(risk["rule"] == PROJECT_LAUNCH.id for risk in risks):
        paragraphs.append(LEAD_IN)
    return paragraphs


def findings_list(risks, titles, labelled, unchecked, grouped_launches):
    paragraphs, group = [], None
    totals = {}
    if separate_launch_rows(risks):
        for risk in risks:
            index = overview_place(risk)[0]
            totals[index] = totals.get(index, 0) + 1 + len(grouped_launches.get(risk["entry"], ()))
    for number, (risk, title) in enumerate(zip(risks, titles), 1):
        if overview_place(risk)[0] != group:
            group = overview_place(risk)[0]
            total = f" ({totals[group]})" if totals else ""
            paragraphs += [f"**{GROUPS[group][0]}{total}**", ""]
        label = f" (`{risk['entry'].partition(':')[0]}`)" if labelled else ""
        suffix = launch_overview_note(grouped_launches.get(risk["entry"], ()), bool(totals))
        paragraphs[-1] += ("\n" if paragraphs[-1] else "") + (
            f"{number}. [{overview_label(risk, title, separate=bool(totals))}](#{anchor(TARGET.format(number))}){label}{suffix}")
    if unchecked:
        paragraphs.append(f"{count(unchecked, 'thing', 'things')} not checked: "
                          f"see [Not checked](#not-checked-{unchecked}).")
    return paragraphs


def system_requirements_markdown(requirements):
    lines = ["### System requirements", ""]
    for key, requirement in requirements.items():
        if key in NETWORK_TABLES:
            fields = [f"`{name}={str(value).lower()}`" for name, value in requirement["configured_switches"].items()]
            if domains := requirement.get("configured_domains"):
                fields.append(f"domain rules ({domains['allow']} allow, {domains['deny']} deny)")
            lines.append(f"- `{key}`, configured in `{requirement['source']}` for {requirement['scope']}: "
                         f"{', '.join(fields)}.")
            continue
        if key == PLUGINS_REQUIREMENT:
            state = "on" if requirement["configured_enabled"] else "off"
            line = f"- **Plugins {state}.** Locked by `{requirement['source']}`."
            if requirement["overrides_user_setting"]:
                line += " This overrides your `features.plugins` setting."
            lines.append(line)
            continue
        if "can_change" in requirement:
            setting = "Sandbox" if key == "sandbox" else "Approval policy"
            lines.append(f"- **{setting}.** {requirement['can_change']}")
            continue
        configured = ([requirement["configured_value"]] if "configured_value" in requirement
                      else requirement["configured_allowed"])
        values = ", ".join(f"`{value}`" for value in configured)
        withheld = requirement.get("values_withheld", 0)
        suffix = f"{count(withheld, 'value', 'values')} withheld" if withheld else ""
        choices = ", ".join(filter(None, (values, suffix))) or "no allowed values listed"
        source = requirement["source"]
        if key == MCP_REQUIREMENT:
            if values or withheld:
                lines.append(f"- MCP server allowlist in `{source}`: {choices}.")
            else:
                lines.append(f"- MCP server allowlist. `{source}` allows no MCP servers.")
        else:
            lines.append(f"- `{key}`, configured in `{source}`: {choices}.")
    return [*lines, ""]


def launch_access_markdown(reports):
    from .claude_report_opening import finding_target, group_claude_findings

    links = {}
    compact = False
    for report in reports:
        claude = report["harness"] == "Claude Code"
        risks, _ = overview_risks(report)
        if claude:
            _, risks, _ = group_claude_findings(risks)
        risks, _ = group_markdown_launches(risks)
        compact = compact or any(risk.get("_compact_bypass") for risk in risks)
        for number, risk in enumerate(risks, 1):
            if risk["rule"] in ("environment_credentials", "environment_inheritance", LEGACY_CREDENTIAL_READS.id,
                                PROFILE_CREDENTIAL_READS.id):
                target = finding_target(number) if claude else anchor(TARGET.format(number))
                links.setdefault("credentials", target)
                break
        if report.get("mcp_server_tests"):
            links.setdefault("MCP servers", "claude-code-setup" if claude else "your-setup")
    related = " and ".join(f"[{label}](#{target})" for label, target in links.items())
    if compact:
        context = "Launched agents’ accounts and settings set access." + (f" See {related}." if related else "")
    else:
        context = LAUNCH_ACCESS + (f" See {related} in this scan." if related else "")
    if any("_launch_targets" in risk and "Gemini CLI" in launch_tools(risk)
           for report in reports for risk in report["risks"]):
        url = source_link(reports[0]["provenance"]["source_revision"], "docs/rules.md#gemini-yolo")
        admins = f"[Gemini CLI admins]({url})" if url else "Gemini CLI admins"
        context += f"\n- {admins} can set `security.disableYoloMode` to `true` in system settings."
    return context


def launch_source_links(risks, target, grouped, *, approvals=()):
    rules = {}
    for risk in approvals or risks:
        for origin in risk.get("_runner_origins", ()):
            rules.setdefault(origin, []).append(risk["entry"])
    links = {}
    for number, risk in enumerate(risks, 1):
        if risk["rule"] != PROJECT_LAUNCH.id:
            continue
        sources = list(risk.get("_launch_hook_sources", ()))
        for launch in (risk, *grouped.get(risk["entry"], ())):
            for origin in (launch["_launch_location"], *launch["_launch_triggers"]):
                sources.extend(rules.get(origin, ()))
        for source in dict.fromkeys(sources):
            links.setdefault(source, []).append(f"[Launch {number}](#{target(number)})")
    return {source: " " + ", ".join(findings) + "."
            for source, findings in links.items()}


def finding_footer_value(kind, configured):
    return "" if kind in ("shell script", "command hook") else f" = `{configured}`"


def compact_scheduled_launch(risk, number, first):
    return risk.get("_scheduled_launch") and number != first


def launch_markdown_heading(risk, compact):
    if compact and risk.get("_alias_repair"):
        return risk["_alias_repair"]
    return risk.get("_launch_compact_heading", risk["_launch_heading"]) if compact else risk["_launch_heading"]


def launch_tools(risk):
    return frozenset(tool for tool, _ in risk["_launch_targets"])


def group_markdown_launches(risks):
    if not any("_launch_row" in risk for risk in risks):
        return risks, {}
    primary, grouped, visible = {}, {}, []
    for risk in risks:
        if risk["rule"] == PROJECT_LAUNCH.id and "_launch_row" not in risk and not risk.get("_scheduled_launch"):
            primary.setdefault(launch_tools(risk), risk)
    for risk in risks:
        if "_launch_row" in risk:
            first = primary.setdefault(launch_tools(risk), risk)
            if first is not risk:
                grouped.setdefault(first["entry"], []).append(risk)
                continue
        visible.append(risk)
    visible.sort(key=lambda risk: (overview_place(risk), bool(risk.get("_scheduled_launch")), "_launch_row" in risk))
    recipes = [(index, risk) for index, risk in enumerate(visible) if risk["entry"].startswith("project-Makefile:")]
    if any(risk.get("_alias_repair") and "Gemini CLI" in launch_tools(risk) for _, risk in recipes):
        for index, risk in recipes:
            if risk.get("_claude_launch") and launch_tools(risk) == {"Claude Code"}:
                heading = f"{risk['_launch_location']} requests Claude Code's bypass mode."
                visible[index] = dict(risk, _compact_bypass=True, _launch_heading=heading)
                break
    return visible, grouped


def separate_launch_rows(risks):
    return (any("_launch_row" in risk for risk in risks)
            and len({launch_tools(risk) for risk in risks if "_launch_targets" in risk}) > 1)


def shared_launch_guidance(risks):
    return (any(risk.get("_gemini_launch") for risk in risks)
            or (any(risk.get("_npm_launch") for risk in risks)
                and sum(risk["rule"] == PROJECT_LAUNCH.id for risk in risks) > 1))


def shares_numbered_launch_guidance(risks):
    launches = [risk for risk in risks if risk["rule"] == PROJECT_LAUNCH.id and not risk.get("_scheduled_launch")]
    return len(launches) > 1 and any((risk.get("_claude_launch") or risk.get("_launch_context"))
                                     for risk in launches if not risk.get("_npm_launch"))


def launch_overview_note(grouped_launches, separate=False):
    if grouped_launches:
        locations = count(len(grouped_launches), "more launch location", "more launch locations")
        if all(item.get("_alias_repair") for item in grouped_launches):
            if separate:
                return f" +{len(grouped_launches)}"
            if len(grouped_launches) == 1 and len(grouped_launches[0]["_launch_targets"]) > 1:
                return ""
            return f" ({locations})"
        return f" Also covers {locations}."
    return ""


def launch_markdown(risk, number, first, target, risks, grouped, *, shared_bypass=False):
    lead = risk["explanation"]
    if not risk.get("_launch_context") and len({tool for tool, _ in risk["_launch_targets"]}) == 1:
        lead = risk["_launch_reference_note"].strip()
    elif risk["_launch_kind"] in ("shell script", "command hook"):
        lead = f"{risk['_launch_location']}.{risk['_launch_reference_note']}"
        if context := risk.get("_launch_context"):
            lead += f" {context}"
    previous = risks[:number - 1]
    bypass_guide = number
    if context := risk.get("_launch_context"):
        bypass_guide = next((index for index, other in enumerate(previous, 1)
                             if other.get("_launch_context") == context), number)
        if bypass_guide != number:
            lead = lead.removesuffix(f" {context}")
    if risk.get("_managed_launch") and bypass_guide != number:
        lead += f" See [managed bypass policy](#{target(bypass_guide)})."
        bypass_guide = number
    how = FINDINGS[PROJECT_LAUNCH.id]["how"] if number == first else ""
    advice = risk["advice"]
    if risk.get("_claude_launch"):
        bypass_guide = next((index for index, other in enumerate(previous, 1) if other.get("_claude_launch")), number)
        if bypass_guide != number:
            advice = advice.removesuffix(f" {CLAUDE_BYPASS_CONTROL}")
        elif risk.get("_compact_bypass"):
            advice = (advice.removesuffix(CLAUDE_BYPASS_CONTROL)
                      + 'Admins can set `permissions.disableBypassPermissionsMode` to `"disable"` in managed settings.')
    step = f"*What to do:* {advice}"
    if first != number:
        link = "launch guidance" if launch_tools(risk) == launch_tools(risks[first - 1]) else "Shared incident"
        step += f" See [{link}](#{target(first)})."
    if bypass_guide not in (first, number):
        step += f" See [bypass guidance](#{target(bypass_guide)})."

    scope_notes = risk.get("_export_notes", ())
    if compact_scheduled_launch(risk, number, first):
        if shared_bypass:
            bypass_guide = first
        heading = launch_markdown_heading(risk, True)
        note = risk.get("_launch_compact_note", risk["_launch_reference_note"])
        if context and bypass_guide == number:
            note += f" {context}"
        repair = f"{risk['_launch_repairs']} from this launch."
        if risk.get("_claude_launch") and bypass_guide == number:
            repair += f" {CLAUDE_BYPASS_CONTROL}"
        guidance = f" [Why](#{target(first)})"
        if bypass_guide not in (first, number):
            guidance += f" See [bypass guidance](#{target(bypass_guide)})."
        detail = " ".join(filter(None, (note.strip(), repair + guidance, *scope_notes)))
        return f"**{heading}**\n\n{detail}", "", ""

    if first != number and risk.get("_alias_repair"):
        step = f"[Shared incident](#{target(first)})"
    if grouped:
        heading = "Other launch locations. Remove the listed options and scan again."
        row = "_launch_row"
        if all(item.get("_alias_repair") for item in grouped):
            heading = "Other launch locations."
            row = "_alias_repair"
        notes = dict.fromkeys(item["_launch_qualifier"] for item in grouped)
        qualifiers = [note for note in notes if note and note != risk.get("_launch_qualifier")]
        step += "\n\n" + " ".join([heading, *qualifiers]) + "\n\n" + "\n".join(
            f"- {item[row]}{item.get('_approval_note', '')}" for item in grouped)
    return " ".join((lead, *scope_notes)), how, step


def compact_project_finding(report, risk, target, visible, *, guidance, shared, grouped, separate, stories):
    warning_lines = chalkbadger_data.finding_warning_lines(risk)
    title = compact_project_title(risk, grouped, shared)
    header = f"### {target}\n\n**{title}**"
    if risk["rule"] == MODEL_SHELL.id:
        where = risk["configured_evidence"][0]
        first = stories.setdefault(MODEL_SHELL.id, target)
        if first == target:
            url = source_link(report["provenance"]["source_revision"], f"docs/rules.md#{MODEL_SHELL.id}")
            rule = f"`{MODEL_SHELL.id}`"
            if url:
                rule = f"[{rule}]({url})"
            incident, = MODEL_SHELL.incidents
            link = report["incident_links"].get(incident)
            example = f"[{incident}]({link})" if link else incident
            evidence = f"*Rule {rule} · {example}*"
        else:
            evidence = f"[Rule and incident](#{anchor(first)})"
        return "\n\n".join([header, f"{where}. {risk['advice']}", evidence, *warning_lines])
    condition = ""
    if risk.get("_gemini_hook_signature") or any(item.get("_gemini_hook_launch") for item in (risk, *grouped)):
        if GEMINI_HOOK_CONDITION not in stories:
            stories[GEMINI_HOOK_CONDITION] = target
            condition = f" {GEMINI_HOOK_CONDITION}"
    if risk.get("_gemini_hook_signature"):
        incident = report["incident_links"].get("I69")
        signature = f"[I69]({incident}) ({report['incident_status']})" if incident else "I69"
        detail = (f"{risk['_gemini_hook_location']} matches the {signature} command pattern. "
                  f"{risk['advice']}{condition}")
        return "\n\n".join([header, detail, *warning_lines])

    location = risk["_launch_location"]
    launches = ", ".join(f"{tool} (`{flag}`)" for tool, flag in risk["_launch_targets"])
    triggers = risk["_launch_triggers"]
    origin = (" (Gemini project hook)" if risk["_launch_kind"] == "project hook" else
              " (instruction)" if risk["_launch_kind"] == "instruction file" else "")
    trigger_text = f" Referenced from {', '.join(triggers)}." if triggers else ""
    if risk["_launch_kind"] == "command hook":
        trigger_text = risk["_launch_reference_note"]
    concise = shared and (report.get("harness") != "Claude Code" or separate)
    request = launch_request(risk)
    if risk.get("_npm_launch"):
        detail = risk["_launch_row"]
    elif request:
        if risk.get("_managed_launch") and all(tool == "Claude Code" for tool, _ in risk["_launch_targets"]):
            options = ", ".join(f"`{flag}`" for _, flag in risk["_launch_targets"])
            detail = f"{location}{origin} {request} ({options}).{trigger_text}"
        else:
            detail = f"{location}{origin} {request} — {launches}.{trigger_text}"
    else:
        if concise and not npm_bypass_restricted(risk, grouped):
            header = f"### {target}"
            if guidance and not separate:
                launches += " without permission prompts"
        detail = f"{location}{origin} — {launches}.{trigger_text}"
    sections = [header]
    if guidance:
        first = next(item for item in visible if item["rule"] == PROJECT_LAUNCH.id)
        if not risk.get("_npm_launch") and (separate or launch_tools(first) != launch_tools(risk)):
            action = "Remove" if len(risk["_launch_targets"]) == 1 and not grouped else "Remove"
        else:
            action = "Fix"
        detail += f" [{action}](#{guidance})."
    if separate and risk.get("_claude_launch"):
        first_claude = next(item for item in visible if item.get("_claude_launch"))
        if risk is first_claude:
            detail += f" {CLAUDE_BYPASS_CONTROL}"
    if not guidance:
        incident_id, = PROJECT_LAUNCH.incidents
        incident = report["incident_links"].get(incident_id)
        citation = f" [{incident_id}]({incident}) ({report['incident_status']})." if incident else ""
        control = (" " + CLAUDE_BYPASS_CONTROL if not separate and any(other.get("_claude_launch") for other in report["risks"])
                   else "")
        rule = f"`{PROJECT_LAUNCH.id}`"
        url = source_link(report["provenance"]["source_revision"], f"docs/rules.md#{PROJECT_LAUNCH.id}")
        if shared:
            explanation = "Options request launches without permission prompts"
            reference = f"[{explanation}]({url})" if url else f"{explanation}. Rule {rule}."
            reference += citation
            action = "Remove the listed options and rescan."
        else:
            heading = ("Project launch requests." if request or npm_bypass_restricted(risk, report["risks"])
                       else PROJECT_LAUNCH.explanation)
            if url:
                rule = f"[{rule}]({url})"
            reference = f"**{heading}** {FINDINGS[PROJECT_LAUNCH.id]['how']}{citation} Rule {rule}."
            action = "Remove each listed option from its launch and scan again."
        label = "" if concise and not separate else "*What to do:* "
        sections.extend([reference, f"{label}{action}{control}"])
        context = next((other["_launch_context"] for other in report["risks"]
                        if other.get("_launch_context")), "")
        if context:
            sections.append(context)
    detail += condition + risk.get("_approval_note", "")
    if qualifier := risk.get("_launch_qualifier"):
        if not risk.get("_npm_launch"):
            detail += f" {qualifier}"
    if grouped:
        sections.extend(dict.fromkeys(item["_launch_qualifier"] for item in grouped
                                      if item.get("_launch_qualifier") and not item.get("_npm_launch")
                                      and item["_launch_qualifier"] != qualifier))
        sections.append("\n".join(f"- {item['_launch_row']}{item.get('_approval_note', '')}" for item in grouped))
    if shared and separate and not guidance:
        first = stories.setdefault(tuple(sections[1:]), target)
        if first != target:
            name = f"Codex {first.lower()}" if first.startswith("Finding ") else first
            sections = [header, f"See [{name}](#{anchor(first)}) for launch locations, fixes and evidence."]
    return "\n\n".join([*sections, detail, *warning_lines])


def npm_bypass_restricted(risk, grouped):
    return any(item.get("_npm_launch") and item.get("_launch_context") for item in (risk, *grouped))


def launch_request(risk):
    if risk.get("_launch_context"):
        return risk["_launch_heading"].removeprefix(risk["_launch_location"]).strip().removesuffix(".")
    return ""


def compact_project_title(risk, grouped, shared):
    if risk["rule"] == MODEL_SHELL.id:
        return risk["title"]
    if risk.get("_gemini_hook_signature"):
        return "Gemini startup hook matches I69"
    if request := launch_request(risk):
        if request == "requests Claude Code bypass mode":
            return "Claude Code bypass request"
        return f"Launch {request}"
    if npm_bypass_restricted(risk, grouped):
        return "Project launch requests"
    return "Launch without permission prompts" if shared else "Project launch without permission prompts"


def local_setup_lines(report):
    notes = [f"- {line}" for entry in report["catalog"] if entry["source"] == LOCAL_SETUP
             for line in entry["observations"]]
    return [*notes, ""] if notes else []


def summary_line(agent, lines, title, rule, flags=0):
    label = f"- [{agent}](#{anchor(lines[0][2:])})"
    total = lines[2].removesuffix(".").removesuffix(", 0 things not checked")
    if flags:
        total += ", " + count(flags, "start-up flag", "start-up flags")
    prefix = f"{label} — {total}."
    if ": on `" in title:
        title = title.partition(": on `")[0] + "."
    return prefix, title, rule


def combined_opening(summary):
    lines = [f"{prefix} {title}".rstrip() for prefix, title, _ in summary]
    for index in sorted(range(len(lines)), key=lambda i: len(summary[i][1]), reverse=True):
        if len("\n".join(lines)) + 2 <= 350:
            break
        prefix, title, rule = summary[index]
        from .claude_web import FETCH_TITLE, GITHUB_TITLE, TITLE
        if title in (TITLE, GITHUB_TITLE, FETCH_TITLE):
            continue
        topic = rule.replace("_", " ").capitalize() + "."
        if len(topic) < len(title):
            lines[index] = f"{prefix} {topic}"
    return "\n".join(lines) + "\n\n"


def finding_evidence(report, risk, kind, how, stories, target, compact, launch, observation=False):
    links = report["incident_links"]
    citations = ", ".join(f"[{i}]({links[i]})" if i in links else i for i in risk["incidents"])
    status = f"{citations} ({report['incident_status']})."
    rule = risk["rule"]
    url = source_link(report["provenance"]["source_revision"], f"docs/rules.md#{rule}")
    label = f"[`{rule}`]({url})" if url else f"`{rule}`"
    if risk["entry"] == LEGACY_ENTRY:
        return "", f"[Rule]({url})" if url else f"Rule {label}"
    if observation:
        evidence = f"*Evidence:* {how}" + (f" *Related examples:* {status}" if citations else "")
    elif how:
        first = stories.setdefault(how, target)
        if first != target:
            cross = target.startswith("Claude Code ") and first.startswith("Finding ")
            name = f"Codex {first.lower()}" if cross else first.removeprefix("Claude Code ")
            sources = "".join(f" {m[0]}" for m in INLINE.finditer(how) if m[3])
            how = f"See [{name}](#{anchor(first)}).{sources}"
        if launch:
            reference = f"[Rule]({url})" if url else f"Rule {label}"
            return f"{how} {status} {reference}.", ""
        evidence = f"*How it has gone wrong:* {how} {status}"
        if risk.get("_web_evidence") or "_web_group" in risk:
            evidence = f"*Related examples:* {status}" if first == target else how
    else:
        evidence = ""
    if "_launch_kind" in risk:
        kind, configured = risk["_launch_kind"], risk["_launch_flags"]
    else:
        configured = "; ".join(risk["configured_evidence"])
    footer = "" if compact or launch else f"*Rule {label} · {kind} `{risk['entry']}`{finding_footer_value(kind, configured)}*"
    if "_footer" in risk and footer:
        footer = f"*Rule {label} · {risk['_footer']}*"
    if footer and (decision := with_decision(risk)) and not local_answer(report, risk):
        source = None if report.get("_discovered") else risk["entry"].partition(":")[0]
        check = risk.get("_who_check")
        independent = risk.get("_base_decision") == approval_decision.UNKNOWN and risk["rule"] != "configured_program"
        scope = target if independent or not check else (report["harness"], source, check)
        key = ("decision", scope, decision)
        if key not in stories:
            stories[key] = target
            footer = f"{decision}\n\n{footer}"
    return evidence, footer


def markdown(report, files=None, **options):
    text = harness_markdown(report, files, **options)
    from . import message_text
    selected = report.get("selected_file", ())
    lines = [f"- {item['summary']}" for item in selected]
    lines.extend(f"- {note}" for note in message_text.notes(selected))
    lines.extend(f"- {item['summary']}" for item in report.get("other_projects", ()))
    if not lines:
        return text
    heading, _, rest = text.partition("\n\n")
    count_line, _, rest = rest.partition("\n\n")
    return "\n\n".join([heading, count_line, "\n".join(lines), rest])


def harness_markdown(report, files=None, *, launch_context=None, share_script_allowance=True, summary=None, stories=None,
                     share_mcp_notice=False):
    if report.get("harness") == "Claude Code":
        from .claude_report import markdown as claude_markdown
        return claude_markdown(report, files, launch_context=launch_context,
                               share_script_allowance=share_script_allowance, summary=summary, stories=stories)
    stories = {} if stories is None else stories
    files = files or {}
    risks, mcp_warnings = overview_risks(report)
    finding_count = len(report["risks"])
    problems, gaps = report_problems(report["inspection_gaps"])
    read = files_read(report, files)
    absent = {entry["source"] for entry in report["catalog"] if entry["kind"] == "configuration file"}
    problem_count = count(len(report["inspection_gaps"]) - len(gaps), "config problem", "config problems") + ", " if problems else ""
    lines = ["# Codex configuration diagnostic", "",
             f"{problem_count}{count(finding_count, 'finding', 'findings')}, {count(len(gaps), 'thing', 'things')} not checked.", ""]
    if summary is None and report.get("search_posting"):
        lines += [" ".join(report["search_posting"]), ""]
    visible, grouped_launches = group_markdown_launches(risks)
    separate = separate_launch_rows(visible)
    config_name = "Codex user config" if report.get("_project_files") else "Codex config"
    intro = introduction(report, files, read, problems, gaps, absent, risks, separate, config_name)
    files = {source: path for source, path in files.items() if path is not None}
    risks = visible
    blocks, titles, changes = [], [], {}
    contexts = finding_context(report, files)
    fallback = "See the cited incidents.", "*What to do:* Review this setting yourself."
    findings = [finding(risk, files, contexts) or (risk["explanation"], *fallback) for risk in risks]
    first_launch = next((number for number, risk in enumerate(risks, 1) if risk["rule"] == PROJECT_LAUNCH.id), None)
    def launch_target(number):
        return anchor(TARGET.format(number))

    launch_links = launch_source_links(risks, launch_target, grouped_launches)
    compact_launches = shared_launch_guidance(report["risks"])
    shared = compact_launches and shares_numbered_launch_guidance(risks)

    sandbox_edits, profile_findings = {}, {}
    for number, (risk, (_, _, step)) in enumerate(zip(risks, findings), 1):
        source = risk["entry"].partition(":")[0]
        if risk["rule"] == "commands_without_prompts" and contexts.get(source, {}).get("full_access") == "on-request":
            sandbox_edits[source] = number
        if WORKSPACE_PROFILE_ADVICE in step:
            profile_findings.setdefault(source, number)

    for number, (risk, (lead, how, step)) in enumerate(zip(risks, findings), 1):
        source = risk["entry"].partition(":")[0]
        grouped = grouped_launches.get(risk["entry"], ())
        if "_launch_location" in risk:
            description = f"{risk['_launch_location']}: {risk['_launch_repairs']}."
            changes[source, number, None] = description, [number]
        if risk["rule"] == MODEL_SHELL.id:
            changes[source, number, None] = risk["advice"], [number]
        if (risk["rule"] == MODEL_SHELL.id or risk.get("_gemini_hook_signature")
                or (compact_launches and risk["rule"] == PROJECT_LAUNCH.id and not risk.get("_scheduled_launch"))):
            target = TARGET.format(number)
            titles.append(compact_project_title(risk, grouped, shared))
            signature = risk.get("_gemini_hook_signature")
            guidance = launch_target(first_launch) if first_launch and number != first_launch else None
            if signature:
                changes[source, number, None] = "Review the I69 startup hook.", [number]
            blocks.append(compact_project_finding(report, risk, target, risks, guidance=guidance,
                                                  shared=shared,
                                                  grouped=grouped, separate=separate, stories=stories))
            continue
        recipe = profile_findings.get(source)
        if recipe is not None and number != recipe and WORKSPACE_PROFILE_ADVICE in step:
            step = step.replace(WORKSPACE_PROFILE_ADVICE, f"Use the {profile_recipe_link(recipe)}.")
            step = step.replace("In either profile, ", "In that profile, ")
        if risk["rule"] in (HIDDEN_INSTRUCTION.id, UNREVIEWED_PROGRAM.id):
            kind = "instruction file"
        elif risk["rule"] == MANAGED_SETTINGS_MODE.id:
            kind = "policy access"
        else:
            kind = "rules entry" if risk["entry"].startswith("rules-") else "setting"
        if risk["rule"] == PROJECT_LAUNCH.id:
            lead, how, step = launch_markdown(risk, number, first_launch, launch_target, risks,
                                              grouped, shared_bypass=compact_launches and not separate)
        elif risk["rule"] == "configured_program":
            lead += launch_links.get(risk["entry"], "")
        warnings = mcp_warnings.get(risk["entry"], ()) if risk["rule"] == "configured_program" else ()
        details, step = mcp_warning_details(warnings, report, step)
        if "_server_warnings" in risk:
            lead, step = server_warning(risk, lead, step)
        headline = re.search(r"^\*\*(.+?)\*\*(?: |$)", lead)
        compact_launch = (compact_scheduled_launch(risk, number, first_launch)
                          or (separate and number != first_launch and risk.get("_alias_repair")))
        titles.append(launch_markdown_heading(risk, compact_launch)
                      if risk["rule"] == PROJECT_LAUNCH.id else headline[1] if headline else lead)
        target = TARGET.format(number)
        lead = titled_lead(titles[-1], lead)
        if source in sandbox_edits and risk["rule"] in ("unrestricted_filesystem", "commands_without_prompts"):
            profile = contexts[source]["full_profile"]
            name = "default_permissions" if profile else "sandbox_mode"
            changes.setdefault((source, name, None), (f"Restrict `{name}`.", []))[1].append(number)
            if risk["rule"] == "unrestricted_filesystem" and not profile:
                reference = f"*What to do:* Use the sandbox change in {finding_link(sandbox_edits[source])}."
                step = " ".join(filter(None, (reference, FULL_ACCESS_CAUTION, risk.get("advice"))))
        elif "_launch_location" not in risk:
            name = risk["entry"].partition(":")[2]
            description = change_description(risk, name)
            if name == "approval_policy" and contexts[source].get("full_access") == "never":
                if contexts[source].get("ai_reviewer"):
                    description += " and `approvals_reviewer`"
                if risk["rule"] == "automatic_tools":
                    description += " for tool requests"
                elif risk["rule"] == "commands_without_prompts":
                    spec = pick_spec(COMMANDS, contexts[source])
                    if spec is COMMANDS["full-profile"]:
                        description += " and `default_permissions`"
                    elif spec is COMMANDS[None] or spec is COMMANDS["read-only-layer"]:
                        description += " and `sandbox_mode`"
                    else:
                        description += " for commands"
            if recipe and number != recipe and profile_recipe_link(recipe) in step:
                description += f" and the {profile_recipe_link(recipe)}"
            _, covered = changes.setdefault((source, name, step), (description, []))
            if covered:
                step = f"*What to do:* See {finding_link(covered[0])}."
            covered.append(number)
        evidence, footer = finding_evidence(report, risk, kind, how, stories, target,
                                           compact_launch, separate and risk["rule"] == PROJECT_LAUNCH.id)
        blocks.append("\n\n".join(filter(None, [
            f"### {target}",
            lead,
            evidence,
            *chalkbadger_data.finding_warning_lines(risk),
            *details,
            step,
            footer])))
    if summary is not None and problems:
        summary.append(summary_line("Codex", lines, "Codex can't load your config file.", "config_problem"))
    elif summary is not None:
        first = min(range(len(risks)), key=lambda i: fix_priority(risks[i]["rule"]), default=None)
        summary.append(summary_line("Codex", lines, titles[first] if risks else "",
                                    risks[first]["rule"] if risks else ""))
    if risks:
        intro.insert(len(intro) if problems else 0, "**What to change**\n\n" + "\n".join(change_lines(changes, len(read) > 1)))
    for paragraph in intro:
        lines += [paragraph, ""]
    if risks:
        for paragraph in findings_list(risks, titles, len(read) > 1, len(gaps), grouped_launches):
            lines += [paragraph, ""]
    lines += [f"## Findings ({finding_count})", ""]
    if risks:
        lines += [note(report, files), "", "\n\n---\n\n".join(blocks), ""]
    else:
        lines += ["No findings to show." if problems else
                  "None of stay-safe's rules matched your settings. That doesn't mean your setup is safe: "
                  "see what stay-safe didn't check and what this report can't see, below.", ""]
    excluded = report.get("ruled_out", [])
    if excluded:
        intro = REQUIREMENTS_RULED_OUT_INTRO if any("requirement" in item for item in excluded) else RULED_OUT_INTRO
        lines += [f"## Ruled out ({len(excluded)})", "", intro, ""]
        lines += [f"- {statement(item, report['catalog'])} *Checked rule `{item['rule']}` · setting `{item['entry']}`*"
                  for item in ordered(excluded)]
        lines.append("")
    lines += [f"## Not checked ({len(gaps)})", ""]
    if gaps:
        lines += [NOT_CHECKED, ""]
        lines += ["\n\n---\n\n".join(gap_blocks(gaps, absent, files, contexts, profile_findings, config_name, report.get("gap_notes", {}))), ""]
    elif problems:
        lines += ["No other checks are outstanding.", ""]
    else:
        lines += ["stay-safe checked every setting it supports in the files it read. "
                  "What this report can't see, below, still applies.", ""]
    if SYSTEM_REQUIREMENTS_SCOPE in report["scope"]:
        lines += ["### System requirements scope", "", SYSTEM_REQUIREMENTS_SCOPE, ""]
    if decisions := report.get("sandbox_decisions"):
        lines += ["## Sandbox decisions", "", SESSION_CHECK, ""]
        for source, answers in decisions.items():
            lines += [f"**Settings in `{files.get(source) or source}`**", *(f"- {answer}" for answer in answers), ""]
    lines += ["## Your setup", "", *local_setup_lines(report), *chalkbadger_data.provenance_lines(report)]
    groups = {}
    network_scope = network_scope_by_source(report["catalog"])
    for entry in report["catalog"]:
        if entry["kind"] in ("instruction file", "project launch", "project hook") or entry["source"] == LOCAL_SETUP:
            continue
        line = setup_line(entry)
        if (entry["name"] == "sandbox_workspace_write.network_access"
                and entry["observations"] == ["false", "workspace-write option"]):
            line += network_scope.get(entry["source"], "")
        group = groups.setdefault(entry["source"], [])
        group.append(line)
        group.extend(chalkbadger_data.server_lines(entry))
    if any("left out" in line for entries in groups.values() for line in entries) \
            or any(entry["kind"] == "saved approval" for entry in report["catalog"]):
        withheld_note = WITHHELD_NOTE
        if any((entry.get("tool") or {}).get("ecosystem") == "remote" for entry in report["catalog"]):
            withheld_note += " The report can show an MCP server's host when it matches the bundled catalog."
        lines += [withheld_note, ""]
    missing = {entry["source"] for entry in report["catalog"] if entry["kind"] in ("configuration file", "rules file")}
    if codex_instructions.PROJECT_TRUST in report["scope"]:
        lines += [codex_instructions.PROJECT_TRUST, ""]
    for source, entries in groups.items():
        lines += [file_heading(source, files, missing), *entries, ""]
    if not groups:
        lines += ["stay-safe found no settings to list.", ""]
    if requirements := report.get("system_requirements"):
        lines.extend(system_requirements_markdown(requirements))
    lines.extend(financial_services.markdown_lines(report, stories))
    lines.extend(mcp_server_withholding_markdown(report))
    if not share_mcp_notice:
        lines.extend(mcp_server_tests_markdown(report))
    lines.pop()
    if instructions := report.get("project_instructions"):
        lines += ["", "## Codex instruction files", "", codex_instructions.SCOPE]
        for key, heading in (("loaded", "Loaded under the checked rules"),
                             ("skipped", "Skipped because a neighboring override takes precedence")):
            if instructions[key]:
                lines += ["", f"### {heading}", "", *(f"- {label}" for label in instructions[key])]
    lines += ["", "## Sources", ""]
    sources = sorted({risk["interpretation_source"] for risk in report["risks"]}, key=str)
    if not risks:
        lines.append("No findings, so there are no rule sources to link.")
    elif None in sources:
        lines.append("Source links are left out because stay-safe couldn't tell which commit it's running from.")
    for meanings in sources:
        if meanings and meanings.endswith(mcp_advisories.INTERPRETATION):
            lines.append(f"- [Local MCP package advisories]({meanings})")
        elif meanings is not None:
            lines.append(f"- [What each Codex setting means, with official evidence]({meanings}) (`harnesses/codex.md`)")
    revision = report["provenance"]["source_revision"]
    lines += ["", "## What this report can't see", "",
              "- Settings you choose in the app or with command-line flags can override your config. "
              "Check how you start Codex. If you select a separate profile file with `--profile`, "
              "that file can override your main config. Run stay-safe with `--config` and the path "
              "to that file to inspect it separately.",
              "- Whether connections work or what Codex allows at runtime. Stay-safe reads your settings from files and doesn't start Codex. "
              "Watch what Codex asks before it acts.",
              "- Private values such as commands, addresses and tokens are left out, but names like `github` are "
              "shown as written: names can identify a project or a person, so check them before sharing."]
    if first_launch and launch_context != "":
        lines.append(f"- {launch_context or launch_access_markdown([report])}")
    if SYSTEM_REQUIREMENTS_SCOPE not in report["scope"]:
        lines.append("- Managed policies are outside this scan.")
    lines.extend(f"- {line}" for line in report["scope"] if line.startswith(GOAL_BUDGET_SCOPE))
    unread = {text.partition(": ")[0] for text in report["inspection_gaps"]
              if re.fullmatch(r"(config|rules)-\d+", text.partition(": ")[0])}
    snapshots = {source for source in groups if not source.endswith(codex_instructions.PROJECT_MCP)}
    if len((snapshots | unread) - missing) > 1:
        lines.append("- These files are read as separate snapshots, not combined: Codex may apply several of them "
                     "together, so a setting in one can change what another allows.")
    guide = source_link(revision, "docs/report.md")
    lines += ["", f"[Full scope of this report]({guide}#full-scope)" if guide
              else "Full scope of this report: see the Full scope section of stay-safe's docs/report.md.",
              "", "---", "",
              f"Made by stay-safe {made_by(report['provenance']) if guide else '(commit unknown)'} · report format "
              f"{report['format_version']} · [Report a problem or suggest an idea]({REPOSITORY}/issues/new/choose)"]
    return "\n".join(lines) + "\n"


INLINE = re.compile(r"`([^`\n]*)`|\[((?:`[^`\n]*`|[^\]`\n])*)\]\((https://[^)\s]*|#(?:codex|claude-code)-configuration-diagnostic|#claude-code-not-assessed|#finding-\d+|#not-checked-\d+|#claude-code-finding-\d+|#claude-code-not-checked|#what-to-change|#your-setup|#claude-code-setup)\)|\*\*|\*")
NUMBERED = re.compile(r"(\d+)\. (.*)")
STYLE = """body { font-family: system-ui, sans-serif; line-height: 1.5; max-width: 52rem; margin: 2rem auto; padding: 0 1rem; }
p, li { overflow-wrap: anywhere; }
code { font-family: ui-monospace, monospace; font-size: 0.95em; }
hr { border: 0; border-top: 1px solid; margin: 1.5rem 0; }"""


def text(value):
    return escape(unescape(value), quote=False)


def inline(line):
    out, open_tags, position = [], [], 0

    def toggle(tag):
        if tag not in open_tags:
            out.append(f"<{tag}>")
            open_tags.append(tag)
            return
        above = open_tags[open_tags.index(tag) + 1:]
        out.extend(f"</{t}>" for t in [*reversed(above), tag])
        del open_tags[open_tags.index(tag):]
        for t in above:
            out.append(f"<{t}>")
            open_tags.append(t)

    for found in INLINE.finditer(line):
        out.append(text(line[position:found.start()]))
        if found[0] == "**":
            toggle("strong")
        elif found[0] == "*":
            toggle("em")
        elif found[0].startswith("`"):
            out.append(f"<code>{escape(found[1], quote=False)}</code>")
        else:
            out.append(f'<a href="{escape(found[3], quote=True)}">{inline(found[2])}</a>')
        position = found.end()
    out.append(text(line[position:]))
    out.extend(f"</{t}>" for t in reversed(open_tags))
    return "".join(out)


def page(report, files=None, text=None, title=None):
    body = []
    text = markdown(report, files, share_script_allowance=False) if text is None else text
    title = title or text.split("\n", 1)[0].removeprefix("# ")
    for block in text.rstrip("\n").split("\n\n"):
        if block.startswith("# "):
            target = f' id="{anchor(block[2:])}"' if report is None else ""
            body.append(f"<h1{target}>{inline(block[2:])}</h1>")
        elif block.startswith("## "):
            body.append(f'<h2 id="{escape(anchor(block[3:]), quote=True)}">{inline(block[3:])}</h2>')
        elif block.startswith("### "):
            body.append(f'<h3 id="{escape(anchor(block[4:]), quote=True)}">{inline(block[4:])}</h3>')
        elif block.startswith(("```json\n", "```sh\n")) and block.endswith("\n```"):
            code = block.partition("\n")[2][:-4]
            body.append(f"<pre><code>{escape(code, quote=False)}</code></pre>")
        elif block == "---":
            body.append("<hr>")
        else:
            runs = []
            for line in block.split("\n"):
                listed = "ul" if line.startswith("- ") else "ol" if NUMBERED.fullmatch(line) else None
                if runs and runs[-1][0] == listed:
                    runs[-1][1].append(line)
                else:
                    runs.append((listed, [line]))
            for listed, lines in runs:
                if listed == "ul":
                    body.append("<ul>\n" + "\n".join(f"<li>{inline(line[2:])}</li>" for line in lines) + "\n</ul>")
                elif listed == "ol":
                    body.append(f'<ol start="{NUMBERED.fullmatch(lines[0])[1]}">\n'
                                + "\n".join(f"<li>{inline(NUMBERED.fullmatch(line)[2])}</li>" for line in lines)
                                + "\n</ol>")
                else:
                    body.append("<p>" + "<br>\n".join(inline(line) for line in lines) + "</p>")
    return ("<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">\n"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>{escape(title, quote=False)}</title>\n<style>\n{STYLE}\n</style>\n</head>\n<body>\n"
            + "\n".join(body) + "\n</body>\n</html>\n")


def plain(report, files=None):
    return plain_markdown(markdown(report, files, share_script_allowance=False))


def plain_markdown(markdown_text):
    def words(line):
        pieces, position = [], 0
        for found in INLINE.finditer(line):
            pieces.append(unescape(line[position:found.start()]))
            if found[1] is not None:
                pieces.append(found[1])
            elif found[2] is not None:
                pieces.append(words(found[2]) + ("" if found[3].startswith("#") else f" ({found[3]})"))
            position = found.end()
        pieces.append(unescape(line[position:]))
        return "".join(pieces)

    lines = []
    fenced = False
    for line in markdown_text.splitlines():
        if line in ("```json", "```sh", "```"):
            fenced = not fenced
            continue
        if fenced:
            lines.append(line)
            continue
        if line == "---":
            continue
        line = line.removeprefix("### ").removeprefix("## ").removeprefix("# ")
        if line.startswith("- "):
            line = "• " + line[2:]
        lines.append(words(line))
    return "\n".join(lines) + "\n"


def sarif_run(report):
    rules, results = {}, []
    for risk in report["risks"]:
        rule = risk["rule"]
        if rule not in rules:
            descriptor = {"id": rule}
            url = source_link(report["provenance"]["source_revision"], f"docs/rules.md#{rule}")
            if url:
                descriptor["helpUri"] = url
            rules[rule] = descriptor
        location = {"logicalLocations": [{"fullyQualifiedName": entry}
                                         for entry in (risk["entry"], *risk.get("related_entries", ()))]}
        fields = ("state_note",)
        if rule in (ACCEPT_EDITS.id, CLAUDE_RELEASE_ADVISORY.id, CLAUDE_STARTUP.id, CODEX_AI_APPROVAL_REVIEWER.id,
                    DELETES.id, FORKED_SKILL_HOOKS.id, MCP_PACKAGE_ADVISORY.id, MCP_READ_ONLY_WARNING.id,
                    PLUGIN_INSTALLS.id, PROJECT_LAUNCH.id, MODEL_SHELL.id, PUSHES.id, *CONFIRMATION_INSTRUCTION_RULES):
            fields += ("advice",)
        else:
            fields = ("workspace_trust", *fields)
        if (risk.get("_project_proxy") or "_web_group" in risk or risk.get("_keychain") or rule in ("file_grant", "read_tool_env")
                or risk.get("_gemini_hook_signature") or (risk.get("_github_token") and risk.get("_managed_advice"))
                or risk.get("_include_mode_advice") or risk.get("_login_advice") or risk.get("_possible_import") or risk.get("_broad_launcher")):
            fields += ("advice",)
        if risk["entry"] in report.get("_hooks", {}):
            fields += ("check", "_hook_ask_advice")
        message = " ".join(filter(None, (risk.get("title"), risk["explanation"], *export_notes(risk),
                                           *(risk[key] for key in fields if key in risk))))
        if "_block" in risk:
            message += " " + risk["_block"]
        if warning := risk.get("_skill_warning"):
            source = risk["_skill_source"]
            if source not in warning:
                warning = f"{source} {warning}"
            message += f" {warning}"
            if url := report["incident_links"].get(SKILL_INCIDENT):
                message += f" {url}"
        messages = {"text": message}
        if warning_lines := chalkbadger_data.finding_warning_lines(risk):
            literal_message = re.sub(r"[^\w\s]", lambda match: f"&#{ord(match[0])};", message)
            messages["markdown"] = "\n\n".join([literal_message, *warning_lines])
            messages["text"] = "\n\n".join([message, *chalkbadger_data.finding_warning_lines(risk, markdown=False)])
        properties = {"incidents": list(risk["incidents"])}
        if "decision_for" in risk and rule == "commands_without_prompts":
            source = risk["entry"].partition(":")[0]
            properties.update(decision=risk["decision"], decisionFor=risk["decision_for"],
                              sandboxDecisions=report["sandbox_decisions"][source], sessionCheck=SESSION_CHECK)
        elif "decision" in risk:
            properties["decision"] = risk["decision"]
            if check := risk.get("_who_check"):
                properties["decisionCheck"] = check[0]
        results.append({"ruleId": rule, "level": "warning", "message": messages,
                        "locations": [location], "properties": properties})
    for item in report.get("selected_file", ()):
        rules.setdefault(SELECTED_FILE.id, {"id": SELECTED_FILE.id, **(
            {"helpUri": url} if (url := source_link(report["provenance"]["source_revision"],
                                                    f"docs/rules.md#{SELECTED_FILE.id}")) else {})})
        results.append({"ruleId": SELECTED_FILE.id, "level": "note", "message": {"text": item["summary"]},
                        "properties": {key: item[key] for key in ("agent", "source", "read", "send", "decision",
                                                                  "provider", "tool", "rule", "provider_check")
                                       if key in item}})
    for item in report.get("other_projects", ()):
        rules.setdefault(OTHER_PROJECTS.id, {"id": OTHER_PROJECTS.id, **(
            {"helpUri": url} if (url := source_link(report["provenance"]["source_revision"],
                                                    f"docs/rules.md#{OTHER_PROJECTS.id}")) else {})})
        results.append({"ruleId": OTHER_PROJECTS.id, "level": "note", "message": {"text": item["summary"]},
                        "properties": {key: item[key] for key in ("agent", "source", "project", "commands", "file_tools")
                                       if key in item}})
    notes = report.get("gap_notes", {})
    notifications = [{"level": "warning", "message": {"text": gap + (" " + notes[gap] if gap in notes else "")}}
                     for gap in report["inspection_gaps"]]
    if advice := report.get("_local_copy_advice"):
        notifications.append({"level": "note", "message": {"text": advice["text"]}})
    if note := report.get("project_settings_note"):
        notifications.append({"level": "note", "message": {"text": note["message"]}})
    if posting := report.get("search_posting"):
        notifications.append({"level": "note", "message": {"text": " ".join(posting)}})
    bash_asks = {}
    for entry in report["catalog"]:
        if entry["kind"] == "setup note" and entry.get("name") == "bash-ask":
            bash_asks[entry["source"]] = entry["observations"][0]
            continue
        if request := entry.get("workspace_root_request"):
            notifications.append({"level": "note", "message": {"text": f"{entry['id']}: {request}"}})
        if entry["kind"] == "setup note":
            notifications.append({"level": "note", "message": {
                "text": f"{entry['source']}: {entry['observations'][0]}"}})
    driver = {"name": "stay-safe", "rules": list(rules.values())}
    properties = {}
    if account := account_scope(report):
        properties["accountScope"] = account
    if skill_note := report.get("_skill_note"):
        properties["skillApprovals"] = skill_note
    if expected := report.get("expected_repository"):
        properties["expectedRepository"] = expected
    if scope := report.get("_startup_scope"):
        properties["startupScope"] = scope
    if LAUNCH_ACCESS in report.get("scope", ()):
        properties["projectLaunchScope"] = LAUNCH_ACCESS
    if status := report.get("launcher_version_status"):
        properties["launcherVersionStatus"] = status
    if note := report.get("launcher_version_note"):
        properties["launcherVersionNote"] = note
    if notes := report.get("_protection_notes"):
        properties["protectionScope"] = notes
    if launcher_notes := report.get("_launcher_notes"):
        properties["launcherNotes"] = launcher_notes
    if bash_asks:
        properties["autoModeBashAsks"] = bash_asks
    if script_scope := report.get("auto_mode_script_scope"):
        properties["autoModeScriptScope"] = script_scope
    return {
        **({"properties": properties} if properties else {}),
        "tool": {"driver": driver},
        "automationDetails": {"id": report["harness"]},
        "invocations": [{"executionSuccessful": not report["inspection_gaps"], "toolExecutionNotifications": notifications}],
        "results": results,
    }


def sarif(reports):
    return json.dumps({"version": "2.1.0", "runs": [sarif_run(report) for report in reports]}, indent=2) + "\n"


def export_notes(risk):
    return risk.get("_export_notes", risk.get("_conditions", ()))

def public(report):
    result = {key: value for key, value in report.items() if not key.startswith("_")}
    if gap := report.get("_cloud_load_gap"):
        notes = result["gap_notes"] = dict(report["gap_notes"])
        diagnosis, caveat, limits = gap.partition(" " + PROJECT_CLOUD_NOTE)
        notes[diagnosis] = (caveat + limits).strip() + " " + notes.pop(gap)
        result["inspection_gaps"] = [diagnosis if item == gap else item for item in report["inspection_gaps"]]
    result["risks"] = [
        {**{key: value for key, value in risk.items() if not key.startswith("_")},
         **({"decision_check": risk["_who_check"][0]} if "_who_check" in risk else {}),
         "explanation": "\n\n".join([
             " ".join(filter(None, (risk["explanation"], *export_notes(risk), risk.get("_skill_warning")))),
             *chalkbadger_data.finding_warning_lines(risk),
         ])}
        for risk in report["risks"]
    ]
    for risk, item in zip(report["risks"], result["risks"]):
        if note := risk.get("_github_token"):
            item["credential_warning"] = note
            item["explanation"] = item["explanation"].replace(" " + note, "", 1)
    return result


def render(report, format_name="markdown", files=None):
    if format_name == "sarif":
        return sarif([report])
    if format_name == "json":
        return json.dumps(public(report), ensure_ascii=True, indent=2) + "\n"
    if format_name == "plain":
        return plain(report, files)
    if format_name == "html":
        return page(report, files)
    return markdown(report, files)


def render_all(runs, format_name="markdown"):
    if format_name == "sarif":
        return sarif(report for report, _ in runs)
    if len(runs) == 1:
        report, files = runs[0]
        if format_name == "json" or not expected_repo.result_line(report):
            return render(report, format_name, files)
        text = expected_repo.with_result(markdown(report, files, share_script_allowance=format_name == "markdown"), report)
        return page(report, files, text=text) if format_name == "html" else plain_markdown(text) if format_name == "plain" else text
    if format_name == "json":
        return json.dumps({"reports": [public(report) for report, _ in runs]}, ensure_ascii=True, indent=2) + "\n"
    summary, sections = [], []
    stories = {financial_services.KEY: names} if (names := financial_services.combined(r for r, _ in runs)) else {}
    include_launch_context = True
    for report, files in runs:
        stories.pop(GEMINI_HOOK_CONDITION, None)
        context = ""
        if include_launch_context and LAUNCH_ACCESS in report.get("scope", ()):
            context = launch_access_markdown([snapshot for snapshot, _ in runs])
            include_launch_context = False
        share_notice = (any(entry["source"].endswith(codex_instructions.PROJECT_MCP) for entry in report["catalog"])
                        and any(other is not report and other.get("mcp_server_tests") == report.get("mcp_server_tests")
                                for other, _ in runs))
        sections.append(markdown(report, files, launch_context=context, summary=summary, stories=stories,
                                 share_mcp_notice=share_notice,
                                 share_script_allowance=format_name == "markdown"))
    if sections:
        sections[0] = expected_repo.paragraph(runs[0][0]) + sections[0]
    notice = "".join(advice["opening"] for report, _ in runs if (advice := report.get("_local_copy_advice")))
    posting = "".join(" ".join(report["search_posting"]) + "\n\n" for report, _ in runs if report.get("search_posting"))
    text = notice + combined_opening(summary) + posting + "\n".join(sections)
    if format_name == "html":
        return page(None, text=text, title=" and ".join(report["harness"] for report, _ in runs)
                    + " configuration diagnostic")
    if format_name == "plain":
        return plain_markdown(text)
    return text
