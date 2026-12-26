import re

from . import claude
from .claude import AUTO_DEFAULT, HIPAA_END, HIPAA_START, DOTTED, ALLOW_WRITE


HARNESS = "Claude Code"
DEFAULT_USER_SETTINGS_LOCATION = "your user settings (usually `~/.claude/settings.json`)"
PEER_ACTIONS = {
    "hold": "Claude Code shows a notice for each message instead of delivering it.",
    "refuse": "Claude Code drops each message.",
}
STARTING_FOLDER = "starting folder"
PROJECT_LOCAL_GAP = (f"In the {STARTING_FOLDER}, .claude/settings.local.json is present and was not inspected. "
                     "It can override settings in the user and shared project files.")
ROOT_LOCAL_GAPS = {place: f".claude/settings.local.json at the {place} was not inspected. "
                          "It can override settings in the user and shared project files."
                   for place in ("repository root", "main checkout")}
SKIPPED_LOCAL_HOOK_NOTE = ("stay-safe skipped .claude/settings.local.json. It could turn these hooks off. "
                           "Run stay-safe with `--agent claude --config .claude/settings.local.json` "
                           "to inspect it separately.")

LOCAL_LOCATION_GAP = ("The location of .claude/settings.local.json could not be checked. "
                      "Repository metadata or the settings folder was inaccessible or invalid.")
LOCAL_COPY_GAPS = {PROJECT_LOCAL_GAP, *ROOT_LOCAL_GAPS.values()}
LOCAL_GAPS = {LOCAL_LOCATION_GAP, *LOCAL_COPY_GAPS}
DATABASE_COMMAND_SCOPE = "direct `psql`, `mysql` or `sqlite3` commands"
DATABASE_MCP_SCOPE = f"an explicitly named MCP `{claude.DATABASE_MCP_TOOL}` tool"
AUTO_START_EXCEPTIONS = (f"Sessions eligible for your organization's HIPAA configuration on Claude Code {DOTTED % HIPAA_START} through "
                         f"{DOTTED % HIPAA_END}, and sessions where auto mode isn't available, start in `default`.")
PROJECT_FOLDER_GAP = "The project's .claude folder could not be checked; its settings were not inspected."
CHECK_MODE = "Check your other settings files and any permission mode selected at startup."
AUTO_START = (f"so terminal and VS Code sessions start in auto mode from Claude Code {DOTTED % AUTO_DEFAULT}. `claude -p` runs and the "
              f"Agent SDK start in `default`. {AUTO_START_EXCEPTIONS}")
MISSING_FILE_KNOWN = "Settings file was not found."
MISSING_FILE_AUTO = "Settings file was not found, " + AUTO_START
MODE_OMITTED = "permission_mode_omitted"
CHOOSE_MODE = ("If you want to choose a mode in this file, set `permissions.defaultMode` to the mode you want, "
               "such as `default`.")
BUILT_IN_MODE = "The built-in mode depends on the version and how you start Claude Code."
SELECTED_START_LIMIT = "This scan cannot establish your session’s starting mode from the selected file."
ALLOW_READ_REPAIR = "Set `sandbox.filesystem.allowRead` to a list of paths sandboxed commands may read, or remove it."
ALLOW_WRITE_REPAIR = f"Set `{ALLOW_WRITE}` to a list of paths sandboxed commands may write to, or remove it."
MCP_SOURCES = re.compile(r"mcp-\d+")


def from_mcp_file(text):
    return MCP_SOURCES.fullmatch(text.partition(":")[0]) is not None


STARTUP_CHOICES = {
    "true": ("success-only placeholder in a POSIX shell", "The standard `true` command returns success without printing "
             "anything. You can keep this placeholder or remove it."),
    "pwd": ("working directory for Claude in a POSIX shell", "The standard `pwd` command prints the working directory. "
            "Keep it if you want Claude to receive that directory at session start. Removing it stops this hook from "
            "supplying the directory."),
}


def place(record):
    choice = STARTUP_CHOICES.get(record.get("startup_command"))
    detail = f", {choice[0]}" if choice else ""
    return f"`{record['event']}` (matcher group {record['group']}, hook {record['position']}{detail})"


def subject(record):
    return f"The `{record['event']}` hook at matcher group {record['group']}, hook {record['position']}"


def where(record):
    return f"hook {record['position']} of matcher group {record['group']} under `hooks.{record['event']}`"


def series(items, last):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + last + items[-1]
