import json
import re
import sys

from . import claude, claude_startup
from .provenance import REPOSITORY, source_link
from .claude import decides
from .rules import AUTO_BASH_APPROVAL, HOSTS, PEERS, PROCESSES
from .claude_report_context import HARNESS, series
from .claude_report_finding_text import (blocked_allowance, blocked_elsewhere, heading_id, NO_UNSANDBOXED, READ_MODES,
                                         READ_SANDBOX_CHECK, READS)


GROUP_LABELS = ("Known worm commands", "Shell commands and permission mode", "Network access", "Programs Claude Code starts",
                "Claude Code release advisory")
NOTE = "Claude Code combines settings from multiple files."
USER_SETTINGS = "~/.claude/settings.json"
NPM_CACHE = "Sandboxed `npm install` needs a writable cache. Add `cache=.npm-cache` to the project's `.npmrc`."
BACKUP = "~/claude-settings-backup.json"


def group_claude_findings(risks):
    flags, visible, sources = [], [], {}
    for risk in risks:
        if claude_startup.is_startup_flag(risk):
            flags.append(risk)
            continue
        if "_web_group" in risk or (risk["rule"] == "saved_approval" and not claude.credential_note(risk["configured_evidence"])):
            source = ("web", risk["_web_group"]) if "_web_group" in risk else risk["entry"].partition(":")[0]
            group = sources.setdefault(source, [])
            group.append(risk)
            if len(group) > 1:
                continue
        visible.append(risk)
    return flags, visible, {id(group[0]): group for group in sources.values() if len(group) > 1}


def approval_summary(group, location):
    programs = []
    dropped = []
    broad = all_commands = powershell = narrower = unclear = 0
    for risk in group:
        notes = risk["configured_evidence"]
        program = next((note.removeprefix("program: ") for note in notes if note.startswith("program: ")), None)
        if risk.get("_auto_code"):
            dropped.append(risk["entry"].rsplit(".", 1)[1])
        elif "tool: PowerShell" in notes:
            powershell += 1
        elif "broad: every command" in notes:
            all_commands += 1
        elif risk.get("_whole_program"):
            broad += 1
            if program:
                programs.append(f"`{program}`")
        elif program:
            narrower += 1
        else:
            unclear += 1
    lines = [f"{len(group)} saved approvals{location}."]
    if dropped:
        noun = "rule" if len(dropped) == 1 else "rules"
        lines.append(f"Auto mode drops {noun} {series(dropped, ' and ')}.")
    if broad:
        verb = "covers" if broad == 1 else "cover"
        qualifier = "including " if broad > len(programs) else ""
        names = f" ({qualifier}{series(list(dict.fromkeys(programs)))})" if programs else ""
        lines.append(f"{broad} {verb} every use of a program{names}.")
    if all_commands:
        verb = "covers" if all_commands == 1 else "cover"
        lines.append(f"{all_commands} {verb} every Bash command.")
    if powershell:
        verb = "covers" if powershell == 1 else "cover"
        lines.append(f"{powershell} {verb} every PowerShell command.")
    if narrower:
        noun = "rule" if narrower == 1 else "rules"
        lines.append(f"{narrower} narrower {noun}.")
    if unclear:
        lines.append(f"{unclear} unclear scope.")
    if blocked_allowance(group[0]) or blocked_elsewhere(group[0]):
        lines.insert(1, "A deny rule blocks these commands.")
    return " ".join(lines)


def grouped_changes(risks, source_scopes, sandbox_edit_source, remaining_asks, option_note):
    from .report import fix_priority, ordered
    edits, individual = {}, []
    targets = {"user": "user settings", "project": ".claude/settings.json"}
    targets.update({scope: source for source, scope in source_scopes.items() if scope in targets})
    positions = {id(risk): number for number, risk in enumerate(risks, 1)}
    for risk in sorted(ordered(risks), key=lambda risk: fix_priority(risk["rule"])):
        number = positions[id(risk)]
        rule = risk["rule"]
        source = risk["entry"].partition(":")[0]
        sandbox_key = (sandbox_edit_source or source, "sandbox")
        permission = risk.get("_permission_change")
        if rule == READS and not risk.get("_managed_advice"):
            key = sandbox_key
            extra = {"set": {"sandbox.enabled": True, "sandbox.failIfUnavailable": True,
                             "sandbox.allowUnsandboxedCommands": False},
                     "add_examples": {"permissions.deny": ["Read(~/.aws/**)"]} if risk["_read_example"] else {}}
        elif rule == PROCESSES.id and sandbox_key in edits:
            edits[sandbox_key]["findings"].append(number)
            continue
        elif permission:
            target, setting, _ = permission
            key = (targets.get(target, source), setting)
            extra = {"rules": []}
            if risk.get("_managed_path"):
                extra["managed"] = True
        else:
            individual.append(number)
            continue
        edit = edits.setdefault(key, {"file": key[0], "setting": key[1], **extra, "findings": []})
        if permission:
            edit["rules"] = list(dict.fromkeys([*edit["rules"], *permission[2]]))
        edit["findings"].append(number)
        if risk.get("_process_ask") and risk["_process_deny"]:
            ask = edits.setdefault((source, "permissions.ask"), {"file": source, "setting": "permissions.ask",
                                                                 "rules": [], "findings": []})
            ask["rules"].append("Bash(kill *)")
            ask["findings"].append(number)
    for source, rules in remaining_asks.items():
        edit = edits.setdefault((source, "permissions.ask"), {"file": source, "setting": "permissions.ask",
                                                             "rules": [], "findings": []})
        edit["rules"] = list(dict.fromkeys(rules + edit["rules"]))
        notes = []
        if option_note and any(rule.startswith("Bash(git -") for rule in rules):
            notes.append(option_note)
            option_note = ""
        if any(rule.startswith("Bash(npm ") for rule in rules):
            notes.append(claude.PUBLISH_NOTE)
        if any(risk["rule"] == "commands_without_prompts" and risk["entry"] == f"{source}:permissions.defaultMode"
               for risk in risks):
            notes = ["Leave bypass mode. These rules prompt for matching calls even in interactive bypass mode."]
        edit["note"] = " ".join(notes)
    for edit in edits.values():
        edit["findings"].sort()
    return {"edits": list(edits.values()), "individual_findings": sorted(individual)}


class SettingsProposal:
    def __init__(self, changes, readers, scopes, uncertain, locked, policy_unknown):
        self.changes = changes
        self.locked = locked
        self.scopes = scopes
        self.files = {source: reader.web_settings for source, reader in readers.items()
                      if source.startswith("settings-") and source not in uncertain and not policy_unknown}
        self.enabling = {}
        for edit in changes["edits"]:
            source = edit["file"]
            if locked and edit["setting"].startswith("permissions."):
                edit["managed"] = True
            if source not in self.files:
                if locked and edit["setting"] == "sandbox":
                    edit["add_examples"] = {}
                continue
            if edit["setting"] == "sandbox":
                sandbox = self.files[source].get("sandbox", {})
                for field, value in edit["set"].items():
                    name = field.split(".")[1]
                    if not isinstance(sandbox, dict) or not isinstance(sandbox.get(name, value), bool):
                        self.conflict(source, field, str(value).lower())
                    elif sandbox.get(name) != value:
                        self.include(source, "sandbox", name, value)
                if edit["add_examples"]:
                    self.enabling[source] = edit
                    edit["add_examples"] = {}
            elif edit["setting"] in ("permissions.ask", "permissions.deny"):
                rules = [rule for rule in edit["rules"] if rule != claude.ENV_READ or
                         (scopes.get(source) == "project" and not claude.project_wildcard_limit())]
                self.permissions(source, edit["setting"].split(".")[1], rules)

    def replace_bypass(self):
        if not self.locked and (paste := self.changes.get("paste")):
            source = paste["file"]
            permissions = self.files[source].get("permissions")
            if isinstance(permissions, dict) and permissions.get("defaultMode") == "bypassPermissions":
                self.include(source, "permissions", "defaultMode", "default")

    def home_env(self, source):
        sandbox = self.files[source].get("sandbox", {})
        filesystem = sandbox.get("filesystem", {}) if isinstance(sandbox, dict) else None
        current = filesystem.get("denyRead", []) if isinstance(filesystem, dict) else None
        if not isinstance(current, list) or not all(isinstance(item, str) for item in current):
            self.conflict(source, "sandbox.filesystem.denyRead", "a list of paths")
            return False
        return self.include(source, "sandbox", "filesystem", {"denyRead": ["~/**/.env"]})

    def include(self, source, table, key, value):
        paste = self.changes.setdefault("paste", {"file": source, "settings": {}})
        if paste["file"] == source:
            paste["settings"].setdefault(table, {})[key] = value
            return True
        return False

    def conflict(self, source, field, value):
        self.changes.setdefault("manual", []).append({"file": source, "setting": field, "use": value})

    def permissions(self, source, key, rules):
        if not rules or self.locked:
            return False
        table = self.files[source].get("permissions", {})
        current = table.get(key, []) if isinstance(table, dict) else None
        if not isinstance(current, list) or not all(isinstance(item, str) for item in current):
            self.conflict(source, f"permissions.{key}", "a list of rules")
            return False
        paste = self.changes.get("paste", {})
        if paste.get("file") == source:
            existing = paste["settings"].get("permissions", {}).get(key, [])
            rules = list(dict.fromkeys(existing + rules))
        return self.include(source, "permissions", key, rules)

    def reads(self, sources, rules):
        included = []
        for source in sources:
            if source not in self.files:
                continue
            project = self.scopes.get(source) == "project"
            additions = [rule for rule in rules if (rule == claude.ENV_READ) == project]
            if self.permissions(source, "deny", additions):
                included = additions
        return included


EDIT_COST = "`Edit` asks before every file edit."


def paste_lines(report, files, multiple_settings, approvals, approval_steps):
    changes = report["grouped_changes"]
    paste = changes.get("paste", {})
    source = paste.get("file")
    settings = paste.get("settings", {})
    selected = report.get("_discovered") is False
    locations = [source] if source else []
    scopes = report.get("_source_scopes", {})
    user = next((name for name, scope in scopes.items() if scope == "user"), "user settings")
    web = any(risk.get("_web_shell") for risk in report["risks"])
    separate_user = user != source and (
        any(edit["file"] == user and not edit.get("managed") for edit in changes["edits"])
        or web or any(risk["rule"] == PEERS.id for risk in report["risks"]))
    locations.extend(name for name in dict.fromkeys(approvals.values())
                     if name != source and not (separate_user and name == user))
    if selected and report["_selection_count"] > 1:
        edited = {edit["file"] for edit in changes["edits"] if not edit.get("managed")}
        edited.update(item["file"] for item in changes.get("manual", []))
        for number in changes["individual_findings"]:
            risk = report["risks"][number - 1]
            if risk["rule"] != PEERS.id:
                edited.add(risk["entry"].partition(":")[0])
        edited.update(locations)
        locations = [name for name in report["sources_read"] if name.startswith("settings-") and name in edited]
    lines = []
    if separate_user:
        path = '"$CLAUDE_CONFIG_DIR/settings.json"' if report.get("_custom_home") else USER_SETTINGS
        check = "A selected scan skips other files. " if selected else ""
        backup = "copy it first if not already copied" if selected and multiple_settings else "copy it first"
        lines += [f"User file: {backup}. If absent, start with `{{}}`. Undo: restore the copy or delete only if new. "
                  f"{check}To check it separately, use `--config {path}`.", ""]
    for item in changes.get("manual", []):
        lines += [f"Correct `{item['setting']}` manually in {change_location(item['file'], files)}. Use {item['use']}.", ""]
    if any("Bash(git push *)" in edit.get("rules", []) for edit in changes["edits"]):
        path = "docs/rules.md#let-claude-push-feature-branches"
        link = source_link(report["provenance"]["source_revision"], path) or f"{REPOSITORY}/blob/main/{path}"
        lines += [f"Ask each time or [allow feature pushes]({link}).", ""]
    if not locations:
        if not separate_user and report["risks"]:
            lines += ["Rescan with the same options." if selected else "Rescan after edits.", ""]
        return lines
    location = change_location(locations[0], files)
    permissions = settings.get("permissions", {})
    asks = permissions.get("ask", [])
    costs = []
    sandbox = settings.get("sandbox", {})
    if any(key != "filesystem" for key in sandbox):
        costs.append("Sandboxing can stop tools or connections. Pushing and installing need allowed sites. "
                     "Bash can use an allowed registry for publishing, subject to other checks. "
                     "On Linux with Claude Code 2.1.358, `git add -A` can fail even if staging by name works.")
    if sandbox:
        costs.append(NPM_CACHE)
    denies = permissions.get("deny", [])
    credentials = [name for name, rule in (("SSH", "Read(~/.ssh/**)"), ("AWS", "Read(~/.aws/**)")) if rule in denies]
    if credentials:
        costs.append(f"Blocked {series(credentials, ' or ')} files can break tools.")
    if claude.ENV_READ in denies or "filesystem" in sandbox:
        variants = any(risk.get("_env_label", "`.env`") != "`.env`" for risk in report["risks"])
        note = "" if variants else " `.env.example` stays readable. Add `.env.local` by name."
        costs.append("Sandboxed test or dev runs loading `.env` fail." + note)
    if "defaultMode" in permissions:
        costs.append("Leaving bypass can prompt for commands and edits.")
    if "Edit" in asks:
        costs.append(EDIT_COST)
    if asks:
        example = " like opening PRs" if "Bash(gh pr create *)" in asks else ""
        costs.append(f"Prompts can pause unattended work{example}.")
    lines.extend(f"- {cost}" for cost in costs)
    if costs:
        lines.append("")
    targets = series([change_location(name, files) for name in locations], " and ")
    command = files.get(locations[0]) == USER_SETTINGS
    caution = "Keep copies private."
    if paste:
        caution = ("Keep private settings copies out of Git. Delete them when done." if len(locations) > 1 else
                   "Keep this private settings copy out of Git and delete it when done.")
    lines += [f"Before you edit, copy {targets}. {caution}", ""]
    if command:
        lines += ["```sh", f"cp -i {USER_SETTINGS} {BACKUP}", "```", ""]
    if paste:
        manual = "Do other steps manually."
        if approvals:
            steps = series(approval_steps, " and ")
            topic = "web access and approvals" if web else "saved approvals"
            manual = f"Handle {topic} ({steps}) and other steps manually."
        lines += [f"Merge into {change_location(source, files)}. Merge objects, replace shown values, append missing items, keep the rest. {manual}", ""]
    if sandbox.get("failIfUnavailable"):
        lines += ["Without the sandbox, Claude Code won't start. [Linux and WSL2](https://code.claude.com/docs/en/sandbox-setup) need bubblewrap and socat. "
                  "Ubuntu may need AppArmor setup. "
                  "On native Windows, omit the sandbox section.", ""]
    if paste:
        lines += ["```json", json.dumps(settings, indent=0 if selected and multiple_settings else 1, separators=(",", ":")), "```", ""]
    scan = "Rescan" if report.get("_discovered") else "Rescan each file separately" if multiple_settings else "Rescan with the same options"
    lines += [f"{scan}. To undo, copy your backup over {location}.", ""]
    if len(locations) > 1:
        others = series([change_location(name, files) for name in locations[1:]], " and ")
        lines += [f"Restore {others} from its own copy." if len(locations) == 2 else
                  f"Restore {others} from their respective copies.", ""]
    if command:
        lines += ["```sh", f"cp {BACKUP} {USER_SETTINGS}", "```", ""]
    return lines


def finding_target(number):
    return heading_id(f"{HARNESS} finding {number}")


def finding_links(numbers, single="finding", *, compact=False):
    if compact:
        return series([f"[{number}](#{finding_target(number)})" for number in numbers], " and ")
    if len(numbers) == 1:
        return f"[{single} {numbers[0]}](#{finding_target(numbers[0])})"
    return "findings " + series([f"[{number}](#{finding_target(number)})" for number in numbers], " and ")


def change_location(source, files):
    if source == "user settings":
        return "your user settings"
    alternate = source if source == ".claude/settings.json" else f"<{source}>"
    return f"`{files.get(source, alternate)}`"


def default_mode_edit(location):
    return f"Set `permissions.defaultMode` to `default` in {location}."


def individual_change(risk, report, files):
    rule = risk["rule"]
    source = risk["entry"].partition(":")[0]
    location = change_location(source, files)
    if rule == PEERS.id:
        return 'Set `crossSessionInbound` to `"refuse"` in your user settings.'
    if rule == "commands_without_prompts" and report.get("_source_scopes", {}).get(source) not in (None, "project"):
        if source in report.get("_scoped_bypass", {}):
            return f"To stop requesting bypass in VS Code or other projects, set `permissions.defaultMode` to `default` in {location}."
        return default_mode_edit(location)
    details = report.get("_hooks", {}).get(risk["entry"])
    if details and "from_plugin" not in details and any(
        decides(record) and record.get("monitor_permission") and record["monitor_rewrite"] == "matcher"
        for record in details["handlers"]
    ):
        return ("Include `Monitor` in each `PreToolUse` matcher with `Bash` and without `Monitor` "
                f"(such as `Bash|Monitor`) in {location}, "
                "or add `Monitor` to `permissions.deny`.")
    return ""


def changes_markdown(report, risks, files, conditions, compact_launches, shared_fixes, separate, multiple_settings):
    changes = report["grouped_changes"]
    paste = changes.get("paste", {})
    markdown_numbers = {id(risk): number for number, risk in enumerate(risks, 1)}
    links = {position: markdown_numbers[id(risk)] for position, risk in enumerate(report["risks"], 1)
             if id(risk) in markdown_numbers}
    steps = []
    bypass_findings = dict(conditions.for_placement("bypassPermissions"))
    web = {n: risk for n, risk in enumerate(risks, 1) if "_web_group" in risk}
    for edit in changes["edits"]:
        source, setting = edit["file"], edit["setting"]
        location = change_location(source, files)
        included = paste["settings"] if paste.get("file") == source else {}
        if setting == "sandbox":
            step = (f"Set `sandbox.enabled` and `sandbox.failIfUnavailable` to `true` and "
                    f"{NO_UNSANDBOXED} in {location}")
            if "sandbox" in included:
                step = f"Use the sandbox settings below in {location}"
            for field, examples in edit["add_examples"].items():
                if field == "permissions.deny" and included.get("permissions", {}).get("deny"):
                    continue
                step += f", and add {series([f'`{rule}`' for rule in examples], ' and ')} to `{field}`"
            step += "."
            if sys.platform == "win32":
                step = f"In WSL2, {step[0].lower()}{step[1:]}"
        else:
            shown = included.get("permissions", {}).get(setting.split(".")[1], [])
            rules = [f"`{rule}`" for rule in edit["rules"] if rule not in shown]
            if any(rule in shown for rule in edit["rules"]):
                rules.insert(0, "the ask rules below" if setting == "permissions.ask" else "the deny rule below")
            if edit.get("managed"):
                step = f"Ask your administrator to add {series(rules, ' and ')} to managed `{setting}`."
            else:
                step = f"Add {series(rules, ' and ')} to `{setting}` in {location}."
            if setting == "permissions.ask" and "Edit" in edit["rules"] and "Edit" not in shown:
                step += f" {EDIT_COST}"
        numbers = sorted(links[position] for position in edit["findings"])
        if setting == "sandbox":
            for n, risk in list(web.items()):
                if risk["_web_shell"] and risk["_web_group"] in ("discovery", source):
                    step = f"{risk['_web_action']} {step}"
                    numbers.insert(0, n)
                    del web[n]
        sharing = [n for n in numbers if risks[n - 1].get("_sharing")]
        covered = [n for n in numbers if n not in sharing]
        compact = bool(covered and sharing and not included)
        if covered:
            step += f" Covers {finding_links(covered, compact=compact)}."
        if sharing:
            step += f" See {finding_links(sharing, compact=compact)}."
            if setting == "permissions.ask" and included:
                approvals = risks[sharing[0] - 1]["_remaining_approvals"]
                auto = any(entry["name"] == "bash-ask" and (report.get("_discovered") or entry["source"] == source)
                           for entry in report["catalog"])
                prompt = "normally prompt" if auto else "prompt"
                step += f" Matching calls {prompt} you. Remove broad {approvals} grants."
        if edit.get("note"):
            step = edit["note"] + " " + step if source in bypass_findings else step + " " + edit["note"]
        if any(rule == "Bash" or rule.startswith("Bash(") for rule in edit.get("rules", ())):
            step += conditions.first(claude.BASH_RULE_LIMIT, numbers[0] if numbers else 0, suffix=".")
        steps.append((step, numbers))
    remaining = []
    hook_failures, hook_findings = {}, []
    for finding_number in sorted(links[position] for position in changes["individual_findings"] if position in links):
        risk = risks[finding_number - 1]
        if "_web_group" in risk:
            if finding_number in web:
                steps.append((f"{risk['_web_action']}{risk['_web_setup']} See {finding_links([finding_number])}.", [finding_number]))
            continue
        details = report.get("_hooks", {}).get(risk["entry"], {})
        failing = ([record for record in details.get("handlers", ())
                    if record.get("bypass_on_failure") or record.get("bypass_elsewhere")]
                   if "from_plugin" not in details else [])
        if failing:
            source = risk["entry"].partition(":")[0]
            hook_failures.setdefault(source, []).extend(failing)
            hook_findings.append(finding_number)
        if step := individual_change(risk, report, files):
            if risk["rule"] == "commands_without_prompts":
                source = risk["entry"].partition(":")[0]
                steps.append((f"{step} Covers {finding_links(bypass_findings[source])}.", [finding_number]))
            else:
                steps.append((f"{step} Covers {finding_links([finding_number])}.", [finding_number]))
        elif not failing and (finding_number not in compact_launches or risk.get("_alias_repair")) and finding_number not in shared_fixes:
            remaining.append(finding_number)
    if hook_failures:
        targets = []
        for source, hooks in hook_failures.items():
            positions = series([f"matcher group {hook['group']}, hook {hook['position']}"
                                for hook in sorted(hooks, key=lambda hook: (hook["group"], hook["position"]))], " and ")
            targets.append(f"in {change_location(source, files)} under `hooks.PreToolUse`, {positions}")
        step = f'Set `"onFailure": "block"` {series(targets, " and ")}. Covers {finding_links(hook_findings)}.'
        steps.append((step, hook_findings))
    if shared_fixes:
        numbers = sorted(shared_fixes)
        if separate:
            links = ", ".join(f"[{number}](#{finding_target(number)})" for number in numbers)
            step = f"Shared [launch fix](#{finding_target(numbers[0])}) — {links}."
        else:
            step = f"Use the shared [launch fix](#{finding_target(numbers[0])}). Covers {finding_links(numbers)}."
        steps.append((step, numbers))
    heading = "What to change"
    lines = [f"## {heading}", ""]
    approvals = {}
    for n, risk in enumerate(risks, 1):
        source = risk["entry"].partition(":")[0]
        if (risk["rule"] == "saved_approval" or "_web_group" in risk) and source.startswith("settings-"):
            approvals[n] = source
    approval_steps = []
    references = {}
    for number, (step, covered) in enumerate(sorted(steps, key=lambda item: item[1][0] if item[1] else 0), 1):
        lines.append(f"{number}. {step}")
        if any(n in approvals for n in covered):
            approval_steps.append(f"step {number}")
        for finding_number in covered:
            references[finding_number] = f"[{heading} step {number}](#{heading_id(heading)})"
    if steps:
        lines.append("")
    if remaining:
        lines += [f"See {finding_links(remaining, 'the fix in finding')}.", ""]
    if any(risk["rule"] == HOSTS.id for risk in risks):
        lines += ["Choose required hosts before restricting the sandbox allowlist.", ""]
    elif paste.get("settings", {}).get("sandbox", {}).get("enabled") and any(risk.get("_mode") == "auto" for risk in risks):
        lines += ["Check hosts outside the sandbox allowlist.", ""]
    if report.get("_discovered") is False and (paste or approvals or changes["edits"] or changes.get("manual") or multiple_settings):
        order = " (in argument order)" if report["_selection_count"] > 1 else ""
        lines[:0] = [f"`<settings-1>` = first `--config` file{order}.", ""]
    approval_steps.extend(f"finding {n}" for n in approvals if n not in references)
    lines.extend(paste_lines(report, files, multiple_settings, approvals, approval_steps))
    return lines, references


def mode_dependencies(numbers):
    if len(numbers) == 1:
        return f"Finding {numbers[0]} depends on that mode."
    labels = (f"{numbers[0]}–{numbers[-1]}" if numbers[-1] - numbers[0] + 1 == len(numbers)
              else series(list(map(str, numbers)), " and "))
    return f"Findings {labels} depend on that mode."


class SharedConditions:
    def __init__(self):
        self.placements = {}
        self.project_mode_shown = False

    def add(self, placement, condition, finding):
        uses = self.placements.setdefault(placement, {}).setdefault(condition, [])
        first = uses[0] if uses else None
        uses.append(finding)
        return first

    def for_placement(self, placement):
        return self.placements.get(placement, {}).items()

    def has_first(self, condition):
        return condition in self.placements.get("first", {})

    def first(self, condition, finding, suffix=""):
        return f" {condition}{suffix}" if self.add("first", condition, finding) is None else ""

    def linked_check(self, conditions, finding):
        earlier, sentences = set(), []
        for condition in conditions:
            if (owner := self.add("first", condition, finding)) is None:
                sentences.append(condition)
            elif owner != finding:
                earlier.add(owner)
        if earlier:
            links = series([finding_links([number]) for number in sorted(earlier)], " and ")
            sentences.append(f"See {links} for when this server starts without asking.")
        return "".join(f" {sentence}" for sentence in sentences)

    def hook_check(self, finding):
        return "".join(f" {check}" for (check, _), uses in self.for_placement("hook") if uses == [finding])

    def limits(self):
        return [f"- {shared}" for (_, shared), uses in self.for_placement("hook") if len(uses) > 1]

    def bash_advice(self, text, finding):
        limit = claude.BASH_RULE_LIMIT
        if limit not in text or self.first(limit, finding):
            return text
        return re.sub(re.escape(claude.BASH_COMMAND_SPELLING) + r" ([a-z])",
                      lambda match: match[1].upper(), text)

    def opening(self, files, settings, sandbox_paragraphs, catalog, sandbox_edit_source, *, selected,
                sandbox_on_source, uncertain_sources, uncertain_project_auto, uncertain_sandbox_findings, scoped_bypass):
        multiple_settings = len(settings) > 1
        off = READ_SANDBOX_CHECK["off"]
        reads = self.for_placement("read")
        sandbox_on_sources = {source for note, uses in reads
                              if note != off and note in READ_SANDBOX_CHECK.values()
                              for _, source in uses}
        auto_notes = {source: note for note, uses in reads if AUTO_BASH_APPROVAL in note for _, source in uses}
        explicit_modes = {entry["source"]: entry["observations"][0] for entry in catalog
                          if entry["name"] == "permissions.defaultMode"}
        def mode_may_not_load(mode, sources):
            return ((mode == "auto" and uncertain_project_auto)
                    or any(source in uncertain_sources and explicit_modes.get(source) == mode for source in sources))

        sentences, placed = [], set()
        for mode in ("auto", "bypassPermissions"):
            for source, numbers in self.for_placement(mode):
                note = READ_MODES[mode]
                if mode == "auto":
                    default = note if explicit_modes.get(source) == "auto" else f"In auto mode, {AUTO_BASH_APPROVAL}."
                    note = auto_notes.get(source, default)
                placed.add((mode, source))
                if multiple_settings:
                    note = label_condition(note, [f"`{files.get(source, source)}`"])
                if mode == "bypassPermissions" and source in scoped_bypass:
                    self.project_mode_shown = True
                    note = (f"Among files checked, `.claude/settings.json` selects {scoped_bypass[source]} for terminal startup. "
                            f"Bypass from `{files[source]}` can apply in VS Code or other projects.")
                if mode_may_not_load(mode, (source,)):
                    note = conditional_settings(note)
                sentences.append(f"{note} {mode_dependencies(numbers)}")
        for note, uses in reads:
            mode = ("auto" if AUTO_BASH_APPROVAL in note else
                    "bypassPermissions" if note == READ_MODES["bypassPermissions"] else None)
            sources = [source for _, source in uses if (mode, source) not in placed
                       and (note != off or (None not in sandbox_paragraphs and source not in sandbox_paragraphs))]
            if sources:
                if mode:
                    uncertain = mode_may_not_load(mode, sources)
                else:
                    uncertain = any(number in uncertain_sandbox_findings for number, source in uses if source in sources)
                if multiple_settings or (note == off and sandbox_edit_source):
                    if note == off and sandbox_edit_source:
                        names = [change_location(entry["source"], files) for entry in catalog
                                 if entry["name"] == "sandbox.enabled" and entry["observations"] == ["false"]]
                    elif note in READ_SANDBOX_CHECK.values() and sandbox_on_source:
                        names = [f"`{files.get(sandbox_on_source, sandbox_on_source)}`"]
                    else:
                        names = [f"`{files.get(source, source)}`" for source in sources]
                    names = list(dict.fromkeys(names))
                    if note == off:
                        note = f"The Bash sandbox is off in {series(names, ' and ')}."
                        if selected and multiple_settings and set(settings).difference(sources, sandbox_on_sources):
                            note += " See Claude Code setup for the sandbox state of the other files."
                    else:
                        note = label_condition(note, names)
                sentences.append(conditional_settings(note) if uncertain else note)
        return [" ".join(sentences), ""] if sentences else []


def conditional_settings(sentence):
    return f"If Claude Code loads these settings, {sentence[0].lower()}{sentence[1:]}"


def label_condition(note, names):
    label = series(names, " and ")
    if note.startswith("This file selects "):
        verb = "selects" if len(names) == 1 else "select"
        return f"{label} {verb} {note.removeprefix('This file selects ')}"
    if note.startswith("The Bash sandbox is on,"):
        return note.replace(" is on,", f" is on in {label},", 1)
    if " sessions start " in note:
        return note.replace(" sessions start ", f" sessions with {label} start ", 1)
    return note.replace("In auto mode,", f"In auto mode with {label},", 1)
