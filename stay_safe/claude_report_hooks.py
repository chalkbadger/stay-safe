import re

from . import claude
from .claude import (
    decides, DISABLE_AUTO_GAP, effect, field_names, FIELD_TABLE, HTTP, invalid_field_groups, LOADER_STATES,
    matcher_step, runs, wakes, WORM_FILES,
)
from .rules import cite, GOAL_INCIDENT, HOOK_ASK_INCIDENT
from .claude_report_context import (
    place, series, STARTUP_CHOICES, subject, where,
)
from .claude_report_finding_text import finding_sentences, HTTP_HOOK_ACTION, WHAT, WHY
from .claude_report_opening import change_location, default_mode_edit
from .claude_report_sandbox import bash_write_fixes, DENY_WRITE_ADVICE, instruction_sandbox


TRUST = (" Claude Code runs {} from a project's settings in a `claude -p` run, or when you trusted a parent folder "
         "whose trust extends to this folder, without asking you to trust this folder.")
BRANCH = (" The hooks in this file, and any project script they run, come from the branch that's checked out. When "
          "you check out another branch or a pull request, Claude Code runs that branch's versions with your "
          "permissions at the next matching event. Claude Code saves trust per folder, and a reported test found it "
          "didn't ask again after a pull added a hook.")
BRANCH_REVIEW = (" Before you check out a branch or pull request you didn't write in an agent session, read its changes "
                 "to `.claude/` and to the scripts these hooks run.")
BRANCH_CHECK = (" Or review it with project hooks off: set "
                "`\"disableAllHooks\": true` in `.claude/settings.local.json`, or pass "
                "`--settings '{\"disableAllHooks\": true}'` to `claude -p`.")
GOAL_LOOP = (" In a related case, an unattended `/goal` run, not a hook in a settings file, sent Claude back to work "
             "574 times in one session, which the user reported as 85% of that day's usage.")
KEEP_WORKING = ("Stop", "SubagentStop", "TeammateIdle")
WAKES = "can wake Claude after Claude stops, which starts another turn."
PLUGIN_TRUST = " Claude Code can run this plugin's hooks in a `claude -p` run without asking you to trust the folder."


HOOK_ASK_WARNING = ("A Claude Desktop Code tab user reported that in auto mode a tool call ran without a prompt "
                    "after a `PreToolUse` hook returned `ask`.")


def pretool_guards(risks, entries):
    for risk in risks:
        entry = entries.get(risk["entry"])
        if not entry or entry["kind"] != "hook" or risk["rule"] not in ("configured_program", "network_access"):
            continue
        facts = entry["facts"]
        if facts["turned_off"] or facts.get("managed_hook_block"):
            continue
        guards = [record for record in facts["handlers"] if record["event"] == "PreToolUse" and decides(record)]
        if guards:
            yield entry["source"], risk, guards


def explain_guard_limits(guards):
    risk, fixes = next(((risk, record["guard_fixes"]) for _, risk, records in guards for record in records
                        if "guard_fixes" in record), (guards[0][1], None))
    limit = "A pre-tool hook guards matching calls only in clients that load it."
    advice = ("Check that it fires in each client you use. For protection across clients, enforce the rule "
              "outside Claude Code, such as a repository ruleset for merges.")
    steps = shared_steps = ""
    if fixes is not None:
        limit = ("This hook guards calls only in clients that load it. "
                 "Bash hooks see command text but miss commands inside scripts and can't limit file writes.")
        advice = "Test it in each client. Enforce shared rules outside Claude Code, e.g. merge rulesets."
        if DENY_WRITE_ADVICE in fixes:
            action = series(fixes, " and ")
            steps = f" For sandboxed commands, {action[0].lower()}{action[1:]}."
            shared_steps = " For sandboxed commands, follow the write-block steps for the file hook."
        else:
            advice += " For sandboxed commands, check that `sandbox.filesystem.denyWrite` covers the protected path."
            if fixes:
                steps = write_steps(fixes)
    risk["explanation"] += f" {limit} {advice}{steps}"
    if steps and any(record.get("bash_write_fixes") == fixes for _, _, records in guards for record in records):
        steps = shared_steps
    risk["_opening"] += f"\n\n{limit} {advice}{steps}"


def warn_about_hook_ask(guards, auto_sources, discovered_files):
    affected = [(source, risk) for source, risk, _ in guards if discovered_files or source in auto_sources]
    if not affected:
        return
    eligible = {source for source, _ in affected}
    mode_sources = [source for source in auto_sources if discovered_files or source in eligible]
    _, risk = affected[0]
    locations = series([change_location(source, discovered_files or {}) for source in mode_sources], " and ")
    advice = default_mode_edit(locations)
    risk["_hook_ask_advice"] = advice
    risk["_hook_ask_sources"] = mode_sources
    risk["advice"] = " ".join(filter(None, (risk.get("advice"), advice)))
    risk["explanation"] += " " + HOOK_ASK_WARNING
    risk["_opening"] = " ".join(filter(None, (risk["_opening"], HOOK_ASK_WARNING)))
    cite(risk, HOOK_ASK_INCIDENT)


def goal_loop_hooks(entries):
    for entry in entries:
        if (entry["kind"] == "hook" and entry["name"] in ("hooks.prompt", "hooks.agent") and "handlers" in entry["facts"]
                and keeps_working(entry["facts"], disabled_hook(entry))):
            entry["incidents"] = [GOAL_INCIDENT]


def skip_clause(observed):
    if observed:
        return ", and Claude Code skipped such a hook in our test"
    return "; stay-safe can't tell whether Claude Code runs it"


TESTED_NAMES = {"command": "command hook", "http": "HTTP hook"}
PRETOOL_DECISION = "block or change a matching tool call, or approve it without asking you."
CONTEXT_EVENTS = ("UserPromptSubmit", "UserPromptExpansion", "SessionStart", "PostModelSwitch")
CONTEXT_OUTPUT = ("When {} exits with code 0, what it prints as plain text is added to Claude's context, so it can "
                  "tell Claude to install or run something. Claude may follow it without asking you, depending on "
                  "your permission settings.")
PRETOOL_PERMISSION = f"can {PRETOOL_DECISION}"
CAN_DO = {"PreToolUse": ("can run before Claude uses a tool", f"A hook in this position {PRETOOL_PERMISSION}"),
          "PermissionRequest": ("can run when Claude Code asks for your permission",
                                "A hook in this position can grant the permission without asking you and change the "
                                "call.")}


def adds_context(record):
    return (runs(record) and record["kind"] == "command" and record["event"] in CONTEXT_EVENTS
            and not record["background"] and not record["invalid"] and not record.get("startup_command"))


EFFECT_ENTRIES = {"Stop": ("can keep Claude working when it would otherwise stop", "sending Claude back to work"),
                  "SubagentStop": ("can keep a subagent working when it would otherwise stop",
                                   "sending the subagent back to work"),
                  "TeammateIdle": ("can tell a teammate to keep working when it would otherwise go idle",
                                   "sending the teammate back to work"),
                  "TaskCompleted": ("can keep a task open when it would otherwise be marked complete",
                                    "keeping tasks open"),
                  "TaskCreated": ("can cancel a task when it is created", "cancelling tasks")}


def effect_text(record, label, short):
    lead, undo = EFFECT_ENTRIES[record["event"]]
    return f"**{label} {lead}.**", f"If you want to stop this check from {undo}, delete {short}."


def where_to_edit(record, path):
    return (f"**Where to edit:** {path}, under `hooks.{record['event']}`, matcher group {record['group']}, "
            f"hook {record['position']}.")


def disabled_hook(entry):
    return any(note.startswith("turned off by disableAllHooks") for note in entry["observations"])


def hook_permission_modes(settings, sources, scopes):
    return [settings[source, "permissions.defaultMode"][0] for source in sources if scopes.get(source) != "project"
            and (source, "permissions.defaultMode") in settings]


def bypass_hooks_on_failure(settings, sources, modes, cloud):
    return not cloud and "bypassPermissions" in modes and not any(
        (source, "permissions.disableBypassPermissionsMode") in settings for source in sources)


def monitor_permission_reason(permissions, sources, gaps, modes, bypass, built_in_auto, scoped_bypass):
    rules = [permissions[source] for source in sources if source in permissions]
    if any(blocked for _, blocked in rules):
        return None
    if bypass and not scoped_bypass:
        return "bypass mode"
    if "auto" in modes and not any(f"{source}: {DISABLE_AUTO_GAP}" in gaps for source in sources):
        return "auto mode"
    allows = set().union(*(tools for tools, _ in rules))
    for tool in ("Monitor", "Bash"):
        if tool in allows:
            return f"a `{tool}` allow rule"
    if bypass:
        return "bypass in VS Code or other projects"
    return "built-in auto mode" if built_in_auto else None


def hook_coverage(by_id, permissions, gaps, scopes, discovered, cloud, built_in_auto, sandbox_snapshots,
                  sources_read, scoped_bypass):
    entries = by_id.values()
    hooks = [entry for entry in entries if entry["kind"] == "hook" and not entry["facts"]["turned_off"]
             and not entry["facts"].get("managed_hook_block")]
    if not hooks:
        return
    sandbox_advice = {}
    for snapshot in sandbox_snapshots:
        state = instruction_sandbox(snapshot, by_id, gaps, sources_read)
        sandbox_advice[None if discovered else snapshot[0]] = bash_write_fixes(state, state["has_deny_write"])
    covered = {entry["source"] for entry in hooks
               if any(not record.get("missing_script") and record.get("monitor_rewrite") == "applies"
                      for record in entry["facts"]["handlers"])}
    settings = {(entry["source"], entry["name"]): entry["observations"] for entry in entries
                if entry["name"] == "permissions.defaultMode"
                or (entry["name"] == "permissions.disableBypassPermissionsMode" and not entry.get("state_note"))}
    snapshots = {None: tuple(scopes)} if discovered else {source: (source,) for source in permissions}
    bypass_modes, reasons = {}, {}
    for key, sources in snapshots.items():
        modes = hook_permission_modes(settings, sources, scopes)
        bypass_modes[key] = bypass_hooks_on_failure(settings, sources, modes, cloud)
        auto = bool(built_in_auto) if discovered else key in built_in_auto
        reasons[key] = monitor_permission_reason(permissions, sources, gaps, modes, bypass_modes[key], auto, scoped_bypass)
    for entry in hooks:
        facts = entry["facts"]
        source = entry["source"]
        key = None if discovered else source
        reason = reasons.get(key)
        fixes = sandbox_advice.get(key, bash_write_fixes({}, False))
        offset = claude.hook_note_offset(facts)
        for index, record in enumerate(facts["handlers"], offset):
            if (bypass_modes.get(key) and record["event"] == "PreToolUse"
                    and record["kind"] in ("command", "http") and claude.decision_hook(record)
                    and record["on_failure"] != "block" and not record.get("zero_ending")):
                record["bypass_elsewhere" if scoped_bypass else "bypass_on_failure"] = True
            if record.get("missing_script"):
                continue
            if (reason and source not in covered and not (discovered and covered)
                    and record.get("monitor_rewrite") in ("matcher", "if")):
                record["monitor_permission"] = reason
                if scoped_bypass and bypass_modes[key]:
                    record["monitor_subject"] = f"hook {record['position']}"
                entry["observations"][index] += "; Monitor changes and approvals ignored"
            if record.get("matches_bash"):
                record["guard_fixes"] = fixes
            if record.get("misses_bash_writes"):
                record["bash_write_fixes"] = fixes
                entry["observations"][index] += "; Bash writes outside hook coverage"


def effect_entries(entry, hooks, files, report):
    details = hooks.get(entry["id"])
    if details is None or entry["name"] not in ("hooks.prompt", "hooks.agent"):
        return []
    disabled = disabled_hook(entry)
    path = f"`{files[entry['source']]}`" if entry["source"] in files else f"`{entry['source']}`"
    lines = []
    for record in details["handlers"]:
        if effect(record, disabled):
            label = subject(record)
            text, stop = effect_text(record, label, "that hook")
            if "from_plugin" in details:
                lines.append(f"  - {text} {details['plugin_advice']}")
            else:
                lines += [f"  - {text} {stop}", "", f"    {where_to_edit(record, path)}"]
            if record["event"] in KEEP_WORKING and GOAL_INCIDENT in entry.get("incidents", ()):
                link = report["incident_links"].get(GOAL_INCIDENT)
                citation = f"[{GOAL_INCIDENT}]({link})" if link else GOAL_INCIDENT
                lines += ["", f"    *How it has gone wrong:* {GOAL_LOOP.strip()} {citation} ({report['incident_status']})."]
    return lines


def field_fix(field, event):
    if field != "matcher":
        return f"set `{field}` to {FIELD_TABLE[field].expected} or delete the `{field}` field"
    step = matcher_step(event)
    return step[0].lower() + step[1:].removesuffix(".")


HOOK_FAILURE_RELEASE = "2.1.295"
HOOK_SCOPE_PREFIX = f"Outside Code Mode, Claude Code {HOOK_FAILURE_RELEASE} or later applies"
HOOK_CHECK_SCOPE = f"{HOOK_SCOPE_PREFIX} these hook failure rules."
WINDOWS_HOOK_FAILURE = "With `onFailure` unset, some Windows shell hooks block instead when Git Bash is missing."
HTTP_FAILURES = "When this hook's service is down, returns an error, or is too slow,"
MISSING_SCRIPT_FAILURE = "is missing, so the hook fails each time it runs."
MISSING_HOOK_SCRIPT = f"The script file this hook runs {MISSING_SCRIPT_FAILURE}"


def missing_script_headline(records):
    locations = series([place(record) for record in records], " and ")
    if len(records) == 1:
        return f"The script file for {locations} {MISSING_SCRIPT_FAILURE}"
    return f"The script file for each of {locations} {MISSING_SCRIPT_FAILURE}"


LOCAL_FAILURE_CONTEXT = (", as long as hooks stay on.",
                         " `.claude/settings.local.json`, which stay-safe didn't read, can turn them off with `disableAllHooks`.")
DEFAULT_FAILURE_CONTEXT = (".", "")
BYPASS_HOOK_FAILURE = "Claude Code can run the call without asking you, because bypass mode is on."


def http_failure(value, failure_context, bypass):
    if value == "block":
        condition, _ = failure_context
        return f"{HTTP_FAILURES} Claude Code blocks the call{condition}"
    if bypass:
        return f'{HTTP_FAILURES} {BYPASS_HOOK_FAILURE} To block it instead, set `"onFailure": "block"`.'
    result = 'the call goes ahead to your normal permission checks. To block it instead, set `"onFailure": "block"`.'
    return f"{HTTP_FAILURES} {result}"


def zero_ending_advice(ending, value, plugin):
    change = f"remove `{ending}`" if value == "block" else f'remove `{ending}` and set `"onFailure": "block"` on this hook'
    action = f"ask the plugin's author to {change}" if plugin else change
    return (f"This hook's command ends in `{ending}`, so when its program crashes, or exits with an error to block a "
            f"call, the call goes ahead. To block the call in those cases, {action}.")


SKIPS_WRITE = ("Claude Code 2.1.346 was reported to skip a hook like this when Claude writes a whole file with "
               "`Write`. If this hook guards files, check the path in {} instead of in `if`. ")
GUARD_CHECK = {"command": "its program", "http": "the service it calls"}


def skips_write(record):
    guard = record["kind"] in GUARD_CHECK and decides(record) and record["if_state"] == "filters"
    return SKIPS_WRITE.format(GUARD_CHECK[record["kind"]]) if guard and record["edit_if_may_skip_write"] else ""


def monitor_limit(record):
    if not (reason := record.get("monitor_permission")):
        return ""
    cause = ("this matcher includes `Bash` and omits `Monitor`" if record["monitor_rewrite"] == "matcher"
             else "its `if` rule names `Bash`")
    hook = record.get("monitor_subject", "this hook")
    return (f"Claude Code ignores {hook}'s changes and approvals for `Monitor` commands because {cause} "
            f"(the hook can still deny them), so when {reason} lets a command run without asking, "
            "it runs without the hook's sandbox wrapping, if any.")


BASH_WRITE_LIMIT = "This hook doesn't see files written by Bash commands."
CHECK_DENY_WRITE = " Check that `sandbox.filesystem.denyWrite` covers the folder this hook guards."


def hook_coverage_limit(record):
    return BASH_WRITE_LIMIT if "bash_write_fixes" in record else monitor_limit(record)


def write_steps(fixes):
    advice = series(fixes, " and ")
    return f" {advice[0].upper()}{advice[1:]}."


def hook_coverage_advice(record):
    if not (limit := hook_coverage_limit(record)):
        return ""
    if "bash_write_fixes" in record:
        fixes = record["bash_write_fixes"]
        check = "" if DENY_WRITE_ADVICE in fixes else CHECK_DENY_WRITE
        return f" {limit}" + (write_steps(fixes) if fixes else "") + check
    handler = "a second handler with a `Monitor(...)` `if` rule beside the existing Bash handler"
    fix = "Include `Monitor` in the matcher (such as `Bash|Monitor`)"
    if record["monitor_rewrite"] == "if":
        fix = "Add " + handler
    elif record["if_state"] == "filters":
        fix += " and add " + handler
    return (f" {limit} {fix} and have the hook rewrite or deny Monitor commands, "
            "or add `Monitor` to `permissions.deny` when you don't use it.")


def command_failure(value, failure_context, bypass):
    setting = '`"onFailure": "block"` stops the call instead.'
    if value == "block":
        condition, _ = failure_context
        return f"Claude Code blocks the matching call when this hook fails or times out{condition}"
    if bypass:
        return f"When this hook fails or times out, {BYPASS_HOOK_FAILURE} {setting}"
    follows = "continues" if value == "continue" else "usually continues"
    return f"Claude Code {follows} to its normal permission checks when this hook fails or times out. {setting}"


def hook_entry(record, label, short, path, plugin, failure_context, grouped_missing):
    event, kind = record["event"], record["kind"]
    on = "" if f"`{event}`" in label else f" on `{event}`"
    missing = ""
    if record.get("missing_script"):
        missing = "The script file this hook runs is missing." if grouped_missing else MISSING_HOOK_SCRIPT
    decision = decides(record) or (event == "PreToolUse" and claude.decision_hook(record))
    if record["invalid"]:
        outcomes = []
        groups = list(invalid_field_groups(record))
        for observed, fields in groups:
            qualifier = f" for {field_names(fields)}" if len(groups) > 1 else ""
            if observed:
                outcomes.append(f"In our test, Claude Code skipped a {TESTED_NAMES[kind]} with such a value{qualifier}.")
            else:
                outcomes.append(f"With an invalid value{qualifier}, stay-safe can't tell whether Claude Code runs it.")
        outcome = " ".join(outcomes)
        fixes = " and ".join(field_fix(field, event) for field in record["invalid"])
        text = f"**{label} has an invalid {field_names(record['invalid'])}.** {outcome}"
        stop = f"If you want this hook to run, {fixes}. If you want the hook gone, delete {short}."
    elif decision:
        lead, detail = CAN_DO[event]
        bypass = record.get("bypass_on_failure")
        if kind == "command" and event == "PreToolUse":
            if record["zero_ending"]:
                detail = zero_ending_advice(record["zero_ending"], record["on_failure"], plugin)
            else:
                detail = command_failure(record["on_failure"], failure_context, bypass)
            if record["if_state"] == "filters":
                detail = "It runs only for tool calls that match its `if` rule. " + skips_write(record) + detail
        elif kind == "command" and record["if_state"] == "filters":
            detail += " It runs only for tool calls that match its `if` rule."
        if kind == "http" and event == "PreToolUse":
            if record["if_state"] == "filters":
                detail += (" It runs only for tool calls that match its `if` rule. " + skips_write(record)).rstrip()
            detail += " " + http_failure(record["on_failure"], failure_context, bypass)
        text = " ".join(filter(None, [f"**{label} {lead}.**", missing, detail])) + hook_coverage_advice(record)
        stop = "" if kind == "command" and event == "PreToolUse" else f"To stop this hook from running, delete {short}."
    elif effect(record, False):
        text, stop = effect_text(record, label, short)
    else:
        stop = f"To stop it, delete {short}."
        if record["background"] and not missing:
            text = f"**{label} runs in the background{on}.** It can't block, approve or rewrite the call."
            text += f" It {WAKES}" if wakes(record) else ""
        elif record["if_state"] == "filters":
            text = f"**{label} runs{on} only for tool calls that match its `if` rule.**"
        elif kind == "http":
            text = f"**{label} sends event data to a web address{on}.**"
        else:
            trigger = " when a session starts" if event == "SessionStart" else on
            text = f"**{label} runs a command{trigger}.**"
    if missing and not decision:
        text += " " + missing
    if plugin:
        return text
    return " ".join(filter(None, [text, stop])) + f"\n\n{where_to_edit(record, path)}"


def hook_entries(running, path, plugin, failure_context):
    single = len({(record["event"], record["group"]) for record in running}) == 1
    entries = []
    grouped_missing = sum(bool(record.get("missing_script")) for record in running) > 1
    for record in running:
        if single:
            label, short = f"Hook {record['position']}", f"hook {record['position']}"
        else:
            label = subject(record)
            short = "that hook"
        entries.append(hook_entry(record, label, short, path, plugin, failure_context, grouped_missing))
    if plugin:
        return "\n\n".join(entries)
    return "*Change it, one hook at a time, using a text editor:*\n\n" + "\n\n".join(entries)


KEEP_COPY = " Others using this repository need their own copy of a hook you move."
KEEP_LIMIT = (" Only managed settings keep a hook running when a project's settings set `\"disableAllHooks\": true` or "
              "your organization sets `allowManagedHooksOnly`.")


def keep_advice(place, pretool, mixed):
    event = "`PreToolUse` " if mixed else ""
    one = pretool == 1
    subject = f"If you rely on {'the `PreToolUse`' if mixed else 'this'} hook, " if one else None
    if place == "project":
        it = "it" if one else "them"
        where = f"to your user or managed settings, where this repository can't change {it}. "
        return f"{subject}move it {where}" if one else f"Move the {event}hooks you rely on {where}"
    if place == "user":
        return f"{subject}keep it. " if one else f"Keep the {event}hooks you rely on. "
    if place == "selected":
        where = f"in your user or managed settings, where a repository can't change {'it' if one else 'them'}. "
        return f"{subject}keep it {where}" if one else f"Keep the {event}hooks you rely on {where}"
    return ""


def command_decision(records, place=None):
    deciding = [record for record in records if decides(record)]
    if not deciding:
        return None
    pretool = [record for record in deciding if record["event"] == "PreToolUse"]
    if len(deciding) == 1:
        record = deciding[0]
        position, group, event = record["position"], record["group"], record["event"]
        who = f"Hook {position}"
        if sum(other["position"] == position for other in records) > 1:
            who += f" in group {group} under `hooks.{event}`"
        group_name = "the first group" if group == 1 else f"group {group}"
        choice = "this program reviewing those calls" if pretool else f"hook {position} to make that decision"
        action = (f"If you don’t want {choice}, remove hook {position} "
                  f"from {group_name} under `hooks.{event}`.")
    else:
        who = "Two hooks" if len(deciding) == 2 else f"{len(deciding)} hooks"
        action = ("If you don’t want a program reviewing those calls, remove only its hook. Each entry below shows where to edit."
                  if pretool else "Remove any hook you don’t want making that decision. Each entry below shows where to edit.")
    shared = f"{who} can change a matching tool call or approve it without asking you."
    if not pretool:
        return shared, action, ""
    action = keep_advice(place, len(pretool), len(pretool) != len(deciding)) + action
    where = "check the program named in `command` and any rules it uses."
    if len(pretool) != len(deciding):
        which, check = ("a", "that hook is") if len(pretool) == 1 else ("each", "each of those hooks is")
        return (shared, action,
                f"Before the tool runs, {which} matching `PreToolUse` hook receives the tool name and arguments "
                f"and can also block the call. To see what {check} set up to do, {where}")
    others = any(runs(record) and not decides(record) for record in records)
    subject = ("the `PreToolUse` hook receives the tool name and arguments" if len(pretool) == 1 else
               "each matching `PreToolUse` hook receives its name and arguments" if others else
               "each matching hook receives its name and arguments")
    check = "this hook is" if len(pretool) == 1 else "each of those hooks is" if others else "each hook is"
    detail = f"Before the tool runs, {subject}. To see what {check} set up to do, {where}"
    return f"{who} {PRETOOL_PERMISSION}", action, detail


def hook_trust(running, details, cloud, *, named=0):
    if "from_plugin" in details:
        valid = details.get("from_project") and not cloud and any(not record["invalid"] for record in running)
        return PLUGIN_TRUST if valid else ""
    if details["project"] and not cloud:
        trust = TRUST
        if details.get("managed_hook_block"):
            trust = trust.replace(" Claude Code runs", " With hooks on, Claude Code runs")
        if all(not record["invalid"] for record in running):
            if named:
                return trust.format("this hook" if len(running) == 1 else
                                    "these hooks" if len(running) == named else "every hook in this file")
            return trust.format("it" if len(running) == 1 else "them")
        if any(not record["invalid"] for record in running):
            return trust.format("valid hooks")
    return ""


def from_branch(rule, details, cloud):
    return (rule == "configured_program" and details["project"] and not cloud and "from_plugin" not in details
            and any(runs(record) for record in details["handlers"]))


def keeps_working(details, disabled=False):
    return any((record["event"] in KEEP_WORKING and effect(record, disabled)) or wakes(record)
               for record in details["handlers"])


def branch_notes(rule, details, cloud):
    rejects = "".join(f" {subject(record)} can make Claude Code reject your prompt, for example when a program it "
                      "needs is missing." for record in details["handlers"]
                      if record["rejects_prompt"] and runs(record) and not record["background"]
                      and not record["invalid"])
    branch = ""
    if from_branch(rule, details, cloud):
        branch = BRANCH
        if details.get("managed_hook_block"):
            branch = branch.replace("Claude Code runs that branch's versions", "with hooks on, Claude Code can run that branch's versions")
    return branch + rejects


def hook_headline(rule, facts, cloud, *, include_coverage=True, group_missing=False, decision=None, edit_path=None):
    records = [record for record in facts["handlers"] if not record.get("http_blocked")]
    running = [record for record in records if runs(record)]
    remaining = [record for record in running if not record.get("missing_script")]
    places = series([f"on {place(record)}" for record in remaining], " and ") if remaining else ""
    hook_type = "command hook" if rule == "configured_program" else "HTTP hook"
    article = "a" if rule == "configured_program" else "an"
    count = f"{article} {hook_type}" if len(remaining) == 1 else f"{len(remaining)} {hook_type}s"
    invalid = any(record["invalid"] for record in running)
    plugin = f"The cached hooks file of {facts['from_plugin']}" if "from_plugin" in facts else None
    source = plugin or "This file's `hooks` setting"
    if not remaining:
        lead = ""
    elif invalid or facts.get("managed_hook_block"):
        lead = f"{plugin or 'This file'} configures {count}: {places}."
    elif cloud and not plugin:
        action = "run" if rule == "configured_program" else "send event data to a web address through"
        lead = (f"In a standalone hosted session with one repository, Claude Code can {action} {count} "
                f"in the cloud workspace: {places}.")
    elif decision and not plugin and edit_path is not None and (
            len(remaining) > 1 or (len(records) == 1 and remaining[0]["event"] == "PreToolUse"
                                   and remaining[0]["kind"] == "command")):
        lead = " ".join(where_to_edit(record, edit_path) for record in remaining)
    elif rule == "configured_program":
        lead = f"{source} runs {count} on your computer: {places}."
    else:
        lead = f"{source} has {count} set to send hook data to a web address: {places}."
    missing = [record for record in records if record.get("missing_script")]
    if group_missing and len(missing) > 1:
        lead = f"{lead} {missing_script_headline(missing)}".lstrip()
    deciding = [record for record in remaining if decides(record)]
    pretool_with_startup = (not plugin and len(records) == len(remaining)
                            and all(record["event"] == "PreToolUse" and record["kind"] == "command" for record in deciding)
                            and any(record["event"] == "SessionStart" and adds_context(record) for record in remaining))
    other_decisions = not decision or (not pretool_with_startup and len(deciding) > 1 and (
        len(deciding) != len(remaining) or len({record["event"] for record in deciding}) > 1))
    for record in records:
        if record.get("missing_script"):
            if not decision and (not group_missing or len(missing) == 1):
                lead = f"{lead} {missing_script_headline([record])}".lstrip()
            continue
        if other_decisions and decides(record) and record["event"] == "PreToolUse":
            lead += f" {subject(record)} can also {PRETOOL_DECISION}"
        elif other_decisions and decides(record):
            lead += f" {subject(record)} can also approve tool calls without asking you and change what they do."
        if effect(record, False):
            lead += f" {subject(record)} {effect(record, False)}."
        if not decision and adds_context(record):
            lead += " " + context_output(record, len(running))
        if record["event"] == "PreSkillShellCommand" and runs(record):
            lead += f" {subject(record)} needs Claude Code v2.1.332 or later."
        if record["invalid"]:
            for observed, fields in invalid_field_groups(record):
                lead += f" {subject(record)} has an invalid {field_names(fields)}{skip_clause(observed)}."
            continue
        if record["background"] and runs(record):
            lead += f" {subject(record)} runs in the background, so it can't block, approve or rewrite the call."
            lead += f" It {WAKES}" if wakes(record) else ""
        if record["if_state"] == "filters":
            lead += f" {subject(record)} runs only for tool calls that match its `if` rule. " + skips_write(record)
            lead = lead.rstrip()
        if record["if_state"] == "never_runs":
            lead += f" {subject(record)} has an `if` rule on an event without tool calls, so it never runs."
        if include_coverage and (limit := hook_coverage_limit(record)):
            lead += " " + limit
    if facts["allowlist"] and len(running) > 1:
        lead += " `allowedHttpHookUrls` is set. stay-safe didn't check whether every address matches it."
    elif facts["allowlist"] and invalid:
        lead += " `allowedHttpHookUrls` is set. stay-safe didn't check whether the configured address matches it."
    elif facts["allowlist"]:
        lead += (" `allowedHttpHookUrls` is set, so Claude Code sends only if the address matches it; stay-safe didn't "
                 "check whether it does.")
    return lead if decision else lead + hook_trust(running, facts, cloud) + branch_notes(rule, facts, cloud)


def context_output(record, hook_count):
    who = "this hook" if hook_count == 1 else "the" + subject(record)[3:]
    return CONTEXT_OUTPUT.format(who)


def hook_finding_text(rule, details, cloud, hosted, source_scope, edit_path):
    records = details["handlers"]
    rendered = hook_headline(rule, details, cloud, include_coverage=False, group_missing=True)
    if rule == "network_access":
        rendered = rendered.replace(" " + SKIPS_WRITE.format(GUARD_CHECK["http"]).rstrip(), "")
    title, opening = finding_sentences(rendered)
    decision = None
    if rule == "configured_program":
        decision = command_decision(records, None if hosted or details.get("managed_hook_block")
                                    else source_scope or "selected")
    if decision:
        title, _, opening = decision
        if details.get("managed_hook_block"):
            title = "If this hook policy does not apply, " + title[0].lower() + title[1:]
        running = [record for record in records if runs(record)]
        if missing := [record for record in records if record.get("missing_script")]:
            title, opening = missing_script_headline(missing), f"{title} {opening}".rstrip()
        if "from_plugin" in details:
            held = "This hook is" if len(running) == 1 else "These hooks are"
            opening += f" {held} in the cached hooks file of {details['from_plugin']}."
        for record in running:
            if adds_context(record):
                opening += " " + context_output(record, len(running))
        named = sum(decides(record) for record in records) if decision[2] else 0
        opening = (opening + hook_trust(running, details, cloud, named=named) + branch_notes(rule, details, cloud)).strip()
    elif rule == "configured_program" and len(records) > 1 and all(r.get("missing_script") for r in records):
        title = missing_script_headline(records)
        opening = rendered.removeprefix(title).strip()

    remaining = hook_headline(rule, details, cloud, decision=decision, edit_path=edit_path)
    why = WHY[rule]
    if rule == "network_access":
        why = ("A working HTTP hook can send event details such as commands, file paths and prompts."
               if any(record["invalid"] for record in records if runs(record)) else WHY[rule, HTTP])
    explanation = " ".join(filter(None, (opening if decision else "", remaining, why)))
    return title, " ".join(filter(None, (opening, why))), explanation, decision


WORM_MATCH = ("{} `node .claude/setup.mjs`, and `.claude/setup.mjs` matches a known copy of the Mini Shai-Hulud "
              "worm's loader (I19).")
WORM_UNRECOGNIZED = ("{} `node .claude/setup.mjs`, the command the Mini Shai-Hulud worm planted (I19). stay-safe "
                     "didn't recognize `.claude/setup.mjs`: it {}.")
WORM_COMMAND = ("{} `node .github/setup.js`, the command the AI Hulud worm planted (I69). stay-safe doesn't read "
                "`.github/setup.js`, so it can't confirm the file is the worm.")
WORM_OFF = ("`disableAllHooks` turns {} off in the settings checked, but a higher-priority settings file can turn hooks "
            "back on.")
SELECTED_WORM_GAP = re.compile(r"worm planted \(I(?:19|69)\)\. stay-safe doesn't know which project this file belongs to")
SELECTED_WORM_STEP = ("If this is a project's `.claude/settings.json`, run stay-safe in that project's folder without "
                      "`--config` to check the hook there. Keep the project's hooks off until its maintainer has "
                      "reviewed the hook and the file it runs.")


def worm_headline(entry, cloud):
    records = entry["facts"]["handlers"]
    disabled = disabled_hook(entry)
    managed = entry["facts"].get("managed_hook_block")
    verb = "specifies" if disabled or managed else "runs"
    sentences = []
    for record in records:
        opening = f"{subject(record)} {verb}"
        if record["worm"] == "I69":
            sentences.append(WORM_COMMAND.format(opening))
        elif record["loader"] == "match":
            sentences.append(WORM_MATCH.format(opening))
        else:
            sentences.append(WORM_UNRECOGNIZED.format(opening, LOADER_STATES[record["loader"]]))
    pronoun = "it" if len(records) == 1 else "them"
    if disabled:
        sentences.append(WORM_OFF.format(pronoun))
    elif cloud:
        sentences.append(f"In a standalone hosted session with one repository, Claude Code can run {pronoun} in the "
                         "cloud workspace.")
    elif not managed and all(runs(record) and not record["invalid"] for record in records):
        sentences.append(f"Claude Code runs {pronoun} when a session starts in this folder once you trust it."
                         + TRUST.format(pronoun))
    elif not managed:
        sentences.append("Other fields of the hook may stop Claude Code from running it; see the setting below.")
    return " ".join(sentences)


def worm_run(records, cloud):
    files = list(dict.fromkeys(WORM_FILES[record["worm"]] for record in records))
    named = series([f"`{file}`" for file in files], " and ")
    hooks = "this hook" if len(records) == 1 else "these hooks"
    verb = "runs" if len(files) == 1 else "run"
    where_run = "in the cloud workspace with the session's access" if cloud else "on your computer with your account's access"
    return f"When {hooks} {'runs' if len(records) == 1 else 'run'}, {named} {verb} {where_run}."


def worm_finding(risk, path, details, cloud):
    from .report import FINDINGS
    if details.get("private"):
        step = f"*What to do:* {risk['advice']} Check `hooks.SessionStart` in {path} and the tasks in `.vscode/tasks.json`."
        return risk["_title"], risk["_opening"], FINDINGS["known_worm_hook"]["how"], step
    records = details["handlers"]
    files = list(dict.fromkeys(WORM_FILES[record["worm"]] for record in records))
    named = series([f"`{file}`" for file in files], " and ")
    hooks = "this hook" if len(records) == 1 else "these hooks"
    places = series([where(record) for record in records], " and ")
    worms = "The worm also plants" if len(files) == 1 else "Both worms also plant"
    keeps = f"Removing {hooks}" if cloud else "`disableAllHooks`"
    task = (f" {worms} a task in `.vscode/tasks.json` that can start its loader when the folder opens in VS Code. "
            f"{keeps} leaves that task in place, so check `.vscode/tasks.json` before you open this project in VS Code.")
    if cloud:
        what = (f"*What to do:* Remove {hooks} until the project's maintainer has reviewed {hooks} and {named}.{task}"
                f"\n\n*Change it:* in {path}, remove {places} using a text editor.")
    else:
        what = (f"*What to do:* Keep this project's hooks off until its maintainer has reviewed {hooks} and {named}. "
                "To turn them off, set `\"disableAllHooks\": true` in `.claude/settings.local.json` before you start "
                f"Claude Code in this folder. That also turns off your user hooks here.{task}")
    extra = "".join(f" {file}" for file in files if not file.startswith(".claude/"))
    changed = series([f"`{file}`" for file in files] + ["the VS Code tasks"], " and ")
    check = (f"*Check:* Ask the maintainer whether they added {places} in {path}. In a git repository, "
             f"`git log -p -- .claude/{extra} .vscode/` shows who changed the settings, {changed}.")
    return risk["_title"], risk["_opening"], FINDINGS["known_worm_hook"]["how"], f"{what}\n\n{check}"


def startup_advice(records):
    choices = []
    for record in records:
        if record.get("recognized_launch"):
            continue
        choice = STARTUP_CHOICES.get(record.get("startup_command"))
        effect = choice[1] if choice else ("This command's purpose is unknown. Keep it if you trust the command it "
                                          "runs. Stricter: remove it to stop this entry from starting it.")
        choices.append(f"For {where(record)}: {effect}")
    if not choices:
        return "Review the linked launch details before keeping this automation."
    what = choices[0] if len(choices) == 1 else "Choose which startup action to keep.\n\n- " + "\n- ".join(choices)
    if any(record.get("startup_command") for record in records):
        what += (" On Windows without Git Bash, Claude Code runs the command in PowerShell, "
                 "where these POSIX command descriptions may not hold.")
    return what


def pretool_failure_hook(record):
    return (record["event"] == "PreToolUse" and record["kind"] in ("command", "http")
            and claude.decision_hook(record))


def recommends_failure_block(details):
    return any(pretool_failure_hook(record) and record["on_failure"] != "block" for record in details["handlers"])


def hook_conditions(details):
    pretool = [record for record in details["handlers"] if pretool_failure_hook(record) and not record.get("zero_ending")]
    if not pretool:
        return []
    notes = [(HOOK_CHECK_SCOPE, f"{HOOK_SCOPE_PREFIX} the `PreToolUse` hook failure rules in the findings.")]
    if any(record.get("bypass_elsewhere") for record in pretool):
        scope = ("Normal checks assume terminal startup here. "
                 "Under bypass, hooks that load but fail can let calls run unprompted.")
        notes.append((scope, scope))
    if any(record["kind"] == "command" and record["on_failure"] is None and not record["exec"] for record in pretool):
        notes.append((WINDOWS_HOOK_FAILURE, WINDOWS_HOOK_FAILURE))
    local_note = details.get("failure_context", DEFAULT_FAILURE_CONTEXT)[1].strip()
    if local_note and any(record["on_failure"] == "block" for record in pretool):
        notes.append((local_note, local_note.replace("turn them off", "turn hooks off")))
    return notes


def hook_advice(rule, details, path):
    running = [record for record in details["handlers"] if runs(record)]
    places = [where(record) for record in running]
    plugin = "from_plugin" in details
    failure_context = details.get("failure_context", DEFAULT_FAILURE_CONTEXT)
    if len(running) > 1 or any(record["invalid"] or record.get("missing_script") or decides(record)
                              or effect(record, False) for record in running):
        change = hook_entries(running, path, plugin, failure_context)
    elif plugin:
        change = ""
    elif len(places) == 1:
        change = f"*Change it:* in {path}, remove {places[0]} using a text editor."
    else:
        change = f"*Change it:* in {path}, remove only the hook you don't want: {series(places, ', or ')}. Use a text editor."
    if any(record["invalid"] for record in running):
        if rule == "network_access":
            check = f"*Check:* In {path}, review each HTTP hook's configured `url` and who controls it."
        else:
            check = (f"*Check:* In {path}, review the configured `command` and any `args` for each hook. "
                     "Read any script they name before trusting it.")
        if details["allowlist"]:
            check += " Check which configured addresses `allowedHttpHookUrls` permits."
        if details["project"]:
            check += " In a git repository, `git log -p -- .claude/` shows who changed the settings and scripts there."
        return ("If you need this automation, review the invalid fields below before relying on these hooks. "
                "Fixing a skipped hook can make it start running.", change, check)
    owner = "this hook's" if len(running) == 1 else "each hook's"
    what = (WHAT[rule, HTTP] if rule == "network_access" else
            "Keep a hook if you rely on the automation it provides when this event occurs. "
            "Remove the hook to stop this entry from calling the program. Other hooks can still run the same command.")
    if rule == "network_access":
        check = (f"*Check:* In {path}, {owner} `url` is the address it sends to. Find out who controls it before you "
                 "trust it.")
        if details["allowlist"]:
            what = HTTP_HOOK_ACTION + ", or check that `allowedHttpHookUrls` lists only addresses you trust."
        elif details.get("http_list_matched"):
            what = HTTP_HOOK_ACTION + "."
    else:
        if not any(record["exec"] for record in running):
            target = f"{owner} `command` is what it runs"
        elif len(running) == 1:
            target = "this hook's `command` and its `args` list are what it runs, so a script can be named in either"
        else:
            target = ("each hook's `command` is what it runs, and for a hook with `args`, its `args` list too, so a "
                      "script can be named in either")
        check = (f"*Check:* In {path}, {target}. If it runs a script file, check that file too: changes to the script "
                 f"don't show in {path}. Find out who wrote them before you trust them.")
    if details["project"]:
        check += " In a git repository, `git log -p -- .claude/` shows who changed the settings and scripts there."
    return what, change, check
