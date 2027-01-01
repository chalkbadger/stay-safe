import os

from . import approval_decision as answers, claude, claude_decisions
from .claude_web import strings, table

TITLE = "Edit tool on global instructions"
BASH_ROUTE = "Bash commands that run outside the sandbox can still change the file."
EFFECTS = {"ask": "makes Claude's file tools ask before they change",
           "deny": "blocks Claude's file tools from changing"}


def controlling_rule(sources, readers, unloaded):
    custom = bool(os.environ.get("CLAUDE_CONFIG_DIR"))
    recognized = ("Edit",) if custom else claude.GLOBAL_INSTRUCTION_RULES
    for loads in (True, False):
        for key in ("deny", "ask"):
            for source in sources:
                if (source not in unloaded) == loads and (reader := readers.get(source)):
                    for rule in strings(table(reader.web_settings.get("permissions")).get(key)):
                        if rule in recognized:
                            return source, key, rule
    return None


def add_states(report, covered, readers, files, unsupported_mode=False, mode="default"):
    path = "$CLAUDE_CONFIG_DIR/CLAUDE.md" if os.environ.get("CLAUDE_CONFIG_DIR") else claude.GLOBAL_INSTRUCTION_PATH
    states, seen = [], set()
    unloaded = set(report["_settings_that_may_not_load"])
    for entry, sources in covered:
        found = controlling_rule(sources, readers, unloaded)
        if not found or found in seen:
            continue
        seen.add(found)
        source, key, rule = found
        base = answers.BLOCKED if key == "deny" else answers.YOU
        origin = entry.partition(":")[0]
        hooks = (claude_decisions.deciding_hooks(report, origin, files)
                 + claude_decisions.unread_evidence(report, origin, files))
        if source in unloaded:
            base = answers.UNKNOWN
            label = f"`{(files or {}).get(source, source)}`"
            unread = claude_decisions.unread_evidence(report, source, files)
            hooks = [item for item in unread if item[2] == label] + hooks
        decision, check = claude_decisions.settle(base, ["Edit", "Write"], hooks, mode)
        if unsupported_mode:
            decision, check = answers.UNKNOWN, ("the permission mode", "the permission mode")
        who = claude_decisions.with_decision({"rule": "", "decision": decision, **({"_who_check": check} if check else {})})
        place = f"`permissions.{key}`"
        effect = f"is in {place} here, covering" if decision == answers.UNKNOWN else f"in {place} {EFFECTS[key]}"
        if key == "ask" and decision == answers.BLOCKED:
            effect = f"in {place} {EFFECTS['deny']}"
        note = f"`{rule}` {effect} your global instructions (`{path}`). {BASH_ROUTE} {who}"
        report["catalog"].append({"id": f"{source}:global-instructions", "source": source, "name": "global-instructions",
                                  "kind": "setup note", "observations": [note]})
        states.append((source, decision, check))
    if states:
        report["_instruction_states"] = states
