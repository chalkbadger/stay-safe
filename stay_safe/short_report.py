import json
from pathlib import Path
import sys

from . import claude, claude_startup
from .claude_report_context import HARNESS, LOCAL_COPY_GAPS, series
from .claude_report_finding_text import blocked_allowance
from .claude_report_opening import BACKUP, USER_SETTINGS
from .claude_web import SHARED
from .report import OVERVIEW_LABELS, count, ordered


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


def codex_action(risk, modes):
    rule = risk["rule"]
    notes = risk.get("configured_evidence", ())
    source, _, field = risk["entry"].partition(":")
    if rule == "commands_without_prompts":
        if modes.get(source) == "danger-full-access":
            if "never" in notes:
                return 0, "Run any command anywhere on your computer", "no prompts or sandbox"
            return 0, "Run commands with no sandbox", "you allowed full access"
        if "never" in notes and modes.get(source) == "workspace-write":
            return 0, "Run any command inside your project's sandbox", "prompts are off"
        if "never" in notes:
            return 3, "Run allowed commands", "you turned off approval prompts"
    if rule == "network_access" and notes[:2] == ["true", "workspace-write option"]:
        return 4, "Reach the network", "you enabled it for workspace writes"
    if rule == "automatic_tools" and field == "approval_policy":
        return None
    if rule in ("saved_approval", "automatic_tools", "destructive_tools", "commands_without_prompts"):
        return 5, fallback_title(risk), ""
    return None


def fallback_title(risk):
    title = risk.get("title") or risk.get("_title") or risk["explanation"].partition(". ")[0]
    if "`" in title or not title.isprintable() or len(title) > 68:
        return OVERVIEW_LABELS.get(risk["rule"], "Run an approved action without a prompt")
    return title


def approval_actions(commands):
    if "Bash" in commands:
        yield 0, "Run any code", "you approved all shell commands", ["Bash"]
        return
    code = [name for name in (*claude.CODE_PREFIXES, "npm") if name in commands]
    if code:
        yield 0, "Run any code", "you approved every " + series(code, " and ") + " command", code
    share = [name for name in SHARED if name in commands]
    if share:
        title = "Publish and merge code" if len(share) == 2 and claude.MERGE_COMMAND in share else (
            "Merge code" if share == [claude.MERGE_COMMAND] else "Publish code")
        yield 1, title, "you approved " + series(share, " and "), share


def claude_actions(risk, hooks):
    for rank, title, reason, commands in approval_actions(risk.get("_approved_commands", ())):
        yield rank, title, reason, ["Bash" if name == "Bash" else f"Bash({name} *)" for name in commands]
    rule = risk["rule"]
    notes = risk.get("configured_evidence", ())
    if risk.get("_approval_effect") and not risk.get("_approved_commands"):
        yield 5, fallback_title(risk), "", []
    if "_delete_grant" in risk:
        if risk["_delete_grant"]:
            yield 2, "Delete files", "you approved every rm command", ["Bash(rm *)"]
        else:
            yield 2, "Delete files", "you approved matching rm commands", []
    grant = risk.get("_mcp_grant")
    if grant:
        title = {"all": "Use every tool on a server", "pull": "Open pull requests", "single": "Use a server tool"}[grant]
        yield 3, title, "you approved it through MCP", []
    if risk.get("_bypass_enabled"):
        yield 0, "Run any command", "you chose bypass mode", []
    if rule == "accept_edits":
        yield 3, "Edit files", "you chose Accept Edits", []
    if rule == "configured_program" and any(
        handler["event"] == "PreToolUse" and handler["kind"] == "command" and not handler.get("monitor_permission")
        for handler in hooks.get("handlers", ())
    ):
        yield 5, "Run a program", "you set a hook before a tool call", []
    if rule == "configured_program" and any(note.startswith("SessionStart:") for note in notes):
        yield 5, "Run a program", "you set a hook at startup", []
    if rule == "network_access" and "HTTP hook" in notes:
        yield 5, "Send hook data", "you configured a web request", []
    if rule == "network_access" and "tool: WebFetch" in notes and not risk.get("_sharing") and not blocked_allowance(risk):
        yield 5, "Fetch web pages", "you approved web requests", []
    if notes in (["auto"], ["bypassPermissions"]) and rule != "commands_without_prompts":
        asks = risk.get("_short_asks", [])
        if rule == "auto_mode_pushes":
            direct = [ask for ask in asks if ask in (f"Bash({name} *)" for name in claude.AUTO_MODE_COMMANDS[claude.PUSHES])]
            yield 1, "Share code", "auto mode can approve it", direct
        elif rule == "auto_mode_deletes":
            yield 2, "Delete files", "auto mode can approve it", asks
        elif rule == "auto_mode_plugin_installs":
            yield 4, "Install plugins", "auto mode can approve it", asks
        else:
            yield 6, fallback_title(risk), "", []
    elif rule in ("file_grant", "read_tool_env", "computer_use", "known_worm_hook"):
        yield 6, fallback_title(risk), "", []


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
        modes = {risk["entry"].partition(":")[0]: risk["configured_evidence"][0].lstrip(":")
                 for risk in report["risks"] if risk["rule"] in ("unrestricted_filesystem", "workspace_write_without_prompts")
                 and risk["configured_evidence"]}
        for risk in ordered(report["risks"]):
            if claude_startup.is_startup_flag(risk):
                flags += 1
                continue
            total += 1
            source = risk["entry"].partition(":")[0]
            if claude:
                if source in report["_settings_that_may_not_load"] and risk["rule"] != "configured_program":
                    continue
                choices = claude_actions(risk, report["_hooks"].get(risk["entry"], {}))
            else:
                action = codex_action(risk, modes)
                choices = [(*action, [])] if action else []
            for rank, title, reason, asks in choices:
                label = f"{agent}: {title}" if len(runs) > 1 else title
                key = (rank, label)
                item = actions.setdefault(key, {"reason": reason, "ids": set(), "targets": {}})
                item["ids"].add(total)
                if asks and (target := target_file(report, source, files)):
                    item["targets"].setdefault(target, []).extend(asks)
    return sorted(actions.items(), key=lambda pair: pair[0][0]), total, flags, gaps, local


def read_failure(report):
    for entry in report["sources"]:
        if entry["status"] != "skipped":
            continue
        name = entry["source"]
        if name in (USER_SETTINGS, "$CLAUDE_CONFIG_DIR/settings.json", ".claude/settings.json", "~/.codex/config.toml"):
            return name
        if name.startswith(("settings-", "config-")):
            return "a selected settings file"
    return None


def short_lines(runs):
    actions, total, flags, gaps, local = action_list(runs)
    lines = []
    failure = next((name for report, _ in runs if (name := read_failure(report))), None)
    if failure:
        lines.extend([f"Couldn't read {failure},",
                      "so this can't tell what your agent can do without asking."])
    targets = {}
    covered = set()
    if actions:
        amount = count(len(actions), "risky thing", "risky things")
        lines.extend([f"Your agent can do {amount} without asking you:", ""])
        width = max(len(key[1]) for key, _ in actions[:3])
        for number, ((_, title), item) in enumerate(actions, 1):
            covered.update(item["ids"])
            if number > 3:
                continue
            reason = item["reason"]
            indent = max(len(title) + 2, min(width + 2, 77 - len(reason)))
            line = f"{number}. {title.ljust(indent)}{reason}".rstrip()
            if len(line) > 80:
                lines.append(f"{number}. {title}  see --full for the approvals")
                continue
            lines.append(line)
            for target, asks in item["targets"].items():
                targets.setdefault(target, []).extend(asks)
        lines.append("")
        if len(actions) > 3:
            lines.append(f"{len(actions) - 3} more like these.")
        if total > len(covered):
            lines.append(f"Also found: {total - len(covered)} more.")
    else:
        if not failure and not gaps and not flags and all(report["harness"] == HARNESS and
                all(risk["rule"] == "saved_approval" or risk.get("configured_evidence") in (["absent"], ["false (default)"])
                    for risk in report["risks"]) for report, _ in runs):
            lines.append("No risky actions without approval found in the settings read.")
        agents = " and ".join(report["harness"] for report, _ in runs)
        lines.append(f"Also found: {count(total, 'finding', 'findings')} in {agents} settings.")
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
