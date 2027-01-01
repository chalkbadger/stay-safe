import json
import os
from pathlib import Path
import re
import sys

from . import approval_decision, claude, claude_startup, disclosure, financial_services, message_text, other_projects, selected_file
from .claude_decisions import action_decision, merge, screen_reason, settle
from .claude_instruction_state import TITLE as INSTRUCTION_STATE
from .claude_report_context import HARNESS, LOCAL_COPY_GAPS, LOCAL_PLACES, PRIVATE_INCLUDED, PRIVATE_SKIPPED, ROOT_LOCAL_GAPS, series
from .claude_report_finding_text import blocked_allowance
from .claude_report_opening import BACKUP, USER_SETTINGS
from .claude_report_permissions import SPENDING
from .claude_web import HURT, NEAR, PUBLISH_NEAR, SHARE, SHARED, SHARING_GAP
from .expected_repo import short_lines as short_lines_for_repository
from .report import FULL_ACCESS_SCREEN, OVERVIEW_LABELS, count, mcp_auto, ordered, overview_label, parts
from .rules import LEGACY_CREDENTIAL_READS, OTHER_PROJECTS, PROFILE_CREDENTIAL_READS, READS, SELECTED_FILE


CHROME_DEFAULT_ON = "Claude is set to use your signed-in Chrome."


def command_without_options(*, private=False):
    name = Path(sys.argv[0]).name
    if name in ("stay-safe", "stay-safe.exe"):
        if private and Path(sys.prefix).parent.name.startswith("archive-v"):
            from .provenance import ROOT
            try:
                for item in os.listdir(ROOT):
                    if match := re.fullmatch(r"stay_safe-([0-9]+\.[0-9]+\.[0-9]+)\.dist-info", item):
                        return f"uvx --python {sys.version_info.major}.{sys.version_info.minor} stay-safe@{match[1]}"
            except OSError:
                pass
        return "stay-safe"
    if name == "stay_safe":
        return 'python3 -I -B "/actual/path/to/stay_safe"'
    return "python3 -I -B -m stay_safe" if sys.flags.isolated else "python3 -m stay_safe"


def continued(command):
    mark = " `" if os.name == "nt" else " \\"
    cut = len(command)
    while len(command) > 80 and cut > 0:
        cut = command.rfind(" --", 0, cut)
        if 0 < cut and len(command[:cut]) + len(mark) <= 80:
            return [command[:cut] + mark, "  " + command[cut + 1:]]
    return [command]


def options(args):
    parts = []
    for agent in args.agent or ():
        parts.extend(["--agent", agent])
    for number in range(len(args.config or ())):
        parts.extend(["--config", "FILE" if len(args.config) == 1 else f"FILE{number + 1}"])
    for value, option, label in ((args.rules, "--rules", "RULES"), (args.workspace, "--workspace", "DIR"),
                                 (args.records, selected_file.OPTION, selected_file.PLACEHOLDER),
                                 (args.mcp_advisories, "--mcp-advisories", "ADVISORIES"), (args.data, "--data", "DATA"),
                                 (args.expect_repo, "--expect-repo", "OWNER/REPO")):
        if value is not None:
            parts.extend([option, label])
    others = args.other_project or ()
    for number in range(len(others)):
        parts.extend([other_projects.OPTION, f"../N{number + 1}" if len(others) > 1 else other_projects.PLACEHOLDER])
    if args.check_header_credentials:
        parts.append("--check-header-credentials")
    if args.fetch_data:
        parts.append("--fetch-data")
    if args.fail_on_findings:
        parts.append("--fail-on-findings")
    return parts


def command(args, include_private=False):
    parts = [command_without_options(private=include_private), *options(args)]
    if include_private:
        parts.append("--include-private")
    return " ".join(parts)


def private_notice(runs, args):
    for report, _ in runs:
        gaps = [place for gap, place in LOCAL_PLACES.items() if gap in report["inspection_gaps"]]
        if gaps and not args.include_private:
            return [PRIVATE_SKIPPED, f"Run: {command(args, True)}"]
        lines = PRIVATE_INCLUDED.replace(". ", ".\n", 1).splitlines() if report.get("_private_included") else []
        if gaps:
            lines.extend(f"Not checked: .claude/settings.local.json in the {place}." for place in gaps)
        if lines:
            return lines
    return []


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
    if rule in ("saved_approval", "automatic_tools", "commands_without_prompts"):
        return 5, fallback_title(risk), ""
    if rule == "environment_inheritance":
        return 8, "Read tokens your terminal passes to commands", 'set inherit = "core"'
    return None


def app_prompt(risk):
    if risk["rule"] != "destructive_tools" or risk.get("decision") in (None, approval_decision.ALREADY_APPROVED):
        return None
    parts = risk["entry"].partition(":")[2].split(".")
    if len(parts) != 4 or parts[0] != "apps" or parts[2] != "tools" or not all(
            part.isprintable() and len(part) <= 24 for part in parts):
        return "Use an app tool"
    return f"Use the {parts[3]} tool of your {parts[1]} app"


def fallback_title(risk):
    title = risk.get("title") or risk.get("_title") or risk["explanation"].partition(". ")[0]
    if "`" in title or not title.isprintable() or len(title) > 68:
        if risk["rule"] == "automatic_tools":
            keys = parts(risk["entry"].partition(":")[2])
            if len(keys) in (2, 4) and keys[0] == "mcp_servers":
                tool = keys[3] if len(keys) == 4 else "tools"
                label = f"Use {tool} on the {keys[1]} MCP server"
                if label.isprintable() and len(label) <= 68:
                    return label
            return "Use tools on an MCP server"
        return OVERVIEW_LABELS.get(risk["rule"], "Run an approved action without a prompt")
    return title


ACTORS = {"project": "the project", "user": "you", "managed": "managed policy"}


def setting_actors(report):
    scopes = report.get("_screen_scopes", report.get("_source_scopes", {}))
    return {source: "you" if source in report.get("_private_sources", ()) else ACTORS[scope]
            for source, scope in scopes.items() if scope in ACTORS}


def approval_prefix(who):
    return "you approved " if who == "you" else who + " approves "


def approval_reason(causes, pattern="{}"):
    groups = {}
    for who, name in causes:
        groups.setdefault(who, []).append(name)
    return ", ".join(approval_prefix(who) + pattern.format(series(names)) for who, names in groups.items())


def approval_actions(risk, actors):
    origin = risk["entry"].partition(":")[0] if actors else None

    def source(name):
        return actors.get(risk.get("_command_sources", {}).get(name, origin), "the file")

    commands = risk.get("_approved_commands", {})
    if "Bash" in commands:
        yield 0, "Run any code", approval_prefix(source("Bash")) + "all shell commands", [commands["Bash"]]
        return
    code = sorted((name for name in commands if name not in SHARED), key=lambda name: name == "npm")
    if code:
        reason = approval_reason(((source(name), name) for name in code), "every {} command")
        yield 0, "Run any code", reason, [commands[name] for name in code if commands[name]]
    share = [name for name in SHARED if name in commands]
    if share:
        title = "Publish and merge code" if len(share) == 2 and claude.MERGE_COMMAND in share else (
            "Merge code" if share == [claude.MERGE_COMMAND] else "Publish code")
        causes = ["every git command" if name == claude.PUSH_COMMAND and risk.get("_broad_git") else name for name in share]
        reason = approval_reason((source(name), cause) for name, cause in zip(share, causes))
        yield 1, title, reason, [commands[name] for name in share if commands[name]]


SEND_FILES = "Send your files out"


def sending_reason(commands, width):
    groups = {}
    for (snapshot, _), command in commands.items():
        groups.setdefault(snapshot, set()).add(command)
    if not any(key == "skill" or key.startswith("file ") for key in groups):
        return approval_reason((who, "GitHub CLI" if name == "gh api" else name)
                               for who, names in groups.items() for name in sorted(names))
    labels = []
    for snapshot, names in sorted(groups.items(), key=lambda pair: (pair[0] == "skill", pair[0])):
        if snapshot == "skill":
            prefix = "skill in use: "
        elif snapshot == "you":
            prefix = "settings: "
        else:
            prefix = snapshot + ": "
        labels.extend(prefix + name for key, name in (("curl", "curl"), ("gh api", "GitHub CLI"), ("wget", "wget"), ("rsync", "rsync"))
                      if key in names)
    reason = ", ".join(labels)
    if len(reason) > width:
        if "skill" in groups:
            first = next(label for label in labels if label.startswith("skill in use: "))
            return f"{first} +{len(labels) - 1} more (--full)"
        return f"{labels[0]} +{len(labels) - 1} more (see --full)"
    return reason


def claude_actions(risk, hooks, implicit, actors=None):
    actors = actors or {}
    source = risk["entry"].partition(":")[0] if actors else None
    who = actors.get(source, "the file")
    mode = "you chose " if who == "you" else who + " sets "
    yield from approval_actions(risk, actors)
    if risk.get("_token_action"):
        yield 5, "Read your GitHub login", approval_prefix(who) + "gh", []
    rule = risk["rule"]
    notes = risk.get("configured_evidence", ())
    if risk.get("_install_grant") or risk.get("_sharing_install"):
        yield 4, "Install packages", approval_prefix(actors.get(risk.get("_sharing_install"), who)) + "package installs", []
    if risk.get("_web_commands"):
        yield 4, SEND_FILES, "", []
    if "_delete_command" in risk:
        yield 2, "Delete files", approval_prefix(who) + risk["_delete_command"], []
    if "_delete_grant" in risk:
        approved = risk["_delete_grant"]
        reason = "matching rm commands"
        if approved:
            reason = "rm -rf" if "-rf" in approved else "every rm command" if "*" in approved else "rm"
        yield 2, "Delete files", approval_prefix(who) + reason, [approved] if approved else []
    grant = risk.get("_mcp_grant")
    if grant:
        title = {"all": "Use every tool on a server", "pull": "Open pull requests", "single": "Use a server tool"}[grant]
        yield 3, title, approval_prefix(who) + "it through MCP", []
    if risk.get("_bypass_enabled"):
        yield 0, "Run any command", mode + "bypass mode", []
    if rule == "accept_edits":
        yield 3, "Edit files", mode + "Accept Edits", []
    if "from_plugin" in hooks:
        who = "a plugin"
    setter = "you set" if who == "you" else who + " sets"
    if rule == "configured_program":
        events = [handler["event"] for handler in hooks.get("handlers", ())
                  if handler["kind"] == "command" and not handler.get("monitor_permission") and claude.runs(handler)]
        if "PreToolUse" in events:
            yield 5, "Run a program", f"{setter} a hook before a tool call", []
        elif "SessionStart" in events:
            yield 5, "Run a program", f"{setter} a hook at startup", []
        elif events and (who == "the project" or hooks.get("private")):
            yield 5, "Run a program", f"{setter} a hook on {events[0]}", []
    if rule == "network_access" and "HTTP hook" in notes:
        prefix = "you configured" if who == "you" else who + " configures"
        yield 5, "Send hook data", prefix + " a web request", []
    if risk.get("_fetch_open", rule == "network_access" and "tool: WebFetch" in notes and not blocked_allowance(risk)):
        subject = "requests (approved sites only)" if "addresses withheld" in notes else "web requests"
        yield 5, "Fetch web pages", approval_prefix(actors.get(risk.get("_fetch_source"), who)) + subject, []
    if rule == "file_grant":
        if "tool: Read" in notes:
            title = "Read your SSH keys" if "SSH" in notes else "Read credential files"
            yield 3, title, approval_prefix(who) + "it", []
        else:
            yield 3, "Edit files", approval_prefix(who) + ("Write" if "tool: Write" in notes else "Edit"), []
    if (notes in (["auto"], ["bypassPermissions"]) or implicit and (risk.get("_mode") == "auto" or rule == "unsandboxed_reads")) and rule != "commands_without_prompts":
        cause = ("Claude Code starts in auto mode by default" if implicit else
                 mode + "bypass mode" if notes == ["bypassPermissions"] else "auto mode can approve it")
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
    elif rule in ("read_tool_env", "computer_use") and not risk.get("_env_absent"):
        yield 6, fallback_title(risk), "", []


def target_file(report, source, files):
    if not report["_discovered"]:
        return "--config file " + source.removeprefix("settings-") if source in report["_ask_targets"] else None
    if report["_new_user_asks"]:
        return "$CLAUDE_CONFIG_DIR/settings.json" if report["_custom_home"] else USER_SETTINGS
    for name in report["_ask_targets"]:
        target = files.get(name)
        if target in (USER_SETTINGS, "$CLAUDE_CONFIG_DIR/settings.json") or (
                target == ".claude/settings.json" and name == source):
            return target
    return None


def screen_rows(line):
    while len(line) > 80:
        split = line.rfind(" ", 4, 81)
        if split == -1:
            split = 80
        yield line[:split]
        line = "    " + line[split:].lstrip()
    yield line


def gateway_screen(routes, body, startup=""):
    if not routes:
        return body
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
    rows = []
    for location, names in locations.items():
        rows.extend(screen_rows(f"  {location}: {', '.join(names)}"))
    limit = 24 - bool(startup)
    if len(lines + rows + end + body) > limit:
        body = list(filter(bool, body))
    if len(lines + end + body) >= limit + 3 or (SHARE in body and len(lines + rows + end + body) > limit + 1):
        for i, row in enumerate(body):
            if row.startswith("Rescan:") and body[i + 1].endswith("backup:"):
                combined = row + "  Undo: restore from first backup:"
                if len(combined) > 80:
                    combined = row + "  Undo: first backup:"
                if len(combined) <= 80:
                    body[i:i + 2] = [combined]
                break
    if len(lines + rows + end + body) > limit:
        if len(lines + rows + end + body) == limit + 1:
            end.pop()
        else:
            lines.pop()
            end = [end[1]]
    if len(lines + end + body) >= limit and SHARE in body:
        lines[1:3] = [f"{start} may use another server which could change replies and commands."]
    fixed = lines + end + body
    space = limit - len(fixed)
    more = "  more in --full"
    available = 1024 - len("\t".join([startup, *fixed]))
    shown = rows[:max(1, space)]
    while len(shown) > 1:
        overflow = len(shown) < len(rows)
        used = sum(len(row) + 1 for row in shown)
        if len(shown) + overflow <= space and (not startup or used + (len(more) + 1 if overflow else 0) <= available):
            break
        shown.pop()
    if len(shown) < len(rows):
        if len(shown) > 1 and shown[-1].endswith(":"):
            shown.pop()
        if space > 1 and not shown[-1].endswith(":"):
            shown.append(more)
        else:
            location = next(iter(locations))
            name = next(iter(locations[location]))
            if name.endswith(".base_url") and len(f"  {location}: {name}{more}") > 80:
                name = "base_url"
            shown = [f"  {location}: {name}{more}"]
    return lines + shown + end + body


PROJECT_SETTINGS = (".claude/settings.json", ".claude/settings.local.json",
                    *(f"{place}: .claude/settings.local.json" for place in ROOT_LOCAL_GAPS))


OPEN_ISSUE = "Open a GitHub issue"


def action_list(runs):
    actions = {}
    routes = []
    sandboxes = {}
    qualified = {}
    checks = {}
    flags = total = gaps = local = scripts = 0
    unrated = 0
    for run, (report, files) in enumerate(runs):
        claude = report["harness"] == HARNESS
        actors = setting_actors(report)
        agent = "Claude" if claude else "Codex"
        prefix = f"{agent}: " if len(runs) > 1 else ""
        for title, state in report.get("_github_controls", ()):
            qualified[prefix + title, state] = None
        for state in report.get("_connector_issues", ()):
            qualified[prefix + "github.create_issue", f"{state}, service identity not checked"] = None
        issues = report.get("_github_issues", {})
        prompts = {risk["entry"]: risk["decision"] for risk in report["risks"]
                   if risk["rule"] == "destructive_tools" and "decision" in risk}
        search_prompts = report.get("_search_posting_prompts", {})
        for entry, state in issues.items():
            if state:
                if entry in search_prompts:
                    state = f"prompt. {search_prompts[entry]}"
                elif state.startswith("prompt") and entry in prompts:
                    state = prompts[entry]
                qualified[prefix + OPEN_ISSUE, state] = None
        gaps += len(report["inspection_gaps"]) + bool(report.get("auto_mode_script_scope"))
        local += len(LOCAL_COPY_GAPS.intersection(report["inspection_gaps"]))
        for source, state, check in report.get("_instruction_states", ()):
            snapshot = source.replace("settings-", "file ") + ": " if report["_selection_count"] > 1 else ""
            qualified[prefix + snapshot + INSTRUCTION_STATE, state] = check and check[1]
            if check:
                checks[check[1]] = None
        if claude and report.get("_edit_tools"):
            title = "Claude: Edit files" if len(runs) > 1 else "Edit files"
            decision, check = report.get("_edit_decision", (None, None))
            tools = report["_edit_tools"]
            reason = approval_reason((actors.get(source, "the file"), tool) for tool, source in tools.items())
            actions[3, title] = {"reason": reason, "ids": set(), "targets": {}, "decisions": [decision]}
            if check:
                checks[check[1]] = None
        for rank, title in report.get("_skill_actions", ()):
            label = f"{agent}: {title}" if len(runs) > 1 else title
            actions[rank, label] = {"reason": "a skill approves it while in use", "ids": set(), "targets": {},
                                    "decisions": [settle(approval_decision.ALREADY_APPROVED, "any",
                                                         [hook for hooks in report.get("_deciding", {}).values()
                                                          for hook in hooks])[0]]}
            if title == SEND_FILES:
                actions[rank, label]["commands"] = {("skill", entry): name for entry, name in report["_skill_commands"].items()}
        modes = {risk["entry"].partition(":")[0]: risk["configured_evidence"][0].lstrip(":")
                 for risk in report["risks"] if risk["rule"] in ("unrestricted_filesystem", "workspace_write_without_prompts")
                 and risk["configured_evidence"]}
        broad_git = next((action for risk in report["risks"] if risk.get("_broad_git") and report["_discovered"]
                          and risk["entry"].partition(":")[0] not in report["_settings_that_may_not_load"]
                          for action in approval_actions(risk, actors) if action[0] == 1), None)
        for risk in ordered(report["risks"]):
            if claude_startup.is_startup_flag(risk):
                flags += 1
                continue
            source, _, field = risk["entry"].partition(":")
            if not claude and risk["rule"] == "unrestricted_filesystem":
                sandboxes[run, source] = ("Your Codex settings turn off the sandbox." if source in files
                                          else f"{source} turns off the sandbox.")
                continue
            if risk["rule"] == "model_gateway":
                if location := risk.get("_launch_location"):
                    setting = risk["_launch_flags"]
                    tool = "Codex" if setting == "OPENAI_BASE_URL" else "Claude"
                    routes.append((location.replace("`", ""), tool, True, [setting]))
                else:
                    location = files.get(source)
                    if location not in (*PROJECT_SETTINGS, USER_SETTINGS, "$CLAUDE_CONFIG_DIR/settings.json",
                                        "~/.codex/config.toml", "$CODEX_HOME/config.toml"):
                        location = source
                    if claude:
                        names = risk.get("_project_proxy") or [field.removeprefix("env.")]
                    elif field == "openai_base_url":
                        names = [field]
                    else:
                        names = ["base_url" if field == "model_provider" else field + ".base_url"]
                    routes.append((location, agent, location in PROJECT_SETTINGS, names))
                continue
            if risk.get("_chrome") and risk["rule"] == "startup_connection" or risk["rule"] in (SELECTED_FILE.id, OTHER_PROJECTS.id):
                continue
            total += 1
            if risk.get("_skill_grant") and report.get("_skill_actions"):
                rank, title = report["_skill_actions"][0]
                label = f"{agent}: {title}" if len(runs) > 1 else title
                actions[rank, label]["ids"].add(total)
            affected = "Gemini" if risk.get("_gemini_hook_signature") else agent
            if risk["rule"] == "known_worm_hook":
                choices = [(-1, OVERVIEW_LABELS[risk["rule"]], f"don't start {affected} here, see --full", [])]
            elif claude:
                if source in report["_settings_that_may_not_load"] and risk["rule"] != "configured_program":
                    continue
                if risk.get("_project_script"):
                    scripts += 1
                if risk.get("_unrated"):
                    unrated += 1
                if answer := risk.get("_database_client"):
                    title = "Run psql"
                    if answer != approval_decision.ALREADY_APPROVED:
                        qualified[prefix + title + " (DATABASE_URL)", answer] = None
                        continue
                    choices = [(2, title, "could use the database login in your settings", [])]
                elif "_github_limits" in risk:
                    rank, title = risk["_github_action"]
                    if state := risk["_github_limits"]:
                        qualified[prefix + title, state] = None
                        continue
                    choices = [(rank, title, approval_prefix(actors.get(source, "the file")) + "it through MCP", [])]
                else:
                    choices = list(claude_actions(risk, report["_hooks"].get(risk["entry"], {}), report["_implicit_auto"], actors))
                    for (rank, title), state, origin in risk.get("_sharing_tools", ()):
                        if state:
                            qualified[prefix + title, state] = None
                        else:
                            choices.append((rank, title, approval_prefix(actors.get(origin, "the file")) + "it through MCP", []))
            elif risk["entry"] in issues:
                if issues[risk["entry"]]:
                    continue
                choices = [(3, OPEN_ISSUE, "approved in app settings", [])]
            else:
                if prompt := app_prompt(risk):
                    qualified[prefix + prompt, risk["decision"]] = None
                action = codex_action(risk, modes)
                choices = [(*action, [])] if action else []
            for rank, title, reason, asks in choices:
                if broad_git and title == "Share code":
                    _, title, reason, _ = broad_git
                label = f"{affected}: {title}" if len(runs) > 1 else title
                key = (rank, label)
                item = actions.setdefault(key, {"reason": reason, "ids": set(), "targets": {}})
                item["ids"].add(total)
                if claude:
                    if risk.get("_bypass_enabled"):
                        location = files.get(source, source.replace("settings-", "--config file "))
                        item.setdefault("bypass", {})[location] = None
                    if title == "Fetch web pages" and risk.get("_fetch_open"):
                        item["broad_fetch"] = True
                        item["reason"] = reason
                    elif not item.get("broad_fetch") and actors.get(source) == "the project" and (title == "Run a program" or (
                            field.startswith("permissions.allow.") and title != "Edit files")):
                        item["reason"] = reason
                    if report["_selection_count"] > 1 and field.startswith("permissions.allow."):
                        item.setdefault("snapshots", set()).add(source)
                    decision, check = action_decision(risk, title, report)
                    if (title == "Delete files" and risk.get("_delete_grant") in ("Bash(rm *)", "Bash(rm:*)")
                            and report["_implicit_auto"] and decision == approval_decision.ALREADY_APPROVED):
                        item["reason"] = reason
                        item["direct_rm"] = True
                    item.setdefault("decisions", []).append(decision)
                    if check:
                        checks[check[1]] = None
                elif risk["rule"] == "automatic_tools" or risk["entry"] in issues:
                    item.setdefault("decisions", []).append(risk.get("decision"))
                if title == "Install packages" and risk.get("_sharing_install"):
                    item["secondary"] = True
                if not claude and risk["rule"] == "commands_without_prompts" and modes.get(source) == "danger-full-access":
                    item.setdefault("sandboxes", []).append((run, source))
                if title == SEND_FILES:
                    for entry, command in risk["_web_commands"].items():
                        origin = entry.partition(":")[0]
                        snapshot = origin.replace("settings-", "file ") if report["_selection_count"] > 1 else actors.get(origin, "the file")
                        item.setdefault("commands", {})[snapshot, entry] = command
                if claude and report.get("_unsupported_shell_mode") and "tool: Bash" in risk["configured_evidence"]:
                    asks = []
                if claude and asks:
                    eligible = asks if risk.get("_mode") == "auto" else risk.get("_fix_rules", ())
                    item.setdefault("fix", []).extend(rule for rule in asks if rule in eligible)
                if asks and (target := target_file(report, source, files)):
                    item["targets"].setdefault(target, []).extend(asks)
    for (_, label), item in actions.items():
        if len(item.get("snapshots", ())) > 1:
            item["reason"] = f"approved in {len(item['snapshots'])} selected files (see --full)"
        if "commands" in item:
            item["reason"] = sending_reason(item["commands"], 75 - len(label))
    ranked = sorted(actions.items(), key=lambda pair: (pair[0][0], pair[1].get("secondary", False)))
    for _, item in ranked[:3]:
        for snapshot in item.get("sandboxes", ()):
            sandboxes.pop(snapshot, None)
    return ranked, total, flags, gaps, local, unrated, scripts, routes, list(sandboxes.values()), qualified, list(checks)


def read_failure(runs):
    for report, _ in runs:
        if warning := report.get("_load_warning"):
            return [row for sentence in warning for row in screen_rows(sentence)]
    if failure := next((name for report, _ in runs if (name := unread_file(report))), None):
        return [f"Couldn't read {failure},", "so this can't tell what your agent can do without asking."]
    return []


def unread_file(report):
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


def sharing_lines(runs):
    account = False
    states = {}
    gaps = {}
    for report, _ in runs:
        for risk in report["risks"]:
            if risk.get("_sharing"):
                if risk["title"] == SHARE:
                    account = True
                elif risk["title"] == HURT:
                    states.setdefault(risk["_push_limit"], []).append(risk["entry"].partition(":")[0])
                if gap := risk.get("_sharing_gap"):
                    if re.search(r"settings-\d+ permissions\.allow\b", gap):
                        gap = SHARING_GAP.format("some approvals")
                    gaps[gap] = None
    lines = [SHARE] if account else []
    for gap in gaps:
        lines.extend(screen_rows(gap))
    if not lines and states:
        if len(states) == 1 and "" in states:
            lines.append(f"{HURT} {NEAR}")
        elif len(states) == 1:
            lines.append(HURT)
            lines.extend(screen_rows(f"{next(iter(states))} {PUBLISH_NEAR}"))
        else:
            lines.append(HURT)
            for state, sources in states.items():
                lines.extend(screen_rows(f"{series(sources)}: {state or 'Pushing is one approval away.'}"))
            lines.append(PUBLISH_NEAR)
    return lines


CREDENTIAL_NAMES = {"~/.ssh": "SSH", "~/.aws": "AWS"}


def credential_line(risk, files, combined):
    folders = risk["_credential_directories"]
    source = risk["entry"].partition(":")[0]
    label = ("Codex: " if combined else "") + ("" if source in files else source + ": ")
    names = " and ".join(CREDENTIAL_NAMES[folder] for folder in folders)
    return f"{label}Commands could still read {names} credential files in {' and '.join(folders)}."


PROJECT_SCRIPT_WARNING = "Claude can run project scripts it may be able to change."
UNRATED_PREFIX = "We can't rate"
SESSION = "This session may differ: check /status in Codex."


def helper_lines(runs):
    lines = []
    for report, _ in runs:
        if report.get("_uncertain_mode"):
            continue
        for source, (subagents, workflows) in report.get("_helper_decisions", {}).items():
            label = f"Claude Code {source}" if source else "Claude Code"
            lines.extend([f"{label} subagents: {subagents}", f"{label} workflows: {workflows}"])
    return lines + [SPENDING] if lines else []


def project_startup_hook(report):
    for risk in report["risks"]:
        if risk["rule"] != "configured_program":
            continue
        hooks = report.get("_hooks", {}).get(risk["entry"], {})
        if not hooks.get("project") or "from_plugin" in hooks or hooks.get("managed_hook_block"):
            continue
        if any(record.get("matches_startup") and not record["invalid"] and claude.runs(record)
               for record in hooks["handlers"]):
            return True
    return False


def gap_summary(runs, gaps):
    for report, files in runs:
        if report["inspection_gaps"]:
            source = report["inspection_gaps"][0].partition(":")[0]
            location = files.get(source)
            if report["harness"] == HARNESS and location in (*PROJECT_SETTINGS, USER_SETTINGS, "$CLAUDE_CONFIG_DIR/settings.json"):
                detail = count(gaps, "item", "items") + (" in " if gaps == 1 else ". First gap in ")
                return f"Not checked: {detail}{location}. See --full."
            break
    return f"Not checked: {gaps}."


def short_content(runs, startup="", crowded=False, helpers=True, labels=()):
    actions, total, flags, gaps, local, unrated, scripts, routes, sandboxes, qualified, checks = action_list(runs)
    lines = [line for report, _ in runs for line in report.get("_short_logins", ())]
    total -= len(labels)
    total -= sum(report.get("_login_count", 0) for report, _ in runs)
    lines.extend(read_failure(runs))
    if runs[0][0].get("_no_setup") and [risk["rule"] for risk in runs[0][0]["risks"]] == ["environment_inheritance"]:
        lines.append("No Claude Code or Codex setup found.")
        actions, total = [], 0
    notifications = [risk for report, _ in runs if report["harness"] == "Codex"
                     for risk in report["risks"]
                     if risk["rule"] == "configured_program" and risk["entry"].endswith(":notify")]
    if notifications:
        lines.extend(["When a turn ends, the local `notify` program can receive your messages for",
                      "that turn and Codex’s final reply. We can’t tell if it forwards them."])
        total -= len(notifications)
    uncertain = any(report.get("_uncertain_mode") for report, _ in runs)
    if uncertain:
        lines.append("We can't tell which mode Claude Code will use.")
    for warning in sandboxes:
        lines.append(f"{warning} We can't tell if Codex asks first.")
    for report, files in runs:
        for risk in report["risks"]:
            if risk.get("_credential_directories") and not startup:
                lines.extend(screen_rows(credential_line(risk, files, len(runs) > 1)))
                total -= 1
    for report, _ in runs:
        decisions = report.get("_sandbox_screen")
        if not decisions:
            continue
        for source, answer in decisions.items():
            if len(report["top_level_settings"]) > 1:
                answer = f"{source}: {answer.removeprefix('Codex sandbox: ').removeprefix('Codex: ')}"
            lines.extend(screen_rows(answer))
        lines.append(SESSION)
    for report, _ in runs:
        selected = report.get("selected_file", ())
        for item in selected:
            if "provider" not in item:
                lines.extend(screen_rows(disclosure.screen(item)))
                if "outside_input" in item:
                    lines.append(item["outside_input"])
        for line in message_text.screen(selected):
            lines.extend(screen_rows(line))
        for item in report.get("other_projects", ()):
            lines.extend(screen_rows(other_projects.screen(item)))
    if any(r.get("_broad_reads") and "other_projects" not in r and "selected_file" not in r for r, _ in runs):
        lines.append("Commands can read projects beside this one. Check one: --other-project ../NAME")
    if not startup:
        possible = {item["id"]: item for report, _ in runs for item in report.get("_possible_warnings", ())}
        warnings = {}
        for report, _ in runs:
            for risk in report["risks"]:
                matches = [item for item in risk.get("_server_warnings", ()) if item["status"] == "Open"]
                if matches:
                    total -= 1
                    warnings.update((item["id"], item) for item in matches)
        for key, item in {**warnings, **possible}.items():
            title = item["title"].removeprefix("Your installed ")
            server_uncertainty = "" if key in warnings else " The server may still be enabled."
            stop = " Stop it." if item["action"].startswith("Stop the server") else ""
            lines.extend(screen_rows(f"Warning: {title}.{server_uncertainty}{stop} See --full."))
    targets = {}
    covered = set()
    counts = lines
    summary = []
    skill = next((report for report, _ in runs if report.get("_skill_actions")), None)
    sharing = [] if startup else sharing_lines(runs)
    for report, _ in runs:
        if report.get("search_posting"):
            sharing.append("A web page could steer what Codex posts to GitHub as you. See --full.")
    summarized = unrated + scripts
    chrome = any(r.get("_chrome") for report, _ in runs for r in report["risks"])
    unsupported = any(report.get("_unsupported_shell_mode") for report, _ in runs)
    if unsupported and not any(approval_decision.UNKNOWN in item.get("decisions", ()) for _, item in actions[:3]):
        lines.append(f"Claude Code shell commands: {approval_decision.UNKNOWN}")
    warn_startup = not startup and any(project_startup_hook(report) for report, _ in runs)
    if actions:
        amount = count(len(actions), "risky thing", "risky things")
        heading = f"Review {amount}:" if unsupported else f"Your agent can do {amount} without asking you:"
        lines.extend([heading, ""])
        width = max(len(key[1]) for key, _ in actions[:3])
        decisions = [merge(item.get("decisions", ())) for _, item in actions[:3]]
        shared = decisions[0] if len(set(decisions)) == 1 and len(actions) > 1 else None
        for number, ((_, title), item) in enumerate(actions, 1):
            covered.update(item["ids"])
            if number > 3:
                continue
            decision = decisions[number - 1]
            if decision == approval_decision.ALREADY_APPROVED or decision == shared:
                decision = None
            if warn_startup and item["reason"] == "the project sets a hook at startup":
                item["reason"] += ". See --full."
                warn_startup = False
            reason = screen_reason(decision, item["reason"])
            indent = max(len(title) + 2, min(width + 2, 77 - len(reason)))
            if decision == approval_decision.AI and any(row.get("direct_rm") for _, row in actions[:3]):
                indent = width + 2
            if reason.startswith("don't start "):
                indent = min(len(title) + 2, 77 - len(reason))
            line = f"{number}. {title.ljust(indent)}{reason}".rstrip()
            cause = f"{number}. {title.ljust(max(len(title) + 2, min(width + 2, 77 - len(item['reason']))))}{item['reason']}"
            if len(line) <= 80:
                lines.append(line)
            elif ", " in item["reason"] and len(cause) > 80:
                first, rest = item["reason"].split(", ", 1)
                lines.extend(screen_rows(f"{number}. {title}  {first},"))
                lines.extend(screen_rows("    " + screen_reason(decision, rest)))
            elif not decision:
                lines.append(f"{number}. {title}  see --full for the approvals")
                continue
            elif len(cause) <= 80:
                lines.extend([cause.rstrip()] if crowded else [cause.rstrip(), "    " + decision])
            else:
                lines.append(f"{number}. {title}  {decision}")
            for target, asks in item["targets"].items():
                targets.setdefault(target, []).extend(asks)
        if shared and shared != approval_decision.ALREADY_APPROVED and not crowded:
            line = f"1-{min(len(actions), 3)}: {shared}"
            if shared == approval_decision.UNKNOWN and checks and len(f"{line} Check {checks[0]}.") <= 80:
                line += f" Check {checks.pop(0)}."
                checks.clear()
            lines.append(line)
        if not startup:
            for _, item in actions:
                for location in item.get("bypass", ()):
                    lines.extend(screen_rows(f'In {location}, set permissions.defaultMode to "default".'))
        if sharing:
            lines.extend(sharing)
        elif not summarized:
            lines.append("")
        counts = [] if (routes and targets) or skill else lines
        if len(actions) > 3:
            summary.append(f"{len(actions) - 3} more like these.")
            for (_, label), item in actions[3:]:
                if "commands" in item:
                    prefix = f"{label.replace(SEND_FILES, 'Send files')}: "
                    lines.extend(screen_rows(prefix + sending_reason(item["commands"], 80 - len(prefix))))
        extra = total - len(covered) - summarized
        if extra > 0:
            summary.append(count(extra, "other finding", "other findings") + "." if summary else f"Also found: {extra} more.")
        position = len(counts)
    else:
        lines.extend(sharing)
        if not summarized and not chrome and (not lines or (total or labels) and not (startup or uncertain or read_failure(runs))):
            if gaps or flags:
                lines.append("Some checks are incomplete." if gaps else "Check the startup flags below.")
            if gaps and not (labels or total or qualified or routes or flags or local or startup):
                lines.extend(screen_rows(gap_summary(runs, gaps)))
                gaps = 0
            if not flags and not routes and not any(state == approval_decision.UNKNOWN for _, state in qualified):
                findings = ordered([risk for report, _ in runs for risk in report["risks"]
                                    if not risk.get("_env_absent") and risk not in labels])
                if findings and not startup:
                    first = findings[0]
                    label = overview_label(first, first.get("title") or first.get("_title") or "")
                    if first["rule"] == "forked_skill_hooks":
                        label = "A skill's guard hook may not run"
                    if label.startswith(("Commands ", "Read ", "Run ", "Use ", "Line ", "Deny ", "Attempt ")):
                        label = label[0].lower() + label[1:]
                    prefix = "1 finding:" if total == 1 else f"{total} findings. First:"
                    lines.extend(screen_rows(f"{prefix} {label}. See --full."))
                    total = 0
                elif not labels and not total and not gaps and not lines:
                    lines.append("We didn't find anything risky that your agent can do without asking.")
    if warn_startup:
        lines.append("Project SessionStart hook may run. See --full to review with hooks off.")
    if scripts:
        lines.append(PROJECT_SCRIPT_WARNING)
    if unrated:
        if unsupported:
            lines.append(f"{UNRATED_PREFIX} {count(unrated, 'approval', 'approvals')}.")
        elif unrated == 1:
            lines.append("1 approval runs without asking. We can't tell how risky it is.")
        else:
            lines.append(f"{unrated} approvals run without asking. We can't tell how risky they are.")
    if chrome:
        lines.append(CHROME_DEFAULT_ON)
    if not actions and total > summarized:
        agents = " and ".join(report["harness"] for report, _ in runs)
        prefix = "Also found: " if lines or routes else ""
        lines.append(f"{prefix}{count(total - summarized, 'finding', 'findings')} in {agents} settings.")
    if qualified and lines and lines[-1]:
        lines.append("")
    for (title, state), check in qualified.items():
        line = f"{title}  {state}"
        lines.extend([line] if len(line) <= 80 else [title, f"  {state}"])
        if crowded and check:
            lines.extend(screen_rows(f"Check {check}."))
    if checks and not crowded and any(approval_decision.UNKNOWN in line for line in lines):
        lines.extend(screen_rows(f"Check {checks[0]}."))
    if skill:
        location = skill["_skill_file"]
        edit_line = f"Narrow or remove allowed-tools in {location}."
        lines.append(edit_line if location and len(edit_line) <= 80 else
                     "Narrow or remove allowed-tools in the skill files listed in --full.")
    if flags:
        counts.append(f"Startup flags: {flags}.")
    if any(report.get("_private_requested") for report, _ in runs):
        gaps -= local
        local = 0
    if gaps:
        detail = count(local, "private settings file", "private settings files") if local else str(gaps)
        if local and gaps > local:
            detail += f". Also unchecked: {gaps - local}"
        if summary and (len(summary) > 1 or position == len(counts)):
            summary.append(f"Not checked: {detail}.")
        else:
            counts.append(f"Not checked: {detail}.")
    if summary:
        counts[position:position] = screen_rows(" ".join(summary))
    if counts is not lines and counts:
        row = counts[0]
        for detail in counts[1:]:
            if len(row) + 2 + len(detail) > 80:
                lines.append(row)
                row = detail
            else:
                row += "  " + detail
        lines.append(row)
    if not startup and (names := financial_services.combined(report for report, _ in runs)):
        setup, limit = financial_services.line(names).split(". ", 1)
        lines.extend(screen_rows(setup + "."))
        lines.extend(screen_rows("    " + limit))
    if helpers and not startup:
        lines.extend(helper_lines(runs))
    return lines, targets, routes, bool(sandboxes)


def short_lines(runs, startup=""):
    lines, targets, routes, _ = short_content(runs, startup)
    return gateway_screen(routes, lines, startup), targets


BACKUP_STEPS = (f"[ -e {BACKUP} ] ||", f"(umask 077 && cp -n {USER_SETTINGS} {BACKUP})")


def edit(target, asks, rescan, create=False):
    user = target == USER_SETTINGS and sys.platform != "win32"
    if create:
        lines = ["", f"Create {target} with these contents:", "```"]
    else:
        lines = ["", "Back up once and keep the first backup out of Git:"]
        if user:
            lines.extend(BACKUP_STEPS)
        instruction = "Append missing rules and keep the rest." if user else "Append missing rules. Keep the rest."
        lines.extend([f"Edit {target} manually. {instruction}", "```json"])
    rules = list(dict.fromkeys(asks))
    line = '{"permissions":{"ask":['
    for index, rule in enumerate(rules):
        item = json.dumps(rule) + ("," if index + 1 < len(rules) else "]}}")
        if len(line + item) > 80:
            lines.append(line)
            line = "  "
        line += item
    lines.append(line)
    if create:
        return lines + ["```", f"Rescan: {rescan}", "Undo: remove the file you just created if you haven't changed it."]
    lines.extend(["```", f"Rescan: {rescan}", "Undo: restore that file from its first backup" + (":" if user else ".")])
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


def make_room_for_labels(screen, helpers):
    if "" in screen:
        screen.remove("")
        return True
    for i, line in enumerate(screen):
        if not re.match(r"\d+ more like these\.|Also found: \d+ more\.|Not checked: \d+\.", line):
            continue
        if i and len(screen[i - 1]) + len(line) < 80 and not re.match(r"\d+\. ", screen[i - 1]):
            screen[i - 1:i + 1] = [screen[i - 1] + " " + line]
            return True
        summary, _, gap = line.partition(" Not checked: ")
        for j, target in enumerate(screen):
            if target not in helpers and not target.startswith(("See it all:", "Full:")):
                continue
            if len(summary) + len(target) >= 80:
                continue
            if gap:
                check = " Not checked: " + gap
                slot = next((k for k, row in enumerate(screen) if k != j and len(row + check) <= 80
                             and (row in helpers or re.match(r"\d+ approvals? runs? without asking", row))), None)
                if slot is None:
                    continue
                screen[slot] += check
            screen[j] = summary + " " + target
            del screen[i]
            return True
    return False


def short_report(runs, args):
    baseline = short_screen(runs, args, helpers=False)
    extra = set(helper_lines(runs))
    helpers = False
    if extra:
        shown = short_screen(runs, args)
        rows = shown.splitlines()
        unchanged = [line for line in rows if line and line not in extra] == list(filter(None, baseline.splitlines()))
        if len(rows) <= 24 and unchanged:
            baseline = shown
            helpers = True
    labels = [risk for report, _ in runs if report["harness"] == "Codex" for risk in report["risks"] if mcp_auto(risk)]
    if not labels:
        return baseline
    screen = short_screen(runs, args, helpers=helpers, labels=labels).splitlines()
    position = next((i for i, line in enumerate(screen) if line.startswith(("Also found:", "Not checked:", "See it all:", "Full:"))
                     or "more like these." in line), len(screen))
    if len(screen) == 24 and any(risk.get("_token_action") for report, _ in runs for risk in report["risks"]):
        extra.add(CHROME_DEFAULT_ON)
    if len(screen) > 24 or (len(screen) == 24 and not make_room_for_labels(screen, extra)):
        return baseline
    screen.insert(position, "Codex may use tools without asking if their server calls them safe. See --full.")
    return "\n".join([*screen, ""])


def short_screen(runs, args, crowded=False, helpers=True, labels=()):
    rescan = command(args, any(report.get("_private_requested") for report, _ in runs))
    lines, targets, routes, sandbox = short_content(runs, crowded=crowded, helpers=helpers, labels=labels)
    skill_warning = any(risk.get("_skill_warning") for report, _ in runs for risk in report["risks"])
    if skill_warning:
        lines.append("A skill has an approved command that may run on load. See --full.")
    lead = read_failure(runs)
    start = lines.index(lead[-1]) + 1 if lead and lead[-1] in lines else 0
    lines[start:start] = short_lines_for_repository(runs)
    notice = private_notice(runs, args)
    if notice:
        lines[:0] = notice
    placeholder_note = "Use the same paths in the same order for the placeholders below."
    if args.config or args.rules or args.workspace or args.data or args.mcp_advisories or args.records or args.other_project:
        if notice and notice[0] == PRIVATE_SKIPPED:
            lines[0] += " Replace placeholders."
        else:
            lines.append(placeholder_note)
    private_gap = SHARING_GAP.format(".claude/settings.local.json")
    if notice and notice[0] == PRIVATE_SKIPPED and private_gap in lines:
        lines.remove(private_gap)
        if lines[0] == PRIVATE_SKIPPED:
            lines[0] += " That includes sharing."
        else:
            lines[0] = "Private project approvals unchecked, including sharing. Replace placeholders."
    fix = offer_fix(runs, args)
    create = any(report.get("_new_user_asks") for report, _ in runs)
    before_edit = None
    if targets and not fix:
        before_edit = lines[:]
        target = next(iter(targets))
        lines.extend(edit(target, targets[target], rescan, create))
    if lines and lines[-1]:
        lines.append("")
    footer = len(lines)
    if fix:
        lines.append(f"Fix these:    {command_without_options()} fix")
    full = ("See it all:   " if fix else "See it all: ") + f"{rescan} --full"
    selected = sandbox or any("selected files (see --full)" in row for row in lines)
    if len(full) > 80 and (notice or args.expect_repo or selected and len(args.config or ()) > 1 or args.other_project):
        full = f"Full: {rescan} --full"
    if len(full) > 80 and args.expect_repo and not args.other_project:
        full = "See it all: run the same command with --full."
    lines.extend(continued(full) if args.other_project else [full])
    if can_read_logins(runs):
        if len(lines) >= 24 and lines[-2] == "":
            lines.pop(-2)
            footer -= 1
        lines.append(f"Next: find and cancel old logins: {command_without_options()} logins")
    screen = gateway_screen(routes, lines)
    edit_start = "Back up once and keep the first backup out of Git:"
    if len(screen) > 24 and edit_start in lines and lines[lines.index(edit_start) - 1] == "" and any(
            re.match(r"1-\d: |    (Another AI decides|We couldn't determine who decides)\.$", line) for line in lines):
        del lines[lines.index(edit_start) - 1]
        footer -= 1
        screen = gateway_screen(routes, lines)
    if len(screen) > 24 and SESSION in screen:
        screen = list(filter(bool, screen))
        if len(screen) > 24 and FULL_ACCESS_SCREEN in screen:
            screen = gateway_screen(routes, [line for line in lines if line not in (SESSION, FULL_ACCESS_SCREEN)])
    if notice and len(screen) == 25 and not routes and "" in screen:
        screen.remove("")
    if skill_warning and len(screen) == 25:
        if "" in screen:
            screen.remove("")
        elif f"Rescan: {rescan}" in screen:
            index = screen.index(f"Rescan: {rescan}")
            steps = "  ".join(screen[index:index + 2])
            if len(steps) <= 80:
                screen[index:index + 2] = [steps]
    if before_edit is not None and len(screen) > 24:
        before_edit.append("To change these, see the steps in --full.")
        screen = gateway_screen(routes, before_edit + [""] + lines[footer:])
    if len(screen) > 24 and any(item.get("provider") for report, _ in runs for item in report.get("selected_file", ())):
        screen = list(filter(bool, screen))
        if len(screen) > 24:
            for report, _ in runs:
                items = report.get("selected_file", ())
                rows = [row for line in message_text.screen(items) for row in screen_rows(line)]
                if rows and rows[0] in screen:
                    index = screen.index(rows[0])
                    screen[index:index + len(rows)] = message_text.compact(items)
    if not crowded and any(re.match(r"1-\d: |Check \w+ group \d|    (Another AI decides|We couldn't determine who decides)\.$", line)
                             for line in lines) and (
            routes or len(screen) > 24 or "To change these, see the steps in --full." in screen):
        return short_screen(runs, args, crowded=True, helpers=helpers, labels=labels)
    if len(screen) > 24 and (args.other_project or any(r.get("_project_container_error") or r.get("_broad_reads") for r, _ in runs)):
        screen = list(filter(bool, screen))
        for index in range(len(screen) - 1, 0, -1):
            if len(screen) <= 24:
                break
            if re.match(r"\d+ more like these\.|Also found: \d+ more\.|Not checked: \d+\.|To change these,", screen[index]):
                detail = "See --full for steps." if screen[index].startswith("To change these,") else screen[index]
                joined = f"{screen[index - 1]} {detail}"
                if len(joined) <= 80 and not re.match(r"\d+\. ", screen[index - 1]):
                    screen[index - 1:index + 1] = [joined]
    if placeholder_note in screen and not any(rescan in row or other_projects.OPTION in row
                                              for row in screen[screen.index(placeholder_note) + 1:]):
        screen.remove(placeholder_note)
    return "\n".join([*screen, ""])
