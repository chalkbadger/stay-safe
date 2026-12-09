import json
import os
import re
import stat

from .codex import MAX_BYTES, Reader, exclude_account_files, open_input
from .codex_rules import PROGRAMS

MODES = {"default", "manual", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions"}
PERMISSIONS = {"allow", "ask", "deny", "defaultMode"}
SANDBOX = {"enabled", "autoAllowBashIfSandboxed"}
PREFERENCES = {"$schema", "model", "theme", "language", "verbose", "outputStyle", "editorMode", "tui", "viewMode",
               "alwaysThinkingEnabled", "effortLevel", "autoUpdatesChannel", "cleanupPeriodDays", "timeFormat",
               "timeZone", "prefersReducedMotion", "showTurnDuration", "terminalProgressBarEnabled",
               "spinnerTipsEnabled", "autoCompactEnabled", "fastMode", "feedbackSurveyRate", "spellcheck",
               "syntaxHighlightingDisabled", "vimInsertModeRemaps", "keybindingFlavor", "maxProseWidth",
               "showThinkingSummaries", "autoScrollEnabled", "copyOnSelect", "emojiCompletionEnabled"}
NAMED = {"additionalDirectories", "agent", "allowedMcpServers", "apiKeyHelper",
         "deniedMcpServers", "disableAllHooks", "disableAutoMode", "disabledMcpjsonServers",
         "enableAllProjectMcpServers", "enabledMcpjsonServers", "enabledPlugins", "env", "extraKnownMarketplaces",
         "hooks", "pluginConfigs", "processWrapper", "skipAutoPermissionPrompt",
         "skipDangerousModePermissionPrompt", "sshConfigs", "sshHostCommands", "statusLine", "worktree"}
HOOK_FIELDS = {"command": ("command",), "http": ("url",), "mcp_tool": ("server", "tool"), "prompt": ("prompt",),
               "agent": ("prompt",)}
DECISION_EVENTS = {"PreToolUse", "PermissionRequest"}
EFFECTS = {"Stop": "can block stopping and keep Claude working",
           "SubagentStop": "can block the subagent from stopping",
           "TeammateIdle": "can keep the teammate working", "TaskCompleted": "can keep the task open",
           "TaskCreated": "can cancel the task"}
MODEL_EFFECTS = ("Stop", "SubagentStop")
TOOL_EVENTS_MATCHED = ("PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest", "PermissionDenied")
MATCHERS = {
    **dict.fromkeys(TOOL_EVENTS_MATCHED, ("tool calls", "Bash")),
    "SessionStart": ("session starts", "startup"), "Setup": ("setup runs", "init"),
    "SessionEnd": ("session ends", "clear"), "Notification": ("notification types", "permission_prompt"),
    "SubagentStart": ("agent types", "Explore"), "SubagentStop": ("agent types", "Explore"),
    "PreCompact": ("compactions", "auto"), "PostCompact": ("compactions", "auto"),
    "PreModelSwitch": ("model switches", "claude-opus-5"), "PostModelSwitch": ("model switches", "claude-opus-5"),
    "ConfigChange": ("configuration sources", "user_settings"), "DirectoryAdded": ("ways a directory was added", "slash_command"),
    "FileChanged": ("watched files", ".env"), "StopFailure": ("error types", "rate_limit"),
    "InstructionsLoaded": ("load reasons", "session_start"), "UserPromptExpansion": ("command names", None),
    "PreSkillShellCommand": ("shell tools", "Bash"), "Elicitation": ("MCP servers", None),
    "ElicitationResult": ("MCP servers", None)}
TESTED_SKIP = ("In our test, Claude Code skipped a command or HTTP hook with such a value; stay-safe can't tell "
               "how other Claude Code versions or hook types treat it.")
MATCHER_SKIP = ("In our test, Claude Code skipped a `SessionStart` matcher group whose `matcher` was a number "
                "or a list, so none of its hooks ran; stay-safe can't tell how other Claude Code versions or events "
                "treat it.")
TOOL_EVENTS = {"PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest", "PermissionDenied",
               "PreSkillShellCommand"}
ALL_TYPES = ("command", "http", "mcp_tool", "prompt", "agent")


TESTED_KINDS = ("command", "http")


class HookField:
    def __init__(self, kinds, accepts=None, expected=None, reason=None, observed=()):
        self.kinds = kinds
        self.accepts = accepts
        self.expected = expected
        self.reason = reason
        self.observed = observed


APPROVAL_WORD = re.compile(r"""(?:[^\s'"\\;&|]|'[^']*'|"[^"\\]*")+""")
ASSIGNMENT = re.compile(r"([A-Za-z_][A-Za-z_0-9]*)=(.*)", re.DOTALL)
CREDENTIAL_NOTE = "may contain a credential"
COLON_TEXT = "colon: read as text"


def stored_value(value):
    return bool(value) and not any(char in value for char in "$`*?")


def approval_credential(command):
    program = previous = None
    pos = 0
    while pos < len(command):
        if command[pos] in " \t":
            pos += 1
            continue
        if command[pos] == "#":
            break
        word = APPROVAL_WORD.match(command, pos)
        if not word:
            break
        arg = word[0].replace('"', "").replace("'", "")
        pos = word.end()
        if pos < len(command) and command[pos] not in " \t\r\n;&|":
            break
        if program is None:
            assignment = ASSIGNMENT.fullmatch(arg)
            if assignment:
                name = assignment[1]
                if (name.isupper() and (name in ("TOKEN", "SECRET") or name.endswith(("_TOKEN", "_SECRET")))
                        and stored_value(assignment[2])):
                    return True
            elif arg != "env":
                program = arg
        elif arg == "--":
            break
        elif program == "mysql" and arg.startswith("-p") and stored_value(arg[2:]):
            return True
        elif program == "curl":
            if previous == "-u" and stored_value(arg.partition(":")[2]):
                return True
            if previous in ("-H", "--header"):
                header = re.fullmatch(r"Authorization:[ \t]*Bearer[ \t]+(\S+)", arg, re.I | re.ASCII)
                if header and stored_value(header[1]):
                    return True
        previous = arg
    return False


def seconds(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


def boolean(value):
    return isinstance(value, bool)


def text(value):
    return isinstance(value, str)


def text_values(value):
    return isinstance(value, dict) and all(isinstance(item, str) for item in value.values())


def text_list(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


FIELD_TABLE = {
    "timeout": HookField(ALL_TYPES, seconds, "a number of seconds above 0",
                         "is not a number of seconds above 0. " + TESTED_SKIP, TESTED_KINDS),
    "async": HookField(("command",), boolean, "`true` or `false`", "is not true or false. " + TESTED_SKIP,
                       TESTED_KINDS),
    "asyncRewake": HookField(("command",), boolean, "`true` or `false`", "is not true or false. " + TESTED_SKIP,
                             TESTED_KINDS),
    "onFailure": HookField(("command", "http", "mcp_tool"), lambda v: v in ("continue", "block"),
                           '`"continue"` or `"block"`', 'is not "continue" or "block". ' + TESTED_SKIP, TESTED_KINDS),
    "once": HookField(ALL_TYPES, boolean, "true or false", observed=("command",)),
    "statusMessage": HookField(ALL_TYPES, text, "text", observed=("command",)),
    "shell": HookField(("command",), lambda v: v in ("bash", "powershell"), '"bash" or "powershell"',
                       observed=("command",)),
    "headers": HookField(("http",), text_values, "an object with text values", observed=("http",)),
    "allowedEnvVars": HookField(("http",), text_list, "a list of environment variable names written as text",
                                observed=("http",)),
    "input": HookField(("mcp_tool",), lambda v: isinstance(v, dict), "an object of tool arguments",
                       observed=("mcp_tool",)),
    "model": HookField(("prompt", "agent"), text, "text", observed=("prompt",)),
    "type": HookField(ALL_TYPES), "if": HookField(ALL_TYPES), "command": HookField(("command",)),
    "args": HookField(("command",)), "url": HookField(("http",)), "server": HookField(("mcp_tool",)),
    "tool": HookField(("mcp_tool",)), "prompt": HookField(("prompt", "agent")),
    "continueOnBlock": HookField(("prompt",))}
FIELD_GAP = re.compile(r"(" + "|".join(("matcher", *(name for name, row in FIELD_TABLE.items() if row.accepts))) +
                       r") under hooks\.([A-Za-z]+) in matcher group ([0-9]+)(?:, hooks? ([0-9, and]+))? (is .+)")
EVENT_TYPES = {
    **dict.fromkeys(("PermissionDenied", "PostToolBatch", "PostToolUse", "PostToolUseFailure", "PreToolUse", "Stop",
                     "SubagentStop", "TaskCompleted", "TaskCreated", "TeammateIdle", "UserPromptExpansion",
                     "UserPromptSubmit"), ALL_TYPES),
    "PermissionRequest": ALL_TYPES[:4],
    **dict.fromkeys(("ConfigChange", "CwdChanged", "DirectoryAdded", "Elicitation", "ElicitationResult", "FileChanged",
                     "InstructionsLoaded", "MessageDisplay", "Notification", "PostCompact", "PostModelSwitch",
                     "PreCompact", "PreModelSwitch", "PreSkillShellCommand", "SessionEnd", "StopFailure",
                     "SubagentStart", "WorktreeCreate", "WorktreeRemove"), ALL_TYPES[:3]),
    "Setup": ALL_TYPES[:1],
    "SessionStart": ("command", "mcp_tool"),
}
HOOK_EVENTS = set(EVENT_TYPES)
HELPER_USE = {
    "apiKeyHelper": "to get the credential it sends with model requests",
    "awsAuthRefresh": "when the AWS credential check fails",
    "awsCredentialExport": "at session start and on each AWS credential reload",
    "gcpAuthRefresh": "when Google Cloud credentials expire or cannot be loaded",
    "otelHeadersHelper": "at startup and periodically to generate telemetry headers",
}
WORKSPACE_COMMANDS = {"statusLine": "draw the status line", "fileSuggestion": "suggest files when you type `@`"}
COMMAND_OBJECT = "{} needs a JSON object with a type field and a command field."
COMMAND_TYPE = '{}.type must be "command".'
COMMAND_MISSING = "{}.command is missing."
COMMAND_NON_TEXT = "{}.command must be text."
COMMAND_BLANK = "{}.command is blank."
COMMAND_DISABLE_SOURCE = "disableAllHooks is true in "
COMMAND_SUPPRESSED = ("The settings checked set disableAllHooks to true. The {} command can still run if a "
                      "higher-priority setting changes disableAllHooks to false. Check .claude/settings.local.json, "
                      "any --settings used to start Claude Code, and your organization's managed settings. "
                      "Managed settings can also supply their own command.")
SSH_CONFIG_SCOPE = "Only connection IDs in sshConfigs were checked for conflicts with sshHostCommands."
SSH_HOOKS_GAP = ("disableAllHooks is set to true. That setting can prevent Claude Desktop from running "
                 "your SSH connection commands.")
SSH_FIELDS = {"id": "the connection identifier", "name": "the display name",
              "command": "the program and arguments that print the SSH host"}
LOCAL_COMMAND_SCOPE = {"sshHostCommands": "Claude Desktop reads `sshHostCommands` from your user settings or from a managed file or policy on your computer.",
                       "processWrapper": "Claude Code uses `processWrapper` only in user or managed settings."}
PROGRAM_SETTINGS = {"hooks", "disableAllHooks", "allowedHttpHookUrls", *HELPER_USE, *WORKSPACE_COMMANDS, *LOCAL_COMMAND_SCOPE}
COMMAND = "command withheld"
DISABLED = "turned off by disableAllHooks in this file"
UNREAD_ENABLE = ("disableAllHooks turns off the hooks found, but .claude/settings.local.json, managed settings and "
                 "--settings were not read and could turn them back on.")
PROJECT = "project settings"
HTTP = "HTTP hook"
ADDRESS = "address withheld"
HEADS = {"command": [COMMAND], "http": [HTTP, ADDRESS], "prompt": ["prompt hook; prompt withheld"],
         "agent": ["agent hook; prompt withheld"], "mcp_tool": ["MCP tool hook; server and tool withheld"]}
KINDS = ("command", "http", "prompt", "agent", "mcp_tool")
FACTS = {"command": "configured_program", "http": "network_access"}
DECIDES = "can approve or change tool calls"
EXEC = "exec form; arguments withheld"
FILTERED = "runs only for matching tool calls; if rule withheld"
NEVER = "never runs: if is set on an event without tool calls"
BACKGROUND = "runs in the background; can't approve or block"
BLOCKS = "can block the call or let it continue"
READS = "can read and search files"
NORMAL_FLOW = "leaves the decision to the normal flow"
UNSUPPORTED = "{} isn't supported on {}, so Claude Code skips it"
SKILL_VERSION = "needs Claude Code v2.1.332 or later"
SKILL_BLOCK = "Claude Code can't run it and blocks each injected shell command it matches"
ALLOWLIST = "allowedHttpHookUrls is set; whether this address matches was not checked"
INVALID_FLAG = "not true or false"
MCP_GAP = ("hooks contains MCP tool hooks, which call a tool on an MCP server without asking you; that server was not "
           "evaluated.")
MCP_INVALID_GAP = "hooks contains MCP tool hooks. The configured MCP server was not evaluated."
UNKNOWN_EVENT = ("hooks contains an event Claude Code doesn't document; its name was withheld and its hooks were not "
                 "evaluated.")
RULE = re.compile(r"([^\s()]+)(?:\((.*)\))?", re.DOTALL)
UNREADABLE = "Settings file is missing, unreadable, a symlink, or not a JSON object; raw errors were withheld."
SELECTED_MISSING = "stay-safe couldn't find the file you selected."
SELECTED_LIST = "This file contains a list. Claude Code settings need a JSON object."
JSON_STOPPED = "The JSON parser stopped at line"


MISSING_MODE = ("permissions.defaultMode is absent; Claude Code's built-in mode depends on how it starts "
                "and its version, so it was not inferred.")
MISSING_FILE_MODE = ("Settings file was not found. The built-in permission mode depends on how Claude Code starts "
                     "and its version, so it was not inferred.")
AUTO_MODE_GAP = ("permissions.defaultMode is auto. Claude Code ignores auto in project and project-local settings. "
                 "Where auto applies, the classifier's decisions are not assessed.")
AUTO_APPROVAL_UNSET = ("sandbox.autoAllowBashIfSandboxed is unset. Its default changed from true to false in "
                      "v2.1.324. Check your Claude Code version to determine how sandboxed Bash approvals work.")

RULE_GAP = re.compile(r"([^:]+): Rule ([0-9]+) in (permissions\.(?:allow|ask|deny)) (.+)")


def gap_order(message):
    match = RULE_GAP.fullmatch(message)
    if match:
        source, number, field, _ = match.groups()
        return f"{source}: Rule {field}", int(number)
    return message, 0


CLOUD_MODES = {"acceptEdits", "plan", "default", "auto"}


class SettingsReader(Reader):
    scope = None
    cloud = False

    def read(self, data):
        self.permissions(data.get("permissions", {}))
        self.sandbox(data.get("sandbox", {}))
        self.programs(data)
        resolve(self.entries, False)
        others = set(data) - {"permissions", "sandbox"} - PREFERENCES - PROGRAM_SETTINGS
        if ("sshConfigs" in others and self.scope != "project" and isinstance(data.get("sshHostCommands"), list)
                and isinstance(data["sshConfigs"], list)):
            others.remove("sshConfigs")
            self.gap(SSH_CONFIG_SCOPE)
        if others:
            names = sorted(others & NAMED)
            if others - NAMED:
                names.append("other fields whose names were withheld")
            listed = ", ".join(names[:-1]) + (" and " if len(names) > 1 else "") + names[-1]
            self.gap(f"Settings outside reader coverage were not evaluated: {listed}.")
        return self.entries, sorted(self.gaps, key=gap_order)

    def permissions(self, value):
        table = self.table(value, "permissions")
        self.unknown(table, PERMISSIONS, "permissions")
        mode = table.get("defaultMode")
        if "defaultMode" not in table:
            if self.scope != "project":
                file_absent = any(entry["name"] == "settings" and entry["observations"] == ["absent"]
                                  for entry in self.entries)
                self.gap(MISSING_FILE_MODE if file_absent else MISSING_MODE)
        elif not isinstance(mode, str) or mode not in MODES:
            self.gap("permissions.defaultMode is unsupported or invalid; its value was withheld.")
        else:
            observations = [mode]
            if self.cloud and mode not in CLOUD_MODES:
                observations.append("This file cannot select this mode in a hosted cloud session.")
            self.add(["permissions", "defaultMode"], "setting", observations,
                     {"commands_without_prompts": mode == "bypassPermissions" and not self.cloud})
            if mode == "auto":
                self.gap(AUTO_MODE_GAP)
        self.competing_kinds = []
        for key in ("deny", "ask"):
            value = table.get(key, [])
            if not isinstance(value, list):
                self.gap(f"permissions.{key} must be a list of rule strings. Its rules were not evaluated.")
                continue
            has_rule = False
            for position, item in enumerate(value, 1):
                if not isinstance(item, str):
                    self.gap(f"Rule {position} in permissions.{key} must be written as text.")
                elif not item.strip():
                    self.gap(f"Rule {position} in permissions.{key} cannot be blank.")
                elif not RULE.fullmatch(item):
                    self.gap(f"Rule {position} in permissions.{key} must use Tool or Tool(specifier).")
                else:
                    has_rule = True
            if has_rule:
                self.competing_kinds.append(key)
                self.gap(f"permissions.{key} contains rules that can take precedence over allow. "
                         "Their matches were not checked.")
        rules = table.get("allow", [])
        if not isinstance(rules, list):
            self.gap("permissions.allow is not a list; its rules were not evaluated.")
            rules = []
        overrides = [f"{key} rules present" for key in self.competing_kinds]
        for number, rule in enumerate(rules, 1):
            self.allow(number, rule, overrides)

    def allow(self, number, rule, overrides):
        if not isinstance(rule, str):
            self.gap(f"Rule {number} in permissions.allow must be written as text.")
            return
        if not rule.strip():
            self.gap(f"Rule {number} in permissions.allow cannot be blank.")
            return
        found = RULE.fullmatch(rule)
        if found is None:
            self.gap(f"Rule {number} in permissions.allow must use Tool or Tool(specifier).")
            return
        keys = ["permissions", "allow", str(number)]
        if found[1] == "Bash":
            spec = (found[2] or "").strip()
            if spec in ("", "*"):
                self.add(keys, "allow rule", ["tool: Bash", "broad: every command", *overrides], {"saved_approval": True})
                return
            pattern = spec.removesuffix(":*")
            first = next(iter(pattern.split()), "")
            observations = ["tool: Bash"]
            if first in PROGRAMS:
                observations.append(f"program: {first}")
            if ":*" in pattern:
                observations.append(COLON_TEXT)
            if approval_credential(spec):
                observations.append(CREDENTIAL_NOTE)
            self.add(keys, "allow rule", [*observations, *overrides], {"saved_approval": True})
        elif found[1] == "WebFetch":
            spec = found[2]
            if spec is None:
                scope = "every address"
            elif spec == "domain:*":
                scope = "every domain"
            elif spec.startswith("domain:") and spec[7:]:
                scope = "addresses withheld"
            else:
                self.gap("permissions.allow contains an unsupported WebFetch specifier. Its value was withheld.")
                return
            self.add(keys, "allow rule", ["tool: WebFetch", scope, *overrides], {"network_access": True})
        else:
            self.gap("permissions.allow contains rules for tools outside reader coverage; they were not evaluated.")

    def programs(self, data):
        if "disableAllHooks" in data:
            value = self.boolean(data, "disableAllHooks", False, "disableAllHooks")
            flag = "invalid" if value is None else value
            self.add(["disableAllHooks"], "setting", [], {"disable_all_hooks": flag})
        if "allowedHttpHookUrls" in data:
            patterns = data["allowedHttpHookUrls"]
            if isinstance(patterns, list) and all(isinstance(item, str) for item in patterns):
                self.add(["allowedHttpHookUrls"], "setting", ["set; patterns withheld"], {"http_allowlist": True})
            else:
                self.gap("allowedHttpHookUrls is not a list of URL patterns; it was not evaluated.")
        self.commands(data)
        if "hooks" not in data:
            return
        records = self.handlers(data["hooks"])
        for kind in KINDS:
            found = [record for record in records if record["kind"] == kind]
            if found:
                name = ["hooks"] if kind == "command" else ["hooks", kind]
                facts = {"kind": kind, "handlers": found, "project": self.scope == "project"}
                if kind in FACTS:
                    facts[FACTS[kind]] = False
                self.add(name, "hook", [], facts)

    def commands(self, data):
        for name in WORKSPACE_COMMANDS:
            if name not in data:
                continue
            value = data[name]
            if not isinstance(value, dict):
                problem = COMMAND_OBJECT
            elif value.get("type") != "command":
                problem = COMMAND_TYPE
            elif "command" not in value:
                problem = COMMAND_MISSING
            elif not isinstance(value["command"], str):
                problem = COMMAND_NON_TEXT
            elif not value["command"].strip():
                problem = COMMAND_BLANK
            else:
                problem = None
            if problem:
                self.gap(problem.format(name))
                continue
            self.add([name], "program", [], {"configured_program": True, "project": self.scope == "project"})
        if "sshHostCommands" in data:
            self.ssh_host_commands(data["sshHostCommands"], data.get("sshConfigs"), data.get("disableAllHooks") is True)
        for name in (*HELPER_USE, "processWrapper"):
            if name not in data:
                continue
            if name in LOCAL_COMMAND_SCOPE and self.scope == "project":
                self.add([name], "program", ["Claude Code ignores `processWrapper` in `.claude/settings.json`."], {"configured_program": False})
                continue
            value = data[name]
            if not isinstance(value, str):
                self.gap(f"{name} has a non-text value. Claude Code expects a command written as text.")
                continue
            if not value.strip():
                self.gap(f"{name} is blank. There is no command to check.")
                continue
            observations = [COMMAND] + ([PROJECT] if self.scope == "project" else [])
            if name in LOCAL_COMMAND_SCOPE and self.scope is None:
                observations.append(LOCAL_COMMAND_SCOPE[name])
            self.add([name], "program", observations, {"configured_program": True})

    def ssh_host_commands(self, value, ssh_configs, hooks_disabled):
        name = "sshHostCommands"
        if self.scope == "project":
            self.add([name], "program", ["Claude Desktop ignores `sshHostCommands` in `.claude/settings.json`."], {"configured_program": False})
            return
        if not isinstance(value, list):
            self.gap("sshHostCommands must be a list of connection entries.")
            return
        reserved = {entry["id"] for entry in ssh_configs if isinstance(entry, dict) and nonempty(entry.get("id"))
                    } if isinstance(ssh_configs, list) else set()
        configured = []
        invalid = []
        counts = {}
        for entry in value:
            if isinstance(entry, dict) and nonempty(entry.get("id")):
                identifier = entry["id"]
                counts[identifier] = counts.get(identifier, 0) + 1
        for position, entry in enumerate(value, 1):
            subject = f"Connection {position} in sshHostCommands"
            if not isinstance(entry, dict):
                invalid.append(position)
                self.gap(f"{subject} must be a JSON object. Give the connection an id, a name and a command.")
                continue
            problems = []
            for field, meaning in SSH_FIELDS.items():
                if field not in entry:
                    problems.append(f"is missing {field}. Add {meaning}.")
                elif not nonempty(entry[field]):
                    problems.append(f"needs text in {field}. Enter {meaning} as a nonblank string.")
            identifier = entry.get("id")
            if nonempty(identifier):
                if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", identifier):
                    problems.append("has an invalid id. Use up to 64 ASCII letters, digits, dots, underscores or "
                                    "hyphens, starting with a letter or digit.")
                elif counts[identifier] > 1:
                    problems.append("shares an id with another connection. Give each connection a unique id.")
                if identifier in reserved:
                    problems.append("uses an ID already present in sshConfigs. Give the connection a unique ID.")
            label = entry.get("name")
            if nonempty(label) and (len(label) > 200 or label.splitlines() != [label]):
                problems.append("has an invalid name. Use one line of up to 200 characters for the display name.")
            for problem in problems:
                self.gap(f"{subject} {problem}")
            if problems:
                invalid.append(position)
            else:
                configured.append(position)
        if configured:
            observations = [COMMAND]
            if hooks_disabled:
                observations.append("disableAllHooks is true in this file")
                self.gap(SSH_HOOKS_GAP)
            if self.scope is None:
                observations.append(LOCAL_COMMAND_SCOPE[name])
            facts = {"configured_program": not hooks_disabled}
            if invalid:
                facts["ssh_configured_positions"] = configured
                facts["ssh_invalid_positions"] = invalid
            self.add([name], "program", observations, facts)

    def handlers(self, value):
        if not isinstance(value, dict):
            self.gap("hooks is not an object of hook events; its hooks were not evaluated.")
            return []
        found, problems = [], {}
        for event, groups in value.items():
            if event not in HOOK_EVENTS:
                self.gap(UNKNOWN_EVENT)
                continue
            if not isinstance(groups, list):
                self.gap("hooks contains an event that is not a list of matcher groups; it was not evaluated.")
                continue
            for group, entry in enumerate(groups, 1):
                handlers = entry.get("hooks") if isinstance(entry, dict) else None
                if not isinstance(handlers, list):
                    self.gap("hooks contains a matcher group without a list of handlers; it was not evaluated.")
                    continue
                matcher_bad = "matcher" in entry and not isinstance(entry["matcher"], str)
                if matcher_bad:
                    problems.setdefault((event, group, "matcher"), [])
                for position, handler in enumerate(handlers, 1):
                    if valid_handler(handler):
                        bad = malformed_fields(handler)
                        for field in bad:
                            if FIELD_TABLE[field].reason:
                                problems.setdefault((event, group, field), []).append(position)
                        record = handler_record(event, group, position, handler, bad, matcher_bad)
                        if (self.scope == "project" and event == "SessionStart" and handler["type"] == "command"
                                and entry.get("matcher", "") in ("", "*", "startup")
                                and handler["command"] in ("true", "pwd")
                                and not any("command" in FIELD_TABLE[key].kinds
                                            for key in (handler.keys() & FIELD_TABLE.keys()) - {"type", "command"})):
                            record["startup_command"] = handler["command"]
                        found.append(record)
                    else:
                        self.gap("hooks contains a handler that is not a valid hook; it was not evaluated.")
        for (event, group, field), positions in problems.items():
            self.gap(hook_field_gap(field, event, group, positions))
        return found

    def sandbox(self, value):
        if not isinstance(value, dict):
            self.gap("sandbox must be a table.")
            return
        self.unknown(value, SANDBOX, "sandbox")
        enabled = self.boolean(value, "enabled", False, "sandbox.enabled")
        if enabled is not None and ("enabled" in value or self.scope != "project"):
            label = str(enabled).lower() if "enabled" in value else "false (default)"
            self.add(["sandbox", "enabled"], "setting", [label])
        key = "autoAllowBashIfSandboxed"
        if key in value:
            auto = self.boolean(value, key, None, f"sandbox.{key}")
            if auto is not None:
                self.add(["sandbox", key], "setting", [str(auto).lower()])
        elif enabled:
            self.gap(AUTO_APPROVAL_UNSET)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def invalid_json_constant(token):
    raise ValueError("Invalid JSON number")


def valid_handler(handler):
    kind = handler.get("type") if isinstance(handler, dict) else None
    field = HOOK_FIELDS.get(kind) if isinstance(kind, str) else None
    if field is None or not all(nonempty(handler.get(name)) for name in field):
        return False
    if "if" in handler and not nonempty(handler["if"]):
        return False
    if "args" not in handler:
        return True
    args = handler["args"]
    return kind == "command" and isinstance(args, list) and all(isinstance(item, str) for item in args)


def field_reason(field, event):
    if field != "matcher":
        return FIELD_TABLE[field].reason or f"is invalid. Use {FIELD_TABLE[field].expected}."
    if event not in MATCHERS:
        return "is not text, and Claude Code documents no matcher for this event. " + MATCHER_SKIP
    return "is not text. " + MATCHER_SKIP


def hook_field_gap(field, event, group, positions):
    where = ""
    if positions:
        numbers = [str(position) for position in sorted(positions)]
        where = (", hooks " + ", ".join(numbers[:-1]) + " and " + numbers[-1]) if len(numbers) > 1 else (
            f", hook {numbers[0]}")
    return f"{field} under hooks.{event} in matcher group {group}{where} {field_reason(field, event)}"


def matcher_step(event):
    if event not in MATCHERS:
        return "Remove `matcher`, because Claude Code documents none for this event."
    target, example = MATCHERS[event]
    if example is None:
        return f"Set `matcher` to text that names the {target} you mean, or remove it."
    return f'Set `matcher` to text that names the {target} you mean, such as `"{example}"`, or remove it.'


def malformed_fields(handler):
    kind = handler["type"]
    return [field for field, row in FIELD_TABLE.items()
            if row.accepts and kind in row.kinds and field in handler and not row.accepts(handler[field])]


def handler_record(event, group, position, handler, bad, matcher_bad):
    kind = handler["type"]
    if "if" not in handler:
        condition = "none"
    else:
        condition = "filters" if event in TOOL_EVENTS else "never_runs"
    background = any(kind in FIELD_TABLE[name].kinds and handler.get(name) is True for name in ("async", "asyncRewake"))
    return {"event": event, "group": group, "position": position, "kind": kind, "background": background,
            "if_state": condition, "exec": "args" in handler,
            "invalid": (["matcher"] if matcher_bad else []) + list(bad),
            "continue_on_block": handler.get("continueOnBlock") is True,
            "on_failure": handler.get("onFailure") if handler.get("onFailure") in ("continue", "block") else None}


def supported(record):
    return record["kind"] in EVENT_TYPES[record["event"]]


def runs(record):
    return record["if_state"] != "never_runs" and supported(record)


def decides(record):
    return (runs(record) and record["kind"] in FACTS and not record["background"] and not record["invalid"]
            and record["event"] in DECISION_EVENTS)


def effect(record, disabled):
    if disabled or not runs(record) or record["background"] or record["invalid"]:
        return None
    kind, event = record["kind"], record["event"]
    if kind in FACTS or (kind in ("prompt", "agent") and event in MODEL_EFFECTS):
        return EFFECTS.get(event)
    if event == "TeammateIdle" and (kind == "agent" or kind == "prompt" and record["continue_on_block"]):
        return EFFECTS[event]
    return None


def field_names(fields):
    names = [f"`{field}`" for field in fields]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def invalid_field_groups(record):
    grouped = {}
    for field in record["invalid"]:
        observed = record["kind"] in (FIELD_TABLE[field].observed if field in FIELD_TABLE else TESTED_KINDS)
        grouped.setdefault(observed, []).append(field)
    return grouped.items()


def option_gaps(kind, records, disabled):
    positions = {}
    for record in records:
        for field in record["invalid"]:
            if field in FIELD_TABLE and not FIELD_TABLE[field].reason:
                positions.setdefault((field, record["event"], record["group"]), []).append(record["position"])
    gaps = []
    for (field, event, group), numbers in positions.items():
        gap = hook_field_gap(field, event, group, numbers)
        if not disabled:
            if kind in FIELD_TABLE[field].observed:
                gap += " Claude Code skipped such a hook in our test."
            else:
                gap += " With this field, stay-safe can't tell whether Claude Code runs it."
        gaps.append(gap)
    return gaps


def handler_note(record, disabled):
    notes = [f"{record['event']}: matcher group {record['group']}, hook {record['position']}"]
    if record["invalid"]:
        if record["exec"]:
            notes.append(EXEC)
        if record["event"] == "PreSkillShellCommand":
            notes.append(SKILL_VERSION)
        if not disabled:
            for observed, fields in invalid_field_groups(record):
                outcome = ("Claude Code skipped such a hook in our test" if observed
                           else "stay-safe can't tell whether Claude Code runs it")
                notes.append(f"invalid {field_names(fields)}: {outcome}")
        if not supported(record):
            notes.append(UNSUPPORTED.format(HEADS[record["kind"]][0].split(";")[0], record["event"]))
        return "; ".join(notes)
    notes += [EXEC] if record["exec"] else []
    notes += {"filters": [FILTERED], "never_runs": [NEVER]}.get(record["if_state"], [])
    notes += [BACKGROUND] if record["background"] else []
    notes += [SKILL_VERSION] if record["event"] == "PreSkillShellCommand" else []
    notes += [DECIDES] if decides(record) else []
    notes += [effect(record, disabled)] if effect(record, disabled) else []
    if not supported(record):
        notes.append(UNSUPPORTED.format(HEADS[record["kind"]][0].split(";")[0], record["event"]))
        if record["event"] == "PreSkillShellCommand" and record["kind"] in ("prompt", "agent") and not disabled:
            notes.append(SKILL_BLOCK)
    if record["kind"] in ("prompt", "agent"):
        if record["event"] == "PermissionRequest" and supported(record):
            notes.append(NORMAL_FLOW)
        elif record["event"] == "PreToolUse":
            notes.append(BLOCKS)
        if record["kind"] == "agent" and runs(record):
            notes.append(READS)
    return "; ".join(notes)


def resolve(entries, discovered):
    programs = [entry for entry in entries if entry["kind"] == "program"
                and (entry["name"] in HELPER_USE or entry["name"] in WORKSPACE_COMMANDS)]
    winners = {entry["name"]: entry["source"] for entry in programs} if discovered else {}
    flags = [entry for entry in entries if "disable_all_hooks" in entry["facts"]]
    lists = {entry["source"] for entry in entries if entry["facts"].get("http_allowlist")}
    for flag in flags:
        value = flag["facts"]["disable_all_hooks"]
        flag["observations"] = [INVALID_FLAG if value == "invalid" else str(value).lower()]
        if discovered and flag is not flags[-1] and value != flags[-1]["facts"]["disable_all_hooks"]:
            flag["observations"].append(f"overridden by {flags[-1]['source']}")
    gaps, disabled_any = [], False
    for entry in entries:
        facts = entry["facts"]
        name, source = entry["name"], entry["source"]
        workspace_command = entry["kind"] == "program" and name in WORKSPACE_COMMANDS
        if workspace_command:
            entry["observations"] = [COMMAND] + ([PROJECT] if facts["project"] else [])
            facts["configured_program"] = True
        if name in winners and source != winners[name]:
            entry["observations"].append(f"overridden by {winners[name]}")
            facts["configured_program"] = False
            continue
        if "handlers" not in facts and not workspace_command:
            continue
        scoped = flags if discovered else [flag for flag in flags if flag["source"] == source]
        winner = scoped[-1] if scoped else None
        disabled = winner is not None and winner["facts"]["disable_all_hooks"] is True
        if workspace_command:
            if disabled:
                facts["configured_program"] = False
                location = "this file" if source == winner["source"] else winner["source"]
                entry["observations"].append(COMMAND_DISABLE_SOURCE + location)
                if discovered:
                    gaps.append(COMMAND_SUPPRESSED.format(name))
            continue
        gaps.extend(f"{source}: {gap}" for gap in option_gaps(facts["kind"], facts["handlers"], disabled))
        active = not disabled and any(runs(record) for record in facts["handlers"])
        if facts["kind"] in FACTS:
            facts[FACTS[facts["kind"]]] = active
        facts["allowlist"] = facts["kind"] == "http" and bool(entry["source"] in lists or discovered and lists)
        observations = list(HEADS[facts["kind"]]) + ([ALLOWLIST] if facts["allowlist"] else [])
        observations += [handler_note(record, disabled) for record in facts["handlers"]]
        if disabled:
            disabled_any = True
            observations.append(DISABLED if winner["source"] == entry["source"]
                                else f"turned off by disableAllHooks in {winner['source']}")
        observations += [PROJECT] if facts["project"] else []
        entry["observations"] = observations
        if facts["kind"] == "mcp_tool" and active:
            message = MCP_INVALID_GAP if any(record["invalid"] for record in facts["handlers"]) else MCP_GAP
            gaps.append(f"{entry['source']}: {message}")
    if discovered and disabled_any:
        gaps.append(UNREAD_ENABLE)
    return gaps


@exclude_account_files
def read_file(path, source, *, discovered=False, sources_read=None, scope=None, location=None, competing_rules=None, cloud=False):
    reader = SettingsReader(source)
    reader.scope = scope
    reader.cloud = cloud
    try:
        if cloud:
            directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                fd = open_input(path.name, dir_fd=directory)
            finally:
                os.close(directory)
        else:
            fd = open_input(path)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("not a regular file")
            content = stream.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            reader.gap("Settings file exceeds the 1 MiB size limit.")
            return [], sorted(reader.gaps)
        data = json.loads(content.decode("utf-8"), parse_constant=invalid_json_constant)
        if not isinstance(data, dict):
            reader.gap(SELECTED_LIST if not discovered and isinstance(data, list) else UNREADABLE)
            return [], sorted(reader.gaps)
    except FileNotFoundError:
        if cloud or not discovered:
            reader.gap(UNREADABLE if discovered else SELECTED_MISSING)
            return [], sorted(reader.gaps)
        reader.add(["settings"], "settings file", ["absent"])
        return reader.read({})
    except json.JSONDecodeError as error:
        reader.gap(UNREADABLE if discovered else f"{JSON_STOPPED} {error.lineno}.")
        return [], sorted(reader.gaps)
    except (OSError, RecursionError, ValueError):
        reader.gap(UNREADABLE)
        return [], sorted(reader.gaps)
    if sources_read is not None:
        sources_read.append(source)
    if location:
        location.capture(info, content, "Claude Code")
    result = reader.read(data)
    if competing_rules is not None and reader.competing_kinds:
        competing_rules[source] = (scope, reader.competing_kinds)
    return result
