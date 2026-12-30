import json
from pathlib import Path
import sys

from . import claude_startup
from .claude_report_context import HARNESS
from .claude_report_finding_text import blocked_allowance, blocked_elsewhere
from .claude_report_opening import USER_SETTINGS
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


def capability(risk, claude):
    rule = risk["rule"]
    notes = risk.get("configured_evidence", ())
    if not claude:
        if rule == "commands_without_prompts" and risk["entry"].endswith(":approval_policy") and "never" in notes:
            return "Run allowed commands  approval_policy = never"
        if rule == "workspace_write_without_prompts" and risk["entry"].endswith(":sandbox_mode") and "workspace-write" in notes:
            return "Write workspace files  sandbox_mode = workspace-write"
        if rule == "network_access" and notes[:2] == ["true", "workspace-write option"]:
            return "Reach the network  sandbox_workspace_write.network_access = true"
        if rule == "configured_program" and "stdio; command withheld" in notes:
            return "Start a program  mcp_servers command"
        return None
    if rule == "commands_without_prompts" and "bypassPermissions" in notes:
        return "Skip prompts  permissions.defaultMode = bypassPermissions"
    if rule == "saved_approval" and not (risk.get("_auto_code") or blocked_allowance(risk) or blocked_elsewhere(risk)):
        if "broad: every command" in notes:
            return "Run any command  permissions.allow covers all Bash"
        if risk.get("_whole_program"):
            for program, action in (("python3", "Run code"), ("python", "Run code"), ("node", "Run code"),
                                    ("rm", "Delete files"), ("git", "Push code"), ("gh", "Merge pull requests")):
                if "program: " + program in notes:
                    return f"{action}  permissions.allow covers every {program} command"
    if rule == "configured_program" and "command withheld" in notes:
        for event in ("PreToolUse", "SessionStart"):
            if any(note.startswith(event + ":") for note in notes):
                return f"Start a program  hooks.{event}"
    if rule == "unsandboxed_reads" and notes in (["false (default)"], ["false"]):
        return "Read credentials  sandbox.enabled = false" + (" (default)" if "default" in notes[0] else "")
    if notes == ["auto"]:
        action = {"auto_mode_pushes": "Publish code", "auto_mode_deletes": "Delete files",
                  "auto_mode_plugin_installs": "Install plugins", "unsandboxed_reads": "Read credentials"}.get(rule)
        if action:
            return f"{action}  permissions.defaultMode = auto"
    return None


def compact_json(settings):
    lines = [""]
    for token in json.JSONEncoder(separators=(",", ":")).iterencode(settings):
        if len(lines[-1]) + len(token) > 80:
            lines.append("")
        lines[-1] += token
    return lines


def edit(report, files, rescan):
    paste = report.get("grouped_changes", {}).get("paste")
    if not paste:
        return []
    source = paste["file"]
    settings = paste["settings"]
    if any(rule.startswith("mcp__") for rule in settings.get("permissions", {}).get("ask", ())):
        return []
    target = files.get(source)
    if not report["_discovered"]:
        target = "--config file " + source.removeprefix("settings-")
    elif target not in (USER_SETTINGS, "$CLAUDE_CONFIG_DIR/settings.json", ".claude/settings.json"):
        return []
    lines = ["", f"Edit {target} manually. Review --full first.",
             "Back up once per file and keep the first backup private and out of Git.",
             "Merge objects, replace shown values, append missing items. Keep the rest."]
    if settings.get("sandbox", {}).get("failIfUnavailable"):
        lines.append("Claude needs a working sandbox to start. Omit sandbox on native Windows.")
    return [*lines, "```json", *compact_json(settings), "```", f"Rescan: {rescan}",
            "Undo: restore that file from its first backup."]


def short_lines(runs):
    total = gaps = flags = 0
    rows = []
    agents = []
    for report, _ in runs:
        claude = report["harness"] == HARNESS
        agent = "Claude" if claude else "Codex"
        agents.append(report["harness"])
        gaps += len(report["inspection_gaps"]) + bool(report.get("auto_mode_script_scope"))
        for risk in ordered(report["risks"]):
            if claude_startup.is_startup_flag(risk):
                flags += 1
                continue
            total += 1
            if len(rows) < 3 and (text := capability(risk, claude)):
                row = f"{len(rows) + 1}. {agent}: {text}"
                if len(row) <= 80 and not any(line[3:] == row[3:] for line in rows):
                    rows.append(row)
    lines = [f"{' and '.join(agents)} settings: {count(total, 'finding', 'findings')}."]
    if rows:
        lines.extend(["What these settings could allow without asking:", *rows])
    if not total:
        lines.append("No findings does not mean your setup is safe.")
    if rows and total > len(rows):
        lines.append(f"Also found: {total - len(rows)} more.")
    if flags:
        lines.append(f"Startup flags: {flags}.")
    if gaps:
        lines.append(f"Not checked: {gaps}.")
    return lines


def short_report(runs, args):
    rescan = command(args)
    lines = short_lines(runs)
    edits = next((edit(report, files, rescan) for report, files in runs if report["harness"] == HARNESS), [])
    if args.config or args.rules or args.workspace or args.data or args.mcp_advisories:
        lines.append("Use the same paths in the same order for the placeholders below.")
    return "\n".join([*lines, *edits, f"See it all: {rescan} --full", ""])
