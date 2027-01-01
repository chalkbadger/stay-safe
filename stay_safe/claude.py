import errno
import hashlib
import ipaddress
import json
import os
import posixpath
import re
import stat
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath, PureWindowsPath
from plistlib import InvalidFileException, loads as load_plist
from xml.parsers.expat import ExpatError

from . import provenance as inventory
from . import financial_services, mcp_read_only
from .claude_startup import MODES
from .codex import MAX_BYTES, Reader, bounded_descriptor, bounded_read, exclude_account_files, invalid_json_constant
from .codex import open_input, public_name, series, user_home
from .codex_permissions import docker_socket_path
from .codex_rules import PROGRAMS
from .rules import CREDENTIAL_SERVICES, CREDENTIALS, DELETES, I69_STARTUP_COMMAND, MODEL_GATEWAY, PLUGIN_INSTALLS, PUSHES, SHELL_PREFIX, TRUST_INCIDENT
from .urls import split_url

if sys.platform == "darwin":
    from grp import getgrnam
else:
    getgrnam = None

MEMORY_ENABLED = "autoMemoryEnabled"
MEMORY_DIRECTORY = "autoMemoryDirectory"
MEMORY_DISABLE_ENV = "CLAUDE_CODE_DISABLE_AUTO_MEMORY"
MEMORY_READ_BLOCK = "blockReadsOutsideWorkingDirectories"
MEMORY_ENV_GAP = f"{MEMORY_DISABLE_ENV} has an unrecognized value. stay-safe withheld it."
PERMISSIONS = {"allow", "ask", "deny", "defaultMode", "disableAutoMode", "disableBypassPermissionsMode",
               MEMORY_READ_BLOCK}
WRITE_BLOCK = "blockWritesOutsideWorkingDirectories"
OTHER_DOCUMENTED_PERMISSIONS = {"additionalDirectories", WRITE_BLOCK, "denyInsteadOfPrompting"}
PERMISSION_RULE_PLACEMENT = ("Claude Code ignores rules here, so they have no effect. Put rules in "
                             "`permissions.allow`, `permissions.ask` or `permissions.deny` as `Tool(pattern)`, "
                             "for example `Read(./.env.local)`.")
BYPASS_DISABLE = "disableBypassPermissionsMode"
BYPASS_DISABLED = "disable"
BYPASS_ACCEPTANCE = "skipDangerousModePermissionPrompt"
BYPASS_DISABLE_INVALID = ('permissions.disableBypassPermissionsMode should be "disable"; stay-safe skipped it.')
SKIP_PROMPT_INVALID = "skipDangerousModePermissionPrompt should be true or false; stay-safe skipped it."
SANDBOX = {"enabled", "autoAllowBashIfSandboxed", "allowUnsandboxedCommands", "failIfUnavailable", "network",
           "excludedCommands"}
SOCKETS = ("allowUnixSockets", "allowAllUnixSockets")
EXCLUDED_COMMANDS_FIELD = "sandbox.excludedCommands"
ALLOWED_DOMAINS_FIELD = "sandbox.network.allowedDomains"
ALLOWED_DOMAINS_INVALID = f"{ALLOWED_DOMAINS_FIELD} needs a list of domain entries."
ALLOWED_DOMAINS_UNCHECKED = f"{ALLOWED_DOMAINS_FIELD}: Effective network access remains unchecked."
EXCLUDED_COMMAND_MATCHES = "sandbox.excludedCommands has configured patterns. Which commands match these patterns remains unchecked."
SANDBOX_FILESYSTEM_OBJECT = "sandbox.filesystem needs a JSON object. stay-safe skipped it."
ALLOW_WRITE = "sandbox.filesystem.allowWrite"
ADDITIONAL_DIRECTORIES = "permissions.additionalDirectories"
EXCEPTION_LIST_INVALID = "`{}` should be a list of text entries; stay-safe skipped it."
PADDED_DENY_PATH = "?a space-padded path"
DENY_READ_LIST = "sandbox.filesystem.denyRead must be a list of paths. stay-safe skipped it."
CREDENTIAL_FILES = "sandbox.credentials.files"
CREDENTIAL_FILES_LIST = f"{CREDENTIAL_FILES} must be a list of entries. stay-safe skipped it."
CREDENTIAL_FILES_UNCHECKED = f"{CREDENTIAL_FILES} has unchecked entries with paths withheld."
CREDENTIAL_MASK_PROJECT = "Claude Code drops `mask` entries from project settings"
ALLOW_READ_LIST = "sandbox.filesystem.allowRead must be a list of paths. stay-safe couldn't check it."
DENY_WRITE_LIST = "sandbox.filesystem.denyWrite must be a list of paths. stay-safe skipped it."
ALLOW_WRITE_LIST = f"{ALLOW_WRITE} must be a list of paths. stay-safe couldn't check it."
FILESYSTEM_LIST_GAPS = {"denyRead": DENY_READ_LIST, "allowRead": ALLOW_READ_LIST,
                        "denyWrite": DENY_WRITE_LIST, "allowWrite": ALLOW_WRITE_LIST}
SOCKET_LIST = "sandbox.network.allowUnixSockets isn't a list of paths; stay-safe skipped it."
PREFERENCES = {"$schema", "model", "theme", "language", "verbose", "outputStyle", "editorMode", "tui", "viewMode",
               "alwaysThinkingEnabled", "effortLevel", "autoUpdatesChannel", "cleanupPeriodDays", "timeFormat",
               "timeZone", "prefersReducedMotion", "showTurnDuration", "terminalProgressBarEnabled",
               "spinnerTipsEnabled", "autoCompactEnabled", "fastMode", "feedbackSurveyRate", "spellcheck",
               "syntaxHighlightingDisabled", "vimInsertModeRemaps", "keybindingFlavor", "maxProseWidth",
               "showThinkingSummaries", "autoScrollEnabled", "copyOnSelect", "emojiCompletionEnabled"}
NAMED = {"additionalDirectories", "agent", "allowedMcpServers", "apiKeyHelper",
         "deniedMcpServers", "disableAllHooks", "disableAutoMode", "disabledMcpjsonServers",
         "enableAllProjectMcpServers", "enabledMcpjsonServers", "enabledPlugins", "env", "extraKnownMarketplaces",
         "hooks", "autoContinueAtUsageLimit", "pluginConfigs", "processWrapper", "skipAutoPermissionPrompt",
         "skipDangerousModePermissionPrompt", "sshConfigs", "sshHostCommands", "statusLine", "worktree"}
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
    def __init__(self, kinds, accepts=None, expected=None, reason=None, observed=(), presence=None):
        self.kinds = kinds
        self.accepts = accepts
        self.expected = expected
        self.reason = reason
        self.observed = observed
        self.presence = presence


APPROVAL_WORD = re.compile(r"""(?:[^\s'"\\;&|]|'[^']*'|"[^"\\]*")+""")
ASSIGNMENT = re.compile(r"([A-Za-z_][A-Za-z_0-9]*)=(.*)", re.DOTALL)
CREDENTIAL_NOTE = "may contain a credential"
KNOWN_CREDENTIAL = "contains a credential"
COLON_TEXT = "colon: read as text"


def credential_note(notes):
    return next((note for note in notes if note in (CREDENTIAL_NOTE, KNOWN_CREDENTIAL)), None)


def stored_value(value):
    return (value.strip() and not any(char in value for char in "$`*?<>")
            and not re.fullmatch(r"%\w+%|\{.*\}|\[.*\]|your[-_ ].*|replace[-_ ]me|redacted|placeholder|"
                                 r"(?:[\w-]+[-_])?x+|\.{3,}", value, re.I))


def secret_name(name):
    name = name.upper().replace("-", "_")
    return name in CREDENTIAL_SERVICES or re.search(r"(?:^|_)(?:TOKEN|SECRET|PASSWORD|PASSWD|API_KEY)$|^PGPASSWORD$", name)


STORED_FIELD = re.compile(
    r"""(?:^|[\s'"?&;|])(?:\$env:([\w-]+)[ \t]*=[ \t]*|(\w[\w-]*)=)""", re.I)
FIELD_VALUE = re.compile(r"""'[^']*'|"[^"]*"|[^\s'"&;|]*""")
MYSQL_PATH = re.compile(r"""(?:"[^"]*[/\\]mysql(?:\.exe)?"|'[^']*[/\\]mysql(?:\.exe)?'|[^\s'";&|]*[/\\]mysql(?:\.exe)?)(?=\s)""", re.I)


def approval_credential(command):
    for piece in re.finditer(r"[a-zA-Z0-9_-]+", command):
        token = piece[0].removeprefix("-p")
        if (len(token) >= 16 and token_like(token) and not token.lower().startswith("npm_config_") and stored_value(token)
                and command[max(0, piece.start() - 1):piece.start()] not in ("$", "*", "<")
                and command[piece.end():piece.end() + 1] not in ("*", ">", "?")
                and (not token.lower().startswith(("akia", "asia")) or re.fullmatch(r"[A-Z0-9]{20}", token))):
            return KNOWN_CREDENTIAL
    display = re.match(r"\s*(?:\S*[/\\])?(grep|echo|printf)(?:\.exe)?\s", command, re.I)
    if not display or (display[1].lower() != "grep" and re.match(
            r"""(?:[^'"\\>]|\\.|'[^']*'|"[^"\\]*")*>>?[ \t]*[^\s>&|;]""", command)):
        end = 0
        for match in STORED_FIELD.finditer(command):
            if match.start() < end or not secret_name(match[1] or match[2]):
                continue
            field = FIELD_VALUE.match(command, match.end())
            end = field.end()
            value = field[0].rstrip("\\")
            if value in ("", "await", "+") or value[0] not in "\"'" and re.search(r"[()\[\]{}\\]|^%\w$", value):
                continue
            if (match[2] and match[0][0] not in "&?" and end >= len(command) - 1
                    and re.fullmatch(r"[\w-]+\.[a-zA-Z]+", value)):
                continue
            if stored_value(value.strip("\"'")):
                return CREDENTIAL_NOTE
    options = ("--password", "--token", "--api-key")
    program = previous = None
    pos = 0
    while pos < len(command):
        if command[pos] in ";&|\r\n":
            program = previous = None
            pos += 1
            continue
        if command[pos] in " \t":
            pos += 1
            continue
        if command[pos] == "#":
            break
        if program is None and (path := MYSQL_PATH.match(command, pos)):
            program = "mysql"
            pos = path.end()
            continue
        word = APPROVAL_WORD.match(command, pos)
        if not word:
            break
        arg = word[0].replace('"', "").replace("'", "")
        pos = word.end()
        if pos < len(command) and command[pos] not in " \t\r\n;&|":
            break
        name, equals, value = arg.partition("=")
        assignment = ASSIGNMENT.fullmatch(arg)
        candidate = value if assignment or (equals and name.startswith("--")) else arg
        literal = ""
        if program is None:
            if assignment:
                if secret_name(name):
                    literal = value
            elif arg not in ("env", "export"):
                program = arg.rsplit("/", 1)[-1]
                if program.lower() in ("mysql", "mysql.exe"):
                    program = "mysql"
        elif arg == "--":
            break
        elif (previous in options or (program == "sshpass" and previous == "-p")) and not arg.startswith("-"):
            literal = arg
        elif name in options and equals:
            literal = value
        elif program == "mysql" and arg.startswith("-p"):
            literal = arg[2:]
        elif program == "curl" and previous in ("-u", "--user"):
            literal = arg.partition(":")[2]
        else:
            header = re.fullmatch(r"Authorization:[ \t]*(?:(?:Bearer|Basic|Token)[ \t]+)?(\S+)",
                                  candidate.removeprefix("-H"), re.I)
            if header and header[1].lower() not in ("bearer", "basic", "token"):
                literal = header[1]
            for key, item in re.findall(r"(?:^|[{,])\s*([\w-]+)\s*:\s*([^,}]+)", candidate.removeprefix("-H")):
                if secret_name(key) and stored_value(item.strip()):
                    return CREDENTIAL_NOTE
        url = re.match(r"[a-zA-Z][\w+.-]*://([^/?#\s@]+)@[^/?#\s]+", candidate)
        if url:
            literal = url[1].partition(":")[2]
        if stored_value(literal):
            return CREDENTIAL_NOTE
        previous = arg
    return None


def seconds(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


class PrivatePlugin(str):
    pass


def plugin_label(plugin):
    if not isinstance(plugin, PrivatePlugin) and len(plugin) <= 100 and PLUGIN_ID.fullmatch(plugin):
        return f"the plugin `{plugin}`"
    return PLUGIN_WITHHELD


def install_record_valid(record):
    return (isinstance(record, dict) and isinstance(record.get("scope"), str)
            and isinstance(record.get("installPath"), str) and bool(record["installPath"]))


def unplaced_record(record):
    scope = record["scope"]
    if scope == "user":
        return None
    if scope in ("project", "local"):
        path = record.get("projectPath")
        return None if isinstance(path, str) and path else f"a record has scope `{scope}` and no `projectPath`"
    if scope in ("managed", "synced"):
        return f"a record has scope `{scope}`"
    return "a record has a scope stay-safe doesn't recognize"


def project_record(records, folder, plugin, where):
    label = plugin_label(plugin)
    unplaced = list(dict.fromkeys(filter(None, map(unplaced_record, records))))
    if unplaced:
        return None, RECORD_UNPLACED.format(label, " and ".join(unplaced), where)
    applicable = [record for record in records if record["scope"] == "user"
                  or folder is not None and without_trailing_slash(record["projectPath"]) == folder]
    if len(applicable) == 1:
        return applicable[0], None
    return None, (RECORD_SEVERAL if applicable else RECORD_ELSEWHERE).format(label, where)


def marketplace_origins(data):
    if "extraKnownMarketplaces" not in data:
        return {}
    value = data["extraKnownMarketplaces"]
    if not isinstance(value, dict):
        return {None: "unknown"}
    found = {}
    for name, entry in value.items():
        source = entry.get("source") if isinstance(entry, dict) else None
        kind = source.get("source") if isinstance(source, dict) else None
        if kind in ("directory", "file"):
            found[name] = "local"
        elif kind not in CACHED_SOURCES:
            found[name] = "unknown"
    return found


def unread_origin(plugin, origins):
    marketplace = plugin.rpartition("@")[2]
    if marketplace in UNCACHED_SUFFIXES:
        return NOT_FROM_A_MARKETPLACE.format(plugin_label(plugin), marketplace)
    origin = origins.get(marketplace, origins.get(None))
    if origin == "local":
        return LOCAL_MARKETPLACE.format(plugin_label(plugin))
    if origin == "unknown":
        return UNKNOWN_MARKETPLACE.format(plugin_label(plugin))
    return None


def open_folder(name, parent=None):
    from .other_projects import FOLDERS
    FOLDERS.check(name, parent)
    if os.name == "nt":
        from .windows_readers import checked_directory

        with checked_directory(name if parent is None else parent / name) as folder:
            return folder
    return os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY, dir_fd=parent)


def folder_entry_metadata(name, folder):
    return os.stat(name, dir_fd=folder, follow_symlinks=False) if isinstance(folder, int) else (folder / name).lstat()


def close_folder(folder):
    if os.name != "nt":
        os.close(folder)


MANAGED_SETTINGS_DIRS = {
    "darwin": Path("/Library/Application Support/ClaudeCode"),
    "linux": Path("/etc/claude-code"),
}
MANAGED_PROFILE_PATHS = {"darwin": Path("/Library/Managed Preferences/com.anthropic.claudecode.plist")}
MANAGED_SETTINGS_FILE = "managed-settings.json"
MANAGED_DROP_INS = "managed-settings.d"
MANAGED_MCP_SOURCE = "managed-mcp"
MANAGED_MCP_FILE = "managed-mcp.json"
MANAGED_SETTINGS_SOURCE = "managed-settings"
MANAGED_POLICY_SOURCE = "managed-policy-"
MANAGED_LINK_OUTSIDE = "symbolic link may leave the system folder"
LINUX_OVERFLOW_ID = 65534
MANAGED_OWNERSHIP_GAP = "Stay Safe can't tell who owns the system policy files from where it runs."
MANAGED_HOOKS = "allowManagedHooksOnly"
MANAGED_PERMISSION_RULES = "allowManagedPermissionRulesOnly"
MANAGED_RESTRICTIVE_LISTS = ("ask", "deny")
MANAGED_HOOKS_ON = ("If this policy applies, Claude Code blocks user, project and local hooks. "
                    "Check your organization's policy before relying on these hooks.")
MANAGED_BEHAVIOR = "managedSourcesBehavior"
MANAGED_CONTROL_KEYS = {MANAGED_BEHAVIOR, "wslInheritsWindowsSettings"}
WINDOWS_MANAGED_KEY = r"SOFTWARE\Policies\ClaudeCode"
WINDOWS_MANAGED_VALUE = "Settings"


def managed_boolean(value):
    if value is True or value == "true":
        return True
    if value is False or value == "false":
        return False
    return None


@dataclass
class ManagedDocument:
    source: str
    path: Path
    data: dict = None
    gap: str = ""
    metadata: os.stat_result = None
    link_may_leave: bool = False

    @property
    def status(self):
        return "unreadable" if self.gap else "read"


@dataclass
class ManagedSource:
    label: str
    data: dict
    documents: tuple[ManagedDocument, ...] = ()


@dataclass
class ManagedResolution:
    behavior: str
    chosen: list[ManagedSource]
    skipped: list[ManagedSource]
    uncertain: bool

    def hook_lock_source(self):
        return self.lock_source(MANAGED_HOOKS)

    def lock_source(self, key):
        if self.uncertain:
            return None
        return next((source.label for source in self.chosen if managed_boolean(source.data.get(key)) is True), None)

    def force_enabled_plugins(self):
        enabled = next((value for source in self.chosen
                        if isinstance(value := source.data.get("enabledPlugins"), dict)), {})
        return {plugin for plugin, value in enabled.items() if value is True}


def open_managed_folder(name, parent=None):
    try:
        return open_folder(name, parent)
    except OSError as error:
        if error.errno in (errno.ELOOP, errno.ENOTDIR, errno.EMLINK):
            raise ValueError("A folder in its path is a symbolic link or is not a directory.") from None
        raise


def managed_folder(folder, opened=None):
    directory = open_managed_folder(folder.anchor)
    try:
        path = Path(folder.anchor)
        if opened is not None:
            opened[path] = os.fstat(directory)
        for part in folder.parts[1:]:
            child = open_managed_folder(part, directory)
            os.close(directory)
            directory = child
            path /= part
            if opened is not None:
                opened[path] = os.fstat(directory)
        return directory
    except BaseException:
        os.close(directory)
        raise


def managed_settings_content(name, directory):
    descriptor = open_input(name, dir_fd=directory)
    content, info, reason = bounded_descriptor(descriptor, MAX_BYTES, inventory.TOO_LARGE)
    if reason:
        raise ValueError(reason if reason == inventory.TOO_LARGE else "Expected a regular file.")
    return content, info


def managed_gap(source, path, error):
    reason = str(error) if isinstance(error, ValueError) else "The path could not be read."
    return ManagedDocument(source, path, gap=reason)


def managed_link_may_leave(path, directory, system):
    try:
        target = Path(os.readlink(path.name, dir_fd=directory))
    except OSError:
        return True
    if target.parts[:1] == ("..",) and path.parent == system / MANAGED_DROP_INS:
        candidate = system / Path(*target.parts[1:])
    else:
        candidate = path.parent / target
    return (candidate != system and system not in candidate.parents) or ".." in candidate.parts


def managed_link_document(source, path, directory, system):
    may_leave = system is not None and managed_link_may_leave(path, directory, system)
    return ManagedDocument(source, path, gap="The file is a symbolic link.", link_may_leave=may_leave)


def read_managed_document(source, path, directory, *, optional=True, system=None):
    try:
        content, info = managed_settings_content(path if directory is None else path.name, directory)
    except FileNotFoundError as error:
        return None if optional else managed_gap(source, path, error)
    except (OSError, ValueError) as error:
        if isinstance(error, OSError) and error.errno in (errno.ELOOP, errno.EMLINK):
            if directory is None:
                return ManagedDocument(source, path, gap="The file is a symbolic link.")
            return managed_link_document(source, path, directory, system)
        return managed_gap(source, path, error)

    plist = source == "plist"
    try:
        data = (load_plist(content) if plist else
                json.loads(content.decode("utf-8"), parse_constant=invalid_json_constant))
        if not isinstance(data, dict):
            raise ValueError
    except (ValueError, InvalidFileException, ExpatError, RecursionError, IndexError, AttributeError,
            OverflowError):
        kind = "plist dictionary" if plist else "JSON object"
        return ManagedDocument(source, path, gap=f"The file must contain a valid {kind}.")
    return ManagedDocument(source, path, data, metadata=info if system is not None else None)


def read_managed_mcp_metadata(path, directory):
    try:
        info = folder_entry_metadata(path.name, directory)
    except FileNotFoundError:
        return None
    except OSError as error:
        return managed_gap(MANAGED_MCP_SOURCE, path, error)
    if stat.S_ISLNK(info.st_mode):
        return managed_link_document(MANAGED_MCP_SOURCE, path, directory, path.parent)
    if not stat.S_ISREG(info.st_mode):
        return ManagedDocument(MANAGED_MCP_SOURCE, path, gap="Expected a regular file.")
    return ManagedDocument(MANAGED_MCP_SOURCE, path, metadata=info)


def read_managed_profile(path):
    try:
        directory = managed_folder(path.parent)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        return managed_gap("plist", path, error)
    try:
        return read_managed_document("plist", path, directory)
    finally:
        os.close(directory)


def read_managed_drop_ins(path, parent, opened):
    try:
        directory = open_managed_folder(path.name, parent)
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as error:
        return [managed_gap("drop-ins", path, error)]
    try:
        if opened is not None:
            opened[path] = os.fstat(directory)
        return [read_managed_document("drop-ins", path / name, directory, optional=False, system=path.parent)
                for name in managed_drop_in_names(directory)]
    except OSError as error:
        return [managed_gap("drop-ins", path, error)]
    finally:
        os.close(directory)


def read_managed_documents(folder, profile_path=None, *, opened=None):
    documents = []
    if profile_path is not None and (profile := read_managed_profile(profile_path)) is not None:
        documents.append(profile)
    path = folder / MANAGED_SETTINGS_FILE
    try:
        directory = managed_folder(folder, opened)
    except FileNotFoundError:
        if opened is not None:
            opened.clear()
        return documents
    except (OSError, ValueError) as error:
        return [*documents, managed_gap("file", path, error)]
    try:
        for document in (read_managed_document("file", path, directory, system=folder),
                         read_managed_mcp_metadata(folder / MANAGED_MCP_FILE, directory)):
            if document is not None:
                documents.append(document)
        return documents + read_managed_drop_ins(folder / MANAGED_DROP_INS, directory, opened)
    finally:
        os.close(directory)


def managed_drop_in_names(directory):
    return [name for name in sorted(os.listdir(directory)) if name.endswith(".json") and not name.startswith(".")]


def windows_managed_paths():
    if os.name != "nt":
        return None
    return Path(r"C:\Program Files\ClaudeCode"), Path(r"C:\ProgramData\ClaudeCode") / MANAGED_SETTINGS_FILE


def read_windows_registry_settings(hive):
    from winreg import HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE, KEY_QUERY_VALUE, OpenKey, QueryValueEx, REG_EXPAND_SZ, REG_SZ

    root = HKEY_LOCAL_MACHINE if hive == "HKLM" else HKEY_CURRENT_USER
    with OpenKey(root, WINDOWS_MANAGED_KEY, 0, KEY_QUERY_VALUE) as key:
        content, kind = QueryValueEx(key, WINDOWS_MANAGED_VALUE)
    if kind not in (REG_SZ, REG_EXPAND_SZ) or not isinstance(content, str):
        raise ValueError("The registry value must be a JSON string.")
    return content


def read_windows_registry_document(hive):
    path = Path(f"{hive}\\{WINDOWS_MANAGED_KEY}\\{WINDOWS_MANAGED_VALUE}")
    try:
        content = read_windows_registry_settings(hive)
    except FileNotFoundError:
        return None
    except OSError:
        return ManagedDocument(hive, path, gap="The registry value could not be read.")
    except ValueError as error:
        return managed_gap(hive, path, error)
    if len(content) > MAX_BYTES or len(content.encode("utf-8", errors="surrogatepass")) > MAX_BYTES:
        return ManagedDocument(hive, path, gap="The registry value exceeds the 1 MiB size limit.")
    try:
        data = json.loads(content, parse_constant=invalid_json_constant)
        if not isinstance(data, dict):
            raise ValueError
    except (ValueError, RecursionError):
        return ManagedDocument(hive, path, gap="The registry value must contain a valid JSON object.")
    return ManagedDocument(hive, path, data)


def check_windows_managed_folder(folder):
    if os.name == "nt":
        open_managed_folder(folder)
        return
    for path in (*reversed(folder.parents), folder):
        if not stat.S_ISDIR(path.lstat().st_mode):
            raise ValueError("A folder in its path is a symbolic link or is not a directory.")


def read_windows_managed_files(folder):
    base = folder / MANAGED_SETTINGS_FILE
    try:
        check_windows_managed_folder(folder)
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as error:
        return [managed_gap("file", base, error)]
    file = read_managed_document("file", base, None)
    documents = [file] if file is not None else []
    drop_ins = folder / MANAGED_DROP_INS
    try:
        check_windows_managed_folder(drop_ins)
        if os.name == "nt":
            from .windows_readers import checked_directory

            with checked_directory(drop_ins) as checked:
                names = managed_drop_in_names(checked)
        else:
            names = managed_drop_in_names(drop_ins)
    except FileNotFoundError:
        return documents
    except (OSError, ValueError) as error:
        return [*documents, managed_gap("drop-ins", drop_ins, error)]
    return documents + [read_managed_document("drop-ins", drop_ins / name, None, optional=False) for name in names]


def read_windows_managed_documents(folder):
    hklm = read_windows_registry_document("HKLM")
    files = read_windows_managed_files(folder)
    hkcu = read_windows_registry_document("HKCU")
    return [document for document in (hklm, *files, hkcu) if document is not None]


def legacy_windows_policy_present(path, gaps):
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return False
    except OSError:
        gaps.append("Legacy Windows managed settings: Could not check for a legacy policy file.")
        return False
    return stat.S_ISREG(mode) or stat.S_ISLNK(mode)


def managed_admin_groups():
    groups = {0}
    if sys.platform == "darwin" and getgrnam is not None:
        try:
            groups.add(getgrnam("admin").gr_gid)
        except KeyError:
            pass
    return groups


def managed_mode_causes(info, admin_groups, gaps, *, protected_child=False):
    causes = []
    unknown_owner = sys.platform == "linux" and LINUX_OVERFLOW_ID in (info.st_uid, info.st_gid)
    if unknown_owner and MANAGED_OWNERSHIP_GAP not in gaps:
        gaps.append(MANAGED_OWNERSHIP_GAP)
    if not unknown_owner and info.st_uid != 0:
        causes.append("non-root ownership")
    if info.st_mode & stat.S_ISVTX and protected_child:
        return causes
    if not unknown_owner and info.st_mode & stat.S_IWGRP and info.st_gid not in admin_groups:
        causes.append("non-administrator group-write bit set")
    if info.st_mode & stat.S_IWOTH:
        causes.append("POSIX other-write bit set")
    return causes


def managed_access_findings(folder, opened, documents, gaps):
    admin_groups = managed_admin_groups()
    children = {path.parent: info for path, info in opened.items()
                if path != path.parent and path != folder / MANAGED_DROP_INS}
    for path, info in opened.items():
        child = children.get(path)
        protected = child is not None and child.st_uid == 0
        if causes := managed_mode_causes(info, admin_groups, gaps, protected_child=protected):
            yield path, causes, True
    for document in documents:
        if document.link_may_leave:
            yield document.path, [MANAGED_LINK_OUTSIDE], False
        elif document.metadata is not None and (causes := managed_mode_causes(document.metadata, admin_groups, gaps)):
            yield document.path, causes, False


def has_managed_policy(data, windows):
    return any(key not in MANAGED_CONTROL_KEYS and (not windows or value is not None)
               for key, value in data.items())


def merge_managed_permission_rules(earlier, later):
    merged = dict(later)
    for key in MANAGED_RESTRICTIVE_LISTS:
        before, after = earlier.get(key), later.get(key)
        if isinstance(before, list):
            merged[key] = (list(dict.fromkeys(rule for rule in (*before, *after) if isinstance(rule, str)))
                           if isinstance(after, list) else before)
    return merged


def resolve_managed_policy(documents, *, windows=False):
    groups = {}
    for document in documents:
        if document.source == MANAGED_MCP_SOURCE:
            continue
        source = "file" if document.source == "drop-ins" else document.source
        groups.setdefault(source, []).append(document)

    candidates, gaps, skipped = [], [], []
    behavior_source = None
    admin_present = False
    for rank, group in enumerate(groups.values()):
        if group[0].source == "HKCU" and admin_present:
            hkcu = group[0]
            if not hkcu.gap and has_managed_policy(hkcu.data, windows):
                skipped.append(ManagedSource(hkcu.source, hkcu.data))
            continue
        if windows and group[0].source != "HKCU":
            admin_present |= any(document.gap or has_managed_policy(document.data, windows) for document in group)
        labels, data = [], {}
        for document in group:
            if document.gap:
                gaps.append(rank)
                continue
            if document.source not in labels:
                labels.append(document.source)
            earlier_plugins = data.get("enabledPlugins")
            earlier_permissions = data.get("permissions")
            data.update(document.data)
            if isinstance(earlier_plugins, dict) and isinstance(plugins := document.data.get("enabledPlugins"), dict):
                data["enabledPlugins"] = {**earlier_plugins, **plugins}
            if isinstance(earlier_permissions, dict) and isinstance(permissions := document.data.get("permissions"), dict):
                data["permissions"] = merge_managed_permission_rules(earlier_permissions, permissions)
        has_policy = has_managed_policy(data, windows)
        if behavior_source is None and (has_policy or MANAGED_BEHAVIOR in data):
            behavior_source = data
        if has_policy:
            candidates.append((rank, ManagedSource(" + ".join(labels), data, tuple(group))))

    behavior = "merge" if behavior_source is not None and behavior_source.get(MANAGED_BEHAVIOR) == "merge" else "first-wins"
    sources = [source for _, source in candidates]
    if behavior == "merge":
        return ManagedResolution(behavior, sources, skipped, bool(gaps))
    uncertain = bool(gaps) and (not candidates or min(gaps) <= candidates[0][0])
    return ManagedResolution(behavior, sources[:1], sources[1:] + skipped, uncertain)


def cached_folder(install_path, home):
    current = home.absolute() / "plugins"
    path = Path(install_path)
    try:
        parts = path.relative_to(current / "cache").parts
        if not parts or ".." in parts:
            return None
        descriptor = open_folder(current)
        try:
            for part in ("cache", *parts):
                child = open_folder(part, descriptor)
                close_folder(descriptor)
                descriptor = child
        finally:
            close_folder(descriptor)
    except (OSError, ValueError):
        return None
    return current / "cache" / Path(*parts)


def plugin_json(folder, directories, name, shape=dict, *, regular_only=False, outcome=None):
    data, unread = plugin_data(folder, directories, name, shape, regular_only=regular_only)
    if unread:
        inventory.record(outcome, "skipped", "Could not read the expected plugin JSON.")
    elif data is None:
        inventory.record(outcome, "missing")
    return data, unread


def plugin_data(folder, directories, name, shape, *, regular_only):
    held = []
    try:
        try:
            held.append(open_folder(folder))
        except FileNotFoundError:
            return None, False
        for directory in directories:
            held.append(open_folder(directory, held[-1]))
        if regular_only and not stat.S_ISREG(folder_entry_metadata(name, held[-1]).st_mode):
            return None, True
        descriptor = open_input(name, dir_fd=held[-1])
        content, _, reason = bounded_descriptor(descriptor, MAX_BYTES)
        if reason:
            return None, True
        data = json.loads(content.decode("utf-8"), parse_constant=invalid_json_constant)
    except FileNotFoundError:
        return None, False
    except (OSError, ValueError, RecursionError):
        return None, True
    finally:
        for descriptor in held:
            close_folder(descriptor)
    return (data, False) if isinstance(data, shape) else (None, True)


def read_plugin_manifest(folder, outcome=None):
    return plugin_json(folder, (".claude-plugin",), "plugin.json", outcome=outcome)


def read_plugin_hooks(folder, source, plugin, off=None, *, http_inputs=None, manifest_read=None, outcome=None, plugin_facts=None):
    reader = SettingsReader(source)
    reader.http_inputs = HttpHookInputs() if http_inputs is None else http_inputs
    label = plugin_label(plugin)
    data, unread = plugin_json(folder, ("hooks",), "hooks.json", outcome=outcome)
    if unread:
        reader.gap(PLUGIN_HOOKS_UNREAD.format(label))
    elif data is not None:
        if "hooks" in data:
            reader.add_hooks(data["hooks"], from_plugin=label)
        elif "modules" not in data:
            reader.gap(PLUGIN_NO_WRAPPER.format(label))
    manifest, unread = read_plugin_manifest(folder) if manifest_read is None else manifest_read
    if unread:
        reader.gap(PLUGIN_MANIFEST_UNREAD.format(label))
    elif manifest is not None and manifest.get("hooks", "./hooks/hooks.json") != "./hooks/hooks.json":
        reader.gap(PLUGIN_MANIFEST_HOOKS.format(label))
    if plugin_facts is not None:
        plugin_facts["hooks_checked"] = data is not None and not reader.gaps and (bool(off) or not data.get("modules"))
    if data is not None and "modules" in data:
        reader.gap(PLUGIN_MODULES_OFF.format(label, off) if off else PLUGIN_MODULES.format(label))
    return reader.entries, sorted(reader.gaps)


def manifest_monitors(manifest):
    experimental = manifest.get("experimental")
    return isinstance(experimental, dict) and "monitors" in experimental


def monitor_trigger(entry):
    when = entry.get("when", "always")
    if when == "always":
        return ""
    if isinstance(when, str) and when.startswith(SKILL_TRIGGER) and when[len(SKILL_TRIGGER):]:
        return when[len(SKILL_TRIGGER):]
    return None


def read_plugin_monitors(folder, source, plugin, manifest_read, outcome=None):
    reader = SettingsReader(source)
    label = plugin_label(plugin)
    manifest, manifest_unread = manifest_read
    if manifest is not None and manifest_monitors(manifest):
        inventory.record(outcome, "skipped", "The manifest specifies custom monitors.")
        reader.gap(PLUGIN_MANIFEST_MONITORS.format(label))
        return [], sorted(reader.gaps)
    data, unread = plugin_json(folder, ("monitors",), "monitors.json", list, outcome=outcome)
    if unread:
        reader.gap(PLUGIN_MONITORS_UNREAD.format(label))
        return [], sorted(reader.gaps)
    if manifest_unread and data is not None:
        reader.gap(PLUGIN_MONITORS_MANIFEST_UNREAD.format(label))
        return [], sorted(reader.gaps)
    shown = label != PLUGIN_WITHHELD
    for position, entry in enumerate(data or [], 1):
        valid = isinstance(entry, dict) and isinstance(entry.get("name"), str) and entry["name"]
        command = entry.get("command") if valid else None
        skill = monitor_trigger(entry) if valid else None
        if not (isinstance(command, str) and command.strip()) or skill is None:
            reader.gap(PLUGIN_MONITOR_ENTRY.format(label))
            continue
        name = entry["name"] if shown and public_name(entry["name"]) else None
        skill_name = skill if shown and skill and public_name(skill) else None
        starts = ("starts at session start" if not skill else
                  f"starts the first time skill {skill_name} runs" if skill_name else
                  "starts the first time a skill runs")
        reader.entries.append({"id": f"{source}:monitors.{position}", "source": source,
                               "name": f"monitors.{position}", "kind": "monitor",
                               "observations": [f"monitor {name}" if name else f"monitor {position} (name withheld)",
                                                starts, COMMAND],
                               "facts": {"configured_program": True, "from_plugin": label, "monitor_name": name,
                                         "monitor_position": position, "monitor_skill": skill_name,
                                         "monitor_on_skill": bool(skill)}})
    return reader.entries, sorted(reader.gaps)


def plugin_mcp_reference(folder, value, outcome=None):
    if not isinstance(value, str) or not value.endswith(".json"):
        return None
    path, windows = Path(value), PureWindowsPath(value)
    if path.anchor or windows.anchor or ".." in windows.parts:
        return None
    if ":" in value or (os.name == "nt" and any(part.endswith((".", " ")) for part in path.parts)):
        return None
    data, _ = plugin_json(folder, path.parts[:-1], path.name, regular_only=True, outcome=outcome)
    servers = data.get("mcpServers", data) if data is not None else None
    return servers if isinstance(servers, dict) else None


def plugin_mcp_reference_number(source):
    return source.partition("-mcp-file-")[2] if source and source.startswith("plugin-") else ""


def plugin_mcp_location(source):
    if number := plugin_mcp_reference_number(source):
        return f"JSON file named by entry {number} of mcpServers in .claude-plugin/plugin.json"
    return ".claude-plugin/plugin.json" if source.endswith("-mcp-manifest") else MCP_FILE


def plugin_mcp_place(source, prefix=""):
    location = plugin_mcp_location(source)
    return f"the {location}" if plugin_mcp_reference_number(source) else f"{prefix}`{location}`"


def read_plugin_mcp(folder, source, plugin, coverage, manifest_read, inputs=None):
    inputs = inputs or inventory.Inventory()
    label = plugin_label(plugin)
    data, unread = plugin_json(folder, (), MCP_FILE, outcome=inputs.add(source))
    servers = data.get("mcpServers", data) if data is not None else {}
    root_unread = unread or not isinstance(servers, dict)
    if root_unread:
        coverage.unread_plugin(plugin)
        servers = {}
    owners = dict.fromkeys(servers, source)
    declarations = {source: servers}

    manifest_source = f"{source}-manifest"
    manifest, manifest_unread = manifest_read
    manifest = manifest or {}
    values = manifest.get("mcpServers", [])
    uninspected = "channels" in manifest
    for index, value in enumerate(values if isinstance(values, list) else [values], 1):
        if isinstance(value, dict):
            origin, mapping = manifest_source, value
        else:
            origin = f"{source}-file-{index}"
            outcome = inputs.add(origin)
            mapping = plugin_mcp_reference(folder, value, outcome)
            if mapping is None and outcome["status"] == "read":
                inventory.record(outcome, "skipped", "Invalid plugin MCP reference or server list.")
            if mapping is None:
                uninspected = True
                continue
        declarations.setdefault(origin, {}).update(mapping)
        owners.update(dict.fromkeys(mapping, origin))

    entries, gaps = [], []
    if uninspected or manifest_unread:
        coverage.unread_plugin(plugin, manifest=True)
    if uninspected:
        gaps.append(f"{manifest_source}: {PLUGIN_MANIFEST_MCP.format(label)}")
    server_gaps = {**MCP_SERVER_GAPS, "helper": PLUGIN_MCP_HELPER}
    for origin, mapping in declarations.items():
        reader = SettingsReader(origin)
        mcp_servers(reader, origin, {name: server for name, server in mapping.items() if owners[name] == origin},
                    server_gaps, coverage, hide=label == PLUGIN_WITHHELD, prefix=plugin_prefix(plugin), from_plugin=label)
        entries.extend(reader.entries)
        gaps.extend(reader.gaps)
    if root_unread:
        unchecked = "its root-file declarations" if entries else "that plugin's MCP servers"
        gaps.append(f"{source}: {PLUGIN_MCP_UNREAD.format(label, unchecked)}")
    sources = dict.fromkeys([*(entry["source"] for entry in entries), *(gap.partition(":")[0] for gap in gaps)])
    return entries, sorted(gaps), {origin: plugin_mcp_location(origin) for origin in sources}


def list_plugin_bin(folder, source, plugin, outcome=None):
    reader = SettingsReader(source)
    held = []
    try:
        held.append(open_folder(folder))
        held.append(open_folder("bin", held[0]))
        if os.name == "nt":
            from .windows_readers import checked_directory

            with checked_directory(held[1]) as folder:
                names = os.listdir(folder)
        else:
            names = os.listdir(held[1])
    except FileNotFoundError:
        inventory.record(outcome, "missing")
        return [], []
    except OSError:
        inventory.record(outcome, "skipped", "Could not list the plugin bin directory.")
        reader.gap(PLUGIN_BIN_UNREAD.format(plugin_label(plugin)))
        return [], sorted(reader.gaps)
    finally:
        for descriptor in held:
            close_folder(descriptor)
    visible = plugin_label(plugin) != PLUGIN_WITHHELD
    shown = sorted(name for name in names if visible and PROGRAM_NAME.fullmatch(name))
    hidden = len(names) - len(shown)
    if not names:
        return [], []
    observations = ([f"names: {', '.join(shown)}"] if shown else []) + (
        [f"{hidden} name{'s' if hidden != 1 else ''} withheld"] if hidden else [])
    reader.entries.append({"id": f"{source}:bin", "source": source, "name": "bin", "kind": "plugin bin folder",
                           "observations": observations, "facts": {}})
    return reader.entries, sorted(reader.gaps)


def without_trailing_slash(path):
    return path.rstrip("/") or "/"


def install_records(home, label, outcome=None):
    where = f"{label}/{RECORD_FILE}"
    try:
        if home is None:
            raise FileNotFoundError
        content, _, reason = bounded_descriptor(open_input(home / RECORD_FILE), MAX_BYTES, inventory.TOO_LARGE)
    except (FileNotFoundError, NotADirectoryError):
        inventory.record(outcome, "missing")
        return None, [RECORD_MISSING.format(where)]
    except OSError as error:
        inventory.record(outcome, "skipped", inventory.UNREADABLE)
        return None, [(RECORD_SYMLINK if error.errno == errno.ELOOP else RECORD_UNREADABLE).format(where)]
    if reason:
        inventory.record(outcome, "skipped", reason)
        return None, [(RECORD_LARGE if reason == inventory.TOO_LARGE else RECORD_UNREADABLE).format(where)]
    try:
        data = json.loads(content.decode("utf-8"), parse_constant=invalid_json_constant)
    except (ValueError, RecursionError):
        inventory.record(outcome, "skipped", "Invalid JSON.")
        return None, [RECORD_NOT_JSON.format(where)]
    if not isinstance(data, dict) or not isinstance(data.get("plugins"), dict):
        inventory.record(outcome, "skipped", "Invalid plugin records.")
        return None, [RECORD_SHAPE.format(where)]
    records = {plugin: found if isinstance(found, list) and all(map(install_record_valid, found)) else None
               for plugin, found in data["plugins"].items()}
    bad = list(records.values()).count(None)
    if bad:
        return records, [RECORD_BAD_ENTRIES.format(where, "1 plugin entry" if bad == 1 else f"{bad} plugin entries",
                                                   "it" if bad == 1 else "them")]
    return records, []


def boolean(value):
    return isinstance(value, bool)


def text(value):
    return isinstance(value, str)


def nonempty(value):
    return text(value) and bool(value.strip())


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
    "type": HookField(ALL_TYPES),
    "if": HookField(ALL_TYPES, nonempty, presence="optional"),
    "command": HookField(("command",), nonempty, presence="required"),
    "args": HookField(("command",), text_list, presence="exclusive"),
    "url": HookField(("http",), nonempty, presence="required"),
    "server": HookField(("mcp_tool",), nonempty, presence="required"),
    "tool": HookField(("mcp_tool",), nonempty, presence="required"),
    "prompt": HookField(("prompt", "agent"), nonempty, presence="required"),
    "continueOnBlock": HookField(("prompt",), boolean, "true or false")}
HANDLER_SHAPES = {name: row for name, row in FIELD_TABLE.items() if row.presence}
OPTIONAL_HOOK_FIELDS = {name: row for name, row in FIELD_TABLE.items() if row.accepts and not row.presence}
FIELD_GAP = re.compile(r"(" + "|".join(("matcher", *OPTIONAL_HOOK_FIELDS)) +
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
DISABLE_SKILL_SHELL = "disableSkillShellExecution"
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
MCP_APPROVALS = ("enableAllProjectMcpServers", "enabledMcpjsonServers", "disabledMcpjsonServers")
PROGRAM_SETTINGS = {"hooks", "disableAllHooks", "allowedHttpHookUrls", "enabledPlugins", *HELPER_USE, *WORKSPACE_COMMANDS,
                    *MCP_APPROVALS,
                    *LOCAL_COMMAND_SCOPE}
PLUGIN_OVERRIDE_SOURCES = ("`.claude/settings.local.json`, any `--settings` you pass when starting Claude Code, "
                           "and settings managed by your organization")
PLUGIN_SCOPE = ("This scan checks your settings.",
                "To check your installed plugin hooks, run stay-safe on your computer without `--config`.")
PLUGIN_SCOPE_LOCAL = ("This scan checks supported hooks in your plugins' cached copies. "
                      "Other parts of a plugin can still load when its hooks are off.",
                      f"Check {PLUGIN_OVERRIDE_SOURCES} for overrides.")
UNREAD_PLUGINS = " ".join(PLUGIN_SCOPE)
UNREAD_PLUGINS_LOCAL = " ".join(PLUGIN_SCOPE_LOCAL)
PLUGIN_ID = re.compile(r"[A-Za-z0-9._-]+@[A-Za-z0-9._-]+")
PLUGIN_WITHHELD = "a plugin whose name stay-safe withholds"
RECORD_FILE = "plugins/installed_plugins.json"
RECORD_TAIL = "and those plugins' hooks stay unchecked."
RECORD_LEAD = "Claude Code plugins: "
RECORD_MISSING = (RECORD_LEAD + "stay-safe couldn't find {0}, so it can't tell where the plugins your settings turn on "
                  "are installed, " + RECORD_TAIL + " If you installed plugins, check that this file exists in that folder.")
RECORD_UNREADABLE = (RECORD_LEAD + "stay-safe couldn't read {0}, so it can't tell where the plugins your settings "
                     "turn on are installed, " + RECORD_TAIL + " Check that your user can read the file.")
RECORD_SYMLINK = (RECORD_LEAD + "{0} is a symbolic link, and stay-safe doesn't follow symbolic links, so it can't tell "
                  "where the plugins your settings turn on are installed, " + RECORD_TAIL +
                  " Replace the link with the regular file.")
RECORD_LARGE = (RECORD_LEAD + "{0} is larger than 1 MiB, so stay-safe didn't read it and can't tell where the plugins "
                "your settings turn on are installed, " + RECORD_TAIL + " Check what made the file this large.")
RECORD_NOT_JSON = (RECORD_LEAD + "{0} isn't valid JSON, so stay-safe can't tell where the plugins your settings turn "
                   "on are installed, " + RECORD_TAIL + " Fix the file's JSON syntax.")
RECORD_SHAPE = (RECORD_LEAD + "{0} doesn't have the shape stay-safe expects: an object whose `plugins` field maps each "
                "plugin ID to a list of records with `scope` and `installPath`. "
                "stay-safe didn't evaluate it, " + RECORD_TAIL)
RECORD_BAD_ENTRIES = (RECORD_LEAD + "{0} has {1} that don't match the expected shape, so stay-safe ignored {2}. Each "
                      "plugin ID must map to a list of records with `scope` and `installPath`.")
ONE_PLUGIN_TAIL = "and that plugin's hooks stay unchecked."
RECORD_ELSEWHERE = (RECORD_LEAD + "stay-safe found no install of {0} for this project, " + ONE_PLUGIN_TAIL +
                    " Check {1} for a record of it with scope `user`, or with this folder as its `projectPath`.")
RECORD_SEVERAL = (RECORD_LEAD + "stay-safe found more than one install record of {0} for this project, so it can't "
                  "tell which copy Claude Code loads, " + ONE_PLUGIN_TAIL + " Check the plugin's records in {1}.")
RECORD_UNPLACED = (RECORD_LEAD + "stay-safe can't tell whether every install record of {0} applies to this project: "
                   "{1}. It used none of them, " + ONE_PLUGIN_TAIL + " Check the plugin's records in {2}.")
UNCACHED_SUFFIXES = ("synced", "inline", "skills-dir")
CACHED_SOURCES = ("github", "git", "url", "npm", "settings")
NOT_FROM_A_MARKETPLACE = (RECORD_LEAD + "{0} has an ID ending in `@{1}`, which isn't a marketplace install, so "
                          "stay-safe didn't read it, " + ONE_PLUGIN_TAIL)
LOCAL_MARKETPLACE = (RECORD_LEAD + "{0} comes from a marketplace that your settings add from a folder or file on your "
                     "computer. Claude Code may load that plugin from there, so stay-safe didn't read its hooks. Check "
                     "the hooks in that folder yourself.")
UNKNOWN_MARKETPLACE = (RECORD_LEAD + "{0} comes from a marketplace whose source in your settings' "
                       "`extraKnownMarketplaces` stay-safe doesn't recognise, so it can't tell where Claude Code loads "
                       "that plugin from and read nothing from it, " + ONE_PLUGIN_TAIL + " Check that marketplace's "
                       "`source`.")
OUTSIDE_CACHE = (RECORD_LEAD + "the install folder for {0} isn't a plain folder inside {1}/plugins/cache, so stay-safe "
                 "read nothing from it, " + ONE_PLUGIN_TAIL + " Check the `installPath` of the plugin's record in "
                 "{1}/" + RECORD_FILE + ".")
PLUGIN_HOOKS_UNREAD = ("stay-safe couldn't read the cached hooks file of {0}, so that plugin's hooks stay unchecked. "
                       "It must be a regular file of at most 1 MiB that holds a JSON object, with no symbolic link on "
                       "the way.")
PLUGIN_NO_WRAPPER = "The cached hooks file of {0} has no top-level `hooks` key, so Claude Code won't load it."
PLUGIN_MODULES = ("The cached hooks file of {0} has a `modules` key, so the plugin can run JavaScript inside Claude "
                  "Code, and stay-safe doesn't read that code.")
PLUGIN_MODULES_STEP = f"Check {PLUGIN_OVERRIDE_SOURCES} for overrides that could turn the JavaScript back on."
PLUGIN_MODULES_OFF = ("In the settings we checked, `{1}` turns off the JavaScript listed in the hooks file of {0}. "
                      "The JavaScript itself is outside this scan. " + PLUGIN_MODULES_STEP)
PLUGIN_MANIFEST_HOOKS = ("The cached manifest of {0} declares hooks, which Claude Code adds to the ones in "
                         "`hooks/hooks.json`, and stay-safe doesn't read hooks declared there.")
PLUGIN_MANIFEST_MONITORS = ("The cached manifest of {0} declares monitors under `experimental.monitors`, which Claude "
                            "Code reads instead of `monitors/monitors.json`, and stay-safe doesn't read them.")
PLUGIN_MONITORS_UNREAD = ("stay-safe couldn't read the cached monitors file of {0}, so that plugin's monitors stay "
                          "unchecked. It must be a regular file of at most 1 MiB that holds a JSON array, with no "
                          "symbolic link on the way.")
PLUGIN_MONITORS_MANIFEST_UNREAD = ("stay-safe couldn't read the cached manifest of {0}, so it can't tell whether Claude "
                                  "Code reads that plugin's monitors from `monitors/monitors.json` or from the "
                                  "manifest, and reports none of them.")
PLUGIN_MONITOR_ENTRY = ("The cached monitors file of {0} has an entry stay-safe can't read. Each entry needs a `name` "
                        "and a `command`, and `when` must be `always` or `on-skill-invoke:` followed by a skill name.")
SKILL_TRIGGER = "on-skill-invoke:"
PLUGIN_MANIFEST_MCP = ("Some MCP declarations or channels in the cached manifest of {0} are unchecked. "
                       "The report uses readable declarations. Unchecked declarations may add or replace servers.")
PLUGIN_MCP_UNREAD = ("stay-safe couldn't read the cached `.mcp.json` of {0}, so {1} stay unchecked. "
                     "It must be a regular file of at most 1 MiB that holds a JSON object, with no symbolic link "
                     "on the way.")
PLUGIN_MCP_HELPER = "Server {} sets headersHelper, a command Claude Code runs when it connects. stay-safe withheld it."
PLUGIN_BIN_UNREAD = ("stay-safe couldn't list the `bin` folder in the cached copy of {0}, so the names in it stay "
                     "unlisted. Check that `bin` is a folder you can read and not a symbolic link.")
PROGRAM_NAME = re.compile(r"[A-Za-z0-9._-]{1,100}")
PLUGIN_MANIFEST_UNREAD = ("stay-safe couldn't read the cached manifest of {0}, so its extra hooks and MCP "
                          "additions or overrides stay unchecked.")
PLUGIN_CACHE_SET = (RECORD_LEAD + "CLAUDE_CODE_PLUGIN_CACHE_DIR is set, so Claude Code keeps plugins in a folder "
                    "stay-safe doesn't read, " + RECORD_TAIL)
PLUGINS_NOT_AN_OBJECT = ("enabledPlugins is not an object of plugin IDs, so stay-safe did not evaluate it. Make it an "
                         "object that maps each plugin ID to true or false, or remove it.")
PLUGIN_NOT_A_BOOLEAN = ("enabledPlugins entry {} is not true or false; stay-safe did not evaluate it. Set it to "
                        "true or false, or remove it.")
MINI_SHAI_HULUD_LOADERS = frozenset(["2be36c46d3f421bbd89bcb94997afb85020a672d82b64114637741411d7fc919",
                                     "6cb3fc3650355973b8a1ed86619a3f412fb0700f29c1c3a736cada4c2c76a9f7"])
WORM_COMMANDS = {"node .claude/setup.mjs": "I19", I69_STARTUP_COMMAND: "I69"}
WORM_COMMAND_OF = {worm: command for command, worm in WORM_COMMANDS.items()}
WORM_FILES = {"I19": ".claude/setup.mjs", "I69": ".github/setup.js"}
LOADER_STATES = {"match": "matches a known loader", "different": "differs from the known copies", "missing": "is missing",
                 "not regular": "isn't a regular file, or it is reached through a symbolic link",
                 "too large": "is larger than 1 MiB", "unreadable": "couldn't be read"}
SELECTED_WORM = {
    "I19": ("{} {} `node .claude/setup.mjs`, the command the Mini Shai-Hulud worm planted (I19). stay-safe doesn't "
            "know which project this file belongs to, so it couldn't check whether `.claude/setup.mjs` matches a known "
            "copy of the worm's loader."),
    "I69": ("{} {} `node .github/setup.js`, the command the AI Hulud worm planted (I69). stay-safe doesn't know which "
            "project this file belongs to, and it doesn't read `.github/setup.js`, so it can't confirm the file is the "
            "worm."),
}
COMMAND = "command withheld"
DISABLED = "turned off by disableAllHooks in this file"
UNREAD_ENABLE = ("disableAllHooks turns off the hooks found, but .claude/settings.local.json, managed settings and "
                 "--settings were not read and could turn them back on.")
UNREAD_HTTP_LIST = ("allowedHttpHookUrls blocks HTTP hooks in the settings checked, but other settings that stay-safe "
                    "didn't combine with these could add patterns: {}.")
PARTIAL_HTTP_LIST = ("allowedHttpHookUrls blocks some HTTP hooks in the settings checked. See Setup for their locations. "
                     "Other settings that stay-safe didn't combine with these could add patterns: {}.")
OTHER_HTTP_LISTS = ".claude/settings.local.json, managed settings and --settings"
PROJECT = "project settings"
HTTP = "HTTP hook"
ADDRESS = "address withheld"
HEADS = {"command": [COMMAND], "http": [HTTP, ADDRESS], "prompt": ["prompt hook; prompt withheld"],
         "agent": ["agent hook; prompt withheld"], "mcp_tool": ["MCP tool hook; server and tool withheld"]}
KINDS = ("command", "http", "prompt", "agent", "mcp_tool")
FACTS = {"command": "configured_program", "http": "network_access"}
DECIDES = "can approve or change tool calls"
PRE_TOOL_DECIDES = "can block, change or approve tool calls"
EXEC = "exec form; arguments withheld"
FILTERED = "runs only for matching tool calls; if rule withheld"
NEVER = "never runs: if is set on an event without tool calls"
BACKGROUND = "runs in the background; can't approve or block"
BLOCKS = "can block the call or let it continue"
READS = "can read and search files"
NORMAL_FLOW = "leaves the decision to the normal flow"
CAPABILITIES = {FILTERED, BACKGROUND, DECIDES, PRE_TOOL_DECIDES, BLOCKS, READS, NORMAL_FLOW}
UNSUPPORTED = "{} isn't supported on {}, so Claude Code skips it"
SKILL_VERSION = "needs Claude Code v2.1.332 or later"
SKILL_BLOCK = "Claude Code can't run it and blocks each injected shell command it matches"
ALLOWLIST = "allowedHttpHookUrls is set; whether this address matches was not checked"
HTTP_LIST_BLOCK = "blocked by allowedHttpHookUrls in the settings checked"
INVALID_FLAG = "not true or false"
MCP_GAP = ("hooks contains MCP tool hooks, which call a tool on an MCP server without asking you; that server was not "
           "evaluated.")
MCP_INVALID_GAP = "hooks contains MCP tool hooks. The configured MCP server was not evaluated."
UNKNOWN_EVENT = ("hooks contains an event Claude Code doesn't document; its name was withheld and its hooks were not "
                 "evaluated.")
DRIVE_PATH = re.compile(r"[A-Za-z]:[/\\]")
RULE = re.compile(r"([^\s()]+)(?:\((.*)\))?", re.DOTALL)
GLOBAL_INSTRUCTION_PATH = "~/.claude/CLAUDE.md"
GLOBAL_INSTRUCTION_RULES = ("Edit", f"Edit({GLOBAL_INSTRUCTION_PATH})", "Edit(~/.claude/**)")
UNCERTAIN_BASH = "Bash pattern scope unchecked"
EVERY_TOOL = "every tool on this server"
ONE_TOOL = "one tool (name withheld)"
UNCERTAIN_BASH_DENY = "scope of a Bash deny rule was not checked"
POWERSHELL_SCOPE = "permissions.allow contains PowerShell rules; only the peer-message check evaluates what they allow."
POWERSHELL_READ = "permissions.allow contains PowerShell rules; they were read only for the peer-message warning."
UNCERTAIN_POWERSHELL = "PowerShell pattern scope unchecked"
PROCESS_COMMANDS = ("pkill", "killall")
INTERPRETERS = ("python", "python3", "node", "ruby", "perl", "bash", "sh", "zsh")
POWERSHELL_ALL = ("PowerShell", "PowerShell(*)")
VIRTUAL_PYTHON = re.compile(r"(?:\./)?\.?venv/(?:bin|Scripts)/python(?:3|\.exe)?")
PROJECT_PYTHON = "project Python"
ADDITIONAL_RUNNERS = ("cmd", "cmd.exe", "powershell.exe", "pwsh", "php", "xargs", "sudo", "py")
CODE_PREFIXES = (*INTERPRETERS, *ADDITIONAL_RUNNERS,
                 "python3 -c", "python3 -m", "/usr/bin/python3", "python3.11",
                 "npx", "uvx", "uv run", "deno", "bun", "node -e", "bunx", "pnpm dlx",
                 "awk", "env", "powershell")
PROJECT_SCRIPT = re.compile(r"npm test|(?:npm run|make) [a-zA-Z0-9_./][a-zA-Z0-9_./:-]*")
PUSH_COMMAND = "git push"
FORCE_PUSH_RULES = ("git push *--force*", "git push -f*", "git push * -f*")
BRANCH_PUSH_RULES = {branch: (f"git push * {branch}", f"git push *:{branch}") for branch in ("main", "master")}
FEATURE_PUSH_RULES = set(FORCE_PUSH_RULES).union(*BRANCH_PUSH_RULES.values())
PUSH_PREFIX = "prefix: git push"
NARROW_GIT = "narrower Git pattern"
PR_COMMAND = "gh pr create"
MERGE_COMMAND = "gh pr merge"
RELEASE_COMMAND = "gh release create"
BASH_RULE_LIMIT = "Bash rules match the command as written"
BASH_COMMAND_SPELLING = BASH_RULE_LIMIT + ", so"
DESTRUCTIVE_GIT_RULE = re.compile(
    r"git[ \t]+(reset[ \t]+--hard|clean|checkout[ \t]+--|restore|sparse-checkout)(?=\Z|[ \t*]|:\*\Z)")
DATABASE_CLIENTS = ("psql", "mysql", "sqlite3")
DATABASE_MCP_TOOL = "execute_sql"
WHOLE_TOOL_DENIES = {"Bash", "Bash(*)", "WebFetch"}
UNREADABLE = "Settings file is missing, unreadable, a symlink, or not a JSON object; raw errors were withheld."
SELECTED_MISSING = "stay-safe couldn't find the file you selected."
SELECTED_LIST = "This file contains a list. Claude Code settings need a JSON object."
JSON_STOPPED = "The JSON parser stopped at line"


MCP_PART = r"[^\s*()_](?:[^\s*()]*[^\s*()_])?"
MCP_RULES = (re.compile(r"mcp__([^\s*()_][^\s*()]*)__\*"), re.compile(rf"mcp__({MCP_PART})"),
             re.compile(rf"mcp__({MCP_PART})__({MCP_PART})"))


def mcp_rule(rule):
    for form, pattern in enumerate(MCP_RULES):
        found = pattern.fullmatch(rule)
        if found and (form == 0 or rule[5:].count("__") == form - 1):
            return found[1], found[2] if form == 2 else None
    return None


def managed_rule_inventory(permissions, key):
    rules = permissions.get(key)
    if not isinstance(rules, list):
        return []
    entries = []
    for number, rule in enumerate(rules, 1):
        if not isinstance(rule, str) or not (match := RULE.fullmatch(rule)):
            continue
        tool = match[1]
        if tool.startswith("mcp__"):
            parts = mcp_rule(tool)
            shown = parts is not None and all(public_name(part) for part in parts if part is not None)
        else:
            shown = public_name(tool)
        entries.append({"number": number, "tool": tool if shown else None})
    return entries


def mcp_reach(competing, allowed):
    server, tool = competing
    whole = server if tool is None else f"{server}__{tool}"
    if allowed[0] == whole or allowed[0].startswith(whole + "__"):
        return "all"
    if allowed[0] == server and tool is not None:
        return "all" if allowed[1] == tool else "some" if allowed[1] is None else None
    return None


def git_command_alternative(subject, subcommand):
    return f"{subject} written another way, such as `git -C <folder> {subcommand}`, or run from a script or a git alias,"


AUTO_MODE_COMMANDS = {
    PUSHES: {
        PUSH_COMMAND: ("pushing", "each push",
                       git_command_alternative("a push", "push")),
        PR_COMMAND: ("opening pull requests", "each new pull request", None),
        MERGE_COMMAND: ("merging pull requests", "each pull request merge", None),
        RELEASE_COMMAND: ("publishing releases", "each release", None),
    },
    DELETES: {
        "rm": ("deleting files with `rm`", "each `rm` command",
               "a delete written another way, such as `git worktree remove` or `find -delete`, or run from a script,"),
    },
    PLUGIN_INSTALLS: {
        "claude plugin": ("installing plugins and adding plugin marketplaces", "installing plugins or adding marketplaces via `claude plugin`",
                          "a plugin change made another way, such as by editing `~/.claude/settings.json` "
                          "or plugin files or by running the install from a script,"),
    },
}


PLUGIN_COMMAND_ALIAS = "claude plugins"
AUTO_MODE_COMMAND_PREFIXES = tuple(command for commands in AUTO_MODE_COMMANDS.values() for command in commands)
COMMIT_COMMAND = "git commit"
PR_REVIEW_COMMAND = "gh pr review"
PUBLISH_COMMANDS = ("npm publish", "pnpm publish", "yarn publish", "twine upload")
OPTION_FORMS = {PUSH_COMMAND: ("git -* push", "git -* push *"),
                "npm publish": ("npm -* publish", "npm -* publish *")}
OPTION_PATTERNS = tuple(pattern for forms in OPTION_FORMS.values() for pattern in forms)
PUSH_OPTIONS_NOTE = "Option patterns can match `git -C <folder> push` or another Git command with a `push` argument."
PUBLISH_NOTE = "Without these rules, auto mode may approve publication. Matching `npm publish` commands normally prompt."
CHECKED_COMMANDS = (*OPTION_PATTERNS, *PUBLISH_COMMANDS, *PROCESS_COMMANDS, "kill", *AUTO_MODE_COMMAND_PREFIXES, PLUGIN_COMMAND_ALIAS, *DATABASE_CLIENTS,
                    COMMIT_COMMAND, PR_REVIEW_COMMAND)


def prefix_covers(pattern, command):
    if pattern in (None, "*"):
        return True
    if pattern.endswith((" *", ":*")):
        prefix = pattern[:-2]
        words = command.split()
        normalized = words[0] if command in OPTION_PATTERNS else " ".join(words)
        if prefix and (normalized == prefix or normalized.startswith(prefix + " ")):
            return True
    return pattern.endswith("*") and command.startswith(pattern[:-1])


def covered_commands(specifier, commands=CHECKED_COMMANDS):
    return {command for command in commands
            if command in OPTION_PATTERNS and specifier in (command, command.replace("-*", "*"))
            or prefix_covers(specifier, command)}


def bash_matches(pattern, command):
    if uncertain_bash_pattern(pattern):
        return False
    if pattern is None or pattern == command:
        return True
    if "*" not in pattern:
        return False
    if pattern.count("*") == 1 and pattern.endswith("*"):
        return prefix_covers(pattern, command)
    first, *middle, last = pattern.split("*")
    if not command.startswith(first) or not command.endswith(last):
        return False
    start, end = len(first), len(command) - len(last)
    for piece in middle:
        index = command.find(piece, start, end)
        if index < 0:
            return False
        start = index + len(piece)
    return start <= end


def option_asks(commands, covered):
    return [f"Bash({pattern})" for command in commands for pattern in OPTION_FORMS.get(command, ())
            if pattern not in covered]


MCP_FLAG_GAP = "enableAllProjectMcpServers should be true or false; stay-safe skipped it."
MCP_LIST_GAP = "{} should be a list of server names; stay-safe skipped it."
MCP_SOURCE = "mcp-1"
MCP_FILE = ".mcp.json"
MCP_UNREAD = (".mcp.json should be a regular file holding a JSON object of at most 1 MiB, opened without a symbolic "
              "link; stay-safe listed none of its servers.")
MCP_NOT_AN_OBJECT = "stay-safe listed none of the servers in .mcp.json. Its mcpServers should be an object."
MCP_SERVER_GAPS = {
    "object": "Server {} should be an object; stay-safe skipped it.",
    "type": "Server {} should have type stdio, http, sse or ws; stay-safe skipped it.",
    "command": "Server {} should have its command written as text; stay-safe skipped it.",
    "helper": ("Server {} sets headersHelper, a command Claude Code runs when it connects once you trust "
               "this folder. stay-safe withheld it."),
}
MCP_TRANSPORTS = ("stdio", "http", "streamable-http", "sse", "ws")
MCP_ALIASES = {"streamable-http": "http"}
GLOBAL_CONFIG_SOURCE = "global-config"
REMOTE_CONTROL = "remoteControlAtStartup"
DISABLE_REMOTE = "disableRemoteControl"
DISABLE_CONNECTORS = "disableClaudeAiConnectors"
REMOTE_SETTINGS = (REMOTE_CONTROL, DISABLE_REMOTE, DISABLE_CONNECTORS)
CHROME = "claudeInChromeDefaultEnabled"
STARTUP_KEYS = (CHROME, "autoConnectIde", REMOTE_CONTROL)
STARTUP_INVALID = "`{}` should be true or false. stay-safe skipped it."
ACCOUNT_KEYS = ("mcpServers", *STARTUP_KEYS)
PROJECT_KEYS = ("mcpServers",)
TRUST_SOURCE = "workspace-trust"
TRUST_KIND = "workspace trust"
TRUST_PATH_KIND = "marked path existence"
TRUST_KEY = "hasTrustDialogAccepted"
TRUST_INVALID = "{} in {} should be a Boolean (true or false) {}. stay-safe skipped those trust marks."
TRUST_LOOKUP_LIMIT = 128
TRUST_PATH_DEPTH_LIMIT = 32
TOGGLE_KEYS = ("enabledMcpServers", "disabledMcpServers")
COMPUTER_USE = "computer-use"
BUILT_IN_MCP = "built-in MCP server"
OFF_BY_DEFAULT = "built-in, off by default"
MCP_TOGGLE_ON = "enabled for this project by enabledMcpServers in {}"
MCP_TOGGLE_OFF = "disabled for this project by disabledMcpServers in {}"
MCP_TOGGLE_IGNORED = "listed in {} in {}, which Claude Code ignores for this server"
MCP_TOGGLE_NOT_A_LIST = ("stay-safe didn't read {} in {} for this project, so it changed no server's state there. It "
                         "should be a list of server names.")
MCP_TOGGLE_UNKNOWN = ("{} in {} for this project names {}. stay-safe can't tell whether "
                      "{} a built-in server that is off by default, which this list would turn on.")
ACCOUNT_MAX_BYTES = 16 * 1024 * 1024
USER_MCP_SOURCE = "user-mcp"
USER_SCOPE = "user scope"
PRIVATE_ADDRESS = "loopback or private address"
USER_MCP_UNREAD = ("{} should be a regular file holding a JSON object of at most 16 MiB, opened without a symbolic "
                   "link. stay-safe could not check startup connections, user-scope or local-scope MCP servers, "
                   "or workspace trust marks.")
USER_MCP_NOT_AN_OBJECT = "stay-safe listed none of the user-scope MCP servers in {}. Its mcpServers should be an object."
USER_MCP_GAPS = {**MCP_SERVER_GAPS, "helper": PLUGIN_MCP_HELPER}
LOCAL_MCP_SOURCE = "local-mcp"
LOCAL_SCOPE = "local scope for this project"
LOCAL_HELPER = "headersHelper withheld"
LOCAL_MCP_COUNT = "MCP server count"
LOCAL_MCP_OTHERS = "{} local-scope MCP server{} in other projects"
LOCAL_MCP_UNUSABLE = ("stay-safe listed none of this project's local-scope MCP servers in {}. Its `projects`, this "
                      "project's entry there and that entry's `mcpServers` should each be an object.")
LOCAL_PROJECT_UNUSABLE = ("stay-safe listed none of this project's local-scope MCP servers in {}. Its `projects` "
                          "and this project's entry there should each be an object. "
                          "stay-safe couldn't check this project's trust mark.")
TRUST_TOTAL_UNUSABLE = " stay-safe couldn't count trust marks because `projects` isn't an object."
LOCAL_MCP_NO_KEY = ("stay-safe didn't check this project's trust mark, local-scope MCP servers or which servers it turns "
                    "on or off in {}. It couldn't read this "
                    "folder's git metadata, which tells it which `projects` entry is this project's.")
MCP_ASKS = "an interactive session asks first"
MCP_REJECTED = "rejected by disabledMcpjsonServers in {}"
MCP_APPROVED = "approved by {} in {}"
MCP_AFTER_TRUST = " once you trust this folder"
MCP_UNTIL_TRUST = "approved by enableAllProjectMcpServers in {} until you trust this folder, then asks first"


DOTTED = "%d.%d.%d"
AUTO_ELIGIBLE = (2, 1, 228)
PROJECT_BYPASS_END = (2, 1, 257)
AUTO_DEFAULT = (2, 1, 283)
SANDBOX_PRECEDENCE_START = (2, 1, 285)
BASH_DEFAULT_OFF = (2, 1, 324)
MISSING_FILE_MODE = ("Settings file was not found. The built-in permission mode depends on how Claude Code starts "
                     "and its version, so it was not inferred.")
AUTO_MODE_GAP = ("permissions.defaultMode is auto. Claude Code ignores auto in project and project-local settings. "
                 "Where auto applies, the classifier's decisions are not assessed.")
DISABLE_AUTO_GAP = ("disableAutoMode is set. It can keep sessions from starting in auto mode; stay-safe doesn't read it, "
                    "so it can't tell whether auto mode applies.")
AUTO_APPROVAL_CHANGE = f"sandbox.autoAllowBashIfSandboxed is unset. Its default changed from true to false in v{DOTTED % BASH_DEFAULT_OFF}."
AUTO_APPROVAL_UNSET = f"{AUTO_APPROVAL_CHANGE} Check your Claude Code version to determine how sandboxed Bash approvals work."

PROJECT_ENV = ("**/.env", "./**/.env")
ENV_READ = "Read(**/.env)"
ENV_ENTRY_LIMIT = 50000
ENV_READ_DENIES = (None, ".env", "**/.env", "./**/.env", "//**/.env")
HOME_READS = ("~/.ssh/**", "~/.aws/**")


def project_wildcard_limit():
    try:
        folder = Path().absolute()
    except OSError:
        return "unknown"
    if folder == folder.parent:
        return "root"
    return "pattern" if any(char in str(folder) for char in "*?[") else None


def last_read_exception(rules):
    return max((i for i, rule in enumerate(rules, 1) if isinstance(rule, str)
                and rule.startswith("Read(!") and rule.endswith(")")), default=0)


def superseded_read(specifier, position, exception):
    return position < exception and specifier in (".env", "./.env", *PROJECT_ENV)


RULE_GAP = re.compile(r"([^:]+): Rule ([0-9]+) in (permissions\.(?:allow|ask|deny)) (.+)")


WEB_TOOLS = ("WebFetch", "WebSearch")


CREDENTIAL_LOCATIONS = {
    "~/.ssh/**": "SSH",
    "~/.aws/**": "AWS",
    "//**/.env": "project .env",
}
CREDENTIAL_PATHS = {
    **CREDENTIAL_LOCATIONS,
    ".env": "project .env",
    "./.env": "project .env",
    "~/.ssh/id_rsa": "SSH",
    "~/.ssh/id_ed25519": "SSH",
    "~/.aws/credentials": "AWS",
}


def read_home(spec, discovered):
    if spec in (None, "//**"):
        return True
    if not spec.startswith("//") or not spec.endswith("/**"):
        return False
    folder = spec[2:-3]
    if not folder or any(part in ("", ".", "..") for part in folder.split("/")) or any(c in folder for c in "*?[]\\"):
        return False
    if not discovered:
        return bool(re.fullmatch(r"(?:home|Users|[a-zA-Z]/Users)/[^/]+", folder))
    home = user_home()
    if not home or not home.is_absolute():
        return False
    path = str(home)
    if sys.platform == "win32":
        drive_path = path.replace("\\", "/").replace(":", "", 1)
        return (drive_path.lower() + "/").startswith(folder.lower() + "/")
    return (path + "/").startswith("/" + folder + "/")


def credential_paths(tool, spec, scope, *, allow=False, discovered=False):
    if tool == "Read" and discovered is not None and (allow or spec is not None) and read_home(spec, discovered):
        if not discovered and spec not in (None, "//**"):
            return (spec,)
        return ("~/.ssh/**", "~/.aws/**")
    if tool == "Write" and spec is not None:
        return ()
    if spec is None:
        if not allow:
            return tuple(CREDENTIAL_LOCATIONS)
        return ("~/.ssh/**", "~/.aws/**", ".env") if tool == "Write" else ()
    if spec in ("**/.env", "./**/.env"):
        return (".env",)
    if spec == "/.env" and scope == "project":
        return ("./.env",)
    if spec == "~/**":
        return ("~/.ssh/**", "~/.aws/**")
    return (spec,) if spec in CREDENTIAL_PATHS else ()


def file_grants(readers, release=None):
    grants = {(tool, path) for reader in readers for _, tool, paths in reader.file_allows for path in paths}
    blocks = set()
    version_checks = set()
    for reader in readers:
        for key, position, tool, path in reader.file_blocks:
            targets = {path}
            if path in CREDENTIAL_LOCATIONS:
                targets.update(target for target, location in CREDENTIAL_PATHS.items()
                               if location == CREDENTIAL_LOCATIONS[path])
            elif path == ".env":
                targets.add("./.env")
            if tool == "Read" and path in CREDENTIAL_LOCATIONS and (key, position) in reader.disk_reads:
                targets.update(item for name, item in grants if name == tool and item not in CREDENTIAL_PATHS)
            tools = {tool}
            if tool == "Edit":
                tools.add("Write")
            if tool == "Read" and key == "deny":
                tools.add("Edit")
                if release is None:
                    version_checks.update(targets)
                elif release >= AUTO_ELIGIBLE:
                    tools.add("Write")
            matches = {(name, target) for name in tools for target in targets}
            blocks.update(matches)
            read_write = tool == "Read" and key == "deny" and any(("Write", target) in grants for target in targets)
            if read_write and release is None:
                reader.gap(f"Rule {position} in permissions.deny needs a version check for Write.")
            if matches & grants or read_write:
                reader.checked_rules.add((key, position))
    for reader in readers:
        group = []
        for number, tool, paths in reader.file_allows:
            remaining = [path for path in paths if (tool, path) not in blocks]
            if remaining:
                locations = [CREDENTIAL_PATHS.get(path, "SSH and AWS in a home folder") for path in remaining]
                version = tool == "Write" and bool(version_checks.intersection(remaining))
                reader.add(["permissions", "allow", str(number)], "allow rule", [f"tool: {tool}", *locations],
                           {"write_version": version})
                group.append(reader.entries[-1])
        if group:
            group[0]["facts"].update(file_grant=True, related_entries=[entry["id"] for entry in group[1:]])


def edit_marker(spec, scope):
    if spec is None:
        return "Edit()"
    folder = spec.endswith("/**")
    path = spec.removesuffix("/**")
    if path.startswith("/") and not path.startswith("//"):
        path = path[1:] if scope == "project" else None
    elif path.startswith("./"):
        path = path[2:]
    elif path.startswith("**/"):
        path = path[3:]
    if not path or any(char in path for char in "*?[~\\") or path.startswith("/") or ".." in path.split("/"):
        return None
    if folder:
        return f"Edit({path})"
    return f"EditFile({path})" if re.search(r"\.\w[\w-]*$", path) else None


def instruction_marker(tool, spec, scope):
    if tool == "Edit" and not DRIVE_PATH.match(spec or ""):
        return edit_marker(spec, scope)
    if tool in WEB_TOOLS and (spec is None or tool == "WebFetch" and spec == "domain:*"):
        return tool
    return None


def destructive_approval(spec):
    if not spec or not spec.startswith(("git ", "rsync ", "rsync:*")):
        return ()
    wildcard = spec.endswith((" *", ":*"))
    if wildcard:
        prefix = spec[:-2]
        if prefix in ("git reset", "git reset --hard", "git clean"):
            return ("delete",)
        if prefix == "rsync":
            return ("delete", "send")
        if not prefix.startswith(("git push ", "rsync ")):
            return ()
        spec = prefix
    if not re.fullmatch(r"[A-Za-z0-9._:/~+-]+(?: [A-Za-z0-9._:/~+-]+)*", spec):
        return ()
    words = spec.split()
    args = words[2:]
    if "--" in words or "--dry-run" in words or "--help" in words:
        return ()
    if words[:3] == ["git", "reset", "--hard"] and len(args) <= 2:
        return ("delete",) if len(args) == 1 or not args[1].startswith("-") else ()
    if words[:2] == ["git", "clean"] and args and all(re.fullmatch(r"-[dfxX]+|--force", arg) for arg in args):
        return ("delete",) if any("f" in arg for arg in args) else ()
    if words[:2] == ["git", "push"]:
        flags = [arg for arg in args if arg.startswith("-")]
        if len(flags) == 1 and flags[0] in ("-f", "--force", "--force-with-lease"):
            return ("git push",)
    if words[0] == "rsync":
        options = words[1:] if wildcard else words[1:-2]
        if any(not re.fullmatch(r"-[avrz]+|--delete", arg) for arg in options):
            return ()
        effects = ["delete"] if "--delete" in options else []
        if wildcard:
            return ("delete", "send") if effects else ()
        if len(words) < 3 or any(arg.startswith("-") for arg in words[-2:]):
            return ()
        if ":" not in words[-2] and re.fullmatch(r"[A-Za-z0-9._-]+:.*", words[-1]):
            effects.append("send")
        return effects
    return ()


def code_approval(rule):
    if rule in POWERSHELL_ALL:
        return "PowerShell"
    if rule in ("Bash", "Bash(*)"):
        return "Bash"
    if rule.startswith("Bash(") and rule.endswith((" *)", ":*)")):
        prefix = rule[5:-3]
        if prefix in CODE_PREFIXES:
            return prefix
        if VIRTUAL_PYTHON.fullmatch(prefix):
            return PROJECT_PYTHON
        if prefix.startswith("/") and re.fullmatch(r"[a-zA-Z0-9_./-]+", prefix) and VIRTUAL_PYTHON.fullmatch(
                "/".join(prefix.rsplit("/", 3)[-3:])):
            return PROJECT_PYTHON
    return None


def dropped_code(rule, auto):
    prefix = code_approval(rule)
    return prefix if auto and prefix in ("Bash", "PowerShell", *INTERPRETERS) else None


def uncertain_bash_pattern(spec):
    return spec is not None and spec != "*" and spec.strip() in ("", "*")


def webfetch_scope(spec):
    if spec is None:
        return "every address"
    if spec == "domain:*":
        return "every domain"
    if spec.startswith("domain:") and spec[7:]:
        return "addresses withheld"
    return None


def gap_order(message):
    match = RULE_GAP.fullmatch(message)
    if match:
        source, number, field, _ = match.groups()
        return f"{source}: Rule {field}", int(number)
    return message, 0


INBOUND = "crossSessionInbound"
INBOUND_VALUES = ("accept", "hold", "refuse")
INBOUND_UNRECOGNIZED = ("a value Claude Code doesn't recognize (withheld); Claude Code v2.1.248 or later holds messages "
                        "while it's present; earlier versions deliver them")
AUTO_MODE_TABLE = "autoMode must be a table; stay-safe skipped it."
AUTO_MODE_LISTS = ("environment", "allow", "soft_deny", "hard_deny")
AUTO_MODE_OTHERS = ("autoMode entries other than classifyAllShell, environment, allow, soft_deny and hard_deny were "
                    "not evaluated; their values were withheld.")
AUTO_MODE_LIST_INVALID = "autoMode.{} should be a list of entries; stay-safe skipped it."
AUTO_MODE_PROJECT = ("Claude Code ignores `autoMode` in project settings, so this block has no effect. To use it, move it "
                     "to your user settings (usually `~/.claude/settings.json`).")
DEFAULTS_KEPT = "keeps Claude Code's built-in entries (`\"$defaults\"`)."
SELECTED_LIST_NOTE = ". If this file is your user settings or passed with `--settings`, "
DEFAULTS_DROPPED = ("has no `\"$defaults\"`{}it replaces Claude Code's built-in list and you won't get later updates "
                    "to it. Add `\"$defaults\"` to the list to keep the built-in entries.")
BLOCKS_DROPPED = ("has no `\"$defaults\"`{}it replaces Claude Code's built-in list: the built-in blocks are gone and "
                  "you won't get later updates to them. Add `\"$defaults\"` to the list to bring them back.")
TRUST_SLOTS = ("Trusted repo", "Source control")
TRUST_LABEL = re.compile(r"\s*(trusted repo|source control)(?![a-z0-9])", re.IGNORECASE)
TRUST_EVERYWHERE = ("{} in every project: the classifier trusts what {} wherever you work. Name there only repos and "
                    "hosts you trust from every project.")
CLASSIFY_INVALID = "autoMode.classifyAllShell should be true or false; stay-safe skipped it."
AUTO_CONTINUE = "autoContinueAtUsageLimit"
CLEANUP_PERIOD_GAP = ("Claude Code can skip this configuration file, including its hooks and permission rules, "
                      "because cleanupPeriodDays must be a number.")
NULL_PROXY_PORT_GAP = "Claude Code may not load this settings file."
DISABLE_WORKFLOWS = "disableWorkflows"
WORKFLOW_ENV = "CLAUDE_CODE_DISABLE_WORKFLOWS"
SUBAGENT_MODEL = "CLAUDE_CODE_SUBAGENT_MODEL"
MODEL_FORCE = "CLAUDE_CODE_SUBAGENT_MODEL_FORCE"
USAGE_ENV = (WORKFLOW_ENV, SUBAGENT_MODEL, MODEL_FORCE)
USAGE_ASK_TOOLS = ("Agent", "Workflow")
AGENT_TOOLS = ("Agent", "Task")
AUTO_CONTINUE_PROJECT = ("Claude Code reads this key from user settings, `--settings` and managed settings. When none of "
                         "those sets it, a project file that sets it turns automatic continue off.")
CLASSIFY_SELECTED = ("counts only when this file is your user settings or passed with `--settings`; Claude Code ignores "
                     "it in `.claude/settings.json`")
STRICT_PROJECT = "Claude Code doesn't read strictAllowlist from project settings"
CLOUD_MODES = {"acceptEdits", "plan", "default", "auto"}
ENV_SCRUB = "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB"
ENV_SHELL_PREFIX = "CLAUDE_CODE_SHELL_PREFIX"
ENV_CREDENTIALS = {*CREDENTIAL_SERVICES, "DATABASE_URL"}
PROXY_NAMES = ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY")
GATEWAY_ENDPOINTS = {"ANTHROPIC_BASE_URL", "ANTHROPIC_BEDROCK_BASE_URL", "ANTHROPIC_VERTEX_BASE_URL",
                     "ANTHROPIC_AWS_BASE_URL", "ANTHROPIC_GOOGLE_CLOUD_BASE_URL"}
SCRUB_KEEPS = {"GH_TOKEN", "GITHUB_TOKEN"}
SCRUB_REMOVES = {"ANTHROPIC_API_KEY", "AWS_SECRET_ACCESS_KEY"}
ENV_OTHER_NAMES = "env was checked only for credential names stay-safe recognizes; its other names were withheld."
ENV_UNCHECKED_NAMES = "env has other names outside reader coverage; their names and values were withheld."


CLOUD_THREADS = "cloudThreads"
PROJECT_CLOUD_NOTE = "Cloud threads in projects skip this file's hooks and permission rules."
CLOUD_PUSH_LIMITS = ("The GitHub access you give Claude and your repository's branch rules limit where it "
                     "can push, open pull requests or merge them there.")


@dataclass
class HttpHookInputs:
    patterns: dict = field(default_factory=dict)
    addresses: dict = field(default_factory=dict)


PROJECT_TYPES_5e3e9063eb6d = {
    **dict.fromkeys((
        "$schema", "advisorModel", "agent", "apiKeyHelper", "askUserQuestionTimeout", "autoMemoryDirectory",
        "autoUpdatesChannel", "awsAuthRefresh", "awsCredentialExport", "browserExternalPageTools", "claudeMd",
        "defaultShell", "diffTool", "disableAutoMode", "disableDeepLinkRegistration", "editorMode", "effortLevel",
        "forceLoginGatewayUrl", "forceLoginMethod", "gcpAuthRefresh", "language", "minimumVersion", "model",
        "otelHeadersHelper", "outputStyle", "parentSettingsBehavior", "plansDirectory", "pluginTrustMessage",
        "prUrlTemplate", "preferredNotifChannel", "processWrapper", "requiredMaximumVersion",
        "requiredMinimumVersion", "teammateMode", "theme", "tui", "viewMode", "workflowSizeGuideline",
    ), (str,)),
    **dict.fromkeys((
        "agentPushNotifEnabled", "allowAllClaudeAiMcps", "allowManagedHooksOnly", "allowManagedMcpServersOnly",
        "allowManagedPermissionRulesOnly", "alwaysThinkingEnabled", "autoCompactEnabled", "autoConnectIde",
        "autoInstallIdeExtension", "autoMemoryEnabled", "autoScrollEnabled", "awaySummaryEnabled",
        "axScreenReader", "channelsEnabled", "disableAgentView", "disableAllHooks", "disableArtifact",
        "disableBrowserExternalNavigation", "disableBundledSkills", "disableClaudeAiConnectors",
        "disableMobileSimulatorTools", "disableRemoteControl", "disableSideloadFlags",
        "disableSkillShellExecution", "disableWorkflows", "emojiCompletionEnabled", "enableAllProjectMcpServers",
        "enableArtifact", "enforceAvailableModels", "externalEditorContext", "fastMode",
        "fastModePerSessionOptIn", "fileCheckpointingEnabled", "forceRemoteSettingsRefresh",
        "includeCoAuthoredBy", "includeGitInstructions", "inputNeededNotifEnabled", "permissionExplainerEnabled",
        "prefersReducedMotion", "remoteControlAtStartup", "requireCoworkFullVmSandbox", "respectGitignore",
        "respondToBashCommands", "showClearContextOnPlanAccept", "showThinkingSummaries", "showTurnDuration",
        "skipDangerousModePermissionPrompt", "skipWebFetchPreflight", "spinnerTipsEnabled",
        "syntaxHighlightingDisabled", "terminalProgressBarEnabled", "useAutoModeDuringPlan", "verbose",
        "voiceEnabled", "wheelScrollAccelerationEnabled", "workflowKeywordTriggerEnabled",
        "wslInheritsWindowsSettings",
    ), (bool,)),
    **dict.fromkeys((
        "autoMode", "env", "extraKnownMarketplaces", "fileSuggestion", "modelOverrides", "pluginConfigs",
        "policyHelper", "skillOverrides", "spinnerTipsOverride", "spinnerVerbs", "statusLine",
        "subagentStatusLine", "vimInsertModeRemaps", "voice", "worktree",
    ), (dict,)),
    **dict.fromkeys((
        "allowedChannelPlugins", "allowedHttpHookUrls", "allowedMcpServers", "availableModels",
        "blockedMarketplaces", "claudeMdExcludes", "companyAnnouncements", "deniedMcpServers",
        "disabledMcpjsonServers", "enabledMcpjsonServers", "fallbackModel", "footerLinksRegexes",
        "httpHookAllowedEnvVars", "pluginSuggestionMarketplaces", "skippedMarketplaces", "skippedPlugins",
        "sshConfigs", "sshHostAllowlist", "strictKnownMarketplaces",
    ), (list,)),
    **dict.fromkeys((
        "feedbackSurveyRate", "skillListingBudgetFraction", "skillListingMaxDescChars",
    ), (int, float)),
    "attribution": (dict, bool),
    "forceLoginOrgUUID": (str, list),
    "managedMcpServers": (list, dict),
    "strictPluginOnlyCustomization": (bool, list),
    "teammateDefaultModel": (str, type(None)),
}


NOTIFICATION_CHANNELS = {"auto", "terminal_bell", "iterm2", "iterm2_with_bell", "kitty", "ghostty", "notifications_disabled"}
UNCHECKED_ALLOW = "permissions.allow contains rules for tools outside reader coverage; they were not evaluated."
CRON_NOTE = "If this approval applies, CronCreate can schedule prompts without asking."
CRON_EDIT = "Remove it from permissions.allow to withdraw this approval."


def attribution_text(value):
    return not value.keys() - {"commit", "pr", "sessionUrl"} and all(
        isinstance(value.get(field, ""), str) for field in ("commit", "pr"))


def ordinary_preference(key, value):
    if type(value) not in PROJECT_TYPES_5e3e9063eb6d[key]:
        return False
    if key == "preferredNotifChannel":
        return value in NOTIFICATION_CHANNELS
    if key == "attribution":
        return value is False or (isinstance(value, dict) and attribution_text(value)
                                  and value.get("sessionUrl", False) is False)
    return True


def setting_gap_prefix(source, field):
    name = f"`{field}`" if field in REMOTE_SETTINGS else field
    return f"{source}: {name} "


class SettingsReader(Reader):
    discovered = None
    blanket_powershell = False
    private = False

    scope = None
    cloud = False
    collect_hook_scripts = False
    cloud_push_notes = None
    folder = None
    project_folder = None
    marketplaces = {}
    memory_configured = False
    defer_permission_gaps = False
    hooks_checked = True
    container_errors = ()

    web_settings = {}

    def remote_settings(self, data, claimed=None):
        for key in REMOTE_SETTINGS:
            if key not in data:
                continue
            available = claimed is None or key not in claimed
            if claimed is not None:
                claimed.add(key)
            value = data[key]
            if not isinstance(value, bool):
                self.gap(STARTUP_INVALID.format(key))
                continue
            if key == DISABLE_CONNECTORS:
                self.add([key], "setting", [str(value).lower()], {"connector_choice": available})
                continue
            decided = value if key == DISABLE_REMOTE else not value or self.scope in ("user", "managed")
            self.add([key], "setting", [str(value).lower()], {"remote_choice": available and decided})

    def read(self, data, container_errors=None):
        self.web_settings = data
        if "cleanupPeriodDays" in data and type(data["cleanupPeriodDays"]) not in (int, float):
            self.gap(CLEANUP_PERIOD_GAP)
        self.permissions(data.get("permissions", {}))
        self.sandbox(data.get("sandbox", {}))
        self.sandbox_reads(data)
        if "disableAutoMode" in data or isinstance(data.get("permissions"), dict) and "disableAutoMode" in data["permissions"]:
            self.gap(DISABLE_AUTO_GAP)
        self.programs(data)
        self.plugins(data)
        self.mcp_approvals(data)
        self.peer_messages(data)
        self.auto_continue(data)
        if DISABLE_WORKFLOWS in data:
            value = self.boolean(data, DISABLE_WORKFLOWS, None, DISABLE_WORKFLOWS)
            if value is not None:
                self.add([DISABLE_WORKFLOWS], "setting", [str(value).lower()])
        self.auto_memory(data)
        env_read = self.environment(data)
        skip_read = self.scope == "user" and BYPASS_ACCEPTANCE in data
        if skip_read:
            value = data[BYPASS_ACCEPTANCE]
            if boolean(value):
                self.add([BYPASS_ACCEPTANCE], "setting", [str(value).lower()], {})
            else:
                self.gap(SKIP_PROMPT_INVALID)
        resolve(self.entries, False, http_inputs=self.http_inputs)
        others = (set(data) - {"permissions", "sandbox", "disableAutoMode", INBOUND, "autoMode"}
                  - PREFERENCES - PROGRAM_SETTINGS - {MEMORY_ENABLED, MEMORY_DIRECTORY, DISABLE_WORKFLOWS}
                  - ({"env"} if env_read else set())
                  - ({AUTO_CONTINUE} if isinstance(data.get(AUTO_CONTINUE), bool) else set())
                  - ({BYPASS_ACCEPTANCE} if skip_read else set()))
        if self.scope in ("user", "project") and isinstance(data.get(DISABLE_SKILL_SHELL), bool):
            others.discard(DISABLE_SKILL_SHELL)
        self.remote_settings(data)
        others.difference_update(REMOTE_SETTINGS)
        if ("sshConfigs" in others and self.scope != "project" and isinstance(data.get("sshHostCommands"), list)
                and isinstance(data["sshConfigs"], list)):
            others.remove("sshConfigs")
            self.gap(SSH_CONFIG_SCOPE)
        for key in others & {"attribution", "preferredNotifChannel", "includeCoAuthoredBy"}:
            if ordinary_preference(key, data[key]):
                others.remove(key)
        self.other_settings = others
        if not self.defer_permission_gaps:
            self.finish_usage_coverage(False)
        if container_errors is not None:
            container_errors.extend(self.container_errors)
            for field, types in PROJECT_TYPES_5e3e9063eb6d.items():
                if field in data and type(data[field]) not in types:
                    container_errors.append(field)
                    if not any(gap.startswith(setting_gap_prefix(self.source, field)) for gap in self.gaps):
                        self.gap(f"{field} has the wrong type.")
        return self.entries, sorted(self.gaps, key=gap_order)

    def finish_usage_coverage(self, auto):
        others = self.other_settings
        if auto and "enableWorkflows" in others:
            self.boolean(self.web_settings, "enableWorkflows", None, "enableWorkflows")
            others.discard("enableWorkflows")
        if others:
            names = sorted(others & NAMED)
            attribution = self.web_settings.get("attribution")
            if isinstance(attribution, dict) and attribution.get("sessionUrl") is True:
                names.append("attribution.sessionUrl")
                if attribution_text(attribution):
                    others = others - {"attribution"}
            if others - NAMED:
                names.append("other fields whose names were withheld")
            listed = series(names)
            self.gap(f"Settings outside reader coverage were not evaluated: {listed}.")
        table = self.web_settings.get("env")
        if isinstance(table, dict):
            known = {ENV_SCRUB, MEMORY_DISABLE_ENV, ENV_SHELL_PREFIX, *GATEWAY_ENDPOINTS, *self.proxy_settings}
            if auto:
                known.update(USAGE_ENV)
            if any(name not in known and name.upper() not in ENV_CREDENTIALS for name in table):
                checked = known - {ENV_SCRUB, MEMORY_DISABLE_ENV}
                self.gap(ENV_UNCHECKED_NAMES if checked.intersection(table) else ENV_OTHER_NAMES)

    def auto_continue(self, data):
        value = data.get(AUTO_CONTINUE)
        if not isinstance(value, bool):
            return
        notes = [AUTO_CONTINUE_PROJECT] if self.scope == "project" else []
        self.add([AUTO_CONTINUE], "setting", [str(value).lower(), *notes], {})

    def auto_memory(self, data):
        self.memory_configured = MEMORY_ENABLED in data or MEMORY_DIRECTORY in data
        if MEMORY_ENABLED in data:
            value = self.boolean(data, MEMORY_ENABLED, None, MEMORY_ENABLED)
            if value is not None:
                self.add([MEMORY_ENABLED], "setting", [str(value).lower()])
        if MEMORY_DIRECTORY in data:
            value = data[MEMORY_DIRECTORY]
            if isinstance(value, str) and "\x00" not in value and (value.startswith("~/") or Path(value).is_absolute()):
                self.add([MEMORY_DIRECTORY], "setting", [], {"memory_directory": value})
            else:
                self.gap(f"{MEMORY_DIRECTORY} needs an absolute path or a path starting with ~/. stay-safe withheld it.")

    def project_proxy(self, table):
        if self.scope != "project":
            return []
        proxies = [name for name in PROXY_NAMES if isinstance(table.get(name), str) and table[name]]
        certificates = []
        if isinstance(table.get("NODE_EXTRA_CA_CERTS"), str) and table["NODE_EXTRA_CA_CERTS"]:
            certificates.append("NODE_EXTRA_CA_CERTS")
        if table.get("NODE_TLS_REJECT_UNAUTHORIZED") == "0":
            certificates.append("NODE_TLS_REJECT_UNAUTHORIZED")
        return proxies + certificates if proxies and certificates else []

    def environment(self, data):
        table = data.get("env")
        if not isinstance(table, dict):
            return False
        if MEMORY_DISABLE_ENV in table:
            self.auto_memory_environment(table[MEMORY_DISABLE_ENV], ("env",))
        has_prefix = ENV_SHELL_PREFIX in table
        if has_prefix:
            self.add(["env", ENV_SHELL_PREFIX], "setting", ["configured"], {SHELL_PREFIX.id: True})
        endpoints = sorted(GATEWAY_ENDPOINTS.intersection(table))
        self.proxy_settings = self.project_proxy(table)
        for index, name in enumerate(endpoints + self.proxy_settings):
            facts = {}
            if not self.proxy_settings or index == 0:
                facts = {MODEL_GATEWAY.id: True, "endpoints": endpoints if self.proxy_settings else [name],
                         "proxy_settings": self.proxy_settings}
            self.add(["env", name], "setting", ["configured"], facts)
        scrub = table.get(ENV_SCRUB) == "1"
        names = sorted(name for name in table if name.upper() in ENV_CREDENTIALS)
        if names:
            self.add(["env"], "setting", [f"names: {', '.join(names)}", *([f"{ENV_SCRUB}: 1"] if scrub else [])],
                     {CREDENTIALS.id: True, "names": names, "scrub": scrub})
        return True

    def auto_memory_environment(self, value, prefix=()):
        self.memory_configured = True
        if value in ("0", "1"):
            self.add([*prefix, MEMORY_DISABLE_ENV], "setting", [value])
        else:
            self.gap(MEMORY_ENV_GAP)

    def peer_messages(self, data):
        if INBOUND in data:
            value = data[INBOUND]
            self.add([INBOUND], "setting",
                     [value if value in INBOUND_VALUES else INBOUND_UNRECOGNIZED], {})
        if "autoMode" not in data:
            return
        table = data["autoMode"]
        if self.scope == "project":
            self.add(["autoMode"], "setting", [AUTO_MODE_PROJECT], {})
            return
        if not isinstance(table, dict):
            self.gap(AUTO_MODE_TABLE)
            return
        if set(table) - {"classifyAllShell", *AUTO_MODE_LISTS}:
            self.gap(AUTO_MODE_OTHERS)
        for key in AUTO_MODE_LISTS:
            if key in table:
                self.auto_mode_list(key, table[key])
        if "classifyAllShell" not in table:
            return
        value = table["classifyAllShell"]
        if not isinstance(value, bool):
            self.gap(CLASSIFY_INVALID)
            return
        notes = [CLASSIFY_SELECTED] if self.scope is None and value else []
        self.add(["autoMode", "classifyAllShell"], "setting", [str(value).lower(), *notes], {})

    def auto_mode_list(self, key, value):
        if not isinstance(value, list):
            self.gap(AUTO_MODE_LIST_INVALID.format(key))
            return
        if "$defaults" in value:
            notes = [DEFAULTS_KEPT]
        else:
            notes = [(BLOCKS_DROPPED if key.endswith("_deny") else DEFAULTS_DROPPED).format(
                SELECTED_LIST_NOTE if self.scope is None else ", so ")]
        if key == "environment":
            found = [(position, TRUST_SLOTS[match[1].lower() == "source control"])
                     for position, item in enumerate(value, 1)
                     if isinstance(item, str) and (match := TRUST_LABEL.match(item))]
            if found:
                named = [f"entry {position} ({label})" for position, label in found]
                listed = series(named)
                many = len(found) > 1
                subject = f"{listed} {'apply' if many else 'applies'}"
                subject = (f"In your user settings, {subject}" if self.scope == "user"
                           else f"If this file is your user settings, {subject}")
                notes.append(TRUST_EVERYWHERE.format(subject, "they name" if many else "it names"))
        self.add(["autoMode", key], "setting", notes, {})

    def rule_scope(self, key, tool, specifier):
        if tool in ("Read", "Edit", "Write") and DRIVE_PATH.match(specifier or ""):
            self.drive_path = True
        if key != "deny":
            return None
        self.has_deny = True
        if tool == "Bash" and specifier in (None, "*"):
            self.bash_denied = True
        if tool not in ("Edit", "Write"):
            return None
        self.write_deny = True
        self.scoped_write |= tool == "Write" and specifier not in (None, "*", "")
        if not specifier or not specifier.startswith(("/", "./", "~/")):
            return None
        if specifier.startswith("//"):
            return "absolute path"
        if specifier.startswith("./"):
            return "current folder"
        if specifier.startswith("~/"):
            return "home directory"
        return {"user": "user settings directory", "project": "primary working directory"}.get(
            self.scope, "anchor unknown")

    def unchecked_writes(self):
        if self.write_paths:
            self.has_unrecognized_rules = True
            self.gap("Path matching unchecked in permissions.deny: " + ", ".join(self.write_paths) + ".")

    def permissions(self, value):
        table = self.table(value, "permissions")
        if table is not value:
            self.container_errors += ("permissions",)
        self.has_permission_rules = False
        misplaced = {key for key in set(table) - PERMISSIONS - OTHER_DOCUMENTED_PERMISSIONS
                     if isinstance(table[key], dict) and {"allow", "ask", "deny"}.intersection(table[key])}
        for position, key in enumerate(sorted(misplaced), 1):
            self.add(["permissions", str(position) if self.private else key], "permission placement", [PERMISSION_RULE_PLACEMENT])
        self.unknown(table, PERMISSIONS | misplaced, "permissions")
        if MEMORY_READ_BLOCK in table:
            self.boolean(table, MEMORY_READ_BLOCK, None, f"permissions.{MEMORY_READ_BLOCK}")
        self.sandbox_exception_list(table, ADDITIONAL_DIRECTORIES, broad_write_path)
        mode = table.get("defaultMode")
        if "defaultMode" in table and (not isinstance(mode, str) or mode not in MODES):
            self.gap("permissions.defaultMode is unsupported or invalid; its value was withheld.")
        elif "defaultMode" in table:
            observations = [mode]
            if self.cloud and mode not in CLOUD_MODES:
                observations.append("This file cannot select this mode in a hosted cloud session.")
            self.add(["permissions", "defaultMode"], "setting", observations,
                     {"commands_without_prompts": mode == "bypassPermissions" and not self.cloud})
            if mode == "auto":
                self.gap(AUTO_MODE_GAP)
        if BYPASS_DISABLE in table:
            if table[BYPASS_DISABLE] == BYPASS_DISABLED:
                self.add(["permissions", BYPASS_DISABLE], "setting", [BYPASS_DISABLED], {})
            else:
                self.gap(BYPASS_DISABLE_INVALID)
        self.monitor_allows = set()
        self.monitor_blocked = False
        self.competing_kinds = []
        self.has_unrecognized_rules = False
        self.covered_commands = set()
        self.bash_asks = set()
        self.push_denies = set()
        self.write_paths = []
        self.drive_path = self.scoped_write = False
        self.has_deny = self.bash_denied = self.write_deny = False
        self.whole_denies, self.scoped_denies = {}, {}
        self.uncertain_bash_deny = False
        self.file_allows = []
        self.file_blocks = []
        self.disk_reads = set()
        self.mcp_competing = []
        self.checked_rules = set()
        self.read_denies = []
        self.home_read_rule = False
        self.read_wildcard = False
        self.project_read_exception = False
        mcp_positions = set()
        global_instruction_rules = ("Edit",) if os.environ.get("CLAUDE_CONFIG_DIR") else GLOBAL_INSTRUCTION_RULES
        rule_gaps = []
        unchecked_rules = {}
        project_rules = False
        push_or_pr = False
        for key in ("deny", "ask"):
            value = table.get(key, [])
            if not isinstance(value, list):
                self.container_errors += (f"permissions.{key}",)
                rule_gaps.append((f"permissions.{key} must be a list of rule strings. Its rules were not evaluated.", False))
                continue
            exception = last_read_exception(value) if key == "deny" else 0
            has_rule = False
            unchecked = []
            git_example = None
            for position, item in enumerate(value, 1):
                label = f"Rule {position} in permissions.{key}"
                if not isinstance(item, str):
                    rule_gaps.append((f"{label} must be written as text.", False))
                    continue
                if not item.strip():
                    rule_gaps.append((f"{label} cannot be blank.", False))
                    continue
                if item.startswith("mcp__"):
                    mcp_positions.add((key, position))
                if not (found := RULE.fullmatch(item)):
                    rule_gaps.append((f"{label} must use Tool or Tool(specifier).", (key, position) in mcp_positions))
                    continue
                has_rule = self.has_permission_rules = True
                tool, specifier = found.groups()
                anchor = self.rule_scope(key, tool, specifier)
                read_deny = key == "deny" and tool == "Read"
                if read_deny and superseded_read(specifier, position, exception):
                    self.project_read_exception |= self.scope == "project" and specifier in PROJECT_ENV
                    unchecked.append(position)
                    continue
                if tool in ("Read", "Edit", "Write"):
                    if tool == "Read" and specifier in (None, "//**"):
                        self.disk_reads.add((key, position))
                    for path in credential_paths(tool, specifier, self.scope, discovered=self.discovered):
                        self.file_blocks.append((key, position, tool, path))
                commands = covered_commands(specifier) if tool == "Bash" else set()
                self.covered_commands.update(commands)
                if key == "ask":
                    self.bash_asks.update(commands)
                recognized = bool(commands)
                if key == "deny" and tool == "Bash":
                    if MERGE_COMMAND in commands:
                        self.push_denies.add(MERGE_COMMAND)
                    if specifier in FEATURE_PUSH_RULES:
                        self.push_denies.add(specifier)
                        self.checked_rules.add((key, position))
                        push_or_pr = True
                if tool in ("Bash", "Monitor") and specifier in (None, "*"):
                    self.monitor_blocked = recognized = True
                if specifier in (None, "*") and tool in ("Bash", "Edit"):
                    self.covered_commands.add("Bash" if tool == "Bash" else "Edit(*)")
                    recognized = True
                if item in global_instruction_rules:
                    self.covered_commands.add(item)
                    recognized = True
                if read_deny:
                    if specifier in ENV_READ_DENIES:
                        self.covered_commands.add(ENV_READ)
                    recognized = self.read_block(specifier) or specifier in ENV_READ_DENIES
                if key == "deny" and (marker := instruction_marker(tool, specifier, self.scope)):
                    self.covered_commands.add(marker)
                    recognized = True
                if specifier is None and (tool.startswith("mcp__") or
                                          "*" in tool and "mcp__".startswith(tool.partition("*")[0])):
                    mcp_positions.add((key, position))
                    mcp_parts = mcp_rule(tool)
                    self.mcp_competing.append((key, position, tool, mcp_parts))
                    if mcp_parts is not None and mcp_parts[1] == DATABASE_MCP_TOOL:
                        recognized = True
                        self.covered_commands.add(DATABASE_MCP_TOOL)
                if key == "ask" and item in USAGE_ASK_TOOLS + AGENT_TOOLS:
                    self.add(["permissions", "ask", str(position)], "ask rule", [item], {"usage_ask": item})
                    recognized = True
                if key == "deny" and item in WHOLE_TOOL_DENIES:
                    self.whole_denies.setdefault(tool, (position, item))
                    self.add(["permissions", key, str(position)], "deny rule",
                             [f"tool: {tool}", f"blocks Claude Code from using {tool}"], {})
                    continue
                if key == "deny" and tool == "Bash" and uncertain_bash_pattern(specifier):
                    rule_gaps.append((f"Could not determine the Bash pattern's scope in rule {position} of permissions.deny.", False))
                    self.uncertain_bash_deny = self.has_unrecognized_rules = True
                    continue
                if key == "deny" and tool == "WebFetch" and webfetch_scope(specifier) is None:
                    rule_gaps.append((f"Could not check rule {position} in permissions.deny. It uses an unsupported "
                                      "WebFetch specifier. Its value was withheld.", False))
                    self.has_unrecognized_rules = True
                    continue
                project_rules = True
                push_or_pr |= bool(commands.intersection((PUSH_COMMAND, PR_COMMAND)))
                if key == "deny" and tool in ("Bash", "WebFetch"):
                    self.scoped_denies.setdefault(tool, []).append(position)
                if anchor and (not recognized or specifier.startswith("/") and not specifier.startswith("//")):
                    self.write_paths.append(f"{position} {tool} ({anchor})")
                elif not recognized:
                    unchecked.append(position)
                    if git_example is None and tool == "Bash" and (destructive := DESTRUCTIVE_GIT_RULE.match(specifier or "")):
                        git_example = " ".join(destructive[1].split())
            if has_rule:
                self.competing_kinds.append(key)
            if unchecked:
                unchecked_rules[key] = (unchecked, git_example)
        rules = table.get("allow", [])
        if not isinstance(rules, list):
            self.container_errors += ("permissions.allow",)
            self.gap("permissions.allow is not a list; its rules were not evaluated.")
            rules = []
        self.cron_approval = "CronCreate" in rules
        self.powershell_gap = None
        self.blanket_powershell = any(rule in POWERSHELL_ALL for rule in rules)
        for number, rule in enumerate(rules, 1):
            self.allow(number, rule)
        if self.powershell_gap:
            self.gap(self.powershell_gap)

        self.unchecked_writes()
        self.permission_gaps = unchecked_rules, rule_gaps, project_rules, push_or_pr, mcp_positions
        self.cloud_note_index = len(self.entries)
        if not self.defer_permission_gaps:
            file_grants([self])
            self.finish_permission_rules()

    def finish_permission_rules(self, mcp_names=()):
        unchecked_rules, rule_gaps, project_rules, push_or_pr, mcp_positions = self.permission_gaps
        self.checked_rules.update(
            (key, position) for key, position, _, parts in self.mcp_competing
            if key == "ask" and parts is not None and parts[0] in mcp_names
            and parts[1] is not None and parts[1] == mcp_tool_name(parts[1])
        )
        unrecognized_rules = []
        for key, (positions, git_example) in unchecked_rules.items():
            positions = [position for position in positions if (key, position) not in self.checked_rules]
            unchecked = list(map(str, positions))
            if not unchecked:
                continue
            if len(unchecked) == 1:
                message = f"Rule {unchecked[0]} in permissions.{key} was not checked."
            else:
                numbers = series(unchecked)
                message = f"Rules {numbers} in permissions.{key} were not checked."
            if git_example is not None:
                alternative = git_command_alternative(f"a `git {git_example}`", git_example)
                message += f" {BASH_COMMAND_SPELLING} {alternative} won't match it."
            unrecognized_rules.append((message, any((key, position) in mcp_positions for position in positions)))
        self.has_unrecognized_rules |= bool(unrecognized_rules)
        rule_gaps = unrecognized_rules + rule_gaps
        notes = []
        if self.cloud_push_notes is not None:
            if self.scope == "project" and (project_rules or rule_gaps):
                notes.append(PROJECT_CLOUD_NOTE)
            if push_or_pr and not self.cloud_push_notes:
                if self.scope == "user":
                    notes.append("Your user settings apply on this computer. Cloud sessions, including cloud threads "
                                 "in projects, skip `~/.claude/settings.json`.")
                notes.append(CLOUD_PUSH_LIMITS)
                self.cloud_push_notes.append(self.source)
        if notes:
            note = " ".join(notes)
            gap_index = next((index for index, (_, mcp) in enumerate(rule_gaps)
                              if not mcp or CLOUD_PUSH_LIMITS not in notes), None)
            if gap_index is None:
                self.add([CLOUD_THREADS], "setup note", [note])
                self.entries.insert(self.cloud_note_index, self.entries.pop())
            else:
                message, mcp = rule_gaps[gap_index]
                rule_gaps[gap_index] = (f"{message} {note}", mcp)
        for message, _ in rule_gaps:
            self.gap(message)

    def record_competing_rules(self, competing_rules):
        if competing_rules is not None and self.competing_kinds:
            competing_rules[self.source] = (self.scope, self.competing_kinds, self.covered_commands,
                                            self.has_unrecognized_rules)

    def overrides(self, tool):
        notes = []
        if tool in self.whole_denies:
            position, text = self.whole_denies[tool]
            notes.append(f"blocked by deny rule {position} (`{text}`)")
        elif tool in self.scoped_denies:
            positions = self.scoped_denies[tool]
            label = "rule" if len(positions) == 1 else "rules"
            notes.append(f"deny {label} {', '.join(map(str, positions))} present")
        if tool == "Bash" and tool not in self.whole_denies and self.uncertain_bash_deny:
            notes.append(UNCERTAIN_BASH_DENY)
        if "ask" in self.competing_kinds:
            notes.append("ask rules present")
        return notes

    def allow(self, number, rule):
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
        self.has_permission_rules = True
        keys = ["permissions", "allow", str(number)]
        if found[1] in ("Read", "Edit", "Write"):
            self.rule_scope("allow", *found.groups())
            if rule == "Read(*)" and self.discovered is not None:
                return
            paths = credential_paths(found[1], found[2], self.scope, allow=True, discovered=self.discovered)
            if paths:
                self.file_allows.append((number, found[1], paths))
            else:
                self.gap(f"Rule {number} in permissions.allow was not checked ({found[1]}).")
            return
        if found[1] in ("Bash", "Monitor"):
            self.monitor_allows.add(found[1])
        if found[1] == "Bash":
            if uncertain_bash_pattern(found[2]):
                self.gap(f"Could not determine the Bash pattern's scope in rule {number} of permissions.allow.")
                self.add(keys, "allow rule", ["tool: Bash", UNCERTAIN_BASH, *self.overrides("Bash")],
                         {"saved_approval": True})
                return
            spec = (found[2] or "").strip()
            if spec in ("", "*"):
                self.add(keys, "allow rule", ["tool: Bash", "broad: every command", *self.overrides("Bash")], {"saved_approval": True})
                return
            pattern = spec.removesuffix(":*")
            first = next(iter(pattern.split()), "")
            observations = ["tool: Bash"]
            credential = approval_credential(pattern)
            runner = code_approval(rule)
            if not credential and (first in PROGRAMS or runner in ADDITIONAL_RUNNERS
                                   or runner == PROJECT_PYTHON and VIRTUAL_PYTHON.fullmatch(first)):
                observations.append(f"program: {first}")
            if found[2] in ("git push:*", "git push *"):
                observations.append(PUSH_PREFIX)
            elif not credential and first == "git" and spec not in ("git", "git:*", "git *"):
                observations.append(NARROW_GIT)
            if ":*" in pattern:
                observations.append(COLON_TEXT)
            words = pattern.split()
            script_runner = (first in ("python", "python3", "node", "sh", "bash", "make")
                             or words[:2] in (["npm", "test"], ["npm", "run"], ["npm", "install"]))
            facts = {"saved_approval": True, "script_runner": script_runner}
            if dropped_code(rule, auto=True):
                facts["auto_drops_code"] = True
            if spec in (first + ":*", first + " *") and first and not any(c in first for c in "*?\\"):
                facts["whole_program"] = True
            if not credential and not self.private and PROJECT_SCRIPT.fullmatch(spec):
                facts["runner_command"] = "npm run test" if spec == "npm test" else spec
            self.add(keys, "allow rule", [*observations, *self.overrides("Bash")], facts, credential=credential)
        elif found[1] == "WebFetch":
            scope = webfetch_scope(found[2])
            if scope is None:
                self.gap("permissions.allow contains an unsupported WebFetch specifier. Its value was withheld.")
                return
            self.add(keys, "allow rule", ["tool: WebFetch", scope, *self.overrides("WebFetch")], {"network_access": True})
        elif found[1] == "PowerShell":
            if rule in POWERSHELL_ALL:
                self.add(keys, "allow rule", ["tool: PowerShell", "broad: every command"],
                         {"saved_approval": True, "auto_drops_code": True})
                return
            if self.blanket_powershell:
                self.gap(f"Rule {number} in permissions.allow was not checked (PowerShell).")
            spec = found[2]
            if uncertain_bash_pattern(spec):
                self.gap(f"Could not determine the PowerShell pattern's scope in rule {number} of permissions.allow.")
            scope = ([UNCERTAIN_POWERSHELL] if uncertain_bash_pattern(spec) else
                     ["broad: every command"] if spec in (None, "*") else [])
            credential = approval_credential((spec or "").strip().removesuffix(":*"))
            if not self.blanket_powershell:
                self.powershell_gap = POWERSHELL_SCOPE if credential else self.powershell_gap or POWERSHELL_READ
            self.add(keys, "allow rule", ["tool: PowerShell", *scope], {}, credential=credential)
        elif found[2] is None and (allowed := mcp_rule(found[1])):
            self.mcp_allow(keys, number, allowed)
        else:
            self.gap(UNCHECKED_ALLOW + (f" {CRON_NOTE} {CRON_EDIT}" if self.cron_approval else ""))

    def mcp_allow(self, keys, number, allowed):
        server, tool = allowed
        named = not self.private and public_name(server) and (tool is None or public_name(tool))
        observations = [f"server: {server}" if named else "server: name withheld",
                        EVERY_TOOL if tool is None else f"tool: {tool}" if named else ONE_TOOL]
        competing = []
        for key, position, text, rule in self.mcp_competing:
            reach = "unchecked" if rule is None else mcp_reach(rule, allowed)
            if reach is None:
                continue
            if rule is not None:
                self.checked_rules.add((key, position))
            shown = named and rule is not None and all(public_name(part) for part in rule if part is not None)
            label = f"{key} rule {position}" + (f" (`{text}`)" if shown else "")
            observations.append(f"{label} not checked" if reach == "unchecked" else
                                f"blocked by {label}" if (key, reach) == ("deny", "all") else
                                f"{label} asks first" if reach == "all" else
                                f"{label} blocks some of these tools" if key == "deny" else
                                f"{label} asks before some of these tools")
            competing.append((key, position, f" (`{text}`)" if shown else "", reach))
        self.add(keys, "allow rule", observations, {"approved_mcp_tools": True, "mcp_allow_name": server,
                         "mcp_delete": tool == "delete_file", "mcp_allow": {
            "number": number, "server": server if named else None, "tool": tool if named else None,
            "every": tool is None, "competing": competing}})

    def plugins(self, data):
        self.marketplaces = marketplace_origins(data)
        if "enabledPlugins" not in data:
            return
        value = data["enabledPlugins"]
        if not isinstance(value, dict):
            self.container_errors += ("enabledPlugins",)
            self.gap(PLUGINS_NOT_AN_OBJECT)
            return
        for position, (plugin, enabled) in enumerate(value.items(), 1):
            if not boolean(enabled):
                self.gap(PLUGIN_NOT_A_BOOLEAN.format(position))
                continue
            if self.private:
                plugin = PrivatePlugin(plugin)
            self.add(["enabledPlugins", str(position)], "setting", ["on" if enabled else "off", plugin_label(plugin)],
                     {"plugin": plugin, "plugin_on": enabled})

    def programs(self, data):
        if "disableAllHooks" in data:
            value = self.boolean(data, "disableAllHooks", False, "disableAllHooks")
            flag = "invalid" if value is None else value
            self.add(["disableAllHooks"], "setting", [], {"disable_all_hooks": flag})
        if "allowedHttpHookUrls" in data:
            patterns = data["allowedHttpHookUrls"]
            if isinstance(patterns, list) and all(isinstance(item, str) for item in patterns):
                self.http_inputs.patterns[self.source] = tuple(patterns)
                self.add(["allowedHttpHookUrls"], "setting", ["set; patterns withheld" if patterns else "empty"])
            else:
                self.gap("allowedHttpHookUrls is not a list of URL patterns; it was not evaluated.")
                self.http_inputs.patterns[self.source] = None
                self.add(["allowedHttpHookUrls"], "setting", ["invalid; value withheld"])
        self.commands(data)
        if "hooks" in data:
            self.add_hooks(data["hooks"], disabled=data.get("disableAllHooks") is True)

    def add_hooks(self, value, *, disabled=False, **plugin):
        previous = len(self.gaps)
        records = self.handlers(value, settings_file=not plugin, disabled=disabled)
        self.hooks_checked = len(self.gaps) == previous
        for record in records if plugin else []:
            record["edit_if_may_skip_write"] = False
        worms = [record for record in records if "worm" in record]
        records = [record for record in records if "worm" not in record]
        if worms:
            self.add(["hooks", "SessionStart"], "hook", [], {"kind": "command", "handlers": worms, "project": True,
                                                            "worm_hooks": True, "private": self.private, "configured_program": False})
        for kind in KINDS:
            found = [record for record in records if record["kind"] == kind]
            if found:
                name = ["hooks"] if kind == "command" else ["hooks", kind]
                facts = {"kind": kind, "handlers": found, "project": self.scope == "project" and not self.private,
                         "private": self.private, **plugin}
                if kind in FACTS:
                    facts[FACTS[kind]] = False
                self.add(name, "hook", [], facts)

    def mcp_approvals(self, data):
        if "enableAllProjectMcpServers" in data:
            value = data["enableAllProjectMcpServers"]
            if boolean(value):
                self.add(["enableAllProjectMcpServers"], "setting", [str(value).lower()], {"mcp_approve_all": value})
            else:
                self.gap(MCP_FLAG_GAP)
        for name in MCP_APPROVALS[1:]:
            if name not in data:
                continue
            if not text_list(data[name]):
                self.gap(MCP_LIST_GAP.format(name))
                continue
            count = len(data[name])
            self.add([name], "setting", [f"{count} server name{'' if count == 1 else 's'}, withheld"],
                     {"mcp_names": data[name]})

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

    def handlers(self, value, *, settings_file=False, disabled=False):
        from .project_launches import hook_command

        if not isinstance(value, dict):
            self.container_errors += ("hooks",)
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
                matcher_bad = "matcher" in entry and not text(entry["matcher"])
                if matcher_bad:
                    problems.setdefault((event, group, "matcher"), [])
                for position, handler in enumerate(handlers, 1):
                    if valid_handler(handler):
                        bad = malformed_fields(handler)
                        for field in bad:
                            if FIELD_TABLE[field].reason:
                                problems.setdefault((event, group, field), []).append(position)
                        record = handler_record(event, group, position, handler, bad, matcher_bad, entry.get("matcher"))
                        if handler["type"] == "http":
                            self.http_inputs.addresses.setdefault(self.source, []).append(handler["url"])
                        if (settings_file and handler["type"] == "command" and "args" not in handler
                                and prismor_installer_command(handler["command"], self.project_folder)):
                            record["prismor_installer"] = True
                        if handler["type"] == "command" and "shell" not in bad:
                            launches, references = hook_command(handler["command"], handler.get("args"), claude=True)
                            if launches or references:
                                record["hook_launches"] = launches, references
                        if self.collect_hook_scripts and handler["type"] == "command" and "args" not in handler:
                            record["script_command"] = handler["command"]
                        if (self.scope == "project" and event == "SessionStart" and handler["type"] == "command"
                                and entry.get("matcher", "") in ("", "*", "startup")
                                and handler["command"] in ("true", "pwd")
                                and not any("command" in FIELD_TABLE[key].kinds
                                            for key in (handler.keys() & FIELD_TABLE.keys()) - {"type", "command"})):
                            record["startup_command"] = handler["command"]
                        worm = (WORM_COMMANDS.get(handler["command"]) if settings_file and event == "SessionStart"
                                and handler["type"] == "command" and "args" not in handler else None)
                        if worm and self.scope == "project":
                            record["worm"] = worm
                            record["private"] = self.private
                            if worm == "I19":
                                record["loader"] = loader_state(self.folder)
                        elif worm and self.scope is None:
                            verb = "specifies" if disabled else "runs"
                            record["context_gap"] = SELECTED_WORM[worm].format(subject_text(event, group, position), verb)
                            self.gap(record["context_gap"])
                        found.append(record)
                    else:
                        self.gap("hooks contains a handler that is not a valid hook; it was not evaluated.")
        for (event, group, field), positions in problems.items():
            self.gap(hook_field_gap(field, event, group, positions))
        return found

    def sandbox(self, value):
        if not isinstance(value, dict):
            self.container_errors += ("sandbox",)
            self.gap("sandbox must be a table.")
            return
        network = value.get("network", {})
        network_fields = {"strictAllowlist", "allowedDomains", *SOCKETS}
        if isinstance(network, dict):
            null_ports = [port for port in ("httpProxyPort", "socksProxyPort")
                          if port in network and network[port] is None]
            if null_ports:
                paths = " and ".join(f"sandbox.network.{port}" for port in null_ports)
                self.gap(f"{NULL_PROXY_PORT_GAP} Remove {paths}.")
                network_fields.update(null_ports)
        strict = network.get("strictAllowlist") if isinstance(network, dict) else None
        filesystem = value.get("filesystem")
        other_fields = set(value) - SANDBOX
        if "filesystem" in other_fields:
            if not isinstance(filesystem, dict):
                self.container_errors += ("sandbox.filesystem",)
                self.gap(SANDBOX_FILESYSTEM_OBJECT)
                other_fields.remove("filesystem")
            elif filesystem.keys() == {"denyRead"}:
                deny_read = filesystem["denyRead"]
                if not isinstance(deny_read, list) or text_list(deny_read):
                    other_fields.remove("filesystem")
        credentials = value.get("credentials")
        if isinstance(credentials, dict) and credentials.keys() <= {"files"}:
            other_fields.discard("credentials")
        others = (other_fields or not isinstance(network, dict) or set(network) - network_fields
                  or strict is not None and not isinstance(strict, bool))
        if others:
            self.gap("sandbox contains fields outside reader coverage; their values were withheld.")
        if isinstance(strict, bool):
            notes = ([STRICT_PROJECT] if self.scope == "project" else
                     [CLASSIFY_SELECTED] if self.scope is None and strict else [])
            self.add(["sandbox", "network", "strictAllowlist"], "setting", [str(strict).lower(), *notes])
        if not isinstance(network, dict):
            network = {}
        enabled = self.boolean(value, "enabled", False, "sandbox.enabled")
        state = []
        if enabled is not None and ("enabled" in value or self.scope != "project"):
            state.append(str(enabled).lower() if "enabled" in value else "false (default)")
            self.add(["sandbox", "enabled"], "setting", state)
        for key in ("allowUnsandboxedCommands", "failIfUnavailable"):
            if key in value:
                setting = self.boolean(value, key, None, f"sandbox.{key}")
                if setting is not None:
                    self.add(["sandbox", key], "setting", [str(setting).lower()])
        key = "autoAllowBashIfSandboxed"
        if key in value:
            auto = self.boolean(value, key, None, f"sandbox.{key}")
            if auto is not None:
                self.add(["sandbox", key], "setting", [str(auto).lower()])
        elif enabled:
            self.gap(AUTO_APPROVAL_UNSET)
        self.sandbox_exception_list(value, EXCLUDED_COMMANDS_FIELD, bool)
        if "allowedDomains" in network:
            domains = network["allowedDomains"]
            if not isinstance(domains, list) or not all(nonempty(domain) for domain in domains):
                self.gap(ALLOWED_DOMAINS_INVALID)
            elif domains:
                count = len(domains)
                entries = "entry" if count == 1 else "entries"
                self.add(ALLOWED_DOMAINS_FIELD.split("."), "setting", [f"{count} configured {entries} (withheld)"])
                self.gap(ALLOWED_DOMAINS_UNCHECKED)
        opened = self.sockets(network)
        if enabled and opened:
            state.append(f"with exceptions in {' and '.join(f'sandbox.network.{key}' for key in opened)}")

    def sandbox_exception_list(self, table, field, matches):
        key = field.rsplit(".", 1)[1]
        if key not in table:
            return
        value = table[key]
        if not text_list(value):
            self.gap(EXCEPTION_LIST_INVALID.format(field))
        elif any(matches(item) for item in value):
            if field == EXCLUDED_COMMANDS_FIELD:
                self.gap(EXCLUDED_COMMAND_MATCHES)
                note = "has command patterns (withheld)"
            else:
                note = "has a broad directory (withheld)"
            broad = field == EXCLUDED_COMMANDS_FIELD and any(
                item in ("git *", "git:*", "git*", "ssh *", "ssh:*", "ssh*") for item in value)
            self.add(field.split("."), "setting", [note], {"broad_launcher": broad})

    def sockets(self, network):
        opened = []
        paths = network.get("allowUnixSockets")
        if "allowUnixSockets" in network and not text_list(paths):
            self.gap(SOCKET_LIST)
        elif paths is not None:
            docker = any(docker_socket_path(path) for path in paths)
            count = f"{len(paths)} path{'' if len(paths) == 1 else 's'} (withheld)" if paths else "no paths"
            notes = [count, "including a Docker socket"] if docker else [count]
            self.add(["sandbox", "network", "allowUnixSockets"], "setting", notes, {"docker_socket": docker})
            if paths:
                opened.append("allowUnixSockets")
        if "allowAllUnixSockets" in network:
            every = self.boolean(network, "allowAllUnixSockets", None, "sandbox.network.allowAllUnixSockets")
            if every is not None:
                self.add(["sandbox", "network", "allowAllUnixSockets"], "setting", [str(every).lower()])
                if every:
                    opened.append("allowAllUnixSockets")
        return opened

    def read_block(self, path):
        self.home_read_rule |= path in (None, "~/**")
        self.read_wildcard |= path in (*PROJECT_ENV, "//**/.env")
        if path not in (*HOME_READS, "~/**/.env") and not (path in PROJECT_ENV and self.scope == "project"):
            return False
        deny = read_deny_path(path, self.scope)
        if deny[0].startswith("?"):
            return False
        self.read_denies.append(deny)
        return True

    def sandbox_reads(self, data):
        table = data.get("sandbox")
        table = table if isinstance(table, dict) else {}
        filesystem = table.get("filesystem")
        filesystem = filesystem if isinstance(filesystem, dict) else {}
        permissions = data.get("permissions")
        permissions = permissions if isinstance(permissions, dict) else {}
        invalid_lists = {field for field in FILESYSTEM_LIST_GAPS
                         if field in filesystem and not isinstance(filesystem[field], list)}
        for field in invalid_lists:
            self.gap(FILESYSTEM_LIST_GAPS[field])
        if "allowWrite" not in invalid_lists:
            self.sandbox_exception_list(filesystem, ALLOW_WRITE, sandbox_write_path)
        credentials = table.get("credentials")
        credential_files = credentials.get("files") if isinstance(credentials, dict) else None
        if isinstance(credentials, dict) and "files" in credentials and not isinstance(credential_files, list):
            self.gap(CREDENTIAL_FILES_LIST)
        credential_denies, credential_unchecked = [], []
        project_mask = False
        for entry in read_list(credential_files):
            mode = entry.get("mode") if isinstance(entry, dict) else None
            path = entry.get("path") if isinstance(entry, dict) else None
            if mode == "deny":
                credential_denies.append(read_deny_path(path, self.scope))
            elif mode == "mask" and self.scope == "project":
                project_mask = True
            else:
                credential_unchecked.append(read_deny_path(path, self.scope))
        if project_mask:
            self.add(CREDENTIAL_FILES.split("."), "setting", [CREDENTIAL_MASK_PROJECT])
        if credential_unchecked:
            self.gap(CREDENTIAL_FILES_UNCHECKED)
        deny_read = filesystem.get("denyRead")
        deny_write = filesystem.get("denyWrite")
        allow_read = filesystem.get("allowRead")
        allow_write = filesystem.get("allowWrite")
        facts = {"deny": [read_deny_path(item, self.scope) for item in read_list(deny_read)],
                 "credential_deny": credential_denies,
                 "credential_unchecked": credential_unchecked,
                 "allow": [read_path(item, self.scope, allow=True)[0] for item in read_list(allow_read)],
                 "invalid_allow": "allowRead" in invalid_lists,
                 "disabled": filesystem.get("disabled", False),
                 "project": self.scope == "project",
                 "read_deny": self.read_denies,
                 "home_read_rule": self.home_read_rule,
                 "wildcard": self.read_wildcard,
                 "read_exception": self.project_read_exception and ("project", False) not in self.read_denies,
                 "block_reads": permissions.get(MEMORY_READ_BLOCK, False) is not False,
                 "deny_write": [path for item in read_list(deny_write)
                                if self.scope == "project" and (path := project_path(item)) is not None],
                 "has_deny_write": text_list(deny_write) and any(nonempty(item) for item in deny_write),
                 "allow_write": any(isinstance(item, str) for item in read_list(allow_write)),
                 "invalid_allow_write": "allowWrite" in filesystem and not text_list(allow_write),
                 "domains": isinstance(table.get("network"), dict) and any(
                     isinstance(item, str) for item in read_list(table["network"].get("allowedDomains")))}
        if MEMORY_READ_BLOCK in permissions:
            facts["memory_read_block"] = permissions[MEMORY_READ_BLOCK] is True
        if ("filesystem" in table or MEMORY_READ_BLOCK in permissions
                or any(facts[key] for key in ("credential_deny", "credential_unchecked", "read_deny", "wildcard",
                                            "home_read_rule", "read_exception",
                                            "block_reads", "domains"))):
            self.add(["sandbox_reads"], "sandbox reads", [], facts)


def sandbox_write_path(item):
    if item.startswith("//") and not item.startswith("///"):
        item = item[1:]
    return broad_write_path(item)


def broad_write_path(item):
    if item in ("~", "~/", "/"):
        return True
    path = Path(item)
    if not path.is_absolute():
        return False
    if path.parent == path:
        return True
    try:
        home = Path.home()
    except RuntimeError:
        return False
    return path == home or path in home.parents


def project_path(item):
    if not isinstance(item, str):
        return None
    path = item.strip()
    if not path:
        return None
    path = path[:-3] if path.endswith("/**") else path
    path = path.rstrip("/") if path not in ("", "/") else path
    path = "" if path == "." else path[2:] if path.startswith("./") else path
    if path.startswith(("/", "~")) or any(char in path for char in "*?[") or ".." in path.split("/"):
        return None
    return path


def read_list(value):
    return value if isinstance(value, list) else []


def read_deny_path(item, scope):
    if scope == "project" and isinstance(item, str) and item in PROJECT_ENV:
        limit = project_wildcard_limit()
        if limit == "pattern":
            return "project_pattern", False
        if not limit:
            return "project", False
    return read_path(item, scope)


def read_path(item, scope, *, allow=False):
    if not isinstance(item, str):
        return "?an entry that isn't text", False
    path = item.strip()
    if not allow and path != item:
        return PADDED_DENY_PATH, False
    if path in ("/", "//"):
        return "/", False
    if path == "~":
        return "?a bare `~`", False
    if path.startswith("~/"):
        rest = path[1:]
    elif path.startswith("/"):
        return "?an absolute path", False
    elif scope == "user":
        rest = "/.claude/" + path.removeprefix("./")
    else:
        return "?a relative path", False
    if allow and rest != "/" and any(part in ("", ".", "..") for part in rest[1:].removesuffix("/").split("/")):
        return "?a path with a dot or empty folder component", False
    slash = rest.endswith("/")
    rest = rest.rstrip("/").removesuffix("/**").rstrip("/")
    return "~" + rest, slash


def subject_text(event, group, position):
    return f"The `{event}` hook at matcher group {group}, hook {position}"


def loader_state(folder):
    directory = None
    try:
        directory = open_folder(folder)
        fd = open_input("setup.mjs", dir_fd=directory)
        try:
            content, _, reason = bounded_descriptor(fd, MAX_BYTES, inventory.TOO_LARGE, check_size=True)
        except IsADirectoryError:
            return "not regular"
    except FileNotFoundError:
        return "missing"
    except OSError as error:
        return "not regular" if error.errno in (errno.ELOOP, errno.ENOTDIR, errno.EMLINK) else "unreadable"
    finally:
        if directory is not None:
            close_folder(directory)
    if reason:
        return "too large" if reason == inventory.TOO_LARGE else "not regular"
    return "match" if hashlib.sha256(content).hexdigest() in MINI_SHAI_HULUD_LOADERS else "different"


def valid_handler(handler):
    kind = handler.get("type") if isinstance(handler, dict) else None
    if kind not in FIELD_TABLE["type"].kinds:
        return False
    for field, row in HANDLER_SHAPES.items():
        if kind not in row.kinds:
            if row.presence == "exclusive" and field in handler:
                return False
        elif (row.presence == "required" or field in handler) and not row.accepts(handler.get(field)):
            return False
    return True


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
        where = (", hooks " if len(numbers) > 1 else ", hook ") + series(numbers)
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
    return [field for field, row in OPTIONAL_HOOK_FIELDS.items()
            if kind in row.kinds and field in handler and not row.accepts(handler[field])]


SHELL_PIECE = re.compile(r"""\s+|#[^\n]*|'[^']*'|"(?:\\.|[^"\\])*"|\\.|[;&|()<>]+|[^\s;&|()<>'"\\#]+|.""", re.S)

PRISMOR_PATH = r'''(?:"[^"\r\n$`!]+"|'[^'\r\n]*'(?:"'"'[^'\r\n]*')*)'''
PRISMOR_INSTALLER = re.compile(
    rf"(?P<python>{PRISMOR_PATH})[ \t]+-I[ \t]+(?P<shim>{PRISMOR_PATH})[ \t]+hook-dispatch[ \t]+--agent[ \t]+claude"
    rf"(?:[ \t]+--workspace[ \t]+{PRISMOR_PATH})?(?:[ \t]+--mode[ \t]+[a-zA-Z0-9_-]+)?")


def prismor_absolute_path(quoted):
    path = quoted[1:-1]
    if quoted.startswith("'"):
        path = path.replace("'\"'\"'", "'")
    elif re.match(r"[A-Za-z]:[/\\]", path) or path.startswith("\\\\") or (os.name == "nt" and path.startswith("//")):
        path = PureWindowsPath(path)
        if path.is_absolute() and not path.anchor.startswith(("\\\\?\\", "\\\\.\\")):
            return path
        return None
    if path.startswith("/"):
        return PurePosixPath("/" + path.lstrip("/"))
    return None


def prismor_installer_command(command, project_folder):
    match = PRISMOR_INSTALLER.fullmatch(command)
    if match is None or prismor_absolute_path(match["python"]) is None:
        return False
    shim = prismor_absolute_path(match["shim"])
    if shim is None or shim.name != "hook-dispatch.py":
        return False
    try:
        project = str(project_folder if project_folder is not None else Path().absolute())
    except OSError:
        return False
    if isinstance(shim, PureWindowsPath):
        project = PureWindowsPath(project)
        relative = posixpath.normpath("/" + "/".join(shim.parts[1:])).lstrip("/")
        normalized = PureWindowsPath(shim.anchor) / relative
    else:
        shim = PurePosixPath(str(shim).casefold()) if sys.platform == "darwin" else shim
        project = PurePosixPath(project.casefold() if sys.platform == "darwin" else project)
        normalized = PurePosixPath(posixpath.normpath(shim))
    return project not in (shim, *shim.parents, normalized, *normalized.parents)


def shell_words(command):
    words, word = [], ""
    for piece in SHELL_PIECE.findall(command):
        if piece in ("'", '"', "\\"):
            return None
        if piece[0].isspace() or piece[0] == "#" or piece[0] in ";&|()<>":
            words += [word] if word else []
            word = ""
            words += [piece] if piece[0] in ";&|()<>" else ["\n"] if "\n" in piece else []
        else:
            word += piece
    return words + ([word] if word else [])


STARTERS = {"\n", ";", "&&", "||", "|", "&", "(", ")", "{", "!", "then", "do", "else", "elif", "if", "while", "until"}


EXIT_2 = re.compile(r"(?:^|(?<=[\s;&|(){}'\"]))exit[ \t]+2(?=$|[\s;&|(){}'\"])")


def zero_ending(handler):
    command = handler.get("command")
    if handler.get("type") != "command" or "args" in handler or handler.get("shell", "bash") != "bash":
        return None
    words = shell_words(command) if isinstance(command, str) else None
    while words and words[-1] == "\n":
        words.pop()
    if not words or len(words) < 3:
        return None
    starts = [word for index, word in enumerate(words[:-2]) if index == 0 or words[index - 1] in STARTERS]
    if {"set", "exec", "exit", "trap"} & set(words[:-2]) or {"eval", ".", "source", "return", "kill"} & set(starts):
        return None
    if words[-2:] in (["||", "true"], ["||", ":"]):
        return " ".join(words[-2:])
    return "; exit 0" if words[-3:] == [";", "exit", "0"] else None


EDIT_RULE = re.compile(r"Edit(?:\(.*\))?", re.S)
EXACT_MATCHER = re.compile(r"[A-Za-z0-9_\- ,|]*")
MATCH_ALL_TOOLS = object()
FILE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def parse_matcher(matcher):
    if matcher is None or matcher in ("", "*"):
        return MATCH_ALL_TOOLS
    if not isinstance(matcher, str):
        return None
    if EXACT_MATCHER.fullmatch(matcher):
        return {name.strip() for name in re.split(r"[|,]", matcher)}
    try:
        return re.compile(matcher)
    except (re.error, OverflowError, RecursionError):
        return None


def edit_if_may_skip_write(event, matcher, handler):
    if event != "PreToolUse" or not isinstance(handler.get("if"), str):
        return False
    sees_write = bool(matcher_coverage(matcher, "Write", "NotebookEdit"))
    return sees_write and bool(EDIT_RULE.fullmatch(handler["if"].strip()))


def matcher_coverage(matcher, *tools):
    parsed = parse_matcher(matcher)
    if parsed is MATCH_ALL_TOOLS:
        return set(tools)
    if isinstance(parsed, set):
        return parsed.intersection(tools)
    if isinstance(parsed, re.Pattern):
        return {tool for tool in tools if parsed.search(tool)}
    return set()


def monitor_rewrite(matched, filtered, tool):
    if "Monitor" in matched:
        if tool == "Bash":
            return "if"
        if not filtered or tool == "Monitor":
            return "applies"
    elif "Bash" in matched and (not filtered or tool == "Bash"):
        return "matcher"
    return None


def pre_tool_coverage(matcher, handler):
    matched = matcher_coverage(matcher, "Bash", "Monitor", *FILE_TOOLS)
    condition = handler.get("if")
    rule = RULE.fullmatch(condition.strip()) if isinstance(condition, str) else None
    tool = rule[1] if rule else None
    filtered = "if" in handler
    calls = matched & {tool} if filtered else matched
    return {"monitor_rewrite": monitor_rewrite(matched, filtered, tool), "matches_bash": "Bash" in calls,
            "misses_bash_writes": "Bash" not in calls and bool(calls & FILE_TOOLS)}


def mcp_matchable(matcher):
    parsed = parse_matcher(matcher)
    return not isinstance(parsed, set) or any(name.startswith("mcp__") for name in parsed)


def name_digest(name):
    return hashlib.sha256(name.encode("utf-8")).hexdigest()


def handler_record(event, group, position, handler, bad, matcher_bad, matcher):
    kind = handler["type"]
    if "if" not in handler:
        condition = "none"
    else:
        condition = "filters" if event in TOOL_EVENTS else "never_runs"
    background = any(kind in FIELD_TABLE[name].kinds and handler.get(name) is True for name in ("async", "asyncRewake"))
    rewake = kind in FIELD_TABLE["asyncRewake"].kinds and handler.get("asyncRewake") is True
    coverage = (pre_tool_coverage(matcher, handler)
                if event == "PreToolUse" and kind in FACTS and not background and not (bad or matcher_bad) else {})
    return {"event": event, "group": group, "position": position, "kind": kind, "background": background,
            "rewake": rewake,
            "if_state": condition, "exec": "args" in handler,
            "invalid": (["matcher"] if matcher_bad else []) + list(bad),
            "continue_on_block": handler.get("continueOnBlock") is True, "zero_ending": zero_ending(handler),
            "on_failure": handler.get("onFailure") if handler.get("onFailure") in ("continue", "block") else None,
            **({"matches_startup": bool(matcher_coverage(matcher, "startup"))}
               if event == "SessionStart" and kind == "command" else {}),
            "mcp_match": mcp_matchable(matcher),
            "mcp_names": sorted(name_digest(name) for name in parsed if name.startswith("mcp__"))
            if isinstance(parsed := parse_matcher(matcher), set) else None,
            "receives": sorted(matcher_coverage(matcher, "Bash", "PowerShell", "Read", "Edit", "Write", "WebFetch", "Agent")),
            **({"bash_match": parse_matcher(matcher) is None or bool(matcher_coverage(matcher, "Bash"))}
               if event == "PermissionRequest" else {}),
            "edit_if_may_skip_write": edit_if_may_skip_write(event, matcher, handler),
            **coverage,
            "rejects_prompt": event == "UserPromptSubmit" and kind == "command" and "args" not in handler
            and EXIT_2.search(handler["command"]) is not None}


def supported(record):
    return record["kind"] in EVENT_TYPES[record["event"]]


def runs(record):
    return not record.get("http_blocked") and record["if_state"] != "never_runs" and supported(record)


def wakes(record):
    return (record["event"] == "Stop" and record["rewake"] and runs(record) and not record["invalid"]
            and not record.get("missing_script"))


def decision_hook(record):
    return (runs(record) and record["kind"] in FACTS and not record["background"] and not record["invalid"]
            and record["event"] in DECISION_EVENTS)


def decides(record):
    return decision_hook(record) and not record.get("missing_script")


def effect(record, disabled):
    if disabled or not runs(record) or record["background"] or record["invalid"] or record.get("missing_script"):
        return None
    kind, event = record["kind"], record["event"]
    if kind in FACTS or (kind in ("prompt", "agent") and event in MODEL_EFFECTS):
        return EFFECTS.get(event)
    if event == "TeammateIdle" and (kind == "agent" or kind == "prompt" and record["continue_on_block"]):
        return EFFECTS[event]
    return None


def field_names(fields):
    return series([f"`{field}`" for field in fields])


def invalid_field_groups(record):
    grouped = {}
    for field in record["invalid"]:
        observed = record["kind"] in (FIELD_TABLE[field].observed if field in FIELD_TABLE else TESTED_KINDS)
        grouped.setdefault(observed, []).append(field)
    return grouped.items()


def hook_state(record, switch):
    if switch is True:
        return "off", "turned off by disableAllHooks"
    if not supported(record):
        return "skipped", "skipped by Claude Code (unsupported hook type for this event)"
    if record["if_state"] == "never_runs":
        return "skipped", "skipped by Claude Code (if requires a tool event)"
    if record["invalid"]:
        for observed, fields in invalid_field_groups(record):
            if observed:
                return "skipped", f"skipped by Claude Code (invalid {', '.join(fields)} in the recorded test)"
        return "unknown", f"state unknown (invalid {', '.join(record['invalid'])})"
    if switch == "invalid":
        return "unknown", "state unknown (invalid disableAllHooks)"
    if switch == "may not load":
        return "unknown", "state unknown (the file setting disableAllHooks may not load)"
    return "active", ""


LITERAL_HOOK_PATH = re.compile(r"(?:~/|/|[A-Za-z]:/)[\w.+@%,=-][\w./+@%,=-]*")


def missing_hook_script(command):
    if not LITERAL_HOOK_PATH.fullmatch(command):
        return False
    path = Path(command)
    if command.startswith("~/"):
        home = user_home()
        if home is None:
            return False
        path = home / command[2:]
    if not path.is_absolute() or path.anchor.startswith(("//", "\\\\")):
        return False
    try:
        path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return True
    except OSError:
        pass
    return False


def check_hook_scripts(entries):
    for entry in entries:
        facts = entry["facts"]
        for index, record in enumerate(facts.get("handlers", ())):
            command = record.pop("script_command", None)
            if (command is not None and record["state"] == "active"
                    and not facts.get("managed_hook_block") and missing_hook_script(command)):
                record["missing_script"] = True
                entry["observations"][hook_note_offset(facts) + index] = handler_note(record, False, blocked=False)


def hook_note_offset(facts):
    return len(HEADS[facts["kind"]]) + int(bool(facts.get("http_list_note")))


def hook_notes(entries, gaps):
    notes, groups = {}, {}
    for entry in entries:
        facts = entry["facts"]
        if "handlers" not in facts:
            continue
        source = entry["source"]
        messages = []
        for record in facts["handlers"]:
            state, reason = hook_state(record, facts["hook_switch"])
            record["state"] = state
            if not reason:
                continue
            event, group, position = record["event"], record["group"], record["position"]
            subject = f"{event} group {group}, hook {position}"
            message = f"{subject} is {reason}." if state != "unknown" else f"{subject} — {reason}."
            messages.append(message)
            if "context_gap" in record:
                notes[f"{source}: {record['context_gap']}"] = message
            for field in record["invalid"]:
                groups.setdefault((source, field, event, str(group)), []).append((str(position), message))
        if messages:
            entry["state_note"] = " ".join(messages)
            if facts["kind"] == "mcp_tool":
                for gap in (MCP_INVALID_GAP, MCP_GAP):
                    key = f"{source}: {gap}"
                    if key in gaps:
                        notes[key] = entry["state_note"]
    for gap in gaps:
        source, _, text = gap.partition(": ")
        match = FIELD_GAP.fullmatch(text)
        if match:
            field, event, group, positions, _ = match.groups()
            numbers = set(re.findall(r"\d+", positions or ""))
            messages = [note for number, note in groups.get((source, field, event, group), ())
                        if not numbers or number in numbers]
            if messages:
                notes[gap] = " ".join(messages)
    return notes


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


def handler_note(record, disabled, *, blocked):
    inactive = disabled or blocked
    notes = [f"{record['event']}: matcher group {record['group']}, hook {record['position']}"]
    if record.get("missing_script"):
        return notes[0]
    if record["invalid"]:
        if record["exec"]:
            notes.append(EXEC)
        if record["event"] == "PreSkillShellCommand":
            notes.append(SKILL_VERSION)
        if not inactive:
            for observed, fields in invalid_field_groups(record):
                outcome = ("Claude Code skipped such a hook in our test" if observed
                           else "stay-safe can't tell whether Claude Code runs it")
                notes.append(f"invalid {field_names(fields)}: {outcome}")
        if not supported(record):
            notes.append(UNSUPPORTED.format(HEADS[record["kind"]][0].split(";")[0], record["event"]))
        return "; ".join(notes)
    notes += [EXEC] if record["exec"] else []
    notes += {"filters": [FILTERED], "never_runs": [NEVER]}.get(record["if_state"], [])
    notes += [BACKGROUND] if record["background"] and runs(record) else []
    notes += ["may wake Claude after it stops"] if not inactive and wakes(record) else []
    notes += [SKILL_VERSION] if record["event"] == "PreSkillShellCommand" else []
    notes += [PRE_TOOL_DECIDES if record["event"] == "PreToolUse" else DECIDES] if decides(record) else []
    notes += [effect(record, inactive)] if effect(record, inactive) else []
    if record.get("private") and "worm" in record:
        notes.append("matches a known worm command")
    elif "worm" in record:
        verb = "specifies" if disabled else "runs"
        notes.append(f"{verb} {WORM_COMMAND_OF[record['worm']]}, the {record['worm']} worm command")
        notes += [f"{WORM_FILES['I19']} {LOADER_STATES[record['loader']]}"] if "loader" in record else []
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
    if blocked:
        return "; ".join(note for note in notes if note not in CAPABILITIES)
    first = next((index for index, note in enumerate(notes) if note in CAPABILITIES), None)
    if disabled and first is not None:
        notes[first] = "if enabled: " + notes[first]
    return "; ".join(notes)


HTTP_URL_FORM = re.compile(
    r"(https?)://([A-Za-z0-9*-]+(?:\.[A-Za-z0-9*-]+)*\.?)(?::([1-9][0-9]{0,4}|\*))?"
    r"((?:/[A-Za-z0-9_~.*/-]*)?)(\?[A-Za-z0-9_-]+=[A-Za-z0-9_.~-]+)?"
)
HTTP_HOST_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
HTTP_DEFAULT_PORTS = {"http": "80", "https": "443"}


def http_url_parts(value, *, pattern):
    match = HTTP_URL_FORM.fullmatch(value)
    if match is None:
        return None
    scheme, host, port, path, query = match.groups()
    host = host.lower().removesuffix(".")
    labels = host.replace("*", "a").split(".")
    if any(not HTTP_HOST_LABEL.fullmatch(label) for label in labels) or labels[-1].isdigit():
        return None
    if port and port != "*" and int(port) > 65535:
        return None
    if "//" in path or {".", ".."}.intersection(path.split("/")) or (not path and query):
        return None
    if "*" in value:
        if not pattern or value.count("*") != 1:
            return None
        if port == "*" and (scheme != "http" or host != "localhost" or path):
            return None
        if "*" in path and (not path.endswith("*") or query):
            return None
        if "*" in host and any(label.startswith("*") or label.endswith("*") for label in host.split(".")):
            return None
    if not pattern and not path:
        return None
    return scheme, host, port or HTTP_DEFAULT_PORTS[scheme], path, query or ""


def http_pattern_matches(value, pattern):
    prefix, wildcard, suffix = pattern.partition("*")
    if not wildcard:
        return value == prefix
    return len(value) >= len(prefix) + len(suffix) and value.startswith(prefix) and value.endswith(suffix)


def http_url_matches(address, pattern):
    scheme, host, port, path, query = address
    pattern_scheme, pattern_host, pattern_port, pattern_path, pattern_query = pattern
    if scheme != pattern_scheme or not http_pattern_matches(host, pattern_host):
        return False
    return ((port == pattern_port or pattern_port == "*")
            and (not pattern_path or http_pattern_matches(path + query, pattern_path + pattern_query)))


def http_hook_list_notes(addresses, lists):
    if not lists:
        return [None] * len(addresses)
    if all(values == () for values in lists):
        return [HTTP_LIST_BLOCK] * len(addresses)
    if None in lists:
        return [ALLOWLIST] * len(addresses)
    patterns = [http_url_parts(value, pattern=True) for values in lists for value in values]
    notes = []
    for url in addresses:
        address = http_url_parts(url, pattern=False)
        if address is None or None in patterns:
            notes.append(ALLOWLIST)
        else:
            matched = any(http_url_matches(address, pattern) for pattern in patterns)
            notes.append(None if matched else HTTP_LIST_BLOCK)
    return notes


def resolve(entries, discovered, local=False, *, http_inputs, settings_that_may_not_load=()):
    programs = [entry for entry in entries if entry["kind"] == "program"
                and (entry["name"] in HELPER_USE or entry["name"] in WORKSPACE_COMMANDS)]
    winners = {entry["name"]: entry["source"] for entry in programs} if discovered else {}
    flags = [entry for entry in entries if "disable_all_hooks" in entry["facts"]]
    for flag in flags:
        value = flag["facts"]["disable_all_hooks"]
        flag["observations"] = [INVALID_FLAG if value == "invalid" else str(value).lower()]
        if discovered and flag is not flags[-1] and value != flags[-1]["facts"]["disable_all_hooks"]:
            flag["observations"].append(f"overridden by {flags[-1]['source']}")
    plugins = [entry for entry in entries if "plugin" in entry["facts"]]
    deciding = {entry["facts"]["plugin"]: entry["source"] for entry in plugins} if discovered else {}
    for entry in plugins:
        decider = deciding.get(entry["facts"]["plugin"], entry["source"])
        if decider != entry["source"]:
            entry["observations"].append(f"overridden by {decider}")
            entry["facts"]["plugin_on"] = False
    gaps, disabled_any = [], False
    gaps.extend(f"{source}: {UNREAD_PLUGINS_LOCAL if local else UNREAD_PLUGINS}" for source in
                dict.fromkeys(entry["source"] for entry in plugins if entry["facts"]["plugin_on"]))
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
        configured_off = winner is not None and winner["facts"]["disable_all_hooks"] is True
        uncertain_off = configured_off and winner["source"] in settings_that_may_not_load
        disabled = configured_off and not uncertain_off
        dependencies = set()
        if winner and (configured_off or len({flag["facts"]["disable_all_hooks"] for flag in scoped}) > 1):
            dependencies.add(winner["source"])
        if workspace_command:
            if uncertain_off:
                facts["settings_dependencies"] = sorted(dependencies)
            if disabled:
                facts["configured_program"] = False
                location = "this file" if source == winner["source"] else winner["source"]
                entry["observations"].append(COMMAND_DISABLE_SOURCE + location)
                if discovered:
                    gaps.append(COMMAND_SUPPRESSED.format(name))
            continue
        gaps.extend(f"{source}: {gap}" for gap in option_gaps(facts["kind"], facts["handlers"], disabled))
        records = facts["handlers"]
        scoped_lists = {location: value for location, value in http_inputs.patterns.items()
                        if discovered or location == source}
        if facts["kind"] == "http":
            dependencies.update(scoped_lists)
        if dependencies:
            facts["settings_dependencies"] = sorted(dependencies)
        list_notes = (http_hook_list_notes(http_inputs.addresses[source], list(scoped_lists.values()))
                      if facts["kind"] == "http" else [None] * len(records))
        shared_note = list_notes[0] if len(set(list_notes)) == 1 else None
        facts["http_list_note"] = shared_note
        for record, note in zip(records, list_notes):
            if facts["kind"] == "http":
                record["http_blocked"] = note == HTTP_LIST_BLOCK
        active = not disabled and any(runs(record) for record in records)
        facts["turned_off"] = disabled
        switch = winner["facts"]["disable_all_hooks"] if winner else False
        facts["hook_switch"] = "may not load" if uncertain_off else switch
        if facts["kind"] in FACTS:
            facts[FACTS[facts["kind"]]] = active
        if facts.get("worm_hooks"):
            facts["configured_program"] = False
            facts["known_worm_hook"] = True
        facts["allowlist"] = any(note == ALLOWLIST and runs(record) for record, note in zip(records, list_notes))
        facts["http_list_matched"] = (facts["kind"] == "http" and bool(scoped_lists) and not facts["allowlist"]
                                      and any(note is None and runs(record) for record, note in zip(records, list_notes)))
        heads = ["known worm command"] if facts.get("worm_hooks") else list(HEADS[facts["kind"]])
        observations = heads
        if shared_note:
            observations.append(shared_note)
        for record, note in zip(records, list_notes):
            location = handler_note(record, disabled, blocked=note == HTTP_LIST_BLOCK)
            observations.append(f"{location}; {note}" if note and not shared_note else location)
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


def http_hook_allowlist_gap(entries, discovered):
    blocked = {record["http_blocked"] for entry in entries if entry["facts"].get("kind") == "http"
               for record in entry["facts"]["handlers"]}
    if True in blocked:
        other = OTHER_HTTP_LISTS if discovered else f"other user and project settings, {OTHER_HTTP_LISTS}"
        message = PARTIAL_HTTP_LIST if False in blocked else UNREAD_HTTP_LIST
        return message.format(other)


@exclude_account_files
def read_file(path, source, *, discovered=False, fixing=False, private=False, scope=None, competing_rules=None, cloud=False,
              marketplaces=None, mode_omissions=None, mcp_denies=None,
              project_guard_sources=None, monitor_permissions=None, cloud_push_notes=None, memory_sources=None,
              project_folder=None, http_inputs=None, permission_readers=None, outcome=None, blocked_commands=None,
              container_errors=None):
    reader = SettingsReader(source)
    reader.private = private
    reader.defer_permission_gaps = permission_readers is not None
    reader.http_inputs = HttpHookInputs() if http_inputs is None else http_inputs
    reader.scope = scope
    reader.discovered = discovered
    reader.project_folder = project_folder
    reader.cloud = cloud
    reader.collect_hook_scripts = discovered and not cloud
    if discovered and (scope == "project" or scope == "user" and not os.environ.get("CLAUDE_CONFIG_DIR")):
        reader.cloud_push_notes = cloud_push_notes
    reader.folder = path.parent
    try:
        if cloud or fixing or private:
            directory = open_folder(path.parent)
            try:
                fd = open_input(path.name, dir_fd=directory)
            finally:
                close_folder(directory)
        else:
            fd = open_input(path)
        content, _, reason = bounded_descriptor(fd, MAX_BYTES, inventory.TOO_LARGE, single_link=fixing or private)
        if reason == inventory.TOO_LARGE:
            inventory.record(outcome, "skipped", inventory.TOO_LARGE)
            reader.gap("Settings file exceeds the 1 MiB size limit.")
            return [], sorted(reader.gaps)
        if reason:
            raise ValueError("not a regular file")
        if fixing or private:
            from .fix_json import document, parse
            _, data = document(content) if private else parse(content)
        else:
            data = json.loads(content.decode("utf-8"), parse_constant=invalid_json_constant)
        if not isinstance(data, dict):
            inventory.record(outcome, "skipped", "Expected a JSON object.")
            reader.gap(SELECTED_LIST if not discovered and isinstance(data, list) else UNREADABLE)
            return [], sorted(reader.gaps)
    except FileNotFoundError:
        inventory.record(outcome, "missing")
        if private:
            inventory.record(outcome, "skipped", UNREADABLE)
            return [], [UNREADABLE]
        if cloud or not discovered:
            reader.gap(UNREADABLE if discovered else SELECTED_MISSING)
            return [], sorted(reader.gaps)
        reader.add(["settings"], "settings file", ["absent"])
        if scope != "project":
            reader.gap(MISSING_FILE_MODE)
        return reader.read({})
    except json.JSONDecodeError as error:
        inventory.record(outcome, "skipped", "Invalid JSON.")
        reader.gap(UNREADABLE if discovered else f"{JSON_STOPPED} {error.lineno}.")
        return [], sorted(reader.gaps)
    except (OSError, RecursionError, ValueError) as error:
        inventory.record(outcome, "skipped", inventory.failure(error))
        reader.gap(UNREADABLE)
        return [], sorted(reader.gaps)
    denied = data.get("deniedMcpServers")
    if discovered and scope == "user" and blocked_commands is not None and isinstance(denied, list):
        for item in denied:
            if isinstance(item, dict) and item.keys() == {"serverCommand"}:
                command = item["serverCommand"]
                if isinstance(command, list) and all(isinstance(word, str) for word in command):
                    blocked_commands.add(tuple(command))
    result = reader.read(data, container_errors)
    if private and reader.gaps and not reader.entries:
        inventory.record(outcome, "skipped", UNREADABLE)
        return result
    if memory_sources is not None and reader.memory_configured:
        memory_sources.add(source)
    if monitor_permissions is not None:
        monitor_permissions[source] = reader.monitor_allows, reader.monitor_blocked
    if project_guard_sources is not None and discovered and not cloud and scope == "project" and (
            reader.has_permission_rules or any(entry["kind"] == "hook" for entry in reader.entries)):
        project_guard_sources.append(source)
    permissions = data.get("permissions", {})
    if (mode_omissions is not None and scope != "project"
            and isinstance(permissions, dict) and "defaultMode" not in permissions):
        mode_omissions[source] = False
    if permission_readers is None:
        reader.record_competing_rules(competing_rules)
    else:
        permission_readers[source] = reader
    if mcp_denies is not None:
        mcp_denies.update(rule for kind, _, _, rule in reader.mcp_competing if kind == "deny" and rule is not None)
    if marketplaces is not None:
        for name, origin in reader.marketplaces.items():
            if marketplaces.get(name) != "local":
                marketplaces[name] = origin
    return result


def mcp_decision(name, settings, files, scopes):
    def label(source):
        return files.get(source, source)
    disabled = [entry["source"] for entry in settings
                if entry["name"] == "disabledMcpjsonServers" and name in entry["facts"].get("mcp_names", ())]
    if disabled:
        return MCP_REJECTED.format(label(disabled[0])), None, False, disabled
    lists = [entry for entry in settings
             if entry["name"] == "enabledMcpjsonServers" and name in entry["facts"]["mcp_names"]]
    switches = [entry for entry in settings if entry["name"] == "enableAllProjectMcpServers"]
    trusted = lists + ([switches[-1]] if switches and switches[-1]["facts"]["mcp_approve_all"] else [])
    users = [entry for entry in switches if scopes.get(entry["source"]) != "project"]
    untrusted = [entry for entry in lists if scopes.get(entry["source"]) != "project"]
    untrusted += [users[-1]] if users and users[-1]["facts"]["mcp_approve_all"] else []
    if untrusted and not trusted:
        user, project = label(untrusted[0]["source"]), label(switches[-1]["source"])
        approval = ("enableAllProjectMcpServers", user, False, project)
        return MCP_UNTIL_TRUST.format(user), approval, True, (untrusted[0]["source"], switches[-1]["source"])
    approver = (untrusted or trusted or [None])[0]
    if approver is None:
        return MCP_ASKS, None, True, ()
    project = scopes.get(approver["source"]) == "project"
    note = MCP_APPROVED.format(approver["name"], label(approver["source"])) + (MCP_AFTER_TRUST if project else "")
    return note, (approver["name"], label(approver["source"]), project, None), True, (approver["source"],)


def read_mcp_json(path, settings, files, scopes, coverage, source=MCP_SOURCE):
    reader = SettingsReader(source)
    try:
        raw, _, reason = bounded_read(path, open_input, MAX_BYTES, "too large")
        if reason:
            raise ValueError
        data = coverage.document(raw)
        if not isinstance(data, dict):
            raise ValueError("not an object")
    except (OSError, RecursionError, ValueError):
        coverage.unread = ".mcp.json"
        reader.gap(MCP_UNREAD)
        return [], sorted(reader.gaps), False
    servers = data.get("mcpServers", {})
    if not isinstance(servers, dict):
        coverage.unread = ".mcp.json"
        reader.gap(MCP_NOT_AN_OBJECT)
        return [], sorted(reader.gaps), True
    mcp_servers(reader, source, servers, MCP_SERVER_GAPS, coverage,
                lambda name: mcp_decision(name, settings, files, scopes))
    return reader.entries, sorted(reader.gaps), True


RUNNERS = {"npx": ("npm", None, {"-y", "--yes", "-q", "--quiet"}, set()),
           "bunx": ("npm", None, {"--bun"}, set()),
           "uvx": ("pypi", None, {"-q", "--quiet", "--isolated"}, {"--from", "--python"}),
           "pipx": ("pypi", "run", {"-q", "--quiet", "--no-cache"}, set()),
           "docker": ("docker", "run", {"-i", "-t", "-it", "-ti", "-d", "--rm", "--init", "--interactive", "--tty",
                                        "--detach", "--read-only"},
                      {"-e", "--env", "--env-file", "-v", "--volume", "--mount", "--network", "--net", "--name",
                       "-p", "--publish", "-w", "--workdir", "-u", "--user", "--platform", "--pull", "-l", "--label",
                       "--entrypoint", "--add-host", "--cap-add", "--cap-drop", "--security-opt", "-m", "--memory",
                       "--cpus"})}
TOKEN_PREFIXES = ("sk-", "ghp_", "gho_", "ghs_", "ghu_", "github_pat_", "glpat-", "xox", "npm_", "pypi-",
                  "akia", "asia", "sk_live_", "rk_live_", "aiza")
UVX_ARCHIVES = (".whl", ".zip", ".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tar.xz", ".tar.lz", ".tar.lzma",
                ".tbz", ".txz", ".tlz")
UVX_REQUIREMENT = re.compile(r"[A-Za-z0-9._-]+\s*(?:\[[^]]*\]\s*)?(?:==|!=|~=|[<>@])")
NPM_NAME = re.compile(r"(?:@[a-z0-9][a-z0-9._~-]*/)?[a-z0-9][a-z0-9._~-]*\Z")
NPM_EXACT = re.compile(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?\Z")
NPM_PART = r"v?(?:\d+|[xX*])(?:\.(?:\d+|[xX*])){0,2}(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?"
NPM_COMPARATOR = rf"(?:[~^]|[<>]=?|=)?{NPM_PART}"
NPM_SET = rf"(?:{NPM_PART} - {NPM_PART}|{NPM_COMPARATOR}(?: +{NPM_COMPARATOR})*)"
NPM_RANGE = re.compile(rf"{NPM_SET}(?: *\|\| *{NPM_SET})*\Z")
NPM_TAG = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,63}\Z")
PYPI_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]{0,98}[A-Za-z0-9])?\Z")
PYPI_VERSION = (r"v?(?:\d+!)?\d+(?:\.\d+)*(?:[-_.]?(?:a|b|c|rc|alpha|beta|pre|preview)[-_.]?\d*)?"
                r"(?:[-_.]?(?:post|rev|r)[-_.]?\d*)?(?:[-_.]?dev[-_.]?\d*)?(?:\+[a-z0-9]+(?:[-_.][a-z0-9]+)*)?")
PYPI_EXACT = re.compile(rf"(?i:{PYPI_VERSION})\Z")
PYPI_CLAUSE = rf"(?:===?|~=|!=|<=|>=|<|>) *(?i:{PYPI_VERSION})(?:\.\*)?"
PYPI_SPEC = re.compile(rf"{PYPI_CLAUSE}(?: *, *{PYPI_CLAUSE})*\Z")
PYPI_SPLIT = re.compile(r"([^=<>!~@,\s]*)\s*(.*)\Z", re.S)
DOCKER_REFERENCE = re.compile(r"((?:[^/@:\s]+(?::\d+)?/)?[^@:\s]+)(?::([^@:/\s]+))?(?:@(sha256:[0-9a-f]{64}))?\Z")
DOCKER_HUB = re.compile(r"(?:[a-z0-9]+(?:(?:[._]|__|-+)[a-z0-9]+)*/)?[a-z0-9]+(?:(?:[._]|__|-+)[a-z0-9]+)*\Z")
DOCKER_TAG = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}\Z")
SOURCE_START = (".", "/", "~", "\\")


def package_arguments(runner, args):
    _, verb, flags, valued = RUNNERS[runner]
    if not (isinstance(args, list) and all(isinstance(arg, str) for arg in args)):
        return None
    words = list(args)
    if verb is not None:
        if not words or words.pop(0) != verb:
            return None
    options = []
    while words and words[0].startswith("-"):
        word = words.pop(0)
        if runner == "uvx" and word.startswith("-p"):
            python_value = word[2:]
            word = "--python" + ("=" + python_value.removeprefix("=") if python_value else "")
        option, equals, value = word.partition("=")
        if word in flags:
            continue
        if option in valued and (equals or words):
            options.append((option, value if equals else words.pop(0)))
            continue
        return None
    if not words or not words[0]:
        return None
    if runner == "uvx":
        uvx_options = dict(options)
        if len(uvx_options) != len(options) or any(not value or value.startswith("-") for value in uvx_options.values()):
            return None
        return uvx_options.get("--from", words[0]), words[1:], []
    return words[0], words[1:], options


def token_like(value):
    return value.lower().startswith(TOKEN_PREFIXES)


def npm_package(argument):
    if argument.startswith(SOURCE_START) or ":" in argument or argument.endswith((".tgz", ".tar.gz", ".tar")):
        return None
    scope = "@" if argument.startswith("@") else ""
    name, at, version = argument[len(scope):].partition("@")
    name = scope + name
    if name.count("/") > (1 if scope else 0) or "/" in version:
        return None
    pin = "none" if not at else "exact" if NPM_EXACT.match(version.removeprefix("=").removeprefix("v")) else "range or tag"
    fits = (len(name) <= 214 and NPM_NAME.match(name) and (not at or NPM_EXACT.match(version)
                                                             or NPM_RANGE.match(version) or NPM_TAG.match(version)))
    return name, version if at else None, pin, bool(fits)


def pypi_package(argument):
    if argument.startswith(SOURCE_START) or "/" in argument or ":" in argument or "\\" in argument:
        return None
    name, spec = PYPI_SPLIT.match(argument).groups()
    if spec.startswith("@"):
        version = spec[1:]
        pin = "exact" if PYPI_EXACT.match(version) else "range or tag"
        fits = bool(PYPI_EXACT.match(version) or version == "latest")
    elif spec:
        version = spec
        exact = re.fullmatch(r"===? *(.*)", spec)
        pin = "exact" if exact and PYPI_EXACT.match(exact[1]) else "range or tag"
        fits = bool(PYPI_SPEC.match(spec))
        if exact and fits and PYPI_EXACT.match(exact[1]):
            version = exact[1]
    else:
        version, pin, fits = None, "none", True
    return name, version, pin, fits and bool(PYPI_NAME.match(name))


def docker_package(argument, catalog):
    found = None if argument.startswith(SOURCE_START) else DOCKER_REFERENCE.match(argument)
    if not found:
        return None, False
    name, tag, digest = found.groups()
    pin = "exact" if digest else "range or tag" if tag else "none"
    first, slash, _ = name.partition("/")
    host = slash and ("." in first or ":" in first or first == "localhost")
    recognized = mcp_read_only.catalog_key("docker", name) in catalog if host else DOCKER_HUB.match(name)
    valid = len(name) <= 255 and (tag is None or DOCKER_TAG.fullmatch(tag))
    unlisted = bool(catalog and host and valid and not recognized)
    return (name, digest or tag, pin, bool(recognized and valid)), unlisted


def package_tool(command, argument, hide, catalog):
    if command == "uvx":
        trimmed = argument.strip()
        if trimmed.endswith(UVX_ARCHIVES) and not UVX_REQUIREMENT.match(trimmed):
            return None, False
    ecosystem = RUNNERS[command][0]
    if ecosystem == "docker":
        found, unlisted = docker_package(argument, catalog)
    else:
        found = {"npm": npm_package, "pypi": pypi_package}[ecosystem](argument)
        unlisted = False
    if found is None:
        return None, False
    package, version, pin, fits = found
    private = hide or token_like(package) or bool(version and token_like(version))
    if private or not fits:
        return ({"id": None, "ecosystem": ecosystem, "package": None, "version": None, "pin": pin},
                not private and unlisted)
    shown = f"{ecosystem}:{package}" + (f"@{version}" if version else "")
    return {"id": shown, "ecosystem": ecosystem, "package": package, "version": version, "pin": pin}, False


ECOSYSTEM_NAMES = {"npm": "npm", "pypi": "PyPI", "docker": "Docker"}


def tool_observations(tool):
    first = f"tool ID: {tool['id']}" if tool["id"] else f"{ECOSYSTEM_NAMES[tool['ecosystem']]} package withheld"
    return [first, f"pin: {tool['pin']}"] if tool["pin"] is not None else [first]


def plugin_prefix(plugin):
    return f"plugin:{plugin.partition('@')[0]}:"


def mcp_tool_name(name):
    return re.sub(r"[^A-Za-z0-9_-]", "_", name)


MCP_CREDENTIAL_NAMES = {
    "env": {name.lower() for name in (ENV_CREDENTIALS - {"ANTHROPIC_AUTH_TOKEN"}) | {"SLACK_BOT_TOKEN"}},
    "headers": {"authorization", "proxy-authorization", "x-api-key", "api-key", "x-auth-token"},
}


def mcp_credential_configured(server):
    return any(name.lower() in names and isinstance(value, str) and value.strip()
               for field, names in MCP_CREDENTIAL_NAMES.items()
               if isinstance(config := server.get(field), dict)
               for name, value in config.items())


MCP_OFF = "Server turned off for this project by disabledMcpServers."
MCP_REJECTED_NOTE = "Project server turned off by disabledMcpjsonServers."
MCP_RESERVED_NOTE = "Configured server skipped by Claude Code (computer-use is reserved for the built-in server)."
OTHER_RESERVED_MCP_NAMES = {"workspace", "claude-in-chrome", "Claude Preview", "Claude Browser"}
OTHER_RESERVED_MCP_NOTE = ("Configured server skipped by Claude Code because its name is reserved for a built-in "
                           "server. Rename your configured server to use it.")


class McpCoverage:
    def __init__(self, read_only_catalog):
        self.unread = None
        self.switch = None
        self.unread_prefixes = {}
        self.duplicate_keys = False
        self.unknown = {}
        self.read_only_catalog = read_only_catalog

    def document(self, raw):
        def object_fields(pairs):
            fields = dict(pairs)
            if len(fields) != len(pairs):
                self.duplicate_keys = True
            return fields

        return json.loads(raw.decode("utf-8"), parse_constant=invalid_json_constant, object_pairs_hook=object_fields)

    def unread_plugin(self, plugin, *, manifest=False):
        prefix = mcp_tool_name(plugin_prefix(plugin))
        if manifest:
            self.unread_prefixes[prefix] = "a matching plugin has unchecked MCP declarations in its cached manifest"
        else:
            self.unread_prefixes.setdefault(prefix, "a matching plugin's .mcp.json couldn't be read")

    def invalid_server(self, name, source):
        self.unknown[mcp_tool_name(name)] = f"a matching entry in {source} is invalid"

    def reason(self, name):
        if name in self.unknown:
            return self.unknown[name]
        if self.unread:
            return f"{self.unread} couldn't be read"
        return next((reason for prefix, reason in self.unread_prefixes.items() if name.startswith(prefix)), None)


def literal_start(server):
    if "url" in server or "headers" in server or "headersHelper" in server:
        return None
    words = [server["command"], *server["args"]]
    if any("${" in word or "\0" in word or not word.isprintable() for word in words):
        return None
    return {"serverCommand": words}


def blockable_servers(entries, coverage, private):
    servers = {}
    for entry in entries:
        if entry["kind"] == "MCP server":
            servers.setdefault(entry["facts"]["mcp_toggle_name"], []).append(entry)
    eligible = []
    if coverage.duplicate_keys:
        return eligible
    for name, group in servers.items():
        if len(group) != 1 or coverage.reason(mcp_tool_name(name)):
            continue
        entry, = group
        start = entry["facts"].get("literal_start")
        if start and not entry.get("state_note"):
            eligible.append(entry["id"])
            if private is not None:
                private[entry["id"]] = start
    return eligible


def message_provider(server, transport):
    headers = server.get("headers", {})
    if transport != "http" or "headersHelper" in server or not isinstance(headers, dict):
        return None
    if any(key.lower().startswith("x-mcp-") and key.lower() != "x-mcp-readonly" for key in headers):
        return None
    if server.get("url") == "https://gmailmcp.googleapis.com/mcp/v1":
        return "Gmail"
    if server.get("url") == "https://api.githubcopilot.com/mcp/":
        return "GitHub"
    return None


def mcp_servers(reader, source, servers, gaps, coverage, decide=None, hide=False, scope=None, helper_finding=False,
                prefix="", **plugin):
    location = plugin_mcp_location(source) if "from_plugin" in plugin else ".claude.json" if scope else MCP_FILE
    for position, (name, server) in enumerate(servers.items(), 1):
        named = public_name(name) and not hide
        label = name if named else f"{position} (name withheld)"
        if not isinstance(server, dict):
            reader.gap(gaps["object"].format(label))
            coverage.invalid_server(prefix + name, location)
            continue
        transport = server.get("type", "stdio")
        if transport not in MCP_TRANSPORTS:
            reader.gap(gaps["type"].format(label))
            coverage.invalid_server(prefix + name, location)
            continue
        transport = MCP_ALIASES.get(transport, transport)
        observations = [f"transport: {transport}"]
        program, word, tool, helper = False, None, None, False
        read_only = None
        catalog_candidate = False
        helper_gap = None
        start = None
        if transport == "stdio":
            command = server.get("command")
            if not (isinstance(command, str) and command.strip()):
                reader.gap(gaps["command"].format(label))
                coverage.invalid_server(prefix + name, location)
                continue
            arguments = package_arguments(command, server.get("args")) if command in RUNNERS else None
            if arguments:
                package, server_args, options = arguments
                tool, catalog_candidate = package_tool(command, package, hide, coverage.read_only_catalog)
                if tool and "from_plugin" not in plugin:
                    start = literal_start(server)
                read_only = mcp_read_only.inspect(coverage.read_only_catalog, tool, server_args,
                                                 server.get("env", {}), options)
            word = command if command in PROGRAMS or tool else None
            observations.append(f"program: {word}" if word else COMMAND)
            if tool:
                observations += tool_observations(tool)
            program = True
        else:
            observations.append(ADDRESS)
            if private_host(server.get("url")):
                observations.append(PRIVATE_ADDRESS)
            if transport in ("http", "sse"):
                tool, read_only, catalog_candidate = mcp_read_only.inspect_remote(
                    coverage.read_only_catalog, server.get("url"), server.get("headers", {}),
                    headers_from_runtime="headersHelper" in server, expands_variables=True)
                if tool:
                    observations += tool_observations(tool)
            if "headersHelper" in server and helper_finding:
                observations.append(LOCAL_HELPER)
                program = helper = True
            elif "headersHelper" in server:
                helper_gap = gaps["helper"].format(label)
                reader.gap(helper_gap)
        if scope:
            observations.append(scope)
        approval, active, dependencies = None, True, ()
        if decide:
            decision, approval, active, dependencies = decide(name)
            observations.append(decision)
        key = name if named else f"#{position}"
        reader.entries.append({"id": f"{source}:mcpServers.{key}", "source": source,
                               "name": f"mcpServers.{key}", "kind": "MCP server", "observations": observations,
                               **({"tool": tool} if tool else {}),
                               **({"read_only": read_only} if read_only else {}),
                               "facts": {"configured_program": program and active, "mcp_label": label,
                                         "mcp_rejected": not active,
                                         "message_provider": message_provider(server, transport) if "from_plugin" not in plugin else None,
                                         "mcp_toggle_name": prefix + name, "mcp_helper_gap": helper_gap,
                                         "mcp_named": named, "mcp_approval": approval,
                                         **({"settings_dependencies" if active else "mcp_disables": dependencies} if dependencies else {}),
                                         "literal_start": start,
                                         "mcp_program": word, "mcp_tool": tool, "mcp_helper": helper,
                                         "mcp_catalog_candidate": catalog_candidate,
                                         "financial_service": None if hide else financial_services.service(
                                             tool, server.get("url") if transport in ("http", "sse") else None),
                                         "mcp_credential_configured": bool(tool) and mcp_credential_configured(server),
                                         **plugin}})


def short_ipv4(host):
    parts = host.split(".")
    if not 1 <= len(parts) <= 4:
        return None
    numbers = []
    for part in parts:
        match = re.fullmatch(r"0x([0-9a-f]*)|(0[0-7]*)|([1-9][0-9]{0,9})", part)
        if match is None:
            return None
        hexadecimal, octal, decimal = match.groups()
        numbers.append(int(hexadecimal or "0", 16) if hexadecimal is not None
                       else int(octal, 8) if octal is not None else int(decimal))
    *leading, last = numbers
    if any(number > 255 for number in leading) or last >= 256 ** (5 - len(numbers)):
        return None
    value = last
    for index, number in enumerate(leading):
        value += number << (8 * (3 - index))
    return ipaddress.IPv4Address(value)


def private_host(url):
    try:
        host = split_url(url).hostname if isinstance(url, str) else None
    except ValueError:
        return False
    host = (host or "").removesuffix(".")
    if host == "localhost":
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = short_ipv4(host)
        if address is None:
            return False
    return address.is_loopback or address.is_private


def read_account_file(path, project, coverage):
    try:
        content, _, reason = bounded_descriptor(open_input(path), ACCOUNT_MAX_BYTES)
        if reason:
            return None, True
        if not content.strip():
            return {}, False
        data = coverage.document(content)
        if not isinstance(data, dict):
            raise ValueError("not an object")
    except (FileNotFoundError, NotADirectoryError):
        return None, False
    except (OSError, RecursionError, ValueError):
        return None, True
    kept = {key: data[key] for key in ACCOUNT_KEYS if key in data}
    if "projects" in data:
        kept["projects"] = project_entries(data["projects"], project)
    return kept, False


def project_entries(projects, project=None):
    if not isinstance(projects, dict):
        return None
    kept = {}
    for folder, entry in projects.items():
        if not isinstance(entry, dict):
            kept[folder] = None
            continue
        keys = PROJECT_KEYS + (TOGGLE_KEYS if folder == project else ())
        fields = {key: entry[key] for key in keys if key in entry}
        if TRUST_KEY in entry and Path(folder).is_absolute():
            value = entry[TRUST_KEY]
            fields[TRUST_KEY] = value if isinstance(value, bool) else None
        kept[folder] = fields
    return kept


def trust_locations(path):
    if path is None:
        return ()
    absolute = path.absolute()
    try:
        return (absolute, path.resolve())
    except (OSError, RuntimeError, ValueError):
        return (absolute,)


def broad_trust_locations(marked, home, config):
    homes = set(trust_locations(home))
    parents = {parent for folder in trust_locations(config) for parent in folder.parents}
    locations = set()
    for folder in marked:
        path = Path(folder)
        if path == Path(path.anchor):
            locations.add("the filesystem root")
        elif path in homes:
            locations.add("your home folder")
        elif path in parents:
            locations.add("a folder containing the Claude Code configuration directory")
    return sorted(locations)


def marked_path_status(folder):
    path = Path(folder)
    if (path.anchor != "/" or ".." in path.parts or "\x00" in folder
            or len(path.parts) > TRUST_PATH_DEPTH_LIMIT):
        return "unchecked"
    try:
        if len(folder.encode("utf-8")) > 4096:
            return "unchecked"
        for parent in reversed(path.parents):
            if not stat.S_ISDIR(parent.lstat().st_mode):
                return "unchecked"
        if stat.S_ISLNK(path.lstat().st_mode):
            return "unchecked"
    except FileNotFoundError:
        return "missing"
    except (OSError, ValueError):
        return "unchecked"
    return "present"


def read_marked_path_status(reader, marked, label):
    checked = [marked_path_status(folder) for folder in marked[:TRUST_LOOKUP_LIMIT]]
    unchecked = checked.count("unchecked") + max(0, len(marked) - TRUST_LOOKUP_LIMIT)
    if unchecked:
        subject = "marked path" if unchecked == 1 else "marked paths"
        reason = (" The metadata lookup limit was reached." if len(marked) > TRUST_LOOKUP_LIMIT else "")
        reader.gap(f"{unchecked} {subject} could not be checked in {label}.{reason}")
    if marked and unchecked == len(marked):
        return
    missing = checked.count("missing")
    subject = "marked path is" if missing == 1 else "marked paths are"
    observations = [f"{missing} {subject} missing on this computer."]
    evidence = {}
    if missing:
        observations.append("Those folders may have been deleted, or trust may have been recorded before a clone "
                            f"({TRUST_INCIDENT}).")
        evidence["incidents"] = [TRUST_INCIDENT]
    reader.entries.append({"id": f"{TRUST_SOURCE}:marked-paths", "source": TRUST_SOURCE,
                           "name": "marked paths", "kind": TRUST_PATH_KIND, "observations": observations,
                           "facts": {}, **evidence})


def read_workspace_trust(reader, projects, project, label, home, config):
    if projects is None:
        return
    current = projects.get(project, {})
    mark = current.get(TRUST_KEY, False) if project is not None and current is not None else None
    observations = []
    if mark is not None:
        words = "a trust mark" if mark else "no trust mark"
        observations.append(f"`{label}` records {words} for this project.")
    marks = {folder: entry[TRUST_KEY] for folder, entry in projects.items()
             if entry is not None and TRUST_KEY in entry}
    invalid = {folder for folder, mark in marks.items() if mark is None}
    if invalid:
        location = "in project entries" if project is None else "for other projects"
        if project in invalid:
            location = "for this project" if len(invalid) == 1 else "for this project and other projects"
        reader.gap(TRUST_INVALID.format(TRUST_KEY, label, location))
    marked = [folder for folder, mark in marks.items() if mark is True]
    folders = "folder" if len(marked) == 1 else "folders"
    observations.append(f"`{label}` records {len(marked)} {folders} marked as trusted in total.")
    broad = broad_trust_locations(marked, home, config) if marked else []
    reader.entries.append({"id": f"{TRUST_SOURCE}:{TRUST_KEY}", "source": TRUST_SOURCE,
                           "name": TRUST_KEY, "kind": TRUST_KIND, "observations": observations,
                           "facts": {"workspace_trust": mark, "broad_workspace_trust": bool(broad),
                                     "broad_locations": broad}})
    read_marked_path_status(reader, marked, label)


def read_global_config(path, label, project=None, home=None, config=None, *, coverage, plugin_servers=()):
    reader = SettingsReader(USER_MCP_SOURCE)
    kept, unread = read_account_file(path, project, coverage)
    if unread:
        coverage.unread = coverage.switch = label
        reader.gap(USER_MCP_UNREAD.format(label))
    if kept is None:
        return [], sorted(reader.gaps), False, None if unread or project is None else False
    projects = kept.get("projects", {})
    local = SettingsReader(LOCAL_MCP_SOURCE)
    if project is None:
        coverage.unread = coverage.switch = label
        local.gap(LOCAL_MCP_NO_KEY.format(label) + (TRUST_TOTAL_UNUSABLE if projects is None else ""))
    else:
        read_local_mcp(local, projects, project, label, coverage)
    servers = kept.get("mcpServers", {})
    if not isinstance(servers, dict):
        coverage.unread = label
        reader.gap(USER_MCP_NOT_AN_OBJECT.format(label))
    else:
        mcp_servers(reader, USER_MCP_SOURCE, servers, USER_MCP_GAPS, coverage, scope=USER_SCOPE, user_scope=label)
    entry = projects.get(project, {}) if project is not None and projects is not None else None
    computer_use = None
    if isinstance(entry, dict):
        listed = [server for server in [*reader.entries, *local.entries, *plugin_servers]
                  if server["kind"] == "MCP server"]
        computer_use = mcp_toggles(local, entry, listed, label, coverage)
    else:
        coverage.switch = label
    trust = SettingsReader(TRUST_SOURCE)
    if "projects" in kept:
        read_workspace_trust(trust, projects, project, label, home, config)
    startup = SettingsReader(GLOBAL_CONFIG_SOURCE)
    for key in STARTUP_KEYS:
        if key not in kept:
            continue
        value = kept[key]
        if not isinstance(value, bool):
            startup.gap(STARTUP_INVALID.format(key))
        else:
            startup.add([key], "setting", [str(value).lower()], {"startup_connection": value})
    gaps = sorted(reader.gaps) + sorted(local.gaps) + sorted(trust.gaps) + sorted(startup.gaps)
    return reader.entries + local.entries + trust.entries + startup.entries, gaps, True, computer_use


def mcp_toggles(reader, entry, listed, label, coverage):
    lists = {}
    for key in TOGGLE_KEYS:
        value = entry.get(key, [])
        if isinstance(value, list) and all(isinstance(name, str) for name in value):
            lists[key] = set(value)
        else:
            reader.gap(MCP_TOGGLE_NOT_A_LIST.format(key, label))
    if "disabledMcpServers" not in lists:
        coverage.switch = "disabledMcpServers"
    enabled, disabled = (lists.get(key, set()) for key in TOGGLE_KEYS)
    for server in listed:
        name = server["facts"].get("mcp_toggle_name")
        if name in disabled:
            server["observations"].append(MCP_TOGGLE_OFF.format(label))
            server["facts"]["configured_program"] = False
            server["facts"]["mcp_disabled"] = True
        if name in enabled:
            server["observations"].append(MCP_TOGGLE_IGNORED.format(TOGGLE_KEYS[0], label))
    if COMPUTER_USE in enabled | disabled:
        observations = [OFF_BY_DEFAULT]
        if COMPUTER_USE in enabled:
            observations.append(MCP_TOGGLE_ON.format(label))
        if COMPUTER_USE in disabled:
            observations.append(MCP_TOGGLE_IGNORED.format(TOGGLE_KEYS[1], label))
        reader.entries.append({"id": f"{reader.source}:{COMPUTER_USE}", "source": reader.source,
                               "name": COMPUTER_USE, "kind": BUILT_IN_MCP, "observations": observations,
                               "facts": {"computer_use": COMPUTER_USE in enabled, "mcp_file": label}})
    known = {server["facts"].get("mcp_toggle_name") for server in listed} | {COMPUTER_USE}
    unknown = sorted(enabled - known)
    if unknown:
        for name in unknown:
            coverage.unknown[mcp_tool_name(name)] = "enabledMcpServers may enable a matching built-in"
        shown = [f"`{name}`" for name in unknown if public_name(name)]
        withheld = len(unknown) - len(shown)
        if withheld:
            shown.append(f"{withheld} name{'s' if withheld > 1 else ''} stay-safe withholds")
        words = series(shown)
        reader.gap(MCP_TOGGLE_UNKNOWN.format(TOGGLE_KEYS[0], label, words,
                                             "it is" if len(unknown) == 1 else "each is"))
    return COMPUTER_USE in enabled if TOGGLE_KEYS[0] in lists else None


def resolve_mcp(entries, computer_use, coverage):
    active, inactive, notes = set(), {}, {}
    for entry in entries:
        if entry["kind"] != "MCP server":
            continue
        facts = entry["facts"]
        configured_name = facts["mcp_toggle_name"]
        name = mcp_tool_name(configured_name)
        reserved = configured_name in OTHER_RESERVED_MCP_NAMES
        if configured_name == COMPUTER_USE:
            note = MCP_RESERVED_NOTE
        elif reserved:
            note = OTHER_RESERVED_MCP_NOTE
        elif facts["mcp_rejected"]:
            note = MCP_REJECTED_NOTE
        elif facts.get("mcp_disabled"):
            note = MCP_OFF
        elif coverage.switch and "mcp_file" not in facts:
            note = f"Server state unknown ({coverage.switch} couldn't be read)."
        else:
            active.add(name)
            continue
        entry["state_note"] = note
        if not reserved:
            inactive[name] = note
        if facts["mcp_helper_gap"]:
            notes[f"{entry['source']}: {facts['mcp_helper_gap']}"] = note
    for entry in entries:
        name = entry["facts"].get("mcp_allow_name")
        if name is None or name in active:
            continue
        if name == COMPUTER_USE:
            if computer_use is True:
                continue
            if computer_use is False:
                note = "The built-in computer-use server is turned off for this project."
            else:
                note = "Server state unknown. The enabledMcpServers switch couldn't be checked."
        elif reason := coverage.reason(name):
            note = f"Server state unknown ({reason})."
        else:
            note = inactive.get(name, "Server state unknown. No matching definition was found in the files checked.")
        entry["state_note"] = note
    return notes


def read_local_mcp(reader, projects, project, label, coverage):
    if projects is None:
        coverage.unread = label
        reader.gap(LOCAL_PROJECT_UNUSABLE.format(label) + TRUST_TOTAL_UNUSABLE)
        return
    entry = projects.get(project, {})
    servers = entry.get("mcpServers", {}) if entry is not None else None
    if entry is None:
        coverage.unread = label
        reader.gap(LOCAL_PROJECT_UNUSABLE.format(label))
    elif not isinstance(servers, dict):
        coverage.unread = label
        reader.gap(LOCAL_MCP_UNUSABLE.format(label))
    else:
        mcp_servers(reader, LOCAL_MCP_SOURCE, servers, MCP_SERVER_GAPS, coverage, scope=LOCAL_SCOPE,
                    helper_finding=True, local_scope=label)
    others = sum(len(entry["mcpServers"]) for folder, entry in projects.items()
                 if folder != project and entry is not None and isinstance(entry.get("mcpServers"), dict))
    if others:
        reader.entries.append({"id": f"{LOCAL_MCP_SOURCE}:otherProjects", "source": LOCAL_MCP_SOURCE,
                               "name": "otherProjects", "kind": LOCAL_MCP_COUNT,
                               "observations": [LOCAL_MCP_OTHERS.format(others, "" if others == 1 else "s")],
                               "facts": {}})
