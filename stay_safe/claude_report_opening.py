import re
import sys

from . import claude
from .claude import COLON_TEXT, CREDENTIAL_NOTE, decides, UNCERTAIN_BASH, UNCERTAIN_BASH_DENY
from .rules import (
    AUTO_BASH_APPROVAL, BROAD_WRITES, DELETES, EXCLUDED_COMMANDS, EXTERNAL_IMPORT, FALLBACK,
    GLOBAL_INSTRUCTIONS, INSTRUCTED_DATABASE, INSTRUCTED_DELETES, INSTRUCTED_EDITS, INSTRUCTED_ENV_READS,
    INSTRUCTED_PUSHES, PARENT_INSTRUCTION, PEERS, PLUGIN_INSTALLS, PROCESSES, PUSHES, SHELL_PREFIX, SOCKETS,
    UNIX_SOCKET,
)
from .claude_report_context import HARNESS, series
from .claude_report_finding_text import (
    blocked_allowance, blocked_elsewhere, heading_id, HEADLINES, NO_UNSANDBOXED, READ_MODES, READ_REACH,
    READ_SANDBOX_CHECK, READS, scope, SCOPED_DENY,
)
from .claude_report_permissions import RELEASE_EXPLANATION


GROUP_LABELS = ("Known worm commands", "Shell commands and permission mode", "Network access", "Programs Claude Code starts")
NOTE = ("*Before you change anything:* Claude Code combines settings from several files, and a `--permission-mode` "
        "flag or managed settings can override yours. If you change a setting, run stay-safe again.")


def grouped_changes(risks, source_scopes, sandbox_edit_source):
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
        if rule == READS:
            key = sandbox_key
            extra = {"set": {"sandbox.enabled": True, "sandbox.failIfUnavailable": True,
                             "sandbox.allowUnsandboxedCommands": False},
                     "add_examples": {"sandbox.filesystem.denyRead": ["~/.ssh"]}}
        elif rule == PROCESSES.id and sandbox_key in edits:
            edits[sandbox_key]["findings"].append(number)
            continue
        elif permission:
            target, setting, _ = permission
            key = (targets.get(target, source), setting)
            extra = {"rules": []}
        else:
            individual.append(number)
            continue
        edit = edits.setdefault(key, {"file": key[0], "setting": key[1], **extra, "findings": []})
        if permission:
            edit["rules"] = list(dict.fromkeys([*edit["rules"], *permission[2]]))
        edit["findings"].append(number)
    for edit in edits.values():
        edit["findings"].sort()
    return {"edits": list(edits.values()), "individual_findings": sorted(individual)}


def finding_target(number):
    return heading_id(f"{HARNESS} finding {number}")


def finding_links(numbers, *, capitalized=False):
    noun = "finding" if len(numbers) == 1 else "findings"
    if capitalized:
        noun = noun.capitalize()
    if len(numbers) == 1:
        return f"[{noun} {numbers[0]}](#{finding_target(numbers[0])})"
    return f"{noun} " + series([f"[{number}](#{finding_target(number)})" for number in numbers], " and ")


def change_location(source, files):
    if source == "user settings":
        return "your user settings"
    alternate = source if source == ".claude/settings.json" else f"<{source}>"
    return f"`{files.get(source, alternate)}`"


def individual_change(risk, report, files):
    rule = risk["rule"]
    source = risk["entry"].partition(":")[0]
    location = change_location(source, files)
    if rule == PEERS.id:
        return ('Set `autoMode.classifyAllShell` to `true` in your user settings, '
                'or set `crossSessionInbound` to `"refuse"` there.')
    if rule == "commands_without_prompts" and report.get("_source_scopes", {}).get(source) not in (None, "project"):
        return f"Set `permissions.defaultMode` to `default` in {location}."
    details = report.get("_hooks", {}).get(risk["entry"])
    if details and "from_plugin" not in details and any(
        decides(record) and record.get("monitor_permission") and record["monitor_rewrite"] == "matcher"
        for record in details["handlers"]
    ):
        return ("Include `Monitor` in each `PreToolUse` matcher with `Bash` and without `Monitor` "
                f"(such as `Bash|Monitor`) in {location}, "
                "or add `Monitor` to `permissions.deny`.")
    return ""


def changes_markdown(report, risks, files, conditions):
    changes = report["grouped_changes"]
    markdown_numbers = {id(risk): number for number, risk in enumerate(risks, 1)}
    links = {position: markdown_numbers[id(risk)] for position, risk in enumerate(report["risks"], 1)}
    steps = []
    for edit in changes["edits"]:
        source, setting = edit["file"], edit["setting"]
        location = change_location(source, files)
        if setting == "sandbox":
            step = (f"Set `sandbox.enabled` and `sandbox.failIfUnavailable` to `true` and "
                    f"{NO_UNSANDBOXED} in {location}, and list credential paths such as `~/.ssh` in "
                    "`sandbox.filesystem.denyRead`.")
            if sys.platform == "win32":
                step = f"In WSL2, s{step[1:]}"
        else:
            rules = series([f"`{rule}`" for rule in edit["rules"]], " and ")
            step = f"Add {rules} to `{setting}` in {location}."
        numbers = sorted(links[position] for position in edit["findings"])
        step += f" Covers {finding_links(numbers)}."
        if any(rule == "Bash" or rule.startswith("Bash(") for rule in edit.get("rules", ())):
            step += conditions.first(claude.BASH_RULE_LIMIT, numbers[0], suffix=".")
        steps.append((step, numbers))
    bypass_steps, remaining = [], []
    for finding_number in sorted(links[position] for position in changes["individual_findings"]):
        risk = risks[finding_number - 1]
        if step := individual_change(risk, report, files):
            target = bypass_steps if risk["rule"] == "commands_without_prompts" else steps
            target.append((f"{step} Covers {finding_links([finding_number])}.", [finding_number]))
        else:
            remaining.append(finding_number)
    heading = "What to change"
    lines = [f"## {heading}", ""]
    references = {}
    for number, (step, covered) in enumerate(bypass_steps + steps, 1):
        lines.append(f"{number}. {step}")
        for finding_number in covered:
            references[finding_number] = f"[{heading} step {number}](#{heading_id(heading)})"
    if bypass_steps or steps:
        lines.append("")
    if remaining:
        ending = "has its own fix" if len(remaining) == 1 else "each have their own fix"
        lines += [f"{finding_links(remaining, capitalized=True)} {ending}.", ""]
    return lines, references


SENTENCE_TOKEN = re.compile(r"`[^`]*`|[.!?](?=\s)")


def opening_title(title, lead, path):
    if lead.startswith(f"**{title}.**"):
        title += "."
    first = next((token.end() for token in SENTENCE_TOKEN.finditer(title) if token[0] in ".!?"), len(title))
    headline, rest = title[:first], title[first:].strip()
    prefix = f"**{title}**"
    if lead.startswith(prefix):
        return headline, " ".join(filter(None, (rest, lead.removeprefix(prefix).strip())))
    prefix = f"**{title} in {path}.**"
    if lead.startswith(prefix):
        lead = f"Configured in {path}." + lead.removeprefix(prefix)
    return headline, lead


def mode_dependencies(numbers):
    if len(numbers) == 1:
        return f"Finding {numbers[0]} depends on that mode."
    labels = (f"{numbers[0]}–{numbers[-1]}" if numbers[-1] - numbers[0] + 1 == len(numbers)
              else series(list(map(str, numbers)), " and "))
    return f"Findings {labels} depend on that mode."


class SharedConditions:
    def __init__(self):
        self.placements = {}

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
        text = text.replace(f"{limit}. They can't see", "These rules can't see")
        return re.sub(re.escape(claude.BASH_COMMAND_SPELLING) + r" ([a-z])",
                      lambda match: match[1].upper(), text)

    def opening(self, files, multiple_settings, sandbox_paragraphs, catalog, sandbox_edit_path):
        off = READ_SANDBOX_CHECK["off"]
        reads = self.for_placement("read")
        auto_notes = {source: note for note, uses in reads if AUTO_BASH_APPROVAL in note for _, source in uses}
        explicit_auto = {entry["source"] for entry in catalog
                         if entry["name"] == "permissions.defaultMode" and entry["observations"][0] == "auto"}
        sentences, placed = [], set()
        for mode in ("auto", "bypassPermissions"):
            for source, numbers in self.for_placement(mode):
                note = READ_MODES[mode]
                if mode == "auto":
                    note = auto_notes.get(source, note if source in explicit_auto else f"In auto mode, {AUTO_BASH_APPROVAL}.")
                placed.add((mode, source))
                if multiple_settings:
                    note = label_condition(note, [f"`{files.get(source, source)}`"])
                sentences.append(f"{note} {mode_dependencies(numbers)}")
        for note, uses in reads:
            mode = ("auto" if AUTO_BASH_APPROVAL in note else
                    "bypassPermissions" if note == READ_MODES["bypassPermissions"] else None)
            sources = [source for _, source in uses if (mode, source) not in placed
                       and (note != off or (None not in sandbox_paragraphs and source not in sandbox_paragraphs))]
            if sources:
                if multiple_settings or (note == off and sandbox_edit_path):
                    names = list(dict.fromkeys(f"`{files.get(source, source)}`" for source in sources))
                    note = (f"The Bash sandbox is off in {sandbox_edit_path or series(names, ' and ')}."
                            if note == off else label_condition(note, names))
                sentences.append(note)
        return [" ".join(sentences), ""] if sentences else []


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


def opening_lead(rule, lead):
    if rule == READS:
        return lead.replace(READ_REACH, "Unsandboxed Bash and programs it starts can reach any file your account can, "
                            "including home files and credentials in `~/.ssh`, `~/.aws` and `.env` files.", 1)
    if rule == GLOBAL_INSTRUCTIONS.id:
        return lead.replace("The change can shape", "Changing your global instructions can shape", 1)
    if rule == "commands_without_prompts":
        return (lead.replace("project and project-local settings cannot enable this mode.",
                             "project and project-local settings cannot enable bypassPermissions.", 1)
                .replace("If this mode applies, injected or mistaken instructions could make Claude Code run "
                         "code you didn't want.",
                         "When bypassPermissions applies, Bash commands that can run do so without asking you, "
                         "so injected or mistaken instructions could make Claude Code run code you didn't want.", 1))
    if rule == "configured_program":
        return lead.replace("Before the tool runs, the hook receives its name and arguments.",
                            "Before the tool runs, the `PreToolUse` hook receives the tool name and arguments.", 1)
    return lead


AUTO_OPENING_RULES = (PROCESSES.id, PUSHES.id, DELETES.id, PLUGIN_INSTALLS.id, PEERS.id)


def shell_opening(risk, title, lead, path, multiple_settings):
    rule = risk["rule"]
    if rule == READS:
        return "Unsandboxed Bash commands can read your credentials and change or delete your files.", lead
    if rule == PROCESSES.id:
        return ("Claude can stop your programs or end your desktop session.",
                "A cleanup command outside the Bash sandbox can stop programs it didn't start without asking.")
    if rule == PUSHES.id:
        if title == RELEASE_EXPLANATION:
            return "Claude can publish a release if the classifier approves.", lead
        actions = []
        repository_actions = []
        if "push to any branch" in title:
            actions.append("push to any branch (including the default branch)")
            repository_actions.append("push")
        if "open pull requests" in title:
            actions.append("open pull requests")
            repository_actions.append("open pull requests")
        if "try to publish a release" in title:
            actions.append("try publishing releases")
        action = series(actions, " and ")
        return (f"Claude can {action}.",
                f"Claude can {series(repository_actions, ' and ')} in your working repository without asking. {lead}")
    if rule == DELETES.id:
        return "Bash can delete files in your working folder even with the sandbox on.", lead
    if rule == GLOBAL_INSTRUCTIONS.id:
        instructions = title.rsplit("`", 2)[1]
        action = f"Claude can rewrite `{instructions}` without asking"
        if title.startswith("In built-in auto mode,"):
            action += " in built-in auto mode"
        return action + ".", lead
    if rule == PEERS.id:
        shells = title.partition("commands matching your ")[2].partition(" allow rules")[0]
        return (f"Your other Claude sessions can trigger commands matching your {shells} allow rules without classifier checks.",
                f"A message from another of your Claude Code sessions can start a turn here that runs commands "
                f"matching your {shells} allow rules. {lead}")
    if rule == "commands_without_prompts" and "selects bypassPermissions" in title:
        return "Claude can skip permission prompts.", lead
    if rule == "saved_approval":
        return bash_allow_opening(risk, lead, path if multiple_settings else None)
    if rule == FALLBACK.id:
        return ("Your commands run unsandboxed if the sandbox can't start.",
                f"Native Windows is one example. {lead}")
    if rule == EXCLUDED_COMMANDS.id:
        return ("Commands matching `sandbox.excludedCommands` can run unsandboxed with your account's access.",
                lead)
    if rule == BROAD_WRITES.id:
        field = risk["entry"].partition(":")[2]
        return f"`{field}` can let sandboxed commands write across your home directory.", lead
    if rule in (SOCKETS.id, UNIX_SOCKET.id):
        return socket_opening(rule, title, lead)
    if rule in (INSTRUCTED_PUSHES.id, INSTRUCTED_ENV_READS.id, INSTRUCTED_EDITS.id, INSTRUCTED_DELETES.id):
        instruction, _, enforcement = title.partition(", but stay-safe ")
        action = instruction.rstrip(".").partition(" asks Claude not to ")[2]
        summary = f"Claude may still {action} despite your instruction."
        check = f" Stay-safe {enforcement}" if enforcement else ""
        return summary, f"{instruction.rstrip('.')}.{check} {lead}".rstrip()
    if rule == INSTRUCTED_DATABASE.id:
        source = title.partition(" asks Claude ")[0]
        return ("Claude may still make direct database changes despite your instruction.",
                f"The restriction comes from {source}. {lead}".rstrip())
    if rule == PARENT_INSTRUCTION.id:
        return ("Claude can load instructions from a folder above your project.",
                f"File: {title.removeprefix('Found ')} {lead}")
    if rule == EXTERNAL_IMPORT.id:
        source, _, destination = title.partition(" imports from ")
        return ("Claude can load instructions from outside the scanned folder after you approve the import.",
                f"Import in {source}: {destination} {lead}")
    if rule == SHELL_PREFIX.id:
        return ("A program can run outside the sandbox when Claude starts command hooks or stdio MCP servers.",
                lead)
    return title, lead


def socket_opening(rule, title, lead):
    if rule == UNIX_SOCKET.id:
        line = "On macOS, sandboxed commands can reach programs outside the sandbox through listed sockets."
    elif title.startswith("On macOS,"):
        line = "On macOS, sandboxed commands can control the Docker daemon and reach your whole machine."
    else:
        line = "Sandboxed commands can reach your whole machine through the Docker daemon when it runs."
    grant = title.partition(", so they can control the Docker daemon")[0]
    if rule == UNIX_SOCKET.id:
        grant = title.partition(", which runs outside the sandbox")[0]
    return line, f"{grant.rstrip('.')}. {lead}"


def bash_allow_opening(risk, lead, path):
    number = risk["entry"].rsplit(".", 1)[-1]
    observations = risk["configured_evidence"]
    program = next((note.removeprefix("program: ") for note in observations if note.startswith("program: ")), None)
    allowance = f"allow rule {number}" + (f" in {path}" if path else "")
    kind = scope(risk)
    if CREDENTIAL_NOTE in observations:
        lead = f"Rule {number} in permissions.allow may contain a credential. " + lead.removeprefix(
            HEADLINES["saved_approval", None] + " ")
    blocker = blocked_elsewhere(risk)
    if blocker:
        lead = f"The Bash deny is rule {blocker[1]} in `permissions.deny` in `{blocker[2]}`. {lead}"
    if blocker or blocked_allowance(risk):
        pattern = f" (starts with `{program}`)" if program else ""
        return f"A deny rule blocks all Bash commands, including {allowance}{pattern}.", lead
    if kind == UNCERTAIN_BASH:
        return f"Bash {allowance} can skip prompts, but stay-safe couldn't determine its scope.", lead
    if kind == "broad: every command":
        if any(SCOPED_DENY.fullmatch(note) or note == UNCERTAIN_BASH_DENY for note in observations):
            return f"Bash can skip prompts under {allowance} for commands your deny rules leave uncovered.", lead
        return f"Any Bash command can run without asking when {allowance} applies.", lead
    if program and kind == COLON_TEXT:
        return f"Bash {allowance} names `{program}` and can skip prompts for its literal pattern.", lead
    if program:
        return f"Bash can skip prompts when a command starts with `{program}` and {allowance} applies.", lead
    return f"Matching Bash commands can skip prompts when {allowance} applies.", lead
