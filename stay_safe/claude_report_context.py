import re

from . import claude
from .claude import ALLOW_WRITE


HARNESS = "Claude Code"
DEFAULT_USER_SETTINGS_LOCATION = "your user settings (usually `~/.claude/settings.json`)"
PEER_ACTIONS = {
    "hold": "Claude Code shows a notice for each message instead of delivering it.",
    "refuse": "Claude Code drops each message.",
}
PROJECT_LOCAL_GAP = (".claude/settings.local.json is present and was not inspected. "
                     "It can override settings in the user and shared project files.")
ROOT_LOCAL_GAPS = {place: f".claude/settings.local.json at the {place} was not inspected. "
                          "It can override settings in the user and shared project files."
                   for place in ("repository root", "main checkout")}
LOCAL_SWITCH_RESULTS = {
    True: "disableAllHooks is true.",
    False: "disableAllHooks is false.",
    "unset": "The file does not set disableAllHooks.",
    "invalid": "The disableAllHooks value must be true or false.",
    "duplicate": "The disableAllHooks key appears more than once.",
    "unreadable": "The file could not be read as a JSON object. The check needs a regular UTF-8 file of at most 1 MiB "
                  "with no links.",
}
LOCAL_SWITCH_GAPS = {state: f".claude/settings.local.json: {result} Other settings were not checked."
                     for state, result in LOCAL_SWITCH_RESULTS.items()}
LOCAL_SWITCH_NOTES = {
    "skipped": "stay-safe skipped .claude/settings.local.json. It could turn these hooks off. "
               "Rerun with --check-local-hooks from this folder to check disableAllHooks.",
    True: "These hooks are turned off in your private local settings (disableAllHooks is true).",
    False: "The disableAllHooks switch in your private local settings is false and does not turn these hooks off.",
    "unset": "Your private local settings do not set disableAllHooks.",
}


def local_git_message(place, status, switch_gap=None):
    previous = switch_gap or (PROJECT_LOCAL_GAP if place == "starting folder" else ROOT_LOCAL_GAPS[place])
    if place == "starting folder":
        previous = "In the starting folder, " + previous
    location = f"in the {place}" if place == "starting folder" else f"at the {place}"
    ignore = f"add `/settings.local.json` at the end of `.claude/.gitignore` in the {place}"
    check = (f"Run `git -c core.fsmonitor=false check-ignore -q -- .claude/settings.local.json` from the {place}. "
             "Exit 0 means ignored, 1 means unignored. Any other status means the check failed.")
    check_index = (f"Run `git -c core.fsmonitor=false ls-files --error-unmatch -- .claude/settings.local.json` from the {place}. "
                   f"If Git lists the file, it is tracked. If it reports no match, check the ignore rules. {check}")
    diagnosis, step = {
        "tracked": ("Git tracks this file. A commit can include its local settings.",
                    f"An ignore rule alone cannot untrack it. To keep your copy on disk, run "
                    f"`git rm --cached -- .claude/settings.local.json` from the {place}, then {ignore}."),
        "eligible": ("An ordinary `git add .` from the repository root can pick up this untracked file.",
                     f"To keep its settings local, {ignore} before staging."),
        "ignored": ("Git ignores this untracked file.",
                    "No change is needed. An ordinary `git add .` skips this file."),
        "unknown index": ("stay-safe could not check the Git index for this copy.", check_index),
        "unknown config": ("stay-safe could not check the Git configuration that applies to this copy.", check_index),
        "unknown ignore": ("Git does not track this file. stay-safe could not check all the ignore rules for this copy.", check),
    }[status]
    raw = f"{diagnosis} {previous} {step}".replace("`", "")
    lead = (f"**{diagnosis}** The contents of `.claude/settings.local.json` {location} were not inspected. "
            "Its settings can override the user and shared project files.")
    if switch_gap:
        lead = f"**{diagnosis}** {switch_gap}"
    return raw, (lead, step)


LOCAL_GIT_STATUSES = ("tracked", "eligible", "ignored", "unknown index", "unknown config", "unknown ignore")
LOCAL_GIT = {(place, status): local_git_message(place, status)
             for place in ("starting folder", *ROOT_LOCAL_GAPS)
             for status in LOCAL_GIT_STATUSES}
LOCAL_SWITCH_GIT = {(status, state): local_git_message("starting folder", status, message)
                    for status in LOCAL_GIT_STATUSES for state, message in LOCAL_SWITCH_GAPS.items()}
GIT_LOCAL_GAPS = dict([*LOCAL_GIT.values(), *LOCAL_SWITCH_GIT.values()])
LOCAL_LOCATION_GAP = ("The location of .claude/settings.local.json could not be checked. "
                      "Repository metadata or the settings folder was inaccessible or invalid.")
UNREAD_LOCAL_GAPS = {PROJECT_LOCAL_GAP, LOCAL_LOCATION_GAP, *ROOT_LOCAL_GAPS.values(),
                     *(message for message, _ in LOCAL_GIT.values())}
LOCAL_GAPS = UNREAD_LOCAL_GAPS | {*LOCAL_SWITCH_GAPS.values(), *(message for message, _ in LOCAL_SWITCH_GIT.values())}
DATABASE_COMMAND_SCOPE = "direct `psql`, `mysql` or `sqlite3` commands"
DATABASE_MCP_SCOPE = f"an explicitly named MCP `{claude.DATABASE_MCP_TOOL}` tool"
AUTO_START_EXCEPTIONS = ("Sessions eligible for your organization's HIPAA configuration on Claude Code 2.1.285 through "
                         "2.1.325, and sessions where auto mode isn't available, start in `default`.")
PROJECT_FOLDER_GAP = "The project's .claude folder could not be checked; its settings were not inspected."
CHECK_MODE = "Check your other settings files and any permission mode selected at startup."
AUTO_START = ("so terminal and VS Code sessions start in auto mode from Claude Code 2.1.283. `claude -p` runs and the "
              f"Agent SDK start in `default`. {AUTO_START_EXCEPTIONS}")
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
