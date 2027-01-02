import os
import re

from . import approval_decision, claude
from .provenance import REPOSITORY, source_link
from .claude import (
    PROJECT_BYPASS_END, DOTTED, ALLOW_WRITE, BYPASS_DISABLE_INVALID, COLON_TEXT, DISABLE_AUTO_GAP, ENV_READ, ENV_SCRUB, MISSING_FILE_MODE,
    PR_COMMAND, PROCESS_COMMANDS, PUSH_COMMAND, SCRUB_KEEPS, UNCERTAIN_BASH, UNCERTAIN_BASH_DENY, UNCERTAIN_POWERSHELL,
    WEB_TOOLS,
)
from .rules import (
    AUTO_BASH_APPROVAL, AUTO_BASH_CLASSIFIER, FALLBACK, GLOBAL_INSTRUCTIONS, HOSTS, INSTRUCTED_DATABASE, INSTRUCTED_DELETES,
    INSTRUCTED_COMMITS, INSTRUCTED_CONFIRMATION, INSTRUCTED_EDITS, INSTRUCTED_ENV_READS, INSTRUCTED_NETWORK,
    INSTRUCTED_PR_APPROVAL, INSTRUCTED_PUSHES, PEERS, PLUGIN_INSTALLS,
    PROCESSES, PUSHES, READ_TOOL_ENV,
)
from .claude_report_connections import bypass_turned_off, FLAG_BYPASS
from .claude_report_context import (
    ALLOW_READ_REPAIR, ALLOW_WRITE_REPAIR, AUTO_START, BUILT_IN_MODE, CHECK_MODE, CHOOSE_MODE,
    DATABASE_COMMAND_SCOPE, DATABASE_MCP_SCOPE, DEFAULT_USER_SETTINGS_LOCATION, from_mcp_file, LOCAL_GAPS,
    MISSING_FILE_AUTO, MODE_OMITTED, PEER_ACTIONS, PROJECT_FOLDER_GAP, SELECTED_START_LIMIT, series,
)
from .claude_report_finding_text import (
    AUTO_START_CHECK, blocked_allowance, blocked_elsewhere, READ_CHECKS, READ_INCIDENTS,
    INSTRUCTION_WHY, READ_MODES, READ_SANDBOX_CHECK, read_what, read_why, READS, RETRIED_WRITES,
    scope, SCOPED_DENY, SELECTED_READ_CHECK, WHY,
)
from .claude_report_sandbox import (
    bash_write_fixes, FILES_ON, known_sandbox_snapshots, READ_EXCEPTION_ADVICE,
    sandbox_setting, sandbox_switch_edit, unread_settings,
    TURN_ON, unsandboxed, whole_bash_deny,
)


AUTO_CONDITION = f"In auto mode, {AUTO_BASH_APPROVAL}."


def process_risks(entry, sources, competing_rules, managed_only=False, managed_commands=()):
    covered = set(managed_commands)
    if not managed_only:
        for source in sources:
            if source in competing_rules:
                covered.update(competing_rules[source][2])
    edits = [f"Bash({name} *)" for name in PROCESS_COMMANDS if name not in covered]
    ask = "kill" not in covered
    if not edits and not ask:
        return []
    change = ("source", "permissions.deny", edits) if edits else ("source", "permissions.ask", ["Bash(kill *)"])
    deny = f"Add {series([f'`{edit}`' for edit in edits], ' and ')} to `permissions.deny`. " if edits else ""
    review = "Add `Bash(kill *)` to `permissions.ask` for review. " if ask else ""
    advice = (f"{deny}{review}{claude.BASH_COMMAND_SPELLING} "
              "these rules can't see commands inside a script or prevent a program from stopping other processes itself.")
    if managed_only:
        advice = "Ask your administrator to update managed rules. " + advice
    return [{"rule": PROCESSES.id, "entry": entry, "incidents": list(PROCESSES.incidents),
             "title": "Claude can stop your programs or end your desktop session.",
             "explanation": "A cleanup command outside the Bash sandbox can stop programs it didn't start without asking.",
             "_mode": "auto", "_conditions": (AUTO_CONDITION,),
             "advice": advice,
             "_include_mode_advice": True, "_managed_advice": bool(managed_only),
             "_process_ask": ask, "_process_deny": bool(edits),
             "_permission_change": change}]


RELEASE_EXPLANATION = f"In auto mode, {AUTO_BASH_CLASSIFIER}, decides whether Claude can publish a release."


def push_title(commands):
    actions = []
    if PUSH_COMMAND in commands:
        actions.append("push to any branch (including the default branch)")
    if PR_COMMAND in commands:
        action = "open pull requests"
        if claude.MERGE_COMMAND in commands:
            action += " or try merging them"
        actions.append(action)
    elif claude.MERGE_COMMAND in commands:
        actions.append("try merging pull requests")
    if claude.RELEASE_COMMAND in commands:
        actions.append("try publishing releases")
    return f"Claude can {series(actions, ' and ')}."


PUSH_LIMIT = ("A plain push can use the current branch or configured destination. A leading `+` in a refspec can force an update. "
              "Other pushes may run via other spellings, scripts or `gh api`.")


class FeaturePushes:
    def __init__(self, push_denies, managed_only):
        self.push_denies = push_denies
        self.managed_only = managed_only
        self.notes = []
        self.push_finding = None
        self.remaining_asks = {}
        self.global_instructions = []

    def add_branch_check(self, revision):
        path = "docs/rules.md#check-github-branch-rules"
        url = source_link(revision, path) or f"{REPOSITORY}/blob/main/{path}"
        link = f" [Check GitHub’s rules for your default branch]({url})."
        if self.push_finding:
            self.push_finding["advice"] += link
            if "_change_outcome" in self.push_finding:
                self.push_finding["_change_outcome"] += link
        elif self.notes:
            self.notes[0]["observations"][0] += link

    def check(self, entry, sources, covered):
        if PUSH_COMMAND in covered or self.managed_only:
            return ""
        denied = set().union(*(self.push_denies.get(source, ()) for source in sources))
        branches = [name for name, rules in claude.BRANCH_PUSH_RULES.items() if denied.issuperset(rules)]
        missing = [f"`{rule}`" for rule in claude.FORCE_PUSH_RULES if rule not in denied]
        if not branches:
            pairs = [rules for rules in claude.BRANCH_PUSH_RULES.values() if denied.intersection(rules)]
            if pairs:
                missing.append(" or ".join(f"`{rule}`" for rules in pairs for rule in rules if rule not in denied))
            else:
                missing.append("both destination patterns for main or master")
        steps = [f"Deny {series(missing, ' and ')}."] if missing else []
        if claude.MERGE_COMMAND not in covered:
            steps.append("Ask before or deny `gh pr merge`.")
        if steps:
            return f"Or let Claude push feature branches (see the recipe in the rule link). {' '.join(steps)} {PUSH_LIMIT}"
        merge = "deny" if claude.MERGE_COMMAND in denied else "ask before"
        creation = "" if PR_COMMAND in covered else " Claude may still open pull requests."
        note = (f"Feature pushes remain possible. When these settings apply, the rules deny matching force flags and explicit "
                f"pushes to {series(branches, ' and ')} and {merge} `gh pr merge` as written.{creation} {PUSH_LIMIT}")
        source = entry.partition(":")[0]
        self.notes.append({"id": f"{source}:feature-pushes", "source": source, "name": "feature-pushes",
                           "kind": "setup note", "observations": [note], "facts": {}})
        return None


def sharing_commands(entry, sources, competing_rules, feature_pushes):
    covered = set()
    for source in sources:
        covered.update(competing_rules.get(source, ((), (), ()))[2])
    choice = feature_pushes.check(entry, sources, covered)
    commands = claude.AUTO_MODE_COMMANDS[PUSHES]
    if choice is None:
        commands = {claude.RELEASE_COMMAND: commands[claude.RELEASE_COMMAND]}
    missing = tuple(command for command in commands if command not in covered)
    extra = claude.option_asks([PUSH_COMMAND], covered) if choice is not None else []
    if "npm publish" not in covered:
        extra.append("Bash(npm publish *)")
    extra.extend(claude.option_asks(["npm publish"], covered))
    return covered, choice, missing, extra


def auto_mode_command_risks(entry, sources, competing_rules, feature_pushes, *, can_run_unsandboxed):
    covered, choice, sharing, extra = sharing_commands(entry, sources, competing_rules, feature_pushes)
    risks = []
    for rule, commands in claude.AUTO_MODE_COMMANDS.items():
        if rule == PLUGIN_INSTALLS and not can_run_unsandboxed:
            continue
        missing = sharing if rule == PUSHES else tuple(command for command in commands if command not in covered)
        if rule == PLUGIN_INSTALLS and claude.PLUGIN_COMMAND_ALIAS not in covered:
            missing = tuple(commands)
        if not missing:
            if rule == PUSHES and extra and not feature_pushes.managed_only:
                feature_pushes.remaining_asks[entry.partition(":")[0]] = extra
            continue
        wildcard = "*" if rule == PLUGIN_INSTALLS else " *"
        edits = [f"Bash({command}{wildcard})" for command in missing]
        rules = series([f"`{edit}`" for edit in edits], " and ")
        asks = series([commands[command][1] for command in missing], " and ")
        alternatives = [limit.removesuffix(",") for command in missing if (limit := commands[command][2])]
        if rule == PUSHES:
            if PUSH_COMMAND in missing:
                alternatives[0] = "a push written another way, including from a script or a git alias"
            github_actions = [commands[command][0] for command in missing if command != PUSH_COMMAND]
            if github_actions:
                alternatives.append(f"{series(github_actions, ' or ')} another way, such as with `gh api` or from a script")
        limits = series(alternatives, ", or ")
        outcome = f"Claude Code normally asks before {asks}. {claude.BASH_COMMAND_SPELLING} {limits}, won't trigger the prompt."
        if rule == PUSHES and choice:
            outcome += " " + choice
        advice = f"Add {rules} to `permissions.ask` so {outcome}"
        if rule == PUSHES and extra:
            edits.extend(extra)
            advice += " Also add " + series([f"`{item}`" for item in extra], " and ") + " to `permissions.ask`."
            if any(item.startswith("Bash(npm ") for item in extra):
                outcome += " " + claude.PUBLISH_NOTE
                advice += " " + claude.PUBLISH_NOTE
        title, _, explanation = rule.explanation.partition(". ")
        title = title.rstrip(".") + "."
        incidents = list(rule.incidents)
        conditions = ()
        if rule == PUSHES:
            push_commands = tuple(command for command in missing if command != claude.RELEASE_COMMAND)
            if push_commands:
                title = push_title(missing)
                actions = []
                if PUSH_COMMAND in missing:
                    actions.append("push")
                if PR_COMMAND in missing:
                    actions.append("open pull requests")
                details = []
                if actions:
                    details.append(f"Claude can {series(actions, ' and ')} in your working repository without asking.")
                if claude.MERGE_COMMAND in missing:
                    gated = "`gh pr merge`"
                    if claude.RELEASE_COMMAND in missing:
                        gated += " or `gh release create`"
                    details.append(f"In auto mode, a classifier can approve {gated} without asking. "
                                   "Merging changes the shared branch.")
                elif claude.RELEASE_COMMAND in missing:
                    details.append(RELEASE_EXPLANATION)
                if actions:
                    details.append(WHY[rule.id])
                explanation = " ".join(details)
                conditions = (AUTO_CONDITION,)
                if push_commands == (claude.MERGE_COMMAND,):
                    incidents = ["I64"]
            else:
                title = "Claude can publish a release if the classifier approves."
                explanation = "Publishing a release puts it in front of other people."
                conditions = (RELEASE_EXPLANATION,)
                incidents = []
        elif rule == claude.DELETES:
            title = "Bash can delete files in your working folder even with the sandbox on."
            explanation = WHY[rule.id]
            conditions = (AUTO_CONDITION,)
        if rule == PUSHES and feature_pushes.managed_only:
            commands_to_review = series([f"`{command}`" for command in missing], " and ")
            advice = (f"Ask your administrator to set managed permission rules for {commands_to_review}. "
                      "The managed policy excludes local permission rules.")
            change = {"_managed_advice": True}
        else:
            change = {"_change_outcome": outcome, "_permission_change": ("source", "permissions.ask", edits)}
        risks.append({"rule": rule.id, "entry": entry, "incidents": incidents,
                      "title": title, "explanation": explanation, "advice": advice, "_mode": "auto",
                      "_conditions": conditions, **change})
        if rule == PUSHES and push_commands and feature_pushes.push_finding is None:
            feature_pushes.push_finding = risks[-1]
    return risks


def bash_ask_notes(auto_sources, discovered, readers, changes, managed_only, risks):
    for source in auto_sources[:1] if discovered else auto_sources:
        configured = any(reader.bash_asks for name, reader in readers.items()
                         if (discovered or name == source) and (not managed_only or reader.scope == "managed"))
        suggested = any(edit["setting"] == "permissions.ask" and (discovered or edit["file"] == source)
                        and any(rule == "Bash" or rule.startswith("Bash(") for rule in edit["rules"]) for edit in changes["edits"])
        process_ask = any(risk.get("_process_ask") and (discovered or risk["entry"].startswith(source + ":"))
                          for risk in risks)
        if configured or suggested or process_ask:
            note = ("Bash ask rules normally prompt in the main session. A Claude Code 2.1.352 user reported "
                    "a background subagent skipped a matching prompt in auto mode (unverified). "
                    "For review, leave auto mode and check session prompts. To block a command, use a matching "
                    "`permissions.deny` rule.")
            yield {"id": f"{source}:bash-ask", "source": source, "name": "bash-ask",
                   "kind": "setup note", "observations": [note], "facts": {}}


def global_instruction_risks(entry, sources, competing_rules, mode=None, *, version_reported=False, covered=None,
                             managed_only=False):
    custom_dir = bool(os.environ.get("CLAUDE_CONFIG_DIR"))
    if not managed_only and any(competing_rules[source][2].intersection(claude.GLOBAL_INSTRUCTION_RULES)
           for source in sources if source in competing_rules):
        if covered is not None:
            covered.append((entry, tuple(sources)))
        return []
    path = "$CLAUDE_CONFIG_DIR/CLAUDE.md" if custom_dir else claude.GLOBAL_INSTRUCTION_PATH
    ask = "Edit" if custom_dir else f"Edit({path})"
    prompt = "every file edit" if custom_dir else "Claude edits this file"
    outcome = f"to ask before {prompt}. Bash commands that run outside the sandbox can still change the file."
    advice = f"Add `{ask}` to `permissions.ask` in your user settings {outcome}"
    change = {"_change_outcome": outcome, "_permission_change": ("user", "permissions.ask", [ask])}
    if managed_only:
        advice = (f"Ask your administrator to add `{ask}` to managed `permissions.ask` {outcome} "
                  "The managed policy excludes local permission rules.")
        change = {"_managed_advice": True}
    built_in = " in built-in auto mode" if mode is None else ""
    title = f"Claude can rewrite `{path}` without asking{built_in}."
    explanation = "Changing your global instructions can shape what later sessions follow as your instructions."
    if mode is None and not version_reported:
        explanation += f" {AUTO_START_CHECK}"
    return [{"rule": GLOBAL_INSTRUCTIONS.id, "entry": entry, "incidents": list(GLOBAL_INSTRUCTIONS.incidents),
             "title": title, "explanation": explanation, "advice": advice, "_mode": mode or "auto",
             "_export_notes": (READ_MODES[mode],) if mode else (),
             **change}]


NO_PUSH_INSTRUCTION = "no instruction not to push recognized"


COMMAND_INSTRUCTIONS = {
    "push": (INSTRUCTED_PUSHES, PUSH_COMMAND, "each push, including a force push,",
             claude.AUTO_MODE_COMMANDS[PUSHES][PUSH_COMMAND][2]),
    "commit": (INSTRUCTED_COMMITS, claude.COMMIT_COMMAND, "each commit", "a commit through an alias or from a script"),
    "pr-approval": (INSTRUCTED_PR_APPROVAL, claude.PR_REVIEW_COMMAND, "reviewing a pull request through that command",
                    "an approval through an alias or from a script"),
}


def instruction_risks(files, entries, competing_rules, mode_note, auto):
    asks = "normally asks" if auto else "asks"
    modes = "" if auto else " in every permission mode"
    covered = set().union(*(rules[2] for rules in competing_rules.values()))
    missing_tools = [tool for tool in ("Bash", "Edit") if covered.isdisjoint((tool, f"{tool}(*)"))]
    risks = []
    for source, name in files.items():
        for key, (rule, command, action, limit) in COMMAND_INSTRUCTIONS.items():
            entry = f"{source}:{key}"
            if command in covered or entry not in entries:
                continue
            kind = entries[entry]["facts"][f"{key}_instruction"]
            if not kind:
                continue
            ask = f"Bash({command} *)"
            advice = (f"Add `{ask}` to `permissions.ask` so Claude Code {asks} before {action}"
                      f"{modes}. {claude.BASH_COMMAND_SPELLING} {limit} won't trigger the prompt.")
            explanation = f"`{name}` asks Claude not to {kind}. Stay-safe found no setting that enforces it."
            if key != "push":
                why = (f", and stay-safe recognized no `permissions.ask` or `permissions.deny` rule covering "
                       f"`{command}` in the settings it read.")
                explanation += " " + INSTRUCTION_WHY.format(why)
            risks.append({"rule": rule.id, "entry": entry, "incidents": list(rule.incidents),
                          "title": f"Claude may still {kind} despite your instruction.", "explanation": explanation,
                          "advice": advice, "_permission_change": ("project", "permissions.ask", [ask])})
        entry = f"{source}:confirmation"
        if mode_note and missing_tools and entry in entries:
            rules = series([f"`{tool}`" for tool in missing_tools], " and ")
            actions = {"Bash": "Bash commands", "Edit": "file edits"}
            prompts = series([actions[tool] for tool in missing_tools], " and ")
            risks.append({"rule": INSTRUCTED_CONFIRMATION.id, "entry": entry,
                          "incidents": list(INSTRUCTED_CONFIRMATION.incidents),
                          "title": "Claude may still act without waiting despite your instruction.",
                          "explanation": (f"`{name}` asks Claude to wait for confirmation before acting. "
                                          f"{mode_note} "
                                          + INSTRUCTION_WHY.format(".")),
                          "advice": f"Add {rules} to `permissions.ask` so Claude Code {asks} before {prompts}.",
                          "_permission_change": ("project", "permissions.ask", missing_tools)})
    return risks


def confirmation_mode(entries, scopes, gaps, discovered_auto, auto_surface, release):
    for scope in ("project", "user"):
        entry = next((entries[f"{source}:permissions.defaultMode"]
                      for source, setting_scope in scopes.items() if setting_scope == scope
                      and f"{source}:permissions.defaultMode" in entries), None)
        if entry is None or entry["observations"] == ["absent"]:
            continue
        mode, *notes = entry["observations"]
        if notes or scope == "project" and mode == "bypassPermissions":
            return None
        if scope == "project" and mode == "auto":
            break
        if mode == "auto" and any(gap.endswith(": " + DISABLE_AUTO_GAP) for gap in gaps):
            return None
        if mode == "bypassPermissions" and bypass_turned_off(entries, scopes):
            return None
        if mode in ("auto", "acceptEdits", "bypassPermissions"):
            return f"The configured `{mode}` mode can skip prompts."
        if scope == "user":
            return None
        break
    if discovered_auto:
        surface = " in VS Code" if auto_surface else ""
        note = f"Claude can skip prompts in built-in auto mode{surface}."
        return note if release else f"{note} {AUTO_START_CHECK}"
    return None


def database_instruction_risks(files, entries, competing_rules, unread, settings_file_read):
    if any(rules[2].intersection((*claude.DATABASE_CLIENTS, claude.DATABASE_MCP_TOOL))
           for rules in competing_rules.values()):
        return []
    scope = f"{DATABASE_COMMAND_SCOPE} in Bash or {DATABASE_MCP_SCOPE}"
    permission_lists = "`permissions.ask` and `permissions.deny`"
    if unread:
        names = series([f"`{name}`" for name in unread], " and ")
        detail = (f" stay-safe couldn't confirm whether there is an ask or deny rule for {scope}, "
                  f"because it didn't read {names}.")
        advice = f"Check {permission_lists} in {names} yourself."
    else:
        detail = ""
        if settings_file_read:
            detail = (f" stay-safe recognized no `permissions.ask` or `permissions.deny` rule for {scope} "
                      "in the settings it read.")
        advice = ("If your project uses psql, add `Bash(psql *)` to `permissions.ask` to ask before direct psql "
                  "commands. For mysql or sqlite3, use `Bash(mysql *)` or `Bash(sqlite3 *)` for that client. "
                  "For an MCP tool named `execute_sql`, use its full tool name, `mcp__<server>__execute_sql`. "
                  "Each rule covers calls that match it. The scan leaves your project's other database tools "
                  "and connections unchecked.")
    return [{"rule": INSTRUCTED_DATABASE.id, "entry": f"{source}:database",
             "incidents": list(INSTRUCTED_DATABASE.incidents),
             "title": "Claude may still make direct database changes despite your instruction.",
             "explanation": f"The restriction comes from `{name}`.{detail}",
             "advice": advice}
            for source, name in files.items() if entries[f"{source}:database"]["facts"]["instruction"]]


ENV_INSTRUCTION = "asks Claude not to read `.env` files"
ENV_UNSURE = "couldn't confirm"
ENV_OBSERVED = "asks Claude not to read .env files"
NO_ENV_OBSERVED = "no instruction not to read .env files recognized"
ENV_LINES = {ENV_OBSERVED: ENV_INSTRUCTION, NO_ENV_OBSERVED: "no instruction not to read `.env` files recognized"}
ENV_RULE_ADVICE = (f"Add `{ENV_READ}` to `permissions.deny` in the project's `.claude/settings.json` "
                   "to block Claude's file tools and sandboxed commands.")


def env_sandbox_advice(sandbox_on, status, denied, exception):
    steps = []
    if exception:
        steps.append(READ_EXCEPTION_ADVICE)
    elif status == "project_pattern":
        steps.append("Rename the folder containing a wildcard, then rescan to check the project block.")
    elif not denied or status in ("open", "disabled_open"):
        if not claude.project_wildcard_limit():
            steps.append(ENV_RULE_ADVICE)
        else:
            steps.append("Use a project folder with a fixed path below the filesystem root before adding "
                         "a wildcard read block.")
    if not sandbox_on:
        steps.append("Set `sandbox.enabled` to `true`.")
    if status in ("disabled", "disabled_open"):
        steps.append("Remove `sandbox.filesystem.disabled` to restore file limits.")
    if status == "invalid_allow":
        steps.append(ALLOW_READ_REPAIR)
    if status == "reopened":
        steps.append("Remove or narrow the `sandbox.filesystem.allowRead` entry that re-opens project `.env` files.")
    if status == "allow":
        steps.append("`sandbox.filesystem.allowRead` has an entry stay-safe can't place. Remove or narrow it "
                     "if it re-opens project `.env` files.")
    return " ".join(steps)


def project_env_details(check, label):
    rules = [f"Read(**/{name})" for name in check.names]
    nested = ""
    if check.nested:
        nested = ", including one in a subfolder" if check.count > 1 else " in a subfolder"
    if check.many:
        rules = ([ENV_READ] if ".env" in check.names else []) + ["Read(**/.env.*)"]
        description = f"{check.count} files"
    elif check.names == [".env"] and not check.other:
        description = f"{check.count} {label} file{'s' if check.count != 1 else ''}"
    else:
        items = [f"`{name}`" for name in check.names]
        if check.other:
            rules.append("Read(**/.env.*)")
            wording = "file whose name is" if check.other == 1 else "files whose names are"
            items.append(f"{check.other} `.env.*` {wording} left out here")
            if check.nested:
                nested = ". One is in a subfolder" if check.count > 1 else ". It is in a subfolder"
        description = series(items)
    explanation = f"Found {description}{nested}."
    if check.uncertain:
        count = len(check.uncertain)
        if count <= 3 and ".env.*" not in check.uncertain:
            subject = series([f"`{name}`" for name in sorted(set(check.uncertain))])
        else:
            subject = f"{count} more file{'s' if count != 1 else ''}"
        explanation += f" Stay-safe {ENV_UNSURE} coverage for {subject}."
    return explanation, rules


def read_tool_risks(files, sources_read, entries, gaps, readers, scopes, resolution, check=None):
    from .claude_web import permission_layers, strings, table

    managed_only = resolution and resolution.lock_source(claude.MANAGED_PERMISSION_RULES)
    found = check and check.count
    covered = check and check.covered
    snapshots = [list(files or {})] if files or check else [[source] for source in sources_read]
    for sources in snapshots:
        enabled, source = sandbox_setting("enabled", sources, entries, gaps)
        if not found and enabled != "true":
            continue
        _, settings, _ = permission_layers(readers, scopes, resolution, None if files else source)
        denies, asks = set(), set()
        for data in settings:
            permissions = table(data.get("permissions"))
            for key, paths in (("deny", denies), ("ask", asks)):
                rules = strings(permissions.get(key))
                exception = claude.last_read_exception(rules)
                for position, rule in enumerate(rules, 1):
                    if (match := claude.RULE.fullmatch(rule)) and match[1] == "Read":
                        if not claude.superseded_read(match[2], position, exception):
                            paths.add(match[2])
        read_paths = denies | asks
        if covered or not check and read_paths.intersection(claude.ENV_READ_DENIES):
            continue
        title = "Claude's Read tool can open `.env` without asking."
        explanation = READ_TOOL_ENV.explanation
        if not check and any(".env" in path or not path.strip("./*~") for path in read_paths if not path.startswith("!")):
            title = f"Stay-safe {ENV_UNSURE} whether a `Read` rule covers `.env` files."
            explanation = "The Bash sandbox and `.gitignore` don't limit Claude's Read tool."
        present = {key: name for key, name in (files or {}).items()
                   if entries.get(f"{key}:settings", {}).get("observations") != ["absent"]}
        unread = unread_settings(present, gaps, sources_read)
        if check and PROJECT_FOLDER_GAP in gaps and ".claude/settings.json" not in unread:
            unread.append(".claude/settings.json")
        if resolution and resolution.uncertain:
            unread.append("managed settings")
        label = check.label() if found else "`.env`"
        rules = [ENV_READ]
        if found:
            title = f"Claude can read this project's {label} without asking."
            explanation, rules = project_env_details(check, label)
        if check and (covered is None or unread):
            subject = label if label.endswith(" files") else label + " files"
            title = f"Stay-safe {ENV_UNSURE} whether a `Read` rule covers {subject}."
            if covered is None:
                explanation += " A `Read` pattern or exception is unclear."
        if check and check.partial:
            explanation += " " + check.partial
        if unread:
            explanation += " Stay-safe didn't read " + series(unread) + "."
        advice = "Ask your administrator to add" if managed_only else "In project settings, add"
        advice += " " + series([f"`{rule}`" for rule in rules]) + " to `permissions.deny`."
        if "Read(**/.env.*)" in rules:
            advice += " It also blocks `.env.example`."
        missing = [f"Read({path})" for path in claude.HOME_READS if path not in denies and "~/**" not in denies]
        yield {"rule": READ_TOOL_ENV.id, "entry": "project:env" if found else f"{source}:sandbox.enabled", "incidents": list(READ_TOOL_ENV.incidents),
               "_home_denies": [] if found else missing, "title": title, "_env_label": label,
               "_env_absent": bool(check and not found and not check.partial),
               "explanation": explanation, "advice": advice}


def env_instruction_risks(files, entries, competing_rules, sandbox_on, status, unread):
    denied = any(ENV_READ in rules[2] for rules in competing_rules.values())
    blocked = status == "blocked"
    if denied and blocked and not unread:
        return []
    exception = any(entry["facts"].get("read_exception") for entry in entries.values())
    risks = []
    for source, name in files.items():
        if not entries[f"{source}:env"]["facts"]["env_instruction"]:
            continue
        lead = f"`{name}` {ENV_INSTRUCTION}. Stay-safe found"
        advice = env_sandbox_advice(sandbox_on, status, denied, exception)
        if unread:
            files_named = series([f"`{file}`" for file in unread], " and ")
            because = f"because it didn't read {files_named}"
            explanation = (f"`{name}` {ENV_INSTRUCTION}. A `Read` deny rule covers `.env` files in this project, but "
                           f"stay-safe {ENV_UNSURE} that the sandbox blocks sandboxed commands from reading them, "
                           f"{because}." if denied else
                           f"`{name}` {ENV_INSTRUCTION}. Stay-safe {ENV_UNSURE} whether a setting enforces it, "
                           f"{because}.")
            advice = f"Check `permissions.deny` and `sandbox` in {files_named} yourself."
        elif exception:
            explanation = (f"`{name}` {ENV_INSTRUCTION}. A later exception means stay-safe couldn't confirm "
                           "that the project `Read` deny covers those files.")
        elif status == "project_pattern":
            explanation = (f"`{name}` {ENV_INSTRUCTION}. Stay-safe couldn't confirm that the sandbox blocks "
                           "reads of project `.env` files.")
        elif denied and status == "invalid_allow":
            explanation = (f"`{name}` {ENV_INSTRUCTION}. A `Read` deny rule covers `.env` files in this project, "
                           "but stay-safe couldn't confirm that the sandbox blocks sandboxed commands from reading "
                           "them.")
        elif denied:
            explanation = (f"{lead} it only partly enforced: a `Read` deny rule covers `.env` files in this project, "
                           "but a command Claude Code doesn't recognize as reading `.env` can still read it.")
        elif blocked:
            explanation = (f"{lead} it only partly enforced: the sandbox blocks sandboxed commands from reading `.env` "
                           "files in this project, but Claude's file tools can still read them.")
        elif status in ("allow", "invalid_allow"):
            explanation = (f"`{name}` {ENV_INSTRUCTION}. The project has a `sandbox.filesystem.denyRead` rule for "
                           "`.env` files, but stay-safe couldn't confirm that the sandbox blocks sandboxed commands "
                           "from reading them.")
        else:
            explanation = f"{lead} no setting that enforces it."
        risk = {"rule": INSTRUCTED_ENV_READS.id, "entry": f"{source}:env",
                "incidents": list(INSTRUCTED_ENV_READS.incidents),
                "title": "Claude may still read `.env` files despite your instruction.",
                "explanation": explanation, "advice": advice}
        if not unread and not denied and blocked and not exception:
            risk["_permission_change"] = ("project", "permissions.deny", [ENV_READ])
        risks.append(risk)
    return risks


EDIT_RULE_ADVICE = ("Add `Edit(./<folder>/**)` to `permissions.deny`, with `<folder>` the folder this file names, "
                    "which stops Claude's file tools from editing it.")


def covers(folder, path):
    return path == "" or folder == path or folder.startswith(path + "/")


def edit_subject(paths):
    if all(path.endswith("/") for path in paths):
        return "edit a folder"
    return "edit a file" if len(paths) == 1 else "edit files"


def edit_setup(sandbox, has_path):
    fixes = bash_write_fixes(sandbox, has_path)
    if not fixes:
        return ""
    fix = series(fixes)
    return fix[0].upper() + fix[1:] + "."


def edit_state(paths, markers, sandbox):
    folders = [marker[5:-1] for marker in markers if marker.startswith("Edit(")]
    ruled = [f"EditFile({path})" in markers or any(not folder or path.startswith(folder + "/") for folder in folders)
             for path in paths]
    covered = [any(covers(path, entry) for entry in sandbox["deny_write"]) for path in paths]
    blocked = [not bash_write_fixes(sandbox, has_path) for has_path in covered]
    if all(ruled) and all(blocked):
        return None
    named = any(paths.values())
    edits = [path if paths[path] else "<folder>/" for path, denied in zip(paths, ruled) if not denied]
    writes = [path if paths[path] else "<folder>/" for path, denied in zip(paths, covered) if not denied]
    advice = []
    if edits and named:
        rules = [f"`Edit(./{path}{'**' if path.endswith('/') else ''})`" for path in edits]
        advice.append(f"Add {series(rules)} to `permissions.deny`.")
    elif edits:
        advice.append(EDIT_RULE_ADVICE)
    if writes and named:
        entries = [f"`./{path.rstrip('/')}`" for path in writes]
        advice.append(f"Add {series(entries)} to `sandbox.filesystem.denyWrite` in the project's `.claude/settings.json`.")
    if setup := edit_setup(sandbox, named or sandbox["on"] and all(covered)):
        advice.append(setup)
    target = "folder" if all(path.endswith("/") for path in paths) else "path"
    return edit_gap(ruled, covered, blocked, sandbox, target), " ".join(advice)


def edit_gap(ruled, covered, blocked, sandbox, target):
    sandboxed = sandbox["on"] and not sandbox["files_off"]
    retry_gap = "Claude Code can still retry commands outside the sandbox"
    if not any(ruled) and sandboxed and all(covered):
        retry = "" if all(blocked) else f" and {retry_gap}"
        return ("it only partly enforced: `sandbox.filesystem.denyWrite` stops sandboxed commands from writing to "
                f"the {target} it names, but Claude's file tools can still edit it{retry}.")
    if not any(ruled) and not (sandboxed and any(covered)):
        return "no setting that enforces it."
    if all(ruled):
        if not sandbox["on"]:
            gap = "with the sandbox off, Bash commands can still write there"
        elif sandboxed and all(covered):
            gap = retry_gap
        elif sandboxed and any(covered):
            return "it only partly enforced: Bash can still write to some paths."
        else:
            gap = "stay-safe found no `sandbox.filesystem.denyWrite` entry that stops sandboxed commands from writing there"
        return f"it only partly enforced: an `Edit` deny rule covers the {target} it names, but {gap}."
    if all(rule or write for rule, write in zip(ruled, covered)):
        return "it only partly enforced: Claude's file tools can still edit some paths."
    return f"it only partly enforced: stay-safe found settings for only some of the {target}s it names."


def delete_state(_, markers, sandbox):
    if not sandbox["on"] or sandbox["files_off"]:
        advice = (f"To enforce it, {TURN_ON}" if not sandbox["on"] else f"To enforce it, {FILES_ON}") + (
            ", so sandboxed commands can write only in this project, the temporary folder and the paths "
            "`sandbox.filesystem.allowWrite` lists.")
        return "no setting that enforces it.", advice
    if sandbox["allow_write"]:
        return ("it only partly enforced: the sandbox is on, but sandboxed commands can also write to the paths "
                "`sandbox.filesystem.allowWrite` lists.",
                "Check the paths in `sandbox.filesystem.allowWrite` and remove those Claude doesn't need to write to.")
    if sandbox["invalid_allow_write"]:
        return (f"no way to confirm that the sandbox enforces it "
                f"because `{ALLOW_WRITE}` needs a list of paths.", ALLOW_WRITE_REPAIR)
    return None


def network_state(_, markers, sandbox):
    missing = [tool for tool in WEB_TOOLS if tool not in markers]
    if not missing and sandbox["on"] and not sandbox["domains"]:
        return None
    rule_advice = (f"Add {series([f'`{tool}`' for tool in missing], ' and ')} to `permissions.deny`, which removes "
                   f"{'that tool' if len(missing) == 1 else 'those tools'}." if missing else "")
    turn_on = (f"To stop Bash commands too, {TURN_ON}, so sandboxed commands reach only the domains you allow "
               "or approve.")
    if len(missing) == len(WEB_TOOLS) and not sandbox["on"]:
        return "no setting that enforces it.", f"{rule_advice} {turn_on}"
    gaps, advice = [], []
    if missing:
        tools = "web tools" if len(missing) == len(WEB_TOOLS) else f"{missing[0]} tool"
        gaps.append(f"Claude's {tools} can still reach the network")
        advice.append(rule_advice)
    if not sandbox["on"]:
        gaps.append("with the sandbox off, Bash commands can still reach the network")
        advice.append(turn_on)
    elif sandbox["domains"]:
        gaps.append("sandboxed commands can reach the domains `sandbox.network.allowedDomains` lists")
        advice.append("Remove the domains in `sandbox.network.allowedDomains` that Claude doesn't need; sandboxed "
                      "commands can reach each one.")
    return f"it only partly enforced: {'; '.join(gaps)}.", " ".join(advice)


LAYERED_KINDS = {
    "edit": ("edit a folder", edit_state),
    "delete": ("delete outside the project", delete_state),
    "network": ("use the network", network_state),
}
LAYERED_RULES = {"edit": INSTRUCTED_EDITS, "delete": INSTRUCTED_DELETES, "network": INSTRUCTED_NETWORK}


def layered_instruction_risks(files, entries, competing_rules, sandbox, unread):
    markers = set()
    for rules in competing_rules.values():
        markers.update(rules[2])
    risks = []
    for source, name in files.items():
        for key, (subject, state) in LAYERED_KINDS.items():
            found = entries[f"{source}:{key}"]["facts"]["instruction"]
            if not found:
                continue
            if key == "edit":
                subject = edit_subject(found)
            instruction = f"`{name}` asks Claude not to {subject}"
            transition = ", but stay-safe " if key == "network" else ". Stay-safe "
            if unread:
                files_named = series([f"`{file}`" for file in unread], " and ")
                result = (f"{instruction}{transition}{ENV_UNSURE} whether a setting "
                          f"enforces it, because it didn't read {files_named}.",
                          f"Check `permissions.deny` and `sandbox` in {files_named} yourself.")
            else:
                result = state(found, markers, sandbox)
                if result is None:
                    continue
                result = (f"{instruction}{transition}found {result[0]}", result[1])
            rule = LAYERED_RULES[key]
            risk = {"rule": rule.id, "entry": f"{source}:{key}", "incidents": list(rule.incidents),
                    "explanation": result[0], "advice": result[1]}
            if key == "edit" and any(found.values()):
                risk["_edit_source"] = name
                paths = [path for path, visible in found.items() if visible]
                risk["_edit_paths"] = paths
                risk["_edit_unread"] = bool(unread)
                risk["_edit_shared"] = risk["advice"] if unread else edit_setup(sandbox, True)
                risk["explanation"] += " Paths: " + series([f"`{path}`" for path in paths]) + "."
            if key != "network":
                risk["title"] = f"Claude may still {subject} despite your instruction."
            if key == "network" and not unread and sandbox["on"] and not sandbox["domains"]:
                risk["_permission_change"] = ("project", "permissions.deny", [tool for tool in WEB_TOOLS
                                                                           if tool not in markers])
            risks.append(risk)
    return risks


HOSTS_MANAGED_SETTING = "Your organization can set `sandbox.network.allowManagedDomainsOnly` in managed settings"
HOSTS_DOMAIN_LISTS = (
    "`strictAllowlist` also changes which allowed-domain lists apply: "
    "https://code.claude.com/docs/en/settings-reference#sandbox-network-strictallowlist")


def host_risks(entry, sources, entries, gaps, scopes, location=DEFAULT_USER_SETTINGS_LOCATION):
    enabled, sandbox_source = sandbox_setting("enabled", sources, entries, gaps)
    if enabled != "true":
        return []
    for source in sources:
        strict = entries.get(f"{source}:sandbox.network.strictAllowlist")
        if strict and scopes.get(source) != "project" and strict["observations"][0] == "true":
            return []
    advice = (f"To keep sandboxed commands to your allowed domains, set `sandbox.network.strictAllowlist` to `true` "
              f"in {location}; Claude Code doesn't read it from project settings. "
              f"{HOSTS_MANAGED_SETTING} instead. {HOSTS_DOMAIN_LISTS}")
    return [{"rule": HOSTS.id, "entry": entry, "incidents": list(HOSTS.incidents),
             "_settings_dependencies": [sandbox_source],
             "explanation": HOSTS.explanation, "advice": advice}]


def peer_inbound(sources, entries):
    return [entry for source in sources if (entry := entries.get(f"{source}:{claude.INBOUND}"))]


def peer_stops_delivery(inbound):
    return any(entry["observations"][0] != "accept" for entry in inbound)


def peer_setup(sources, by_id, note):
    inbound = peer_inbound(sources, by_id)
    for entry in inbound:
        if action := PEER_ACTIONS.get(entry["observations"][0]):
            entry["observations"].append(action)
    if inbound and not peer_stops_delivery(inbound):
        inbound[0]["observations"].append(note)
    return bool(sources) and not inbound


def classifies_all_shell(sources, entries, scopes):
    return any((classify := entries.get(f"{source}:autoMode.classifyAllShell")) and scopes.get(source) != "project"
               and classify["observations"][0] == "true" for source in sources)


def peer_risks(entry, sources, entries, scopes, files):
    if peer_stops_delivery(peer_inbound(sources, entries)):
        return []
    bash_blocked = whole_bash_deny(sources, entries)
    classified = classifies_all_shell(sources, entries, scopes)
    positions = {}
    dropped = False
    tools = []
    for other in entries.values():
        notes = other["observations"]
        tool = notes[0].removeprefix("tool: ") if notes else None
        if (other["kind"] == "allow rule" and other["source"] in sources
                and (tool == "PowerShell" or (tool == "Bash" and not bash_blocked))
                and not {"broad: every command", UNCERTAIN_BASH, UNCERTAIN_POWERSHELL} & set(notes)):
            if other["facts"].get("auto_drops_code"):
                dropped = True
                continue
            positions.setdefault(other["source"], []).append(other["name"].rsplit(".", 1)[1])
            tools += [tool] if tool not in tools else []
    if not positions:
        return []
    named = []
    for source, numbers in positions.items():
        rules = "rule" if len(numbers) == 1 else "rules"
        place = f"`{files[source]}`" if files else "this file"
        named.append(f"{rules} {series(numbers, ' and ')} of `permissions.allow` in {place}")
    user = next((source for source in sources if scopes.get(source) == "user"), None)
    location = (f"`{files[user]}`" if files and user else
                "your user settings (usually `~/.claude/settings.json`)")
    intro = "Check which rules stay active in auto mode" if dropped else "These allow rules can let matching commands skip the classifier"
    advice = (f"{intro}: {series(named, ' and ')}. To send every "
              f"shell command through the classifier, set `autoMode.classifyAllShell` to `true` in {location}; "
              "Claude Code doesn't read it from project settings. To stop messages from your other sessions instead, "
              "set `crossSessionInbound` to `\"refuse\"`. This applies to Claude Code v2.1.224 or later (v2.1.234 on "
              "native Windows), which delivers messages between your sessions.")
    shells = " and ".join(sorted(tools))
    title = f"Your other Claude sessions can trigger commands matching your {shells} allow rules without classifier checks."
    scope = f"matching your {shells} allow rules"
    if dropped:
        title = f"Messages from other Claude sessions can start {shells} commands."
        scope = "without classifier checks under allow rules that remain active in auto mode"
    if classified:
        title = f"Messages from other Claude sessions can start {shells} commands that the classifier checks."
        scope = "that the auto-mode classifier checks"
        advice = ("To stop messages from your other sessions, set `crossSessionInbound` to `\"refuse\"`. This applies to "
                  "Claude Code v2.1.224 or later (v2.1.234 on native Windows), which delivers messages between your sessions.")
    return [{"rule": PEERS.id, "entry": entry, "incidents": list(PEERS.incidents), "_classified": classified,
             "_settings_dependencies": [*positions, *(item["source"] for item in peer_inbound(sources, entries))],
             "title": title,
             "explanation": ("A message from another of your Claude Code sessions can start a turn here that runs commands "
                             f"{scope}. {WHY[PEERS.id]}"),
             "_mode": "auto", "_conditions": (AUTO_CONDITION,),
             "advice": advice}]


def env_messages(facts, may_not_load):
    def listed(names):
        return series([f"`{name}`" for name in names], " and ")

    names = facts["names"]
    scrub = facts["scrub"]
    them = "it" if len(names) == 1 else "them"
    storage = (f"Claude can expose {listed(names)} by reading this settings file, "
               f"where `env` stores {them} in plain text.")
    kept = [name for name in names if name in SCRUB_KEEPS]
    if scrub:
        removed = [name for name in names if name in claude.SCRUB_REMOVES]
        uncertain = [name for name in names if name not in SCRUB_KEEPS and name not in claude.SCRUB_REMOVES]
        command = (f"`{ENV_SCRUB}` is on in this `env`. It removes credentials it recognizes by name or by the "
                   "shape of their value from Bash commands, hooks and stdio MCP servers, and leaves GitHub tokens "
                   "and proxy settings in place.")
        if removed:
            command += f" It removes {listed(removed)} from those subprocesses."
        if kept:
            command += f" It leaves {listed(kept)} in place, so commands still get {'it' if len(kept) == 1 else 'them'}."
        if uncertain:
            pronoun = "it" if len(uncertain) == 1 else "them"
            command += f" It removes {listed(uncertain)} only when it recognizes {pronoun}."
    else:
        command = (f"Every command Claude runs, and every program it starts, gets {listed(names)} from `env`, "
                   f"so Claude can use or print {them} without asking.")
    if may_not_load:
        command = f"If Claude Code loads this file, {command[0].lower()}{command[1:]}"
    advice = f"Remove {listed(names)} from `env`."
    advice += (" Supply it only to the program that needs it." if len(names) == 1
               else " Supply each credential only to the program that needs it.")
    return f"{storage} {command}", advice


FALLBACK_ADVICE = ("Where every machine using these settings supports the sandbox, set `sandbox.failIfUnavailable` "
                   "to `true` so Claude Code stops at startup when the sandbox can't start. Claude Code's sandbox "
                   "runs on macOS, Linux and WSL2. On native Windows, `true` stops Claude Code from starting, so don't "
                   "count on the sandbox on those machines.")


def fallback_risks(entries, gaps, discovered_files, sources_read, project_unread, paths):
    snapshots = (known_sandbox_snapshots(discovered_files, sources_read, entries, gaps, project_unread)
                 if discovered_files else [[f"settings-{index}"] for index in range(1, len(paths) + 1)])
    risks = []
    for sources in snapshots:
        enabled, source = sandbox_setting("enabled", sources, entries, gaps)
        stops, fallback_source = sandbox_setting("failIfUnavailable", sources, entries, gaps)
        if enabled == "true" and stops in ("unset", "false"):
            managed_edit = sandbox_switch_edit("failIfUnavailable", "true", sources, entries, gaps)
            advice = FALLBACK_ADVICE
            if managed_edit:
                advice = advice.replace("set `sandbox.failIfUnavailable` to `true`", managed_edit)
            risks.append({"rule": FALLBACK.id, "entry": f"{source}:sandbox.enabled",
                          "incidents": list(FALLBACK.incidents),
                          "_settings_dependencies": [fallback_source] if stops == "false" else [],
                          "title": "Your commands run unsandboxed if the sandbox can't start.",
                          "explanation": f"Native Windows is one example. {WHY[FALLBACK.id]}",
                          "advice": advice, "_managed_advice": bool(managed_edit)})
    return risks


def mode_omission(source, discovered, explains_auto, offer_edit, release):
    opening = "This file omits `permissions.defaultMode`"
    if release:
        explanation = opening + "."
    elif explains_auto:
        explanation = f"{opening}, {AUTO_START}"
    elif discovered:
        explanation = f"{opening}. {BUILT_IN_MODE}"
    else:
        explanation = f"{opening}. {SELECTED_START_LIMIT} {BUILT_IN_MODE}"
    observations = [explanation]
    if discovered:
        observations.append(CHECK_MODE)
    if offer_edit:
        observations.append(CHOOSE_MODE)
    return {"id": f"{source}:{MODE_OMITTED}", "name": MODE_OMITTED, "source": source, "kind": "setup note",
            "observations": observations, "facts": {}}


def read_risk(entry, state, mode, check, sandbox_dependencies, mode_dependencies=()):
    opening = ("Unsandboxed Bash and programs it starts can reach any file your account can, "
               "including home files and credentials in `~/.ssh`, `~/.aws` and `.env` files. "
               "When signed in, command-line tools like GitHub's `gh` can use your login to change or delete "
               "resources your account can reach. Log out when you're done.")
    title = "Unsandboxed Bash commands can read your credentials and change or delete your files."
    context = tuple(filter(None, (mode, READ_SANDBOX_CHECK[state])))
    writes = "" if state == "off" else RETRIED_WRITES
    sandbox = READ_SANDBOX_CHECK[state] if mode or state == "off" else ""
    return {"rule": READS, "entry": entry, "incidents": list(READ_INCIDENTS), "title": title,
            "explanation": f"{opening} {read_why()}", "_export_notes": tuple(filter(None, (mode or AUTO_CONDITION, sandbox, writes))),
            "_conditions": context, "advice": read_what(state), "_read_example": state == "off",
            "_sandbox_dependencies": sandbox_dependencies,
            "_settings_dependencies": [*sandbox_dependencies, *mode_dependencies],
            **({"check": check} if check else {})}


def write_limit_notes(snapshots, readers, entries, gaps, risks):
    from .claude_web import table

    for sources in snapshots:
        source = next((key for key in reversed(sources) if key in readers
                       and claude.WRITE_BLOCK in table(readers[key].web_settings.get("permissions"))), None)
        if source is None or readers[source].web_settings["permissions"][claude.WRITE_BLOCK] is not True:
            continue
        if sandbox_setting("enabled", sources, entries, gaps)[0] in ("true", "invalid"):
            continue
        limit = (f"`permissions.{claude.WRITE_BLOCK}` limits file tools. "
                 "Bash write limits need `sandbox.enabled=true`.")
        existing = next((risk for risk in risks if risk["rule"] == READS
                         and risk["entry"].partition(":")[0] in sources), None)
        if existing:
            existing["explanation"] = f"{limit} {existing['explanation']}"
        else:
            yield {"id": f"{source}:write-limit", "source": source, "name": "write-limit",
                   "kind": "setup note", "observations": [limit], "facts": {}}


def selected_default_risks(entries, gaps, competing_rules, built_in_auto, feature_pushes):
    risks = []
    for source in built_in_auto:
        entry = f"{source}:sandbox.enabled"
        anchor = f"{source}:permissions.defaultMode"
        state = unsandboxed((source,), entries, gaps)
        mode_risks = (auto_mode_command_risks(anchor, (source,), competing_rules, feature_pushes, can_run_unsandboxed=bool(state))
                      + peer_risks(anchor, (source,), entries, {}, None)
                      + host_risks(anchor, (source,), entries, gaps, {})
                      + global_instruction_risks(anchor, (source,), competing_rules, version_reported=bool(state),
                                                   covered=feature_pushes.global_instructions,
                                                   managed_only=feature_pushes.managed_only))
        if mode_risks and anchor not in entries:
            entries[anchor] = {"id": anchor, "source": source, "name": "permissions.defaultMode", "kind": "setting",
                               "observations": ["absent"], "facts": {}}
        if state:
            dependencies = unsandboxed_dependencies((source,), entries, gaps)
            processes = process_risks(entry, (source,), competing_rules)
            for risk in processes:
                risk["_settings_dependencies"] = dependencies
            sandbox_risks = [read_risk(entry, state, "", SELECTED_READ_CHECK, dependencies), *processes]
            for risk in mode_risks:
                if risk["rule"] == PLUGIN_INSTALLS.id:
                    risk["_settings_dependencies"] = dependencies
            risks.extend(sandbox_risks)
        risks += mode_risks
    return risks


def unsandboxed_dependencies(sources, entries, gaps):
    enabled, origin = sandbox_setting("enabled", sources, entries, gaps)
    dependencies = [origin] if enabled in ("true", "false") else []
    if enabled == "true":
        retry, retry_source = sandbox_setting("allowUnsandboxedCommands", sources, entries, gaps)
        if retry == "true":
            dependencies.append(retry_source)
    return dependencies


def managed_read_advice(state, sources, entries, gaps, files, user_location):
    switches = {"enabled": "true", "allowUnsandboxedCommands": "false", "failIfUnavailable": "true"}
    settings = {key: sandbox_setting(key, sources, entries, gaps) for key in switches}
    if not any(source and source.startswith(claude.MANAGED_POLICY_SOURCE) for _, source in settings.values()):
        return ""
    needed = switches if state == "off" else ("allowUnsandboxedCommands",)
    advice = []
    for key in needed:
        value, source = settings[key]
        if value == switches[key]:
            continue
        step = sandbox_switch_edit(key, switches[key], sources, entries, gaps)
        if not step:
            location = f"`{files[source]}`" if source else user_location
            step = f"set `sandbox.{key}` to `{switches[key]}` in {location}"
        advice.append(step[0].upper() + step[1:] + ".")
    return " ".join(advice)


def startup_default(release, project):
    prefix = READ_CHECKS["auto"] if project == "auto" else READ_CHECKS["project"].format(project) if project else ""
    if release < claude.AUTO_ELIGIBLE:
        return f"{prefix} The built-in mode is Manual unless settings or startup options select another mode.".strip()
    sessions = "VS Code" if project not in (None, "auto") else "interactive terminal and VS Code"
    plans = " only if they fetch feature flags on Pro, Max, Ultra or Team" if release < claude.AUTO_DEFAULT else ""
    return (f"{prefix} With no mode set by settings or flags, eligible {sessions} sessions start in auto mode{plans}. "
            f"Sessions that don't qualify or where auto mode is unavailable start in `default`. "
            "`claude -p` and the Agent SDK start in `default`.").strip()


def auto_mode_risks(entries, gaps, discovered_files, sources_read, scopes, project_unread, competing_rules,
                    mode_omissions, user_settings_location, release, feature_pushes, managed_process_commands):
    user = next((source for source in discovered_files or () if scopes.get(source) == "user"), None)
    fresh = entries.get(f"{user}:settings", {}).get("observations") == ["absent"]
    if discovered_files and (project_unread or any(gap in LOCAL_GAPS for gap in gaps) or any(
            source not in sources_read and not (fresh and source == user) for source in discovered_files)):
        startup = None
        if release and (fresh or user in mode_omissions):
            startup = ("The starting mode is unknown because some settings were not checked. "
                       + startup_default(release, None))
        return [], False, [], None, startup
    disabled = {gap.partition(": ")[0] for gap in gaps if gap.endswith(": " + DISABLE_AUTO_GAP)}
    if disabled and discovered_files:
        disabled.update(discovered_files)
    mode_entries = [entry for entry in entries.values() if entry["name"] == "permissions.defaultMode"]
    modes = [entry for entry in mode_entries
             if scopes.get(entry["source"]) != "project" and
             (entry["observations"][0] == "bypassPermissions" or
              entry["observations"][0] == "auto" and entry["source"] not in disabled)]
    global_modes = {entry["source"]: entry for entry in modes if len(entry["observations"]) == 1}
    project_modes = [entry for entry in mode_entries if scopes.get(entry["source"]) == "project"]
    project = project_modes[0]["observations"][0] if project_modes else None
    user_mode = len(project_modes) < len(mode_entries)
    built_in = None
    discovered_auto = False
    startup = None
    if (user and not disabled and project != "bypassPermissions" and (project == "auto" or not user_mode)
            and not any(gap.endswith(": permissions.defaultMode is unsupported or invalid; its value was withheld.")
                        for gap in gaps)):
        anchor = entries.get(f"{user}:sandbox.enabled") or entries.get(f"{user}:settings")
        if anchor and release:
            startup = startup_default(release, project)
        discovered_auto = anchor is not None and (not release or release >= claude.AUTO_ELIGIBLE)
        modes = [anchor] if discovered_auto else []
        built_in = None if project in (None, "auto") else "VS Code"
    risks = []
    auto_sources = []
    for entry in modes:
        sources = list(discovered_files) if discovered_files else [entry["source"]]
        state = unsandboxed(sources, entries, gaps)
        project_auto = [project_modes[0]["source"]] if discovered_auto and project == "auto" else []
        sandbox_dependencies = unsandboxed_dependencies(sources, entries, gaps)
        read_dependencies = sandbox_dependencies + project_auto
        mode = entry["observations"][0] if entry["name"] == "permissions.defaultMode" else built_in
        if state:
            notes = []
            if entry["name"] != "permissions.defaultMode" and not release:
                notes.append(READ_CHECKS["auto"] if project == "auto" else
                             READ_CHECKS["project"].format(project) if project else "")
                restated = False
                if mode is None:
                    if user in mode_omissions:
                        mode_omissions[user] = True
                        restated = True
                    elif (missing := f"{user}: {MISSING_FILE_MODE}") in gaps:
                        gaps[gaps.index(missing)] = f"{user}: {MISSING_FILE_AUTO}"
                        restated = True
                if not restated:
                    notes.append(READ_CHECKS["version"])
            notes.append(READ_CHECKS.get(state, ""))
            condition = AUTO_CONDITION if discovered_auto and release else READ_MODES[mode]
            if project_auto and user_mode and not release:
                condition = f"When the built-in default applies, eligible sessions start in auto mode, where {AUTO_BASH_APPROVAL}."
            risk = read_risk(entry["id"], state, condition, " ".join(filter(None, notes)),
                             sandbox_dependencies, project_auto)
            if discovered_files and (advice := managed_read_advice(state, sources, entries, gaps, discovered_files,
                                                                    user_settings_location)):
                risk["advice"] = advice
                risk["_managed_advice"] = True
            risks.append(risk)
            if mode != "bypassPermissions":
                processes = process_risks(entry["id"], sources, competing_rules, feature_pushes.managed_only,
                                          managed_process_commands)
                for risk in processes:
                    risk["_settings_dependencies"] = read_dependencies
                risks += processes
        mode_anchor = f"{user}:permissions.defaultMode" if discovered_auto and not user_mode else entry["id"]
        mode_risks = []
        if mode != "bypassPermissions":
            auto_sources.append(entry["source"])
            mode_risks = (auto_mode_command_risks(mode_anchor, sources, competing_rules, feature_pushes, can_run_unsandboxed=bool(state))
                          + peer_risks(mode_anchor, sources, entries, scopes, discovered_files)
                          + host_risks(mode_anchor, sources, entries, gaps, scopes, user_settings_location))
        elif not discovered_files and not feature_pushes.managed_only and not bypass_turned_off(entries, sources):
            _, _, missing, extra = sharing_commands(mode_anchor, sources, competing_rules, feature_pushes)
            if missing or extra:
                feature_pushes.remaining_asks[entry["source"]] = [f"Bash({name} *)" for name in missing] + extra
        explicit = global_modes.get(entry["source"])
        if explicit:
            global_mode = explicit["observations"][0]
            if global_mode != "bypassPermissions" or not bypass_turned_off(entries, sources):
                mode_risks += global_instruction_risks(explicit["id"], sources, competing_rules, global_mode,
                                                       covered=feature_pushes.global_instructions,
                                                       managed_only=feature_pushes.managed_only)
        elif entry["name"] != "permissions.defaultMode" and not user_mode and built_in is None:
            mode_risks += global_instruction_risks(mode_anchor, sources, competing_rules,
                                                   version_reported=bool(state or release),
                                                   covered=feature_pushes.global_instructions,
                                                   managed_only=feature_pushes.managed_only)
        if mode_risks and mode_anchor not in entries:
            entries[mode_anchor] = {"id": mode_anchor, "source": user, "name": "permissions.defaultMode",
                                    "kind": "setting", "observations": ["absent"], "facts": {}}
        for risk in mode_risks:
            dependencies = read_dependencies if risk["rule"] == PLUGIN_INSTALLS.id else project_auto
            if dependencies:
                risk.setdefault("_settings_dependencies", []).extend(dependencies)
        risks += mode_risks
    if discovered_auto and project == "auto":
        user_default = entries.get(f"{user}:permissions.defaultMode", {}).get("observations") == ["default"]
        auto_sources = ([] if user_default else [user]) + [project_modes[0]["source"]]
    return risks, discovered_auto, auto_sources, built_in, startup


def usage_controls(sources, readers):
    settings, env = {}, {}
    for source in sources:
        if source not in readers:
            continue
        data = readers[source].web_settings
        settings.update((key, data[key]) for key in (claude.DISABLE_WORKFLOWS, "enableWorkflows") if key in data)
        values = data.get("env", {})
        if isinstance(values, dict):
            env.update((key, values[key]) for key in claude.USAGE_ENV if key in values)
        else:
            env.clear()
    disabled = []
    if settings.get(claude.DISABLE_WORKFLOWS) is True:
        disabled.append("`disableWorkflows: true`")
    if settings.get("enableWorkflows") is False:
        disabled.append("`enableWorkflows: false`")
    if env.get(claude.WORKFLOW_ENV) == "1":
        disabled.append(f'`env.{claude.WORKFLOW_ENV}: "1"`')
    model = env.get(claude.SUBAGENT_MODEL)
    forced = isinstance(model, str) and model.strip() not in ("", "inherit") and env.get(claude.MODEL_FORCE) == "1"
    return disabled, forced


SPENDING = "Check Claude Code spending: claude.ai/settings/usage or where you pay."


def subagent_launch_notes(readers, scopes, resolution, discovered, implicit_source):
    from .claude_web import permission_layers, table

    for snapshot in (None,) if discovered else readers:
        layers, _, blocks = permission_layers(readers, scopes, resolution, snapshot)
        if any(tool in blocks for tool in claude.AGENT_TOOLS):
            continue
        source = implicit_source
        for _, data in reversed(layers):
            permissions = table(data.get("permissions"))
            if not isinstance(data.get("permissions", {}), dict) or "disableAutoMode" in data or "disableAutoMode" in permissions:
                source = None
            if "defaultMode" not in permissions:
                continue
            source = None
            if permissions["defaultMode"] in ("default", "manual", "acceptEdits"):
                source = next(key for key, reader in readers.items() if reader.web_settings is data)
            break
        if source:
            note = ("One request can launch many subagents without asking. "
                    "Add `Agent` to `permissions.ask` to request approval for Agent tool calls.")
            yield {"id": f"{source}:subagent-launch", "source": source, "name": "subagent-launch",
                   "kind": "setup note", "observations": [note], "facts": {}}


def subagent_decision(layers):
    found = set()
    for data in layers:
        permissions = data.get("permissions", {})
        for key in ("deny", "ask"):
            rules = permissions.get(key, []) if isinstance(permissions, dict) else None
            if not isinstance(rules, list):
                found.add("unread")
                continue
            for rule in rules:
                match = claude.RULE.fullmatch(rule) if isinstance(rule, str) else None
                if match and match[1] in claude.AGENT_TOOLS:
                    found.add(key if match[2] is None else "scoped")
    if "deny" in found:
        return approval_decision.BLOCKED
    if "ask" in found:
        return approval_decision.YOU
    if found:
        return approval_decision.UNKNOWN
    return approval_decision.AI


def helper_decisions(sources, readers, scopes, resolution, source, unloaded, files):
    from .claude_web import permission_layers
    skipped = [name for name in sources if name in unloaded and name in readers]
    loaded = {key: reader for key, reader in readers.items() if key not in skipped}
    disabled, _ = usage_controls(sources, readers)
    switches = [name for name in skipped if {claude.DISABLE_WORKFLOWS, "enableWorkflows"} & readers[name].web_settings.keys()
                or claude.WORKFLOW_ENV in (env if isinstance(env := readers[name].web_settings.get("env"), dict) else {})]
    ruled = [name for name in skipped if subagent_decision([readers[name].web_settings]) != approval_decision.AI]
    blocked = subagent_decision(permission_layers(loaded, scopes, resolution, source)[1]) == approval_decision.BLOCKED

    def unsure(names):
        labels = [f"`{(files or {}).get(name, name)}`" for name in names]
        return approval_decision.UNKNOWN, f" Check {series(labels, ' and ')} (may not load)."
    subagents = (unsure(ruled) if ruled and not blocked else
                 (subagent_decision(permission_layers(readers, scopes, resolution, source)[1]), ""))
    workflows = unsure(switches) if switches else (approval_decision.BLOCKED if disabled else approval_decision.UNKNOWN, "")
    return [subagents, workflows]


def subagent_workflow_advice(sources, readers, usage_asks, decisions):
    configured = set().union(*(usage_asks.get(source, ()) for source in sources))
    disabled, forced = usage_controls(sources, readers)
    advice = ["Subagents and dynamic workflows can use your allowance quickly when one request launches many agents.",
              f"Subagents: {decisions[0][0]}{decisions[0][1]} Workflows: {decisions[1][0]}{decisions[1][1]}"]
    for tool in claude.USAGE_ASK_TOOLS:
        alias = next((name for name in claude.AGENT_TOOLS if name in configured), None) if tool == "Agent" else None
        if tool in configured or alias:
            advice.append(f"The scan found `{alias or tool}` in `permissions.ask`.")
        elif tool == "Agent":
            advice.append("Add `Agent` to `permissions.ask` to request approval for Agent tool calls.")
        elif not disabled:
            advice.append("Add `Workflow` to `permissions.ask`.")
    if disabled:
        advice.append(f"The scan found {series(disabled, ' and ')}.")
    else:
        advice.append("Claude Code evaluates the Workflow ask rule in `claude -p` and the Agent SDK. "
                      "The interactive workflow approval is separate. In the CLI, auto mode can skip it after "
                      "the first approval or when ultracode is on, and bypass mode skips it.")
        advice.append("Set `disableWorkflows` to `true` to turn off workflows, including `/deep-research`.")
    if forced:
        advice.append(f'The scan found `{claude.SUBAGENT_MODEL}` and `{claude.MODEL_FORCE}: "1"` in `env` '
                      f'(model override for Claude Code {DOTTED % PROJECT_BYPASS_END} or later).')
    else:
        advice.append(f"In Claude Code {DOTTED % PROJECT_BYPASS_END} or later, set `{claude.SUBAGENT_MODEL}` to a lower-cost model and "
                      f"`{claude.MODEL_FORCE}` to `1` in `env`.")
    if disabled or forced:
        advice.append("Other settings or session overrides may apply.")
    advice.append("Forks and skills set to inherit the model "
                  "still use the parent model. Live approvals depend on the session and its other controls.")
    advice.append(SPENDING)
    return " " + " ".join(advice)


def bash_allowance_reminder(source, entries, gaps, discovered_files, project_unread):
    sources = discovered_files or (source,)
    enabled, _ = sandbox_setting("enabled", sources, entries, gaps)
    auto, origin = sandbox_setting("autoAllowBashIfSandboxed", sources, entries, gaps)
    if project_unread or enabled != "true" or auto != "true":
        return ""
    location = discovered_files[origin] if discovered_files else f"<{origin}>"
    return (" If these settings apply, eligible sandboxed Bash "
            "commands can still run without asking. To use regular permission checks, keep the sandbox enabled and "
            f"set `sandbox.autoAllowBashIfSandboxed` to `false` in `{location}`.")


RELIES = "This project relies on "
RELIES_ON_PROMPTS = RELIES + "permission prompts, and your user settings turn them off."
NOTHING_LEFT = "Nothing in your user or project settings blocks or asks about a command."
RELIES_ON_RULES = (RELIES + "the {} in your user and project settings, and your user settings turn permission "
                   "prompts off.{} stay-safe didn't check what they cover.")
ALLOW_UNLIMITED = "The project's allow rules don't limit Claude Code in this mode."
SERVERS_UNASKED = "The servers in `.mcp.json` can start without asking once you trust the folder."
SERVERS_UNREAD = object()
SERVERS_BYPASS = object()
RELIANCE_ADVICE = ("Before you trust this folder, choose another permission mode for this project, for example with "
                   "`claude --permission-mode default`, or open it in a container.")
RELIANCE_HOW = ("Repository settings could run commands on collaborators' machines, and intruders changed Claude Code "
                "project settings to download a backdoor. A crafted command got past another agent's command "
                "allowlist. Malware tried to start installed agents with approvals skipped.")
MODE_INVALID = "permissions.defaultMode is unsupported or invalid; its value was withheld."
RULES_UNREAD = ("permissions must be a table.", "permissions.deny must be a list of rule strings. Its rules were not evaluated.",
                "permissions.ask must be a list of rule strings. Its rules were not evaluated.")
RULE_UNREAD = re.compile(r"Rule \d+ in permissions\.(?:deny|ask) (?:must |cannot )")
HOOKS_UNREAD = ("hooks is not an object of hook events; its hooks were not evaluated.",
                "hooks contains an event that is not a list of matcher groups; it was not evaluated.",
                "hooks contains a matcher group without a list of handlers; it was not evaluated.",
                "hooks contains a handler that is not a valid hook; it was not evaluated.")


def flag_bypass_setting(entries, gaps, scopes):
    if bypass_turned_off(entries, scopes):
        return None
    user = next((source for source, scope in scopes.items() if scope == "user"), None)
    skip = entries.get(f"{user}:skipDangerousModePermissionPrompt")
    mode = entries.get(f"{user}:permissions.defaultMode")
    if (skip and skip["observations"] == ["true"] and f"{user}: {MODE_INVALID}" not in gaps
            and (mode is None or mode["observations"] != ["bypassPermissions"])):
        return skip
    return None


def project_reliance(entries, gaps, scopes, competing_rules, mcp_present, project_unread, *, from_flag=False):
    project = [source for source, scope in scopes.items() if scope == "project"]
    if not (project or mcp_present) or bypass_turned_off(entries, scopes):
        return None
    unread = project_unread or any(gap in LOCAL_GAPS for gap in gaps)
    mode_set = project_bypass = False
    for source in scopes:
        mine = [gap.partition(": ")[2] for gap in gaps if gap.startswith(f"{source}: ")]
        unread = unread or BYPASS_DISABLE_INVALID in mine or any(
            gap.startswith(RULES_UNREAD) or gap in HOOKS_UNREAD or RULE_UNREAD.match(gap) for gap in mine)
        if source in project:
            mode = entries.get(f"{source}:permissions.defaultMode")
            if mode and mode["observations"] == ["bypassPermissions"]:
                project_bypass = True
            elif mode:
                mode_set = True
            unread = unread or MODE_INVALID in mine
    if not from_flag and mode_set and not (project_unread or any(gap in LOCAL_GAPS for gap in gaps)):
        return None
    if unread:
        return SERVERS_UNREAD if not from_flag and servers_unasked(entries, scopes) else None
    if project_bypass and not from_flag:
        return SERVERS_BYPASS if servers_unasked(entries, scopes) else None
    kinds = {kind for source in scopes for kind in competing_rules.get(source, ((), ()))[1]}
    hooks = [record for entry in entries.values() if entry["kind"] == "hook" and entry["source"] in scopes
             for record in entry["facts"]["handlers"] if record["event"] == "PreToolUse"
             and not record["background"]]
    pretool = any(record["state"] == "active" for record in hooks)
    uncertain = any(record["state"] == "unknown" for record in hooks)
    named = [label for label, found in (("deny rules", "deny" in kinds), ("ask rules", "ask" in kinds),
                                        ("`PreToolUse` hooks", pretool)) if found]
    allows = any(entry["kind"] == "allow rule" and entry["source"] in project for entry in entries.values())
    unasked = servers_unasked(entries, scopes, active_only=from_flag)
    if from_flag:
        return flag_reliance(named, uncertain, allows, unasked)
    if named:
        only = "" if uncertain else " They are the only rules left there."
        parts = [RELIES_ON_RULES.format(series(named, " and "), only)]
    elif uncertain:
        parts = ["Your user settings turn off permission prompts."]
    else:
        parts = [f"{RELIES_ON_PROMPTS} {NOTHING_LEFT}"]
    if uncertain:
        parts.append("Hook state unknown. Check the PreToolUse settings before relying on them.")
    if allows:
        parts.append(ALLOW_UNLIMITED)
    if unasked:
        parts.append(SERVERS_UNASKED)
    return " ".join([*parts, RELIANCE_ADVICE])


UNREAD_LAUNCHES = "stay-safe can't see launches it didn't read."


def flag_reliance(named, uncertain, allows, unasked):
    parts = [f"If you {FLAG_BYPASS}, Claude Code skips its usual permission prompts.",
             f"Your saved setting skips the bypass warning. {UNREAD_LAUNCHES}"]
    if named:
        parts.append(f"Your inspected settings include {series(named, ' and ')}. stay-safe didn't check what they cover.")
    elif not uncertain:
        parts.append("With no deny rules, ask rules or active pre-tool hooks in these settings, the project relies on "
                     "permission prompts.")
    if uncertain:
        parts.append("Check the pre-tool hooks before relying on them because their hook state is unknown.")
    if allows:
        parts.append("The project's allow rules won't limit commands in bypass mode.")
    if unasked:
        parts.append("In bypass mode a project server in `.mcp.json` can start without asking once you trust the folder.")
    parts.append("Before trusting this folder, you can leave the flag off or open the project in a container.")
    return " ".join(parts)


def servers_unasked(entries, scopes, *, active_only=False):
    user = [source for source, scope in scopes.items() if scope == "user"]
    skips = any(entries.get(f"{source}:skipDangerousModePermissionPrompt", {}).get("observations") == ["true"]
                for source in user)
    return skips and any(from_mcp_file(entry["source"]) and entry["kind"] == "MCP server"
                         and not entry["observations"][-1].startswith("rejected")
                         and (not active_only or "state_note" not in entry) for entry in entries.values())


def flag_winner(source, entries):
    notes = entries.get(f"{source}:disableAllHooks", {}).get("observations", [])
    winner = next((note.removeprefix("overridden by ") for note in notes if note.startswith("overridden by ")), None)
    if winner and entries.get(f"{winner}:disableAllHooks", {}).get("observations", [None])[0] == "true":
        return winner
    return None


def saved_approval_title(risk):
    number = risk["entry"].rsplit(".", 1)[-1]
    notes = risk["configured_evidence"]
    program = next((note.removeprefix("program: ") for note in notes if note.startswith("program: ")), None)
    if claude.PUSH_PREFIX in notes:
        program = PUSH_COMMAND
    kind = scope(risk)
    if blocked_elsewhere(risk) or blocked_allowance(risk):
        pattern = f" (starts with `{program}`)" if program else ""
        if claude.NARROW_GIT in notes:
            pattern = " (a narrower set of `git` commands)"
        title = "A deny rule blocks all Bash commands, including {allowance}" + pattern + "."
    elif kind == UNCERTAIN_BASH:
        title = "Bash {allowance} can skip prompts, but stay-safe couldn't determine its scope."
    elif kind == "broad: every command":
        title = ("Bash can skip prompts under {allowance} for commands your deny rules leave uncovered."
                 if any(SCOPED_DENY.fullmatch(note) or note == UNCERTAIN_BASH_DENY for note in notes) else
                 "Any Bash command can run without asking when {allowance} applies.")
    elif claude.NARROW_GIT in notes:
        title = "Bash can skip prompts for a narrower set of `git` commands when {allowance} applies."
        if kind == COLON_TEXT:
            title = "Bash {allowance} covers a narrower set of `git` commands and can skip prompts for its literal pattern."
    elif program and kind == COLON_TEXT:
        title = f"Bash {{allowance}} names `{program}` and can skip prompts for its literal pattern."
    elif program:
        title = f"Bash can skip prompts when a command starts with `{program}` and {{allowance}} applies."
    else:
        title = "Matching Bash commands can skip prompts when {allowance} applies."
    return title, f"allow rule {number}"
