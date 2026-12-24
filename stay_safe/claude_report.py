import os
import re
import sys
from pathlib import Path, PurePosixPath

from . import chalkbadger_data, claude, claude_startup, mcp_read_only, mcp_read_only_warnings
from .mcp_read_only import KUBECONFIG_EVIDENCE, KUBECONFIG_TOOL
from .claude import (ECOSYSTEM_NAMES, WEB_TOOLS, MCP_ASKS, ENV_READ, LOADER_STATES, WORM_FILES, ENV_SCRUB, ENV_OTHER_NAMES, SCRUB_KEEPS, PUSH_COMMAND, SOCKET_LIST, DENY_READ_LIST, PR_COMMAND, AUTO_MODE_LISTS, DISABLE_AUTO_GAP, OUTSIDE_CACHE, PLUGIN_WITHHELD, read_plugin_hooks, read_plugin_mcp, read_plugin_monitors, list_plugin_bin, PLUGIN_BIN_UNREAD, PLUGIN_MANIFEST_MCP, PLUGIN_MANIFEST_MONITORS, PLUGIN_MCP_HELPER, PLUGIN_MCP_UNREAD, PLUGIN_MONITORS_UNREAD, PLUGIN_MONITORS_MANIFEST_UNREAD, PLUGIN_MONITOR_ENTRY, PLUGIN_HOOKS_UNREAD, PLUGIN_NO_WRAPPER, PLUGIN_MODULES, PLUGIN_MODULES_OFF, PLUGIN_MODULES_STEP, PLUGIN_MANIFEST_HOOKS, PLUGIN_MANIFEST_UNREAD, PLUGIN_CACHE_SET, RECORD_FILE, cached_folder, plugin_label, unread_origin, install_records, project_record, without_trailing_slash, UNCERTAIN_BASH, UNCERTAIN_BASH_DENY, UNCERTAIN_POWERSHELL, POWERSHELL_READ, COLON_TEXT, CREDENTIAL_NOTE, RULE_GAP, AUTO_APPROVAL_UNSET, AUTO_MODE_GAP, COMMAND_BLANK, COMMAND_MISSING, COMMAND_NON_TEXT, COMMAND_OBJECT,
                     PROCESS_COMMANDS, CLOUD_MODES, COMMAND_DISABLE_SOURCE, COMMAND_SUPPRESSED, COMMAND_TYPE, HELPER_USE, HTTP, LOCAL_COMMAND_SCOPE, SSH_CONFIG_SCOPE, SSH_HOOKS_GAP, PROJECT, FIELD_TABLE, MCP_INVALID_GAP, UNKNOWN_EVENT, UNREAD_ENABLE, FIELD_GAP, decides, effect, field_names, invalid_field_groups, matcher_step, read_file,
                     McpCoverage, resolve_mcp, hook_notes, MCP_FILE, USER_MCP_SOURCE, USER_MCP_UNREAD, USER_MCP_NOT_AN_OBJECT, read_global_config, GLOBAL_CONFIG_SOURCE, REMOTE_CONTROL, STARTUP_KEYS, STARTUP_INVALID, LOCAL_MCP_SOURCE, BUILT_IN_MCP, TOGGLE_KEYS as TOGGLE_LISTS, MCP_TOGGLE_NOT_A_LIST, MCP_TOGGLE_UNKNOWN, LOCAL_MCP_UNUSABLE, LOCAL_MCP_NO_KEY, LOCAL_MCP_COUNT, MCP_FLAG_GAP, MCP_LIST_GAP, MCP_NOT_AN_OBJECT, MCP_SERVER_GAPS, MCP_UNREAD, MCP_APPROVALS, read_mcp_json,
                     JSON_STOPPED, MISSING_FILE_MODE, SELECTED_LIST, SELECTED_MISSING, WORKSPACE_COMMANDS,
                     PLUGIN_SCOPE, PLUGIN_SCOPE_LOCAL, UNREAD_PLUGINS, UNREAD_PLUGINS_LOCAL, AUTO_CONTINUE, resolve, runs, wakes,
                     ADDITIONAL_DIRECTORIES, ALLOW_READ_LIST, ALLOW_WRITE, ALLOW_WRITE_LIST, BYPASS_DISABLE_INVALID,
                     DENY_WRITE_LIST, EXCLUDED_COMMANDS_FIELD, EXCLUDED_COMMAND_MATCHES, SANDBOX_FILESYSTEM_OBJECT,
                     LOCAL_PROJECT_UNUSABLE, TRUST_KEY, TRUST_KIND, PADDED_DENY_PATH,
                     TRUST_PATH_KIND, TRUST_SOURCE, TRUST_TOTAL_UNUSABLE)
from .provenance import GAP, MCP_READ_ONLY_CATALOG, REPOSITORY, fingerprints, identify, read_catalog, source_link
from .codex import user_home
from .instructions import (HIDDEN_TEXT_ADVICE, IMPORT_UNREAD, INSTRUCTION_SOURCE, INSTRUCTION_UNREAD, OTHER_INSTRUCTIONS,
                           RECOGNIZED, outside_place, unreviewed_program_explanation, within as path_within)
from .rules import (ALLOWED_DOMAINS, AUTO_BASH_APPROVAL, AUTO_BASH_CLASSIFIER, BRANCH_INCIDENT, BROAD_WRITES, CLAUDE_STARTUP, CREDENTIALS, DELETES, EXCLUDED_COMMANDS, EXTERNAL_IMPORT, FALLBACK,
                    GLOBAL_INSTRUCTIONS, GOAL_INCIDENT, HIDDEN_INSTRUCTION, HOSTS,
                    INSTRUCTED_DATABASE, INSTRUCTED_DELETES, INSTRUCTED_EDITS, INSTRUCTED_ENV_READS, INSTRUCTED_NETWORK,
                    INSTRUCTED_PUSHES,
                    KUBERNETES_MCP, LEGACY_MANAGED_SETTINGS, MANAGED_SETTINGS_MODE, MCP_READ_ONLY_WARNING, MODEL_GATEWAY,
                    PARENT_INSTRUCTION, PEERS, PLUGIN_INSTALLS, PROCESSES,
                    PROJECT_MEMORY, PUSHES, READS as READ_RULE,
                    RELIANCE_INCIDENTS, SHELL_PREFIX, SOCKETS, TRUST_INCIDENT, UNIX_SOCKET, UNREVIEWED_PROGRAM,
                    USER_MANAGED_SETTINGS, cite,
                    evaluate)

HARNESS = "Claude Code"
DEFAULT_USER_SETTINGS_LOCATION = "your user settings (usually `~/.claude/settings.json`)"
INHERITED_CREDENTIALS_INCIDENT = "I36"
PEER_DELIVERY = "A message from another of your sessions can start a turn while you're away"
PEER_HOLD_ADVICE = ' — for a notice instead, set `crossSessionInbound` to `"hold"` in your user settings.'
PEER_ACTIONS = {
    "hold": "Claude Code shows a notice for each message instead of delivering it.",
    "refuse": "Claude Code drops each message.",
}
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
    "Claude Code combines permission rules across its settings files. Stay-safe reports where ask and deny rules "
    "are configured and which deny rules block a whole tool. For commands that stop programs, push, open pull requests, "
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
COLON_EDIT = "If you meant a wildcard, replace that `:*` with a space and `*`, for example `Bash(git push *)`."
WHAT = {
    ("commands_without_prompts", None):
        "Set `permissions.defaultMode` to `default` to stop requesting bypass in this file. "
        "Review any separate allow rules for actions you want to approve yourself.",
    ("saved_approval", UNCERTAIN_BASH):
        "Check the pattern in this allow rule before relying on it. If only certain commands should run "
        "without a prompt, name those commands in the rule.",
    ("saved_approval", "broad: every command"):
        "Keep this rule only if you want every Bash command eligible to run without asking. Remove this rule "
        "and allow only the commands you run often, for example `Bash(npm run test *)`. Check your other rules "
        "for overlapping allowances.",
    ("saved_approval", None):
        "Keep this shortcut for commands you want Claude Code to run without asking. Remove it to withdraw "
        "this allowance. Your other rules can still allow matching commands.",
    ("saved_approval", COLON_TEXT):
        COLON_EDIT + " Remove the rule if you don't need it. Your other rules can still allow matching commands.",
    ("network_access", "every address"):
        "Keep this rule only if you want Claude Code to fetch from any address without asking. Remove this "
        "rule to withdraw that allowance. Your other rules can still allow some fetches.",
    ("network_access", "every domain"):
        "Keep this rule only if Claude Code needs to fetch from every domain without asking. Remove the wildcard "
        "to withdraw its all-domain allowance. Check your other rules for overlapping access.",
    ("network_access", None):
        "Keep this rule if Claude Code needs to fetch from these domains without asking and you trust them. "
        "Remove it to withdraw this allowance. Your other rules can still allow matching fetches.",
    ("configured_program", None):
        "Keep the command if you rely on the automation it provides. Removing it stops this file from "
        "requesting that automation.",
    ("network_access", HTTP):
        "Keep the hook if its recipient needs those event details. Remove it to stop this handoff, or set "
        "`allowedHttpHookUrls` to the addresses you trust.",
}
COMMAND_MESSAGES = {
    "apiKeyHelper": ("Claude Code can run {} to get a credential for model requests.",
                     "getting a credential for model requests"),
    "fileSuggestion": ("When you type `@` in a trusted project, Claude Code can run {} to suggest files.",
                       "typing `@`"),
    "statusLine": ("Once the project is trusted, Claude Code can run {} to update your status line.",
                   "updating your status line"),
}
LOCAL_COMMAND_USE = {"sshHostCommands": 'When you select a configured SSH connection to create a machine, Claude Desktop can run the connection’s `command` on your computer. Desktop connects to the host the command prints. Creating another machine for the same connection can run the command again.',
                     "processWrapper": 'On macOS and Linux, Claude Code 2.1.210 or later can use `processWrapper` when it starts another Claude Code process, including a background session or a split-pane teammate. If you set `CLAUDE_CODE_PROCESS_WRAPPER`, Claude Code uses that launcher instead.'}
HEADLINES = {
    ("commands_without_prompts", None):
        "This file selects bypassPermissions, which can skip permission prompts. "
        "From v2.1.257, project and project-local settings cannot enable this mode.",
    ("saved_approval", UNCERTAIN_BASH): "This file has a Bash allow rule whose scope stay-safe could not determine.",
    ("saved_approval", "broad: every command"): "This file has an allow rule for every Bash command.",
    ("saved_approval", None): "This file has an allow rule for matching Bash commands.",
    ("saved_approval", COLON_TEXT):
        "This file has an allow rule for matching Bash commands. Claude Code reads a `:*` that isn't at the end "
        "of a rule as text, so this rule doesn't match the program its first word names.",
    ("network_access", "every address"): "This file has a WebFetch allow rule for every web address.",
    ("network_access", "every domain"):
        "This wildcard covers every WebFetch domain from Claude Code v2.1.172. From v2.1.186 it also adds every "
        "host to the sandbox network allowlist.",
    ("network_access", None): "This file has a WebFetch allow rule for matching domains.",
    ("network_access", HTTP): "This file has an HTTP hook that sends hook data to a web address.",
}
TRUST = (" Claude Code runs {} from a project's settings in a `claude -p` run, or when you trusted a parent folder "
         "whose trust extends to this folder, without asking you to trust this folder.")
BRANCH = (" The hooks in this file, and any project script they run, come from the branch that's checked out. When "
          "you check out another branch or a pull request, Claude Code runs that branch's versions with your "
          "permissions at the next matching event. Claude Code saves trust per folder, and a reported test found it "
          "didn't ask again after a pull added a hook.")
BRANCH_REVIEW = (" Before you check out a branch or pull request you didn't write in an agent session, read its changes "
                 "to `.claude/` and to the scripts these hooks run.")
BRANCH_CHECK = (" Or review it with project hooks off: set "
                "`\"disableAllHooks\": true` in `.claude/settings.local.json`, or pass "
                "`--settings '{\"disableAllHooks\": true}'` to `claude -p`.")
GOAL_LOOP = (" In a related case, an unattended `/goal` run, not a hook in a settings file, sent Claude back to work "
             "574 times in one session, which the user reported as 85% of that day's usage.")
KEEP_WORKING = ("Stop", "SubagentStop", "TeammateIdle")
WAKES = "can wake Claude after Claude stops, which starts another turn."
PLUGIN_TRUST = " Claude Code can run this plugin's hooks in a `claude -p` run without asking you to trust the folder."
INSTRUCTION_WHY = ("Claude Code treats instruction files as context, not enforced rules{} "
                   "This applies when Claude Code loads this file.")
PUSH_SETTINGS_DETAIL = (", and stay-safe recognized no `permissions.ask` or `permissions.deny` rule covering "
                        "`git push` in the settings it read.")
DATABASE_INSTRUCTION = "asks Claude to restrict direct database changes"
DATABASE_INSTRUCTION_WHY = ("Claude Code uses instruction files as context. Permission rules apply to the matching "
                            "command or tool. This finding applies when Claude Code loads this file.")
ENV_INSTRUCTION_WHY = ("Claude Code treats instruction files as context, not enforced rules. A `Read` deny rule "
                       "stops Claude's file tools and the commands Claude Code recognizes as reading a file. With the "
                       "sandbox on, `sandbox.filesystem.denyRead` stops sandboxed commands from reading it. stay-safe "
                       "counts only the deny rules `Read`, `Read(.env)`, `Read(**/.env)`, `Read(./**/.env)` and "
                       "`Read(//**/.env)` in the settings it read. This applies when Claude Code loads this file.")
EDIT_INSTRUCTION_WHY = (
    "Claude Code treats instruction files as context, not enforced rules. An `Edit` deny rule stops Claude's file "
    "tools from editing the folder. With the sandbox on, `sandbox.filesystem.denyWrite` stops sandboxed commands from "
    "writing there. stay-safe counts only the deny rules `Edit`, `Edit(<folder>/**)`, `Edit(./<folder>/**)`, "
    "`Edit(**/<folder>/**)` and, in project settings, `Edit(/<folder>/**)`, and only `denyWrite` entries in the "
    "project's `.claude/settings.json` that name the folder or a folder that holds it, such as `./<folder>`. "
    "Claude Code also adds `Edit` deny rule paths to `denyWrite`, but the docs don't say how a rule's pattern becomes "
    "a sandbox path, so stay-safe doesn't count that. This applies when Claude Code loads this file.")
DELETE_INSTRUCTION_WHY = (
    "Claude Code treats instruction files as context, not enforced rules. With the sandbox on, sandboxed commands "
    "can write only in the working folder, the temporary folder, folders you added and the paths "
    "`sandbox.filesystem.allowWrite` lists. stay-safe counts `allowWrite` entries, but not `Edit` allow rules or "
    "added folders, which also let sandboxed commands write. Commands that run outside the sandbox, such as an "
    "approved retry or an excluded command, can still delete anywhere your account can. This applies when Claude "
    "Code loads this file.")
NETWORK_INSTRUCTION_WHY = (
    "Claude Code treats instruction files as context, not enforced rules. With the sandbox on, a sandboxed command "
    "that connects to a domain you haven't allowed waits for your approval or is refused, depending on the "
    "permission mode; in `bypassPermissions` mode it connects without a prompt unless "
    "`sandbox.network.strictAllowlist` is on, which stay-safe doesn't check here. Claude's web tools run outside "
    "the sandbox; stay-safe counts the deny rules `WebFetch`, `WebFetch(domain:*)` and `WebSearch`, which stop them. "
    "MCP servers and commands that run outside the sandbox can still reach the network. This applies when Claude "
    "Code loads this file.")
WHY = {
    INSTRUCTED_PUSHES.id: INSTRUCTION_WHY,
    INSTRUCTED_DATABASE.id: DATABASE_INSTRUCTION_WHY,
    INSTRUCTED_ENV_READS.id: ENV_INSTRUCTION_WHY,
    INSTRUCTED_EDITS.id: EDIT_INSTRUCTION_WHY,
    INSTRUCTED_DELETES.id: DELETE_INSTRUCTION_WHY,
    INSTRUCTED_NETWORK.id: NETWORK_INSTRUCTION_WHY,
    PROCESSES.id: "A cleanup command can reach programs your account runs that Claude didn't start.",
    PEERS.id: "A session that read untrusted text, such as a web page or an issue, can pass instructions hidden "
              "there on to this session in its message.",
    HOSTS.id: "Instructions in a web page or an issue can have a command name their own host. If the classifier "
              "approves it, your domain list doesn't stop the connection.",
    CREDENTIALS.id: "A command, or a program it starts, can act with the credential's access or show its value in "
                    "its output.",
    SOCKETS.id: "Claude Code's docs warn that a socket like this can lead to sandbox bypasses: access to the Docker "
                "socket effectively grants access to the host system.",
    UNIX_SOCKET.id: "The listening program's own access determines what it can do with a request.",
    EXCLUDED_COMMANDS.id: "The sandbox's file and network limits no longer constrain a matching command that runs.",
    BROAD_WRITES.id: "A mistaken or injected command could change or delete files beyond the project.",
    FALLBACK.id: "The sandbox's limits on which files and addresses commands can reach don't apply there, so a "
                 "mistaken or injected command can reach whatever your account can.",
    PUSHES.id: "A push or a pull request publishes commits where others can pull, review, merge or deploy them before "
               "you've seen them.",
    DELETES.id: "A mistaken delete can remove work that exists only on this computer.",
    PLUGIN_INSTALLS.id: "",
    "commands_without_prompts": "If this mode applies, injected or mistaken instructions could make Claude Code "
                                "run code you didn't want.",
    "saved_approval": "An allow rule can cover more than the command you remember. A rule for a program you use to "
                      "download a file can cover uploads too. Sandbox restrictions still apply when the command runs sandboxed.",
    "network_access": "Injected instructions could send your private data out in a request.",
    "approved_mcp_tools": "Claude Code can use these tools without asking, and text from a web page or an issue could "
                          "steer it to call them.",
    "configured_program": "If that command or this file were changed, Claude Code could run code you didn't intend.",
    "computer_use": "A mistake, or text on your screen that steers Claude, could change or close your work in an "
                    "app you allowed.",
    ("network_access", HTTP): "Claude Code sends each matching event's details, such as commands, file paths and "
                              "prompts, to that address without asking you.",
}
READS = READ_RULE.id
READ_INCIDENTS = READ_RULE.incidents
READ_MODES = {
    "auto": f"This file selects auto mode, where {AUTO_BASH_APPROVAL}.",
    "bypassPermissions": "This file selects bypassPermissions, where Bash commands run without asking you.",
    None: f"Your sessions start in auto mode, where {AUTO_BASH_APPROVAL}.",
    "VS Code": f"VS Code sessions start in auto mode, where {AUTO_BASH_APPROVAL}.",
}
READ_WRITES = "These commands can also delete or change any file your account can, including your home directory."
RETRIED_WRITES = ("A command retried outside the sandbox can also delete or change any file your account can, "
                  "including your home directory.")
READ_SANDBOX = {
    "off": "The Bash sandbox is off, so these commands and the programs they start can read any file your account "
           f"can, including `~/.ssh`, `~/.aws` and `.env` files. {READ_WRITES}",
    "retry": "The Bash sandbox is on, but `sandbox.allowUnsandboxedCommands` lets Claude retry commands outside the "
             "sandbox, where they and the programs they start can read any file your account can, including "
             f"`~/.ssh`, `~/.aws` and `.env` files. {RETRIED_WRITES}",
    "older retry": "The Bash sandbox is on, but `.claude/settings.json` turns retries outside the sandbox back on. "
                   "Outside the sandbox, commands and the programs they start can read any "
                   f"file your account can, including `~/.ssh`, `~/.aws` and `.env` files. {RETRIED_WRITES}",
}
READ_SANDBOX_CHECK = {
    "off": "The Bash sandbox is off.",
    "retry": "The Bash sandbox is on, but `sandbox.allowUnsandboxedCommands` lets Claude retry commands outside it.",
    "older retry": "The Bash sandbox is on, but `.claude/settings.json` turns retries outside the sandbox back on.",
}
READ_TITLE = ("Bash commands outside the sandbox can read, delete or change any file your account can, "
              "including your credential files.")
READ_REACH = ("That access extends to programs the commands start and covers files in your home directory as well as "
              "credentials in `~/.ssh`, `~/.aws` and `.env` files.")
AUTO_START_EXCEPTIONS = ("Sessions eligible for your organization's HIPAA configuration on Claude Code 2.1.285 through "
                         "2.1.325, and sessions where auto mode isn't available, start in `default`.")
READ_CHECKS = {
    "older retry": "From Claude Code 2.1.285, your `false` holds over the project's `true`.",
    "auto": "Claude Code ignores `auto` in `.claude/settings.json` and uses its built-in mode.",
    "project": "Terminal sessions start in the project's `{}` mode.",
    "version": f"Claude Code starts sessions in auto mode by default from version 2.1.283. {AUTO_START_EXCEPTIONS}",
}
SELECTED_READ_TITLES = {
    "off": f"In auto mode, Bash commands can read your credential files when the sandbox is off. {READ_WRITES}",
    "retry": f"In auto mode, Bash commands retried outside the sandbox can read your credential files. {RETRIED_WRITES}",
}
AUTO_START_CHECK = ("Auto is the built-in mode for eligible interactive terminal and VS Code sessions "
                    "from Claude Code 2.1.283. Other settings and startup options can select a mode. "
                    f"`claude -p` and the Agent SDK start in `default` when no mode is selected. {AUTO_START_EXCEPTIONS}")
SELECTED_READ_CHECK = ("Check which permission mode your session starts in and which sandbox settings apply. "
                       + AUTO_START_CHECK)
READ_WHY = ("`Read` deny rules cover file paths Claude Code can work out from a command's text. A path the shell "
            "builds, such as the glob in `cat .en?`, can get past them, and so can a program that opens files itself, "
            "such as a local web server. The sandbox applies these rules to the files commands open.")
WINDOWS_SANDBOX = ("Claude Code's sandbox runs on macOS, Linux and WSL2, not on native Windows, where "
                   "`sandbox.failIfUnavailable` set to `true` stops Claude Code from starting. To get the sandbox, "
                   "run Claude Code in WSL2.")
NO_UNSANDBOXED = "`sandbox.allowUnsandboxedCommands` to `false`"
READ_WHAT = ("Set `sandbox.enabled` to `true`, which also applies your `Read` deny rules to sandboxed commands. List credential paths, such as "
             f"`~/.ssh`, in `sandbox.filesystem.denyRead`. Set {NO_UNSANDBOXED} so Claude "
             "can't retry a command outside the sandbox, and `sandbox.failIfUnavailable` to `true` so Claude Code stops "
             "instead of running commands unsandboxed when the sandbox can't start.")


def read_why():
    return f"{READ_WHY} {WINDOWS_SANDBOX}" if sys.platform == "win32" else READ_WHY


def read_what():
    return f"In WSL2, s{READ_WHAT[1:]}" if sys.platform == "win32" else READ_WHAT


PROJECT_FOLDER_GAP = "The project's .claude folder could not be checked; its settings were not inspected."
PROJECT_BYPASS = ("This project file requests bypassPermissions. From v2.1.257, project and project-local settings "
                  "cannot enable this mode. Earlier versions could use this file to select bypass. Check your "
                  "Claude Code version, user settings, managed settings and any --settings, --permission-mode "
                  "or --dangerously-skip-permissions flags used to start the session.")
GROUP_LABELS = ("Known worm commands", "Shell commands and permission mode", "Network access", "Programs Claude Code starts")
NOTE = ("*Before you change anything:* Claude Code combines settings from several files, and a `--permission-mode` "
        "flag or managed settings can override yours. If you change a setting, run stay-safe again.")
NOT_CHECKED = ("stay-safe reads only Claude Code settings whose meaning it has checked against Claude Code's docs, and "
               "it skips anything it can't read or check rather than guess. Each item says what to do.")
CHECK_MODE = "Check your other settings files and any permission mode selected at startup."
AUTO_START = ("so terminal and VS Code sessions start in auto mode from Claude Code 2.1.283. `claude -p` runs and the "
              f"Agent SDK start in `default`. {AUTO_START_EXCEPTIONS}")
MISSING_FILE_AUTO = "Settings file was not found, " + AUTO_START
MODE_OMITTED = "permission_mode_omitted"
CHOOSE_MODE = ("If you want to choose a mode in this file, set `permissions.defaultMode` to the mode you want, "
               "such as `default`.")
BUILT_IN_MODE = "The built-in mode depends on the version and how you start Claude Code."
SELECTED_START_LIMIT = "This scan cannot establish your session’s starting mode from the selected file."
CREATE_USER_SETTINGS = (CHECK_MODE + " If you want to choose a startup mode, you can create the user settings "
                        "file and set `permissions.defaultMode` to the mode you want, such as `default`.")
FLAG_GAP = "disableAllHooks has an invalid boolean; its behavior is unknown."
ALLOW_READ_REPAIR = "Set `sandbox.filesystem.allowRead` to a list of paths sandboxed commands may read, or remove it."
ALLOW_WRITE_REPAIR = f"Set `{ALLOW_WRITE}` to a list of paths sandboxed commands may write to, or remove it."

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
    MISSING_FILE_MODE: (
        "**Not checked: which permission mode Claude Code starts in.** The settings file was not found. "
        + BUILT_IN_MODE, CREATE_USER_SETTINGS),
    MISSING_FILE_AUTO: (
        "**Not checked: how you start Claude Code.** The settings file was not found, " + AUTO_START,
        CREATE_USER_SETTINGS),
    PROJECT_LOCAL_GAP: (
        "**Not checked: `.claude/settings.local.json`.** This project-local file can override the user and "
        "shared project settings.",
        "Check the project-local file before relying on the settings listed here."),
    **{message: (f"**Private local settings.** {message}",
                 "Check the rest of the file before relying on the settings listed here.")
       for message in LOCAL_SWITCH_GAPS.values()},
    **{message: (f"**Not checked: `.claude/settings.local.json` at the {place}.** This local file can override "
                 "the user and shared project settings.",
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
        "mode here. Review any Bash allow rules for commands you want to approve yourself."),
    "permissions.defaultMode is unsupported or invalid; its value was withheld.": (
        "**Not checked: `permissions.defaultMode`.** Its value isn't one stay-safe recognizes.",
        "Set it to one of the modes in Claude Code's permission docs."),
    "permissions.allow contains rules for tools outside reader coverage; they were not evaluated.": (
        "**Not checked: some allow rules.** stay-safe didn't evaluate allow rules for tools other than `Bash`, "
        "`WebFetch` and single MCP servers or tools, such as `Read`, `Write`, `Edit`, `mcp__*` and MCP rules with "
        "a partial wildcard.",
        "Review `permissions.allow` yourself."),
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
        "**Not checked: command matching for `sandbox.excludedCommands`.** stay-safe found configured patterns. "
        "Which commands match these patterns remains unchecked.",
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
UNKNOWN = ("**Not checked:** {}", "Review this part of your setup yourself.")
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
MCP_SOURCES = re.compile(r"mcp-\d+")


def from_mcp_file(text):
    return MCP_SOURCES.fullmatch(text.partition(":")[0]) is not None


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


MCP_WITHOUT_ASKING = ("`claude -p`, the Agent SDK and cloud sessions start the servers in `.mcp.json` without asking, "
                      "approved or not. The SDK loads these servers only when `settingSources` includes project settings.")
MCP_SERVER_PATTERNS = {key: re.compile(re.escape(text).replace(re.escape("{}"), "(.+)"))
                       for key, text in {**MCP_SERVER_GAPS, "plugin_helper": PLUGIN_MCP_HELPER}.items()}
MCP_DECISION = re.compile(r"(rejected|approved) by (\w+) in (\S+)")
MCP_TOGGLE = re.compile(r"\b(enabledMcpServers|disabledMcpServers) in ([^\s,]+)")
WORDS = {"default": "`default` (asks before most actions)", "manual": "`manual` (asks before most actions)",
         "acceptEdits": "`acceptEdits` (accepts file edits without asking)",
         "plan": "`plan` (holds file edits until you approve the plan; shell commands can still change files)",
         "auto": "`auto` (a classifier decides what runs without asking)",
         "dontAsk": "`dontAsk` (refuses anything that would ask)",
         "bypassPermissions": "`bypassPermissions` (skips permission prompts)",
         "false (default)": "off (Claude Code's default)", "true": "on", "false": "off", "absent": "none found",
         "broad: every command": "every command", "every address": "every address",
         "addresses withheld": "some addresses (left out)",
         claude.HTTP_LIST_BLOCK: "blocked by empty `allowedHttpHookUrls` in the settings checked",
         COLON_TEXT: "Claude Code reads its `:*` as text"}


def mcp_advice(entry, user_file):
    label = entry["name"].partition(".")[2]
    example = f' For example, `"disabledMcpjsonServers": ["{label}"]`.' if not label.startswith("#") else ""
    return (f"To stop Claude Code starting this server in every kind of session, add its name to "
            f"`disabledMcpjsonServers` in `{user_file}` using a text editor.{example} Keep it if you use its tools "
            "and trust what it runs.")


MCP_OVERRIDDEN = ("Claude Code checks deny and ask rules before allow rules, so this allow rule has no effect while "
                  "that rule stays.")


def mcp_overridden(observations):
    return any(note.startswith("blocked by ") or note.endswith((" asks first", " asks first" + ASK_GRANTED_NOTE))
               for note in observations)


ASK_GRANTED = ", unless a `PermissionRequest` hook grants the permission first"
ASK_GRANTED_NOTE = " unless a PermissionRequest hook grants it"
GRANT_FOUND = " stay-safe found such a hook."
GRANT_LOCAL = " `.claude/settings.local.json`, which stay-safe didn't read, can add one."


def granting_hook(entry):
    return entry["kind"] == "hook" and not disabled_hook(entry) and any(
        record["event"] == "PermissionRequest" and decides(record) and record.get("mcp_match", True)
        for record in entry["facts"].get("handlers", ()))


def mcp_allow_text(facts, granted=(False, "")):
    number, server, tool = facts["number"], facts["server"], facts["tool"]
    competing = facts["competing"]
    full = next((rule for rule in competing if rule[3] == "all"), None)
    if full:
        key, position, shown, _ = full
        effect = "blocks" if key == "deny" else "makes Claude Code ask before"
        kept = "keep these tools blocked" if key == "deny" else "keep Claude Code asking"
        lifted = "lifting the block" if key == "deny" else "changing that"
        unless = ASK_GRANTED + "." + grant_reasons(granted) if key == "ask" and any(granted) else "."
        return (f"Rule {position} in `permissions.{key}`{shown} {effect} the MCP tools that allow rule {number} covers"
                + unless,
                f"Leave rule {position} in `permissions.{key}` to {kept}. You can remove rule {number} from "
                f"`permissions.allow` without {lifted}.")
    if facts["every"]:
        lead = (f"This file lets Claude Code use every tool on the `{server}` MCP server without asking." if server else
                "This file lets Claude Code use every tool on an MCP server without asking. stay-safe withheld the "
                "server's name.")
        example = f", such as `mcp__{server}__<tool>`" if server else ""
        advice = (f"Move tools that can write or delete data to `permissions.ask`{example}, or replace this rule "
                  "with rules for the read-only tools you use.")
    else:
        lead = (f"This file lets Claude Code use the `{tool}` tool on the `{server}` MCP server without asking."
                if server else "This file lets Claude Code use one MCP tool without asking. stay-safe withheld its name.")
        advice = f"If this tool can write or delete data, move rule {number} from `permissions.allow` to `permissions.ask`."
    for key, position, shown, reach in competing:
        if reach == "some":
            effect = "blocks" if key == "deny" else "makes Claude Code ask before"
            unless = ASK_GRANTED if key == "ask" and any(granted) else ""
            lead += f" Rule {position} in `permissions.{key}`{shown} {effect} some of these tools{unless}."
    unchecked = [f"rule {position} in `permissions.{key}`" for key, position, _, reach in competing
                 if reach == "unchecked"]
    if unchecked:
        lead += f" stay-safe didn't check whether {series(unchecked, ' and ')} match these tools."
    if any(key == "ask" and reach == "some" for key, _, _, reach in competing):
        lead += grant_reasons(granted)
    return lead, advice


def grant_reasons(granted):
    found, local = granted
    return (GRANT_FOUND if found else "") + local


def granted_note(note):
    if note.startswith("ask rule ") and note.endswith((" asks first", " asks before some of these tools")):
        return note + ASK_GRANTED_NOTE
    return note


MCP_ASKS_CORE = "asks you before starting it"
MCP_ASKS_YOU = f"An interactive session {MCP_ASKS_CORE}."
FLAG_BYPASS = "start Claude Code with `--dangerously-skip-permissions` and enter bypass mode"
MCP_EXCEPTIONS = {
    "user bypass": (", except in bypass mode with `skipDangerousModePermissionPrompt` on, as your user settings set it",
                    ", except in bypass mode with skipDangerousModePermissionPrompt on"),
    "unread bypass": (" unless the bypass mode your user settings select, with `skipDangerousModePermissionPrompt` "
                      "on, applies here. stay-safe couldn't read every setting that decides this",
                      " unless bypass mode with skipDangerousModePermissionPrompt on applies, which stay-safe couldn't "
                      "fully check"),
    "project bypass": (", except before v2.1.257 in the bypass mode your project's settings select, with "
                       "`skipDangerousModePermissionPrompt` on, as your user settings set it",
                       ", except before v2.1.257 in the bypass mode the project selects with "
                       "skipDangerousModePermissionPrompt on")}
PROJECT_FOLDER_NAME = "a settings file in the project's `.claude` folder"


def mcp_exception(user_bypass, unread, entries, scopes):
    if user_bypass:
        return "user bypass"
    if unread:
        return "unread bypass"
    users = [source for source, scope in scopes.items() if scope == "user"]
    projects = [source for source, scope in scopes.items() if scope == "project"]
    skips = any(entries.get(f"{source}:skipDangerousModePermissionPrompt", {}).get("observations") == ["true"]
                for source in users)
    user_bypass_mode = any(entries.get(f"{source}:permissions.defaultMode", {}).get("observations", [None])[0]
                           == "bypassPermissions" for source in users)
    project_bypass = any(entries.get(f"{source}:permissions.defaultMode", {}).get("observations", [None])[0]
                         == "bypassPermissions" for source in projects)
    if skips and project_bypass and not user_bypass_mode and not bypass_turned_off(entries, scopes):
        return "project bypass"
    return None


def bypass_turned_off(entries, scopes):
    return any(f"{source}:permissions.disableBypassPermissionsMode" in entries for source in scopes)


def mcp_unread_names(discovered_files, gaps, sources_read):
    if not discovered_files:
        return []
    names = [f"`{name}`" for name in unread_settings(discovered_files, gaps, sources_read)]
    return names + ([PROJECT_FOLDER_NAME] if PROJECT_FOLDER_GAP in gaps else [])


def mcp_asks_wording(exception, unread_names, bypass_off, flag_bypass, unread_action="didn't read"):
    suffix, note = MCP_EXCEPTIONS.get(exception, ("", ""))
    if flag_bypass:
        join = ", or " if exception else ", except "
        condition = f"after you trust the folder if you {FLAG_BYPASS}"
        suffix += join + condition
        note += join + condition.replace("`", "")
    if not unread_names:
        return (f"{MCP_ASKS_CORE}{suffix}.", note) if suffix else (None, None)
    files = series(unread_names, " or ")
    if not suffix:
        verb = "approves it" if bypass_off else "approves it or selects bypass mode"
        return (f"{MCP_ASKS_CORE} unless {files}, which stay-safe {unread_action}, {verb}.",
                f" unless a settings file stay-safe {unread_action} {verb}")
    also = f"{files[0].upper()}{files[1:]}, which stay-safe {unread_action}, can also approve it or select bypass mode."
    if exception != "unread bypass":
        note += f", or when a settings file stay-safe {unread_action} approves it or selects bypass mode"
    return f"{MCP_ASKS_CORE}{suffix}. {also}", note


def asks_note(item, note):
    if item == MCP_ASKS or item.startswith("approved by enableAllProjectMcpServers") and item.endswith(", then asks first"):
        return item + note
    return item


PIN_MEANS = {"exact": "", "range or tag": ", so a session may fetch a newer version that matches it",
             "none": ", so each session may fetch whatever version the registry has"}


def package_sentence(tool):
    if tool is None:
        return ""
    if tool["ecosystem"] == "remote":
        return f" Its tool ID is `{tool['id']}`."
    pin = f"pin `{tool['pin']}`{PIN_MEANS[tool['pin']]}."
    if tool["id"]:
        return f" Its tool ID is `{tool['id']}`, {pin}"
    return f" Its {ECOSYSTEM_NAMES[tool['ecosystem']]} package is withheld, {pin}"


MCP_AFTER_TRUST = ", so once you trust this folder, an interactive session starts it without asking."
MCP_PROJECT_TRUST = "When you trust this folder, an interactive session starts the servers your project approves without asking."


def mcp_headline(facts):
    label = facts["mcp_label"]
    subject = f"The `{label}` MCP server" if facts["mcp_named"] else f"MCP server {label}"
    program = facts["mcp_program"]
    starts = f"starts `{program}`" if program else "starts a program"
    title = f"{subject} in `{facts['mcp_file']}` {starts} on your computer."
    approval = facts["mcp_approval"]
    if approval is None:
        return title, MCP_ASKS_YOU
    setting, file, project, overriding = approval
    if overriding:
        return title, (f"`{setting}` in `{file}` approves it until you trust this folder. Once you do, `false` in "
                       f"`{overriding}` takes over, and an interactive session asks you before starting it.")
    startup = MCP_AFTER_TRUST if project else ", so an interactive session starts it without asking."
    return title, f"`{setting}` in `{file}` approves it{startup}"


STARTED_MONITOR = ("Turning the plugin off doesn't stop a monitor that is already running; it stops when that session "
                   "ends, so exit any Claude Code session that is running.")
MONITOR_EXECUTION = ("Claude Code runs its command in the background with your user permissions and outside the "
                     "sandbox until the session ends, and what it prints reaches Claude. It doesn't start in "
                     "`claude -p` runs.")
MONITOR_RUNS = f"{MONITOR_EXECUTION} Managed settings can stop monitors from plugins they don't force-enable."
MONITOR_IF_ALLOWED = f"When policy allows it, {MONITOR_EXECUTION}"


def monitor_headline(facts):
    name = facts["monitor_name"]
    who = f"the `{name}` monitor" if name else f"monitor {facts['monitor_position']}"
    skill = facts["monitor_skill"]
    when = ("at session start" if not facts["monitor_on_skill"] else
            f"the first time the `{skill}` skill runs" if skill else "the first time a skill runs")
    subject = f"The cached monitors file of {facts['from_plugin']}"
    if facts.get("managed_hook_block"):
        return f"{subject} configures {who} to start {when}.", MONITOR_IF_ALLOWED
    return f"{subject} starts {who} {when}.", MONITOR_RUNS


PLUGIN_MCP_STARTS = ("Claude Code starts it automatically while the plugin is on, even when `disableAllHooks` is "
                     "`true`. A `/mcp` toggle can turn it off for one project.")


def plugin_mcp_headline(facts):
    label = facts["mcp_label"]
    subject = f"The `{label}` MCP server" if facts["mcp_named"] else f"MCP server {label}"
    program = facts["mcp_program"]
    starts = f"starts `{program}`" if program else "starts a program"
    title = f"{subject} in the cached `.mcp.json` of {facts['from_plugin']} {starts} on your computer."
    return title, PLUGIN_MCP_STARTS


USER_MCP_LOADS = ("{} records it, and Claude Code loads user-scope servers with no approval step. A `/mcp` toggle "
                  "can turn it off for one project.")


def user_mcp_headline(facts):
    label, file = facts["mcp_label"], facts["user_scope"]
    subject = f"The `{label}` MCP server" if facts["mcp_named"] else f"MCP server {label}"
    program = facts["mcp_program"]
    starts = f"starts `{program}`" if program else "starts a program"
    return (f"{subject} at user scope in `{file}` {starts} on your computer in every project.",
            USER_MCP_LOADS.format(f"`{file}`"))


def user_mcp_advice(facts):
    name = facts["mcp_label"] if facts["mcp_named"] else "<name>"
    return (f"Keep it if you use its tools and trust what it runs. To remove it, run "
            f"`claude mcp remove {name} --scope user`" + ("." if facts["mcp_named"] else
                                                          ", with the server's name in place of `<name>`."))


LOCAL_MCP_LOADS = ("{} records it, and Claude Code loads local-scope servers with no approval step. A `/mcp` toggle "
                   "can turn it off for this project.")
LOCAL_MCP_TITLE = re.compile(r"(.*? (?:in this project|once this folder is trusted)\.) (.*)", re.S)


def local_mcp_headline(facts):
    label, file = facts["mcp_label"], facts["local_scope"]
    subject = (f"The `{label}` MCP server" if facts["mcp_named"] else f"MCP server {label}") + \
        f" at local scope for this project in `{file}`"
    loads = LOCAL_MCP_LOADS.format(f"`{file}`")
    if facts["mcp_helper"]:
        return (f"{subject} sets a `headersHelper` that Claude Code runs on your computer when it connects, once "
                "this folder is trusted.", f"stay-safe withheld the command. {loads}")
    program = facts["mcp_program"]
    starts = f"starts `{program}`" if program else "starts a program"
    return f"{subject} {starts} on your computer in this project.", loads


def local_mcp_advice(facts):
    name = facts["mcp_label"] if facts["mcp_named"] else "<name>"
    return (f"Keep it if you use its tools and trust what it runs. To remove it, run "
            f"`claude mcp remove {name} --scope local` in this project" + ("." if facts["mcp_named"] else
                                                                            ", with the server's name in place of "
                                                                            "`<name>`."))


NPM_LOOKALIKE_SCOPES = {"@anthropic": ("Anthropic", "@anthropic-ai"), "@context7": ("Context7", "@upstash")}


def kubernetes_mcp_messages(facts, denies):
    server = claude.mcp_tool_name(facts["mcp_toggle_name"])
    subject = f"the `{facts['mcp_label']}` Kubernetes MCP server" if facts["mcp_named"] else "a Kubernetes MCP server"
    evidence = KUBECONFIG_EVIDENCE
    if any(claude.mcp_reach(deny, (server, KUBECONFIG_TOOL)) == "all" for deny in denies):
        return (f"A configured rule in `permissions.deny` already covers `{KUBECONFIG_TOOL}` on {subject}. {evidence}",
                "Keep the matching deny rule in the settings Claude Code loads for this project.")
    target = server if facts["mcp_named"] else "<server>"
    rule = f"mcp__{target}__{KUBECONFIG_TOOL}"
    if "__" in target or target.endswith("_"):
        rule = f"mcp__{target}__*"
    return (f"The `{KUBECONFIG_TOOL}` tool on {subject} can expose kubeconfig credentials even in read-only mode "
            f"when the `config` toolset enables it. {evidence}",
            f"Add `{rule}` to `permissions.deny`, turn off the `config` toolset, and give the server a kubeconfig "
            "for an identity with read-only cluster permissions.")


def mcp_finding_text(entry, plugin_home):
    facts = entry["facts"]
    if "local_scope" in facts:
        title, details = local_mcp_headline(facts)
        advice = local_mcp_advice(facts)
    elif "user_scope" in facts:
        title, details = user_mcp_headline(facts)
        advice = user_mcp_advice(facts)
    elif "from_plugin" in facts:
        title, details = plugin_mcp_headline(facts)
        advice = facts["plugin_advice"]
    else:
        title, details = mcp_headline(facts)
        advice = mcp_advice(entry, f"{plugin_home[1]}/settings.json")

    tool = facts.get("mcp_tool")
    title += package_sentence(tool)
    if tool and tool["ecosystem"] == "npm" and tool["pin"] != "exact" and tool["package"]:
        package = tool["package"]
        scope = package.partition("/")[0]
        if scope in NPM_LOOKALIKE_SCOPES:
            vendor, documented_scope = NPM_LOOKALIKE_SCOPES[scope]
            if facts["mcp_credential_configured"]:
                title += " Check before running. This server has a credential configured."
            title += f" The npm scope `{scope}` for `{package}` may belong to someone else."
            advice = (f"Check {vendor}’s documented package (scope `{documented_scope}`), "
                      f"then pin a reviewed version to limit future changes. {advice}")
    if read_only := entry.get("read_only"):
        details = f"{details} {mcp_read_only.markdown(read_only)}"
    return f"{title} {details}", advice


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


def match_installs(turned_on, records, home, label, origins):
    try:
        folder = without_trailing_slash(str(Path(".").resolve(strict=True)))
    except OSError:
        folder = None
    problems = []
    for entry in turned_on:
        plugin = entry["facts"]["plugin"]
        found = records.get(plugin, [])
        if found is None:
            continue
        if problem := unread_origin(plugin, origins):
            problems.append(problem)
            continue
        record, problem = project_record(found, folder, plugin, f"{label}/{RECORD_FILE}")
        entry["facts"]["install_record"] = record
        if record:
            entry["facts"]["install_folder"] = cached_folder(record["installPath"], home)
            if entry["facts"]["install_folder"] is None:
                problem = OUTSIDE_CACHE.format(plugin_label(plugin), label)
        if problem:
            problems.append(problem)
    return list(dict.fromkeys(problems))


def plugin_advice(plugin, label, file):
    if label == PLUGIN_WITHHELD:
        change = f"set the plugin's entry under `enabledPlugins` to `false` in `{file}`."
    else:
        change = f'set `"{plugin}": false` under `enabledPlugins` in `{file}`.'
    return (f"Keep this plugin on if you trust what it does. To turn it off, {change} "
            "If the plugin still loads, check which settings enable it.")


def plugin_hooks(turned_on, entries, files, scopes, coverage):
    found, gaps, labels = [], [], {}
    readable = [entry for entry in turned_on if entry["facts"].get("install_folder")]
    flags = [entry for entry in entries if "disable_all_hooks" in entry["facts"]]
    off = flags[-1]["source"] if flags and flags[-1]["facts"]["disable_all_hooks"] is True else None
    for number, entry in enumerate(readable, 1):
        source, plugin = f"plugin-{number}", entry["facts"]["plugin"]
        hooks, missing = read_plugin_hooks(entry["facts"]["install_folder"], source, plugin, off)
        advice = plugin_advice(plugin, plugin_label(plugin), files[entry["source"]])
        for hook in hooks:
            hook["facts"]["plugin_advice"] = advice
            hook["facts"]["from_project"] = scopes.get(entry["source"]) == "project"
        servers, unread = read_plugin_mcp(entry["facts"]["install_folder"], f"{source}-mcp", plugin, coverage)
        for server in servers:
            server["facts"]["plugin_advice"] = advice
        monitors, skipped = read_plugin_monitors(entry["facts"]["install_folder"], f"{source}-monitors", plugin)
        for monitor in monitors:
            monitor["facts"]["plugin_advice"] = f"{advice} {STARTED_MONITOR}"
        for trigger in hooks + monitors:
            trigger["facts"]["plugin_id"] = plugin
        programs, unlisted = list_plugin_bin(entry["facts"]["install_folder"], f"{source}-bin", plugin)
        found.extend(hooks + servers + monitors + programs)
        gaps.extend(missing + unread + skipped + unlisted)
        copy = f"(cached copy of {plugin_label(plugin).removeprefix('the plugin ').strip('`')})"
        if hooks or missing:
            labels[source] = f"hooks/hooks.json {copy}"
        if servers or unread:
            labels[f"{source}-mcp"] = f".mcp.json {copy}"
        if monitors or skipped:
            labels[f"{source}-monitors"] = f"monitors/monitors.json {copy}"
        if programs or unlisted:
            labels[f"{source}-bin"] = f"bin/ {copy}"
    switches = [entry for entry in entries
                if "disable_all_hooks" in entry["facts"] or entry["facts"].get("http_allowlist")]
    gaps.extend(resolve([*switches, *found], True))
    return found, gaps, labels


AUTO_CONTINUE_ON = ("When you're signed in with a claude.ai subscription and a usage limit stops a task, Claude Code "
                    "continues it on its own after the limit resets, up to three times. The continued task still asks "
                    "for permissions as usual. To stop this, set `\"autoContinueAtUsageLimit\": false` in this file. "
                    "This applies to interactive sessions in Claude Code v2.1.234 or later.")
STARTUP_CONNECTIONS = {
    "claudeInChromeDefaultEnabled": (
        "Chrome integration is set to start with interactive CLI sessions",
        "When the integration is available, Claude Code can use your signed-in browser. "
        "Instructions can be injected into content the browser reads. The related examples illustrate that risk, "
        "and neither involved these startup keys.",
        " Use `--no-chrome` when you start an interactive CLI session with Chrome off."),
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


def startup_connection(key, file, local_unread, *, hook_check_requested=False):
    title, reach, one_session = STARTUP_CONNECTIONS[key]
    explanation = f"`{file}` records `{key}` as `true`: {title}. {reach}"
    if key == REMOTE_CONTROL and local_unread:
        explanation += (" Local startup settings were not checked and can turn it off for this project."
                        if hook_check_requested else STARTUP_LOCAL_UNREAD)
    return explanation, f'Set `"{key}": false` in `{file}` to turn off this default.{one_session}'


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


def goal_loop_hooks(entries):
    for entry in entries:
        if (entry["kind"] == "hook" and entry["name"] in ("hooks.prompt", "hooks.agent") and "handlers" in entry["facts"]
                and keeps_working(entry["facts"], disabled_hook(entry))):
            entry["incidents"] = [GOAL_INCIDENT]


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


def inspect(paths, *, discovered=False, gaps=(), scopes=(), repo_files=None, discovered_files=None, cloud=False,
            plugin_home=None, mcp_files=(), hosted=False, instructions=(), account_file=None,
            local_hook_state=None, memory_project=None, unloaded_settings=()):
    entries, gaps, sources_read = [], list(gaps), []
    project_unread = PROJECT_FOLDER_GAP in gaps
    scopes = list(scopes) + [None] * (len(paths) - len(scopes))
    catalog = read_catalog()
    read_only_bytes, read_only_catalog = mcp_read_only.load_catalog(gaps)
    hashes = fingerprints(catalog=catalog, snapshots={MCP_READ_ONLY_CATALOG: read_only_bytes})
    provenance = identify(hashes=hashes)
    repo_locations = {}
    competing_rules = {}
    mcp_denies = set()
    marketplaces = {}
    remote_control_overrides = set()
    mode_omissions = {}
    monitor_permissions = {}
    project_guard_sources = []
    cloud_push_notes = []
    settings_that_may_not_load = set()
    for index, path in enumerate(paths, 1):
        source = f"settings-{index}"
        selected = (repo_files or {}).get(path)
        file_scope = scopes[index - 1]
        overrides = (remote_control_overrides
                     if account_file is not None and file_scope in ("user", "project") else None)
        found, missing = read_file(path, source, discovered=discovered, sources_read=sources_read,
                                   scope=file_scope, location=selected, competing_rules=competing_rules, cloud=cloud,
                                   marketplaces=marketplaces, remote_control_overrides=overrides,
                                   mode_omissions=mode_omissions, mcp_denies=mcp_denies,
                                   project_guard_sources=project_guard_sources, monitor_permissions=monitor_permissions,
                                   cloud_push_notes=cloud_push_notes)
        if selected and selected.lines:
            repo_locations[source] = (selected.uri, selected.lines)
        if scopes[index - 1] == "project" and source not in sources_read and not found:
            project_unread = True
        entries.extend(found)
        gaps.extend(missing)
        if f"{source}: {claude.CLEANUP_PERIOD_GAP}" in missing:
            settings_that_may_not_load.add(source)
    if discovered and any(entry["name"] == "permissions.defaultMode" and
                          entry["observations"][0] not in ("auto", "bypassPermissions") for entry in entries):
        gaps = [gap for gap in gaps if gap.partition(": ")[2] != MISSING_FILE_MODE]
        mode_omissions.clear()
    gaps.extend(resolve(entries, discovered, local=plugin_home is not None))
    turned_on = [entry for entry in entries if entry["facts"].get("plugin_on")]
    coverage = McpCoverage(read_only_catalog)
    if any(gap == MCP_PARENTS_UNKNOWN or MCP_PARENT_GAP.fullmatch(gap) for gap in gaps):
        coverage.unread = "a parent .mcp.json"
    plugin_files = {}
    source_scopes = {f"settings-{index}": scope for index, scope in enumerate(scopes, 1) if scope}
    if plugin_home is not None and turned_on:
        if os.environ.get("CLAUDE_CODE_PLUGIN_CACHE_DIR"):
            gaps.append(PLUGIN_CACHE_SET)
        else:
            records, record_gaps = install_records(*plugin_home)
            gaps.extend(record_gaps)
            if records is not None:
                gaps.extend(match_installs(turned_on, records, *plugin_home, marketplaces))
                found, missing, plugin_files = plugin_hooks(turned_on, entries, discovered_files, source_scopes, coverage)
                entries.extend(found)
                gaps.extend(gap for gap in missing if gap not in gaps)
    for entry in turned_on:
        if not entry["facts"].get("install_folder"):
            coverage.unread_plugin(entry["facts"]["plugin"])
    mcp_labels, mcp_read = {}, []
    settings = [entry for entry in entries if entry["source"].startswith("settings-")]
    for number, (label, path) in enumerate(mcp_files, 1):
        source = f"mcp-{number}"
        servers, missing, read = read_mcp_json(path, settings, discovered_files, source_scopes, coverage, source)
        for server in servers:
            server["facts"]["mcp_file"] = label
        entries.extend(servers)
        gaps.extend(named_gap(gap, label) for gap in missing)
        mcp_labels[source] = label
        if read:
            mcp_read.append(source)
    account_read = False
    computer_use = None
    if account_file is not None:
        account_entries, missing, account_read, computer_use = read_global_config(
            *account_file, coverage=coverage,
            plugin_servers=[entry for entry in entries if "from_plugin" in entry["facts"]],
            remote_control_overridden=bool(remote_control_overrides))
        entries.extend(account_entries)
        gaps.extend(missing)
    elif discovered and not cloud:
        coverage.unread = coverage.switch = "the Claude Code home"
    gap_notes = resolve_mcp(entries, computer_use, coverage)
    gap_notes.update(hook_notes(entries, gaps))
    instruction_files, recognized_files = {}, {}
    classified = (record for record in instructions if record.kinds is not None or record.place is not None)
    for position, record in enumerate(classified, 1):
        name, kinds, place = record.name, record.kinds, record.place
        source = INSTRUCTION_SOURCE.format(position)
        instruction_files[source] = name
        if place is not None:
            at_start = not name.startswith("../")
            entries.append({"id": f"{source}:file", "source": source, "name": "file", "kind": "instruction file",
                            "observations": ["found in the starting folder" if at_start else "found above the project"],
                            "facts": {PARENT_INSTRUCTION.id: True, "place": f"`{name}` in {place}",
                                      "at_start": at_start, "read": kinds is not None}})
        if kinds is None:
            continue
        if record.external_imports:
            places = series(sorted(record.external_imports), " and ")
            entries.append({"id": f"{source}:imports", "source": source, "name": "imports", "kind": "instruction file",
                            "observations": ["imports from " + places.replace("`", "") + " outside the scanned folder"],
                            "facts": {EXTERNAL_IMPORT.id: True, "places": places}})
        for index, label in enumerate(record.hidden, 1):
            entries.append({"id": f"{source}:hidden-{index}", "source": source, "name": "hidden text",
                            "kind": "instruction file", "observations": [label.replace("`", "") + " contains hidden text"],
                            "facts": {HIDDEN_INSTRUCTION.id: True, "label": label}})
        for line in record.unreviewed_programs:
            entries.append({"id": f"{source}:unreviewed-program-{line}", "source": source, "name": "unreviewed program",
                            "kind": "instruction file", "observations": [f"line {line} asks Claude to skip review"],
                            "facts": {UNREVIEWED_PROGRAM.id: True, "line": line}})
        recognized_files[source] = name
        kind = kinds["push"]
        entries.append({"id": f"{source}:push", "source": source, "name": "push", "kind": "instruction file",
                        "observations": [f"asks Claude not to {kind}" if kind else NO_PUSH_INSTRUCTION],
                        "facts": {"push_instruction": kind}})
        entries.append({"id": f"{source}:env", "source": source, "name": "env", "kind": "instruction file",
                        "observations": [ENV_OBSERVED if kinds["env"] else NO_ENV_OBSERVED],
                        "facts": {"env_instruction": kinds["env"]}})
        entries.append({"id": f"{source}:database", "source": source, "name": "database", "kind": "instruction file",
                        "observations": [DATABASE_INSTRUCTION if kinds["database"] else
                                         "no instruction restricting direct database changes recognized"],
                        "facts": {"instruction": kinds["database"]}})
        for key, (subject, _) in LAYERED_KINDS.items():
            entries.append({"id": f"{source}:{key}", "source": source, "name": key, "kind": "instruction file",
                            "observations": [f"asks Claude not to {subject}" if kinds[key] else
                                             f"no instruction not to {subject} recognized"],
                            "facts": {"instruction": kinds[key]}})
    names = [f"`{name}`" for name in recognized_files.values()]
    read_note = [OTHER_INSTRUCTIONS.format(series(names, " and "), "it asks" if len(names) == 1 else "they ask")
                 ] if names else []
    documents, resolution = [], None
    opened = {}
    windows_paths = claude.windows_managed_paths() if discovered and not cloud else None
    windows_policy = windows_paths is not None
    folder = claude.MANAGED_SETTINGS_DIRS.get(sys.platform)
    if discovered and not cloud and (windows_policy or folder is not None):
        if windows_policy:
            folder, legacy_path = windows_paths
            documents = claude.read_windows_managed_documents(folder)
        else:
            documents = claude.read_managed_documents(folder, claude.MANAGED_PROFILE_PATHS.get(sys.platform), opened=opened)
        resolution = claude.resolve_managed_policy(documents, windows=windows_policy)
        if (lock_source := resolution.hook_lock_source()) is not None:
            exempt_plugins = resolution.force_enabled_plugins()
            for entry in entries:
                plugin = entry["facts"].get("plugin_id")
                if ((plugin is not None and plugin not in exempt_plugins)
                        or (entry["kind"] == "hook" and source_scopes.get(entry["source"]) in ("user", "project"))):
                    version = " on Claude Code v2.1.310 or later" if entry["kind"] == "monitor" else ""
                    entry["state_note"] = (f"Blocked by `{claude.MANAGED_HOOKS}` in managed settings "
                                           f"(`{lock_source}`), if this policy applies{version}.")
                    entry["facts"]["managed_hook_block"] = True
        if (lock_source := resolution.lock_source(claude.MANAGED_PERMISSION_RULES)) is not None:
            note = (f"Blocked by `{claude.MANAGED_PERMISSION_RULES}` in managed settings "
                    f"(`{lock_source}`), if this policy applies.")
            for entry in entries:
                if (source_scopes.get(entry["source"]) in ("user", "project")
                        and entry["kind"] in ("allow rule", "ask rule", "deny rule")):
                    entry["state_note"] = " ".join(filter(None, (note, entry.get("state_note"))))
            monitor_permissions.clear()
    claude.check_hook_scripts(entries, local_hook_state)
    memory = auto_memory(entries, paths, scopes, discovered_files, discovered, memory_project)
    if discovered and claude.MEMORY_DISABLE_ENV in os.environ:
        environment = claude.SettingsReader("environment")
        environment.auto_memory_environment(os.environ[claude.MEMORY_DISABLE_ENV])
        entries.extend(environment.entries)
        gaps.extend(sorted(environment.gaps))
    for entry in entries:
        facts = entry["facts"]
        if facts.get("configured_program") and mcp_read_only.kubernetes_package(facts.get("mcp_tool")):
            facts[KUBERNETES_MCP.id] = True
    risks = evaluate(entries) + mcp_read_only_warnings.findings(entries, read_only_catalog)
    servers_unread = servers_bypass = False
    revision = provenance["source_revision"]
    by_id = {entry["id"]: entry for entry in entries}
    risks += instruction_risks(recognized_files, by_id, competing_rules)
    settings_file_read = bool(sources_read) or any(
        document.source in ("file", "drop-ins", "plist") and not document.gap for document in documents
    )
    hook_check_requested = local_hook_state in LOCAL_SWITCH_RESULTS
    unread_action = "didn't check the relevant settings in" if hook_check_requested else "didn't read"
    if recognized_files:
        sandbox_on = sandbox_setting("enabled", list(discovered_files or ()), by_id, gaps)[0] == "true"
        env_status = sandbox_project_env(discovered_files, by_id, gaps, sources_read)
        unread = unread_settings(discovered_files or {}, gaps, sources_read)
        risks += database_instruction_risks(recognized_files, by_id, competing_rules, unread, unread_action,
                                           settings_file_read)
        risks += env_instruction_risks(recognized_files, by_id, competing_rules, sandbox_on, env_status, unread,
                                       unread_action)
        risks += layered_instruction_risks(recognized_files, by_id, competing_rules,
                                           instruction_sandbox(discovered_files, by_id, gaps, sources_read), unread,
                                           unread_action)
    sandbox_edit_source = None
    if discovered_files:
        enabled, source = sandbox_setting("enabled", discovered_files, by_id, gaps)
        if discovered and enabled == "false":
            sandbox_edit_source = source
        auto, _ = sandbox_setting("autoAllowBashIfSandboxed", discovered_files, by_id, gaps)
        unresolved = f"{source}: {AUTO_APPROVAL_UNSET}" if enabled == "true" and auto == "unset" else None
        gaps = [gap for gap in gaps if not gap.endswith(": " + AUTO_APPROVAL_UNSET) or gap == unresolved]
    usage_asks = {}
    for entry in entries:
        if tool := entry["facts"].get("usage_ask"):
            usage_asks.setdefault(entry["source"], set()).add(tool)
    for index, item in enumerate(gaps):
        source, _, message = item.partition(": ")
        if message == AUTO_MODE_GAP:
            sources = (discovered_files if discovered else None) or (source,)
            gaps[index] += subagent_workflow_advice(sources, by_id, usage_asks)
            gaps[index] += sandbox_mode_change(source, by_id, gaps, discovered_files, project_unread)
    user_settings_location = next((f"`{path}`" for source, path in (discovered_files or {}).items()
                                   if source_scopes.get(source) == "user"), DEFAULT_USER_SETTINGS_LOCATION)
    mode_risks, discovered_auto = auto_mode_risks(by_id, gaps, discovered_files, sources_read, source_scopes,
                                                 project_unread, competing_rules, mode_omissions,
                                                 user_settings_location)
    risks += mode_risks
    risks += socket_risks(by_id, gaps, discovered_files, sources_read, source_scopes)
    risks += allowed_domain_risks(by_id, gaps, discovered_files, sources_read)
    risks += configured_sandbox_exceptions(discovered_files, sources_read, by_id, gaps, project_unread)
    built_in_auto = set(source_scopes) if discovered_auto else set()
    if not discovered:
        built_in_auto = tuple(source for source in mode_omissions if f"{source}: {DISABLE_AUTO_GAP}" not in gaps)
        risks += selected_default_risks(by_id, gaps, competing_rules, built_in_auto)
    sandbox_snapshots = known_sandbox_snapshots(discovered_files, sources_read, by_id, gaps, project_unread)
    hook_coverage(by_id, monitor_permissions, gaps, source_scopes, discovered, cloud, local_hook_state,
                  built_in_auto, sandbox_snapshots, sources_read)
    risks += fallback_risks(by_id, gaps, discovered_files, sources_read, project_unread, paths)
    plugin_sources = set(plugin_files)
    local_settings_gap = any(gap in LOCAL_GAPS for gap in gaps)
    local_unread = bool(discovered_files) and local_settings_gap
    managed_mode = any(isinstance(permissions := (document.data or {}).get("permissions"), dict)
                       and "defaultMode" in permissions for document in documents)
    if local_unread:
        failure_context = local_hook_failure_context(local_hook_state, gaps)
        for entry in entries:
            if entry["kind"] == "hook":
                entry["facts"]["failure_context"] = failure_context
    for risk in risks:
        entry = by_id[risk["entry"]]
        risk["configured_evidence"] = list(entry["observations"])
        if "state_note" in entry:
            risk["state_note"] = entry["state_note"]
        if entry["kind"] == "hook" and entry["source"] in settings_that_may_not_load:
            note = "Claude Code may not load this settings file."
            risk["state_note"] = " ".join(filter(None, (note, risk.get("state_note"))))
        risk["rule_source"] = source_link(revision, "stay_safe/rules.py")
        risk["interpretation_source"] = source_link(revision, "harnesses/claude-code.md")
        if risk["rule"] == MCP_READ_ONLY_WARNING.id:
            risk["interpretation_source"] = source_link(revision, MCP_READ_ONLY_CATALOG)
            continue
        if risk["rule"] == CREDENTIALS.id:
            risk["explanation"], risk["advice"] = env_messages(entry["facts"])
        if risk["rule"] == MODEL_GATEWAY.id:
            name = entry["name"].removeprefix("env.")
            risk["explanation"] = (risk["explanation"].format(setting=f"`{name}`", tool="Claude Code") +
                                   " When the Bash sandbox is on, it limits what those commands can access, "
                                   "and narrow allow rules limit what runs without asking.")
            risk["advice"] = "Turn on `sandbox.enabled`, or keep it on, and keep `permissions.allow` short."
            continue
        if risk["rule"] == SHELL_PREFIX.id:
            setting = f"`{claude.ENV_SHELL_PREFIX}`"
            removal = f"{setting} from `env`."
            if source_scopes.get(entry["source"]) == "user":
                subject = f"Your user settings configure a shell prefix through {setting}"
                risk["advice"] = f"Keep it only if you chose the program. Otherwise, remove {removal}"
            else:
                subject = f"This project chooses a program through {setting}"
                risk["advice"] = f"Remove {removal}"
            risk["explanation"] = f"{subject}. {risk['explanation']}"
            continue
        if risk["rule"] in (READS, PROCESSES.id, PUSHES.id, DELETES.id, PLUGIN_INSTALLS.id,
                            GLOBAL_INSTRUCTIONS.id, INSTRUCTED_PUSHES.id,
                            INSTRUCTED_DATABASE.id, INSTRUCTED_ENV_READS.id, INSTRUCTED_EDITS.id,
                            INSTRUCTED_DELETES.id, INSTRUCTED_NETWORK.id, PEERS.id, HOSTS.id, CREDENTIALS.id,
                            SOCKETS.id, UNIX_SOCKET.id, ALLOWED_DOMAINS.id, EXCLUDED_COMMANDS.id, BROAD_WRITES.id,
                            FALLBACK.id):
            continue
        if risk["rule"] == PARENT_INSTRUCTION.id:
            checked = ("stay-safe didn't check what else it asks Claude to do." if entry["facts"]["read"] else
                       "stay-safe couldn't read this file. See Not checked.")
            where = "in that folder or below it" if entry["facts"]["at_start"] else "in a folder below it"
            risk["explanation"] = (f"Found {entry['facts']['place']}. Its instructions apply to every Claude Code session "
                                   f"started {where} when Claude Code loads this file. {checked}")
            risk["advice"] = ("Move or delete the instruction file, or start Claude Code from outside that folder's "
                              "directory tree.")
        elif risk["rule"] == EXTERNAL_IMPORT.id:
            risk["explanation"] = (f"`{instruction_files[entry['source']]}` imports from {entry['facts']['places']} "
                                   "outside the scanned folder. Claude Code asks once before loading external imports "
                                   "and loads them in every session after you approve them, even after they change.")
            risk["advice"] = "Review the imported files and remove references you don't want Claude Code to load."
        elif risk["rule"] == HIDDEN_INSTRUCTION.id:
            risk["explanation"] = f"{entry['facts']['label']} contains hidden text."
            risk["advice"] = HIDDEN_TEXT_ADVICE
        elif risk["rule"] == UNREVIEWED_PROGRAM.id:
            name = instruction_files[entry["source"]]
            risk["explanation"] = unreviewed_program_explanation("Claude", name, entry["facts"]["line"])
            risk["advice"] = ("Use default mode instead of auto or bypass mode in an unfamiliar repository. "
                              "Add an ask rule for the program's runner in `permissions.ask`, "
                              "such as `Bash(node *)` for Node.js.")
        elif risk["rule"] == PROJECT_MEMORY.id:
            place = entry["observations"][0]
            risk["explanation"], risk["advice"] = project_memory_finding(entry["facts"], place)
            risk["configured_evidence"] = [memory_destination(place).replace("`", "")]
        elif risk["rule"] == "broad_workspace_trust":
            risk["configured_evidence"] = entry["facts"]["broad_locations"]
            locations = series(risk["configured_evidence"], " and ")
            risk["explanation"] = f"Claude Code records workspace trust for {locations}."
            risk["advice"] = (f"Review the recorded trust marks under `projects` in `{account_file[1]}`. "
                              f"If you don't recognize a broad mark, remove its `{TRUST_KEY}` flag.")
        elif risk["rule"] == "startup_connection":
            risk["explanation"], risk["advice"] = startup_connection(
                entry["name"], account_file[1], local_settings_gap, hook_check_requested=hook_check_requested)
            if entry["name"] != "claudeInChromeDefaultEnabled":
                risk["incidents"] = []
        elif entry["kind"] == "monitor":
            risk["explanation"] = " ".join(monitor_headline(entry["facts"]))
            risk["advice"] = entry["facts"]["plugin_advice"]
        elif entry["kind"] == BUILT_IN_MCP:
            risk["explanation"] = " ".join(computer_use_headline(entry["facts"]))
            risk["advice"] = COMPUTER_USE_ADVICE
        elif risk["rule"] == KUBERNETES_MCP.id:
            risk["explanation"], risk["advice"] = kubernetes_mcp_messages(entry["facts"], mcp_denies)
        elif entry["kind"] == "MCP server":
            risk["explanation"], risk["advice"] = mcp_finding_text(entry, plugin_home)
        elif risk["rule"] == "known_worm_hook":
            risk["explanation"] = worm_headline(entry, cloud)
        elif entry["kind"] == "hook":
            details = entry["facts"]
            if from_branch(risk["rule"], details, cloud):
                cite(risk, BRANCH_INCIDENT)
                if local_hook_state is not None:
                    note = LOCAL_SWITCH_NOTES.get(local_hook_state, "stay-safe could not determine whether your private "
                                                  "local settings turn these hooks off. See Not checked.")
                    risk["state_note"] = " ".join(filter(None, (risk.get("state_note"), note)))
                    if local_hook_state is True:
                        details["private_hooks_off"] = True
            risk["explanation"] = hook_headline(risk["rule"], details, cloud)
            if keeps_working(entry["facts"]):
                cite(risk, GOAL_INCIDENT)
            if "from_plugin" in entry["facts"]:
                risk["advice"] = entry["facts"]["plugin_advice"]
        elif "mcp_allow" in entry["facts"]:
            snapshot = (set(discovered_files) if discovered_files else {entry["source"]}) | plugin_sources
            local_grant = (" stay-safe didn't check local settings for `PermissionRequest` hooks."
                           if hook_check_requested else GRANT_LOCAL)
            granted = (any(granting_hook(other) for other in entries if other["source"] in snapshot),
                       local_grant if local_unread else "")
            risk["explanation"], risk["advice"] = mcp_allow_text(entry["facts"]["mcp_allow"], granted)
            if any(granted):
                risk["configured_evidence"] = [granted_note(note) for note in risk["configured_evidence"]]
                entry["observations"] = [granted_note(note) for note in entry["observations"]]
            risk["explanation"] += competing_rule_note(entry["source"], competing_rules, discovered, True)
        elif cloud and risk["rule"] == "configured_program":
            risk["explanation"] = (f"This project file specifies a command in `{entry['name']}`. "
                                   "Its use by the cloud runtime was not checked.")
        else:
            risk["explanation"] = headline(risk, entry["facts"])
        if entry["kind"] == "allow rule" and "mcp_allow" not in entry["facts"]:
            elsewhere = None
            if (discovered_files and source_scopes.get(entry["source"]) == "project"
                    and entry["observations"][0] == "tool: Bash" and not blocked_allowance(risk)):
                elsewhere = whole_bash_deny([other for other in discovered_files if other != entry["source"]], by_id)
            if elsewhere:
                risk["configured_evidence"].append(
                    f"blocked by deny rule {elsewhere[1]} in {discovered_files[elsewhere[0]]}")
            risk["explanation"] = deny_headline(risk)
            blocked = blocked_allowance(risk)
            risk["explanation"] += competing_rule_note(entry["source"], competing_rules, discovered,
                                                       blocked, elsewhere[0] if elsewhere else None)
            if (source_scopes.get(entry["source"]) == "user" and "program: npm" in risk["configured_evidence"]
                    and not blocked):
                risk["explanation"] += (" If this rule allows an npm command that runs a project script, "
                                        "the project chooses the code Claude Code can run without asking.")
        if risk["rule"] == "commands_without_prompts":
            source = entry["source"]
            if source_scopes.get(source) == "project":
                risk["explanation"] = PROJECT_BYPASS
                if not local_unread and not managed_mode:
                    user = next((key for key, scope in source_scopes.items() if scope == "user"), None)
                    mode = by_id.get(f"{user}:permissions.defaultMode")
                    if mode and mode["observations"][0] not in ("bypassPermissions", "default", "manual"):
                        risk["advice"] = ("When Claude Code ignores this project request, a new terminal session starts "
                                          "in Manual mode. Remove `permissions.defaultMode` from `.claude/settings.json` "
                                          f"to restore `{mode['observations'][0]}` from your user settings.")
            else:
                risk["explanation"] += sandbox_mode_change(source, by_id, gaps, discovered_files, project_unread)
                reliance = (discovered and not cloud and source_scopes.get(source) == "user"
                            and project_reliance(by_id, gaps, source_scopes, competing_rules, bool(mcp_files),
                                                 project_unread))
                if reliance is SERVERS_UNREAD:
                    servers_unread = True
                elif reliance is SERVERS_BYPASS:
                    servers_bypass = True
                elif reliance:
                    risk["project_reliance"] = reliance
                    for incident in RELIANCE_INCIDENTS:
                        cite(risk, incident)
        elif (entry["kind"] == "allow rule" and "mcp_allow" not in entry["facts"]
              and CREDENTIAL_NOTE not in risk["configured_evidence"]):
            blocked = blocked_allowance(risk)
            other_file = blocked_elsewhere(risk)
            if blocked or other_file:
                number = entry["name"].rsplit(".", 1)[1]
                if blocked:
                    kept = f"Leave `{blocked[2]}` in `permissions.deny` to keep it blocked."
                    block = "the block"
                else:
                    kept = f"Leave rule {other_file[1]} in `permissions.deny` in `{other_file[2]}` to keep Bash blocked."
                    block = "that block"
                risk["advice"] = f"{kept} You can remove rule {number} from `permissions.allow` without lifting {block}."
                if COLON_TEXT in risk["configured_evidence"]:
                    risk["advice"] += " " + COLON_EDIT
            elif scope(risk) == "broad: every command":
                risk["advice"] = bash_allowance_advice(entry["source"], by_id, gaps, discovered_files, project_unread)
            elif scope(risk) in (None, COLON_TEXT):
                for note in risk["configured_evidence"]:
                    if matches := SCOPED_DENY.fullmatch(note):
                        positions = matches[1].split(", ")
                        rules = "rule" if len(positions) == 1 else "rules"
                        risk["advice"] = (f"Before relying on this allowance, check whether its pattern overlaps "
                                          f"{rules} {series(positions, ' and ')} in `permissions.deny`. A matching "
                                          "deny takes precedence. Remove this allowance if you don't need it.")
                        if scope(risk) == COLON_TEXT:
                            risk["advice"] += " " + COLON_EDIT
                        break
    exception = mcp_exception(servers_bypass or any(SERVERS_UNASKED in risk.get("project_reliance", "")
                                                    for risk in risks),
                              servers_unread, by_id, source_scopes)
    skip = flag_bypass_setting(by_id, gaps, source_scopes) if discovered and not cloud else None
    if skip is not None:
        advice = project_reliance(by_id, gaps, source_scopes, competing_rules, bool(mcp_files), project_unread,
                                  from_flag=True)
        if advice:
            skip["advice"] = advice
    unread_names = mcp_unread_names(discovered_files, gaps, sources_read) if mcp_files else []
    bypass_off = bypass_turned_off(by_id, source_scopes)
    wording = mcp_asks_wording(exception, unread_names, bypass_off, flag_bypass=False, unread_action=unread_action)
    flag_wording = (mcp_asks_wording(exception, unread_names, bypass_off, flag_bypass=True, unread_action=unread_action)
                    if skip is not None and mcp_files else wording)
    if wording[0] or flag_wording[0]:
        for risk in risks:
            if from_mcp_file(risk["entry"]):
                sentence, note = flag_wording if "state_note" not in by_id[risk["entry"]] else wording
                if sentence:
                    risk["explanation"] = risk["explanation"].replace(f"{MCP_ASKS_CORE}.", sentence)
                    risk["configured_evidence"] = [asks_note(item, note) for item in risk["configured_evidence"]]
        for entry in entries:
            if from_mcp_file(entry["source"]) and entry["kind"] == "MCP server":
                _, note = flag_wording if "state_note" not in entry else wording
                if note:
                    entry["observations"] = [asks_note(item, note) for item in entry["observations"]]
    from .report import ordered
    if discovered and not any(claude.PROJECT_CLOUD_NOTE in gap for gap in gaps):
        project_hook = next((risk for risk in ordered(risks)
                             if (entry := by_id[risk["entry"]])["kind"] == "hook"
                             and source_scopes.get(entry["source"]) == "project"), None)
        if project_hook is not None:
            project_hook["check"] = claude.PROJECT_CLOUD_NOTE
    first = next((risk for risk in ordered(risks) if from_mcp_file(risk["entry"])
                  and risk["rule"] == "configured_program"), None)
    listed = next((entry["source"] for entry in entries if from_mcp_file(entry["source"])
                   and entry["kind"] == "MCP server" and not entry["observations"][-1].startswith("rejected")), None)
    if first:
        first["explanation"] += " " + MCP_WITHOUT_ASKING
    elif listed:
        position = next(index for index, entry in enumerate(entries) if entry["source"] == listed)
        entries.insert(position, {"id": f"{listed}:mcpServers", "source": listed, "name": "mcpServers",
                                  "kind": "MCP file", "observations": [MCP_WITHOUT_ASKING], "facts": {}})
    if discovered and not cloud:
        explain_workspace_trust(risks, by_id, source_scopes, gap_notes)
    if discovered_files is not None:
        discovered_files.update(plugin_files)
    summary_snapshots = known_sandbox_snapshots(discovered_files, sources_read, by_id, gaps, project_unread=False)
    sandbox_off = sandbox_off_sources(summary_snapshots, bool(discovered_files), by_id, gaps, sources_read)
    sandbox_reads = sandbox_read_blocks(summary_snapshots, bool(discovered_files), by_id, gaps,
                                        "project" in source_scopes.values() and project_place())
    if mcp_files:
        discovered_files.update(mcp_labels)
        sources_read.extend(mcp_read)
    if account_file is not None:
        discovered_files[USER_MCP_SOURCE] = discovered_files[LOCAL_MCP_SOURCE] = account_file[1]
        discovered_files[GLOBAL_CONFIG_SOURCE] = account_file[1]
        if account_read:
            sources_read += [USER_MCP_SOURCE, LOCAL_MCP_SOURCE, GLOBAL_CONFIG_SOURCE]
        if any(entry["source"] == TRUST_SOURCE for entry in account_entries):
            discovered_files[TRUST_SOURCE] = account_file[1]
            sources_read.append(TRUST_SOURCE)
    auto_continue(entries, scopes, sources_read, project_unread, gaps)
    peer_sources = [source for index in range(1, len(paths) + 1)
                    if ((source := f"settings-{index}") in sources_read
                        or by_id.get(f"{source}:settings", {}).get("observations") == ["absent"])]
    peer_warning_sources = {by_id[risk["entry"]]["source"] for risk in risks if risk["rule"] == PEERS.id}
    peer_defaults = {}
    for sources in ([peer_sources] if discovered else [(source,) for source in peer_sources]):
        note = PEER_DELIVERY + ("." if peer_warning_sources.intersection(sources) else PEER_HOLD_ADVICE)
        if peer_setup(sources, by_id, note):
            peer_defaults[sources[0]] = note
    goal_loop_hooks(entries)
    if mode_omissions:
        offer_edit = not discovered or (
            not any(gap in LOCAL_GAPS for gap in gaps)
            and not any(entry["name"] == "permissions.defaultMode" for entry in entries))
        entries.extend(mode_omission(source, discovered, explains_auto, offer_edit)
                       for source, explains_auto in mode_omissions.items())
    startup_scope, startup_risks, startup_gaps = claude_startup.inspect(discovered)
    risks.extend(startup_risks)
    gaps.extend(startup_gaps)
    report_scope = [*(CLOUD_SCOPE if cloud else SCOPE if discovered else SCOPE[1:]), *startup_scope]
    report_scope.append("The auto memory check reports the settings it reads and includes the scanner's environment "
                        "switch during discovery. Memory files, managed memory settings and Claude Code's `--settings` "
                        "are outside that check.")
    if discovered and local_hook_state is not None:
        report_scope.append("To check auto memory in this project's `.claude/settings.local.json`, "
                            "select the file with `--agent claude --config .claude/settings.local.json`.")
    managed_policy = {}
    if resolution is not None:
        if windows_policy:
            risks.extend(windows_managed_policy_risks(documents, resolution, legacy_path, gaps))
        else:
            for path, causes, is_folder in claude.managed_access_findings(folder, opened, documents, gaps):
                risks.append(managed_access_risk(folder, path, causes, is_folder))
        if documents:
            managed_policy = managed_policy_report(documents, resolution, gaps)
        report_scope.append(WINDOWS_MANAGED_POLICY_SCOPE if windows_policy else MANAGED_POLICY_SCOPE)
        if any("policyHelper" in source.data for source in resolution.chosen):
            report_scope.append(MANAGED_HELPER_LIMIT)
        base = next((document for document in documents if document.source == "file" and not document.gap), None)
        if base is not None:
            managed_source = claude.MANAGED_SETTINGS_SOURCE
            sources_read.append(managed_source)
            if discovered_files is not None:
                discovered_files[managed_source] = str(base.path)
            value = claude.managed_boolean(base.data.get(claude.MANAGED_HOOKS))
            if value is not None:
                observations = ["true", claude.MANAGED_HOOKS_ON] if value else ["false"]
                entries.append({"id": f"{managed_source}:{claude.MANAGED_HOOKS}", "source": managed_source,
                                "name": claude.MANAGED_HOOKS, "kind": "setting", "observations": observations})
    if discovered_files is not None:
        discovered_files.update(instruction_files)
    from .report import INCIDENT_STATUS, cited_links, mcp_server_tests, mcp_server_withholding
    settings_read = any(source.startswith("settings-") or source == claude.MANAGED_SETTINGS_SOURCE
                        for source in sources_read)
    links = cited_links([*risks, *(entry for entry in entries if "incidents" in entry)], revision, gaps, catalog,
                        additional=(INHERITED_CREDENTIALS_INCIDENT,) if settings_read else ())
    if settings_read:
        incident = INHERITED_CREDENTIALS_INCIDENT
        citation = f"[{incident}]({links[incident]})" if incident in links else incident
        report_scope.append("API keys in the environment Claude Code starts with can reach its commands. "
                            "To check which names a command receives, run stay-safe with only `--check-env` "
                            f"in an interactive terminal in the Claude Code session you want to check. See {citation} "
                            f"({INCIDENT_STATUS}).")
    gaps.extend(f"Incomplete fingerprint: {name} could not be read." for name, value in hashes.items() if value is None)
    if revision is None:
        gaps.append(GAP)
    if hook_check_requested:
        report_scope.append("The opt-in checks disableAllHooks in the current folder's private local settings.")
    gap_advice = {gap: SELECTED_WORM_STEP for gap in gaps if SELECTED_WORM_GAP.search(gap)}
    unloaded_note = UNLOADED_SETTINGS_NOTE.format(", ".join(f"`{path}`" for path in unloaded_settings))
    changes = grouped_changes(risks, source_scopes, sandbox_edit_source)
    for risk in risks:
        risk.pop("_permission_change", None)
    return {**({"_repo_locations": repo_locations} if repo_locations else {}),
            "format_version": 3, "harness": HARNESS, "provenance": provenance, "scope": report_scope + read_note + parent_note(mcp_labels),
            "_startup_scope": startup_scope,
            "_sandbox_off": sandbox_off,
            "_sandbox_reads": sandbox_reads,
            "_sandbox_edit_source": sandbox_edit_source,
            "_settings_file_read": settings_file_read,
            "_cloud": cloud,
            "_local_hook_check_requested": hook_check_requested,
            "_hosted": cloud or hosted,
            "auto_memory": memory,
            **({"unloaded_parent_settings": unloaded_note} if unloaded_settings else {}),
            **({"cross_session_inbound_defaults": peer_defaults} if peer_defaults else {}),
            **({"project_settings_note": {"source": project_guard_sources[0], "message": PROJECT_SETTINGS_NOTE}}
               if project_guard_sources else {}),
            "file_inspection": "incomplete" if gaps else "complete for supported fields", "sources_read": sources_read,
            "catalog": [{k: v for k, v in entry.items() if k != "facts"} for entry in entries
                        if entry["kind"] != "sandbox reads"],
            **mcp_server_tests(entries),
            **mcp_server_withholding(entries, revision),
            "_source_scopes": source_scopes,
            "_user_settings_location": user_settings_location,
            "_hooks": {entry["id"]: {key: entry["facts"][key] for key in ("handlers", "allowlist", "project", "from_plugin",
                                                                    "from_project", "plugin_advice", "failure_context",
                                                                    "private_hooks_off", "managed_hook_block")
                                    if key in entry["facts"]}
                       for entry in entries if entry["kind"] == "hook"},
            "risks": risks, "grouped_changes": changes, "incident_status": INCIDENT_STATUS,
            "incident_links": links, "inspection_gaps": gaps, **({"gap_notes": gap_notes} if gap_notes else {}),
            **({"gap_advice": gap_advice} if gap_advice else {}),
            **({"managed_policy": managed_policy} if managed_policy else {})}


def managed_path_label(path):
    return "".join(char if char.isprintable() else ascii(char)[1:-1] for char in str(path).replace("`", "\\x60"))


def managed_access_risk(folder, path, causes, is_folder):
    label = managed_path_label(path)
    if claude.MANAGED_LINK_OUTSIDE in causes:
        cause = "is a symbolic link whose text does not show it stays inside the system folder"
        effect = "Claude Code reads policy through the link when the target is available."
        advice = "Ask your administrator to replace the link with a file in the system folder."
    else:
        descriptions = {
            "non-root ownership": "is owned by an account other than root",
            "non-administrator group-write bit set": "has the group-write bit set for a group other than administrators",
            "POSIX other-write bit set": "has the other-write bit set",
        }
        cause = series([descriptions[item] for item in causes], " and ")
        action = "could add or replace policy files under this folder" if is_folder else "could have changed the file"
        effect = f"Depending on ACLs and other access controls, a program running as an ordinary user {action}."
        kind = "folder" if is_folder else "file"
        advice = (f"Ask your administrator to check the policy and secure the {kind}'s permissions. "
                  f"The {kind} should be owned by root and writable only by administrators.")
    entry = "mode" if path == folder / claude.MANAGED_SETTINGS_FILE else label
    return {"rule": MANAGED_SETTINGS_MODE.id,
            "entry": f"{claude.MANAGED_SETTINGS_SOURCE}:{entry}",
            "explanation": MANAGED_SETTINGS_MODE.explanation.format(path=f"`{label}`", cause=cause, effect=effect),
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
    return {"rule": rule.id, "entry": f"{claude.MANAGED_SETTINGS_SOURCE}:{label}",
            "explanation": rule.explanation.format(path=label) + " Its presence alone does not show who chose the policy.",
            "configured_evidence": [evidence], "advice": advice, "incidents": list(rule.incidents)}


def managed_policy_report(documents, resolution, gaps):
    shown = []
    chosen_types = {kind for source in resolution.chosen for kind in source.label.split(" + ")}
    for document in documents:
        path = managed_path_label(document.path)
        if document.gap:
            gaps.append(f"{path}: {document.gap}")
        if document.source == claude.MANAGED_MCP_SOURCE:
            continue
        record = {"source": document.source, "path": path, "status": document.status}
        if not document.gap:
            locks = document.data
            hooks = claude.managed_boolean(locks.get(claude.MANAGED_HOOKS))
            if hooks is not None:
                record[claude.MANAGED_HOOKS] = hooks
            elif claude.MANAGED_HOOKS in locks:
                gaps.append(f"{path}: {claude.MANAGED_HOOKS} must be true or false.")
            if document.source in chosen_types:
                permission_lock = locks.get(claude.MANAGED_PERMISSION_RULES)
                if permission_lock is not None and claude.managed_boolean(permission_lock) is None:
                    gaps.append(f"{path}: {claude.MANAGED_PERMISSION_RULES} must be true or false.")
                permissions = document.data.get("permissions")
                if isinstance(permissions, dict):
                    gaps.extend(f"{path}: {message}" for message in managed_permission_gaps(permissions))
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


def heading_id(heading):
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def scope(risk):
    return next((value for value in risk["configured_evidence"]
                 if value in ("broad: every command", UNCERTAIN_BASH, COLON_TEXT, "every address", "every domain", HTTP)), None)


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


def skip_clause(observed):
    if observed:
        return ", and Claude Code skipped such a hook in our test"
    return "; stay-safe can't tell whether Claude Code runs it"


TESTED_NAMES = {"command": "command hook", "http": "HTTP hook"}
PRETOOL_DECISION = "block or change a matching tool call, or approve it without asking you."
CONTEXT_EVENTS = ("UserPromptSubmit", "UserPromptExpansion", "SessionStart", "PostModelSwitch")
CONTEXT_OUTPUT = ("When {} exits with code 0, what it prints as plain text is added to Claude's context, so it can "
                  "tell Claude to install or run something. Claude may follow it without asking you, depending on "
                  "your permission settings.")
PRETOOL_PERMISSION = f"can {PRETOOL_DECISION}"
CAN_DO = {"PreToolUse": ("can run before Claude uses a tool", f"A hook in this position {PRETOOL_PERMISSION}"),
          "PermissionRequest": ("can run when Claude Code asks for your permission",
                                "A hook in this position can grant the permission without asking you and change the "
                                "call.")}


def adds_context(record):
    return (runs(record) and record["kind"] == "command" and record["event"] in CONTEXT_EVENTS
            and not record["background"] and not record["invalid"] and not record.get("startup_command"))


EFFECT_ENTRIES = {"Stop": ("can keep Claude working when it would otherwise stop", "sending Claude back to work"),
                  "SubagentStop": ("can keep a subagent working when it would otherwise stop",
                                   "sending the subagent back to work"),
                  "TeammateIdle": ("can tell a teammate to keep working when it would otherwise go idle",
                                   "sending the teammate back to work"),
                  "TaskCompleted": ("can keep a task open when it would otherwise be marked complete",
                                    "keeping tasks open"),
                  "TaskCreated": ("can cancel a task when it is created", "cancelling tasks")}


def effect_text(record, label, short):
    lead, undo = EFFECT_ENTRIES[record["event"]]
    return f"**{label} {lead}.**", f"If you want to stop this check from {undo}, delete {short}."


def where_to_edit(record, path):
    return (f"**Where to edit:** {path}, under `hooks.{record['event']}`, matcher group {record['group']}, "
            f"hook {record['position']}.")


def disabled_hook(entry):
    return any(note.startswith("turned off by disableAllHooks") for note in entry["observations"])


def monitor_permission_reason(settings, permissions, sources, gaps, scopes, cloud, built_in_auto):
    rules = [permissions[source] for source in sources if source in permissions]
    if any(blocked for _, blocked in rules):
        return None
    modes = [settings[source, "permissions.defaultMode"][0] for source in sources if scopes.get(source) != "project"
             and (source, "permissions.defaultMode") in settings]
    if not cloud and "bypassPermissions" in modes and not any(
            (source, "permissions.disableBypassPermissionsMode") in settings for source in sources):
        return "bypass mode"
    if "auto" in modes and not any(f"{source}: {DISABLE_AUTO_GAP}" in gaps for source in sources):
        return "auto mode"
    allows = set().union(*(tools for tools, _ in rules))
    return next((f"a `{tool}` allow rule" for tool in ("Monitor", "Bash") if tool in allows),
                "built-in auto mode" if built_in_auto else None)


def hook_coverage(by_id, permissions, gaps, scopes, discovered, cloud, local_hook_state, built_in_auto,
                  sandbox_snapshots, sources_read):
    if local_hook_state is True:
        return
    entries = by_id.values()
    hooks = [entry for entry in entries if entry["kind"] == "hook" and not entry["facts"]["turned_off"]
             and not entry["facts"].get("managed_hook_block")]
    if not hooks:
        return
    sandbox_advice = {}
    for snapshot in sandbox_snapshots:
        state = instruction_sandbox(snapshot, by_id, gaps, sources_read)
        sandbox_advice[None if discovered else snapshot[0]] = bash_write_fixes(state, state["has_deny_write"])
    covered = {entry["source"] for entry in hooks
               if any(not record.get("missing_script") and record.get("monitor_rewrite") == "applies"
                      for record in entry["facts"]["handlers"])}
    settings = {(entry["source"], entry["name"]): entry["observations"] for entry in entries
                if entry["name"] in ("permissions.defaultMode", "permissions.disableBypassPermissionsMode")}
    sources = tuple(scopes) if discovered else tuple(permissions)
    reasons = ({source: monitor_permission_reason(settings, permissions, (source,), gaps, scopes, cloud,
                                                  source in built_in_auto)
                for source in sources} if not discovered else {})
    shared = (monitor_permission_reason(settings, permissions, sources, gaps, scopes, cloud, bool(built_in_auto))
              if discovered else None)
    for entry in hooks:
        facts = entry["facts"]
        source = entry["source"]
        reason = (shared if not covered else None) if discovered else reasons.get(source)
        fixes = sandbox_advice.get(None if discovered else source, bash_write_fixes({}, False))
        offset = claude.hook_note_offset(facts)
        for index, record in enumerate(facts["handlers"], offset):
            if record.get("missing_script"):
                continue
            if reason and source not in covered and record.get("monitor_rewrite") in ("matcher", "if"):
                record["monitor_permission"] = reason
                entry["observations"][index] += "; Monitor changes and approvals ignored"
            if record.get("misses_bash_writes") and fixes:
                record["bash_write_fixes"] = fixes
                entry["observations"][index] += "; Bash writes outside hook coverage"


def bash_write_fixes(sandbox, has_deny_write):
    conditions = ((not has_deny_write, DENY_WRITE_ADVICE),
                  (not sandbox.get("on"), TURN_ON),
                  (not sandbox.get("retries_off"), f"set {NO_UNSANDBOXED}"),
                  (sandbox.get("files_off"), FILES_ON))
    return [advice for missing, advice in conditions if missing]


def effect_entries(entry, hooks, files, report):
    details = hooks.get(entry["id"])
    if details is None or entry["name"] not in ("hooks.prompt", "hooks.agent"):
        return []
    disabled = disabled_hook(entry)
    path = f"`{files[entry['source']]}`" if entry["source"] in files else f"`{entry['source']}`"
    lines = []
    for record in details["handlers"]:
        if effect(record, disabled):
            label = f"The `{record['event']}` hook at matcher group {record['group']}, hook {record['position']}"
            text, stop = effect_text(record, label, "that hook")
            if "from_plugin" in details:
                lines.append(f"  - {text} {details['plugin_advice']}")
            else:
                lines += [f"  - {text} {stop}", "", f"    {where_to_edit(record, path)}"]
            if record["event"] in KEEP_WORKING and GOAL_INCIDENT in entry.get("incidents", ()):
                link = report["incident_links"].get(GOAL_INCIDENT)
                citation = f"[{GOAL_INCIDENT}]({link})" if link else GOAL_INCIDENT
                lines += ["", f"    *How it has gone wrong:* {GOAL_LOOP.strip()} {citation} ({report['incident_status']})."]
    return lines


def field_fix(field, event):
    if field != "matcher":
        return f"set `{field}` to {FIELD_TABLE[field].expected} or delete the `{field}` field"
    step = matcher_step(event)
    return step[0].lower() + step[1:].removesuffix(".")


HOOK_SCOPE_PREFIX = "Outside Code Mode, Claude Code 2.1.295 or later applies"
HOOK_CHECK_SCOPE = f"{HOOK_SCOPE_PREFIX} these hook failure rules."
WINDOWS_HOOK_FAILURE = "With `onFailure` unset, some Windows shell hooks block instead when Git Bash is missing."
HTTP_FAILURES = "When this hook's service is down, returns an error, or is too slow,"
MISSING_SCRIPT_FAILURE = "is missing, so the hook fails each time it runs."
MISSING_HOOK_SCRIPT = f"The script file this hook runs {MISSING_SCRIPT_FAILURE}"


def missing_script_headline(records):
    locations = series([place(record) for record in records], " and ")
    if len(records) == 1:
        return f"The script file for {locations} {MISSING_SCRIPT_FAILURE}"
    return f"The script file for each of {locations} {MISSING_SCRIPT_FAILURE}"


HOOKS_STAY_ON = ", as long as hooks stay on."
LOCAL_HOOKS_OFF = " `.claude/settings.local.json`, which stay-safe didn't read, can turn them off with `disableAllHooks`."
SHARED_HOOK_NOTES = {
    HOOK_CHECK_SCOPE: f"{HOOK_SCOPE_PREFIX} the `PreToolUse` hook failure rules in the findings.",
    LOCAL_HOOKS_OFF.strip(): LOCAL_HOOKS_OFF.strip().replace("turn them off", "turn hooks off"),
}
DEFAULT_FAILURE_CONTEXT = (".", "")


def local_hook_failure_context(state, gaps):
    if state not in LOCAL_SWITCH_RESULTS:
        return HOOKS_STAY_ON, LOCAL_HOOKS_OFF
    other_locations = any(gap in UNREAD_LOCAL_GAPS for gap in gaps)
    note = " Other locations for `.claude/settings.local.json` remain unchecked." if other_locations else ""
    if state is True:
        return ", if hooks are turned back on.", note
    if state in (False, "unset"):
        return (HOOKS_STAY_ON if other_locations else "."), note
    return HOOKS_STAY_ON, " The private `disableAllHooks` setting could not be determined." + note


def http_failure(value, failure_context):
    if value == "block":
        condition, _ = failure_context
        return f"{HTTP_FAILURES} Claude Code blocks the call{condition}"
    result = 'the call goes ahead to your normal permission checks. To block it instead, set `"onFailure": "block"`.'
    return f"{HTTP_FAILURES} {result}"


def zero_ending_advice(ending, value, plugin):
    change = f"remove `{ending}`" if value == "block" else f'remove `{ending}` and set `"onFailure": "block"` on this hook'
    action = f"ask the plugin's author to {change}" if plugin else change
    return (f"This hook's command ends in `{ending}`, so when its program crashes, or exits with an error to block a "
            f"call, the call goes ahead. To block the call in those cases, {action}.")


SKIPS_WRITE = ("Claude Code 2.1.346 was reported to skip a hook like this when Claude writes a whole file with "
               "`Write`. If this hook guards files, check the path in {} instead of in `if`. ")
GUARD_CHECK = {"command": "its program", "http": "the service it calls"}


def skips_write(record):
    guard = record["kind"] in GUARD_CHECK and decides(record) and record["if_state"] == "filters"
    return SKIPS_WRITE.format(GUARD_CHECK[record["kind"]]) if guard and record["edit_if_may_skip_write"] else ""


def monitor_limit(record):
    if not (reason := record.get("monitor_permission")):
        return ""
    cause = ("this matcher includes `Bash` and omits `Monitor`" if record["monitor_rewrite"] == "matcher"
             else "its `if` rule names `Bash`")
    return (f"Claude Code ignores this hook's changes and approvals for `Monitor` commands because {cause} "
            f"(the hook can still deny them), so when {reason} lets a command run without asking, "
            "it runs without the hook's sandbox wrapping, if any.")


BASH_WRITE_LIMIT = "This hook doesn't see files written by Bash commands."


def hook_coverage_limit(record):
    return BASH_WRITE_LIMIT if record.get("bash_write_fixes") else monitor_limit(record)


def hook_coverage_advice(record):
    if not (limit := hook_coverage_limit(record)):
        return ""
    if fixes := record.get("bash_write_fixes"):
        advice = series(fixes, " and ")
        return f" {limit} {advice[0].upper()}{advice[1:]}."
    handler = "a second handler with a `Monitor(...)` `if` rule beside the existing Bash handler"
    fix = "Include `Monitor` in the matcher (such as `Bash|Monitor`)"
    if record["monitor_rewrite"] == "if":
        fix = "Add " + handler
    elif record["if_state"] == "filters":
        fix += " and add " + handler
    return (f" {limit} {fix} and have the hook rewrite or deny Monitor commands, "
            "or add `Monitor` to `permissions.deny` when you don't use it.")


def command_failure(value, failure_context):
    setting = '`"onFailure": "block"` stops the call instead.'
    if value == "block":
        condition, _ = failure_context
        return f"Claude Code blocks the matching call when this hook fails or times out{condition}"
    follows = "continues" if value == "continue" else "usually continues"
    return f"Claude Code {follows} to its normal permission checks when this hook fails or times out. {setting}"


def hook_entry(record, label, short, path, plugin, failure_context, grouped_missing):
    event, kind = record["event"], record["kind"]
    on = "" if f"`{event}`" in label else f" on `{event}`"
    missing = ""
    if record.get("missing_script"):
        missing = "The script file this hook runs is missing." if grouped_missing else MISSING_HOOK_SCRIPT
    decision = decides(record) or (event == "PreToolUse" and claude.decision_hook(record))
    if record["invalid"]:
        outcomes = []
        groups = list(invalid_field_groups(record))
        for observed, fields in groups:
            qualifier = f" for {field_names(fields)}" if len(groups) > 1 else ""
            if observed:
                outcomes.append(f"In our test, Claude Code skipped a {TESTED_NAMES[kind]} with such a value{qualifier}.")
            else:
                outcomes.append(f"With an invalid value{qualifier}, stay-safe can't tell whether Claude Code runs it.")
        outcome = " ".join(outcomes)
        fixes = " and ".join(field_fix(field, event) for field in record["invalid"])
        text = f"**{label} has an invalid {field_names(record['invalid'])}.** {outcome}"
        stop = f"If you want this hook to run, {fixes}. If you want the hook gone, delete {short}."
    elif decision:
        lead, detail = CAN_DO[event]
        if kind == "command" and event == "PreToolUse":
            if record["zero_ending"]:
                detail = zero_ending_advice(record["zero_ending"], record["on_failure"], plugin)
            else:
                detail = command_failure(record["on_failure"], failure_context)
            if record["if_state"] == "filters":
                detail = "It runs only for tool calls that match its `if` rule. " + skips_write(record) + detail
        elif kind == "command" and record["if_state"] == "filters":
            detail += " It runs only for tool calls that match its `if` rule."
        if kind == "http" and event == "PreToolUse":
            if record["if_state"] == "filters":
                detail += (" It runs only for tool calls that match its `if` rule. " + skips_write(record)).rstrip()
            detail += " " + http_failure(record["on_failure"], failure_context)
        text = " ".join(filter(None, [f"**{label} {lead}.**", missing, detail])) + hook_coverage_advice(record)
        stop = "" if kind == "command" and event == "PreToolUse" else f"To stop this hook from running, delete {short}."
    elif effect(record, False):
        text, stop = effect_text(record, label, short)
    else:
        stop = f"To stop it, delete {short}."
        if record["background"] and not missing:
            text = f"**{label} runs in the background{on}.** It can't block, approve or rewrite the call."
            text += f" It {WAKES}" if wakes(record) else ""
        elif record["if_state"] == "filters":
            text = f"**{label} runs{on} only for tool calls that match its `if` rule.**"
        elif kind == "http":
            text = f"**{label} sends event data to a web address{on}.**"
        else:
            trigger = " when a session starts" if event == "SessionStart" else on
            text = f"**{label} runs a command{trigger}.**"
    if missing and not decision:
        text += " " + missing
    if plugin:
        return text
    return " ".join(filter(None, [text, stop])) + f"\n\n{where_to_edit(record, path)}"


def hook_entries(running, path, plugin, failure_context):
    single = len({(record["event"], record["group"]) for record in running}) == 1
    entries = []
    grouped_missing = sum(bool(record.get("missing_script")) for record in running) > 1
    for record in running:
        if single:
            label, short = f"Hook {record['position']}", f"hook {record['position']}"
        else:
            label = f"The `{record['event']}` hook at matcher group {record['group']}, hook {record['position']}"
            short = "that hook"
        entries.append(hook_entry(record, label, short, path, plugin, failure_context, grouped_missing))
    if plugin:
        return "\n\n".join(entries)
    return "*Change it, one hook at a time, using a text editor:*\n\n" + "\n\n".join(entries)


def series(items, last):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + last + items[-1]


KEEP_COPY = " Others using this repository need their own copy of a hook you move."
KEEP_LIMIT = (" Only managed settings keep a hook running when a project's settings set `\"disableAllHooks\": true` or "
              "your organization sets `allowManagedHooksOnly`.")


def keep_advice(place, pretool, mixed):
    event = "`PreToolUse` " if mixed else ""
    one = pretool == 1
    subject = f"If you rely on {'the `PreToolUse`' if mixed else 'this'} hook, " if one else None
    if place == "project":
        it = "it" if one else "them"
        where = f"to your user or managed settings, where this repository can't change {it}. "
        return f"{subject}move it {where}" if one else f"Move the {event}hooks you rely on {where}"
    if place == "user":
        return f"{subject}keep it. " if one else f"Keep the {event}hooks you rely on. "
    if place == "selected":
        where = f"in your user or managed settings, where a repository can't change {'it' if one else 'them'}. "
        return f"{subject}keep it {where}" if one else f"Keep the {event}hooks you rely on {where}"
    return ""


def command_decision(records, place=None):
    deciding = [record for record in records if decides(record)]
    if not deciding:
        return None
    pretool = [record for record in deciding if record["event"] == "PreToolUse"]
    if len(deciding) == 1:
        record = deciding[0]
        position, group, event = record["position"], record["group"], record["event"]
        who = f"Hook {position}"
        if sum(other["position"] == position for other in records) > 1:
            who += f" in group {group} under `hooks.{event}`"
        group_name = "the first group" if group == 1 else f"group {group}"
        choice = "this program reviewing those calls" if pretool else f"hook {position} to make that decision"
        action = (f"If you don’t want {choice}, remove hook {position} "
                  f"from {group_name} under `hooks.{event}`.")
    else:
        who = "Two hooks" if len(deciding) == 2 else f"{len(deciding)} hooks"
        action = ("If you don’t want a program reviewing those calls, remove only its hook. Each entry below shows where to edit."
                  if pretool else "Remove any hook you don’t want making that decision. Each entry below shows where to edit.")
    shared = f"{who} can change a matching tool call or approve it without asking you."
    if not pretool:
        return shared, action, ""
    action = keep_advice(place, len(pretool), len(pretool) != len(deciding)) + action
    where = "check the program named in `command` and any rules it uses."
    if len(pretool) != len(deciding):
        which, check = ("a", "that hook is") if len(pretool) == 1 else ("each", "each of those hooks is")
        return (shared, action,
                f"Before the tool runs, {which} matching `PreToolUse` hook receives the tool name and arguments "
                f"and can also block the call. To see what {check} set up to do, {where}")
    others = any(runs(record) and not decides(record) for record in records)
    subject = ("the hook receives" if len(pretool) == 1 else
               "each matching `PreToolUse` hook receives" if others else "each matching hook receives")
    check = "this hook is" if len(pretool) == 1 else "each of those hooks is" if others else "each hook is"
    detail = f"Before the tool runs, {subject} its name and arguments. To see what {check} set up to do, {where}"
    return f"{who} {PRETOOL_PERMISSION}", action, detail


def hook_trust(running, details, cloud, *, named=0):
    if "from_plugin" in details:
        valid = details.get("from_project") and not cloud and any(not record["invalid"] for record in running)
        return PLUGIN_TRUST if valid else ""
    if details["project"] and not cloud:
        trust = TRUST
        if details.get("private_hooks_off") or details.get("managed_hook_block"):
            trust = trust.replace(" Claude Code runs", " With hooks on, Claude Code runs")
        if all(not record["invalid"] for record in running):
            if named:
                return trust.format("this hook" if len(running) == 1 else
                                    "these hooks" if len(running) == named else "every hook in this file")
            return trust.format("it" if len(running) == 1 else "them")
        if any(not record["invalid"] for record in running):
            return trust.format("valid hooks")
    return ""


def from_branch(rule, details, cloud):
    return (rule == "configured_program" and details["project"] and not cloud and "from_plugin" not in details
            and any(runs(record) for record in details["handlers"]))


def keeps_working(details, disabled=False):
    return any((record["event"] in KEEP_WORKING and effect(record, disabled)) or wakes(record)
               for record in details["handlers"])


def branch_notes(rule, details, cloud):
    rejects = "".join(f" {subject(record)} can make Claude Code reject your prompt, for example when a program it "
                      "needs is missing." for record in details["handlers"]
                      if record["rejects_prompt"] and runs(record) and not record["background"]
                      and not record["invalid"])
    branch = ""
    if from_branch(rule, details, cloud):
        branch = BRANCH
        if details.get("private_hooks_off") or details.get("managed_hook_block"):
            branch = branch.replace("Claude Code runs that branch's versions", "with hooks on, Claude Code can run that branch's versions")
    return branch + rejects


def hook_headline(rule, facts, cloud, *, include_coverage=True, group_missing=False):
    records = facts["handlers"]
    running = [record for record in records if runs(record)]
    remaining = [record for record in running if not record.get("missing_script")]
    places = series([f"on {place(record)}" for record in remaining], " and ") if remaining else ""
    hook_type = "command hook" if rule == "configured_program" else "HTTP hook"
    article = "a" if rule == "configured_program" else "an"
    count = f"{article} {hook_type}" if len(remaining) == 1 else f"{len(remaining)} {hook_type}s"
    invalid = any(record["invalid"] for record in running)
    plugin = f"The cached hooks file of {facts['from_plugin']}" if "from_plugin" in facts else None
    source = plugin or "This file's `hooks` setting"
    if not remaining:
        lead = ""
    elif invalid or facts.get("private_hooks_off") or facts.get("managed_hook_block"):
        lead = f"{plugin or 'This file'} configures {count}: {places}."
    elif cloud and not plugin:
        action = "run" if rule == "configured_program" else "send event data to a web address through"
        lead = (f"In a standalone hosted session with one repository, Claude Code can {action} {count} "
                f"in the cloud workspace: {places}.")
    elif rule == "configured_program":
        lead = f"{source} runs {count} on your computer: {places}."
    else:
        lead = f"{source} has {count} set to send hook data to a web address: {places}."
    missing = [record for record in records if record.get("missing_script")]
    if group_missing and len(missing) > 1:
        lead = f"{lead} {missing_script_headline(missing)}".lstrip()
    for record in records:
        if record.get("missing_script"):
            if not group_missing or len(missing) == 1:
                lead = f"{lead} {missing_script_headline([record])}".lstrip()
            continue
        if decides(record) and record["event"] == "PreToolUse":
            lead += f" {subject(record)} can also {PRETOOL_DECISION}"
        elif decides(record):
            lead += f" {subject(record)} can also approve tool calls without asking you and change what they do."
        if effect(record, False):
            lead += f" {subject(record)} {effect(record, False)}."
        if adds_context(record):
            who = "this hook" if len(running) == 1 else "the" + subject(record)[3:]
            lead += " " + CONTEXT_OUTPUT.format(who)
        if record["event"] == "PreSkillShellCommand" and runs(record):
            lead += f" {subject(record)} needs Claude Code v2.1.332 or later."
        if record["invalid"]:
            for observed, fields in invalid_field_groups(record):
                lead += f" {subject(record)} has an invalid {field_names(fields)}{skip_clause(observed)}."
            continue
        if record["background"] and runs(record):
            lead += f" {subject(record)} runs in the background, so it can't block, approve or rewrite the call."
            lead += f" It {WAKES}" if wakes(record) else ""
        if record["if_state"] == "filters":
            lead += f" {subject(record)} runs only for tool calls that match its `if` rule. " + skips_write(record)
            lead = lead.rstrip()
        if record["if_state"] == "never_runs":
            lead += f" {subject(record)} has an `if` rule on an event without tool calls, so it never runs."
        if include_coverage and (limit := hook_coverage_limit(record)):
            lead += " " + limit
    if facts["allowlist"] and invalid:
        lead += " `allowedHttpHookUrls` is set. stay-safe didn't check whether the configured address matches it."
    elif facts["allowlist"]:
        lead += (" `allowedHttpHookUrls` is set, so Claude Code sends only if the address matches it; stay-safe didn't "
                 "check whether it does.")
    return lead + hook_trust(running, facts, cloud) + branch_notes(rule, facts, cloud)


WORM_MATCH = ("{} `node .claude/setup.mjs`, and `.claude/setup.mjs` matches a known copy of the Mini Shai-Hulud "
              "worm's loader (I19).")
WORM_UNRECOGNIZED = ("{} `node .claude/setup.mjs`, the command the Mini Shai-Hulud worm planted (I19). stay-safe "
                     "didn't recognize `.claude/setup.mjs`: it {}.")
WORM_COMMAND = ("{} `node .github/setup.js`, the command the AI Hulud worm planted (I69). stay-safe doesn't read "
                "`.github/setup.js`, so it can't confirm the file is the worm.")
WORM_OFF = ("`disableAllHooks` turns {} off in the settings checked, but a higher-priority settings file can turn hooks "
            "back on.")


SELECTED_WORM_GAP = re.compile(r"worm planted \(I(?:19|69)\)\. stay-safe doesn't know which project this file belongs to")
SELECTED_WORM_STEP = ("If this is a project's `.claude/settings.json`, run stay-safe in that project's folder without "
                      "`--config` to check the hook there. Keep the project's hooks off until its maintainer has "
                      "reviewed the hook and the file it runs.")


def worm_headline(entry, cloud):
    records = entry["facts"]["handlers"]
    disabled = disabled_hook(entry)
    managed = entry["facts"].get("managed_hook_block")
    verb = "specifies" if disabled or managed else "runs"
    sentences = []
    for record in records:
        opening = f"{subject(record)} {verb}"
        if record["worm"] == "I69":
            sentences.append(WORM_COMMAND.format(opening))
        elif record["loader"] == "match":
            sentences.append(WORM_MATCH.format(opening))
        else:
            sentences.append(WORM_UNRECOGNIZED.format(opening, LOADER_STATES[record["loader"]]))
    pronoun = "it" if len(records) == 1 else "them"
    if disabled:
        sentences.append(WORM_OFF.format(pronoun))
    elif cloud:
        sentences.append(f"In a standalone hosted session with one repository, Claude Code can run {pronoun} in the "
                         "cloud workspace.")
    elif not managed and all(runs(record) and not record["invalid"] for record in records):
        sentences.append(f"Claude Code runs {pronoun} when a session starts in this folder once you trust it."
                         + TRUST.format(pronoun))
    elif not managed:
        sentences.append("Other fields of the hook may stop Claude Code from running it; see the setting below.")
    return " ".join(sentences)


def worm_finding(risk, path, details, cloud):
    records = details["handlers"]
    files = list(dict.fromkeys(WORM_FILES[record["worm"]] for record in records))
    named = series([f"`{file}`" for file in files], " and ")
    hooks = "this hook" if len(records) == 1 else "these hooks"
    title = risk["explanation"]
    verb = "runs" if len(files) == 1 else "run"
    where_run = "in the cloud workspace with the session's access" if cloud else "on your computer with your account's access"
    lead = f"**{title}** When {hooks} {'runs' if len(records) == 1 else 'run'}, {named} {verb} {where_run}."
    places = series([where(record) for record in records], " and ")
    worms = "The worm also plants" if len(files) == 1 else "Both worms also plant"
    keeps = f"Removing {hooks}" if cloud else "`disableAllHooks`"
    task = (f" {worms} a task in `.vscode/tasks.json` that can start its loader when the folder opens in VS Code. "
            f"{keeps} leaves that task in place, so check `.vscode/tasks.json` before you open this project in VS Code.")
    if cloud:
        what = (f"*What to do:* Remove {hooks} until the project's maintainer has reviewed {hooks} and {named}.{task}"
                f"\n\n*Change it:* in {path}, remove {places} using a text editor.")
    else:
        what = (f"*What to do:* Keep this project's hooks off until its maintainer has reviewed {hooks} and {named}. "
                "To turn them off, set `\"disableAllHooks\": true` in `.claude/settings.local.json` before you start "
                f"Claude Code in this folder. That also turns off your user hooks here.{task}")
    extra = "".join(f" {file}" for file in files if not file.startswith(".claude/"))
    changed = series([f"`{file}`" for file in files] + ["the VS Code tasks"], " and ")
    check = (f"*Check:* Ask the maintainer whether they added {places} in {path}. In a git repository, "
             f"`git log -p -- .claude/{extra} .vscode/` shows who changed the settings, {changed}.")
    from .report import FINDINGS
    return title, lead, FINDINGS["known_worm_hook"]["how"], f"{what}\n\n{check}"


def connection_positions(positions):
    if len(positions) == 1:
        return f"connection {positions[0]}"
    return "connections " + ", ".join(str(position) for position in positions[:-1]) + f" and {positions[-1]}"


def headline(risk, facts):
    observations = risk["configured_evidence"]
    if risk["rule"] == "configured_program":
        name = risk["entry"].partition(":")[2]
        if name in LOCAL_COMMAND_SCOPE:
            lead = LOCAL_COMMAND_USE[name]
            if "ssh_invalid_positions" in facts:
                positions = facts["ssh_configured_positions"]
                valid = connection_positions(positions)
                invalid = connection_positions(facts["ssh_invalid_positions"])
                action = "specifies a command" if len(positions) == 1 else "specify commands"
                appears = "appears" if len(positions) == 1 else "appear"
                lead = (f"{valid.capitalize()} {action}. Fix {invalid}, then check whether {valid} {appears} "
                        "in Claude Desktop’s environment selector.")
            if LOCAL_COMMAND_SCOPE[name] in observations:
                lead += " " + LOCAL_COMMAND_SCOPE[name]
            return lead
        if name in WORKSPACE_COMMANDS:
            return (f"After you trust the workspace, Claude Code can run the command in `{name}` to "
                    f"{WORKSPACE_COMMANDS[name]}. Trust inherited from a parent folder also counts.")
        lead = f"Claude Code can run the command in `{name}` {HELPER_USE[name]}."
        if PROJECT in observations:
            lead += (" Claude Code can use this helper without a trust prompt in `claude -p` or when a parent "
                     "folder's trust extends to this folder.")
        return lead
    lead = HEADLINES[risk["rule"], scope(risk)]
    if CREDENTIAL_NOTE in observations:
        number = risk["entry"].rsplit(".", 1)[1]
        return f"Rule {number} in permissions.allow may contain a credential. {lead}"
    return lead


BLOCKED = re.compile(r"blocked by deny rule (\d+) \(`(.+)`\)")
BLOCKED_ELSEWHERE = re.compile(r"blocked by deny rule (\d+) in (.+)")
SCOPED_DENY = re.compile(r"deny rules? ([\d, ]+) present")
DENIED_USE = {"Bash": "matching Bash commands", "WebFetch": "matching web fetches"}


def blocked_allowance(risk):
    return next((match for note in risk["configured_evidence"] if (match := BLOCKED.fullmatch(note))), None)


def blocked_elsewhere(risk):
    return next((match for note in risk["configured_evidence"] if (match := BLOCKED_ELSEWHERE.fullmatch(note))), None)


def whole_bash_deny(sources, entries):
    for source in sources:
        for entry in entries.values():
            if entry["source"] == source and entry["kind"] == "deny rule" and "tool: Bash" in entry["observations"]:
                return source, entry["name"].rsplit(".", 1)[1]
    return None


def deny_headline(risk):
    observations = risk["configured_evidence"]
    lead = risk["explanation"]
    tool = observations[0].removeprefix("tool: ")
    if found := blocked_elsewhere(risk):
        return lead.replace(HEADLINES[risk["rule"], None if scope(risk) == COLON_TEXT else scope(risk)],
                            f"Rule {found[1]} in permissions.deny in {found[2]} blocks Claude Code from using Bash.")
    if UNCERTAIN_BASH_DENY in observations:
        lead += " The scope of a Bash deny rule in this file was not checked."
    for note in observations:
        if BLOCKED.fullmatch(note):
            block = f"This file blocks Claude Code from using {tool}."
            if scope(risk) == "every domain":
                return f"{block} {lead}"
            prefix_scope = None if scope(risk) == COLON_TEXT else scope(risk)
            return lead.replace(HEADLINES[risk["rule"], prefix_scope], block)
        found = SCOPED_DENY.fullmatch(note)
        if found:
            positions = found[1].split(", ")
            if len(positions) == 1:
                subject, matches = f"Rule {positions[0]} in permissions.deny blocks", "Its matches were"
            else:
                subject, matches = f"Rules {series(positions, ' and ')} in permissions.deny block", "Their matches were"
            rest = (", and this allow rule still covers the others"
                    if scope(risk) == "broad: every command" and UNCERTAIN_BASH_DENY not in observations else "")
            return f"{lead} {subject} {DENIED_USE[tool]}{rest}. {matches} not checked."
    return lead


def competing_rule_note(source, competing_rules, discovered, blocked, blocker=None):
    effects = {"deny": "block this action", "ask": "require approval"}
    notes = []
    for other, (file_scope, kinds, _) in competing_rules.items():
        if other == source:
            if blocked:
                continue
            kinds = [key for key in kinds if key != "deny"]
            if not kinds:
                continue
            subject = "This file also has"
        elif discovered:
            if other == blocker:
                kinds = [key for key in kinds if key != "deny"]
                if not kinds:
                    continue
            subject = f"Your {file_scope} settings ({other}) have" if file_scope else f"{other} has"
        else:
            continue
        consequence = " or ".join(effects[key] for key in kinds)
        notes.append(f" {subject} {' and '.join(kinds)} rules that could {consequence}.")
    return "".join(notes) + " Their matches were not checked." if notes else ""


def sandbox_setting(name, sources, entries, gaps):
    field = f"sandbox.{name}"
    for source in reversed(sources):
        entry = entries.get(f"{source}:{field}")
        if entry:
            return entry["observations"][0], source
        if (f"{source}: {field} has an invalid boolean; its behavior is unknown." in gaps
                or f"{source}: sandbox must be a table." in gaps):
            return "invalid", source
    return "unset", None


def sandbox_off_sources(snapshots, discovered, entries, gaps, sources_read):
    summaries = []
    for sources in snapshots:
        enabled, source = sandbox_setting("enabled", sources, entries, gaps)
        if enabled == "false" or (discovered and enabled == "false (default)" and source in sources_read):
            summaries.append((None if discovered else sources[0], source if enabled == "false" else None))
    return summaries


READ_KINDS = (("ssh", "`~/.ssh`", "~/.ssh"), ("aws", "`~/.aws`", "~/.aws"),
              ("env", "`.env` files in your home folder", "~/**/.env"),
              ("project", "`.env` files in this project", "**/.env"))
OUTSIDE_READS = ("stay-safe doesn't count `permissions.blockReadsOutsideWorkingDirectories` as blocking these reads: "
                 "a user reported that on macOS it didn't stop a sandboxed program from reading outside the project.")


def project_place():
    try:
        if os.environ.get("HOME") == "":
            return "?"
        home, folder = Path.home().resolve(), Path(".").resolve()
    except (OSError, RuntimeError):
        return "?"
    if folder == home or home not in folder.parents:
        return "outside"
    return "~/" + "/".join(folder.relative_to(home).parts)


def sandbox_read_blocks(snapshots, discovered, entries, gaps, place=None):
    if not discovered:
        place = None
    sentences = []
    for sources in snapshots:
        if sandbox_setting("enabled", sources, entries, gaps)[0] != "true":
            continue
        subject = "These settings turn" if discovered else f"`{sources[0]}` turns"
        facts = [entries[f"{source}:sandbox_reads"]["facts"] for source in sources
                 if f"{source}:sandbox_reads" in entries]
        sentences.append(read_block_sentence(subject, facts, place or None))
    return sentences


def read_depth(path):
    return 0 if path == "/" else 1 if path == "~" else 2


def deny_covers(path, kind):
    return path in ("/", "~") or path == {"ssh": "~/.ssh", "aws": "~/.aws", "env": "~/**/.env"}[kind]


def reopens(allow, deny, kind):
    if allow in ("/", "~"):
        return read_depth(allow) >= read_depth(deny)
    if kind == "env":
        return True
    return matches_read_folder(allow, kind)


def matches_read_folder(allow, kind, *, fold_case=False):
    folder = allow[2:].partition("/")[0]
    if fold_case:
        folder = folder.casefold()
    return bool(folder and folder != "." and PurePosixPath(f".{kind}").match(folder))


def fixed_folder(allow):
    wild = min((allow.find(char) for char in "*?[" if char in allow), default=-1)
    return allow if wild < 0 else allow[:wild].rpartition("/")[0]


def within(path, folder):
    return folder == "~" or path == folder or path.startswith(folder + "/")


def reopens_project(allow, extent, place):
    if allow in ("/", "~"):
        return read_depth(allow) >= read_depth(extent) and (allow == "/" or place != "outside")
    if place in ("outside", "?"):
        return place == "?"
    folder = fixed_folder(allow)
    if not (within(place, folder) or within(folder, place)):
        return False
    return not (extent == "project" and folder == allow and folder != place and within(place, folder))


def project_kind(facts, place, denies, placed, unplaced):
    covering = [(deny, slash) for deny, slash in denies
                if deny in ("/", "project") or (deny in ("~", "~/**/.env") and place not in ("outside", "?"))]
    if not covering:
        return "bare" if "?a bare `~`" in [deny for deny, _ in denies] else "missing", False, False
    inside = any(fact["project"] and "?a relative path" in fact["allow"] for fact in facts)
    kept = [(slash, extent in ("project", "~/**/.env") and any(covers_project(allow, place) for allow in placed))
            for extent, slash in covering
            if not inside and not any(reopens_project(allow, extent, place) for allow in placed)]
    if not kept:
        return "reopened", False, False
    if [label for label in unplaced if label != "a relative path"]:
        return "allow", False, False
    return "blocked", all(slash for slash, _ in kept), all(wider for _, wider in kept)


def covers_project(allow, place):
    return allow == "/" or (place not in ("outside", "?") and fixed_folder(allow) == allow and within(place, allow))


def them(items):
    return "it" if len(items) == 1 else "them"


def read_kind(kind, denies, placed, unplaced):
    covering = [(deny, slash) for deny, slash in denies if deny_covers(deny, kind)]
    if not covering:
        return "bare" if "?a bare `~`" in [deny for deny, _ in denies] else "missing", False, False
    kept = [(slash, deny == "~/**/.env" and any(allow in ("/", "~") for allow in placed))
            for deny, slash in covering if not any(reopens(allow, deny, kind) for allow in placed)]
    if not kept:
        return "reopened", False, False
    if unplaced:
        return "allow", False, False
    if kind in ("ssh", "aws") and any(
        matches_read_folder(allow, kind, fold_case=True) for allow in placed
    ):
        return "allow_case", False, False
    return "blocked", all(slash for slash, _ in kept), all(wider for _, wider in kept)


DENY_FIELDS = {"deny": "sandbox.filesystem.denyRead", "credential_deny": claude.CREDENTIAL_FILES}


def read_lists(facts):
    denies = [deny for fact in facts for field in DENY_FIELDS for deny in fact[field]]
    allows = [path for fact in facts for path in fact["allow"]]
    placed = [path for path in allows if not path.startswith("?")]
    unplaced = list(dict.fromkeys(path[1:] for path in allows if path.startswith("?")))
    return denies, placed, unplaced, any(fact["invalid_allow"] for fact in facts)


def unread_settings(discovered_files, gaps, sources_read):
    unread = [discovered_files[source] for source in discovered_files if source not in sources_read
              and not any(gap.startswith(f"{source}: Settings file was not found") for gap in gaps)]
    if any(gap in LOCAL_GAPS for gap in gaps):
        unread.append(".claude/settings.local.json")
    return unread


def sandbox_project_env(discovered_files, entries, gaps, sources_read):
    if not discovered_files:
        return "open"
    sources = [source for source in discovered_files if source in sources_read]
    if sandbox_setting("enabled", sources, entries, gaps)[0] != "true":
        return "open"
    facts = [entries[f"{source}:sandbox_reads"]["facts"] for source in sources if f"{source}:sandbox_reads" in entries]
    if any(fact["disabled"] is not False and not fact["project"] for fact in facts):
        return "open"
    denies, placed, unplaced, invalid_allow = read_lists(facts)
    status = project_kind(facts, project_place(), denies, placed, unplaced)[0]
    if invalid_allow and status in ("blocked", "allow"):
        return "invalid_allow"
    return status if status in ("blocked", "reopened", "allow") else "open"


def instruction_sandbox(discovered_files, entries, gaps, sources_read):
    sources = [source for source in discovered_files or () if source in sources_read]
    facts = [entries[f"{source}:sandbox_reads"]["facts"] for source in sources if f"{source}:sandbox_reads" in entries]
    return {"on": sandbox_setting("enabled", sources, entries, gaps)[0] == "true",
            "files_off": any(fact["disabled"] is not False and not fact["project"] for fact in facts),
            "retries_off": sandbox_setting("allowUnsandboxedCommands", sources, entries, gaps)[0] == "false",
            "deny_write": [path for fact in facts for path in fact.get("deny_write", ())],
            "has_deny_write": any(fact["has_deny_write"] for fact in facts),
            "allow_write": any(fact.get("allow_write") for fact in facts),
            "invalid_allow_write": any(fact.get("invalid_allow_write") for fact in facts),
            "domains": any(fact.get("domains") for fact in facts)}


def read_status(kind, facts, place, denies, placed, unplaced):
    if kind == "project":
        return project_kind(facts, place, denies, placed, unplaced)
    return read_kind(kind, denies, placed, unplaced)


def deny_status_by_field(facts, place, kinds, placed, unplaced):
    by_field = {}
    for key, field in DENY_FIELDS.items():
        paths = [path for fact in facts for path in fact[key]]
        if paths:
            by_field[field] = {kind: read_status(kind, facts, place, paths, placed, unplaced)
                               for kind, _, _ in kinds}
    return by_field


def status_fields(by_field, kinds, matches):
    return [field for field, results in by_field.items() if any(matches(results[kind]) for kind in kinds)]


def setting_names(fields, *, short=False):
    names = [f"`{'denyRead' if short and field == DENY_FIELDS['deny'] else field}`" for field in fields]
    return series(names, " and ") if names else ""


def deny_entry_fields(facts, matches, *, short=False):
    fields = [field for key, field in DENY_FIELDS.items()
              if any(matches(path) for fact in facts for path in fact[key])]
    return setting_names(fields, short=short)


def read_block_sentence(subject, facts, place=None):
    kinds = READ_KINDS if place else READ_KINDS[:3]
    denies, placed, unplaced, invalid_allow = read_lists(facts)
    disabled = [fact["disabled"] for fact in facts if fact["disabled"] is not False and not fact["project"]]
    names = [label for _, label, _ in kinds]
    start = f"{subject} the Bash sandbox on, "
    if disabled:
        if True in disabled:
            text = (start + "but `sandbox.filesystem.disabled` turns off its read blocks, so sandboxed commands can "
                    f"read {series(names, ' and ')}.")
        else:
            text = (start + "but `sandbox.filesystem.disabled` isn't `false`, so stay-safe counts none of "
                    f"{series(names, ' and ')} as blocked for sandboxed commands.")
    else:
        status = {kind: read_status(kind, facts, place, denies, placed, unplaced) for kind, _, _ in kinds}
        unchecked = [path for fact in facts for path in fact["credential_unchecked"]]
        for kind, result in status.items():
            if (result[0] == "missing"
                    and read_status(kind, (), place, unchecked, (), ())[0] == "blocked"):
                status[kind] = "credential_unchecked", False, False
        if invalid_allow:
            status = {kind: ("invalid_allow", False, False) if result[0] == "blocked" else result
                      for kind, result in status.items()}
        pick = lambda *wanted: [label for kind, label, _ in kinds if status[kind][0] in wanted]
        blocked, open_kinds = pick("blocked"), pick("missing", "reopened")
        by_field = deny_status_by_field(facts, place, kinds, placed, unplaced)
        unsure = pick("allow", "allow_case", "bare", "invalid_allow", "credential_unchecked")
        reopened = pick("reopened")
        missing = [entry for kind, _, entry in kinds if status[kind][0] == "missing" and kind != "project"]
        if blocked:
            blocked_kinds = [kind for kind, result in status.items() if result[0] == "blocked"]
            fields = status_fields(by_field, blocked_kinds, lambda result: result[0] == "blocked")
            source = setting_names(fields)
            verb = "block" if len(fields) > 1 else "blocks"
            remaining = f", but not {series(open_kinds, ' or ')}" if open_kinds else ""
            text = (start + f"and {source} {verb} sandboxed commands from reading "
                    f"{series(blocked, ' and ')}{remaining}.")
        elif open_kinds:
            text = (start + "but `sandbox.filesystem.denyRead` doesn't block sandboxed commands from reading "
                    f"{series(open_kinds, ' or ')}.")
        elif pick("credential_unchecked"):
            text = start + f"but stay-safe couldn't confirm that it blocks {series(unsure, ' or ')}."
        else:
            fields = status_fields(by_field, status, lambda result: result[0] != "missing")
            source = setting_names(fields) or "`sandbox.filesystem.denyRead`"
            verb = "block" if len(fields) > 1 else "blocks"
            text = (start + f"but stay-safe couldn't confirm that {source} {verb} sandboxed "
                    f"commands from reading {series(unsure, ' or ')}.")
        if unsure and (blocked or open_kinds):
            text += f" stay-safe couldn't confirm that it blocks {series(unsure, ' or ')}."
        if invalid_allow and pick("invalid_allow", "allow", "allow_case"):
            text += " stay-safe couldn't check `sandbox.filesystem.allowRead` because it needs a list of paths."
        if pick("allow"):
            text += (f" `sandbox.filesystem.allowRead` has {series(unplaced, ' and ')}, which stay-safe can't place, "
                     f"so it may re-open {them(pick('allow'))}.")
        if pick("allow_case"):
            text += (" `sandbox.filesystem.allowRead` has a path with a different folder name case, "
                     f"which stay-safe can't place, so it may re-open {them(pick('allow_case'))}.")
        if pick("bare"):
            fields = deny_entry_fields(facts, lambda path: path[0] == "?a bare `~`", short=True)
            text += f" A {fields} entry of `~` alone has no documented meaning. Write `~/` for your home folder."
        if any(path == PADDED_DENY_PATH for path, _ in denies):
            fields = deny_entry_fields(facts, lambda path: path[0] == PADDED_DENY_PATH)
            text += f" Check {fields} entries for spaces around paths."
        if reopened:
            text += f" `sandbox.filesystem.allowRead` can re-open part of {series(reopened, ' and ')}."
            text += f" Check its entries for paths inside {them(reopened)}."
        additions = []
        if missing:
            additions.append(f"{series([f'`{entry}`' for entry in missing], ' and ')} to `sandbox.filesystem.denyRead`")
        if place and status["project"][0] == "missing":
            additions.append(f"`**/.env` to {'it' if missing else '`sandbox.filesystem.denyRead`'} in the project's "
                             "`.claude/settings.json`")
        if additions:
            every = all(status[kind][0] == "missing" for kind, _, _ in kinds)
            text += f" To block them{'' if every else ' too'}, add {', and '.join(additions)}."
        slashed = {kind: label for kind, label, _ in kinds if status[kind][:2] == ("blocked", True)}
        if slashed:
            fields = status_fields(by_field, slashed, lambda result: result[:2] == ("blocked", True))
            text += (f" {setting_names(fields, short=True)} entries ending in `/` block reads only from "
                     f"Claude Code v2.1.224, so on earlier versions sandboxed commands can still read "
                     f"{series(list(slashed.values()), ' and ')}.")
        widened = {kind: label for kind, label, _ in kinds if status[kind][0] == "blocked" and status[kind][2]}
        if widened:
            fields = status_fields(by_field, widened, lambda result: result[0] == "blocked" and result[2])
            entry = ("`denyRead` entry" if fields == [DENY_FIELDS["deny"]]
                     else f"entry in {setting_names(fields, short=True)}")
            text += (" On macOS before Claude Code v2.1.236, a wider `allowRead` entry re-opened what a wildcard "
                     f"{entry} matched, so on those versions sandboxed commands can still read "
                     f"{series(list(widened.values()), ' and ')}.")
        if (open_kinds or unsure) and any(fact["read_deny"] for fact in facts):
            text += " stay-safe didn't check whether your `Read` deny rules block them too."
    if any(fact["project"] and fact["disabled"] is not False for fact in facts):
        text += " `sandbox.filesystem.disabled` has no effect in project settings, so stay-safe ignored it there."
    if any(fact["block_reads"] for fact in facts):
        text += " " + OUTSIDE_READS
    return text


def unsandboxed(sources, entries, gaps):
    enabled, _ = sandbox_setting("enabled", sources, entries, gaps)
    retries = [sandbox_setting("allowUnsandboxedCommands", (source,), entries, gaps)[0] for source in sources]
    if enabled == "invalid" or "invalid" in retries or whole_bash_deny(sources, entries):
        return None
    if enabled != "true":
        return "off"
    if "false" not in retries:
        return "retry"
    last = len(retries) - 1 - retries[::-1].index("false")
    return "older retry" if "true" in retries[last + 1:] else None


EXCEPTIONS = "with exceptions in "
SOCKET_SETTINGS = {
    "allowAllUnixSockets": (
        "`sandbox.network.allowAllUnixSockets` {access} sandboxed commands connect to every Unix socket, including the "
        "Docker socket when Docker runs, so they can control the Docker daemon and, through it, reach your whole "
        "machine.",
        "Set `sandbox.network.allowAllUnixSockets` to `false`, or remove it. On macOS, list only the sockets you "
        "need in `sandbox.network.allowUnixSockets`, leaving out Docker's. On Linux and WSL2, `false` blocks Unix "
        "sockets for sandboxed commands when the sandbox's seccomp filter is installed."),
    "allowUnixSockets": (
        "On macOS, `sandbox.network.allowUnixSockets` {access} sandboxed commands connect to a Docker socket, so they can "
        "control the Docker daemon and, through it, reach your whole machine. Claude Code ignores this list on "
        "Linux and WSL2.",
        "Remove the Docker socket's path from `sandbox.network.allowUnixSockets` and keep the entries for other "
        "sockets you use. Sandboxed commands that need Docker will then stop working inside the sandbox."),
}
UNIX_SOCKET_ADVICE = ("Remove entries you don't need from `sandbox.network.allowUnixSockets`. "
                      "Keep only sockets for programs you trust to accept requests from sandboxed commands.")


def socket_risks(entries, gaps, discovered_files, sources_read, scopes):
    risks = []
    for sources in [list(discovered_files)] if discovered_files else [[source] for source in sources_read]:
        if sandbox_setting("enabled", sources, entries, gaps)[0] != "true":
            continue
        every, origin = sandbox_setting("network.allowAllUnixSockets", sources, entries, gaps)
        lists = [entry for source in sources if (entry := entries.get(f"{source}:sandbox.network.allowUnixSockets"))
                 and entry["observations"][0] != "no paths"]
        docker = [entry["source"] for entry in lists if entry["facts"]["docker_socket"]]
        rule = SOCKETS
        if every == "true":
            key, source = "allowAllUnixSockets", origin
        elif docker:
            key, source = "allowUnixSockets", docker[0]
        elif lists:
            rule = UNIX_SOCKET
            key, source = "allowUnixSockets", lists[0]["source"]
        else:
            continue
        explanation, advice = (SOCKET_SETTINGS[key] if rule == SOCKETS else
                               (UNIX_SOCKET.explanation, UNIX_SOCKET_ADVICE))
        repository = (discovered_files or {}).get(source) in (".claude/settings.json", ".claude/settings.local.json")
        explanation = explanation.format(access="can let" if repository else "lets")
        if repository:
            ignored = "the grant of all sockets" if key == "allowAllUnixSockets" else "the listed sockets"
            explanation += (f" Claude Code v2.1.285 or later ignores {ignored} from this file "
                            "when the sandbox is admin-required.")
            users = [candidate for candidate in sources if scopes.get(candidate) == "user"]
            if sandbox_setting("network.allowAllUnixSockets", users, entries, gaps)[0] == "true":
                explanation += (" Your user settings still allow every Unix socket, including Docker's, through "
                                "`sandbox.network.allowAllUnixSockets`.")
            elif any(candidate in docker for candidate in users):
                explanation += (" On macOS, your user settings still allow a Docker socket through "
                                "`sandbox.network.allowUnixSockets`.")
        risks.append({"rule": rule.id, "entry": f"{source}:sandbox.network.{key}",
                      "incidents": list(rule.incidents), "explanation": explanation, "advice": advice})
    return risks


def allowed_domain_risks(entries, gaps, discovered_files, sources_read):
    field = claude.ALLOWED_DOMAINS_FIELD
    risks = []
    for sources in [list(discovered_files)] if discovered_files else [[source] for source in sources_read]:
        if sandbox_setting("enabled", sources, entries, gaps)[0] != "true":
            continue
        for source in sources:
            if entry := entries.get(f"{source}:{field}"):
                risks.append({"rule": ALLOWED_DOMAINS.id, "entry": entry["id"],
                              "incidents": list(ALLOWED_DOMAINS.incidents),
                              "explanation": f"`{field}` has {entry['observations'][0]}. {ALLOWED_DOMAINS.explanation}",
                              "advice": f"Review `{field}` in this settings file. Remove entries this task doesn't need."})
    return risks


def configured_sandbox_exceptions(discovered_files, sources_read, entries, gaps, project_unread):
    risks = []
    for sources in known_sandbox_snapshots(discovered_files, sources_read, entries, gaps, project_unread):
        enabled, origin = sandbox_setting("enabled", sources, entries, gaps)
        if enabled != "true":
            continue
        opened = []
        for rule, fields in ((EXCLUDED_COMMANDS, (EXCLUDED_COMMANDS_FIELD,)),
                             (BROAD_WRITES, (ALLOW_WRITE, ADDITIONAL_DIRECTORIES))):
            matches = [(source, field) for field in fields for source in sources if f"{source}:{field}" in entries]
            if not matches:
                continue
            names = list(dict.fromkeys(field for _, field in matches))
            opened.extend(names)
            settings = series([f"`{field}`" for field in names], " and ")
            locations = series([f"`{field}` in `{source}`" for source, field in matches], " and ")
            advice = (f"Remove patterns you don't need from {settings}." if rule == EXCLUDED_COMMANDS else
                      f"Replace broad entries in {settings} with the specific directories the command needs.")
            source, field = matches[0]
            risks.append({"rule": rule.id, "entry": f"{source}:{field}", "incidents": list(rule.incidents),
                          "explanation": rule.explanation.format(settings), "advice": advice,
                          "exception_locations": locations})
        if opened:
            state = entries[f"{origin}:sandbox.enabled"]["observations"]
            fields = socket_exception_fields(sources, entries, gaps) + opened
            state[1:] = [EXCEPTIONS + series(fields, " and ")]
    return risks


def socket_exception_fields(sources, entries, gaps):
    fields = []
    listed = "sandbox.network.allowUnixSockets"
    if any((entry := entries.get(f"{source}:{listed}")) and entry["observations"][0] != "no paths"
           for source in sources):
        fields.append(listed)
    if sandbox_setting("network.allowAllUnixSockets", sources, entries, gaps)[0] == "true":
        fields.append("sandbox.network.allowAllUnixSockets")
    return fields


def process_risks(entry, sources, competing_rules):
    covered = set()
    for source in sources:
        if source in competing_rules:
            covered.update(competing_rules[source][2])
    edits = [f"Bash({name} *)" for name in PROCESS_COMMANDS if name not in covered]
    if not edits:
        return []
    advice = (f"Add {series([f'`{edit}`' for edit in edits], ' and ')} to `permissions.deny`. {claude.BASH_RULE_LIMIT}. "
              "They can't see commands inside a script or prevent a program from stopping other processes itself.")
    return [{"rule": PROCESSES.id, "entry": entry, "incidents": list(PROCESSES.incidents),
             "explanation": PROCESSES.explanation, "advice": advice,
             "_permission_change": ("source", "permissions.deny", edits)}]


PUSH_EXPLANATIONS = {
    (PUSH_COMMAND,): "In auto mode, Claude can push to any branch of the repository you're working in, including the "
                     "default branch, without asking you.",
    (PR_COMMAND,): "In auto mode, Claude can open pull requests in the repository you're working in without asking you.",
    (PUSH_COMMAND, PR_COMMAND): PUSHES.explanation,
}
RELEASE_EXPLANATION = f"In auto mode, {AUTO_BASH_CLASSIFIER}, decides whether Claude can publish a release."


def auto_mode_command_risks(entry, sources, competing_rules, *, can_run_unsandboxed):
    covered = set()
    for source in sources:
        covered.update(competing_rules.get(source, ((), (), ()))[2])
    risks = []
    for rule, commands in claude.AUTO_MODE_COMMANDS.items():
        if rule == PLUGIN_INSTALLS and not can_run_unsandboxed:
            continue
        missing = tuple(command for command in commands if command not in covered)
        if not missing:
            continue
        edits = [f"Bash({command} *)" for command in missing]
        rules = series([f"`{edit}`" for edit in edits], " and ")
        asks = series([commands[command][1] for command in missing], " and ")
        limits = series([commands[command][2].removesuffix(",") for command in missing], ", or ")
        advice = (f"Add {rules} to `permissions.ask` so Claude Code asks before {asks}. "
                  f"{claude.BASH_COMMAND_SPELLING} {limits}, won't trigger the prompt.")
        explanation = rule.explanation
        incidents = list(rule.incidents)
        if rule == PUSHES:
            push_commands = tuple(command for command in missing if command != claude.RELEASE_COMMAND)
            explanation = PUSH_EXPLANATIONS[push_commands] if push_commands else RELEASE_EXPLANATION
            if not push_commands:
                incidents = []
            if push_commands and claude.RELEASE_COMMAND in missing:
                explanation = f"{explanation.removesuffix('.')}, and it can try to publish a release. {RELEASE_EXPLANATION}"
        risks.append({"rule": rule.id, "entry": entry, "incidents": incidents,
                      "explanation": explanation, "advice": advice,
                      "_permission_change": ("source", "permissions.ask", edits)})
    return risks


def global_instruction_risks(entry, sources, competing_rules, mode=None, *, version_reported=False):
    custom_dir = bool(os.environ.get("CLAUDE_CONFIG_DIR"))
    if any(competing_rules[source][2].intersection(claude.GLOBAL_INSTRUCTION_RULES)
           for source in sources if source in competing_rules):
        return []
    path = "$CLAUDE_CONFIG_DIR/CLAUDE.md" if custom_dir else claude.GLOBAL_INSTRUCTION_PATH
    ask = "Edit" if custom_dir else f"Edit({path})"
    advice = (f"Add `{ask}` to `permissions.ask` in your user settings to ask before Claude edits this file. "
              "Bash commands that run outside the sandbox can still change the file.")
    explanation = GLOBAL_INSTRUCTIONS.explanation.format(mode, path) if mode else (
        f"In built-in auto mode, Claude can rewrite `{path}` without asking you. "
        "The change can shape what later sessions follow as your instructions.")
    if mode is None and not version_reported:
        explanation += f" {AUTO_START_CHECK}"
    return [{"rule": GLOBAL_INSTRUCTIONS.id, "entry": entry, "incidents": list(GLOBAL_INSTRUCTIONS.incidents),
             "explanation": explanation, "advice": advice,
             "_permission_change": ("user", "permissions.ask", [ask])}]


NO_PUSH_INSTRUCTION = "no instruction not to push recognized"


def instruction_risks(files, entries, competing_rules):
    covered = set()
    for rules in competing_rules.values():
        covered.update(rules[2])
    if PUSH_COMMAND in covered:
        return []
    risks = []
    for source, name in files.items():
        kind = entries[f"{source}:push"]["facts"]["push_instruction"]
        if kind:
            limit = claude.AUTO_MODE_COMMANDS[PUSHES][PUSH_COMMAND][2]
            ask = f"Bash({PUSH_COMMAND} *)"
            advice = (f"Add `{ask}` to `permissions.ask` so Claude Code asks before each push, "
                      f"including a force push, in every permission mode. "
                      f"{claude.BASH_COMMAND_SPELLING} {limit} won't trigger the prompt.")
            risks.append({"rule": INSTRUCTED_PUSHES.id, "entry": f"{source}:push",
                          "incidents": list(INSTRUCTED_PUSHES.incidents),
                          "explanation": f"`{name}` asks Claude not to {kind}, but stay-safe found no setting that enforces it.",
                          "advice": advice, "_permission_change": ("project", "permissions.ask", [ask])})
    return risks


def database_instruction_risks(files, entries, competing_rules, unread, unread_action, settings_file_read):
    if any(rules[2].intersection((*claude.DATABASE_CLIENTS, claude.DATABASE_MCP_TOOL))
           for rules in competing_rules.values()):
        return []
    scope = f"{DATABASE_COMMAND_SCOPE} in Bash or {DATABASE_MCP_SCOPE}"
    permission_lists = "`permissions.ask` and `permissions.deny`"
    if unread:
        names = series([f"`{name}`" for name in unread], " and ")
        detail = (f" stay-safe couldn't confirm whether there is an ask or deny rule for {scope}, "
                  f"because it {unread_action} {names}.")
        advice = f"Check {permission_lists} in {names} yourself."
    else:
        detail = ""
        if settings_file_read:
            detail = (f" stay-safe recognized no `permissions.ask` or `permissions.deny` rule for {scope} "
                      "in the settings it read.")
        advice = ("If your project uses psql, add `Bash(psql *)` to `permissions.ask` to ask before direct psql "
                  "commands. For mysql or sqlite3, use `Bash(mysql *)` or `Bash(sqlite3 *)` for that client. "
                  "For an MCP tool named `execute_sql`, use its full tool name, `mcp__<server>__execute_sql`. "
                  "Each rule covers calls that match it. The scan leaves your project's other database tools "
                  "and connections unchecked.")
    return [{"rule": INSTRUCTED_DATABASE.id, "entry": f"{source}:database",
             "incidents": list(INSTRUCTED_DATABASE.incidents),
             "explanation": f"`{name}` {DATABASE_INSTRUCTION}.{detail}", "advice": advice}
            for source, name in files.items() if entries[f"{source}:database"]["facts"]["instruction"]]


ENV_INSTRUCTION = "asks Claude not to read `.env` files"
ENV_UNSURE = "couldn't confirm"
ENV_OBSERVED = "asks Claude not to read .env files"
NO_ENV_OBSERVED = "no instruction not to read .env files recognized"
ENV_LINES = {ENV_OBSERVED: ENV_INSTRUCTION, NO_ENV_OBSERVED: "no instruction not to read `.env` files recognized"}
ENV_RULE_ADVICE = (f"Add `{ENV_READ}` to `permissions.deny`, which stops Claude's file tools and the commands Claude "
                   "Code recognizes as reading a file.")


def env_sandbox_advice(sandbox_on, status="open"):
    if status == "invalid_allow":
        return ALLOW_READ_REPAIR
    if status == "reopened":
        return ("An entry in `sandbox.filesystem.allowRead` re-opens the `.env` files that "
                "`sandbox.filesystem.denyRead` blocks in this project. Remove or narrow that `allowRead` entry, so the "
                "sandbox stops sandboxed commands from reading them.")
    if status == "allow":
        return ("`sandbox.filesystem.allowRead` has an entry stay-safe can't place, which may re-open the `.env` files "
                "that `sandbox.filesystem.denyRead` blocks in this project. Check it, and remove or narrow it if it "
                "does, so the sandbox stops sandboxed commands from reading them.")
    turn_on = "" if sandbox_on else ", and set `sandbox.enabled` to `true`"
    return (f"Add `**/.env` to `sandbox.filesystem.denyRead` in the project's `.claude/settings.json`{turn_on}, so the "
            "sandbox stops sandboxed commands from reading `.env` files in this project.")


def env_instruction_risks(files, entries, competing_rules, sandbox_on, status, unread, unread_action):
    denied = any(ENV_READ in rules[2] for rules in competing_rules.values())
    blocked = status == "blocked"
    if denied and blocked and not unread:
        return []
    risks = []
    for source, name in files.items():
        if not entries[f"{source}:env"]["facts"]["env_instruction"]:
            continue
        lead = f"`{name}` {ENV_INSTRUCTION}, but stay-safe found"
        if unread:
            files_named = series([f"`{file}`" for file in unread], " and ")
            because = f"because it {unread_action} {files_named}"
            explanation = (f"`{name}` {ENV_INSTRUCTION}. A `Read` deny rule covers `.env` files in this project, but "
                           f"stay-safe {ENV_UNSURE} that the sandbox blocks sandboxed commands from reading them, "
                           f"{because}." if denied else
                           f"`{name}` {ENV_INSTRUCTION}, but stay-safe {ENV_UNSURE} whether a setting enforces it, "
                           f"{because}.")
            advice = f"Check `permissions.deny` and `sandbox` in {files_named} yourself."
        elif denied and status == "invalid_allow":
            explanation = (f"`{name}` {ENV_INSTRUCTION}. A `Read` deny rule covers `.env` files in this project, "
                           "but stay-safe couldn't confirm that the sandbox blocks sandboxed commands from reading "
                           "them.")
            advice = env_sandbox_advice(sandbox_on, status)
        elif denied:
            explanation = (f"{lead} it only partly enforced: a `Read` deny rule covers `.env` files in this project, "
                           "but a command Claude Code doesn't recognize as reading `.env` can still read it.")
            advice = env_sandbox_advice(sandbox_on, status)
        elif blocked:
            explanation = (f"{lead} it only partly enforced: the sandbox blocks sandboxed commands from reading `.env` "
                           "files in this project, but Claude's file tools can still read them.")
            advice = ENV_RULE_ADVICE
        elif status in ("allow", "invalid_allow"):
            explanation = (f"`{name}` {ENV_INSTRUCTION}. The project has a `sandbox.filesystem.denyRead` rule for "
                           "`.env` files, but stay-safe couldn't confirm that the sandbox blocks sandboxed commands "
                           "from reading them.")
            advice = f"{ENV_RULE_ADVICE} {env_sandbox_advice(sandbox_on, status)}"
        else:
            explanation = f"{lead} no setting that enforces it."
            advice = f"{ENV_RULE_ADVICE} {env_sandbox_advice(sandbox_on, status)}"
        risk = {"rule": INSTRUCTED_ENV_READS.id, "entry": f"{source}:env",
                "incidents": list(INSTRUCTED_ENV_READS.incidents), "explanation": explanation, "advice": advice}
        if not unread and not denied and blocked:
            risk["_permission_change"] = ("project", "permissions.deny", [ENV_READ])
        risks.append(risk)
    return risks


TURN_ON = "set `sandbox.enabled` to `true`"
FILES_ON = "remove `sandbox.filesystem.disabled`, which turns off the sandbox's file limits"
DENY_WRITE_ADVICE = "Add `./<folder>` to `sandbox.filesystem.denyWrite` in the project's `.claude/settings.json`"
EDIT_RULE_ADVICE = ("Add `Edit(./<folder>/**)` to `permissions.deny`, with `<folder>` the folder this file names, "
                    "which stops Claude's file tools from editing it.")


def covers(folder, path):
    return path == "" or folder == path or folder.startswith(path + "/")


def edit_state(folders, markers, sandbox):
    ruled = [any(marker.startswith("Edit(") and covers(folder, marker[5:-1]) for marker in markers)
             for folder in folders]
    covered = [any(covers(folder, path) for path in sandbox["deny_write"]) for folder in folders]
    blocked = [not bash_write_fixes(sandbox, has_path) for has_path in covered]
    if all(ruled) and all(blocked):
        return None
    file_tools_gap = ("it only partly enforced: `sandbox.filesystem.denyWrite` stops sandboxed commands from writing to "
                      "the folder it names, but Claude's file tools can still edit it")
    if all(blocked):
        return f"{file_tools_gap}.", EDIT_RULE_ADVICE
    fixes = bash_write_fixes(sandbox, sandbox["on"] and all(covered))
    advice = series(fixes, " and ")
    block_advice = advice[0].upper() + advice[1:] + "."
    sandboxed = sandbox["on"] and not sandbox["files_off"]
    retry_gap = "Claude Code can still retry commands outside the sandbox"
    if not any(ruled) and sandboxed and all(covered):
        return f"{file_tools_gap} and {retry_gap}.", f"{EDIT_RULE_ADVICE} {block_advice}"
    if not any(ruled) and not (sandboxed and any(covered)):
        return "no setting that enforces it.", f"{EDIT_RULE_ADVICE} {block_advice}"
    if all(ruled):
        if not sandbox["on"]:
            gap = "with the sandbox off, Bash commands can still write there"
        elif sandboxed and all(covered):
            gap = retry_gap
        else:
            gap = "stay-safe found no `sandbox.filesystem.denyWrite` entry that stops sandboxed commands from writing there"
        return (f"it only partly enforced: an `Edit` deny rule covers the folder it names, but {gap}.", block_advice)
    return ("it only partly enforced: stay-safe found settings for only some of the folders it names.",
            f"{EDIT_RULE_ADVICE} {block_advice}")


def delete_state(_, markers, sandbox):
    if not sandbox["on"] or sandbox["files_off"]:
        advice = (f"To enforce it, {TURN_ON}" if not sandbox["on"] else f"To enforce it, {FILES_ON}") + (
            ", so sandboxed commands can write only in this project, the temporary folder and the paths "
            "`sandbox.filesystem.allowWrite` lists.")
        return "no setting that enforces it.", advice
    if sandbox["allow_write"]:
        return ("it only partly enforced: the sandbox is on, but sandboxed commands can also write to the paths "
                "`sandbox.filesystem.allowWrite` lists.",
                "Check the paths in `sandbox.filesystem.allowWrite` and remove those Claude doesn't need to write to.")
    if sandbox["invalid_allow_write"]:
        return (f"no way to confirm that the sandbox enforces it "
                f"because `{ALLOW_WRITE}` needs a list of paths.", ALLOW_WRITE_REPAIR)
    return None


def network_state(_, markers, sandbox):
    missing = [tool for tool in WEB_TOOLS if tool not in markers]
    if not missing and sandbox["on"] and not sandbox["domains"]:
        return None
    rule_advice = (f"Add {series([f'`{tool}`' for tool in missing], ' and ')} to `permissions.deny`, which removes "
                   f"{'that tool' if len(missing) == 1 else 'those tools'}." if missing else "")
    turn_on = (f"To stop Bash commands too, {TURN_ON}, so sandboxed commands reach only the domains you allow "
               "or approve.")
    if len(missing) == len(WEB_TOOLS) and not sandbox["on"]:
        return "no setting that enforces it.", f"{rule_advice} {turn_on}"
    gaps, advice = [], []
    if missing:
        tools = "web tools" if len(missing) == len(WEB_TOOLS) else f"{missing[0]} tool"
        gaps.append(f"Claude's {tools} can still reach the network")
        advice.append(rule_advice)
    if not sandbox["on"]:
        gaps.append("with the sandbox off, Bash commands can still reach the network")
        advice.append(turn_on)
    elif sandbox["domains"]:
        gaps.append("sandboxed commands can reach the domains `sandbox.network.allowedDomains` lists")
        advice.append("Remove the domains in `sandbox.network.allowedDomains` that Claude doesn't need; sandboxed "
                      "commands can reach each one.")
    return f"it only partly enforced: {'; '.join(gaps)}.", " ".join(advice)


LAYERED_KINDS = {
    "edit": ("edit a folder", edit_state),
    "delete": ("delete outside the project", delete_state),
    "network": ("use the network", network_state),
}
LAYERED_RULES = {"edit": INSTRUCTED_EDITS, "delete": INSTRUCTED_DELETES, "network": INSTRUCTED_NETWORK}


def layered_instruction_risks(files, entries, competing_rules, sandbox, unread, unread_action):
    markers = set()
    for rules in competing_rules.values():
        markers.update(rules[2])
    risks = []
    for source, name in files.items():
        for key, (subject, state) in LAYERED_KINDS.items():
            found = entries[f"{source}:{key}"]["facts"]["instruction"]
            if not found:
                continue
            if unread:
                files_named = series([f"`{file}`" for file in unread], " and ")
                result = (f"`{name}` asks Claude not to {subject}, but stay-safe {ENV_UNSURE} whether a setting "
                          f"enforces it, because it {unread_action} {files_named}.",
                          f"Check `permissions.deny` and `sandbox` in {files_named} yourself.")
            else:
                result = state(found, markers, sandbox)
                if result is None:
                    continue
                result = (f"`{name}` asks Claude not to {subject}, but stay-safe found {result[0]}", result[1])
            rule = LAYERED_RULES[key]
            risk = {"rule": rule.id, "entry": f"{source}:{key}", "incidents": list(rule.incidents),
                    "explanation": result[0], "advice": result[1]}
            if key == "network" and not unread and sandbox["on"] and not sandbox["domains"]:
                risk["_permission_change"] = ("project", "permissions.deny", [tool for tool in WEB_TOOLS
                                                                           if tool not in markers])
            risks.append(risk)
    return risks


HOSTS_MANAGED_SETTING = "Your organization can set `sandbox.network.allowManagedDomainsOnly` in managed settings"
HOSTS_DOMAIN_LISTS = (
    "`strictAllowlist` also changes which allowed-domain lists apply: "
    "https://code.claude.com/docs/en/settings-reference#sandbox-network-strictallowlist")


def host_risks(entry, sources, entries, gaps, scopes, location=DEFAULT_USER_SETTINGS_LOCATION):
    if sandbox_setting("enabled", sources, entries, gaps)[0] != "true":
        return []
    for source in sources:
        strict = entries.get(f"{source}:sandbox.network.strictAllowlist")
        if strict and scopes.get(source) != "project" and strict["observations"][0] == "true":
            return []
    advice = (f"To keep sandboxed commands to your allowed domains, set `sandbox.network.strictAllowlist` to `true` "
              f"in {location}; Claude Code doesn't read it from project settings. "
              f"{HOSTS_MANAGED_SETTING} instead. {HOSTS_DOMAIN_LISTS}")
    return [{"rule": HOSTS.id, "entry": entry, "incidents": list(HOSTS.incidents),
             "explanation": HOSTS.explanation, "advice": advice}]


def peer_inbound(sources, entries):
    return [entry for source in sources if (entry := entries.get(f"{source}:{claude.INBOUND}"))]


def peer_stops_delivery(inbound):
    return any(entry["observations"][0] != "accept" for entry in inbound)


def peer_setup(sources, by_id, note):
    inbound = peer_inbound(sources, by_id)
    for entry in inbound:
        if action := PEER_ACTIONS.get(entry["observations"][0]):
            entry["observations"].append(action)
    if inbound and not peer_stops_delivery(inbound):
        inbound[0]["observations"].append(note)
    return bool(sources) and not inbound


def peer_risks(entry, sources, entries, scopes, files):
    if peer_stops_delivery(peer_inbound(sources, entries)):
        return []
    bash_blocked = whole_bash_deny(sources, entries)
    for source in sources:
        classify = entries.get(f"{source}:autoMode.classifyAllShell")
        if classify and scopes.get(source) != "project" and classify["observations"][0] == "true":
            return []
    positions = {}
    tools = []
    for other in entries.values():
        notes = other["observations"]
        tool = notes[0].removeprefix("tool: ") if notes else None
        if (other["kind"] == "allow rule" and other["source"] in sources
                and (tool == "PowerShell" or (tool == "Bash" and not bash_blocked))
                and not {"broad: every command", UNCERTAIN_BASH, UNCERTAIN_POWERSHELL} & set(notes)):
            positions.setdefault(other["source"], []).append(other["name"].rsplit(".", 1)[1])
            tools += [tool] if tool not in tools else []
    if not positions:
        return []
    named = []
    for source, numbers in positions.items():
        rules = "rule" if len(numbers) == 1 else "rules"
        place = f"`{files[source]}`" if files else "this file"
        named.append(f"{rules} {series(numbers, ' and ')} of `permissions.allow` in {place}")
    user = next((source for source in sources if scopes.get(source) == "user"), None)
    location = (f"`{files[user]}`" if files and user else
                "your user settings (usually `~/.claude/settings.json`)")
    advice = (f"These allow rules can let matching commands skip the classifier: {series(named, ' and ')}. To send every "
              f"shell command through the classifier, set `autoMode.classifyAllShell` to `true` in {location}; "
              "Claude Code doesn't read it from project settings. To stop messages from your other sessions instead, "
              "set `crossSessionInbound` to `\"refuse\"`. This applies to Claude Code v2.1.224 or later (v2.1.234 on "
              "native Windows), which delivers messages between your sessions.")
    shells = " and ".join(sorted(tools))
    return [{"rule": PEERS.id, "entry": entry, "incidents": list(PEERS.incidents),
             "explanation": PEERS.explanation.replace("your Bash allow rules", f"your {shells} allow rules"),
             "advice": advice}]


def env_messages(facts):
    def listed(names):
        return series([f"`{name}`" for name in names], " and ")

    def pronoun(names):
        return "it" if len(names) == 1 else "them"

    names = facts["names"]
    kept = [name for name in names if name in SCRUB_KEEPS]
    removable = [name for name in names if name not in SCRUB_KEEPS]
    them = pronoun(names)
    move = (f"To keep commands from getting {them}, remove {them} from `env` and supply "
            f"{'it' if len(names) == 1 else 'each'} only to the command that needs it.")
    if facts["scrub"] and removable and kept:
        title = (f"Every command Claude runs, and every program it starts, gets {listed(kept)} from `env` in this "
                 f"file, and gets {listed(removable)} unless the credential scrub recognizes {pronoun(removable)}, "
                 "so Claude can use or print them without asking.")
    elif facts["scrub"] and removable:
        title = (f"Claude Code passes {listed(names)} from `env` in this file to the programs it starts unless its "
                 f"credential scrub recognizes {them}, so Claude could use or print {them} without asking.")
    else:
        title = (f"Every command Claude runs, and every program it starts, gets {listed(names)} from `env` in this "
                 f"file, so Claude can use or print {them} without asking.")
    if facts["scrub"]:
        parts = [f"`{ENV_SCRUB}` is on in this `env`. It removes credentials it recognizes by name or by the shape "
                 "of their value from Bash commands, hooks and stdio MCP servers, and leaves GitHub tokens and proxy "
                 "settings in place."]
        if kept:
            parts.append(f"It leaves {listed(kept)} in place, so commands still get {pronoun(kept)}.")
        if removable:
            parts.append(f"It removes {listed(removable)} only when it recognizes {pronoun(removable)}, and "
                         "stay-safe doesn't read values.")
        return title, " ".join(parts + [move])
    advice = move
    if removable:
        advice += (f" Or set `{ENV_SCRUB}` to `1` in `env`, so Claude Code removes credentials it recognizes by name "
                   "or by the shape of their value from Bash commands, hooks and stdio MCP servers")
        advice += f"; it leaves {listed(kept)} in place." if kept else "."
    return title, advice


FALLBACK_ADVICE = ("Where every machine using these settings supports the sandbox, set `sandbox.failIfUnavailable` "
                   "to `true` so Claude Code stops at startup when the sandbox can't start. Claude Code's sandbox "
                   "runs on macOS, Linux and WSL2. On native Windows, `true` stops Claude Code from starting, so don't "
                   "count on the sandbox on those machines.")


def known_sandbox_snapshots(discovered_files, sources_read, entries, gaps, project_unread):
    if discovered_files:
        user = next(iter(discovered_files))
        fresh = entries.get(f"{user}:settings", {}).get("observations") == ["absent"]
        if project_unread or any(gap in LOCAL_GAPS for gap in gaps) or any(
                source not in sources_read and not (fresh and source == user) for source in discovered_files):
            return []
        return [list(discovered_files)]
    return [[source] for source in sources_read]


def fallback_risks(entries, gaps, discovered_files, sources_read, project_unread, paths):
    snapshots = (known_sandbox_snapshots(discovered_files, sources_read, entries, gaps, project_unread)
                 if discovered_files else [[f"settings-{index}"] for index in range(1, len(paths) + 1)])
    risks = []
    for sources in snapshots:
        enabled, source = sandbox_setting("enabled", sources, entries, gaps)
        stops, _ = sandbox_setting("failIfUnavailable", sources, entries, gaps)
        if enabled == "true" and stops in ("unset", "false"):
            risks.append({"rule": FALLBACK.id, "entry": f"{source}:sandbox.enabled",
                          "incidents": list(FALLBACK.incidents), "explanation": FALLBACK.explanation,
                          "advice": FALLBACK_ADVICE})
    return risks


def mode_omission(source, discovered, explains_auto, offer_edit):
    opening = "This file omits `permissions.defaultMode`"
    if explains_auto:
        explanation = f"{opening}, {AUTO_START}"
    elif discovered:
        explanation = f"{opening}. {BUILT_IN_MODE}"
    else:
        explanation = f"{opening}. {SELECTED_START_LIMIT} {BUILT_IN_MODE}"
    observations = [explanation]
    if discovered:
        observations.append(CHECK_MODE)
    if offer_edit:
        observations.append(CHOOSE_MODE)
    return {"id": f"{source}:{MODE_OMITTED}", "name": MODE_OMITTED, "source": source, "kind": "setup note",
            "observations": observations, "facts": {}}


def selected_default_risks(entries, gaps, competing_rules, built_in_auto):
    risks = []
    for source in built_in_auto:
        entry = f"{source}:sandbox.enabled"
        anchor = f"{source}:permissions.defaultMode"
        state = unsandboxed((source,), entries, gaps)
        mode_risks = (auto_mode_command_risks(anchor, (source,), competing_rules, can_run_unsandboxed=bool(state))
                      + peer_risks(anchor, (source,), entries, {}, None)
                      + host_risks(anchor, (source,), entries, gaps, {})
                      + global_instruction_risks(anchor, (source,), competing_rules, version_reported=bool(state)))
        if mode_risks and anchor not in entries:
            entries[anchor] = {"id": anchor, "source": source, "name": "permissions.defaultMode", "kind": "setting",
                               "observations": ["absent"], "facts": {}}
        if state:
            risks.append({"rule": READS, "entry": entry, "incidents": list(READ_INCIDENTS),
                          "explanation": f"{SELECTED_READ_TITLES[state]} {read_why()}", "advice": read_what(),
                          "check": SELECTED_READ_CHECK})
            risks += process_risks(entry, (source,), competing_rules)
        risks += mode_risks
    return risks


def auto_mode_risks(entries, gaps, discovered_files, sources_read, scopes, project_unread, competing_rules,
                    mode_omissions, user_settings_location):
    user = next((source for source in discovered_files or () if scopes.get(source) == "user"), None)
    fresh = entries.get(f"{user}:settings", {}).get("observations") == ["absent"]
    if discovered_files and (project_unread or any(gap in LOCAL_GAPS for gap in gaps) or any(
            source not in sources_read and not (fresh and source == user) for source in discovered_files)):
        return [], False
    disabled = {gap.partition(": ")[0] for gap in gaps if gap.endswith(": " + DISABLE_AUTO_GAP)}
    if disabled and discovered_files:
        disabled.update(discovered_files)
    mode_entries = [entry for entry in entries.values() if entry["name"] == "permissions.defaultMode"]
    modes = [entry for entry in mode_entries
             if scopes.get(entry["source"]) != "project" and
             (entry["observations"][0] == "bypassPermissions" or
              entry["observations"][0] == "auto" and entry["source"] not in disabled)]
    global_modes = {entry["source"]: entry for entry in modes if len(entry["observations"]) == 1}
    project_modes = [entry["observations"][0] for entry in mode_entries if scopes.get(entry["source"]) == "project"]
    project = project_modes[0] if project_modes else None
    user_mode = len(project_modes) < len(mode_entries)
    built_in = None
    discovered_auto = False
    if (user and not disabled and project != "bypassPermissions" and (project == "auto" or not user_mode)
            and not any(gap.endswith(": permissions.defaultMode is unsupported or invalid; its value was withheld.")
                        for gap in gaps)):
        anchor = entries.get(f"{user}:sandbox.enabled") or entries.get(f"{user}:settings")
        modes = [anchor] if anchor else []
        discovered_auto = anchor is not None
        built_in = None if project in (None, "auto") else "VS Code"
    risks = []
    for entry in modes:
        sources = list(discovered_files) if discovered_files else [entry["source"]]
        state = unsandboxed(sources, entries, gaps)
        mode = entry["observations"][0] if entry["name"] == "permissions.defaultMode" else built_in
        if state:
            notes = []
            if entry["name"] != "permissions.defaultMode":
                notes.append(READ_CHECKS["auto"] if project == "auto" else
                             READ_CHECKS["project"].format(project) if project else "")
                restated = False
                if mode is None:
                    if user in mode_omissions:
                        mode_omissions[user] = True
                        restated = True
                    elif (missing := f"{user}: {MISSING_FILE_MODE}") in gaps:
                        gaps[gaps.index(missing)] = f"{user}: {MISSING_FILE_AUTO}"
                        restated = True
                if not restated:
                    notes.append(READ_CHECKS["version"])
            notes.append(READ_CHECKS.get(state, ""))
            risk = {"rule": READS, "entry": entry["id"], "incidents": list(READ_INCIDENTS),
                    "explanation": f"{READ_MODES[mode]} {READ_SANDBOX[state]} {read_why()}",
                    "advice": read_what()}
            if any(notes):
                risk["check"] = " ".join(filter(None, notes))
            risks.append(risk)
            if mode != "bypassPermissions":
                risks += process_risks(entry["id"], sources, competing_rules)
        mode_anchor = f"{user}:permissions.defaultMode" if discovered_auto and not user_mode else entry["id"]
        mode_risks = []
        if mode != "bypassPermissions":
            mode_risks = (auto_mode_command_risks(mode_anchor, sources, competing_rules, can_run_unsandboxed=bool(state))
                          + peer_risks(mode_anchor, sources, entries, scopes, discovered_files)
                          + host_risks(mode_anchor, sources, entries, gaps, scopes, user_settings_location))
        explicit = global_modes.get(entry["source"])
        if explicit:
            global_mode = explicit["observations"][0]
            if global_mode != "bypassPermissions" or not bypass_turned_off(entries, sources):
                mode_risks += global_instruction_risks(explicit["id"], sources, competing_rules, global_mode)
        elif entry["name"] != "permissions.defaultMode" and not user_mode and built_in is None:
            mode_risks += global_instruction_risks(mode_anchor, sources, competing_rules, version_reported=bool(state))
        if mode_risks and mode_anchor not in entries:
            entries[mode_anchor] = {"id": mode_anchor, "source": user, "name": "permissions.defaultMode",
                                    "kind": "setting", "observations": ["absent"], "facts": {}}
        risks += mode_risks
    return risks, discovered_auto


def subagent_workflow_advice(sources, entries, usage_asks):
    configured = set().union(*(usage_asks.get(source, ()) for source in sources))
    disabled = any(entries.get(f"{source}:{claude.DISABLE_WORKFLOWS}", {}).get("observations") == ["true"]
                   for source in sources)
    advice = ["Subagents and dynamic workflows can use your allowance quickly when one request launches many agents."]
    for tool in claude.USAGE_ASK_TOOLS:
        if tool in configured:
            advice.append(f"The scan found `{tool}` in `permissions.ask`.")
        elif tool == "Agent":
            advice.append("Add `Agent` to `permissions.ask` to request approval for Agent tool calls.")
        elif not disabled:
            advice.append("Add `Workflow` to `permissions.ask`.")
    if disabled:
        advice.append("The scan found `disableWorkflows: true`.")
    else:
        advice.append("Claude Code evaluates the Workflow ask rule in `claude -p` and the Agent SDK. "
                      "The interactive workflow approval is separate. In the CLI, auto mode can skip it after "
                      "the first approval or when ultracode is on, and bypass mode skips it.")
        advice.append("Set `disableWorkflows` to `true` to turn off workflows, including `/deep-research`.")
    advice.append("In Claude Code 2.1.257 or later, set `CLAUDE_CODE_SUBAGENT_MODEL` to a lower-cost model and "
                  "`CLAUDE_CODE_SUBAGENT_MODEL_FORCE` to `1` in `env`. "
                  "Forks and skills set to inherit the model still use the parent model. "
                  "Live approvals depend on the session and its other controls.")
    return " " + " ".join(advice)


def bash_allowance_advice(source, entries, gaps, discovered_files, project_unread):
    sources = discovered_files or (source,)
    enabled, _ = sandbox_setting("enabled", sources, entries, gaps)
    auto, origin = sandbox_setting("autoAllowBashIfSandboxed", sources, entries, gaps)
    advice = WHAT["saved_approval", "broad: every command"]
    if project_unread or enabled != "true" or auto != "true":
        return advice
    location = discovered_files[origin] if discovered_files else f"<{origin}>"
    return (advice + " If these settings apply, eligible sandboxed Bash "
            "commands can still run without asking. To use regular permission checks, keep the sandbox enabled and "
            f"set `sandbox.autoAllowBashIfSandboxed` to `false` in `{location}`.")


RELIES = "This project relies on "
RELIES_ON_PROMPTS = RELIES + "permission prompts, and your user settings turn them off."
NOTHING_LEFT = "Nothing in your user or project settings blocks or asks about a command."
RELIES_ON_RULES = (RELIES + "the {} in your user and project settings, and your user settings turn permission "
                   "prompts off.{} stay-safe didn't check what they cover.")
ALLOW_UNLIMITED = "The project's allow rules don't limit Claude Code in this mode."
SERVERS_UNASKED = "The servers in `.mcp.json` can start without asking once you trust the folder."
SERVERS_UNREAD = object()
SERVERS_BYPASS = object()
RELIANCE_ADVICE = ("Before you trust this folder, choose another permission mode for this project, for example with "
                   "`claude --permission-mode default`, or open it in a container.")
RELIANCE_HOW = ("Repository settings could run commands on collaborators' machines, and intruders changed Claude Code "
                "project settings to download a backdoor. A crafted command got past another agent's command "
                "allowlist. Malware tried to start installed agents with approvals skipped.")
MODE_INVALID = "permissions.defaultMode is unsupported or invalid; its value was withheld."
RULES_UNREAD = ("permissions must be a table.", "permissions.deny must be a list of rule strings. Its rules were not evaluated.",
                "permissions.ask must be a list of rule strings. Its rules were not evaluated.")
RULE_UNREAD = re.compile(r"Rule \d+ in permissions\.(?:deny|ask) ")
HOOKS_UNREAD = ("hooks is not an object of hook events; its hooks were not evaluated.",
                "hooks contains an event that is not a list of matcher groups; it was not evaluated.",
                "hooks contains a matcher group without a list of handlers; it was not evaluated.",
                "hooks contains a handler that is not a valid hook; it was not evaluated.")


def flag_bypass_setting(entries, gaps, scopes):
    if bypass_turned_off(entries, scopes):
        return None
    user = next((source for source, scope in scopes.items() if scope == "user"), None)
    skip = entries.get(f"{user}:skipDangerousModePermissionPrompt")
    mode = entries.get(f"{user}:permissions.defaultMode")
    if (skip and skip["observations"] == ["true"] and f"{user}: {MODE_INVALID}" not in gaps
            and (mode is None or mode["observations"] != ["bypassPermissions"])):
        return skip
    return None


def project_reliance(entries, gaps, scopes, competing_rules, mcp_present, project_unread, *, from_flag=False):
    project = [source for source, scope in scopes.items() if scope == "project"]
    if not (project or mcp_present):
        return None
    unread = project_unread or any(gap in LOCAL_GAPS for gap in gaps)
    mode_set = project_bypass = False
    for source in scopes:
        mine = [gap.partition(": ")[2] for gap in gaps if gap.startswith(f"{source}: ")]
        if f"{source}:permissions.disableBypassPermissionsMode" in entries:
            return None
        unread = unread or BYPASS_DISABLE_INVALID in mine or any(
            gap in RULES_UNREAD + HOOKS_UNREAD or RULE_UNREAD.match(gap) for gap in mine)
        if source in project:
            mode = entries.get(f"{source}:permissions.defaultMode")
            if mode and mode["observations"] == ["bypassPermissions"]:
                project_bypass = True
            elif mode:
                mode_set = True
            unread = unread or MODE_INVALID in mine
    if not from_flag and mode_set and not (project_unread or any(gap in LOCAL_GAPS for gap in gaps)):
        return None
    if unread:
        return SERVERS_UNREAD if not from_flag and servers_unasked(entries, scopes) else None
    if project_bypass and not from_flag:
        return SERVERS_BYPASS if servers_unasked(entries, scopes) else None
    kinds = {kind for source in scopes for kind in competing_rules.get(source, ((), ()))[1]}
    hooks = [record for entry in entries.values() if entry["kind"] == "hook" and entry["source"] in scopes
             for record in entry["facts"]["handlers"] if record["event"] == "PreToolUse"
             and not record["background"]]
    pretool = any(record["state"] == "active" for record in hooks)
    uncertain = any(record["state"] == "unknown" for record in hooks)
    named = [label for label, found in (("deny rules", "deny" in kinds), ("ask rules", "ask" in kinds),
                                        ("`PreToolUse` hooks", pretool)) if found]
    allows = any(entry["kind"] == "allow rule" and entry["source"] in project for entry in entries.values())
    unasked = servers_unasked(entries, scopes, active_only=from_flag)
    if from_flag:
        return flag_reliance(named, uncertain, allows, unasked)
    if named:
        only = "" if uncertain else " They are the only rules left there."
        parts = [RELIES_ON_RULES.format(series(named, " and "), only)]
    elif uncertain:
        parts = ["Your user settings turn off permission prompts."]
    else:
        parts = [f"{RELIES_ON_PROMPTS} {NOTHING_LEFT}"]
    if uncertain:
        parts.append("Hook state unknown. Check the PreToolUse settings before relying on them.")
    if allows:
        parts.append(ALLOW_UNLIMITED)
    if unasked:
        parts.append(SERVERS_UNASKED)
    return " ".join([*parts, RELIANCE_ADVICE])


def flag_reliance(named, uncertain, allows, unasked):
    parts = [f"If you {FLAG_BYPASS}, Claude Code skips its usual permission prompts.",
             "Your saved setting skips the bypass warning. Starting in bypass depends on how you launch Claude Code, "
             "which stay-safe can't see."]
    if named:
        parts.append(f"Your inspected settings include {series(named, ' and ')}. stay-safe didn't check what they cover.")
    elif not uncertain:
        parts.append("With no deny rules, ask rules or active pre-tool hooks in these settings, the project relies on "
                     "permission prompts.")
    if uncertain:
        parts.append("Check the pre-tool hooks before relying on them because their hook state is unknown.")
    if allows:
        parts.append("The project's allow rules won't limit commands in bypass mode.")
    if unasked:
        parts.append("In bypass mode a project server in `.mcp.json` can start without asking once you trust the folder.")
    parts.append("Before trusting this folder, you can leave the flag off or open the project in a container.")
    return " ".join(parts)


def servers_unasked(entries, scopes, *, active_only=False):
    user = [source for source, scope in scopes.items() if scope == "user"]
    skips = any(entries.get(f"{source}:skipDangerousModePermissionPrompt", {}).get("observations") == ["true"]
                for source in user)
    return skips and any(from_mcp_file(entry["source"]) and entry["kind"] == "MCP server"
                         and not entry["observations"][-1].startswith("rejected")
                         and (not active_only or "state_note" not in entry) for entry in entries.values())


def sandbox_mode_change(source, entries, gaps, discovered_files, project_unread):
    override_check = (" Check .claude/settings.local.json, --settings and managed settings for overrides."
                      if discovered_files else " Check where this snapshot applies in settings precedence.")
    if project_unread:
        return (" Check .claude/settings.json first. stay-safe could not check whether it overrides the user file's "
                "sandbox settings. Review the project file before deciding where to change "
                f"sandbox.autoAllowBashIfSandboxed.{override_check}")
    sources = discovered_files or (source,)
    enabled, broken = sandbox_setting("enabled", sources, entries, gaps)
    if enabled == "invalid":
        field = "sandbox" if f"{broken}: sandbox must be a table." in gaps else "sandbox.enabled"
        place = discovered_files[broken] if discovered_files else "this file"
        valid = [other for other in sources if sandbox_setting("enabled", (other,), entries, gaps)[0] != "invalid"]
        if found := whole_bash_deny(valid, entries):
            return (f" stay-safe can't read {field} in {place}. Rule {found[1]} in permissions.deny in "
                    f"{discovered_files[found[0]]} still denies all of Bash. If that rule applies after you switch to "
                    f"default, it keeps Bash blocked, including sandboxed commands. Correct {field} in {place} using a "
                    f"text editor and run stay-safe again.{override_check}")
        return (f" stay-safe can't read {field} in {place}, so it can't tell whether eligible sandboxed Bash commands "
                f"could still run without a prompt after you switch to default. Correct {field} in {place} using a "
                f"text editor and run stay-safe again.{override_check}")
    if enabled != "true":
        return ""
    auto, origin = sandbox_setting("autoAllowBashIfSandboxed", sources, entries, gaps)
    if auto in ("true", "unset"):
        if found := whole_bash_deny([source, *(other for other in sources if other != source)], entries):
            where = "" if found[0] == source else f" in {discovered_files[found[0]]}"
            return (f" If the settings checked apply after the mode change, rule {found[1]} in permissions.deny{where} "
                    f"keeps Bash blocked, including sandboxed commands.{override_check}")
    if auto == "unset":
        subject = "The settings checked omit" if len(sources) > 1 else "This file omits"
        return (f" {subject} sandbox.autoAllowBashIfSandboxed. If the settings checked apply, switching to default "
                "can still leave eligible sandboxed Bash commands running without a prompt before v2.1.324. "
                f"From v2.1.324, the default uses regular permission checks.{override_check}")
    location = f" in {discovered_files[origin]}" if discovered_files else ""
    if auto == "invalid":
        return (f" Check the invalid sandbox.autoAllowBashIfSandboxed value{location} before relying on "
                "the mode change for Bash approval.")
    if auto == "true":
        return (" If the settings checked apply, changing only the permission mode leaves sandbox.autoAllowBashIfSandboxed "
                "set to true, so eligible sandboxed Bash commands can still run without a prompt. "
                f"To request regular permission checks, set that sandbox option{location} to false.{override_check}")
    return ""


def startup_advice(records):
    choices = []
    for record in records:
        choice = STARTUP_CHOICES.get(record.get("startup_command"))
        effect = choice[1] if choice else ("This command's purpose is unknown. Keep it if you trust the command it "
                                          "runs. Stricter: remove it to stop this entry from starting it.")
        choices.append(f"For {where(record)}: {effect}")
    what = choices[0] if len(choices) == 1 else "Choose which startup action to keep.\n\n- " + "\n- ".join(choices)
    if any(record.get("startup_command") for record in records):
        what += (" On Windows without Git Bash, Claude Code runs the command in PowerShell, "
                 "where these POSIX command descriptions may not hold.")
    return what


def hook_failure_notes(details):
    pretool = [record for record in details["handlers"] if record["event"] == "PreToolUse" and claude.decision_hook(record)
               and record["kind"] in ("command", "http") and not record.get("zero_ending")]
    if not pretool:
        return []
    notes = [HOOK_CHECK_SCOPE]
    if any(record["kind"] == "command" and record["on_failure"] is None and not record["exec"] for record in pretool):
        notes.append(WINDOWS_HOOK_FAILURE)
    local_note = details.get("failure_context", DEFAULT_FAILURE_CONTEXT)[1].strip()
    if local_note and any(record["on_failure"] == "block" for record in pretool):
        notes.extend(re.split(r"(?<=\.) ", local_note))
    return notes


def hook_advice(rule, details, path):
    running = [record for record in details["handlers"] if runs(record)]
    places = [where(record) for record in running]
    plugin = "from_plugin" in details
    failure_context = details.get("failure_context", DEFAULT_FAILURE_CONTEXT)
    if len(running) > 1 or any(record["invalid"] or record.get("missing_script") or decides(record)
                              or effect(record, False) for record in running):
        change = hook_entries(running, path, plugin, failure_context)
    elif plugin:
        change = ""
    elif len(places) == 1:
        change = f"*Change it:* in {path}, remove {places[0]} using a text editor."
    else:
        change = f"*Change it:* in {path}, remove only the hook you don't want: {series(places, ', or ')}. Use a text editor."
    if any(record["invalid"] for record in running):
        if rule == "network_access":
            check = f"*Check:* In {path}, review each HTTP hook's configured `url` and who controls it."
            why = "A working HTTP hook can send event details such as commands, file paths and prompts."
        else:
            check = (f"*Check:* In {path}, review the configured `command` and any `args` for each hook. "
                     "Read any script they name before trusting it.")
            why = WHY[rule]
        if details["allowlist"]:
            check += " Check which configured addresses `allowedHttpHookUrls` permits."
        if details["project"]:
            check += " In a git repository, `git log -p -- .claude/` shows who changed the settings and scripts there."
        return ("If you need this automation, review the invalid fields below before relying on these hooks. "
                "Fixing a skipped hook can make it start running.", change, check, why)
    owner = "this hook's" if len(running) == 1 else "each hook's"
    what = (WHAT[rule, HTTP] if rule == "network_access" else
            "Keep a hook if you rely on the automation it provides when this event occurs. "
            "Remove the hook to stop this entry from calling the program. Other hooks can still run the same command.")
    if rule == "network_access":
        check = (f"*Check:* In {path}, {owner} `url` is the address it sends to. Find out who controls it before you "
                 "trust it.")
        if details["allowlist"]:
            what = ("Keep the hook if its recipient needs those event details. Remove it to stop this handoff, or check that "
                    "`allowedHttpHookUrls` lists only addresses you trust.")
    else:
        if not any(record["exec"] for record in running):
            target = f"{owner} `command` is what it runs"
        elif len(running) == 1:
            target = "this hook's `command` and its `args` list are what it runs, so a script can be named in either"
        else:
            target = ("each hook's `command` is what it runs, and for a hook with `args`, its `args` list too, so a "
                      "script can be named in either")
        check = (f"*Check:* In {path}, {target}. If it runs a script file, check that file too: changes to the script "
                 f"don't show in {path}. Find out who wrote them before you trust them.")
    if details["project"]:
        check += " In a git repository, `git log -p -- .claude/` shows who changed the settings and scripts there."
    why = WHY[rule, HTTP] if rule == "network_access" else WHY[rule]
    return what, change, check, why


def read_context(explanation):
    if explanation in SELECTED_READ_TITLES.values():
        state = next(state for state, text in SELECTED_READ_TITLES.items() if text == explanation)
        mode = ""
    else:
        state = next(state for state, text in READ_SANDBOX.items() if explanation.endswith(text))
        mode = explanation.removesuffix(READ_SANDBOX[state]).strip()
    return mode, READ_SANDBOX_CHECK[state]


def finding(risk, path, number, details=None, source_scope=None, cloud=False, hosted=False, *, stated, opening_conditions,
            shared_project_approval, mcp_startup_findings, finding_number, push_settings_detail=PUSH_SETTINGS_DETAIL,
            user_settings_location=DEFAULT_USER_SETTINGS_LOCATION, failure_notes="", sandbox_edit_path=None):
    from .report import FINDINGS
    rule = risk["rule"]
    if rule == CLAUDE_STARTUP.id:
        if risk["entry"] == claude_startup.LIVE_BYPASS:
            return ("Claude Code reported bypass mode before this scan", risk["explanation"],
                    "The permission mode Claude Code passed to the Stay Safe plugin.",
                    f"*What to do:* {risk['advice']}")
        title = ("Bypass mode is available from startup" if risk["configured_evidence"] == [claude_startup.ALLOW]
                 else "Claude Code started with a flag that turns off permission prompts")
        return title, risk["explanation"], "The launch options of this Claude Code session.", f"*What to do:* {risk['advice']}"
    if rule == MANAGED_SETTINGS_MODE.id:
        title, _, detail = risk["explanation"].rpartition(". ")
        title += "."
        observed = ("Stay Safe uses the link's text for this check." if claude.MANAGED_LINK_OUTSIDE in risk["configured_evidence"]
                    else "Stay Safe checked the owner and mode of the file or folder.")
        return (title, f"**{title}** {detail}", f"{observed} The related incident involved changes to project settings.",
                f"*What to do:* {risk['advice']}")
    if rule in WINDOWS_MANAGED_RULES:
        title = ("Windows user registry supplies local policy" if rule == USER_MANAGED_SETTINGS.id
                 else "Legacy Windows policy file remains")
        observed = ("Stay Safe found policy keys in the user registry and checked the local source order."
                    if rule == USER_MANAGED_SETTINGS.id else "Stay Safe checked the file's presence by metadata.")
        return title, risk["explanation"], observed, f"*What to do:* {risk['advice']}"
    if rule == "broad_workspace_trust":
        title = risk["explanation"]
        return (title, f"**{title}**", "Mitiga reported a trust mark recorded for a project before it was cloned.",
                f"*What to do:* {risk['advice']}")
    if rule == "startup_connection":
        title, _, detail = risk["explanation"].partition(". ")
        title += "."
        return title, f"**{title}** {detail}", STARTUP_HOW, f"*What to do:* {risk['advice']}"
    if rule == SHELL_PREFIX.id:
        subject, _, detail = risk["explanation"].partition(". ")
        title = "Your user settings choose a shell prefix" if source_scope == "user" else "Project chooses a shell prefix"
        return (title, f"**{subject} in {path}.** {detail}",
                "A reported incident involved commands forwarded beyond a sandbox.",
                f"*What to do:* {risk['advice']}")
    if rule == MODEL_GATEWAY.id:
        title, _, detail = risk["explanation"].partition(". ")
        return (title, f"**{title}.** {detail}", FINDINGS[rule]["how"],
                f"*What to do:* {risk['advice']}\n\n*Change it:* Edit `env` in {path}.")
    if rule == ALLOWED_DOMAINS.id:
        title, _, detail = risk["explanation"].partition(". ")
        return (title, f"**{title} in {path}.** {detail}", FINDINGS[rule]["how"],
                f"*What to do:* {risk['advice']}")
    if rule == KUBERNETES_MCP.id:
        title, _, detail = risk["explanation"].partition(". ")
        return title, f"**{title}.**", detail, f"*What to do:* {risk['advice']}"
    if rule == MCP_READ_ONLY_WARNING.id:
        title, _, detail = risk["explanation"].partition(". ")
        return title, f"**{title}.** Configured in {path}.", detail, f"*What to do:* {risk['advice']}"
    if rule in (PARENT_INSTRUCTION.id, GLOBAL_INSTRUCTIONS.id):
        title, _, detail = risk["explanation"].partition(". ")
        advice = f"*What to do:* {risk['advice']}"
        if rule == GLOBAL_INSTRUCTIONS.id:
            settings = "$CLAUDE_CONFIG_DIR/settings.json" if os.environ.get("CLAUDE_CONFIG_DIR") else "~/.claude/settings.json"
            advice += (f"\n\n*Change it:* Edit `{settings}` and keep your existing rules."
                       "\n\n*Check:* Scan again to see whether the warning clears.")
        return title, f"**{title}.** {detail}", FINDINGS[rule]["how"], advice
    if rule in (EXTERNAL_IMPORT.id, HIDDEN_INSTRUCTION.id, UNREVIEWED_PROGRAM.id, PROJECT_MEMORY.id):
        title, _, detail = risk["explanation"].partition(". ")
        lead = f"**{title.removesuffix('.')}.**"
        return title, f"{lead} {detail}".rstrip(), FINDINGS[rule]["how"], f"*What to do:* {risk['advice']}"
    if rule == "known_worm_hook":
        title, lead, how, step = worm_finding(risk, path, details, cloud)
        return title, lead, how, step + (f" {risk['check']}" if "check" in risk else "")
    title = risk["explanation"].removesuffix(" " + read_why())
    reliance = risk.get("project_reliance")
    if details is not None:
        records = details["handlers"]
        if any(hook_coverage_limit(record) for record in records) or sum(bool(r.get("missing_script")) for r in records) > 1:
            title = hook_headline(rule, details, cloud, include_coverage=False, group_missing=True)
    if rule == "network_access" and details is not None:
        title = title.replace(" " + SKIPS_WRITE.format(GUARD_CHECK["http"]).rstrip(), "")
    lead = f"**{title}**"
    what = risk["advice"] if "advice" in risk else WHAT[rule, scope(risk)]
    why = read_why() if rule == READS else WHY.get((rule, scope(risk)), WHY[rule])
    if rule == "commands_without_prompts" and source_scope == "project":
        return (title, f"{lead} {why}", FINDINGS[rule]["how"],
                "*What to do:* Run `claude --version`. If the session uses bypass, change the setting or startup "
                "flag that selects it for that version. Keep bypass only for work you intend to run unattended "
                "with access you control." + (f"\n\n{what}" if "advice" in risk else ""))
    if risk["entry"].startswith("plugin-") and ":monitors." in risk["entry"]:
        reach = MONITOR_IF_ALLOWED if "state_note" in risk else MONITOR_RUNS
        title = risk["explanation"].removesuffix(" " + reach)
        return (title, f"**{title}** {reach} {why}", FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            "*Check:* In the plugin's cached `monitors/monitors.json`, this monitor's `command` is what it runs."]))
    if risk["entry"].startswith("plugin-") and ":mcpServers." in risk["entry"]:
        title, _, package = risk["explanation"].removesuffix(" " + PLUGIN_MCP_STARTS).partition(" on your computer. ")
        title += "" if title.endswith(" on your computer.") else " on your computer."
        package = f"{package} " if package else ""
        return (title, f"**{title}** {package}{PLUGIN_MCP_STARTS} {why}", FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            "*Check:* In the plugin's cached `.mcp.json`, this server's `command` and `args` are what it runs."]))
    if rule == "computer_use":
        title = risk["explanation"].removesuffix(" " + COMPUTER_USE_REACH)
        return (title, f"**{title}** {COMPUTER_USE_REACH} {why}", FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* `enabledMcpServers` under this project's entry in `projects` in {path} lists `computer-use`, "
            "and `/mcp` in this project shows it as enabled."]))
    if risk["entry"].startswith(f"{LOCAL_MCP_SOURCE}:"):
        title, rest = LOCAL_MCP_TITLE.fullmatch(risk["explanation"]).groups()
        runs_what = ("`headersHelper` is the command it runs" if "`headersHelper`" in title
                     else "`command` and `args` are what it runs")
        return (title, f"**{title}** {rest} {why}", FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* Under this project's entry in `projects` in {path}, this server's {runs_what}. If it names a "
            "script, check that file too."]))
    if risk["entry"].startswith(f"{USER_MCP_SOURCE}:"):
        title, _, loads = risk["explanation"].partition(" in every project. ")
        title += " in every project."
        return (title, f"**{title}** {loads} {why}", FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* Under the top-level `mcpServers` in {path}, this server's `command` and `args` are what it "
            "runs. If they name a script, check that file too."]))
    if from_mcp_file(risk["entry"]):
        title, _, approval = risk["explanation"].partition(" on your computer. ")
        title += " on your computer."
        conditions = []
        if shared_project_approval and MCP_AFTER_TRUST in approval:
            approval = approval.replace(" approves it" + MCP_AFTER_TRUST, " lists this server as approved.")
            conditions.append(MCP_PROJECT_TRUST)
        if MCP_WITHOUT_ASKING in approval or MCP_WITHOUT_ASKING in mcp_startup_findings:
            approval = approval.replace(" " + MCP_WITHOUT_ASKING, "")
            conditions.append(MCP_WITHOUT_ASKING)
        if trust := risk.get("workspace_trust"):
            conditions.append(trust)
        startup = ""
        earlier_findings = set()
        for condition in conditions:
            if condition in mcp_startup_findings:
                earlier_findings.add(mcp_startup_findings[condition])
            else:
                startup += f" {condition}"
                mcp_startup_findings[condition] = finding_number
        if earlier_findings:
            links = series([finding_links([number]) for number in sorted(earlier_findings)], " and ")
            startup += f" See {links} for when this server starts without asking."
        return (title, f"**{title}** {approval} {why}", FINDINGS[rule]["how"], "\n\n".join([
            f"*What to do:* {risk['advice']}",
            f"*Check:* In {path}, this server's `command` and `args` are what it runs. If they name a script, "
            "check that file too." + (" In a git repository, `git log -p -- .mcp.json` shows who changed it."
                                      if path == f"`{MCP_FILE}`" else "") + startup]))
    how = FINDINGS[rule]["how"]
    if details is not None:
        what, change, check, why = hook_advice(rule, details, path)
        if "check" in risk:
            check += f" {risk['check']}"
        if failure_notes:
            check += f" {failure_notes}"
        if from_branch(rule, details, cloud):
            check += BRANCH_REVIEW
            if not (details.get("private_hooks_off") or details.get("managed_hook_block")):
                check += BRANCH_CHECK
        if rule == "configured_program":
            records = details["handlers"]
            decision = command_decision(records, None if hosted or details.get("managed_hook_block")
                                        else source_scope or "selected")
            running = [record for record in records if runs(record)]
            missing = [record for record in records if record.get("missing_script")]
            if decision:
                title, what, permission = decision
                if details.get("managed_hook_block"):
                    title = "If this hook policy does not apply, " + title[0].lower() + title[1:]
                if permission and not hosted and "from_plugin" not in details:
                    if source_scope == "project" and not details.get("managed_hook_block"):
                        check += KEEP_COPY
                    if KEEP_LIMIT not in stated:
                        check += KEEP_LIMIT
                        stated.add(KEEP_LIMIT)
                named = sum(decides(record) for record in records) if permission else 0
                if missing:
                    title = f"{missing_script_headline(missing)} {title}"
                lead = f"**{title}**" + (f" {permission}" if permission else "")
                if "from_plugin" in details:
                    held = "This hook is" if len(running) == 1 else "These hooks are"
                    lead += f" {held} in the cached hooks file of {details['from_plugin']}."
                lead += hook_trust(running, details, cloud, named=named) + branch_notes(rule, details, cloud)
            elif len(missing) > 1 and len(missing) == len(running):
                short = missing_script_headline(missing)
                lead = f"**{short}**{title.removeprefix(short)}"
                title = short
            startup = [r for r in running if r["event"] == "SessionStart" and not r["invalid"]]
            if details["project"] and startup:
                prefix = what + "\n\n" if decision or any(r["invalid"] for r in running) else ""
                what = prefix + startup_advice(startup)
                check += (" Preview the edit before saving. Remove only the chosen handler and leave the other hooks and "
                          "permissions in place. To undo, restore that handler in its original position. "
                          "Rerun stay-safe to check the result.")
        how += GOAL_LOOP if keeps_working(details) else ""
        if details.get("managed_hook_block"):
            what = ("Check with your administrator before relying on this hook. Review the hook as described below "
                    "if it can run in another setup. " + what)
        if "from_plugin" in details:
            return (title, f"{lead} {why}", how,
                    "\n\n".join(filter(None, [f"*What to do:* {details['plugin_advice']}", change,
                                                 f"*Check:* {failure_notes}" if failure_notes else ""])))
    elif rule == "configured_program":
        name = risk["entry"].partition(":")[2]
        title = f"`{name}`"
        change = f"*Change it:* Remove `{name}` from {path} using a text editor."
        field = f"{name}.command" if name in WORKSPACE_COMMANDS else name
        check = (f"*Check:* Read the command in `{field}` in {path}. If it calls a script, read that script "
                 "before you trust it.")
        if cloud:
            what = ("The cloud runtime's use of this command was not checked. If you also run this file locally, "
                    "remove the setting only if you no longer need the local integration.")
        elif name == "sshHostCommands":
            what = ("Keep the connection commands you use to create Desktop machines. Removing the entire setting "
                    "removes all commands listed here, including ones you still use.")
        elif name == "processWrapper":
            what = ("Keep the launcher if your background sessions or teammates depend on it. Removing this "
                    "setting stops this file from choosing the launcher; the environment can still supply one.")
        elif name in HELPER_USE:
            if name == "otelHeadersHelper":
                what = ("Keep this helper if your telemetry service needs its headers. Removing it stops this file "
                        "from supplying them; telemetry that relies on those headers may stop working.")
            else:
                what = ("Keep this helper if you rely on it for credentials. Removing it stops this file from "
                        "supplying the command. Check that you have another way to authenticate before removing it.")
        if name == "sshHostCommands":
            change = (f"*Change it:* For an unused connection, remove only its entry from `sshHostCommands` in "
                      f"{path}. Remove `sshHostCommands` from {path} only if you want to drop every connection "
                      "command in this file.")
            why = "Changing an entry’s command or the script it calls changes what Desktop can run on your computer."
            check = (f"*Check:* Read the `command` field in each connection under `sshHostCommands` in {path}. "
                     "If it calls a script, read that script before you trust it.")
        if PROJECT in risk["configured_evidence"]:
            check += " In a git repository, `git log -p -- .claude/` shows who changed the settings and scripts there."
        if name in COMMAND_MESSAGES and not cloud:
            command = {"project": "the project’s command", "user": "the command from your user settings"}.get(
                source_scope, "the selected file’s command")
            title_template, trigger = COMMAND_MESSAGES[name]
            subject = "this project’s command" if name == "apiKeyHelper" and source_scope == "project" else command
            title = title_template.format(subject)
            advice = (f"*What to do:* If someone changes that command, {trigger} could run code you didn’t intend. "
                      f"To stop using {command}, remove `{name}` from {path}.")
            cost = {"apiKeyHelper": "Check that you have another way to authenticate before removing it.",
                    "fileSuggestion": "Removing it gives up the custom file suggestions this command supplies.",
                    "statusLine": "Removing it gives up the status display this command supplies."}[name]
            return title, lead, FINDINGS[rule]["how"], f"{advice} {cost}\n\n{check}"
    elif rule == PEERS.id:
        change = "*Change it:* Add one of these settings. Keep any existing entries."
        check = ("*Check:* Run `claude --version`. Managed settings and `--settings` can also set "
                 "`crossSessionInbound` and `autoMode.classifyAllShell`, and stay-safe can't see them.")
    elif rule in (INSTRUCTED_PUSHES.id, INSTRUCTED_DATABASE.id):
        change = ("*Change it:* Add the rule to `permissions.ask` in `.claude/settings.json` to cover everyone who uses "
                  "this project, or in your user settings to cover every project. Keep any existing entries.")
        check = ("*Check:* Review `permissions.ask` and `permissions.deny` in your settings files, then scan again. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can also hold rules stay-safe "
                 "doesn't read.")
        if rule == INSTRUCTED_DATABASE.id:
            title, _, detail = risk["explanation"].partition(". ")
            title = title.removesuffix(".")
            lead = f"**{title}.** {detail}".rstrip()
            if ENV_UNSURE in detail:
                change = "*Change it:* Edit a settings file only when your check finds a rule missing."
        else:
            why = why.format(push_settings_detail)
    elif rule == INSTRUCTED_ENV_READS.id:
        change = ("*Change it:* Add the settings to `.claude/settings.json` to cover everyone who uses this project. "
                  "Keep any existing entries.")
        check = ("*Check:* Review `permissions.deny` and `sandbox` in your settings files, then scan again. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can also hold settings stay-safe "
                 "doesn't read.")
        if ENV_UNSURE in risk["explanation"]:
            change = "*Change it:* Edit a settings file only when your check finds a setting missing."
    elif rule in (INSTRUCTED_EDITS.id, INSTRUCTED_DELETES.id, INSTRUCTED_NETWORK.id):
        change = ("*Change it:* Make the change in `.claude/settings.json` to cover everyone who uses this project, or "
                  "in your user settings to cover every project. Keep the existing entries you still need.")
        check = ("*Check:* Review `permissions.deny` and `sandbox` in your settings files, then scan again. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can also hold settings stay-safe "
                 "doesn't read.")
        if ENV_UNSURE in risk["explanation"]:
            change = "*Change it:* Edit a settings file only when your check finds a setting missing."
    elif rule == HOSTS.id:
        what = ("Claude Code skips `sandbox.network.strictAllowlist` in project settings. "
                f"{HOSTS_MANAGED_SETTING}. {HOSTS_DOMAIN_LISTS}")
        change = (f'*Change it:* Add `"strictAllowlist": true` under `sandbox.network` in {user_settings_location}. '
                  "Keep any existing entries.")
        check = ("*Check:* Managed settings and `--settings` can also set `strictAllowlist` or "
                 "`allowManagedDomainsOnly`, and stay-safe can't see them.")
    elif rule == CREDENTIALS.id:
        change = f"*Change it:* Edit `env` in {path}. Keep the entries you still need."
        check = (f"*Check:* Look at the names under `env` in {path}. Other settings files, managed settings and your "
                 "shell can also set variables; this finding covers only this file.")
    elif rule in (SOCKETS.id, UNIX_SOCKET.id):
        change = f"*Change it:* Edit `sandbox.network` in {path}. Keep any other entries."
        check = (f"*Check:* Look at `allowUnixSockets` and `allowAllUnixSockets` under `sandbox.network` in {path}, "
                 "then scan again. Other settings files, `--settings` and managed settings can add sockets too.")
    elif rule in (EXCLUDED_COMMANDS.id, BROAD_WRITES.id):
        return title, f"{lead} {why}", how, "\n\n".join([
            f"*What to do:* {what}",
            f"*Check:* Review {risk['exception_locations']} locally, then scan again."])
    elif rule == FALLBACK.id:
        change = (f"*Change it:* `sandbox` in {path}, or ask Claude Code: \"Edit {path} to set "
                  "`sandbox.failIfUnavailable` to `true`; show only what you change.\"")
        check = (f"*Check:* Look for `failIfUnavailable` under `sandbox` in {path}. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can also set it.")
    elif rule in (PROCESSES.id, PUSHES.id, DELETES.id, PLUGIN_INSTALLS.id):
        if rule == PUSHES.id and title.endswith(" " + RELEASE_EXPLANATION):
            title = title.removesuffix(" " + RELEASE_EXPLANATION)
            lead = f"**{title}** {RELEASE_EXPLANATION}"
        elif title == RELEASE_EXPLANATION:
            why = "Publishing a release puts it in front of other people."
            how = ""
        if rule == DELETES.id:
            title = "In auto mode, Bash commands can delete files in your working folder, even with the sandbox on."
            lead = f"**{title}**"
        key = "deny" if rule == PROCESSES.id else "ask"
        change = f"*Change it:* Edit `permissions.{key}` in {path}. Keep any existing entries."
        check = f"*Check:* Review `permissions.ask` and `permissions.deny` in {path}, then scan again."
    elif rule == READS:
        for note in read_context(title):
            if note:
                opening_conditions.setdefault(note, []).append(risk["entry"].partition(":")[0])
        title = READ_TITLE
        lead = f"**{title}** {READ_REACH}"
        path = sandbox_edit_path or path
        change = (f"*Change it:* `sandbox` in {path}, or ask Claude Code: \"Edit {path} to set `sandbox.enabled` to "
                  "`true` and `sandbox.allowUnsandboxedCommands` to `false`; show only what you change.\"")
        check = (f"*Check:* Look for `enabled` and `allowUnsandboxedCommands` under `sandbox` in {path}. "
                 "`.claude/settings.local.json`, `--settings` and managed settings can change them."
                 + (f" {risk['check']}" if "check" in risk else ""))
    elif rule == "commands_without_prompts":
        change = (f"*Change it:* `permissions.defaultMode` in {path}, or ask Claude Code: \"Edit {path} to set "
                  f"`permissions.defaultMode` to `default`; show only what you change.\"")
        if source_scope is None:
            what = ("Check which settings file this snapshot represents and which Claude Code version you use. "
                    "If this file can select bypass mode, set `permissions.defaultMode` to `default` here "
                    "to stop requesting bypass. Separate rules can still allow actions without asking.")
            change = "*Change it:* If another setting or startup flag selects bypass, change that source."
        check = (f"*Check:* Look for `defaultMode` under `permissions` in {path}. A `--permission-mode` flag or "
                 "managed settings can still choose another mode.")
    elif CREDENTIAL_NOTE in risk["configured_evidence"]:
        what = (f"Review rule {number} in `permissions.allow` in {path} locally. If it contains a credential, "
                "remove that rule before sharing the file. Removing it withdraws this shortcut. "
                "If the file was already shared, replace the credential as well.")
        return title, f"{lead} Anyone who can read the file could copy the stored value.", FINDINGS[rule]["how"], f"*What to do:* {what}"
    else:
        change = (f"*Change it:* rule {number} of `permissions.allow` in {path}, or ask Claude Code: \"Show me rule "
                  f"{number} of `permissions.allow` in {path} and remove it; show only what you change.\"")
        check = f"*Check:* Look at `permissions.allow` in {path}."
        blocked = blocked_allowance(risk)
        if rule == "approved_mcp_tools":
            what = risk["advice"]
            if mcp_overridden(risk["configured_evidence"]):
                why = MCP_OVERRIDDEN
        elif blocked:
            what = risk["advice"]
            effect = "cannot permit WebFetch calls" if rule == "network_access" else "has no effect"
            why = (f"Claude Code checks deny rules before allow rules, so this allow rule {effect} while "
                   f"rule {blocked[1]} of `permissions.deny` stays.")
        elif blocked_elsewhere(risk):
            what = risk["advice"]
            why = "Claude Code checks deny rules before allow rules, so this allow rule has no effect while that deny rule stays."
        elif "advice" in risk:
            what = risk["advice"]
    if reliance:
        why += f" {reliance}"
        how += f" {RELIANCE_HOW}"
    return (title, f"{lead} {why}", how,
            "\n\n".join([f"*What to do:* {what}", change, check]))


def flag_winner(source, entries):
    notes = entries.get(f"{source}:disableAllHooks", {}).get("observations", [])
    winner = next((note.removeprefix("overridden by ") for note in notes if note.startswith("overridden by ")), None)
    if winner and entries.get(f"{winner}:disableAllHooks", {}).get("observations", [None])[0] == "true":
        return winner
    return None


INSTRUCTION_GAP = re.compile(re.escape(INSTRUCTION_UNREAD).replace(r"\{\}", "(.+)"))


PLUGIN_OWN_GAPS = tuple(text.partition("{0}")[0] for text in (
    PLUGIN_HOOKS_UNREAD, PLUGIN_NO_WRAPPER, PLUGIN_MODULES, PLUGIN_MANIFEST_HOOKS, PLUGIN_MANIFEST_UNREAD,
    PLUGIN_MANIFEST_MCP, PLUGIN_MCP_UNREAD, PLUGIN_MANIFEST_MONITORS, PLUGIN_MONITORS_UNREAD, PLUGIN_MONITORS_MANIFEST_UNREAD,
    PLUGIN_MONITOR_ENTRY, PLUGIN_BIN_UNREAD))


def gap(text, files, entries, gaps):
    if text.startswith(chalkbadger_data.GAP_PREFIX):
        return f"**Not checked:** {chalkbadger_data.markdown_text(text)}"
    source, separator, message = text.partition(": ")
    if not (separator and (source.startswith(("settings-", "plugin-", USER_MCP_SOURCE, LOCAL_MCP_SOURCE, GLOBAL_CONFIG_SOURCE, TRUST_SOURCE)) or from_mcp_file(source))):
        source, message = None, text
    plugin = source is not None and source.startswith("plugin-")
    label = files.get(source) if source is not None and from_mcp_file(source) else None
    if label and message.replace(label, MCP_FILE, 1) in (MCP_UNREAD, MCP_NOT_AN_OBJECT):
        message = message.replace(label, MCP_FILE, 1)
    lead_step = GIT_LOCAL_GAPS.get(message) or GAPS.get(message)
    startup_key = next((key for key in STARTUP_KEYS if message == STARTUP_INVALID.format(key)), None)
    if startup_key is not None:
        lead_step = (f"**Not checked: `{startup_key}`.** {message}",
                     f"Set `{startup_key}` to `true` or `false`, or remove it.")
    elif message.startswith(AUTO_MODE_GAP):
        lead, step = GAPS[AUTO_MODE_GAP]
        lead_step = lead, step + message.removeprefix(AUTO_MODE_GAP)
    elif message.startswith(claude.UNREAD_HTTP_LIST.partition("{}")[0]):
        detail = message.replace("allowedHttpHookUrls", "`allowedHttpHookUrls`").replace(
            ".claude/settings.local.json", "`.claude/settings.local.json`").replace("--settings", "`--settings`")
        lead_step = (f"**Not checked: whether HTTP hooks stay blocked.** {detail}",
                     "Look for `allowedHttpHookUrls` in those settings.")
    elif message.startswith(JSON_STOPPED):
        lead_step = (f"**stay-safe couldn't read this file.** {message}", "Check the syntax around that line and run again.")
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
    elif message in (MISSING_FILE_MODE, MISSING_FILE_AUTO) and files and (
            any(g in LOCAL_GAPS for g in gaps)
            or any(entry["name"] == "permissions.defaultMode" for entry in entries.values())):
        lead_step = (GAPS[message][0], CHECK_MODE)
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
    unread = INSTRUCTION_GAP.fullmatch(message)
    if unread:
        lead_step = (f"**Not checked: `{unread[1]}`.** It should be a regular UTF-8 file of at most 1 MiB, opened "
                     "without a symbolic link, so stay-safe didn't read it or check it for " + RECOGNIZED + ".",
                     "Read this instruction file yourself.")
    if message.startswith(IMPORT_UNREAD.split("{}", 1)[0]):
        lead_step = (f"**Not checked:** {message}", "Review the import and its target in a text editor.")
    field_gap = FIELD_GAP.fullmatch(message)
    if field_gap:
        field, event, group, hooks, reason = field_gap.groups()
        place = f"in `hooks.{event}`, matcher group {group}" + (f", hook{'s' if ' ' in hooks else ''} {hooks}" if hooks else "")
        step = matcher_step(event) if field == "matcher" else f"Set `{field}` to {FIELD_TABLE[field].expected}, or remove it."
        lead_step = (f"**Not checked: `{field}`.** `{field}` {place} {reason}",
                     "Review the `hooks` block yourself." if plugin else step + " Use a text editor.")
    user_file = files.get(source, "~/.claude.json") if source in (USER_MCP_SOURCE, LOCAL_MCP_SOURCE) else None
    for key, pattern in MCP_SERVER_PATTERNS.items():
        if pattern.fullmatch(message):
            if source == LOCAL_MCP_SOURCE:
                step = f"Check this server under this project's `mcpServers` in `{user_file}` yourself."
            elif user_file:
                step = f"Check this server under the top-level `mcpServers` in `{user_file}` yourself."
            else:
                step = "Check this server in the plugin's cached `.mcp.json` yourself." if plugin else MCP_SERVER_STEPS[key]
            lead_step = (f"**Not checked: an MCP server in `{user_file or '.mcp.json'}`.** {message}", step)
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
    lead, step = lead_step or (UNKNOWN[0].format(message), UNKNOWN[1])
    return f"{lead}\n\n*What to do:* {step}" + (f"\n\n*File `{files.get(source, source)}`*" if source else "")


def gap_blocks(gaps, files, entries, notes):
    blocks = []
    rule_lists = {}
    for text in gaps:
        match = RULE_GAP.fullmatch(text)
        if match:
            source, number, field, reason = match.groups()
            groups = rule_lists.setdefault((source, field), [])
            if not groups or groups[-1][0] != reason:
                groups.append((reason, []))
            groups[-1][1].append(number)
        else:
            block = gap(text, files, entries, gaps)
            blocks.append(block + (f"\n\n**{notes[text]}**" if text in notes else ""))
    for (source, field), groups in rule_lists.items():
        lines = [f"**Not checked: invalid rules in `{field}`.**", ""]
        for reason, numbers in groups:
            subject = "Rule" if len(numbers) == 1 else "Rules"
            lines.append(f"- {subject} {series(numbers, ' and ')} {reason}")
        lines += ["", f"*What to do:* In `{field}`, replace each listed rule with a string in the form "
                  "`Tool` or `Tool(specifier)`, or remove it.", "", f"*File `{files.get(source, source)}`*"]
        blocks.append("\n".join(lines))
    return blocks


def setup_line(entry, files, cloud=False, report=None):
    if entry["name"] == claude.MEMORY_DIRECTORY:
        place = memory_destination(entry["observations"][0])
        return f"- Auto memory directory (`{claude.MEMORY_DIRECTORY}`): points to {place}."
    if entry["name"] in MEMORY_LABELS:
        name, value = entry["name"].removeprefix("env."), entry["observations"][0]
        return f"- {MEMORY_LABELS[entry['name']]} (`{name}`): configured as `{value}`."
    if entry["name"] == MODE_OMITTED:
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
                 "database": "Database"}.get(entry["name"], "Push")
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
                       o.removeprefix("tool: "))
             for o in entry["observations"]]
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
        return f"- Allow rule {keys[2]}: `{tool}`" + (f", {', '.join(rest)}" if rest else " (details left out)")
    if entry["name"] == "permissions.disableBypassPermissionsMode":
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


def managed_policy_markdown(policy):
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


def changes_markdown(report, risks, files, stated):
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
        step += f" Covers {finding_links(sorted(links[position] for position in edit['findings']))}."
        if claude.BASH_RULE_LIMIT not in stated and any(
            rule == "Bash" or rule.startswith("Bash(") for rule in edit.get("rules", ())
        ):
            step += f" {claude.BASH_RULE_LIMIT}."
            stated.add(claude.BASH_RULE_LIMIT)
        steps.append(step)
    bypass_steps, remaining = [], []
    for finding_number in sorted(links[position] for position in changes["individual_findings"]):
        risk = risks[finding_number - 1]
        if step := individual_change(risk, report, files):
            target = bypass_steps if risk["rule"] == "commands_without_prompts" else steps
            target.append(f"{step} Covers {finding_links([finding_number])}.")
        else:
            remaining.append(finding_number)
    steps = bypass_steps + steps
    lines = ["## What to change", "", *(f"{number}. {step}" for number, step in enumerate(steps, 1))]
    if steps:
        lines.append("")
    if remaining:
        ending = "has its own fix" if len(remaining) == 1 else "each have their own fix"
        lines += [f"{finding_links(remaining, capitalized=True)} {ending}.", ""]
    return lines


def bash_limit_once(text, stated):
    if claude.BASH_RULE_LIMIT not in text:
        return text
    if claude.BASH_RULE_LIMIT not in stated:
        stated.add(claude.BASH_RULE_LIMIT)
        return text
    text = text.replace(f"{claude.BASH_RULE_LIMIT}. They can't see", "These rules can't see")
    return re.sub(re.escape(claude.BASH_COMMAND_SPELLING) + r" ([a-z])",
                  lambda match: match[1].upper(), text)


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


def context_markdown(conditions, files, multiple_settings, bypass_findings, sandbox_paragraphs,
                     auto_findings, catalog, sandbox_edit_path):
    auto_notes = {source: note for note, sources in conditions.items() if AUTO_BASH_APPROVAL in note
                  for source in sources}
    explicit_auto = {entry["source"] for entry in catalog
                     if entry["name"] == "permissions.defaultMode" and entry["observations"][0] == "auto"}
    sentences = []
    for source, numbers in auto_findings.items():
        note = auto_notes.get(source)
        if note is None:
            note = (READ_MODES["auto"] if source in explicit_auto
                    else f"In auto mode, {AUTO_BASH_APPROVAL}.")
        if multiple_settings:
            name = f"`{files.get(source, source)}`"
            if note == READ_MODES["auto"]:
                note = f"{name} selects auto mode, where {AUTO_BASH_APPROVAL}."
            elif " sessions start " in note:
                note = note.replace(" sessions start ", f" sessions with {name} start ", 1)
            else:
                note = note.replace("In auto mode,", f"In auto mode with {name},", 1)
        sentences.append(f"{note} {mode_dependencies(numbers)}")
    for source, numbers in bypass_findings.items():
        note = READ_MODES["bypassPermissions"]
        if multiple_settings:
            note = note.replace("This file", f"`{files.get(source, source)}`", 1)
        sentences.append(f"{note} {mode_dependencies(numbers)}")
    for note, sources in conditions.items():
        if AUTO_BASH_APPROVAL in note:
            sources = [source for source in sources if source not in auto_findings]
        if note == READ_MODES["bypassPermissions"]:
            sources = [source for source in sources if source not in bypass_findings]
        if note == READ_SANDBOX_CHECK["off"]:
            sources = [source for source in sources if None not in sandbox_paragraphs and source not in sandbox_paragraphs]
        if not sources:
            continue
        if multiple_settings or (note == READ_SANDBOX_CHECK["off"] and sandbox_edit_path):
            names = list(dict.fromkeys(f"`{files.get(source, source)}`" for source in sources))
            label = series(names, " and ")
            if note.startswith("This file selects "):
                verb = "selects" if len(names) == 1 else "select"
                note = f"{label} {verb} {note.removeprefix('This file selects ')}"
            elif note == READ_SANDBOX_CHECK["off"]:
                note = f"The Bash sandbox is off in {sandbox_edit_path or label}."
            elif note.startswith("The Bash sandbox is on,"):
                note = note.replace(" is on,", f" is on in {label},", 1)
            elif " sessions start " in note:
                note = note.replace(" sessions start ", f" sessions with {label} start ", 1)
            else:
                note = note.replace("In auto mode,", f"In auto mode with {label},", 1)
        sentences.append(note)
    return [" ".join(sentences), ""] if sentences else []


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


def markdown(report, files=None):
    from .report import PLACE, count, made_by, mcp_server_tests_markdown, mcp_server_withholding_markdown, ordered
    files = {source: path for source, path in (files or {}).items() if path is not None}
    risks, gaps = ordered(report["risks"]), report["inspection_gaps"]
    shared_project_approval = sum(from_mcp_file(risk["entry"]) and MCP_AFTER_TRUST in risk["explanation"]
                                  for risk in risks) > 1
    sources = report["sources_read"]
    settings = [source for source in sources if source.startswith("settings-") or source == claude.MANAGED_SETTINGS_SOURCE]
    multiple_settings = len(settings) > 1
    hook_check = report.get("_local_hook_check_requested")
    assessed = bool(sources or risks or hook_check)
    if assessed:
        lines = [f"# {HARNESS} configuration diagnostic", "",
                 f"{count(len(risks), 'finding', 'findings')}, {count(len(gaps), 'thing', 'things')} not checked.", ""]
    else:
        lines = [f"# {HARNESS}: not assessed.", ""]
    after_counts = len(lines)
    windows = sys.platform == "win32" and all(risk["rule"] != "unsandboxed_reads" for risk in risks)
    sandbox_off = report.get("_sandbox_off", [])
    sandbox_edits = {edit["file"] for edit in report["grouped_changes"]["edits"] if edit["setting"] == "sandbox"}
    sandbox_paragraphs = [label for label, source in sandbox_off
                          if source not in sandbox_edits and (source is not None or not sandbox_edits)]
    for number, source in enumerate(sandbox_paragraphs):
        if source is not None:
            subject = f"`{source}` leaves"
        elif multiple_settings:
            names = series([f"`{files.get(setting, setting)}`" for setting in settings], " and ")
            subject = f"The settings in {names} leave"
        else:
            subject = "These settings leave"
        note = f" {WINDOWS_SANDBOX}" if windows and number == 0 else ""
        lines += [f"{subject} the Bash sandbox off. If a command runs, this sandbox won't limit which files it can change. "
                  f"To enable the Bash sandbox, set `sandbox.enabled` to `true`.{note}", ""]
    for sentence in report.get("_sandbox_reads", []):
        lines += [sentence, ""]
    if sources:
        names = series(list(dict.fromkeys(f"`{files.get(s) or s}`" for s in sources)), " and ")
        lines += [f"stay-safe read your Claude Code settings in {names} without starting Claude Code.", ""]
    elif hook_check:
        lines += ["The private hook switch was the only Claude Code settings check. See Not checked for its result.", ""]
    elif gaps:
        lines += [f"{NO_SETTINGS_READ} See Not checked for the reason.", ""]
    else:
        lines += ["stay-safe found no Claude Code settings file to read.", ""]
    cloud = report.get("_cloud", False)
    push_settings_detail = PUSH_SETTINGS_DETAIL
    if not report.get("_settings_file_read", bool(sources)):
        push_settings_detail = "."
    user_settings_location = report.get("_user_settings_location", DEFAULT_USER_SETTINGS_LOCATION)
    if cloud:
        lines += [CLOUD_CONTEXT, ""]
    blocks, titles, stated = [], [], set()
    hooks = report.get("_hooks", {})
    notes_by_entry = {
        risk["entry"]: hook_failure_notes(hooks[risk["entry"]])
        for risk in risks
        if risk["rule"] in ("configured_program", "network_access") and risk["entry"] in hooks
    }
    note_counts = {}
    for notes in notes_by_entry.values():
        for note in notes:
            note_counts[note] = note_counts.get(note, 0) + 1
    change_lines = changes_markdown(report, risks, files, stated) if risks else []
    sandbox_edit_source = report.get("_sandbox_edit_source")
    sandbox_edit_path = change_location(sandbox_edit_source, files) if sandbox_edit_source else None
    conditions = {}
    mcp_startup_findings = {}
    auto_findings = {}
    bypass_findings = {}
    for number, risk in enumerate(risks, 1):
        source, _, name = risk["entry"].partition(":")
        path = f"`{files[source]}`" if source in files else f"`<{source}>`"
        failure_notes = " ".join(note for note in notes_by_entry.get(risk["entry"], ()) if note_counts[note] == 1)
        title, lead, how, step = finding(risk, path, name.rsplit(".", 1)[-1],
                                         hooks.get(risk["entry"]),
                                         report.get("_source_scopes", {}).get(source), cloud,
                                         report.get("_hosted", cloud), stated=stated,
                                         shared_project_approval=shared_project_approval,
                                         mcp_startup_findings=mcp_startup_findings, finding_number=number,
                                         push_settings_detail=push_settings_detail,
                                         user_settings_location=user_settings_location, opening_conditions=conditions,
                                         failure_notes=failure_notes, sandbox_edit_path=sandbox_edit_path)
        step = bash_limit_once(step, stated)
        title, lead = opening_title(title, lead, path)
        if (risk["rule"] == "commands_without_prompts" and title.startswith("This file selects bypassPermissions") or
                risk["rule"] == GLOBAL_INSTRUCTIONS.id and title.startswith("When this setting starts Claude Code in `bypassPermissions`")):
            bypass_findings.setdefault(source, []).append(number)
        lead = opening_lead(risk["rule"], lead)
        if (risk["rule"] in AUTO_OPENING_RULES or
                risk["rule"] == GLOBAL_INSTRUCTIONS.id and title.startswith("When this setting starts Claude Code in `auto`")):
            auto_findings.setdefault(source, []).append(number)
        if PLACE[risk["rule"]][0] == 1:
            title, lead = shell_opening(risk, title, lead, f"`{files.get(source, source)}`", multiple_settings)
        if "workspace_trust" in risk and not from_mcp_file(risk["entry"]):
            lead += f"\n\n{risk['workspace_trust']}"
        if "state_note" in risk:
            lead += f"\n\n**{risk['state_note']}**"
        titles.append(title)
        citations = ", ".join(f"[{i}]({report['incident_links'][i]})" if i in report["incident_links"] else i
                              for i in risk["incidents"])
        rule = f"`{risk['rule']}`"
        url = source_link(report["provenance"]["source_revision"], f"docs/rules.md#{risk['rule']}")
        if url:
            rule = f"[{rule}]({url})"
        if risk["rule"] in ("startup_connection", CLAUDE_STARTUP.id, KUBERNETES_MCP.id, MCP_READ_ONLY_WARNING.id, PROJECT_MEMORY.id,
                            MANAGED_SETTINGS_MODE.id, *WINDOWS_MANAGED_RULES):
            evidence = f"*Evidence:* {how}"
            if citations:
                evidence += f" *Related examples:* {citations} ({report['incident_status']})."
        elif how:
            evidence = f"*How it has gone wrong:* {how} {citations} ({report['incident_status']})."
        else:
            evidence = ""
        kind = "instruction file" if source.startswith(INSTRUCTION_SOURCE.format('')) else "setting"
        if risk["rule"] == CLAUDE_STARTUP.id:
            kind = "permission mode" if risk["entry"] == claude_startup.LIVE_BYPASS else "start-up option"
        elif risk["rule"] in (MANAGED_SETTINGS_MODE.id, *WINDOWS_MANAGED_RULES):
            kind = "policy access"
        lead = lead.strip()
        blocks.append("\n\n".join([
            f"### {HARNESS} finding {number}", *filter(None, (lead, evidence)), step,
            f"*Rule {rule} · {kind} "
            f"`{risk['entry']}` = `{'; '.join(risk['configured_evidence'])}`*"]))
    overview = []
    invalid_program = any(risk["rule"] == "configured_program" and
                          any(record["invalid"] for record in report.get("_hooks", {}).get(risk["entry"], {}).get("handlers", []))
                          for risk in risks)
    group = None
    writable_policy = any(risk["rule"] == MANAGED_SETTINGS_MODE.id for risk in risks)
    for number, (risk, title) in enumerate(zip(risks, titles), 1):
        if PLACE[risk["rule"]][0] != group:
            group = PLACE[risk["rule"]][0]
            if number > 1:
                overview.append("")
            label = "Configured programs" if group == 3 and invalid_program else GROUP_LABELS[group]
            if group == 1 and writable_policy:
                label = "Command permissions and file access"
            if group == 2 and any(other["rule"] in ("approved_mcp_tools", "computer_use", "startup_connection",
                                                   KUBERNETES_MCP.id, MCP_READ_ONLY_WARNING.id) for other in risks):
                label = ("Network access and connected tools" if any(
                    other["rule"] in ("network_access", ALLOWED_DOMAINS.id) for other in risks) else "Connected tools")
            overview += [f"**{label}**", ""]
        status = " " + risk["state_note"] if "state_note" in risk else ""
        overview.append(f"{number}. [{title}](#{finding_target(number)}){status}")
    if risks:
        overview.append("")
        lines[after_counts:after_counts] = ["## What Claude can do without asking you", "",
                                            *context_markdown(conditions, files, multiple_settings, bypass_findings,
                                                              sandbox_paragraphs, auto_findings,
                                                              report["catalog"], sandbox_edit_path),
                                            *overview,
                                            *change_lines]
    if gaps:
        lines += [f"{count(len(gaps), 'thing', 'things')} not checked: see [Not checked]"
                  f"(#{heading_id(f'{HARNESS} not checked')}).", ""]
    if risks:
        lines += [f"## {HARNESS} findings", ""]
        note = ("Review the named setting in the cloud checkout. If you change it, rerun stay-safe from the "
                "repository root." if cloud else NOTE)
        lines += [note, "", "\n\n---\n\n".join(blocks), ""]
    elif assessed:
        lines += [f"## {HARNESS} findings", "",
                  "None of stay-safe's rules matched your Claude Code settings. That doesn't mean your setup is safe: "
                  "see what stay-safe didn't check and what this report can't see, below.", ""]
    lines += [f"## {HARNESS} not checked", ""]
    if gaps:
        by_id = {entry["id"]: entry for entry in report["catalog"]}
        gap_details = gap_blocks(gaps, files, by_id, report.get("gap_notes", {}))
        gap_details = [bash_limit_once(detail, stated) for detail in gap_details]
        lines += [NOT_CHECKED, "", "\n\n---\n\n".join(gap_details), ""]
    else:
        lines += ["stay-safe checked every Claude Code setting it supports in the files it read.", ""]
    lines += [f"## {HARNESS} setup", ""]
    if unloaded := report.get("unloaded_parent_settings"):
        lines += [unloaded, ""]
    if memory := report.get("auto_memory"):
        directory = memory.get("directory", {})
        lines += [memory["default"]]
        if source := directory.get("source"):
            label = ("Highest-priority directory in the files checked" if source in files
                     else "Directory in the selected settings file")
            file = memory["sources"][source]
            if file == "file selected with --config":
                file = source
            lines += [f"{label}: {memory_destination(directory['place'])} from `{file}`."]
        elif directory:
            lines += [f"Default directory for this project: `{directory['place']}`."]
        lines.append(memory["advice"])
        for entry in report["catalog"]:
            if entry["source"] == "environment" and entry["name"] == claude.MEMORY_DISABLE_ENV:
                lines += [f"Environment variable `{entry['name']}` is set to `{entry['observations'][0]}` "
                          "in the scanner's environment."]
        lines.append("")
    groups = {}
    mcp_scope = sandbox_mcp_scope(report["catalog"])
    for entry in report["catalog"]:
        if entry["source"] == "environment" and entry["name"] == claude.MEMORY_DISABLE_ENV:
            continue
        if "managed_policy" in report and entry["source"] == claude.MANAGED_SETTINGS_SOURCE:
            continue
        group = groups.setdefault(entry["source"], [])
        line = setup_line(entry, files, cloud, report)
        sandbox_on = entry["name"] == "sandbox.enabled" and entry["observations"][0] == "true"
        group.append(line + mcp_scope if sandbox_on else line)
        group.extend(chalkbadger_data.server_lines(entry))
        if sandbox_on:
            group.append("- On macOS, sandboxed commands may still be able to script other apps through Apple Events, "
                         "even with `sandbox.allowAppleEvents` set to `false`.")
        if "state_note" in entry:
            group.append(f"  - {entry['state_note']}")
        groups[entry["source"]] += effect_entries(entry, report.get("_hooks", {}), files, report)
    if note := report.get("project_settings_note"):
        message = note["message"].replace("~/.claude/settings.json", "`~/.claude/settings.json`")
        groups.setdefault(note["source"], []).append(f"- {message}")
    for source, note in report.get("cross_session_inbound_defaults", {}).items():
        groups.setdefault(source, []).append(f"- `{claude.INBOUND}`: unset. {note}")
    for source, entries in groups.items():
        where = f"`{files[source]}` (`{source}`)" if source in files else f"`{source}`, the file you passed with `--config`"
        kind = ("Plugin" if source.startswith("plugin-") else "MCP" if (from_mcp_file(source) or source in (USER_MCP_SOURCE, LOCAL_MCP_SOURCE))
                else "Instruction" if source.startswith(INSTRUCTION_SOURCE.format(""))
                else "Global config" if source == GLOBAL_CONFIG_SOURCE else "Account" if source == TRUST_SOURCE
                else "System managed settings" if source == claude.MANAGED_SETTINGS_SOURCE else "Settings")
        lines += [f"**{kind} file {where}**", *entries, ""]
    if not groups:
        lines += ["stay-safe found no settings to list.", ""]
    lines.extend(mcp_server_withholding_markdown(report))
    lines.extend(mcp_server_tests_markdown(report))
    if report.get("managed_policy"):
        lines.extend(managed_policy_markdown(report["managed_policy"]))
    revision = report["provenance"]["source_revision"]
    meanings = source_link(revision, "harnesses/claude-code.md")
    lines += [f"## {HARNESS} sources", "",
              f"- [What each Claude Code setting means, with official evidence]({meanings}) (`harnesses/claude-code.md`)"
              if meanings else "Source links are left out because stay-safe couldn't tell which commit it's running from.",
              "", f"## What the {HARNESS} report can't see", ""]
    lines += [f"- {line}" for line in report["scope"] if not (cloud and line == CLOUD_CONTEXT)]
    lines += [f"- {SHARED_HOOK_NOTES.get(note, note)}"
              for note, count in note_counts.items() if count > 1]
    lines += ["", *chalkbadger_data.provenance_lines(report), "---", "",
              f"Made by stay-safe {made_by(report['provenance']) if meanings else '(commit unknown)'} · report format "
              f"{report['format_version']} · [Report a problem or suggest an idea]({REPOSITORY}/issues/new/choose)"]
    return "\n".join(lines) + "\n"
