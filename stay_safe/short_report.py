import json
from pathlib import Path
import sys

from . import claude_startup
from .claude_report_context import HARNESS, LOCAL_COPY_GAPS
from .claude_report_finding_text import blocked_allowance, blocked_elsewhere
from .claude_report_opening import BACKUP, USER_SETTINGS
from .claude_web import SHORT_COMMANDS
from .report import count, ordered


def command(args):
    name = Path(sys.argv[0]).name
    if name in ("stay-safe", "stay-safe.exe"):
        parts = ["stay-safe"]
    elif name == "stay_safe":
        parts = ['python3 -I -B "/actual/path/to/stay_safe"']
    else:
        parts = ["python3 -I -B -m stay_safe" if sys.flags.isolated else "python3 -m stay_safe"]
    for agent in args.agent or ():
        parts.extend(["--agent", agent])
    for number in range(len(args.config or ())):
        parts.extend(["--config", "FILE" if len(args.config) == 1 else f"FILE{number + 1}"])
    for value, option, label in ((args.rules, "--rules", "RULES"), (args.workspace, "--workspace", "DIR"),
                                 (args.mcp_advisories, "--mcp-advisories", "ADVISORIES"), (args.data, "--data", "DATA")):
        if value is not None:
            parts.extend([option, label])
    if args.check_header_credentials:
        parts.append("--check-header-credentials")
    if args.fetch_data:
        parts.append("--fetch-data")
    if args.fail_on_findings:
        parts.append("--fail-on-findings")
    return " ".join(parts)


def codex_action(risk, unrestricted):
    rule = risk["rule"]
    notes = risk.get("configured_evidence", ())
    if rule == "commands_without_prompts" and risk["entry"].endswith(":approval_policy") and "never" in notes:
        if risk["entry"].partition(":")[0] in unrestricted:
            return 0, "Run any command anywhere on your computer", "no prompts or sandbox"
        return 3, "Run allowed commands", "you turned off approval prompts"
    if rule == "workspace_write_without_prompts" and risk["entry"].endswith(":sandbox_mode") and "workspace-write" in notes:
        return 3, "Change project files", "you allowed workspace writes"
    if rule == "network_access" and notes[:2] == ["true", "workspace-write option"]:
        return 4, "Reach the network", "you enabled it for workspace writes"
    return None


def approval_actions(commands):
    code = [name for name in SHORT_COMMANDS[:-3] if name in commands]
    if code:
        yield 0, "Run any code", f"you approved every {code[0]} command", code
    share = [name for name in ("git push", "gh pr merge") if name in commands]
    if share:
        title = "Publish and merge code" if len(share) == 2 else "Publish code" if share[0] == "git push" else "Merge code"
        yield 1, title, "you approved " + " and ".join(share), share
    if "rm" in commands:
        yield 2, "Delete files", "you approved every rm command", ["rm"]


def claude_actions(risk):
    for rank, title, reason, commands in approval_actions(risk.get("_short_commands", ())):
        yield rank, title, reason, [f"Bash({name} *)" for name in commands]
    rule = risk["rule"]
    notes = risk.get("configured_evidence", ())
    if rule == "commands_without_prompts" and "bypassPermissions" in notes:
        yield 0, "Run any command", "you chose bypass mode", []
    if (rule == "saved_approval" and "broad: every command" in notes
            and not (risk.get("_auto_code") or blocked_allowance(risk) or blocked_elsewhere(risk))):
        yield 0, "Run any command", "you approved all shell commands", ["Bash"]
    if rule == "configured_program" and "command withheld" in notes:
        for event, when in (("PreToolUse", "before a tool call"), ("SessionStart", "at startup")):
            if any(note.startswith(event + ":") for note in notes):
                yield 5, "Run a program", f"you set a hook {when}", []
    if notes == ["auto"]:
        asks = risk.get("_short_asks", [])
        if rule == "auto_mode_pushes":
            direct = [ask for ask in asks if ask in ("Bash(git push *)", "Bash(gh pr create *)",
                                                     "Bash(gh pr merge *)", "Bash(gh release create *)")]
            yield 1, "Share code", "auto mode can approve it", direct
        elif rule == "auto_mode_deletes":
            yield 2, "Delete files", "auto mode can approve it", asks
        elif rule == "auto_mode_plugin_installs":
            yield 4, "Install plugins", "auto mode can approve it", asks


def target_file(report, source, files):
    if not report["_discovered"]:
        return "--config file " + source.removeprefix("settings-") if source in report["_ask_targets"] else None
    for name in report["_ask_targets"]:
        target = files.get(name)
        if target in (USER_SETTINGS, "$CLAUDE_CONFIG_DIR/settings.json") or (
                target == ".claude/settings.json" and name == source):
            return target
    return None


def action_list(runs):
    actions = {}
    flags = total = gaps = local = 0
    for report, files in runs:
        claude = report["harness"] == HARNESS
        agent = "Claude" if claude else "Codex"
        gaps += len(report["inspection_gaps"]) + bool(report.get("auto_mode_script_scope"))
        local += len(LOCAL_COPY_GAPS.intersection(report["inspection_gaps"]))
        unrestricted = {risk["entry"].partition(":")[0] for risk in report["risks"]
                        if risk["rule"] == "unrestricted_filesystem" and "danger-full-access" in risk["configured_evidence"]}
        for risk in ordered(report["risks"]):
            if claude_startup.is_startup_flag(risk):
                flags += 1
                continue
            total += 1
            source = risk["entry"].partition(":")[0]
            if claude:
                if source in report["_settings_that_may_not_load"]:
                    continue
                choices = claude_actions(risk)
            else:
                action = codex_action(risk, unrestricted)
                choices = [(*action, [])] if action else []
            for rank, title, reason, asks in choices:
                label = f"{agent}: {title}" if len(runs) > 1 else title
                key = (rank, label)
                item = actions.setdefault(key, {"reason": reason, "ids": set(), "targets": {}})
                item["ids"].add(total)
                if asks and (target := target_file(report, source, files)):
                    item["targets"].setdefault(target, []).extend(asks)
    return sorted(actions.items(), key=lambda pair: pair[0][0])[:3], total, flags, gaps, local


def short_lines(runs):
    actions, total, flags, gaps, local = action_list(runs)
    lines = []
    covered = set()
    targets = {}
    if actions:
        amount = count(len(actions), "risky thing", "risky things")
        lines = [f"Your agent can do {amount} without asking you:", ""]
        width = max(len(key[1]) for key, _ in actions)
        for number, ((_, title), item) in enumerate(actions, 1):
            reason = item["reason"]
            indent = max(len(title) + 2, min(width + 2, 77 - len(reason)))
            lines.append(f"{number}. {title.ljust(indent)}{reason}")
            covered.update(item["ids"])
            for target, asks in item["targets"].items():
                targets.setdefault(target, []).extend(asks)
        lines.append("")
        if total > len(covered):
            lines.append(f"Also found: {total - len(covered)} more.")
    else:
        lines = ["No risky actions without approval found in the settings read.", count(total, "finding", "findings") + "."]
    if flags:
        lines.append(f"Startup flags: {flags}.")
    if gaps:
        detail = count(local, "private settings file", "private settings files") if local else str(gaps)
        if local and gaps > local:
            detail += f". Also unchecked: {gaps - local}"
        lines.append(f"Not checked: {detail}.")
    return lines, targets


def edit(target, asks, rescan):
    user = target == USER_SETTINGS and sys.platform != "win32"
    lines = ["", "Back up once and keep the first backup out of Git:"]
    if user:
        lines.append(f"(umask 077 && cp -n {USER_SETTINGS} {BACKUP})")
    instruction = "Append missing rules and keep the rest." if user else "Append missing rules. Keep the rest."
    lines.extend([f"Edit {target} manually. {instruction}",
                  "```json", '{"permissions":{"ask":['])
    rules = list(dict.fromkeys(asks))
    for start in range(0, len(rules), 3):
        chunk = rules[start:start + 3]
        lines.append("  " + ", ".join(map(json.dumps, chunk)) + ("," if start + 3 < len(rules) else ""))
    lines.extend(["]}}", "```", f"Rescan: {rescan}", "Undo: restore that file from its first backup" + (":" if user else ".")])
    if user:
        lines.append(f"cp -i {BACKUP} {USER_SETTINGS}")
    return lines


def short_report(runs, args):
    rescan = command(args)
    lines, targets = short_lines(runs)
    if args.config or args.rules or args.workspace or args.data or args.mcp_advisories:
        lines.append("Use the same paths in the same order for the placeholders below.")
    if targets:
        target = next(iter(targets))
        lines.extend(edit(target, targets[target], rescan))
    return "\n".join([*lines, "", f"See it all: {rescan} --full", ""])
