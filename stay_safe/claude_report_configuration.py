import re

from . import chalkbadger_data, claude, claude_startup, mcp_read_only
from .claude import (
    PROJECT_BYPASS_END, DOTTED, ADDITIONAL_DIRECTORIES, ALLOW_READ_LIST, ALLOW_WRITE, ALLOW_WRITE_LIST, AUTO_CONTINUE, AUTO_MODE_GAP,
    AUTO_MODE_LISTS, BUILT_IN_MCP, CLOUD_MODES, COMMAND_BLANK, COMMAND_DISABLE_SOURCE, COMMAND_MISSING,
    COMMAND_NON_TEXT, COMMAND_OBJECT, COMMAND_SUPPRESSED, COMMAND_TYPE, DENY_READ_LIST, DENY_WRITE_LIST,
    DISABLE_AUTO_GAP, ENV_OTHER_NAMES, EXCLUDED_COMMAND_MATCHES, FIELD_GAP, FIELD_TABLE,
    GLOBAL_CONFIG_SOURCE, HELPER_USE, JSON_STOPPED, LOCAL_MCP_COUNT, LOCAL_MCP_NO_KEY, LOCAL_MCP_SOURCE,
    LOCAL_MCP_UNUSABLE, LOCAL_PROJECT_UNUSABLE, matcher_step, MCP_APPROVALS, MCP_FILE, MCP_FLAG_GAP,
    MCP_INVALID_GAP, MCP_LIST_GAP, MCP_NOT_AN_OBJECT, MCP_TOGGLE_NOT_A_LIST, MCP_TOGGLE_UNKNOWN, MCP_UNREAD,
    MISSING_FILE_MODE, PLUGIN_BIN_UNREAD, PLUGIN_HOOKS_UNREAD, PLUGIN_MANIFEST_HOOKS, PLUGIN_MANIFEST_MCP,
    PLUGIN_MANIFEST_MONITORS, PLUGIN_MANIFEST_UNREAD, PLUGIN_MCP_UNREAD, PLUGIN_MODULES, PLUGIN_MODULES_OFF,
    PLUGIN_MODULES_STEP, PLUGIN_MONITOR_ENTRY, PLUGIN_MONITORS_MANIFEST_UNREAD, PLUGIN_MONITORS_UNREAD,
    PLUGIN_NO_WRAPPER, PLUGIN_SCOPE, PLUGIN_SCOPE_LOCAL, POWERSHELL_READ, REMOTE_CONTROL, RULE_GAP,
    SANDBOX_FILESYSTEM_OBJECT, SELECTED_LIST, SELECTED_MISSING, SOCKET_LIST, SSH_CONFIG_SCOPE,
    SSH_HOOKS_GAP, STARTUP_INVALID, STARTUP_KEYS, TOGGLE_KEYS as TOGGLE_LISTS, TRUST_KEY, TRUST_KIND,
    TRUST_PATH_KIND, TRUST_SOURCE, TRUST_TOTAL_UNUSABLE, UNKNOWN_EVENT, UNREAD_ENABLE, UNREAD_PLUGINS,
    UNREAD_PLUGINS_LOCAL, USER_MCP_NOT_AN_OBJECT, USER_MCP_SOURCE, USER_MCP_UNREAD, WORKSPACE_COMMANDS,
)
from .codex import INVALID_BOOLEAN_GAP, user_home
from .instructions import (
    IMPORT_UNREAD, INSTRUCTION_UNREAD, outside_place, RECOGNIZED, UTF16_INSTRUCTION_ADVICE,
    within as path_within,
)
from .project_launches import PROJECT_UNREAD_PREFIX
from .rules import (
    BACKGROUND_BYPASS, BROAD_WRITES, LEGACY_MANAGED_SETTINGS, MANAGED_SETTINGS_MODE, PROJECT_MEMORY, TRUST_INCIDENT,
    USER_MANAGED_SETTINGS,
)
from pathlib import Path
from .claude_report_connections import bypass_turned_off, MCP_DECISION, MCP_SERVER_PATTERNS, MCP_TOGGLE, WORDS
from .claude_report_context import (
    ALLOW_READ_REPAIR, ALLOW_WRITE_REPAIR, AUTO_START, BUILT_IN_MODE, CHECK_MODE, DATABASE_COMMAND_SCOPE,
    DATABASE_MCP_SCOPE, from_mcp_file, LOCAL_GAPS, LOCAL_LOCATION_GAP,
    MISSING_FILE_AUTO, MISSING_FILE_KNOWN, PROJECT_FOLDER_GAP, PROJECT_LOCAL_GAP, ROOT_LOCAL_GAPS, series, STARTING_FOLDER,
)
from .claude_report_opening import finding_target
from .claude_report_hooks import SELECTED_WORM_GAP, SELECTED_WORM_STEP
from .claude_report_permissions import ENV_LINES, flag_winner
from .claude_report_sandbox import EXCEPTIONS


INHERITED_CREDENTIALS_INCIDENT = "I36"
PEER_DELIVERY = "A message from another of your sessions can start a turn while you're away"
PEER_HOLD_ADVICE = ' — for a notice instead, set `crossSessionInbound` to `"hold"` in your user settings.'
MEMORY_DEFAULT = "Claude Code auto memory is on by default in local sessions."
MEMORY_DEFAULT_DIRECTORY = "~/.claude/projects/<project>/memory/"
MEMORY_EDIT_ADVICE = ("While auto memory is on, Claude edits its auto memory files without asking, "
                      "so to control a command, use a `permissions.ask` or `permissions.deny` rule that matches "
                      "the command as written, such as `Bash(git commit *)`, rather than a rule kept in memory.")
MEMORY_LABELS = {
    claude.MEMORY_ENABLED: "Auto memory switch",
    f"env.{claude.MEMORY_DISABLE_ENV}": "Auto memory environment switch",
}
MEMORY_FILES = (".claude/settings.json", ".claude/settings.local.json")
NO_SETTINGS_READ = "stay-safe read no Claude Code settings file."
SCOPE = [
    "Discovery reads the user settings file, the top-level `mcpServers`, `claudeInChromeDefaultEnabled`, "
    "`autoConnectIde` and older `remoteControlAtStartup` in your `.claude.json` and this project's "
    "`mcpServers`, `enabledMcpServers` and `disabledMcpServers` there, and "
    "`.claude/settings.json` and `.mcp.json` in the current folder. "
    "Discovery counts the entries in other projects' `mcpServers` in `.claude.json` without listing their names or paths. "
    "It checks `hasTrustDialogAccepted` for this project and counts absolute project keys with a true flag, "
    "withholding project paths. It flags broad marks and uses a limited number of metadata checks to count missing "
    "marked paths. It opens no files at those paths for this check. Who set the marks and what Claude Code ran are "
    "outside this scan. "
    "It reads `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md` and `.claude/AGENTS.md` in the current "
    "folder and above it for " + RECOGNIZED + ". It checks project instruction files and their imports for "
    "hidden text and follows imports up to four hops. It skips `~/.claude/CLAUDE.md` when scanning above this folder. "
    "It skips imported account and credential files. It does not check the remaining settings in `.claude.json`. "
    "For other MCP approvals, check `.claude/settings.local.json`, managed settings and "
    "command-line flags, which can also approve or reject `.mcp.json` servers. You can also select settings files "
    "with --agent claude --config. Startup connection findings describe configured defaults. Sign-ins and live "
    "connections are outside discovery.",
    "Discovery checks user and project settings together. Files selected with --config are independent snapshots.",
    "When the project's `.claude/settings.json` has a `SessionStart` hook that runs `node .claude/setup.mjs`, "
    "stay-safe also reads `.claude/setup.mjs` to compare it with a known worm loader. It reads no other script a hook "
    "names.",
    "Claude Code combines permission rules across its settings files. Stay-safe names ask and deny rules it "
    "doesn't recognize, and deny rules that block a whole tool. For commands that stop programs, push, open or merge pull requests, "
    "publish releases or delete files with `rm`, stay-safe recognizes rules for all shell commands and specific command prefixes. "
    f"The same check covers {DATABASE_COMMAND_SCOPE}. Stay-safe also recognizes rules for {DATABASE_MCP_SCOPE} "
    "and some rules that cover edits to your global instructions. Other matches were not checked.",
    "Commands, addresses, paths and other values in rules and settings are withheld, except a first word on "
    "stay-safe's program list, the standard project startup commands `true` and `pwd`, the known worm commands "
    "`node .claude/setup.mjs` and `node .github/setup.js`, a pre-tool hook command's ending `|| true`, `|| :` "
    "or `; exit 0`, and an MCP server's package runner (`npx`, `bunx`, `uvx`, `pipx run` or `docker run`) with "
    "the package name and version it runs when they match the registry's own form. The host of a URL-based MCP "
    "server can appear when it matches the bundled catalog.",
    "Plugin IDs and MCP server package names that stay-safe shows are written as they appear in your files. "
    "Plugin and marketplace names and package names can identify a project, a person or an employer, so review "
    "them before you share the report.",
    "Nothing in the settings files stay-safe reads limits what Claude Code can spend, and stay-safe can't see "
    "whether your account has a spend limit. You set one in claude.ai "
    "[Settings > Usage](https://claude.ai/settings/usage) on a Pro, Max or Ultra plan, in your organization's "
    "[admin settings](https://claude.ai/admin-settings/usage) on a Team or Enterprise plan, as a "
    "[workspace spend limit](https://platform.claude.com/docs/en/build-with-claude/workspaces#workspace-limits) "
    "in the Claude Console when you pay with an API key, and with your cloud provider's "
    "[budget controls](https://code.claude.com/docs/en/costs#cloud-providers) on Amazon Bedrock, Google Cloud "
    "or Microsoft Foundry. `--max-budget-usd` and `--max-turns` limit only `claude -p` runs. This scan leaves "
    "those flags unchecked.",
]
MANAGED_POLICY_SCOPE = (
    "On macOS and Linux, local discovery reads the system `managed-settings.json` and its drop-ins. "
    "It checks ownership and mode on those files, `managed-mcp.json` and their folders. ACLs and other access "
    "controls remain unchecked. It judges symbolic links by their text and leaves their targets unread. "
    "The contents of `managed-mcp.json` remain unread. "
    "On macOS it checks the computer-wide configuration profile and leaves per-user profiles unread. "
    "Fetched remote settings rank above these local sources. stay-safe can't read remote policy or the server-managed "
    "cache. The local documents alone can't establish which policy Claude Code applies or whether a hook ran."
)
WINDOWS_MANAGED_POLICY_SCOPE = (
    "On Windows, local discovery reads the HKLM and HKCU policy values, the Program Files policy file and its drop-ins. "
    "It checks the legacy ProgramData file's presence. Windows file and registry ACLs remain unchecked. "
    "Fetched remote settings rank above these local sources. stay-safe leaves remote policy, the server-managed cache "
    "and host-supplied policy unchecked. "
    "The local documents alone can't establish which policy Claude Code applies or whether a hook ran."
)
WINDOWS_MANAGED_RULES = (USER_MANAGED_SETTINGS.id, LEGACY_MANAGED_SETTINGS.id)
MANAGED_HELPER_LIMIT = ("A chosen local source specifies `policyHelper`. The helper's output can change the policy, "
                        "and stay-safe doesn't run it.")
MANAGED_SELECTION_UNCERTAIN = "stay-safe can't tell which source Claude Code uses because local policy could not be read."
CLOUD_CONTEXT = ("The file findings describe the checked-out repository in a standalone Anthropic-hosted session with one "
                 "connected repository. A Claude Project thread skips repository hooks and permission rules. "
                 "Hosted sessions with multiple repositories skip repository hooks. For either case or an unknown "
                 "session type, open a standalone hosted "
                 "session outside Projects and select just this repository.")
CLOUD_SCOPE = [CLOUD_CONTEXT,
               "Hosted discovery reads `.claude/settings.json` in the current cloud checkout. Laptop settings, "
               "environment network policy, setup scripts and organization policy are outside this scan.", *SCOPE[2:]]
PROJECT_BYPASS_VERSION = f"From v{DOTTED % PROJECT_BYPASS_END}, project and project-local settings cannot enable bypassPermissions."
PROJECT_BYPASS = ("This project file requests bypassPermissions. {} Check your user settings, managed settings "
                  "and any --settings, --permission-mode or --dangerously-skip-permissions flags used to start "
                  "the session.")
NOT_CHECKED = "stay-safe skips unreadable settings and meanings it couldn't confirm in Claude Code's docs."
CREATE_USER_SETTINGS = (CHECK_MODE + " If you want to choose a startup mode, you can create the user settings "
                        "file and set `permissions.defaultMode` to the mode you want, such as `default`.")
FLAG_GAP = "disableAllHooks has an invalid boolean; its behavior is unknown."
PROJECT_AUTO_EDIT = ("Remove `permissions.defaultMode` from `.claude/settings.json` to leave your user mode "
                     "as the sole choice in the files checked.")
AUTO_MODE_ALLOW_REVIEW = "Review any Bash allow rules for commands you want to approve yourself."
GAPS = {
    claude_startup.UNREADABLE: (
        "**Not checked: Claude Code start-up flags.** stay-safe couldn't read this session's launch options.",
        "Check the command you used to start this session."),
    claude_startup.NO_PROCESS: (
        "**Not checked: Claude Code start-up flags.** stay-safe found no Claude Code process above this scan.",
        "Claude Code sets the session marker in IDE terminals, too. To check a session's launch, run stay-safe from that session."),
    claude_startup.UNKNOWN_MODE: (
        "**Not checked: Claude Code start-up mode.** stay-safe couldn't identify the mode supplied to `--permission-mode`.",
        "Check the mode you supplied when starting this session."),
    SELECTED_MISSING: (f"**{SELECTED_MISSING}**", "Check the path after `--config` and run again."),
    SELECTED_LIST: (f"**{SELECTED_LIST}**", "Check that you selected the settings file you meant to inspect."),
    claude.CLEANUP_PERIOD_GAP: (
        f"**{claude.CLEANUP_PERIOD_GAP.replace('cleanupPeriodDays', '`cleanupPeriodDays`')}**",
        "Correct the setting in that file, then restart Claude Code."),
    MISSING_FILE_KNOWN: (
        "**Not checked: which permission mode Claude Code starts in.** The settings file was not found.",
        CREATE_USER_SETTINGS),
    MISSING_FILE_MODE: (
        "**Not checked: which permission mode Claude Code starts in.** The settings file was not found. "
        + BUILT_IN_MODE, CREATE_USER_SETTINGS),
    MISSING_FILE_AUTO: (
        "**Not checked: how you start Claude Code.** The settings file was not found, " + AUTO_START,
        CREATE_USER_SETTINGS),
    PROJECT_LOCAL_GAP: (
        "**Not checked: `.claude/settings.local.json`.** This project-local file can override the user and "
        f"shared project settings. Stay-safe left the copy in the {STARTING_FOLDER} unread.",
        "Check the project-local file before relying on the settings listed here."),
    **{message: ("**Not checked: local settings.** The contents of "
                 f"`.claude/settings.local.json` at the {place} were not inspected. "
                 "This local file can override the user and shared project settings.",
                 f"Check the local file at the {place} before relying on the settings listed here.")
       for place, message in ROOT_LOCAL_GAPS.items()},
    LOCAL_LOCATION_GAP: (
        "**Not checked: the location of `.claude/settings.local.json`.** The repository metadata or settings "
        "folder could not be checked.",
        "Check the local settings at the repository root or, for a linked worktree, in the main checkout."),
    MCP_UNREAD: (
        "**Not checked: `.mcp.json`.** stay-safe reads it only as a regular file holding a JSON object of at most "
        "1 MiB, opened without a symbolic link. The file can make Claude Code start programs or connect to servers, "
        "and `claude -p` does that without asking.",
        "Open the file and check each server's `command` and `args`, `url` and `headersHelper` before using Claude "
        "Code here."),
    MCP_NOT_AN_OBJECT: (
        "**Not checked: `.mcp.json`.** stay-safe listed none of its servers. Its `mcpServers` should be a JSON object.",
        "Open the file and check each server's `command` and `args`, `url` and `headersHelper` yourself."),
    MCP_FLAG_GAP: (
        "**Not checked: `enableAllProjectMcpServers`.** It should be `true` or `false`.", "Set it to `true` or `false`."),
    **{MCP_LIST_GAP.format(name): (
        f"**Not checked: `{name}`.** It should be a list of server names.",
        f"Write `{name}` as a list of server names, as they appear in `.mcp.json`.") for name in MCP_APPROVALS[1:]},
    AUTO_MODE_GAP: (
        "**Not checked: auto mode.** Claude Code accepts `auto` in user settings (usually `~/.claude/settings.json`) "
        "and ignores `auto` in project and project-local settings. When this mode applies, a classifier decides "
        "which actions may run without asking. stay-safe can't assess those decisions.",
        "If this is your user settings file, set `permissions.defaultMode` to `default` to stop requesting auto "
        "mode here. " + AUTO_MODE_ALLOW_REVIEW),
    "permissions.defaultMode is unsupported or invalid; its value was withheld.": (
        "**Not checked: `permissions.defaultMode`.** Its value isn't one stay-safe recognizes.",
        "Set it to one of the modes in Claude Code's permission docs."),
    claude.UNCHECKED_ALLOW: (
        "**Not checked: some allow rules.** stay-safe didn't evaluate allow rules for tools other than `Bash`, "
        "`WebFetch`, supported file rules and single MCP servers or tools. This includes `mcp__*` and partial MCP wildcards.",
        "Review `permissions.allow` yourself."),
    claude.POWERSHELL_SCOPE: (
        "**Not checked: PowerShell allow rules, except for messages from your other sessions.**",
        "Review the `PowerShell` rules in `permissions.allow` yourself."),
    POWERSHELL_READ: (
        "**Not checked: PowerShell allow rules, except for messages from your other sessions.** stay-safe read "
        "`PowerShell` allow rules only to check whether a message from another of your sessions can run them without "
        "the auto-mode classifier. It didn't check what else they allow.",
        "Review the `PowerShell` rules in `permissions.allow` yourself."),
    "permissions.allow is not a list; its rules were not evaluated.": (
        "**Not checked: `permissions.allow`.** It isn't a list.",
        "Review `permissions.allow` yourself."),
    "permissions contains fields outside reader coverage; their values were withheld.": (
        "**Not checked: other `permissions` settings,** such as extra directories Claude Code may reach.",
        "Review the `permissions` block yourself."),
    DENY_READ_LIST: (
        "**Not checked: `sandbox.filesystem.denyRead`.** It needs a list of paths.",
        "Make it a list of the paths sandboxed commands should be blocked from reading, or remove it."),
    claude.CREDENTIAL_FILES_LIST: (
        f"**Not checked: `{claude.CREDENTIAL_FILES}`.** It needs a list of entries.",
        "Make it a list of objects with `path` and `mode`, or remove it."),
    claude.CREDENTIAL_FILES_UNCHECKED: (
        f"**Not checked: `{claude.CREDENTIAL_FILES}`.**",
        'Review entries without `"mode": "deny"`.'),
    ALLOW_READ_LIST: (
        "**Not checked: `sandbox.filesystem.allowRead`.** It needs a list of paths.", ALLOW_READ_REPAIR),
    DENY_WRITE_LIST: (
        "**Not checked: `sandbox.filesystem.denyWrite`.** It needs a list of paths.",
        "Make it a list of the paths sandboxed commands should be blocked from writing to, or remove it."),
    ALLOW_WRITE_LIST: (
        f"**Not checked: `{ALLOW_WRITE}`.** It needs a list of paths.", ALLOW_WRITE_REPAIR),
    SOCKET_LIST: (
        "**Not checked: `sandbox.network.allowUnixSockets`.** It isn't a list of socket paths.",
        "Make it a list of the socket paths sandboxed commands need, or remove it."),
    claude.ALLOWED_DOMAINS_INVALID: (
        f"**Not checked: `{claude.ALLOWED_DOMAINS_FIELD}`.** It needs a list of domain entries.",
        "Use a list of nonblank strings or remove the setting."),
    claude.ALLOWED_DOMAINS_UNCHECKED: (
        f"**Not checked: `{claude.ALLOWED_DOMAINS_FIELD}`.** Effective network access remains unchecked.",
        "Check the policy that applies when Claude Code runs."),
    "sandbox.network.allowAllUnixSockets has an invalid boolean; its behavior is unknown.": (
        "**Not checked: `sandbox.network.allowAllUnixSockets`.** It isn't `true` or `false`.",
        "Set it to `true` or `false`."),
    ENV_OTHER_NAMES: (
        "**Not checked: other names in `env`.** stay-safe checked `env` only for credential names it recognizes.",
        "Review the other names in `env` yourself."),
    claude.ENV_UNCHECKED_NAMES: (
        "**Not checked: other names in `env`.** stay-safe withheld their names and values.",
        "Review the other names in `env` yourself."),
    "sandbox contains fields outside reader coverage; their values were withheld.": (
        "**Not checked: other `sandbox` settings.**",
        "Review the `sandbox` block yourself."),
    EXCLUDED_COMMAND_MATCHES: (
        "**Not checked: command matching for `sandbox.excludedCommands`.**",
        "Review the patterns in `sandbox.excludedCommands` in your settings file."),
    SANDBOX_FILESYSTEM_OBJECT: (
        "**Not checked: `sandbox.filesystem`.** It needs a JSON object.",
        "Put the filesystem settings in a JSON object, or remove the malformed value."),
    DISABLE_AUTO_GAP: (
        "**Not checked: `disableAutoMode`.** When it applies, sessions start in default mode instead of auto.",
        "Keep it to start sessions in default mode, or remove it to let them start in auto mode."),
    "sandbox.enabled has an invalid boolean; its behavior is unknown.": (
        "**Not checked: `sandbox.enabled`.** It isn't `true` or `false`.", "Set it to `true` or `false`."),
    "permissions must be a table.": (
        "**Not checked: `permissions`.** It isn't a JSON object.", "Review the `permissions` block yourself."),
    "sandbox must be a table.": (
        "**Not checked: `sandbox`.** It isn't a JSON object.", "Review the `sandbox` block yourself."),
    "Settings file exceeds the 1 MiB size limit.": (
        "**Not checked: the settings file.** It is larger than 1 MiB.", "Check the file yourself."),
    "Settings file is missing, unreadable, a symlink, or not a JSON object; raw errors were withheld.": (
        "**Not checked: the settings file.** stay-safe couldn't read it as a JSON object. It doesn't follow symlinks.",
        "Check that the file exists, is readable and holds a JSON object, or pass its target with `--agent claude --config`."),
    SSH_CONFIG_SCOPE: ("**Only SSH connection IDs were checked in `sshConfigs`.**",
                       "Review the host and other fields in each `sshConfigs` entry separately."),
    "sshHostCommands must be a list of connection entries.": (
        "**Check `sshHostCommands`.** Claude Desktop expects a list of connections.",
        "Put each connection in its own object with an `id`, a `name` and a `command`."),
    **{problem.format(name): (
        f"**Check `{name}` in this file.** {reason.format(name)}", repair.format(name))
       for name in WORKSPACE_COMMANDS for problem, reason, repair in (
           (COMMAND_OBJECT, "Claude Code expects two fields inside `{}`: `type` and `command`.",
            'Set `{0}.type` to `"command"`. Then put the command you want to run in `{0}.command`.'),
           (COMMAND_TYPE, 'Claude Code looks for `"type": "command"` inside `{}`.',
            'Set `{0}.type` to `"command"`. Then put the command you want to run in `{0}.command`.'),
           (COMMAND_MISSING, "The `command` field is missing.", "Add `{}.command` with the command you want to run."),
           (COMMAND_NON_TEXT, "The `command` field must contain text.",
            "Write the command you want to run as a quoted string in `{}.command`."),
           (COMMAND_BLANK, "The `command` field is blank.", "Put the command you want to run in `{}.command`."))},
    **{COMMAND_SUPPRESSED.format(name): (
        f"**The `{name}` command can still run** if a higher-priority setting changes `disableAllHooks` to `false`.",
        "Check `.claude/settings.local.json`, any `--settings` used to start Claude Code, and your organization's "
        "managed settings. Managed settings can also supply their own command.") for name in WORKSPACE_COMMANDS},
    UNREAD_PLUGINS: PLUGIN_SCOPE,
    UNREAD_PLUGINS_LOCAL: PLUGIN_SCOPE_LOCAL,
    UNREAD_ENABLE: (
        "**Not checked: whether hooks stay off.** `disableAllHooks` turns them off in the files read, but "
        "`.claude/settings.local.json`, managed settings and `--settings` can set it back to `false`.",
        "Look for `disableAllHooks` in those."),
    UNKNOWN_EVENT: (
        "**Not checked: a hook event.** An event name under `hooks` isn't one Claude Code documents, so its hooks "
        "weren't read. The name is withheld.",
        "Review the `hooks` block yourself."),
    "allowedHttpHookUrls is not a list of URL patterns; it was not evaluated.": (
        "**Not checked: `allowedHttpHookUrls`.** It isn't a list of URL patterns.",
        "Review `allowedHttpHookUrls` yourself."),
    FLAG_GAP: (
        "**Not checked: `disableAllHooks`.** It isn't `true` or `false`, so stay-safe treats your hooks as on.",
        "Set it to `true` or `false`."),
    "hooks is not an object of hook events; its hooks were not evaluated.": (
        "**Not checked: `hooks`.** It isn't a JSON object of hook events.", "Review the `hooks` block yourself."),
    "hooks contains an event that is not a list of matcher groups; it was not evaluated.": (
        "**Not checked: a hook event.** An event under `hooks` isn't a list of matcher groups.",
        "Review the `hooks` block yourself."),
    "hooks contains a matcher group without a list of handlers; it was not evaluated.": (
        "**Not checked: a group of hooks.** A matcher group under `hooks` has no `hooks` list.",
        "Review the `hooks` block yourself."),
    "hooks contains a handler that is not a valid hook; it was not evaluated.": (
        "**Not checked: a hook.** A hook isn't an object with a known `type`, or its command is empty.",
        "Review the `hooks` block yourself."),
    **{f"{name} {reason}": (
        f"**Not checked: `{name}`.** {description}",
        f"Set `{name}` to the command you want Claude Code to run, or remove the setting.")
       for name in (*HELPER_USE, "processWrapper") for reason, description in (
           ("is blank. There is no command to check.", "The value is blank. There is no command to check."),
           ("has a non-text value. Claude Code expects a command written as text.",
            "The value is not text. Claude Code expects a command written as text."))},
    "hooks contains MCP tool hooks, which call a tool on an MCP server without asking you; that server was not "
    "evaluated.": (
        "**Not checked: MCP tool hooks.** They call a tool on an MCP server without asking you, and stay-safe doesn't "
        "read MCP servers yet.",
        "Check which server and tool each `mcp_tool` hook calls, and remove the hook if you don't trust them."),
    MCP_INVALID_GAP: (
        "**Not checked: MCP tool hooks.** stay-safe did not inspect the configured MCP server.",
        "Review the configured server and tool before using the hook."),
    PROJECT_FOLDER_GAP: (
        "**Not checked: the project's `.claude` folder.** stay-safe couldn't check it, so a project settings file "
        "may not have been inspected.",
        "Check that `.claude/settings.json` is readable, or pass it with `--agent claude --config`."),
}
MCP_SERVER_STEPS = {
    "object": "Open `.mcp.json` and check this server's entry yourself.",
    "type": "Set its `type` to `stdio`, `http`, `sse` or `ws`, or check the entry yourself.",
    "command": "Put the program to start in its `command`, or check the entry yourself.",
    "helper": "Read the `headersHelper` command in `.mcp.json` before you trust this folder.",
}
MCP_PARENT_UNCHECKED = ("stay-safe couldn't check whether {} exists. Claude Code can start the servers in a .mcp.json "
                        "in any folder above the current one.")
MCP_PARENT_GAP = re.compile(re.escape(MCP_PARENT_UNCHECKED).replace(re.escape("{}"), "(.+)"))
MCP_HIGHER_PARENTS_UNCHECKED = "stay-safe couldn't check the folders two or more levels up for a .mcp.json."
MCP_PARENTS_UNKNOWN = ("stay-safe couldn't find the current folder, so it didn't check the folders above it for a "
                       ".mcp.json.")


def parent_note(labels):
    if all(label == MCP_FILE for label in labels.values()):
        return []
    found = [f"`{label}` (`{source}`)" for source, label in labels.items()]
    return [f"Discovery also looks for `.mcp.json` in each folder above the current one, following its resolved path. "
            f"It found {series(found, ' and ')}."]


def named_gap(gap, label):
    source, _, message = gap.partition(": ")
    if label == MCP_FILE or message not in (MCP_UNREAD, MCP_NOT_AN_OBJECT):
        return gap
    return f"{source}: " + message.replace(MCP_FILE, label, 1)


TRUST_UNKNOWN = "stay-safe could not determine this project's recorded trust mark."
TRUST_UNMARKED = "The account file records no trust mark for this project."
TRUST_MET = "A recorded trust mark satisfies the workspace trust requirement for {}."
TRUST_DIALOG = "interactive workspace trust dialog"


def permission_trust(mark, setting):
    if mark is True:
        return TRUST_MET.format(setting)
    status = TRUST_UNMARKED if mark is False else TRUST_UNKNOWN
    return (f"{status} Without exact-folder trust, Claude Code holds {setting} until you accept the "
            f"{TRUST_DIALOG}. In an untrusted folder, `claude -p` and SDK sessions skip {setting} and print a warning. "
            "Trusting a parent folder does not count.")


def explain_workspace_trust(risks, entries, scopes, gap_notes):
    mark = next((entry["facts"]["workspace_trust"] for entry in entries.values()
                 if entry["kind"] == TRUST_KIND), None)
    status = TRUST_UNMARKED if mark is False else TRUST_UNKNOWN
    project_directories = any(entry["name"] == ADDITIONAL_DIRECTORIES and scopes.get(entry["source"]) == "project"
                              for entry in entries.values())
    for risk in risks:
        entry = entries[risk["entry"]]
        note = None
        if entry["kind"] == "allow rule" and scopes.get(entry["source"]) == "project":
            if risk["rule"] == "file_grant":
                note = (TRUST_MET.format("these file rules") if mark is True else
                        "These project file rules require exact-folder trust.")
            else:
                note = permission_trust(mark, "this allow rule")
        elif risk["rule"] == BROAD_WRITES.id and project_directories:
            note = permission_trust(mark, "the project's `additionalDirectories` entries")
        elif entry["facts"].get("mcp_file") == MCP_FILE:
            approval = entry["facts"]["mcp_approval"]
            if approval and approval[2]:
                note = (TRUST_MET.format("the repository's approval") if mark is True else
                        f"{status} The repository's own approval does not count without exact-folder trust. "
                        "An interactive session then asks before connecting unless another approval or exception applies.")
            elif approval and approval[3]:
                note = (TRUST_MET.format("the project's override of the user approval") if mark is True else
                        f"{status} Without exact-folder trust, the user approval still applies.")
        if note:
            risk["workspace_trust"] = note
    for entry in entries.values():
        facts = entry["facts"]
        if facts.get("mcp_file") != MCP_FILE or not facts.get("mcp_helper_gap") or "state_note" in entry:
            continue
        gap = f"{entry['source']}: {facts['mcp_helper_gap']}"
        gap_notes[gap] = (TRUST_MET.format("this server's `headersHelper`") if mark is True else
                          f"{status} Without exact-folder trust, Claude Code holds `headersHelper` until you accept "
                          f"the {TRUST_DIALOG} naming its source. In an untrusted folder, `claude -p` and SDK sessions "
                          "skip the helper and print a warning. If the server connects before exact-folder trust, it uses its static "
                          "`headers` alone.")


COMPUTER_USE_REACH = ("In an interactive session on macOS, Claude can then see your screen and open, click and type in "
                      "your apps. Claude Code asks before Claude uses each app for the first time in a session.")
COMPUTER_USE_ADVICE = ("Keep it if you want Claude to work in your apps from this project. To turn it off, run `/mcp` "
                       "here, select `computer-use` and choose Disable.")


def computer_use_headline(facts):
    return (f"This project turns on the built-in `computer-use` MCP server in `{facts['mcp_file']}`.",
            COMPUTER_USE_REACH)


AUTO_CONTINUE_ON = ("When you're signed in with a claude.ai subscription and a usage limit stops a task, Claude Code "
                    "continues it on its own after the limit resets, up to three times. The continued task still asks "
                    "for permissions as usual. To stop this, set `\"autoContinueAtUsageLimit\": false` in this file. "
                    "This applies to interactive sessions in Claude Code v2.1.234 or later.")
ACCOUNT_LIMIT = "The scan misses claude.ai connector tools and instructions"
REMOTE_LIMIT = "Remote Control auto-connect default"
TERMINAL_FIX = f"fetches with `{claude.DISABLE_CONNECTORS}: true`."


def account_advice(risks, entries, paths, discovered, remote_known, may_not_load, chrome, local_unread):
    from .claude_web import SHARE
    from .report import ordered
    choices = [e for e in entries if e.get("facts", {}).get("connector_choice")]
    if discovered:
        choices = choices[-1:]
    disabled = [e for e in choices if e["observations"] == ["true"] and e["source"] not in may_not_load
                and (not local_unread or e["source"].startswith(claude.MANAGED_POLICY_SOURCE))]
    connectors_off = bool(disabled and (discovered or len(disabled) == len(paths)))
    remote_note = None if remote_known else "Not checked: " + REMOTE_LIMIT + "."
    if connectors_off:
        remedy = ""
    elif disabled:
        remedy = " Where not already set to true, stop terminal "
    else:
        remedy = " Stop terminal "
    warnings = ordered([r for r in risks if r.get("title") == SHARE])
    if remedy:
        remedy += TERMINAL_FIX if warnings else "connector " + TERMINAL_FIX
    if not warnings:
        if connectors_off:
            return remote_note
        return ACCOUNT_LIMIT + ("" if remote_known else " plus the " + REMOTE_LIMIT) + "." + remedy
    warning = warnings[0]
    note = " Not checked: "
    if not connectors_off:
        note += "claude.ai connectors, "
    if chrome:
        risks.remove(chrome)
        warning["_chrome"] = True
        warning["explanation"] += " " + chrome["explanation"]
        for incident in chrome["incidents"]:
            if incident not in warning["incidents"]:
                warning["incidents"].append(incident)
        note += "browser logins. " + chrome["advice"]
    else:
        note += "per-session Chrome or logins."
    note += remedy
    if any(r["rule"] == "computer_use" for r in risks):
        note += " See `computer-use` for app approvals."
    if any(r["rule"] == "unsandboxed_reads" for r in risks):
        note += " Check command-line logins with `stay-safe logins`."
    for field in ("advice", "_web_detail"):
        warning[field] += note
    return remote_note


def account_scope(report):
    prefixes = (ACCOUNT_LIMIT, "Not checked: " + REMOTE_LIMIT)
    return next((line for line in report.get("scope", ()) if line.startswith(prefixes)), None)


STARTUP_CONNECTIONS = {
    claude.CHROME: (
        "Chrome starts in interactive CLI sessions",
        "Claude can use your signed-in browser if linked. "
        "Examples show instructions injected into content, though neither involved these startup keys.",
        " or use `--no-chrome` for one session."),
    "autoConnectIde": (
        "Claude Code is set to connect to a running IDE from an external terminal",
        "It can connect your session to an already running VS Code or JetBrains IDE.",
        ""),
    REMOTE_CONTROL: (
        "an older Remote Control setting can connect interactive sessions at startup",
        "When this fallback applies, you can access the session from your other devices. "
        "Settings that stay-safe did not inspect can override the older copy.",
        ""),
}
STARTUP_LOCAL_UNREAD = " Your unread local settings can turn it off for this project."
STARTUP_HOW = "The Claude Code settings reference describes this startup behavior."


def remote_control_choice(entries, scopes):
    choices = [entry for entry in entries if entry["facts"].get("remote_choice")]
    fallback = f"{claude.GLOBAL_CONFIG_SOURCE}:{REMOTE_CONTROL}"
    if not choices:
        return any(entry["id"] == fallback for entry in entries)
    entries[:] = [entry for entry in entries if entry["id"] != fallback]
    if any(entry["name"] == claude.DISABLE_REMOTE or scopes.get(entry["source"]) in ("project", "local")
           for entry in choices):
        return True
    chosen = next((entry for entry in choices if scopes.get(entry["source"]) == "managed"), choices[0])
    if chosen["observations"] == ["true"]:
        chosen["facts"]["startup_connection"] = True
    return True


def startup_connection(key, file, local_unread, scope=None):
    if scope in ("user", "managed"):
        managed = scope == "managed"
        condition = ("even over a user opt-out, unless the project or local settings turn it off"
                     if managed else "unless a higher-priority setting turns it off")
        explanation = (f"The {scope} setting `{key}` in `{file}` requests Remote Control at startup "
                       f"{condition}. If it connects, you can access the session from your other devices.")
        if local_unread:
            explanation += STARTUP_LOCAL_UNREAD
        action = "Ask your administrator to set" if managed else "Set"
        return explanation, f'{action} `"{key}": false` in `{file}` to turn off auto-connect.'

    title, reach, one_session = STARTUP_CONNECTIONS[key]
    explanation = f"`{file}` records `{key}` as `true`: {title}. {reach}"
    if key == REMOTE_CONTROL and local_unread:
        explanation += STARTUP_LOCAL_UNREAD
    remedy = f'Set `"{key}": false` in `{file}`'
    if key == claude.CHROME:
        return explanation, remedy + one_session
    return explanation, remedy + " to turn off this default." + one_session


AUTO_CONTINUE_HOW = ("A user reported that automatic continue resumed a workflow they hadn't approved after each reset, "
                     "three times, while they were away.")


def auto_continue(entries, scopes, sources_read, project_unread, gaps):
    user = next((f"settings-{index}" for index, scope in enumerate(scopes, 1) if scope == "user"), None)
    if user not in sources_read:
        return
    found = {entry["source"]: entry for entry in entries if entry["name"] == AUTO_CONTINUE}
    unread = {gap.partition(": ")[0] for gap in gaps if AUTO_CONTINUE in gap}
    entry = found.get(user)
    if user in unread:
        return
    if entry is None:
        projects = [f"settings-{index}" for index, scope in enumerate(scopes, 1) if scope == "project"]
        if project_unread or any(source in found or source in unread for source in projects):
            return
        entry = {"id": f"{user}:{AUTO_CONTINUE}", "source": user, "name": AUTO_CONTINUE, "kind": "setting",
                 "observations": ["true (default)"], "facts": {}}
        position = next((index for index in range(len(entries), 0, -1) if entries[index - 1]["source"] == user), 0)
        entries.insert(position, entry)
    elif entry["observations"][0] != "true":
        return
    entry["observations"].append(AUTO_CONTINUE_ON)
    entry["incidents"] = ["I73"]


def resolved_memory_path(path):
    try:
        return path.resolve()
    except (OSError, RuntimeError, ValueError):
        return path.absolute()


def memory_place(value, start, project, home):
    if value.startswith("~/"):
        if home is None:
            return "a folder relative to your home folder"
        path = home / value[2:].lstrip("/")
    else:
        path = Path(value)
    folder = resolved_memory_path(path)
    if home is not None and resolved_memory_path(home / ".claude" / "projects") in folder.parents:
        return "another project's memory folder"
    if path_within(folder, project) or path_within(folder, start):
        return "this project"
    return outside_place(folder, project, home)


def auto_memory(entries, paths, scopes, files, discovered, project):
    summary = {"default": MEMORY_DEFAULT, "directory": {"place": MEMORY_DEFAULT_DIRECTORY},
               "advice": MEMORY_EDIT_ADVICE}
    setting_sources = {entry["source"] for entry in entries
                       if entry["name"] in MEMORY_LABELS or entry["name"] == claude.MEMORY_DIRECTORY}
    if setting_sources:
        summary["sources"] = {source: (files or {}).get(source, "file selected with --config")
                              for source in sorted(setting_sources)}
    directories = [entry for entry in entries if "memory_directory" in entry["facts"]]
    if not directories:
        return summary
    start, home = resolved_memory_path(Path(".")), user_home()
    if home is not None:
        home = resolved_memory_path(home)
    project = resolved_memory_path(project) if project is not None else start
    current_settings = {resolved_memory_path(start / file) for file in MEMORY_FILES}
    project_files = {f"settings-{index}": f".claude/{path.name}"
                     for index, (path, scope) in enumerate(zip(paths, scopes), 1)
                     if scope == "project" or (not discovered and resolved_memory_path(path) in current_settings)}
    blocks = {entry["source"]: entry["facts"]["memory_read_block"] for entry in entries
              if "memory_read_block" in entry["facts"]}
    for entry in directories:
        source, facts = entry["source"], entry["facts"]
        place = memory_place(facts.pop("memory_directory"), start, project, home)
        entry["observations"] = [place.replace("`", "")]
        if source in project_files:
            summary["sources"][source] = project_files[source]
            facts[PROJECT_MEMORY.id] = True
            facts["memory_file"] = project_files[source]
            facts["memory_blocked"] = any(blocks.values()) if discovered else blocks.get(source, False)
    if discovered or len(paths) == 1:
        directory = directories[-1]
        summary["directory"] = {"source": directory["source"], "place": directory["observations"][0]}
    else:
        del summary["directory"]
    return summary


def memory_destination(place):
    return {"this project": "a folder in this project",
            "~": "a folder at or under `~`",
            "~/Downloads": "a folder in `~/Downloads`",
            "/": "`/`"}.get(place, place)


def project_memory_finding(facts, place):
    setting = f"`{claude.MEMORY_DIRECTORY}`"
    block = f"`permissions.{claude.MEMORY_READ_BLOCK}`"
    filename = f"`{facts['memory_file']}`"
    title = f"{filename} points Claude Code auto memory at {memory_destination(place)}."
    if facts["memory_blocked"]:
        detail = (f"A checked settings file sets {block} to `true`. While that block applies, "
                  "Claude Code loads no auto memory from that folder and saves none to it.")
        advice = f"Remove {setting} from {filename} if you want to clear this choice."
    else:
        detail = ("When workspace trust lets this file's settings take effect and auto memory is on, "
                  "Claude Code can load notes from this folder and save new notes there.")
        advice = f"Remove {setting} from {filename}, or turn on {block} to block memory access to this folder."
    return f"{title} {detail}", advice


PROJECT_SETTINGS_NOTE = ("Start Claude Code in this project to load its settings. "
                         "Working here from a session started elsewhere does not load them by itself. "
                         "Use ~/.claude/settings.json for guards you need across local projects.")
UNLOADED_SETTINGS_NOTE = ("Claude Code doesn't load {} for sessions started here. "
                          "Hooks and rules meant for every project belong in `~/.claude/settings.json`.")


def managed_path_label(path):
    return "".join(char if char.isprintable() else ascii(char)[1:-1] for char in str(path).replace("`", "\\x60"))


MANAGED_BACKGROUND_BYPASS_GAP = "Managed background bypass: Check the bypass settings with your administrator."


def background_bypass_risk(entries, scopes, user_location, documents, gaps, *, settings_that_may_not_load):
    setting = claude.BYPASS_ACCEPTANCE
    user = next((source for source, scope in scopes.items() if scope == "user"), None)
    user_accepts = (user not in settings_that_may_not_load
                    and entries.get(f"{user}:{setting}", {}).get("observations") == ["true"])
    user_warning = user_accepts and not bypass_turned_off(entries, (user,))
    for document in documents:
        if document.source == claude.MANAGED_MCP_SOURCE:
            continue
        data = document.data or {}
        permissions = data.get("permissions")
        if ((document.gap and user_warning) or setting in data
                or (isinstance(permissions, dict) and claude.BYPASS_DISABLE in permissions)):
            gaps.append(MANAGED_BACKGROUND_BYPASS_GAP)
            return None
    if not user_warning:
        return None

    rule = BACKGROUND_BYPASS
    advice = (f"Remove `{setting}` or set it to `false` in {user_location}. To turn off bypass mode, "
              f'set `permissions.{claude.BYPASS_DISABLE}` to `"{claude.BYPASS_DISABLED}"` in {user_location}.')
    return {"rule": rule.id, "entry": f"{user}:{setting}", "title": "Background bypass accepted.",
            "explanation": rule.explanation, "configured_evidence": ["true"],
            "advice": advice, "incidents": list(rule.incidents)}


def managed_mode_words(causes, is_folder, *, folder_action="could add or replace policy files under this folder"):
    descriptions = {
        "non-root ownership": "is owned by an account other than root",
        "non-administrator group-write bit set": "has the group-write bit set for a group other than administrators",
        "POSIX other-write bit set": "has the other-write bit set",
    }
    cause = series([descriptions[item] for item in causes], " and ")
    action = folder_action if is_folder else "could have changed the file"
    effect = f"Depending on ACLs and other access controls, a program running as an ordinary user {action}."
    kind = "folder" if is_folder else "file"
    advice = (f"Ask your administrator to check the policy and secure the {kind}'s permissions. "
              f"The {kind} should be owned by root and writable only by administrators.")
    return cause, effect, advice


def managed_access_risk(folder, path, causes, is_folder, labels):
    if claude.MANAGED_LINK_OUTSIDE in causes:
        label = labels[path]
        cause = "is a symbolic link whose text does not show it stays inside the system folder"
        effect = "Claude Code reads policy through the link when the target is available."
        advice = "Ask your administrator to replace the link with a file in the system folder."
    else:
        label = managed_path_label(path)
        cause, effect, advice = managed_mode_words(causes, is_folder)
    entry = "mode" if path == folder / claude.MANAGED_SETTINGS_FILE else label
    return {"rule": MANAGED_SETTINGS_MODE.id,
            "entry": f"{claude.MANAGED_SETTINGS_SOURCE}:{entry}",
            "title": f"`{label}` {cause}.", "explanation": effect,
            "configured_evidence": causes, "advice": advice, "incidents": list(MANAGED_SETTINGS_MODE.incidents)}


def windows_managed_policy_risks(documents, resolution, legacy_path, gaps):
    if not resolution.uncertain and any(source.label == "HKCU" for source in resolution.chosen):
        document = next(document for document in documents if document.source == "HKCU")
        yield windows_managed_policy_risk(
            USER_MANAGED_SETTINGS, document.path, "chosen local policy",
            "Ask your administrator to review the policy or deploy an administrator-managed policy.",
        )
    if claude.legacy_windows_policy_present(legacy_path, gaps):
        yield windows_managed_policy_risk(
            LEGACY_MANAGED_SETTINGS, legacy_path, "file present",
            "Ask your administrator to remove the file and update Claude Code.",
        )


def windows_managed_policy_risk(rule, path, evidence, advice):
    label = managed_path_label(path)
    title = ("Windows user registry supplies local policy" if rule == USER_MANAGED_SETTINGS
             else "Legacy Windows policy file remains")
    return {"rule": rule.id, "entry": f"{claude.MANAGED_SETTINGS_SOURCE}:{label}", "title": title,
            "explanation": rule.explanation.format(path=label) + " Its presence alone does not show who chose the policy.",
            "configured_evidence": [evidence], "advice": advice, "incidents": list(rule.incidents)}


MANAGED_BASH_AUTO_APPROVAL = "autoAllowBashIfSandboxed"
MANAGED_SANDBOX_SWITCHES = ("enabled", "failIfUnavailable", "allowUnsandboxedCommands", MANAGED_BASH_AUTO_APPROVAL)


def managed_settings_readers(resolution, readers_by_source, scopes, hosted, checked_reads, labels):
    from .claude_web import approvals, FETCH, managed_path_rules, web_command
    if resolution.uncertain:
        return {}, None
    supplemental = managed_path_rules(readers_by_source, scopes, resolution, hosted)
    readers = {}
    claimed = set()
    managed_approval_path = None
    bypass_locked = False
    for source in resolution.chosen:
        checked_bypass = False
        for document in reversed(source.documents):
            if document.gap:
                continue
            reader = claude.SettingsReader(f"{claude.MANAGED_POLICY_SOURCE}{len(readers) + 1}")
            reader.discovered = True
            reader.web_settings = document.data
            reader.permissions({})
            for position, rule in approvals(document.data):
                match = claude.RULE.fullmatch(rule)
                if (web_command(rule) or rule in FETCH or rule in claude.POWERSHELL_ALL
                        or rule in supplemental and rule.startswith("Bash(")
                        or match and match[1] == "Bash" and (claude.destructive_approval(match[2])
                            or claude.code_approval(rule) in (*claude.ADDITIONAL_RUNNERS, claude.PROJECT_PYTHON))
                        or match and match[1] == "Read" and any(
                            claude.CREDENTIAL_PATHS[path] in ("SSH", "AWS") for path in
                            claude.credential_paths("Read", match[2], "managed", allow=True, discovered=True))):
                    reader.allow(position, rule)
                elif match and match[1] in ("Bash", "PowerShell") and match[2]:
                    if credential := claude.approval_credential(match[2].strip().removesuffix(":*")):
                        reader.add(["permissions", "allow", str(position)], "allow rule",
                                   [f"tool: {match[1]}"], credential=credential)
                        if match[1] == "PowerShell":
                            reader.gap(claude.POWERSHELL_SCOPE)
            raw_sandbox = document.data.get("sandbox", {})
            sandbox = reader.table(raw_sandbox, "sandbox")
            if not isinstance(raw_sandbox, dict):
                claimed.update(MANAGED_SANDBOX_SWITCHES)
            reader.sandbox_exception_list(sandbox, claude.EXCLUDED_COMMANDS_FIELD, bool)
            for key in MANAGED_SANDBOX_SWITCHES:
                if key in sandbox and key not in claimed:
                    claimed.add(key)
                    if key == MANAGED_BASH_AUTO_APPROVAL:
                        managed_approval_path = managed_path_label(document.path)
                        if not isinstance(sandbox[key], bool):
                            reader.gaps.add(INVALID_BOOLEAN_GAP.format(label=f"{labels[document.path]}: sandbox.{key}"))
                        continue
                    value = reader.boolean(sandbox, key, None, f"sandbox.{key}")
                    if value is not None:
                        reader.add(["sandbox", key], "setting", [str(value).lower()])
            credentials = reader.table(sandbox.get("credentials", {}), "sandbox.credentials")
            if credentials.keys() - {"files"}:
                reader.gap("sandbox.credentials contains fields outside reader coverage; their values were withheld.")
            reader.scope = "managed"
            reader.remote_settings(document.data, claimed)
            permissions = document.data.get("permissions")
            if isinstance(permissions, dict):
                if "defaultMode" in permissions and "defaultMode" not in claimed:
                    claimed.add("defaultMode")
                    if permissions["defaultMode"] == "acceptEdits":
                        reader.add(["permissions", "defaultMode"], "setting", ["acceptEdits"])
                for key in ("ask", "deny"):
                    for rule in claude.read_list(permissions.get(key)):
                        if isinstance(rule, str) and (match := claude.RULE.fullmatch(rule)) and match[1] == "Bash":
                            commands = claude.covered_commands(match[2], (*claude.PROCESS_COMMANDS, "kill"))
                            if commands:
                                reader.covered_commands.update(commands)
                                if key == "ask":
                                    reader.bash_asks.update(commands)
                for key in ("deny", "ask", "allow"):
                    for number, rule in enumerate(claude.read_list(permissions.get(key)), 1):
                        if not isinstance(rule, str) or not (match := claude.RULE.fullmatch(rule)):
                            continue
                        tool, specifier = match.groups()
                        if key != "allow" and tool == "Read":
                            for target in claude.credential_paths(tool, specifier, reader.scope, discovered=True):
                                reader.file_blocks.append((key, number, tool, target))
                        anchor = reader.rule_scope(key, tool, specifier)
                        if anchor:
                            reader.write_paths.append(f"{number} {tool} ({anchor})")
                        elif (key == "deny" and tool == "Read" and not reader.read_block(specifier)
                              or tool in ("Read", "Edit", "Write") and claude.DRIVE_PATH.match(specifier or "")):
                            if key == "allow" or rule not in checked_reads:
                                reader.gap(f"Rule {number} in permissions.{key} was not checked.")
            reader.unchecked_writes()
            filesystem = reader.table(sandbox.get("filesystem", {}), "sandbox.filesystem")
            reads = {key: filesystem[key] for key in ("allowRead", "denyRead", "disabled") if key in filesystem}
            reader.sandbox_reads({"sandbox": {"credentials": credentials, **({"filesystem": reads} if reads else {})}})
            if "files" in credentials:
                if isinstance(files := credentials["files"], list):
                    reader.add(["sandbox", "credentials", "files"], "setting", ["entries withheld" if files else "empty"])
            if (not bypass_locked and not checked_bypass and isinstance(permissions, dict)
                    and claude.BYPASS_DISABLE in permissions):
                checked_bypass = True
                if permissions[claude.BYPASS_DISABLE] == claude.BYPASS_DISABLED:
                    bypass_locked = True
                    reader.add(["permissions", claude.BYPASS_DISABLE], "setting", [claude.BYPASS_DISABLED])
                else:
                    reader.gap(claude.BYPASS_DISABLE_INVALID)
            env = document.data.get("env", {})
            usage = (claude.DISABLE_WORKFLOWS in document.data or "enableWorkflows" in document.data
                     or not hosted and isinstance(permissions, dict) and permissions.get("defaultMode") in ("default", "manual")
                     or not isinstance(env, dict) or any(key in env for key in claude.USAGE_ENV))
            if (reader.has_deny or reader.entries or reader.gaps or reader.covered_commands or usage
                    or reader.file_allows or reader.file_blocks or any(rule in supplemental for _, rule in approvals(document.data))):
                readers[document.path] = reader
    return readers, managed_approval_path


def managed_policy_report(documents, resolution, gaps, labels):
    shown = []
    chosen_types = {kind for source in resolution.chosen for kind in source.label.split(" + ")}
    for document in documents:
        label = labels[document.path]
        if document.gap:
            gaps.append(f"{label}: {document.gap}")
        if document.source == claude.MANAGED_MCP_SOURCE:
            continue
        path = label if document.gap else managed_path_label(document.path)
        record = {"source": document.source, "path": path, "status": document.status}
        if not document.gap:
            locks = document.data
            hooks = claude.managed_boolean(locks.get(claude.MANAGED_HOOKS))
            if hooks is not None:
                record[claude.MANAGED_HOOKS] = hooks
            elif claude.MANAGED_HOOKS in locks:
                gaps.append(f"{label}: {claude.MANAGED_HOOKS} must be true or false.")
            if document.source in chosen_types:
                permission_lock = locks.get(claude.MANAGED_PERMISSION_RULES)
                if permission_lock is not None and claude.managed_boolean(permission_lock) is None:
                    gaps.append(f"{label}: {claude.MANAGED_PERMISSION_RULES} must be true or false.")
                permissions = document.data.get("permissions")
                if isinstance(permissions, dict):
                    gaps.extend(f"{label}: {message}" for message in managed_permission_gaps(permissions))
        shown.append(record)
    if not shown:
        return {}
    permission_rules = []
    for source in resolution.chosen:
        permissions = source.data.get("permissions")
        if not isinstance(permissions, dict):
            continue
        rules = {key: claude.managed_rule_inventory(permissions, key) for key in claude.MANAGED_RESTRICTIVE_LISTS}
        if any(rules.values()):
            permission_rules.append({"source": source.label, **rules})
    return {"documents": shown, "behavior": resolution.behavior,
            "chosen_sources": [source.label for source in resolution.chosen],
            "skipped_sources": [source.label for source in resolution.skipped],
            "uncertain": resolution.uncertain,
            **({"permission_rules": permission_rules} if permission_rules else {}),
            **({"note": MANAGED_SELECTION_UNCERTAIN} if resolution.uncertain else {})}


def managed_permission_gaps(permissions):
    for key in claude.MANAGED_RESTRICTIVE_LISTS:
        rules = permissions.get(key, [])
        if not isinstance(rules, list):
            yield f"permissions.{key} must be a list of rule strings."
            continue
        for number, rule in enumerate(rules, 1):
            if not isinstance(rule, str):
                yield f"Rule {number} in permissions.{key} must be written as text."


INSTRUCTION_GAP = re.compile(re.escape(INSTRUCTION_UNREAD).replace(r"\{\}", "(.+)"))
PLUGIN_OWN_GAPS = tuple(text.partition("{0}")[0] for text in (
    PLUGIN_HOOKS_UNREAD, PLUGIN_NO_WRAPPER, PLUGIN_MODULES, PLUGIN_MANIFEST_HOOKS, PLUGIN_MANIFEST_UNREAD,
    PLUGIN_MCP_UNREAD, PLUGIN_MANIFEST_MONITORS, PLUGIN_MONITORS_UNREAD, PLUGIN_MONITORS_MANIFEST_UNREAD,
    PLUGIN_MONITOR_ENTRY, PLUGIN_BIN_UNREAD))
ALL_HTTP_BLOCKED, SOME_HTTP_BLOCKED = (template.partition("{}")[0] for template in
                                     (claude.UNREAD_HTTP_LIST, claude.PARTIAL_HTTP_LIST))


def gap_parts(text, files, entries, gaps, mode_edits=None, *, first_unread=None, share_encoding_advice=False, load_notes=None):
    if text == MANAGED_BACKGROUND_BYPASS_GAP:
        return f"**Not checked:** {text}", "", ""
    if text.startswith(PROJECT_UNREAD_PREFIX):
        return f"**Not checked: {text}**", "", ""
    if text.startswith(chalkbadger_data.GAP_PREFIX):
        return f"**Not checked:** {chalkbadger_data.markdown_text(text)}", "", ""
    source, separator, message = text.partition(": ")
    if separator and source.startswith(claude.MANAGED_POLICY_SOURCE):
        return f"**Not checked: `{files.get(source, source)}`.** {message}", "", ""
    if not (separator and (source.startswith(("settings-", "plugin-", USER_MCP_SOURCE, LOCAL_MCP_SOURCE, GLOBAL_CONFIG_SOURCE, TRUST_SOURCE)) or from_mcp_file(source))):
        source, message = None, text
    plugin = source is not None and source.startswith("plugin-")
    label = files.get(source) if source is not None and from_mcp_file(source) else None
    if label and message.replace(label, MCP_FILE, 1) in (MCP_UNREAD, MCP_NOT_AN_OBJECT):
        message = message.replace(label, MCP_FILE, 1)
    lead_step = GAPS.get(message)
    if message == f"{claude.UNCHECKED_ALLOW} {claude.CRON_NOTE} {claude.CRON_EDIT}":
        lead_step = (GAPS[claude.UNCHECKED_ALLOW][0] + "\n" + claude.CRON_NOTE, claude.CRON_EDIT)
    startup_key = next((key for key in (*STARTUP_KEYS, *claude.REMOTE_SETTINGS)
                        if message == STARTUP_INVALID.format(key)), None)
    if startup_key is not None:
        lead_step = (f"**Not checked: `{startup_key}`.** {message}",
                     f"Set `{startup_key}` to `true` or `false`, or remove it.")
    elif message.startswith(AUTO_MODE_GAP):
        lead, step = GAPS[AUTO_MODE_GAP]
        detail = message.removeprefix(AUTO_MODE_GAP).strip()
        if detail.startswith(PROJECT_AUTO_EDIT):
            step = ""
        elif source in (mode_edits or {}):
            step = f"{mode_edits[source]} {AUTO_MODE_ALLOW_REVIEW}"
        lead_step = lead, " ".join(filter(None, (step, detail)))
    elif message.startswith((ALL_HTTP_BLOCKED, SOME_HTTP_BLOCKED)):
        detail = message.replace("allowedHttpHookUrls", "`allowedHttpHookUrls`").replace(
            ".claude/settings.local.json", "`.claude/settings.local.json`").replace("--settings", "`--settings`")
        hooks = "those HTTP hooks" if message.startswith(SOME_HTTP_BLOCKED) else "HTTP hooks"
        lead_step = (f"**Not checked: whether {hooks} stay blocked.** {detail}",
                     "Look for `allowedHttpHookUrls` in those settings.")
    elif message.startswith(JSON_STOPPED):
        lead_step = (f"**stay-safe couldn't read this file.** {message}", "Check the syntax around that line and run again.")
    elif message.startswith(claude.NULL_PROXY_PORT_GAP):
        step = message.removeprefix(claude.NULL_PROXY_PORT_GAP).strip()
        lead = f"**{claude.NULL_PROXY_PORT_GAP}**"
        if number := (load_notes or {}).get(source):
            lead = f"**Not checked: proxy port settings.** See [finding {number}](#{finding_target(number)}) about loading this file."
        lead_step = lead, re.sub(r"sandbox\.network\.\w+", r"`\g<0>`", step)
    elif message == FLAG_GAP and (winner := flag_winner(source, entries)):
        lead_step = (f"**Not checked: `disableAllHooks`.** It isn't `true` or `false` in this file. "
                     f"`{files.get(winner, winner)}` sets it to `true`, so stay-safe treats your hooks as off.",
                     GAPS[FLAG_GAP][1])
    elif message == SSH_HOOKS_GAP:
        location = files.get(source) or source
        lead_step = (f"**`{location}` sets `disableAllHooks` to `true`.** That setting can prevent Claude Desktop "
                     "from running your SSH connection commands.",
                     "Check your hook settings and your organization's hook policy in Claude Desktop.")
    elif plugin and message.startswith(PLUGIN_MODULES_OFF.partition("`{1}`")[0]):
        opening, settings, detail = message.removesuffix(" " + PLUGIN_MODULES_STEP).split("`", 2)
        lead_step = (f"{opening}`{files.get(settings, settings)}`{detail}", PLUGIN_MODULES_STEP)
        source = None
    elif message.startswith("Connection ") and " in sshHostCommands " in message:
        diagnosis, repair = message.split(". ", 1)
        diagnosis = re.sub(r"\b(sshHostCommands|sshConfigs|id|name|command)\b", r"`\1`", diagnosis)
        lead_step = (f"**{diagnosis}.**", repair)
    elif message in (MISSING_FILE_MODE, MISSING_FILE_AUTO, MISSING_FILE_KNOWN) and files and (
            any(g in LOCAL_GAPS for g in gaps)
            or any(entry["name"] == "permissions.defaultMode" for entry in entries.values())):
        lead_step = (GAPS[message][0], CHECK_MODE)
    if message in (MISSING_FILE_MODE, MISSING_FILE_AUTO, MISSING_FILE_KNOWN) and source in (mode_edits or {}):
        lead_step = GAPS[message][0], CHECK_MODE + " " + mode_edits[source]
    if lead_step is None and SELECTED_WORM_GAP.search(message):
        lead_step = (f"**Not checked:** {message}", SELECTED_WORM_STEP)
    if lead_step is None and message.startswith("Settings outside reader coverage were not evaluated: "):
        names = message.removeprefix("Settings outside reader coverage were not evaluated: ").removesuffix(".")
        lead_step = (f"**Not checked: other settings.** stay-safe doesn't yet read these settings: {names}.",
                     "Review them yourself; settings such as `apiKeyHelper` and `statusLine` can run programs, "
                     "and `env` can pass values to them.")
    if lead_step is None and message.startswith("Claude Code home: ") and message.endswith(
            "; no files in it were inspected."):
        detail = message.removeprefix("Claude Code home: ")
        lead_step = (f"**Not checked: `{detail.split(' ', 1)[0]}`.** {detail}",
                     "Check that Claude Code is installed. To check a settings file, replace `./settings.json` "
                     "with your file's path in this command:\n\n```sh\n"
                     "python3 -m stay_safe --agent claude --config ./settings.json\n```")
    instruction_message = message.removesuffix(" " + UTF16_INSTRUCTION_ADVICE)
    unread = INSTRUCTION_GAP.fullmatch(instruction_message)
    if unread:
        kinds = RECOGNIZED if text == first_unread else "the instructions listed in this report"
        lead_step = (f"**Not checked: `{unread[1]}`.** It should be a regular UTF-8 file of at most 1 MiB, opened "
                     "without a symbolic link, so stay-safe didn't read it or check it for " + kinds + ".",
                     "Read this instruction file yourself.")
    if instruction_message.startswith(IMPORT_UNREAD.split("{}", 1)[0]):
        lead_step = (f"**Not checked:** {instruction_message}",
                     "Review the import and its target in a text editor.")
    if instruction_message != message and lead_step and not share_encoding_advice:
        lead_step = (lead_step[0], f"{lead_step[1]} {UTF16_INSTRUCTION_ADVICE}")
    field_gap = FIELD_GAP.fullmatch(message)
    if field_gap:
        field, event, group, hooks, reason = field_gap.groups()
        place = f"in `hooks.{event}`, matcher group {group}" + (f", hook{'s' if ' ' in hooks else ''} {hooks}" if hooks else "")
        step = matcher_step(event) if field == "matcher" else f"Set `{field}` to {FIELD_TABLE[field].expected}, or remove it."
        lead_step = (f"**Not checked: `{field}`.** `{field}` {place} {reason}",
                     "Review the `hooks` block yourself." if plugin else step + " Use a text editor.")
    user_file = files.get(source, "~/.claude.json") if source in (USER_MCP_SOURCE, LOCAL_MCP_SOURCE) else None
    if plugin and message.startswith(PLUGIN_MANIFEST_MCP.partition("{0}")[0]):
        lead_step = (f"**Not checked: plugin manifest MCP declarations.** {message}",
                     "Check `mcpServers` and `channels` in the cached manifest.")
    if plugin and message.startswith(PLUGIN_MANIFEST_UNREAD.partition("{0}")[0]):
        lead_step = (f"**Not checked: plugin manifest.** {message}",
                     "Check `hooks`, `mcpServers` and `channels` in the cached manifest.")
    for key, pattern in MCP_SERVER_PATTERNS.items():
        if pattern.fullmatch(message):
            place = f"`{user_file or MCP_FILE}`"
            if source == LOCAL_MCP_SOURCE:
                step = f"Check this server under this project's `mcpServers` in `{user_file}` yourself."
            elif user_file:
                step = f"Check this server under the top-level `mcpServers` in `{user_file}` yourself."
            elif source and plugin:
                place = claude.plugin_mcp_place(source)
                cached_place = claude.plugin_mcp_place(source, "the plugin's cached ")
                step = f"Check this server in {cached_place} yourself."
            else:
                step = MCP_SERVER_STEPS[key]
            lead_step = (f"**Not checked: an MCP server in {place}.** {message}", step)
    if user_file and message == USER_MCP_NOT_AN_OBJECT.format(user_file):
        lead_step = (f"**Not checked: user-scope MCP servers in `{user_file}`.** {message} Claude Code loads these "
                     "servers in every project.",
                     f"Check the top-level `mcpServers` in `{user_file}` yourself. Keep it a regular JSON file, not a "
                     "symbolic link, so stay-safe can read it.")
    if user_file and message == USER_MCP_UNREAD.format(user_file):
        lead_step = (f"**Not checked: startup connections, MCP servers and workspace trust in `{user_file}`.** "
                     f"{message} Claude Code loads its user-scope servers in every project and its local-scope "
                     "servers in the project that added them.",
                     f"Check the startup settings, the top-level `mcpServers` and this project's `mcpServers` "
                     f"and `{TRUST_KEY}` under `projects` in `{user_file}`. Keep it a regular JSON file, not a "
                     "symbolic link, so stay-safe can read it.")
    if source == TRUST_SOURCE:
        detail = message.replace(TRUST_KEY, f"`{TRUST_KEY}`").replace(files[source], f"`{files[source]}`")
        lead_step = (f"**Not checked: workspace trust in `{files[source]}`.** {detail}",
                     f"Review `{TRUST_KEY}` under `projects` in that file.")
    if user_file and message.removesuffix(TRUST_TOTAL_UNUSABLE) in (
            LOCAL_MCP_UNUSABLE.format(user_file), LOCAL_MCP_NO_KEY.format(user_file),
            LOCAL_PROJECT_UNUSABLE.format(user_file)):
        lead_step = (f"**Not checked: local-scope MCP servers for this project in `{user_file}`.** {message} Claude "
                     "Code loads these servers in this project.",
                     f"Check `projects` in `{user_file}` yourself. Claude Code keeps this project's entry under the "
                     "path of the repository root, or of this folder outside a repository.")
    if user_file and message in (MCP_TOGGLE_NOT_A_LIST.format(key, user_file) for key in TOGGLE_LISTS):
        lead_step = (f"**Not checked: which MCP servers this project turns on or off in `{user_file}`.** "
                     + MCP_TOGGLE.sub(r"`\1` in `\2`", message),
                     f"Check this project's entry under `projects` in `{user_file}` yourself, or run `/mcp` in this "
                     "project to see each server's state.")
    if user_file and message.startswith(MCP_TOGGLE_UNKNOWN.format("enabledMcpServers", user_file, "", "")[:40]):
        lead_step = (f"**Not checked: servers `enabledMcpServers` turns on for this project in `{user_file}`.** "
                     + MCP_TOGGLE.sub(r"`\1` in `\2`", message, count=1),
                     "Run `/mcp` in this project to see whether each of these is a built-in server that is on.")
    parent = MCP_PARENT_GAP.fullmatch(message)
    if parent:
        lead_step = (f"**Not checked: `{parent[1]}`.** stay-safe couldn't check whether this file exists. Claude Code "
                     "can start the servers in a `.mcp.json` in any folder above the current one.",
                     "Check whether this file exists. If it does, check each server's `command` and `args`, `url` and "
                     "`headersHelper` before using Claude Code here.")
    if lead_step and label and label != MCP_FILE:
        lead_step = tuple(text.replace("`.mcp.json`", f"`{label}`") for text in lead_step)
    if plugin and message.startswith(PLUGIN_OWN_GAPS):
        source = None
    if not lead_step and claude.AUTO_APPROVAL_CHANGE in message:
        prefix, change, action = message.partition(claude.AUTO_APPROVAL_CHANGE)
        lead_step = f"**Not checked:** {prefix}{change}", action.strip()
    lead, step = lead_step or (f"**Not checked:** {message}", None)
    if claude.plugin_mcp_reference_number(source):
        footer = f"\n\n*{files[source]}*"
    else:
        footer = f"\n\n*File `{files.get(source, source)}`*" if source else ""
    return lead, step, footer


def gap_blocks(gaps, files, entries, notes, *, mode_edits=None, first_unread=None, load_notes=None):
    share_encoding_advice = sum(text.endswith(UTF16_INSTRUCTION_ADVICE) for text in gaps) > 1
    blocks, encoding_blocks, manual = [], [], []
    rule_lists = {}
    for text in gaps:
        match = RULE_GAP.fullmatch(text)
        if match and match[4].startswith(("must ", "cannot ")):
            source, number, field, reason = match.groups()
            diagnosis, _, caveat = reason.partition(". ")
            groups, caveats = rule_lists.setdefault((source, field), ([], []))
            if caveat:
                reason = diagnosis + "."
                caveats.append(caveat)
            if not groups or groups[-1][0] != reason:
                groups.append((reason, []))
            groups[-1][1].append(number)
        else:
            lead, step, footer = gap_parts(text, files, entries, gaps, mode_edits, first_unread=first_unread,
                                           share_encoding_advice=share_encoding_advice, load_notes=load_notes)
            if text in notes:
                footer += f"\n\n**{notes[text]}**"
            if step is None:
                manual.append((len(blocks), lead, footer))
                continue
            block = lead + (f"\n\n*What to do:* {step}" if step else "") + footer
            target = encoding_blocks if share_encoding_advice and text.endswith(UTF16_INSTRUCTION_ADVICE) else blocks
            target.append(block)
    if len(manual) == 1:
        index, lead, footer = manual[0]
        blocks.insert(index, f"{lead}\n\n*What to do:* Review this part of your setup yourself.{footer}")
    elif manual:
        items = [lead + footer for _, lead, footer in manual]
        items.append("*What to do:* Review these parts of your setup yourself.")
        blocks.insert(manual[0][0], "\n\n".join(items))
    if encoding_blocks:
        repair = UTF16_INSTRUCTION_ADVICE.replace("this file", "these files")
        blocks.insert(0, "\n\n".join([repair, *encoding_blocks]))
    for (source, field), (groups, caveats) in rule_lists.items():
        lines = [f"**Not checked: invalid rules in `{field}`.**", ""]
        for reason, numbers in groups:
            subject = "Rule" if len(numbers) == 1 else "Rules"
            lines.append(f"- {subject} {series(numbers, ' and ')} {reason}")
        if caveats:
            lines += ["", *caveats]
        lines += ["", f"*What to do:* In `{field}`, replace each listed rule with a string in the form "
                  "`Tool` or `Tool(specifier)`, or remove it.", "", f"*File `{files.get(source, source)}`*"]
        blocks.append("\n".join(lines))
    return blocks


def setup_line(entry, files, cloud=False, report=None):
    if entry["name"] in claude.REMOTE_SETTINGS and entry["source"].startswith("settings-"):
        value = entry["observations"][0]
        scope = (report or {}).get("_source_scopes", {}).get(entry["source"])
        if entry["name"] == claude.DISABLE_CONNECTORS:
            return f"- `{entry['name']}` is set to `{value}`."
        ignored = entry["name"] == REMOTE_CONTROL and value == "true" and scope in ("project", "local")
        note = ", ignored in terminal sessions" if ignored else ""
        return f"- `{entry['name']}`: {value} (configured{note})"
    if entry["name"] == claude.MEMORY_DIRECTORY:
        place = memory_destination(entry["observations"][0])
        return f"- Auto memory directory (`{claude.MEMORY_DIRECTORY}`): points to {place}."
    if entry["name"] in MEMORY_LABELS:
        name, value = entry["name"].removeprefix("env."), entry["observations"][0]
        return f"- {MEMORY_LABELS[entry['name']]} (`{name}`): configured as `{value}`."
    if entry["kind"] == "setup note":
        return "- " + " ".join(entry["observations"])
    if entry["name"] == claude.INBOUND and len(entry["observations"]) > 1:
        value, note = entry["observations"]
        return f"- `{claude.INBOUND}`: {value}. {note}"
    if entry["name"] == AUTO_CONTINUE:
        value, *notes = entry["observations"]
        value = {"true (default)": "on (Claude Code's default)"}.get(value, f"`{value}`")
        line = f"- Continue after a usage limit (`{AUTO_CONTINUE}`): {value}. {' '.join(notes)}".rstrip()
        if entry.get("incidents") and report:
            citations = ", ".join(f"[{i}]({report['incident_links'][i]})" if i in report["incident_links"] else i
                                  for i in entry["incidents"])
            line += f" *How it has gone wrong:* {AUTO_CONTINUE_HOW} {citations} ({report['incident_status']})."
        return line
    if entry["name"] in WORKSPACE_COMMANDS:
        name = entry["name"]
        for note in entry["observations"]:
            if note.startswith("overridden by "):
                source = note.removeprefix("overridden by ")
                return (f"- `{name}`: The project file `{files.get(source, source)}` also sets `{name}`. "
                        "Its command takes precedence over the one in this file.")
            if note.startswith(COMMAND_DISABLE_SOURCE):
                source = note.removeprefix(COMMAND_DISABLE_SOURCE)
                location = "This file" if source == "this file" else f"`{files.get(source, source)}`"
                return f"- `{name}`: {location} sets `disableAllHooks` to `true`."
        return f"- `{name}`: This file specifies a command. The command text is withheld."
    if cloud and entry["name"] == "permissions.defaultMode" and entry["observations"][0] not in CLOUD_MODES:
        mode, explanation = entry["observations"]
        return f"- Permission mode: `{mode}`. {explanation}"
    if entry["kind"] == "MCP file":
        return f"- {entry['observations'][0]}"
    if entry["kind"] == "instruction file":
        if entry["name"] == "file":
            return "- Discovered above the project."
        if entry["name"] == "env":
            return f"- `.env` instruction: {ENV_LINES[entry['observations'][0]]}"
        if entry["name"] in ("imports", "hidden text"):
            return f"- {entry['name'].capitalize()}: {entry['observations'][0]}"
        label = {"edit": "Folder edit", "delete": "Delete", "network": "Network",
                 "database": "Database", "commit": "Commit", "pr-approval": "Pull request approval",
                 "confirmation": "Confirmation", "unreviewed program": "Program"}.get(entry["name"], "Push")
        if entry["name"] == "edit" and entry["observations"][0].endswith(("a file", "files")):
            label = "Edit"
        return f"- {label} instruction: {entry['observations'][0]}"
    if entry["kind"] == "monitor":
        first, *rest = entry["observations"]
        name = first.removeprefix("monitor ")
        subject = f"Monitor {name}" if name.endswith("(name withheld)") else f"Monitor `{name}`"
        rest = [re.sub(r"skill (\S+) runs", r"the `\1` skill runs", note) for note in rest]
        return f"- {subject}: {', '.join(rest)}"
    if entry["kind"] == "plugin bin folder":
        names = []
        for note in entry["observations"]:
            if note.startswith("names: "):
                names += [f"`{name}`" for name in note.removeprefix("names: ").split(", ")]
            else:
                hidden = note.removesuffix(" withheld")
                names.append(f"{'and ' if names else ''}{hidden} stay-safe withholds")
        return f"- Names in `bin/`, which Claude Code adds to the Bash tool's PATH while the plugin is on: {', '.join(names)}"
    if entry["kind"] == TRUST_KIND:
        return "\n".join(f"- {observation}" for observation in entry["observations"])
    if entry["kind"] == TRUST_PATH_KIND:
        link = report["incident_links"].get(TRUST_INCIDENT) if report else None
        notes = "\n".join(f"- {observation}" for observation in entry["observations"])
        return notes.replace(TRUST_INCIDENT, f"[{TRUST_INCIDENT}]({link})") if link else notes
    if entry["source"] == claude.MANAGED_SETTINGS_SOURCE:
        value, *notes = entry["observations"]
        return f"- `{entry['name']}` = `{value}`." + "".join(f" {note}" for note in notes)
    if entry["kind"] == LOCAL_MCP_COUNT:
        return f"- Other projects: {entry['observations'][0].removesuffix(' in other projects')}"
    if entry["kind"] == BUILT_IN_MCP:
        words = [MCP_TOGGLE.sub(r"`\1` in `\2`", note) for note in entry["observations"]]
        return f"- Built-in MCP server `{entry['name']}`: {', '.join(words).removeprefix('built-in, ')}"
    if entry["kind"] == "MCP server":
        key = entry["name"].partition(".")[2]
        name = f"`{key}`" if not key.startswith("#") else f"{key[1:]} (name withheld)"
        program_label = ("configured program" if any(note.startswith("rejected by ") for note in entry["observations"])
                         else "starts")
        words = [note.removeprefix("transport: ") if note.startswith("transport: ") else
                 f"{program_label} `{note[9:]}`" if note.startswith("program: ") else
                 f"tool ID `{note[9:]}`" if note.startswith("tool ID: ") else
                 f"pin `{note[5:]}`" if note.startswith("pin: ") else
                 MCP_TOGGLE.sub(r"`\1` in `\2`", note) if MCP_TOGGLE.search(note) else
                 MCP_DECISION.sub(r"\1 by `\2` in `\3`", note).replace("claude -p", "`claude -p`")
                 for note in entry["observations"]]
        line = f"- MCP server {name}: {', '.join(words)}"
        if read_only := entry.get("read_only"):
            line += f". {mcp_read_only.markdown(read_only)}"
        return line
    keys = entry["name"].split(".")
    words = [WORDS.get(o, f"starts with `{o[9:]}`" if o.startswith("program: ") else
                       re.sub(r"((?:sandbox|permissions)(?:\.\w+)+)", r"`\1`", o) if o.startswith(EXCEPTIONS) else
                       o.removeprefix("tool: ").replace(claude.HTTP_LIST_BLOCK, WORDS[claude.HTTP_LIST_BLOCK]))
             for o in entry["observations"]]
    if entry["name"] == "hooks.http" and any(word.endswith(f"; {WORDS[claude.HTTP_LIST_BLOCK]}") for word in words):
        first = len(claude.HEADS["http"])
        end = first + len(report["_hooks"][entry["id"]]["handlers"])
        summary = ", ".join(words[:first] + words[end:])
        locations = "\n".join(f"  - {word}" for word in words[first:end])
        return f"- `hooks.http`: {summary}\n{locations}"
    if entry["name"] == "autoMode" or keys[0] == "autoMode" and keys[1] in AUTO_MODE_LISTS:
        return f"- `{entry['name']}`: {' '.join(words)}"
    if keys[:2] == ["permissions", "deny"]:
        return f"- Deny rule {keys[2]}: `{words[0]}`, {words[1]}"
    if keys[:2] == ["permissions", "allow"] and entry["observations"][0].startswith("server: "):
        server = entry["observations"][0].removeprefix("server: ")
        server = "MCP server (name withheld)" if server == "name withheld" else f"MCP server `{server}`"
        rest = [f"tool `{note[6:]}`" if note.startswith("tool: ") else note for note in entry["observations"][1:]]
        return f"- Allow rule {keys[2]}: {server}, {', '.join(rest)}"
    if keys[:2] == ["permissions", "allow"]:
        tool, rest = words[0], words[1:]
        if claude.PUSH_PREFIX in rest:
            rest[:2] = ["starts with `git push`"]
        elif claude.NARROW_GIT in rest:
            rest[:2] = ["narrower set of `git` commands"]
        return f"- Allow rule {keys[2]}: `{tool}`" + (f", {', '.join(rest)}" if rest else " (details left out)")
    if entry["name"] == "permissions.disableBypassPermissionsMode":
        if entry.get("state_note"):
            return '- Bypass mode: `permissions.disableBypassPermissionsMode` is set to `"disable"`.'
        return "- Bypass mode: turned off by `permissions.disableBypassPermissionsMode`"
    label = {"permissions.defaultMode": "Permission mode", "sandbox.enabled": "Sandbox",
             "skipDangerousModePermissionPrompt": "Skip the bypass warning (`skipDangerousModePermissionPrompt`)",
             "sandbox.autoAllowBashIfSandboxed": "Auto-allow sandboxed Bash commands",
             "sandbox.allowUnsandboxedCommands": "Retry commands outside the sandbox",
             "sandbox.network.allowUnixSockets": "Unix sockets sandboxed commands can use on macOS",
             "sandbox.network.allowAllUnixSockets": "Every Unix socket open to sandboxed commands",
             "sandbox.failIfUnavailable": "Stop when the sandbox can't start",
             "settings": "Settings file"}.get(entry["name"], f"`{entry['name']}`")
    line = f"- {label}: {', '.join(words)}"
    if entry["name"] == "skipDangerousModePermissionPrompt" and "advice" in entry:
        return f"{line}\n  - {entry['advice']}"
    return line


def managed_policy_markdown(policy, catalog):
    settings = {}
    for entry in catalog:
        if path := entry.get("configured_in"):
            settings.setdefault(path, []).append(f"`{entry['name']}` = `{entry['observations'][0]}`")
    lines = ["### Local managed policy", ""]
    lines.extend([policy["note"], ""] if policy["uncertain"] else [])
    lines += [f"Behavior: `{policy['behavior']}`", ""]
    for label, key in (("Chosen sources", "chosen_sources"), ("Skipped sources", "skipped_sources")):
        sources = ", ".join(f"`{source}`" for source in policy[key]) or "none"
        qualifier = " among readable documents" if policy["uncertain"] else ""
        lines += [f"{label}{qualifier}: {sources}", ""]
    for document in policy["documents"]:
        status = "read" if document["status"] == "read" else "could not be read"
        line = f"- `{document['path']}` (`{document['source']}`): {status}"
        if claude.MANAGED_HOOKS in document:
            value = str(document[claude.MANAGED_HOOKS]).lower()
            line += f". `{claude.MANAGED_HOOKS}` = `{value}`"
        if configured := settings.get(document["path"]):
            line += ". " + ", ".join(configured)
        lines.append(line + ".")
    if any(document.get(claude.MANAGED_HOOKS) for document in policy["documents"]):
        lines += ["", claude.MANAGED_HOOKS_ON]
    if policy.get("permission_rules"):
        lines += ["", "Managed permission rules (patterns withheld)", ""]
        for source in policy["permission_rules"]:
            for key in claude.MANAGED_RESTRICTIVE_LISTS:
                for rule in source[key]:
                    tool = f"`{rule['tool']}`" if rule["tool"] is not None else "tool name withheld"
                    lines.append(f"- `{source['source']}` {key} rule {rule['number']}: {tool}")
    return [*lines, ""]


def sandbox_mcp_scope(catalog):
    names = []
    excluded_states = (claude.MCP_OFF, claude.MCP_REJECTED_NOTE, claude.MCP_RESERVED_NOTE, claude.OTHER_RESERVED_MCP_NOTE)
    for entry in catalog:
        if entry["kind"] == BUILT_IN_MCP:
            if any(note.startswith("enabled for this project by ") for note in entry["observations"]):
                names.append(entry["name"])
        elif entry["kind"] == "MCP server" and entry.get("state_note") not in excluded_states:
            name = entry["name"].partition(".")[2]
            if name and not name.startswith("#"):
                names.append(name)
    if not names:
        return ""
    names = list(dict.fromkeys(names))
    listed = series([f"`{name}`" for name in names], " and ")
    label = "server" if len(names) == 1 else "servers"
    return f". The sandbox covers shell commands only. Its limits don't apply to the configured MCP {label} {listed}."
