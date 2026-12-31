import json
import os
from pathlib import Path
import sys

from . import claude, claude_startup
from .claude_report_context import HARNESS, LOCAL_COPY_GAPS, series
from .claude_report_finding_text import blocked_allowance
from .claude_report_opening import BACKUP, USER_SETTINGS
from .claude_web import SHARED
from .report import OVERVIEW_LABELS, count, ordered
from .rules import LEGACY_CREDENTIAL_READS, PROFILE_CREDENTIAL_READS, READS


def command_without_options():
    name = Path(sys.argv[0]).name
    if name in ("stay-safe", "stay-safe.exe"):
        return "stay-safe"
    if name == "stay_safe":
        return 'python3 -I -B "/actual/path/to/stay_safe"'
    return "python3 -I -B -m stay_safe" if sys.flags.isolated else "python3 -m stay_safe"


def command(args):
    parts = [command_without_options()]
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


def approval_actions(risk):
    commands = risk.get("_approved_commands", {})
    if "Bash" in commands:
        yield 0, "Run any code", "you approved all shell commands", [commands["Bash"]]
        return
    code = sorted((name for name in commands if name not in SHARED), key=lambda name: name == "npm")
    if code:
        yield 0, "Run any code", "you approved every " + series(code, " and ") + " command", [commands[name] for name in code]
    share = [name for name in SHARED if name in commands]
    if share:
        title = "Publish and merge code" if len(share) == 2 and claude.MERGE_COMMAND in share else (
            "Merge code" if share == [claude.MERGE_COMMAND] else "Publish code")
        causes = ["every git command" if name == claude.PUSH_COMMAND and risk.get("_broad_git") else name for name in share]
        yield 1, title, "you approved " + series(causes, " and "), [commands[name] for name in share]


def claude_actions(risk, hooks, implicit):
    yield from approval_actions(risk)
    rule = risk["rule"]
    notes = risk.get("configured_evidence", ())
    if risk.get("_install_grant"):
        yield 4, "Install packages", "you approved package installs", []
    if risk.get("_web_command"):
        yield 4, "Send your files out", "you approved " + risk["_web_command"], []
    if "_delete_grant" in risk:
        approved = risk["_delete_grant"]
        reason = "matching rm commands"
        if approved:
            reason = "rm -rf" if "-rf" in approved else "every rm command" if "*" in approved else "rm"
        yield 2, "Delete files", "you approved " + reason, [approved] if approved else []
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
    if rule == "file_grant":
        if "tool: Read" in notes:
            title = "Read your SSH keys" if "SSH" in notes else "Read credential files"
            yield 3, title, "you approved it", []
        else:
            yield 3, "Edit files", "you approved " + ("Write" if "tool: Write" in notes else "Edit"), []
    if (notes in (["auto"], ["bypassPermissions"]) or implicit and (risk.get("_mode") == "auto" or rule == "unsandboxed_reads")) and rule != "commands_without_prompts":
        cause = ("Claude Code starts in auto mode by default" if implicit else
                 "you chose bypass mode" if notes == ["bypassPermissions"] else "auto mode can approve it")
        asks = risk.get("_short_asks", [])
        if rule == "auto_mode_pushes":
            direct = [ask for ask in asks if ask in (f"Bash({name} *)" for name in claude.AUTO_MODE_COMMANDS[claude.PUSHES])]
            yield 1, "Share code", cause, direct
        elif rule == "auto_mode_deletes":
            yield 2, "Delete files", cause, asks
        elif rule == "auto_mode_plugin_installs":
            yield 4, "Install plugins", cause, asks
        else:
            yield 6, OVERVIEW_LABELS.get(rule, fallback_title(risk)), cause, []
    elif rule in ("read_tool_env", "computer_use", "known_worm_hook"):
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


def gateway_warning(routes, body, startup):
    project = True
    agents = set()
    locations = {}
    for location, agent, local, names in routes:
        project = project and local
        agents.add(agent)
        locations.setdefault(location, {}).update(dict.fromkeys(names))
    subject = "This project" if project else "These settings"
    start = "Claude and Codex" if len(agents) > 1 else next(iter(agents))
    owner = "your agents'" if len(agents) > 1 else start + "'s"
    effect = "their replies and the commands they run" if len(agents) > 1 else "its replies and the commands it runs"
    lines = ["Someone else could control what your agent does.",
             f"{subject} can send {owner} requests through another server,",
             f"which could change {effect}.", ""]
    here = " here" if project else ""
    end = ["", f"Don't recognize these? Remove them before you start {start}{here}.", ""]
    footer_lines = 5
    remaining = 24 - len(lines + end + body) - footer_lines
    available = 1024 - len("\t".join([startup, *lines, *end, *body]))
    for index, (location, names) in enumerate(locations.items()):
        rows = []
        line = f"  {location}: {', '.join(names)}"
        while len(line) > 80:
            split = line.rfind(" ", 4, 81)
            if split == -1:
                split = 80
            rows.append(line[:split])
            line = "    " + line[split:].lstrip()
        rows.append(line)
        remaining -= len(rows)
        available -= sum(len(row) + 1 for row in rows)
        if remaining < 0 or (remaining == 0 and index + 1 < len(locations)) or (startup and available < 30):
            lines.append(f"  {len(locations) - index} more in --full")
            break
        lines.extend(rows)
    return lines + end


def action_list(runs):
    actions = {}
    routes = []
    flags = total = gaps = local = unrated = 0
    for report, files in runs:
        claude = report["harness"] == HARNESS
        agent = "Claude" if claude else "Codex"
        gaps += len(report["inspection_gaps"]) + bool(report.get("auto_mode_script_scope"))
        local += len(LOCAL_COPY_GAPS.intersection(report["inspection_gaps"]))
        if claude and report.get("_edit_tools"):
            title = "Claude: Edit files" if len(runs) > 1 else "Edit files"
            actions[3, title] = {"reason": "you approved " + series(report["_edit_tools"]), "ids": set(), "targets": {}}
        modes = {risk["entry"].partition(":")[0]: risk["configured_evidence"][0].lstrip(":")
                 for risk in report["risks"] if risk["rule"] in ("unrestricted_filesystem", "workspace_write_without_prompts")
                 and risk["configured_evidence"]}
        for risk in ordered(report["risks"]):
            if claude_startup.is_startup_flag(risk):
                flags += 1
                continue
            source, _, field = risk["entry"].partition(":")
            if risk["rule"] == "model_gateway":
                if location := risk.get("_launch_location"):
                    setting = risk["_launch_flags"]
                    tool = "Codex" if setting == "OPENAI_BASE_URL" else "Claude"
                    routes.append((location.replace("`", ""), tool, True, [setting]))
                else:
                    location = files.get(source)
                    if location not in (USER_SETTINGS, "$CLAUDE_CONFIG_DIR/settings.json", ".claude/settings.json",
                                        ".claude/settings.local.json", "~/.codex/config.toml", "$CODEX_HOME/config.toml"):
                        location = source
                    if claude:
                        names = risk.get("_project_proxy") or [field.removeprefix("env.")]
                    elif field == "openai_base_url":
                        names = [field]
                    else:
                        names = ["base_url" if field == "model_provider" else field + ".base_url"]
                    routes.append((location, agent, location in (".claude/settings.json", ".claude/settings.local.json"), names))
                continue
            total += 1
            if claude:
                if source in report["_settings_that_may_not_load"] and risk["rule"] != "configured_program":
                    continue
                if risk.get("_unrated"):
                    unrated += 1
                choices = claude_actions(risk, report["_hooks"].get(risk["entry"], {}), report["_implicit_auto"])
            else:
                action = codex_action(risk, modes)
                choices = [(*action, [])] if action else []
            for rank, title, reason, asks in choices:
                label = f"{agent}: {title}" if len(runs) > 1 else title
                key = (rank, label)
                item = actions.setdefault(key, {"reason": reason, "ids": set(), "targets": {}})
                item["ids"].add(total)
                if claude and asks:
                    eligible = asks if risk.get("_mode") == "auto" else risk.get("_fix_rules", ())
                    item.setdefault("fix", []).extend(rule for rule in asks if rule in eligible)
                if asks and (target := target_file(report, source, files)):
                    item["targets"].setdefault(target, []).extend(asks)
    return sorted(actions.items(), key=lambda pair: pair[0][0]), total, flags, gaps, local, unrated, routes


def read_failure(report):
    if report.get("_selection_count") and any(
        f"settings-{number}" not in report["sources_read"] for number in range(1, report["_selection_count"] + 1)
    ):
        return "a selected settings file"
    for entry in report["sources"]:
        if entry["status"] != "skipped":
            continue
        name = entry["source"]
        if name in (USER_SETTINGS, "$CLAUDE_CONFIG_DIR/settings.json", ".claude/settings.json", "~/.codex/config.toml"):
            return name
        if name.startswith(("settings-", "config-")):
            return "a selected settings file"
    return None


def short_lines(runs, startup=""):
    actions, total, flags, gaps, local, unrated, routes = action_list(runs)
    lines = []
    failure = next((name for report, _ in runs if (name := read_failure(report))), None)
    if failure:
        lines.extend([f"Couldn't read {failure},",
                      "so this can't tell what your agent can do without asking."])
    uncertain = any(report.get("_uncertain_mode") for report, _ in runs)
    if uncertain:
        lines.append("We can't tell which mode Claude Code will use.")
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
        if not unrated:
            lines.append("")
        if len(actions) > 3:
            lines.append(f"{len(actions) - 3} more like these.")
        if total > len(covered) + unrated:
            lines.append(f"Also found: {total - len(covered) - unrated} more.")
    else:
        if not lines and not unrated:
            if gaps or flags:
                lines.append("Some checks are incomplete." if gaps else "Check the startup flags below.")
            else:
                lines.append("We didn't find anything risky that your agent can do without asking.")
    if unrated:
        noun = "other " if actions else ""
        if unrated == 1:
            lines.append(f"1 {noun}approval runs without asking. We can't tell how risky it is.")
        else:
            lines.append(f"{unrated} {noun}approvals run without asking. We can't tell how risky they are.")
    if not actions and (total > unrated or not (failure or unrated or gaps or routes)):
        agents = " and ".join(report["harness"] for report, _ in runs)
        lines.append(f"Also found: {count(total - unrated, 'finding', 'findings')} in {agents} settings.")
    if flags:
        lines.append(f"Startup flags: {flags}.")
    if gaps:
        detail = count(local, "private settings file", "private settings files") if local else str(gaps)
        if local and gaps > local:
            detail += f". Also unchecked: {gaps - local}"
        lines.append(f"Not checked: {detail}.")
    if routes:
        warning = gateway_warning(routes, lines, startup)
        return warning + lines, {}
    return lines, targets


BACKUP_STEPS = (f"[ -e {BACKUP} ] ||", f"(umask 077 && cp -n {USER_SETTINGS} {BACKUP})")
BACKUP_COMMAND = " ".join(BACKUP_STEPS)


def edit(target, asks, rescan):
    user = target == USER_SETTINGS and sys.platform != "win32"
    lines = ["", "Back up once and keep the first backup out of Git:"]
    if user:
        lines.append(BACKUP_COMMAND)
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


def fix_groups(runs, existing=()):
    for report, files in runs:
        if report["harness"] != HARNESS or not report["_discovered"]:
            continue
        user = next((name for name, path in files.items() if path in (USER_SETTINGS, "$CLAUDE_CONFIG_DIR/settings.json")), None)
        if not report["_new_user_asks"] and (not report["_ask_targets"] or user and user not in report["_ask_targets"]):
            continue
        groups = {}
        seen = set(existing)
        for (_, title), action in action_list([(report, files)])[0]:
            rules = [rule for rule in dict.fromkeys(action.get("fix", ())) if rule not in seen]
            if rules:
                groups[title] = rules
                seen.update(rules)
        return groups
    return {}


def offer_fix(runs, args):
    from .cli import claude_home
    from .fix_json import safe_target
    return (sys.stdout.isatty() and sys.platform in ("linux", "darwin") and not args.config
            and not os.environ.get("CLAUDECODE") and fix_groups(runs) and safe_target(claude_home()[0]))


def can_read_logins(runs):
    for report, _ in runs:
        for risk in report["risks"]:
            if risk["rule"] in ("unrestricted_filesystem", LEGACY_CREDENTIAL_READS.id, PROFILE_CREDENTIAL_READS.id):
                return True
            if risk["rule"] == READS.id and not risk.get("_uncertain_settings"):
                if risk["entry"].partition(":")[0] not in report["_settings_that_may_not_load"]:
                    return True
    return False


def short_report(runs, args):
    rescan = command(args)
    lines, targets = short_lines(runs)
    if args.config or args.rules or args.workspace or args.data or args.mcp_advisories:
        lines.append("Use the same paths in the same order for the placeholders below.")
    fix = offer_fix(runs, args)
    if targets and not fix:
        target = next(iter(targets))
        lines.extend(edit(target, targets[target], rescan))
    if lines[-1]:
        lines.append("")
    if fix:
        lines.extend([f"Fix these:    {command_without_options()} fix", f"See it all:   {rescan} --full"])
    else:
        lines.append(f"See it all: {rescan} --full")
    if BACKUP_COMMAND in lines and len(list(filter(bool, lines))) >= 20:
        start = lines.index(BACKUP_COMMAND)
        lines[start:start + 1] = BACKUP_STEPS
        if len(lines) > 24:
            lines.remove("")
    if can_read_logins(runs):
        if len(lines) >= 24 and lines[-2] == "":
            lines.pop(-2)
        lines.append(f"Next: find and cancel old logins: {command_without_options()} logins")
    return "\n".join([*lines, ""])
