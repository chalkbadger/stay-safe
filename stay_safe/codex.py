import errno
import json
import os
from pathlib import Path
from posixpath import normpath
import re
import stat
import sys
import unicodedata
from . import approval_decision
from . import provenance as inventory
from . import codex_permissions, financial_services, mcp_read_only, selected_file, toml
from .rules import (CODEX_AI_APPROVAL_REVIEWER, KUBERNETES_MCP, MODEL_GATEWAY,
                    PROFILE_CREDENTIAL_READS, SOCKETS, WORKSPACE_WRITES)

MAX_BYTES = 1024 * 1024
NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}\Z")
SELECTED_KIND = "selected file"
UNHANDLED_POLICY = "approval_policy has a known but unhandled value; its behavior is not evaluated."
INVALID_POLICY = "approval_policy is unsupported or invalid; its value was withheld."
MISSING_SANDBOX = "sandbox_mode is absent; the reader does not infer its effective value."
CONFIG_READ_ACTION = "Check its permissions and that it is a readable regular file."
DEFAULT_CONFIG_UNREADABLE = "Default config file could not be read. " + CONFIG_READ_ACTION
SELECTED_CONFIG_UNREADABLE = "Selected config file could not be read. " + CONFIG_READ_ACTION
APPROVALS = ("auto", "prompt", "writes", "approve")
AUTO_REVIEW_VALUES = ("auto_review", "guardian_subagent")
REVIEWERS = ("user", *AUTO_REVIEW_VALUES)
AI_REVIEWER_ANSWERS = "an AI reviewer, not you, answers requests to run outside the sandbox or call tools that need approval"
USER_REVIEWER = "Codex asks you"
NO_APPROVAL_REQUESTS = "with approval_policy never, Codex sends no approval requests"
CLI_REVIEWER_DEFAULT = "from Codex 0.180.0, the CLI defaults to AI review in eligible workspace-write sessions"
INVALID_REVIEWER = ("Codex cannot load this configuration file because {label} is not "
                    "user, auto_review or guardian_subagent.")
APP_TOOL_REVIEWER_GAP = ("{label} requests AI review if this tool needs approval. "
                         "A policy can require human review. The effective reviewer was not checked.")
PROFILE_LOADER_VERSION = "0.172.0"
INLINE_PROFILE_OVERRIDE = ("On versions that support inline profiles, settings in the selected table can override "
                           "your top-level settings.")
LEGACY_PROFILE_SELECTOR = (f"Codex {PROFILE_LOADER_VERSION} rejects a top-level profile selector in the configuration "
                           f"it uses at startup. It ignores this setting in project configuration. {INLINE_PROFILE_OVERRIDE}")
LEGACY_PROFILE_TABLES = ("Legacy profile tables do not select a profile. If this is the base user config, "
                         f"starting Codex {PROFILE_LOADER_VERSION} with a matching --profile name stops configuration "
                         f"loading. {INLINE_PROFILE_OVERRIDE}")
PLAN_MODE_GUIDANCE = ("Plan mode can still edit files and run commands that write when the sandbox allows it. "
                      "Start Codex with --sandbox read-only to limit writes during planning.")
INVALID_PROFILE_SELECTOR = "Codex expects a string for the top-level profile setting. It ignores this setting in project configuration."
EMPTY_PROFILES = "The profiles table is empty. No profile names are defined. Startup profile selection was not checked."
INVALID_APPROVAL = "Codex cannot load this configuration file because {label} is not one of " + ", ".join(APPROVALS) + "."
INVALID_BOOLEAN = "Codex cannot load this configuration file because {label} is not a boolean."
INVALID_BOOLEAN_GAP = "{label} has an invalid boolean; its behavior is unknown."
INVALID_MODEL_PROVIDER = "model_provider must be a string."
INVALID_OPENAI_BASE_URL = "openai_base_url must be a string."
INVALID_PROVIDER_BASE_URL = "The selected model provider's base_url must be a string."
BEDROCK_PROVIDERS = {"amazon-bedrock", "amazon-bedrock-runtime"}
PROVIDER_AWS_REJECTED = ("Codex cannot load this configuration because provider {label} sets aws, "
                         "which requires amazon-bedrock or amazon-bedrock-runtime.")
BEDROCK_FIELD_REJECTED = "Codex cannot load this configuration because Bedrock provider {label} sets {field}."
USAGE_DESTINATION = "Unchecked: In {label}, usage_url is for usage requests. Stay-safe did not check whether your session sends a request or what credentials it uses."
FORWARDING = "Unchecked: In {label}, gateway_oauth.openai_delivery requests forwarding the OpenAI credential in a separate header."
FORWARDING_CONFLICT = FORWARDING + " Forwarding in this file needs requires_openai_auth = true and the gateway token in Authorization (Bearer)."
PROVIDER_FIELDS_CONFLICT = "Codex cannot load this configuration because provider {label} sets both {field} and {other}."
FIXED_PROVIDER_ENDPOINTS = {"openai", "ollama", "lmstudio"}
BUILTIN_PROVIDERS = FIXED_PROVIDER_ENDPOINTS | BEDROCK_PROVIDERS | {"gcp"}
BUILTIN_AUTH_NAMES = {"OpenAI", "Amazon Bedrock", "Amazon Bedrock Runtime", "Google Cloud Vertex AI"}
INLINE_MCP_VALUES = "{label} contains inline values. Check the entries for credentials."
HEADER_CHECK_HINT = "Run the same command with --check-header-credentials to check these entries on your computer."
INLINE_HTTP_HEADERS = "{label}.http_headers contains inline values. " + HEADER_CHECK_HINT
HEADER_REVIEW = "Before sharing this file, check entry {position} under {label}."
HEADER_REASON = "If the service gave you that value as a password or API key, someone with the file could use it."
HEADER_ACTION = ("Move that credential to an environment variable and use env_http_headers to point the same header "
                 "to that variable. If it only sets a preference, such as language or response format, leave it as it is.")
UNKNOWN_HEADER = " ".join((HEADER_REVIEW, HEADER_REASON, HEADER_ACTION))
BEARER = re.compile(r"Bearer +[a-zA-Z0-9._~+/-]+=*", re.ASCII | re.IGNORECASE)
MCP_LAUNCH_ENVIRONMENT = ("{label} selects a named environment to run its program. stay-safe did not check whether "
                          "the environment exists or which machine would run the program.")
INVALID_TOOL_FILTER = "MCP server {label} has an invalid tool list. Tool availability is unknown."
INVALID_MCP_MAP = "Codex cannot load this configuration because {label} must be a table of strings."
HELPER_REQUEST = "header helper requests extra host variables"
HELPER_SOURCE = "requires user or administrator config"
HELPER_ENTRY = "requires a URL and an absolute helper path in the same entry"
HELPER_NAMES = "requires a list of valid variable names"
HELPER_ERROR = "Codex cannot load this configuration because MCP server {label} sets http_headers_helper_env_vars, which {reason}."
MCP_HTTP_AUTH_FIELDS = ("http_headers", "env_http_headers", "bearer_token_env_var", "oauth", "oauth_resource", "auth")
MCP_STDIO_FIELDS = ("args", "env", "env_vars", "cwd")
WEB_SEARCH_MODES = {"disabled", "cached", "indexed", "live"}
CACHED_FULL_ACCESS_GAP = ("With cached web search and full access, the provider's external web access "
                          "and the allowed search modes were not checked.")
SANDBOXES = {"read-only", "workspace-write", "danger-full-access"}
FULL_ACCESS_PROFILE = ":danger-full-access"

HOOKS = {"SessionStart", "SessionEnd", "PreToolUse", "PostToolUse", "UserPromptSubmit",
         "Stop", "SubagentStart", "SubagentStop", "PreCompact", "PostCompact",
         "PreModelRequest", "PostModelRequest", "PermissionRequest", "Interrupt"}
HOOKS_FILE = {"description", "hooks"}
HOOK_DESCRIPTION_INVALID = "The description in hooks.json must be text or null."
HOOKS_NOT_OBJECT = "Write hooks as a JSON object in hooks.json, then run stay-safe again."
JSON_ACTION = "Fix the JSON syntax locally, then run stay-safe again."
HOOKS_FILE_INVALID = "Selected hooks file is not a valid JSON object. " + JSON_ACTION
HOME_HOOKS_INVALID = "hooks.json is not a valid JSON object. " + JSON_ACTION
HOME_HOOKS_UNREADABLE = "Could not read hooks.json. Check that it is a readable file and not a symlink."
INVALID_HOOK_ROOTS = "{label} group {position}, hook {count}: includeWorkspaceRoots must be true or false."
UNKNOWN_ON_FAILURE = "A PreToolUse hook's onFailure is not \"continue\" or \"block\"; its effect was not checked."
UNKNOWN_BACKGROUND_ON_FAILURE = UNKNOWN_ON_FAILURE + " The hook sets async = true."
ON_FAILURE = {frozenset({"continue"}): "on failure: the tool call runs",
              frozenset({"block"}): "on failure: the tool call stops",
              frozenset({"continue", "block"}): "on failure: the tool call runs for some hooks"}
BACKGROUND_HOOK = "background hooks cannot stop the tool call"
UNKNOWN = object()
EXTRA_ROOTS = ("sandbox_workspace_write.writable_roots lists extra folders commands may write, "
               "some possibly outside the workspace. Their paths are withheld. ")
ROOTS_NO_WORKSPACE = EXTRA_ROOTS + ("No --workspace was supplied to check project .codex. "
                                   "The folders' other effects were not assessed.")
ROOTS_SCOPE = EXTRA_ROOTS + ("Only a direct grant to project .codex is checked. "
                             "Aliases and other effects of extra folders are unassessed.")
PARENT_NOTE = "A configured write root includes the parent of the workspace and can cover neighboring folders."
PARENT_SCOPE = EXTRA_ROOTS + PARENT_NOTE + " Aliases and other effects of extra folders are unassessed."
ROOTS_CONFIG_UNKNOWN = EXTRA_ROOTS + ("Stay-safe could not tell whether the selected file is the project's settings "
                                     "file, so the direct grant with its legacy profile setting was not checked.")
HOOKS_CONFIG_UNKNOWN = ("Stay-safe could not tell whether the selected file is the project's settings file, so it "
                        "didn't say whether its hooks come from the checked-out branch.")
ROOT_HOME_UNKNOWN = ("sandbox_workspace_write.writable_roots contains a home-relative path but HOME is missing "
                     "or is not absolute. The home-relative roots could not be compared with project .codex.")
WORKSPACE_UNKNOWN = ("The project .codex comparison depends on an unresolved path, symlink or directory "
                     "that could not be checked.")
WORKSPACE_HOME = ("The selected workspace's .codex is the user Codex home. Session write access was not checked. "
                  "Matching writable_roots entries: ")
WORKSPACE_HOME_UNKNOWN = "The project settings directory could not be distinguished from the user Codex home."
WINDOWS_READ_LIMITS_ISSUE = "https://github.com/openai/codex/issues/61669"
WINDOWS_READ_LIMITS_REPLY = WINDOWS_READ_LIMITS_ISSUE + "#issuecomment-7776971549"
WINDOWS_READ_LIMITS = ("Users report that the elevated Windows sandbox lets Codex read files that a permission profile's "
                       f"\"deny\" filesystem entries should block ({WINDOWS_READ_LIMITS_ISSUE}; reported, not verified; "
                       f"our reply: {WINDOWS_READ_LIMITS_REPLY}). Stay-safe did not check whether these read limits hold.")
UNTRUSTED_SKILLS_ISSUE = "https://github.com/openai/codex/issues/68473"
UNTRUSTED_SKILLS_VERSION = "codex-cli 0.167.0"
UNTRUSTED_PROJECT_SKILLS = ("projects marks a project untrusted, and Codex is reported to still load its .codex/skills "
                            f"and .agents/skills as instructions ({UNTRUSTED_SKILLS_ISSUE}; reported for "
                            f"{UNTRUSTED_SKILLS_VERSION}, not verified). sandbox_mode = \"read-only\" or --sandbox "
                            "read-only limits what those instructions can make commands do.")
TUI_PERMISSION_PLACEMENT = ("Codex ignores this setting in [tui]. "
                            "It belongs at the top level, before the first table.")
PREFERENCES = {"model", "review_model", "model_reasoning_effort", "model_reasoning_summary",
               "model_verbosity", "service_tier", "personality", "tui", "notice", "history",
               "check_for_update_on_startup", "disable_paste_burst", "hide_agent_reasoning",
               "show_raw_agent_reasoning", "suppress_unstable_features_warning"}
UNCHECKED_SECTIONS = {"plugins", "marketplaces", "desktop"}
GOAL_BUDGET_KEY = "max_goal_token_budget"
GOAL_BUDGET_UNREAD = object()
INVALID_GOAL_BUDGET = object()
INVALID_GOAL_BUDGET_GAP = "goals has an invalid table or token budget; its values were withheld."
TOP_LEVEL = PREFERENCES | UNCHECKED_SECTIONS | {
    "projects", "approval_policy", "sandbox_mode", "sandbox_workspace_write", "mcp_servers", "apps", "model_providers",
    "notify", "hooks", "web_search", "default_permissions", "permissions", "shell_environment_policy", "profile",
    "profiles", "features", "approvals_reviewer", "model_provider", "openai_base_url", "goals"}


def full_access_profile(data):
    mode = data.get("sandbox_mode")
    return data.get("default_permissions") == FULL_ACCESS_PROFILE and (
        "sandbox_mode" not in data or (isinstance(mode, str) and mode in SANDBOXES))


def user_home():
    if os.environ.get("HOME") != "":
        try:
            return Path.home()
        except RuntimeError:
            pass
    return None


def codex_home_override():
    value = os.environ.get("CODEX_HOME", "")
    try:
        if sys.platform == "win32":
            return value.encode("utf-16-le", "surrogatepass").decode("utf-16-le")
        value.encode(sys.getfilesystemencoding(), "surrogateescape").decode("utf-8")
    except UnicodeError:
        return ""
    return value


def app_bundle_program(command):
    return (command.startswith("/Applications/Codex.app/Contents/") and not command.endswith("/")
            and ".." not in command.split("/") and not command.endswith("/."))


def runs_command(handler):
    return (isinstance(handler, dict) and handler.get("type") == "command" and isinstance(handler.get("command"), str)
            and any(isinstance(handler.get(key), str) and bool(handler[key].strip())
                    for key in ("command", "commandWindows", "command_windows")))


def can_stop_call(handler):
    if runs_command(handler):
        return handler.get("async") is not True
    return (isinstance(handler, dict) and handler.get("type") == "mcp_tool"
            and all(isinstance(handler.get(key), str) and bool(handler[key].strip()) for key in ("server", "tool")))


def hook_root_request(requests):
    groups = {}
    for group, position, kind in requests:
        groups.setdefault(group, []).append(str(position))
    locations = [f"group {group}, hook{'s' if len(numbers) > 1 else ''} {series(numbers)}"
                 for group, numbers in groups.items()]
    verb = "requests" if len(requests) == 1 else "request"
    note = (f"{series(locations).capitalize()} {verb} workspace roots in event input (possibly none). "
            "Set includeWorkspaceRoots to false.")
    if any(kind == "mcp_tool" for _, _, kind in requests):
        note += " MCP argument templates select tool input."
    return note


def failure_policy(handler):
    value = handler.get("onFailure", "continue")
    return value if isinstance(value, str) and value in ("continue", "block") else None


def denies(value):
    if isinstance(value, dict):
        return any(denies(item) for item in value.values())
    if isinstance(value, list):
        return any(denies(item) for item in value)
    return value in ("deny", "none")


def config_name(parts):
    return ".".join(p if re.fullmatch(r"[A-Za-z0-9_-]+", p) else json.dumps(p) for p in parts)


def tool_tables(table):
    tools = table.get("tools", {})
    return {n: c for n, c in tools.items() if isinstance(c, dict)} if isinstance(tools, dict) else {}


def series(items, last=" and "):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + last + items[-1]


def public_name(value, tool=False):
    pieces = value.split("/") if tool else [value]
    return all(bool(NAME.fullmatch(p)) and p not in {".", ".."}
               and not p.lower().startswith(("sk-", "ghp_", "github_pat_")) for p in pieces)


def app_decision(data, default, app, tool, mode):
    if mode == "approve":
        return approval_decision.ALREADY_APPROVED
    if mode != "prompt" or data.get("approval_policy") != "on-request":
        return approval_decision.UNKNOWN
    for table in (tool, None, app, default if isinstance(default, dict) else {}, data):
        if table is None:
            if app.get("links"):
                return approval_decision.UNKNOWN
            continue
        if "approvals_reviewer" in table:
            reviewer = table["approvals_reviewer"]
            if reviewer == "user":
                return approval_decision.YOU
            return approval_decision.AI if reviewer in AUTO_REVIEW_VALUES else approval_decision.UNKNOWN
    return approval_decision.UNKNOWN


def app_tool_setting(table, path, key, default, errors):
    if key not in table:
        return default
    value = table[key]
    if key in ("enabled", "default_tools_enabled"):
        if type(value) is bool:
            return value
        message = INVALID_BOOLEAN
    else:
        if isinstance(value, str) and value in APPROVALS:
            return value
        message = INVALID_APPROVAL
    errors.append(message.format(label=f"{path}.{key}"))
    return UNKNOWN


def configured_root(value):
    if value == "~" or value.startswith("~/"):
        home = os.environ.get("HOME")
        if not home or not home.startswith("/"):
            return UNKNOWN
        value = str(Path(home) / value[1:].lstrip("/"))
    if not value.startswith("/"):
        return None
    return Path(normpath("/" + value.lstrip("/")))


def unambiguous_path(value):
    return not value.startswith("//") and not {".", ".."}.intersection(value.split("/"))


def grants_parent(workspace, roots, normalized):
    spelling = str(workspace)
    if spelling != "." and not unambiguous_path(spelling.removeprefix("./")):
        return False
    parents = set(Path(workspace).absolute().parents)
    return any(path in parents and unambiguous_path(root)
               and (not root.startswith("~") or unambiguous_path(os.environ.get("HOME", "")))
               for root, path in zip(roots, normalized))


def file_identity(info):
    return info.st_dev, info.st_ino


def matches_project_config(path, workspace, info, name="config.toml"):
    project_dir = Path(workspace) / ".codex"
    try:
        parent_info = project_dir.stat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    return (file_identity(path.parent.stat()) == file_identity(parent_info)
            and file_identity(info) == file_identity((project_dir / name).lstat()))


def outside_codex_home(config_dir):
    override = codex_home_override()
    if override:
        home = Path(override)
    else:
        user = user_home()
        if user is None:
            return False
        home = user / ".codex"
    try:
        home_info = home.stat()
    except (FileNotFoundError, NotADirectoryError):
        return True
    return file_identity(config_dir.stat()) != file_identity(home_info)


def directory_identity(path):
    if path.anchor != "/" or ".." in path.parts:
        return UNKNOWN
    ancestor = None
    for index, component in enumerate((*reversed(path.parents), path)):
        try:
            info = component.lstat()
        except FileNotFoundError:
            return (ancestor, "/".join(path.parts[index:])) if ancestor is not None else UNKNOWN
        except (OSError, ValueError):
            return UNKNOWN
        if not stat.S_ISDIR(info.st_mode):
            return UNKNOWN
        ancestor = file_identity(info)
    return ancestor, ""


def unresolved_home_alias(target, home):
    return (target[0] == home[0] and
            unicodedata.normalize("NFD", target[1].casefold()) == unicodedata.normalize("NFD", home[1].casefold()))


IGNORED_PROJECT_KEYS = "Codex ignores these project settings: "
PROJECT_INHERIT_UNSET = "inherit: unset in this project file (effective value unknown)"
ENV_SET = ('Commands Codex runs can receive the values under [shell_environment_policy.set], '
           'even with inherit = "core".')
ENV_FILTER = "Keep logins out of it. The include_only filter can remove values."
DOWNLOADS = "Downloads is marked trusted in projects."
DOWNLOADS_EDIT = "Remove that entry from projects if you open other people's files there."
ENV_GAP = ("stay-safe doesn't read the other fields under [shell_environment_policy], so it can't tell "
           "which variables commands receive.")
APPS_SERVER_OFF = "disabled by mcp_servers.codex_apps.enabled = false"
APPS_APPROVAL = "app tool approval comes from [apps]"
APPS_LAUNCH_GAP = ("mcp_servers.codex_apps configures a program that Codex sessions ignore. "
                   "Stay-safe did not check whether it can start outside a session.")


def mcp_tool_filter(server, name):
    allow = server.get("enabled_tools")
    if name in server.get("disabled_tools", []):
        return "disabled_tools"
    if allow is not None and name not in allow:
        return "enabled_tools"
    return None


def mcp_package(entry, server, catalog):
    from .claude import RUNNERS, package_arguments, package_tool, tool_observations

    command = server["command"]
    arguments = package_arguments(command, server.get("args")) if command in RUNNERS else None
    if not arguments:
        return
    package, server_args, options = arguments
    tool, catalog_candidate = package_tool(command, package, hide=False, catalog=catalog)
    if not tool:
        return
    entry["tool"] = tool
    entry["observations"].extend(tool_observations(tool))
    facts = entry["facts"]
    facts["mcp_tool"] = tool
    facts["mcp_catalog_candidate"] = catalog_candidate
    if mcp_read_only.kubernetes_package(tool):
        facts[KUBERNETES_MCP.id] = True
        facts["kubeconfig_protection"] = ("enabled = false" if server.get("enabled") is False
                                          else mcp_tool_filter(server, mcp_read_only.KUBECONFIG_TOOL))
    refs = server.get("env_vars", [])
    if isinstance(refs, list):
        names = [ref.get("name") if isinstance(ref, dict) else ref for ref in refs]
        env = dict.fromkeys(name for name in names if isinstance(name, str))
        env.update(server.get("env", {}))
    else:
        env = None
    if read_only := mcp_read_only.inspect(catalog, tool, server_args, env, options):
        entry["read_only"] = read_only


class Reader:
    def __init__(self, source, workspace=None, *, check_header_credentials=False, suppress_ruled_out=False,
                 managed_hooks=False, blocked_settings=None, mcp_allowlist=None, legacy_config=False, read_only_catalog=None,
                 selected=None, others=None):
        self.selected = selected
        self.others = others
        self.check_header_credentials = check_header_credentials
        self.suppress_ruled_out = suppress_ruled_out
        self.managed_hooks = managed_hooks
        self.blocked_settings = blocked_settings or set()
        self.mcp_allowlist = mcp_allowlist
        self.legacy_config = legacy_config
        self.read_only_catalog = {} if read_only_catalog is None else read_only_catalog
        self.source = source
        self.workspace = workspace
        self.project_config = False
        self.project_only_config = False
        self.entries = []
        self.gaps = set()
        self.settings = ()
        self.named_by = {}
        self.gap_notes = {}

    def gap(self, message, *settings):
        text = f"{self.source}: {message}"
        self.gaps.add(text)
        self.named_by.setdefault(text, set()).update(settings or self.settings)

    def top_level(self, data, known=TOP_LEVEL):
        return {key: (key in known, {text for text, keys in self.named_by.items() if key in keys}) for key in data}

    def add(self, parts, kind, observations, facts=None, **details):
        name = config_name(parts)
        self.entries.append({"id": f"{self.source}:{name}", "source": self.source,
                             "name": name, "kind": kind, "observations": observations,
                             "facts": facts or {}, **details})

    def table(self, value, label):
        if not isinstance(value, dict):
            self.gap(f"{label} must be a table.")
            return {}
        return value

    def goal_token_budget(self, data):
        goals = data.get("goals", {})
        if isinstance(goals, dict):
            if goals.keys() - {GOAL_BUDGET_KEY}:
                self.gap("goals contains fields outside reader coverage; their values were withheld.", "goals")
            value = goals.get(GOAL_BUDGET_KEY)
            if value is None or (type(value) is int and 0 < value <= (1 << 63) - 1):
                return value
        self.gap(INVALID_GOAL_BUDGET_GAP, "goals")
        return INVALID_GOAL_BUDGET

    def unknown(self, table, known, label):
        found = bool(set(table) - known)
        if found:
            self.gap(f"{label} contains fields outside reader coverage; their values were withheld.")
        return found

    def boolean(self, table, key, default, label):
        value = table.get(key, default)
        if type(value) is not bool:
            self.gap(INVALID_BOOLEAN_GAP.format(label=label))
            return None
        return value

    def named(self, table, label, *, include_withheld=False, include_position=False):
        for position, (name, value) in enumerate(table.items(), 1):
            if not public_name(name, tool=label == "tools"):
                self.gap(f"{label} contains a name that cannot be included in a shareable report.")
                if not include_withheld or not isinstance(value, dict):
                    continue
                name = None
            if not isinstance(value, dict):
                self.gap(f"{label} contains an entry that is not a table.")
                continue
            yield (position, name, value) if include_position else (name, value)

    def approval(self, data):
        if "approval_policy" not in data:
            self.gap("approval_policy is absent; the reader does not infer its effective value.")
            return
        value = data["approval_policy"]
        if isinstance(value, str) and value in {"never", "on-request"}:
            self.add(["approval_policy"], "permission", [value],
                     {"commands_without_prompts": value == "never"})
        elif (isinstance(value, str) and value in {"untrusted", "on-failure"}
              or isinstance(value, dict) and set(value) == {"granular"}):
            self.gap(UNHANDLED_POLICY)
        else:
            self.gap(INVALID_POLICY)

    def reviewer_default_may_use_ai(self, data):
        return ("default_permissions" in data
                or data.get("sandbox_mode") not in ("read-only", "danger-full-access"))

    def ai_review_possible(self, data):
        value = data.get("approvals_reviewer")
        return data.get("approval_policy") == "on-request" and (
            value in AUTO_REVIEW_VALUES or (value is None and self.reviewer_default_may_use_ai(data)))

    def reviewer(self, data):
        value = data.get("approvals_reviewer")
        if "approvals_reviewer" in data and value not in REVIEWERS:
            self.gap(INVALID_REVIEWER.format(label="approvals_reviewer"))
            return
        if data.get("approval_policy") == "never":
            meaning = NO_APPROVAL_REQUESTS
        elif value is None:
            meaning = CLI_REVIEWER_DEFAULT
        else:
            meaning = USER_REVIEWER if value == "user" else AI_REVIEWER_ANSWERS
        self.add(["approvals_reviewer"], "permission", [value or "not set", meaning],
                 {CODEX_AI_APPROVAL_REVIEWER.id: self.ai_review_possible(data)})

    def writable_roots(self, roots, selected_profile):
        if self.workspace is None:
            self.gap(ROOTS_NO_WORKSPACE)
            return
        if selected_profile and self.project_config is UNKNOWN:
            self.gap(ROOTS_CONFIG_UNKNOWN)
            return
        if selected_profile and not self.project_config:
            self.gap(ROOTS_SCOPE)
            return
        normalized = [configured_root(root) for root in roots]
        if UNKNOWN in normalized:
            self.gap(ROOT_HOME_UNKNOWN)
        target = Path(self.workspace).absolute() / ".codex"
        target_id = directory_identity(target)
        certain = target_id is not UNKNOWN and target_id[1] in ("", ".codex")
        self.gap(PARENT_SCOPE if certain and grants_parent(self.workspace, roots, normalized) else ROOTS_SCOPE)
        if target_id is UNKNOWN:
            self.gap(WORKSPACE_UNKNOWN)
            return
        if target not in normalized:
            return
        home = codex_home_override()
        if not home and os.environ.get("HOME"):
            home = Path(os.environ["HOME"]) / ".codex"
        home = Path(home).absolute() if home else None
        home_id = directory_identity(home) if home is not None else UNKNOWN
        if home == target or target_id == home_id:
            positions = (str(i) for i, root in enumerate(normalized, 1) if root == target)
            self.gap(WORKSPACE_HOME + ", ".join(positions))
            return
        if home_id is UNKNOWN or unresolved_home_alias(target_id, home_id):
            self.gap(WORKSPACE_HOME_UNKNOWN)
            return
        self.add(["sandbox_workspace_write", "writable_roots"], "permission",
                 ["selected workspace's .codex directory explicitly listed"],
                 {"writable_project_settings": True})

    def sandbox(self, data):
        self.settings = ("sandbox_mode",)
        profile = "default_permissions" in data
        full_profile = full_access_profile(data)
        ordinary_commands_without_prompts = data.get("approval_policy") in (None, "on-request", "never")
        if full_profile:
            self.add(["default_permissions"], "permission", [FULL_ACCESS_PROFILE], {"unrestricted_filesystem": True})
        resolved = codex_permissions.selected_profile(data) if profile and not full_profile else None
        if resolved is not None:
            permissions, workspace_writes = resolved
            directories = codex_permissions.credential_reads(permissions)
            gap = codex_permissions.PROFILE_CREDENTIAL_GAP if directories is None else codex_permissions.PROFILE_GAP
            if codex_permissions.has_read_deny(permissions):
                gap += codex_permissions.WORK_MODE
            self.gap(gap, "default_permissions", "permissions")
            grant = codex_permissions.docker_socket_grant(permissions)
            if grant:
                self.add(["permissions"], "permission", [grant], {SOCKETS.id: True})
            facts = {}
            if directories:
                facts.update({PROFILE_CREDENTIAL_READS.id: True, "credential_directories": directories})
            if workspace_writes and ordinary_commands_without_prompts:
                facts[WORKSPACE_WRITES.id] = True
            network = permissions.get("network")
            if isinstance(network, dict) and network.get("enabled") is True and not codex_permissions.proxy_on(data):
                facts["network_access"] = True
            if facts:
                name = data["default_permissions"]
                builtin = name if name in codex_permissions.BUILTINS else None
                self.add(["default_permissions"], "permission", [builtin or "named permission profile selected"], facts)
        elif (profile and not full_profile) or "permissions" in data:
            self.gap(codex_permissions.PROFILE_UNRESOLVED,
                     *(("permissions",) if full_profile else ("default_permissions", "permissions")))
        mode = data.get("sandbox_mode")
        if isinstance(mode, str) and mode in SANDBOXES:
            observations = [mode]
            if full_profile:
                observations.append("ignored by Codex because this file sets default_permissions")
            elif profile:
                observations.append("permission-profile selection is uninspected")
            details = {}
            if not profile and "profile" not in data and mode in {"workspace-write", "danger-full-access"}:
                details["plan_mode_guidance"] = PLAN_MODE_GUIDANCE
            self.add(["sandbox_mode"], "permission", observations,
                     {"unrestricted_filesystem": not profile and mode == "danger-full-access",
                      "legacy_sandbox_credential_reads": not profile and mode in ("read-only", "workspace-write"),
                      WORKSPACE_WRITES.id: not profile and mode == "workspace-write" and ordinary_commands_without_prompts},
                     **details)
        elif "sandbox_mode" in data:
            self.gap("sandbox_mode is unsupported or invalid; its value was withheld.")
        elif not profile:
            self.gap(MISSING_SANDBOX)
        if profile and not full_profile and "sandbox_mode" in data:
            self.gap("default_permissions and sandbox_mode conflict; effective sandbox selection is unknown.",
                     "default_permissions", "sandbox_mode")
        self.settings = ("sandbox_workspace_write",)
        if "sandbox_workspace_write" in data:
            table = self.table(data["sandbox_workspace_write"], "sandbox_workspace_write")
            exclusions = ("exclude_tmpdir_env_var", "exclude_slash_tmp")
            self.unknown(table, {"network_access", "writable_roots", *exclusions}, "sandbox_workspace_write")
            for field in exclusions:
                if field in table and type(table[field]) is not bool:
                    self.gap(INVALID_BOOLEAN.format(label=f"sandbox_workspace_write.{field}"))
            active = mode == "workspace-write" and not profile
            if "writable_roots" in table:
                roots = table["writable_roots"]
                if not (isinstance(roots, list) and all(isinstance(r, str) for r in roots)):
                    self.gap("sandbox_workspace_write.writable_roots is invalid; its value was withheld.")
                elif roots and active:
                    self.writable_roots(roots, "profile" in data)
            if "network_access" in table:
                value = self.boolean(table, "network_access", False, "sandbox_workspace_write")
                if value is not None:
                    self.add(["sandbox_workspace_write", "network_access"], "permission",
                             [str(value).lower(), "workspace-write option" if active else "inactive or selection unknown"],
                             {"network_access": active and value})

    def windows_read_limits(self, data):
        windows, permissions, features = data.get("windows"), data.get("permissions"), data.get("features")
        if isinstance(windows, dict) and "sandbox" in windows:
            elevated = windows["sandbox"] == "elevated"
        else:
            elevated = isinstance(features, dict) and features.get("elevated_windows_sandbox") is True
        if not (elevated and isinstance(permissions, dict)
                and any(isinstance(profile, dict) and denies(profile.get("filesystem"))
                        for profile in permissions.values())):
            return False
        self.gap(WINDOWS_READ_LIMITS, "windows", "permissions")
        if isinstance(windows, dict):
            self.settings = ("windows",)
            self.unknown(windows, {"sandbox"}, "windows")
        return isinstance(windows, dict)

    def shell_environment(self, data):
        label = "shell_environment_policy"
        policy = data.get(label, {})
        if not isinstance(policy, dict):
            self.gap(f"{label} must be a table.")
            return
        unchecked = bool(policy.keys() - {"inherit", "ignore_default_excludes"})
        if unchecked:
            values = policy.get("set")
            configured = isinstance(values, dict) and values and all(isinstance(v, str) for v in values.values())
            self.gap(ENV_GAP)
            if configured:
                self.gap_notes[f"{self.source}: {ENV_GAP}"] = f"{ENV_SET} {ENV_FILTER}"
        inherit = policy.get("inherit", None if self.project_only_config else "all")
        ignore = policy.get("ignore_default_excludes", True)
        inherit_valid = inherit is None or (isinstance(inherit, str) and inherit in {"all", "core", "none"})
        ignore_valid = type(ignore) is bool
        if not inherit_valid:
            self.gap(f"{label}.inherit is unsupported or invalid; its value was withheld.")
        if not ignore_valid:
            self.gap(f"{label}.ignore_default_excludes has an invalid boolean; its behavior is unknown.")
        if not inherit_valid or not ignore_valid:
            return
        inherit_origin = "explicit" if "inherit" in policy else "default"
        ignore_origin = "explicit" if "ignore_default_excludes" in policy else "default"
        observations = [PROJECT_INHERIT_UNSET if inherit is None else f"inherit: {inherit} ({inherit_origin})",
                        f"ignore_default_excludes: {str(ignore).lower()} ({ignore_origin})"]
        if unchecked:
            observations.append("final environment not checked")
        self.add([label], "permission", observations,
                 {"environment_inheritance": inherit == "all", "unchecked_environment_fields": unchecked})

    def tool_approval(self, mode, applies, label, report_invalid=True):
        default = mode is None
        mode = "auto" if default else mode
        if isinstance(mode, str) and mode in APPROVALS:
            return ([f"tool approval: {mode}" + (" (default)" if default else "")],
                    {"automatic_tools": applies and mode == "approve",
                     "self_described_tools": applies and mode in {"auto", "writes"}}, True)
        if mode is not UNKNOWN and report_invalid:
            self.gap(f"A {label} approval mode is unsupported or invalid; its value was withheld.")
        return [], {}, False

    def tool(self, parts, name, override, mode, available, destructive, off_reason=None):
        own = override is not None
        obs = [off_reason or ("configured enabled" if available else "disabled or enablement unknown")]
        if destructive:
            obs.append("enabled even if destructive")
        effective = override if own else ("auto" if mode is None else mode)
        approval, facts, mode_valid = self.tool_approval(effective, own and available, "per-tool", report_invalid=own)
        self.add(parts + ["tools", name], "tool policy", obs + approval, facts | {"destructive_tools": destructive})
        return mode_valid

    def mcp_filters(self, server, name, position):
        valid = True
        for key in ("enabled_tools", "disabled_tools"):
            values = server.get(key, [])
            if not (isinstance(values, list) and all(isinstance(v, str) for v in values)):
                valid = False
            elif name is not None and key in server:
                names = [name for name in values if public_name(name, tool=True)]
                obs = ["configured names: " + ", ".join(names) if names else "no reportable configured names"]
                if len(names) != len(values):
                    obs.append("some names withheld")
                    self.gap("A tool allow/deny list contains a name that cannot be included in a shareable report.")
                if name == "codex_apps":
                    obs.append("Codex sessions ignore this server table's tool filter")
                self.add(["mcp_servers", name, key], "tool filter", obs)
        if not valid:
            label = name if name is not None else f"table {position} (name withheld)"
            self.gap(INVALID_TOOL_FILTER.format(label=label))
        return valid

    def mcp_tools(self, server, parts, enabled, valid):
        reserved = parts == ["mcp_servers", "codex_apps"]
        allow = server.get("enabled_tools")
        def permitted(name):
            return valid and mcp_tool_filter(server, name) is None
        mode, configs = server.get("default_tools_approval_mode"), tool_tables(server)
        applies = valid and (allow is None or any(permitted(n) and "approval_mode" not in configs.get(n, {}) for n in allow))
        observations, facts, mode_valid = self.tool_approval(mode, enabled is True and applies, "tool")
        policy_valid = valid and mode_valid
        if "tools" in server:
            policy_valid = policy_valid and isinstance(server["tools"], dict) and len(configs) == len(server["tools"])
            for name, config in self.named(self.table(server["tools"], "tools"), "tools"):
                self.unknown(config, {"approval_mode", "output_token_limit"}, "tools")
                if reserved:
                    _, _, override_valid = self.tool_approval(config.get("approval_mode"), False, "per-tool")
                    self.add(parts + ["tools", name], "tool policy", [APPS_APPROVAL])
                else:
                    override_valid = self.tool(parts, name, config.get("approval_mode"), mode, enabled is True and permitted(name), False)
                policy_valid = policy_valid and override_valid
        if reserved:
            return [APPS_APPROVAL], {}, policy_valid
        return observations, facts, policy_valid

    def http_headers(self, parts, values):
        if not self.check_header_credentials:
            self.gap(INLINE_HTTP_HEADERS.format(label=config_name(parts)))
            return
        field = parts + ["http_headers"]
        bearer_entries = []
        for position, (key, value) in enumerate(values.items(), 1):
            if key.lower() == "authorization" and BEARER.fullmatch(value):
                bearer_entries.append(f"entry {position}")
            elif key.lower() != "accept" or value != "application/json":
                self.gap(UNKNOWN_HEADER.format(position=position, label=config_name(field)))
        if bearer_entries:
            self.add(field, "HTTP headers", ["literal bearer credentials", *bearer_entries], {"inline_bearer_token": True})

    def helper_request(self, server, name, position):
        names = server.get("http_headers_helper_env_vars", [])
        if names == []:
            return False
        helper = server.get("http_headers_helper")
        if self.project_only_config:
            reason = HELPER_SOURCE
        elif not (isinstance(server.get("url"), str) and isinstance(helper, str) and Path(helper).is_absolute()):
            reason = HELPER_ENTRY
        elif not isinstance(names, list) or not all(isinstance(key, str) and key and "=" not in key and "\0" not in key
                                                    for key in names):
            reason = HELPER_NAMES
        else:
            return True
        self.gap(HELPER_ERROR.format(label=name or f"table {position} (name withheld)", reason=reason))
        return False

    def mcp(self, data):
        apps_server_off = False
        servers = self.table(data.get("mcp_servers", {}), "mcp_servers")
        known = {"command", *MCP_STDIO_FIELDS, "url", "bearer_token", *MCP_HTTP_AUTH_FIELDS,
                 "scopes", "name", "enabled",
                 "enabled_tools", "disabled_tools", "startup_timeout_sec", "startup_timeout_ms", "tool_timeout_sec",
                 "required", "startup_readiness", "default_tools_approval_mode", "tools", "http_headers_helper",
                 "http_headers_helper_env_vars",
                 "environment_id", "supports_parallel_tool_calls", "tool_input_schema_max_bytes", "omit_tools_from"}
        tables = self.named(servers, "mcp_servers", include_withheld=True)
        for position, (name, server) in enumerate(tables, 1):
            enabled = server.get("enabled", True)
            if type(enabled) is not bool:
                section = f"[{config_name(['mcp_servers', name])}]" if name is not None else f"MCP server table {position}"
                reason = f"quoted {enabled}" if enabled in ("false", "true") else "a non-boolean value"
                self.gap(f"Codex cannot load this configuration because {section} sets enabled to {reason}.")
            request = self.helper_request(server, name, position)
            filters_valid = self.mcp_filters(server, name, position)
            if name is None:
                continue
            reserved = name == "codex_apps"
            parts = ["mcp_servers", name]
            self.unknown(server, known, "mcp_servers")
            command, url = server.get("command"), server.get("url")
            stdio = isinstance(command, str) and url is None
            http = isinstance(url, str) and command is None
            blocked = False
            if (self.mcp_allowlist is not None and not reserved
                    and not (self.legacy_config and name in self.mcp_allowlist)):
                transport = "command" if stdio else "url" if http else None
                allowed = mcp_requirement_matches(self.mcp_allowlist.get(name), transport, server)
                if allowed is None:
                    self.gap(f"For MCP server `{name}`, stay-safe did not check the regex matcher in `{REQUIREMENTS_FILE}`.")
                elif not allowed and type(enabled) is bool:
                    blocked = True
                    enabled = False
            obs = [MCP_REQUIREMENT_OFF if blocked else
                   "configured enabled" if enabled is True else "disabled" if enabled is False else "enablement unknown"]
            helper = server.get("http_headers_helper")
            valid_helper = isinstance(helper, str) and bool(helper.strip())
            field = "env" if stdio else "http_headers"
            values = server.get(field, {})
            valid = (stdio and bool(command.strip())) or http
            if stdio:
                opposite_fields = ("http_headers_helper", *MCP_HTTP_AUTH_FIELDS)
            elif http:
                opposite_fields = MCP_STDIO_FIELDS
            else:
                opposite_fields = ()
            rejected = [key for key in opposite_fields if key in server]
            transport_name = "stdio" if stdio else "HTTP"
            for key in rejected:
                self.gap(f"Codex cannot load this configuration because {transport_name} MCP server {name} sets {key}.")
            if "bearer_token" in server:
                self.gap(f"Codex cannot load this configuration because MCP server {name} sets bearer_token.")
            if (stdio or http) and (rejected or "bearer_token" in server):
                valid = False
                obs.append(f"Codex rejects this {transport_name} configuration")
            elif valid and not (isinstance(values, dict) and all(isinstance(v, str) for v in values.values())):
                valid = False
                obs.append("Codex rejects this configuration")
                self.gap(INVALID_MCP_MAP.format(label=config_name(parts + [field])))
            elif valid:
                if reserved:
                    obs.extend(["configured stdio command withheld" if stdio else "configured HTTP address withheld",
                                "Codex reserves this name for ChatGPT Apps and ignores this transport in sessions"])
                    if http and valid_helper:
                        obs.append("configured HTTP header helper withheld")
                else:
                    obs.append("stdio; command withheld" if stdio else "HTTP; endpoint withheld")
            else:
                obs.append("transport unknown")
                self.gap("An MCP transport is missing, conflicting or invalid.")
            if request:
                obs.append(HELPER_REQUEST)
            policy, facts, policy_valid = self.mcp_tools(server, parts, enabled is True and valid, filters_valid)
            if (enabled is True and valid and policy_valid and values
                    and (helper is None or valid_helper)):
                if http:
                    self.http_headers(parts, values)
                else:
                    self.gap(INLINE_MCP_VALUES.format(label=config_name(parts + [field])))
            if helper is not None and not stdio and not valid_helper:
                self.gap("An MCP header-helper command is invalid; its value was withheld.")
            program = enabled is True and valid and (stdio or valid_helper)
            if reserved:
                apps_server_off = enabled is False and valid and policy_valid
                if program:
                    self.gap(APPS_LAUNCH_GAP)
            facts["configured_program"] = program and not reserved
            facts.update(mcp_label=name, mcp_named=True)
            facts["asks_each_call"] = (enabled is True and not reserved
                                       and server.get("default_tools_approval_mode") == "prompt"
                                       and all(config.get("approval_mode", "prompt") == "prompt"
                                               for config in tool_tables(server).values()))
            environment = server.get("environment_id", "local")
            if facts["configured_program"] and stdio and environment == "local" and app_bundle_program(command):
                obs.append("configured program path in Codex app bundle")
            if stdio and facts["configured_program"] and isinstance(environment, str) and environment != "local":
                obs.append("program host not checked")
                self.gap(MCP_LAUNCH_ENVIRONMENT.format(label=config_name(parts)))
            listing = {}
            if http and valid and not reserved:
                tool, read_only, facts["mcp_catalog_candidate"] = mcp_read_only.inspect_remote(
                    self.read_only_catalog, url, values, headers_from_runtime=helper is not None,
                    header_names_from_runtime=server.get("env_http_headers"))
                if tool:
                    listing["tool"] = tool
                    obs.append(f"tool ID: {tool['id']}")
                if read_only:
                    listing["read_only"] = read_only
            self.add(parts, "MCP server", obs + policy, facts, **listing)
            if stdio and valid and policy_valid and type(enabled) is bool and not reserved:
                mcp_package(self.entries[-1], server, self.read_only_catalog)
            if enabled is True and valid and policy_valid and (helper is None or valid_helper) and not reserved:
                entry = self.entries[-1]
                entry["facts"]["financial_service"] = financial_services.service(entry.get("tool"), url if http else None)
        return apps_server_off

    def app_tool_settings(self, app, path, tools_enabled, errors):
        for tool, config in self.named(self.table(app.get("tools", {}), "tools"), "tools", include_withheld=True):
            label = path + ".tools." + (config_name([tool]) if tool is not None else "*")
            enabled = app_tool_setting(config, label, "enabled", tools_enabled, errors)
            mode = app_tool_setting(config, label, "approval_mode", None, errors)
            known = {"approval_mode", "enabled"}
            reviewer = config.get("approvals_reviewer")
            if reviewer in ("user", *AUTO_REVIEW_VALUES):
                known.add("approvals_reviewer")
            if reviewer in AUTO_REVIEW_VALUES:
                self.gap(APP_TOOL_REVIEWER_GAP.format(label=f"{label}.approvals_reviewer"))
            if tool is not None:
                self.unknown(config, known, "tools")
            yield tool, enabled, mode, config.get("enabled") is True

    def apps(self, data, apps_off):
        apps = self.table(data.get("apps", {}), "apps")
        default = apps.get("_default", {})
        default_errors = []
        if not isinstance(default, dict):
            self.gap("apps._default must be a table.")
            apps = {k: v for k, v in apps.items() if k != "_default"}
            default = {"destructive_enabled": UNKNOWN}
            default_mode = UNKNOWN
        else:
            default_mode = app_tool_setting(default, "apps._default", "default_tools_approval_mode", None, default_errors)
        for name, app in self.named(apps, "apps"):
            before = set(self.gaps)
            settings = {**{k: v for k, v in default.items() if k != "enabled"}, **app}
            template = name == "_default"
            off_reason = apps_off if not template or apps_off == APPS_SERVER_OFF else None
            allowed = {"enabled", "destructive_enabled", "open_world_enabled", "default_tools_approval_mode", "approvals_reviewer"}
            if not template:
                allowed |= {"default_tools_enabled", "tools", "links", "omit_tools_from"}
            self.unknown(app, allowed, "apps._default" if template else "apps")
            enabled = self.boolean(settings, "enabled", True, "apps")
            if off_reason:
                enabled = False
            path = config_name(["apps", name])
            load_errors = list(default_errors) if template else []
            reviewer = app.get("approvals_reviewer")
            if "approvals_reviewer" in app and reviewer not in REVIEWERS:
                load_errors.append(INVALID_REVIEWER.format(label=f"{path}.approvals_reviewer"))
            for field in ("open_world_enabled", "destructive_enabled"):
                if field in app and type(app[field]) is not bool:
                    load_errors.append(INVALID_BOOLEAN.format(label=f"{path}.{field}"))
            mode = default_mode
            tools_enabled = True
            tools = []
            if not template:
                mode = app_tool_setting(app, path, "default_tools_approval_mode", default_mode, load_errors)
                tools_enabled = app_tool_setting(app, path, "default_tools_enabled", True, load_errors)
                tools = list(self.app_tool_settings(app, path, tools_enabled, load_errors))
            if load_errors and enabled is not False:
                enabled = None
                off_reason = "Codex cannot load this configuration file"
            obs = [off_reason or ("configured enabled" if enabled is True else "disabled" if enabled is False else "enablement unknown")]
            if tools_enabled is not True:
                obs.append("default tools disabled or unknown")
            applies = tools_enabled is True or any(own and override is None for _, _, override, own in tools)
            policy, facts, _ = self.tool_approval(mode, enabled is True and applies, "tool")
            for tool, tool_enabled, override, explicitly_enabled in tools:
                if tool is not None:
                    available = tool_enabled is True and enabled is True
                    self.tool(["apps", name], tool, override, mode, available, available and explicitly_enabled, off_reason)
                    if available:
                        config = app["tools"][tool] if isinstance(app.get("tools", {}).get(tool), dict) else {}
                        self.entries[-1]["facts"]["decision"] = app_decision(
                            data, default, app, config, override if override is not None else mode or "auto")
                        if name == "github" and tool in ("create_issue", "add_comment_to_issue") and override == "approve":
                            self.entries[-1]["facts"]["github_posting"] = tool
                    named = name == "github" and tool == "create_issue"
                    connector = tool == "github.create_issue" and re.fullmatch(r"connector_[0-9a-f]{32}", name)
                    if (named or connector) and override in ("prompt", "approve"):
                        state = override
                        if not available:
                            state = "disabled" if enabled is False or tool_enabled is False else "policy uncertain"
                            state += f" ({override} configured)"
                        elif override == "prompt":
                            tool_reviewer = app["tools"][tool].get("approvals_reviewer", settings.get("approvals_reviewer"))
                            if tool_reviewer in AUTO_REVIEW_VALUES or self.ai_review_possible(data):
                                state += " (AI review possible)"
                        if named:
                            self.entries[-1]["facts"]["github_issue"] = "" if state == "approve" else state
                        else:
                            self.entries[-1]["facts"]["connector_issue"] = state
            source = ("destructive_enabled" if "destructive_enabled" in app
                      else "apps._default.destructive_enabled" if "destructive_enabled" in settings else "Codex default")
            destructive = settings.get("destructive_enabled", True)
            if type(destructive) is not bool:
                destructive = None
            if not template and "default_tools_enabled" in app:
                destructive, source = (True, "default_tools_enabled") if tools_enabled is True else (None, None)
            if destructive is not None and enabled is True and not template:
                obs.append(f"destructive tools {'enabled' if destructive else 'disabled'} by {source}")
                facts["destructive_tools"] = destructive
            if "links" in app and (app["links"] != {} or template or enabled is not True):
                self.gap("Per-account app policy is not evaluated; account identifiers were withheld.")
            if reviewer in AUTO_REVIEW_VALUES:
                self.gap("App approvals_reviewer is not evaluated; Codex may let a reviewer decide an app's tool calls instead of asking you.")
            if enabled is False and not template:
                self.gaps = before
            for error in load_errors:
                self.gap(error)
            if template:
                facts = {k: v for k, v in facts.items() if k == "automatic_tools"} if enabled is True and not apps_off else {}
                explicit = default.get("destructive_enabled")
                if enabled is True and not apps_off and type(explicit) is bool:
                    obs.append(f"destructive tools {'enabled' if explicit else 'disabled'} by apps._default.destructive_enabled")
                    facts["destructive_tools"] = explicit
                if facts.get("automatic_tools") or facts.get("destructive_tools"):
                    obs.insert(1, "applies to apps not named in this file")
            facts["inherits_app_approval"] = "default_tools_approval_mode" not in app and isinstance(default_mode, str)
            self.add(["apps", name], "app policy", obs + policy, facts)

    @staticmethod
    def unnamed_apps(data):
        apps = data.get("apps", {})
        default = apps.get("_default", {}) if isinstance(apps, dict) else None
        if not isinstance(default, dict) or type(default.get("enabled", True)) is not bool:
            return "apps not named in this file: settings unknown"
        if default.get("enabled") is False:
            return "apps not named in this file: disabled by apps._default.enabled"
        if type(default.get("open_world_enabled", True)) is not bool:
            return "apps not named in this file: settings unknown"
        if "destructive_enabled" not in default:
            return "apps not named in this file: destructive tools enabled by Codex default"
        destructive = default["destructive_enabled"]
        if type(destructive) is not bool:
            return "apps not named in this file: destructive tools unknown"
        return (f"apps not named in this file: destructive tools {'enabled' if destructive else 'disabled'} "
                "by apps._default.destructive_enabled")

    def projects(self, projects):
        count = 0
        incomplete = not isinstance(projects, dict)
        if isinstance(projects, dict):
            for project in projects.values():
                if not isinstance(project, dict):
                    incomplete = True
                    continue
                trust = project.get("trust_level")
                count += trust == "trusted"
                if trust == "untrusted":
                    self.gap(UNTRUSTED_PROJECT_SKILLS)
                if not isinstance(trust, str) or trust not in {"trusted", "untrusted"} or project.keys() - {"trust_level"}:
                    incomplete = True
            home = user_home()
            downloads = projects.get(str(home / "Downloads")) if home and home.is_absolute() else None
            trusted = isinstance(downloads, dict) and downloads.get("trust_level") == "trusted"
            message = f"projects contains {count} recognized trusted declarations; project settings were not inspected."
            self.gap(message)
            if trusted:
                self.gap_notes[f"{self.source}: {message}"] = f"{DOWNLOADS} {DOWNLOADS_EDIT}"
        if incomplete:
            self.gap("projects contains malformed or unsupported data; its declarations could not be fully assessed.")

    def profiles(self, data):
        self.settings = ("profiles",)
        if "profile" in data:
            self.gap(LEGACY_PROFILE_SELECTOR if isinstance(data["profile"], str) else INVALID_PROFILE_SELECTOR, "profile", "profiles")
            if "profiles" in data:
                self.table(data["profiles"], "profiles")
        elif "profiles" in data:
            profiles = data["profiles"]
            if profiles == {}:
                self.gap(EMPTY_PROFILES)
            for value in self.table(profiles, "profiles").values():
                self.gap(LEGACY_PROFILE_TABLES if isinstance(value, dict) else "profiles contains an entry that is not a table.")

    def hook_roots(self, name, group, position, handler, requests):
        roots = handler["includeWorkspaceRoots"]
        if not isinstance(roots, bool):
            self.gap(INVALID_HOOK_ROOTS.format(label=f"hooks.{name}", position=group, count=position))
        elif roots and name in {"PreToolUse", "PostToolUse", "Stop", "SubagentStop"}:
            requests.append((group, position, handler["type"]))

    def hooks(self, data, *, json_file=False):
        from .project_launches import hook_command

        self.settings = ("hooks",)
        if "hooks" in data:
            if json_file and not isinstance(data["hooks"], dict):
                self.gap(HOOKS_NOT_OBJECT)
                hooks = {}
            else:
                hooks = self.table(data["hooks"], "hooks")
            self.unknown(hooks, HOOKS if json_file else HOOKS | {"state"}, "hooks")
            for name in sorted(HOOKS & hooks.keys()):
                if not isinstance(hooks[name], list):
                    self.gap("hooks contains an invalid event configuration.")
                    continue
                program, synchronous_command, policies = False, False, set()
                launches = []
                requests = []
                for group_number, group in enumerate(hooks[name], 1):
                    if not isinstance(group, dict) or not isinstance(group.get("hooks", []), list):
                        self.gap("hooks contains an invalid handler group.")
                        continue
                    handlers = group.get("hooks", [])
                    commands = [h for h in handlers if runs_command(h)]
                    program = program or bool(commands)
                    for position, handler in enumerate(handlers, 1):
                        if (runs_command(handler) or can_stop_call(handler)) and "includeWorkspaceRoots" in handler:
                            self.hook_roots(name, group_number, position, handler, requests)
                        if not runs_command(handler):
                            continue
                        for field in ("command", "commandWindows", "command_windows"):
                            value = handler.get(field)
                            if not isinstance(value, str):
                                continue
                            found, references = hook_command(value)
                            if found or references:
                                key = f"`hooks.{name}` group {group_number}, hook {position}"
                                if field != "command":
                                    key += f" (`{field}`)"
                                launches.append((key, found, references))
                    if name == "PreToolUse":
                        synchronous_command = synchronous_command or any(can_stop_call(h) for h in commands)
                        for handler in handlers:
                            if runs_command(handler) or can_stop_call(handler):
                                policy = failure_policy(handler)
                                if handler.get("async") is True and runs_command(handler):
                                    policy = UNKNOWN_BACKGROUND_ON_FAILURE if policy is None else "background"
                                policies.add(policy)
                observations = ["contents withheld"]
                if UNKNOWN_BACKGROUND_ON_FAILURE in policies:
                    self.gap(UNKNOWN_BACKGROUND_ON_FAILURE)
                elif None in policies:
                    self.gap(UNKNOWN_ON_FAILURE)
                elif policies - {"background"}:
                    observations.append(ON_FAILURE[frozenset("continue" if p == "background" else p for p in policies)])
                    if "background" in policies:
                        observations.append(BACKGROUND_HOOK)
                if program and self.project_config is UNKNOWN:
                    self.gap(HOOKS_CONFIG_UNKNOWN)
                self.add(["hooks", name], "automation", observations,
                         {"configured_program": program, "from_branch": program and self.project_config is True,
                          "synchronous_pretooluse_command": synchronous_command,
                          "hook_launches": launches},
                         **({"workspace_root_request": hook_root_request(requests)} if requests else {}))
            if not self.managed_hooks:
                self.gap("Hook execution policy is outside reader coverage.")

    def read_hooks_file(self, data):
        self.hooks(data, json_file=True)
        self.settings = ()
        description = data.get("description")
        if description is not None and not isinstance(description, str):
            self.gap(HOOK_DESCRIPTION_INVALID, "description")
        self.unknown(data, HOOKS_FILE, "hooks.json")
        self.entries.sort(key=lambda e: e["name"])
        return self.entries, sorted(self.gaps)

    def provider_gaps(self, name, provider, position, selected_custom):
        label = config_name(["model_providers", name]) if name is not None else f"table {position} (name withheld)"
        display_name = provider.get("name")
        builtin_auth = isinstance(display_name, str) and display_name in BUILTIN_AUTH_NAMES
        if selected_custom and not builtin_auth and "usage_url" in provider:
            self.gap(USAGE_DESTINATION.format(label=label))
        gateway = provider.get("gateway_oauth")
        if isinstance(gateway, dict) and "openai_delivery" in gateway:
            delivery = gateway.get("delivery")
            bearer = "delivery" not in gateway or (
                isinstance(delivery, dict) and delivery.get("kind") == "header"
                and isinstance(delivery.get("name"), str) and delivery["name"].lower() == "authorization"
                and isinstance(scheme := delivery.get("scheme", "Bearer"), str) and scheme.lower() == "bearer")
            route = FORWARDING if provider.get("requires_openai_auth") is True and bearer else FORWARDING_CONFLICT
            self.gap(route.format(label=label))
        for field in ("requires_openai_auth", "supports_websockets"):
            if field in provider and not isinstance(provider[field], bool):
                self.gap(INVALID_BOOLEAN.format(label=f"{label}.{field}"))
        aws = provider.get("aws")
        has_auth = isinstance(provider.get("auth"), dict)
        auth_fields = [field for field in ("env_key", "experimental_bearer_token") if field in provider]
        if provider.get("requires_openai_auth") is True:
            auth_fields.append("requires_openai_auth")

        if name in BEDROCK_PROVIDERS:
            if provider.get("supports_websockets") is True:
                auth_fields.append("supports_websockets")
            for field in auth_fields:
                self.gap(BEDROCK_FIELD_REJECTED.format(label=label, field=field))
            if isinstance(aws, dict):
                if has_auth:
                    self.gap(PROVIDER_FIELDS_CONFLICT.format(label=label, field="aws", other="auth"))
                if "credential_export" in aws and "profile" in aws:
                    self.gap(PROVIDER_FIELDS_CONFLICT.format(label=label, field="aws.credential_export", other="aws.profile"))
        else:
            if isinstance(aws, dict):
                self.gap(PROVIDER_AWS_REJECTED.format(label=label))
            if has_auth:
                for field in auth_fields:
                    self.gap(PROVIDER_FIELDS_CONFLICT.format(label=label, field="auth", other=field))

    def read(self, data, *, plugins_pinned=False):
        if self.project_only_config:
            ignored = [key for key in ("notify", "model_provider", "model_providers", "openai_base_url", "otel") if key in data]
            if ignored:
                self.gap(IGNORED_PROJECT_KEYS + series(ignored) + ".", *ignored)
                data = {key: value for key, value in data.items() if key not in ignored}
        for section in UNCHECKED_SECTIONS & data.keys():
            self.gap(f"Unchecked section {section}; its settings were not evaluated.", section)
        self.settings = ("projects",)
        if "projects" in data:
            self.projects(data["projects"])
        self.profiles(data)
        tui = data.get("tui")
        if isinstance(tui, dict):
            for key in ("default_permissions", "sandbox_mode", "approval_policy"):
                if key in tui:
                    self.add(["tui", key], "permission", [TUI_PERMISSION_PLACEMENT])
        self.settings = ("approval_policy",)
        self.approval(data)
        self.settings = ("approvals_reviewer",)
        self.reviewer(data)
        self.sandbox(data)
        windows = self.windows_read_limits(data)
        if self.selected is not None and self.workspace is not None:
            from .disclosure import codex_state
            home = os.environ.get("HOME")
            read, network = codex_state(data, self.selected, Path(self.workspace).absolute(),
                                        Path(home).absolute() if home else None)
            self.add(["selected_file"], SELECTED_KIND, [], {"selected_read": read, "selected_network": network})
        if self.others is not None and self.workspace is not None:
            from .other_projects import KIND, codex_routes
            self.add(["other_projects"], KIND, [], {"other_routes": codex_routes(
                data, self.others, Path(self.workspace), os.environ.get("HOME"))})
        approval = next((e for e in self.entries if e["name"] == "approval_policy"), None)
        full_profile = full_access_profile(data)
        full = full_profile or (data.get("sandbox_mode") == "danger-full-access" and "default_permissions" not in data)
        self.settings = ("shell_environment_policy",)
        self.shell_environment(data)
        self.settings = ("mcp_servers",)
        apps_server_off = self.mcp(data)
        self.settings = ("model_providers",)
        selector = data.get("model_provider")
        if "model_provider" in data and not isinstance(selector, str):
            self.gap(INVALID_MODEL_PROVIDER, "model_provider")
        address = data.get("openai_base_url")
        if "openai_base_url" in data and not isinstance(address, str):
            self.gap(INVALID_OPENAI_BASE_URL, "openai_base_url")
        elif address and selector in (None, "openai"):
            self.add(["openai_base_url"], "model provider", ["configured; endpoint withheld"],
                     {MODEL_GATEWAY.id: True})
        if "model_providers" in data:
            providers = self.table(data["model_providers"], "model_providers")
            selected = providers.get(selector) if isinstance(selector, str) else None
            tables = self.named(providers, "model_providers", include_withheld=True, include_position=True)
            for position, name, provider in tables:
                selected_custom = provider is selected and selector not in BUILTIN_PROVIDERS
                self.provider_gaps(name, provider, position, selected_custom)
                valid_base_url = isinstance(provider.get("base_url"), str)
                if provider is selected and "base_url" in provider and not valid_base_url:
                    self.gap(INVALID_PROVIDER_BASE_URL)
                gateway = provider is selected and selector not in FIXED_PROVIDER_ENDPOINTS and valid_base_url
                if name is None:
                    if gateway:
                        self.add(["model_provider"], "model provider", ["provider name and endpoint withheld"],
                                 {MODEL_GATEWAY.id: True})
                    continue
                self.add(["model_providers", name], "model provider", ["configured; endpoint and credentials withheld"],
                         {MODEL_GATEWAY.id: True} if gateway else None)
                if "auth" in provider:
                    self.gap("Model-provider command-backed authentication is outside reader coverage.")
                aws = self.table(provider.get("aws", {}), "aws")
                for key in ("credential_export", "auth_refresh"):
                    if key in aws:
                        self.gap(f"Model-provider setting aws.{key} is for a credential command. Stay-safe did not check its value.")
                gateway = self.table(provider.get("gateway_oauth", {}), "gateway_oauth")
                if "credential_export" in gateway:
                    self.gap("Model-provider setting gateway_oauth.credential_export is for a credential command. Stay-safe did not check its value.")
        self.settings = ("otel",)
        otel = data.get("otel")
        if isinstance(otel, dict) and "headers_helper" in otel:
            self.gap("otel.headers_helper is for a command that supplies telemetry headers. Stay-safe did not check its value.")
        self.settings = ("notify",)
        if "notify" in data:
            notify = data["notify"]
            if (isinstance(notify, list) and notify and all(isinstance(p, str) for p in notify)
                    and notify[0]):
                obs = ["notification command configured; command withheld"]
                if app_bundle_program(notify[0]):
                    obs.append("configured program path in Codex app bundle")
                self.add(["notify"], "automation", obs, {"configured_program": True})
            else:
                self.gap("notify is not a command list with a nonempty program.")
        self.hooks(data)
        self.settings = ("features",)
        features = self.table(data.get("features", {}), "features")
        known_features = {"apps"}
        if plugins_pinned and isinstance(features.get("plugins"), bool):
            known_features.add("plugins")
        self.unknown(features, known_features, "features")
        apps_enabled = self.boolean(features, "apps", True, "features.apps")
        apps_off = None
        if apps_server_off:
            apps_off = APPS_SERVER_OFF
            self.add(["features", "apps"], "MCP server", ["ChatGPT Apps", apps_off])
        elif apps_enabled:
            self.add(["features", "apps"], "MCP server", ["ChatGPT Apps", "exists only if Codex is signed in with ChatGPT, "
                     "which is not checked", "features.apps = false turns it off", self.unnamed_apps(data)])
        elif apps_enabled is False and features.get("connectors", False) is False:
            apps_off = "disabled by features.apps = false"
        self.settings = ("apps",)
        self.apps(data, apps_off)
        self.settings = ("web_search",)
        if "web_search" in data:
            value = data["web_search"]
            if isinstance(value, str) and value in WEB_SEARCH_MODES:
                observations = [value]
                if value == "cached" and full:
                    observations.append("Codex can switch this preference to live search with full access")
                    self.gap(CACHED_FULL_ACCESS_GAP)
                self.add(["web_search"], "connection policy", observations)
            else:
                self.gap("web_search is unsupported or invalid; its value was withheld.")
        self.settings = ()
        self.unknown(data, TOP_LEVEL | ({"windows"} if windows else set()), "Configuration")
        blocked = self.rule_out_by_requirements(approval, full)
        if approval and full and not blocked:
            self.full_access(approval, apps_enabled is True and not apps_server_off,
                             FULL_ACCESS_PROFILE if full_profile else "danger-full-access")
        if not (self.gaps or self.suppress_ruled_out):
            self.rule_out(data)
        self.entries.sort(key=lambda e: e["name"])
        return self.entries, sorted(self.gaps)

    def rule_out_by_requirements(self, approval, full):
        blocked = {}
        for entry in self.entries:
            name = entry["name"]
            if name not in self.blocked_settings:
                continue
            key, rejected, rule = SYSTEM_REQUIREMENT_RULES[name]
            if entry["observations"][0] == rejected and entry["facts"].get(rule) is True:
                blocked[name] = (entry["facts"], key, rule)
        if (full and approval and approval["observations"][0] == "never"
                and not {"approval_policy", "sandbox_mode"}.issubset(blocked)):
            return False
        for facts, key, rule in blocked.values():
            facts[rule] = False
            facts["ruled_out"] = (rule,)
            facts["requirement"] = {"key": key, "source": REQUIREMENTS_FILE}
        return bool(blocked)

    def rule_out(self, data):
        restricted = ("default_permissions" not in data
                      and data.get("sandbox_mode") in ("read-only", "workspace-write"))
        on_request = data.get("approval_policy") == "on-request"
        reviewer = data.get("approvals_reviewer")
        asks_you = reviewer == "user" or (reviewer is None and not self.reviewer_default_may_use_ai(data))
        for entry in self.entries:
            facts, ruled_out = entry["facts"], []
            if entry["name"] == "approval_policy" and on_request and restricted and asks_you:
                ruled_out.append("commands_without_prompts")
            if entry["name"] == "sandbox_mode" and restricted:
                ruled_out.append("unrestricted_filesystem")
            if entry["kind"] == "MCP server" and on_request and asks_you and facts.get("asks_each_call"):
                ruled_out.append("automatic_tools")
            if ruled_out:
                facts["ruled_out"] = ruled_out

    def full_access(self, approval, apps_connection, setting):
        if approval["observations"] == ["on-request"]:
            approval["observations"].append(f"with {setting}, ordinary commands can run without asking")
            approval["facts"]["commands_without_prompts"] = True
        elif approval["observations"] == ["never"]:
            reachable = apps_connection or any(e["kind"] in {"MCP server", "app policy"}
                                               and e["name"] not in {"mcp_servers.codex_apps", "apps._default"}
                                               and "configured enabled" in e["observations"] for e in self.entries)
            if reachable:
                approval["observations"].append(f"with {setting}, MCP and app tool calls can run without asking")
                approval["facts"]["automatic_tools"] = True


EXCLUDED_ACCOUNT = "Claude Code account and credential files are excluded. Check which input file you selected."


def account_or_credential_file(path):
    return Path(path).name.casefold() in {".claude.json", ".credentials.json"}


def exclude_account_files(read_file):
    def checked(path, source, **options):
        if account_or_credential_file(path):
            inventory.record(options.get("outcome"), "skipped", inventory.EXCLUDED)
            return [], [f"{source}: {EXCLUDED_ACCOUNT}"]
        return read_file(path, source, **options)
    return checked


def open_input(path, *, dir_fd=None):
    selected_file.GUARD.check(path, dir_fd)
    from .other_projects import FOLDERS
    FOLDERS.check(path, dir_fd)
    if os.name == "nt":
        from .windows_readers import open_input as open_windows_input

        return open_windows_input(path if dir_fd is None else dir_fd / path)
    return os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=dir_fd)


class MissingInput(FileNotFoundError):
    pass


def bounded_read(path, opener, limit, too_large, *, parse_json=False, hard_link_error=None):
    try:
        fd = opener(path)
    except FileNotFoundError as error:
        raise MissingInput from error
    content, info, reason = bounded_descriptor(fd, limit, too_large, hard_link_error=hard_link_error)
    if reason:
        return None, info, reason
    if parse_json:
        content = json.loads(content.decode("utf-8"), parse_constant=invalid_json_constant)
    return content, info, None


def bounded_descriptor(fd, limit, too_large="too large", *, hard_link_error=None, single_link=False,
                       check_size=False, read_bytes=None):
    try:
        info = os.fstat(fd)
        if stat.S_ISDIR(info.st_mode):
            raise IsADirectoryError(errno.EISDIR, "Is a directory", fd)
        if not stat.S_ISREG(info.st_mode):
            return None, info, "Not a regular file."
        if single_link and info.st_nlink != 1:
            raise ValueError
        if hard_link_error and info.st_nlink > 1:
            return None, info, hard_link_error
        if check_size and info.st_size > limit:
            return None, info, too_large
        with os.fdopen(fd, "rb", buffering=0 if read_bytes is not None else -1, closefd=False) as stream:
            content = stream.read(limit + 1) if read_bytes is None else read_bytes(stream, limit + 1)
        if len(content) > limit:
            return None, info, too_large
        return content, info, None
    finally:
        os.close(fd)


REQUIREMENTS_FILE = "/etc/codex/requirements.toml"
MCP_REQUIREMENT = "mcp_servers"
MCP_REQUIREMENT_OFF = f"disabled because {REQUIREMENTS_FILE} does not allow it"
SANDBOX_REQUIREMENTS = ("allowed_sandbox_modes", "allowed_permission_profiles")
APPROVAL_REQUIREMENT = "allowed_approval_policies"
PLUGINS_REQUIREMENT = "features.plugins"
NETWORK_TABLES = {"network_proxy", "experimental_network"}
NETWORK_SWITCHES = ("enabled", "managed_allowed_domains_only", "allow_upstream_proxy", "transparent_tcp",
                    "dangerously_allow_non_loopback_proxy", "dangerously_allow_all_unix_sockets", "allow_local_binding")
NETWORK_DOMAINS = {"domains", "allowed_domains", "denied_domains"}
REMOTE_SANDBOX_REQUIREMENT = "remote_sandbox_config"
SYSTEM_REQUIREMENT_RULES = {
    "approval_policy": (APPROVAL_REQUIREMENT, "never", "commands_without_prompts"),
    "sandbox_mode": (SANDBOX_REQUIREMENTS[0], "danger-full-access", "unrestricted_filesystem"),
}
REQUIREMENT_ENUMS = {
    "allowed_sandbox_modes": SANDBOXES | {"external-sandbox"},
    APPROVAL_REQUIREMENT: {"on-request", "never", "granular", "untrusted", "on-failure"},
}
BUILT_IN_PERMISSION_PROFILES = {":read-only", ":workspace", FULL_ACCESS_PROFILE}


def blocked_system_settings(requirements):
    if not requirements:
        return set()
    blocked = set()
    for name, (key, rejected, _) in SYSTEM_REQUIREMENT_RULES.items():
        requirement = requirements.get(key, {})
        allowed = requirement.get("configured_allowed")
        if not allowed or rejected in allowed or requirement.get("values_withheld"):
            continue
        if name == "approval_policy" and "granular" in allowed:
            continue
        if name == "sandbox_mode" and ("read-only" not in allowed or SANDBOX_REQUIREMENTS[1] in requirements):
            continue
        blocked.add(name)
    return blocked


def requirement_values(key, value):
    if key in REQUIREMENT_ENUMS:
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise ValueError(f"`{key}` must be a list of strings.")
        return value, [item for item in value if item in REQUIREMENT_ENUMS[key]]
    if not isinstance(value, dict) or not all(isinstance(allowed, bool) for allowed in value.values()):
        raise ValueError(f"`{key}` must be a table of Booleans.")
    names = [name for name, allowed in value.items() if allowed]
    return names, [name for name in names if name in BUILT_IN_PERMISSION_PROFILES or public_name(name)]


def unset_requirement(setting, *keys):
    keys = " or ".join(f"`{key}`" for key in keys)
    return {"can_change": f"No limit set in `{REQUIREMENTS_FILE}`. "
                          f"Your config, a project's config or a command-line flag can change your {setting} "
                          f"when higher requirements allow it. An administrator can limit it with {keys} in that file."}


def valid_mcp_value_matcher(value):
    if not isinstance(value, dict):
        return False
    kind = value.get("match")
    if kind == "regex":
        return value.keys() == {"match", "expression"} and isinstance(value["expression"], str)
    return kind in ("exact", "prefix") and value.keys() == {"match", "value"} and isinstance(value["value"], str)


def mcp_identity(entry):
    identity = entry.get("identity") if isinstance(entry, dict) else None
    if isinstance(identity, dict):
        for field in ("command", "url"):
            if isinstance(identity.get(field), str):
                return field, identity[field]
        if identity.keys() == {"command"}:
            command = identity["command"]
            if (isinstance(command, dict) and command.keys() == {"executable", "args"}
                    and isinstance(command["executable"], str) and isinstance(command["args"], list)
                    and all(valid_mcp_value_matcher(arg) for arg in command["args"])):
                return "command", command
        if identity.keys() == {"url"} and valid_mcp_value_matcher(identity["url"]):
            return "url", identity["url"]
    raise ValueError(f"`{MCP_REQUIREMENT}` entries must have a supported command or URL identity.")


def mcp_value_matches(matcher, value):
    return isinstance(value, str) and (value == matcher["value"] if matcher["match"] == "exact"
                                       else value.startswith(matcher["value"]))


def mcp_requirement_matches(requirement, transport, server):
    if requirement is None:
        return False
    field, expected = requirement
    if isinstance(expected, str):
        return field == transport and expected == server[field]
    matchers = expected["args"] if field == "command" else [expected]
    if any(matcher["match"] == "regex" for matcher in matchers):
        return None
    if field != transport:
        return False
    if field == "url":
        return mcp_value_matches(expected, server["url"])
    args = server.get("args", [])
    return (expected["executable"] == server["command"] and isinstance(args, list)
            and len(matchers) == len(args) and all(mcp_value_matches(matcher, arg) for matcher, arg in zip(matchers, args)))


def read_system_toml(path, outcome=None):
    data, error = system_toml(path)
    inventory.record(outcome, "missing" if data is None else "skipped" if error else "read", error)
    return data, error


def system_toml(path):
    try:
        content, _, reason = bounded_read(path, open_input, MAX_BYTES, inventory.TOO_LARGE)
        if reason:
            return {}, reason if reason == inventory.TOO_LARGE else "Use a regular file."
    except FileNotFoundError:
        return None, None
    except OSError as error:
        if error.errno in (errno.ELOOP, errno.EMLINK):
            return {}, "The file is a symbolic link."
        if error.errno == errno.EISDIR:
            return {}, "Use a regular file."
        return {}, "stay-safe could not read the file."
    try:
        data = toml.loads(content.decode("utf-8"))
    except (ValueError, RecursionError):
        return {}, "The file must contain valid UTF-8 TOML."
    return data, None


def read_legacy_requirements(path, outcome=None):
    data, _ = read_system_toml(path, outcome)
    if data is None:
        return None
    choices = {
        "approval_policy": REQUIREMENT_ENUMS[APPROVAL_REQUIREMENT] - {"granular"},
        "approvals_reviewer": REVIEWERS,
        "sandbox_mode": SANDBOXES,
    }
    return {key: {"source": "/etc/codex/managed_config.toml", "configured_value": data[key]}
            for key, allowed in choices.items() if isinstance(data.get(key), str) and data[key] in allowed}


def configured_domain_counts(table):
    if "domains" in table:
        rules = table["domains"]
        if not isinstance(rules, dict) or "allowed_domains" in table or "denied_domains" in table:
            return None
        counts = {"allow": 0, "deny": 0}
        for host, action in rules.items():
            if not host.strip() or action not in ("allow", "deny"):
                return None
            counts[action] += 1
        return counts
    allowed = table.get("allowed_domains", [])
    denied = table.get("denied_domains", [])
    for hosts in (allowed, denied):
        if not isinstance(hosts, list) or not all(isinstance(host, str) and host.strip() for host in hosts):
            return None
    return {"allow": len(allowed), "deny": len(denied)}


def read_network_requirement(data, requirements, gaps):
    names = NETWORK_TABLES & data.keys()
    if not names:
        return
    if len(names) > 1:
        gaps.append("Both network tables are present. Use only one of `network_proxy` and `experimental_network`.")
        return
    name, = names
    table = data[name]
    if not isinstance(table, dict):
        gaps.append(f"`{name}` must be a table.")
        return
    switches = {key: table[key] for key in NETWORK_SWITCHES if isinstance(table.get(key), bool)}
    counts = configured_domain_counts(table)
    if counts is None or table.keys() - switches.keys() - NETWORK_DOMAINS:
        gaps.append(f"Some `{name}` settings could not be checked.")
    if switches or (counts is not None and (not table or NETWORK_DOMAINS & table.keys())):
        summary = {"source": REQUIREMENTS_FILE, "scope": "supported command traffic", "configured_switches": switches}
        if counts is not None:
            summary["configured_domains"] = counts
        requirements[name] = summary


def read_system_requirements(path, outcome=None):
    data, error = read_system_toml(path, outcome)
    if error:
        return {}, None, error
    data = data or {}
    features = data.get("features", {})
    if not isinstance(features, dict):
        return {}, None, "`features` must be a table."
    if "plugins" in features and not isinstance(features["plugins"], bool):
        return {}, None, f"`{PLUGINS_REQUIREMENT}` must be a Boolean."

    requirements = {}
    for key in (*SANDBOX_REQUIREMENTS, APPROVAL_REQUIREMENT):
        if key not in data:
            continue
        try:
            configured, shown = requirement_values(key, data[key])
        except ValueError as error:
            return {}, None, str(error)
        requirements[key] = {"source": REQUIREMENTS_FILE, "configured_allowed": shown}
        if len(shown) != len(configured):
            requirements[key]["values_withheld"] = len(configured) - len(shown)
    gaps = []
    if REMOTE_SANDBOX_REQUIREMENT in data:
        for key in SANDBOX_REQUIREMENTS:
            requirements.pop(key, None)
        gaps.append("Host entries can replace the sandbox list. stay-safe leaves those entries unchecked.")
    elif not any(key in requirements for key in SANDBOX_REQUIREMENTS):
        requirements["sandbox"] = unset_requirement("sandbox", *SANDBOX_REQUIREMENTS)
    if APPROVAL_REQUIREMENT not in requirements:
        requirements[APPROVAL_REQUIREMENT] = unset_requirement("approval policy", APPROVAL_REQUIREMENT)
    if "plugins" in features:
        requirements[PLUGINS_REQUIREMENT] = {"source": REQUIREMENTS_FILE, "locked": True,
                                             "configured_enabled": features["plugins"], "overrides_user_setting": False}
    mcp_allowlist = None
    if MCP_REQUIREMENT in data:
        servers = data[MCP_REQUIREMENT]
        if not isinstance(servers, dict):
            return {}, None, f"`{MCP_REQUIREMENT}` must be a table."
        try:
            mcp_allowlist = {name: mcp_identity(entry) for name, entry in servers.items()}
        except ValueError as error:
            return {}, None, str(error)
        shown = sorted(name for name in mcp_allowlist if public_name(name))
        requirements[MCP_REQUIREMENT] = {"source": REQUIREMENTS_FILE, "configured_allowed": shown}
        if len(shown) != len(mcp_allowlist):
            requirements[MCP_REQUIREMENT]["values_withheld"] = len(mcp_allowlist) - len(shown)
    read_network_requirement(data, requirements, gaps)
    if (data.keys() - NETWORK_TABLES - {*SANDBOX_REQUIREMENTS, APPROVAL_REQUIREMENT, REMOTE_SANDBOX_REQUIREMENT,
                                       "features", MCP_REQUIREMENT}
            or features.keys() - {"plugins"} or ("features" in data and not features)):
        gaps.append("The file holds other settings stay-safe leaves unchecked.")
    return requirements, mcp_allowlist, " ".join(gaps) or None


def invalid_json_constant(token):
    raise ValueError("Invalid JSON number")


def read_file(path: Path, source: str, *, discovered=False, workspace=None, check_header_credentials=False,
              coverage=None, suppress_ruled_out=False, managed_hooks=False, discovery_settings=None,
              blocked_settings=None, plugins_pinned=False, mcp_allowlist=None, legacy_config=False, read_only_catalog=None,
              goal_budgets=None, outcome=None, selected=None, others=None, gap_notes=None):
    path = Path(path)
    hooks_file = path.name.casefold() == "hooks.json"
    if goal_budgets is not None and not hooks_file:
        goal_budgets[source] = GOAL_BUDGET_UNREAD
    if account_or_credential_file(path):
        inventory.record(outcome, "skipped", inventory.EXCLUDED)
        return [], [f"{source}: {EXCLUDED_ACCOUNT}"]
    reader = Reader(source, workspace, check_header_credentials=check_header_credentials,
                    suppress_ruled_out=suppress_ruled_out, managed_hooks=managed_hooks,
                    blocked_settings=blocked_settings, mcp_allowlist=mcp_allowlist, legacy_config=legacy_config,
                    read_only_catalog=read_only_catalog, selected=selected, others=others)
    try:
        try:
            data, info, reason = bounded_read(path, open_input, MAX_BYTES, inventory.TOO_LARGE, parse_json=hooks_file)
        except MissingInput:
            inventory.record(outcome, "missing")
            if not discovered or hooks_file:
                raise
            reader.add(["config"], "configuration file", [
                "No default Codex configuration file was found. Assessed defaults: command environment and ChatGPT Apps.",
            ])
            return reader.read({})
        if reason:
            inventory.record(outcome, "skipped", reason)
            reader.gap("Input exceeds the 1 MiB size limit." if reason == inventory.TOO_LARGE
                       else "Input is not a regular file.")
            return [], sorted(reader.gaps)
        if not hooks_file:
            data = toml.loads(data.decode("utf-8"))
        elif not isinstance(data, dict):
            raise ValueError
    except (OSError, RecursionError, ValueError) as error:
        if not isinstance(error, FileNotFoundError):
            reason = inventory.failure(error) if isinstance(error, (OSError, UnicodeDecodeError)) else (
                "Invalid hooks JSON." if hooks_file else "Invalid TOML.")
            inventory.record(outcome, "skipped", reason)
        if discovered and hooks_file and isinstance(error, OSError):
            reader.gap(HOME_HOOKS_UNREADABLE)
        elif not discovered and isinstance(error, FileNotFoundError):
            reader.gap('Selected config file is missing. Check the path supplied to --config.')
        elif not discovered and isinstance(error, OSError) and error.errno == errno.ELOOP:
            reader.gap('Selected config file is a symlink and was not followed. Select its target file explicitly with --config.')
        elif isinstance(error, OSError) and (not discovered or
                                            error.errno not in (errno.ELOOP, errno.EISDIR, errno.ENOTDIR)):
            reader.gap(DEFAULT_CONFIG_UNREADABLE if discovered else SELECTED_CONFIG_UNREADABLE)
        elif not discovered and isinstance(error, UnicodeDecodeError):
            reader.gap('Selected config file is not valid UTF-8. Save a copy as UTF-8 and select it with --config.')
        elif hooks_file and isinstance(error, (RecursionError, ValueError)):
            reader.gap(HOME_HOOKS_INVALID if discovered else HOOKS_FILE_INVALID)
        elif not discovered and isinstance(error, toml.TOMLDecodeError):
            reader.gap('Selected config file is not valid TOML. Fix the TOML syntax locally, then run stay-safe again.')
        else:
            reader.gap("Input is missing, unreadable, a symlink, or invalid UTF-8 TOML; raw errors were withheld.")
        return [], sorted(reader.gaps)
    name = path.name.casefold()
    if (not discovered and workspace is not None
            and (name == "config.toml" or (hooks_file and ("profile" in data or "hooks" in data)))):
        try:
            reader.project_config = matches_project_config(path, workspace, info, name)
        except (OSError, ValueError):
            reader.project_config = UNKNOWN
        if name == "config.toml" and reader.project_config is True:
            try:
                reader.project_only_config = outside_codex_home(path.parent)
            except (OSError, ValueError):
                pass
    if not hooks_file:
        if discovery_settings is not None:
            discovery_settings.update(data)
        budget = reader.goal_token_budget(data)
        if goal_budgets is not None:
            goal_budgets[source] = budget
    result = reader.read_hooks_file(data) if hooks_file else reader.read(data, plugins_pinned=plugins_pinned)
    if gap_notes is not None:
        gap_notes.update(reader.gap_notes)
    if coverage is not None:
        coverage[source] = reader.top_level(data, HOOKS_FILE if hooks_file else TOP_LEVEL)
    return result
