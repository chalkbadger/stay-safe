import json
import re

from stay_safe.report import inspect
from tests.support import FIRST, SECOND, ConfigCase, ROOT, closing_line, finding_items, run_checkout

COMPLETE = 'approval_policy = "on-request"\napprovals_reviewer = "user"\nsandbox_mode = "read-only"\n'

BASE = 'approval_policy="on-request"\napprovals_reviewer="user"\nsandbox_mode="read-only"\n[features]\napps=false\n[shell_environment_policy]\ninherit="core"\n'
SERVER = '[mcp_servers.node_repl]\ncommand="{}"\nargs=["private-argument"]\n'
BUNDLE = '/Applications/Codex.app/Contents/Resources/private-program'
NOTIFY = 'notify=["/private/notification-helper"]\n'


class KeepOrChangeCase(ConfigCase):
    def codex(self, text, **options):
        return inspect([self.config(text)], **options)


CLAUDE_ADVICE_SETTINGS = ('{"permissions": {"defaultMode": "bypassPermissions", "allow": ["Bash(*)", "Bash(git push:*)", '
            '"WebFetch(domain:seed-host.example)"]}, "sandbox": {"enabled": false}}')


def without_fallback(risks):
    return [risk for risk in risks if risk["rule"] != "sandbox_fallback"]


def without_read_risks(risks):
    return [risk for risk in without_fallback(risks) if risk["rule"] != "unsandboxed_reads"]


HOOK = {"SessionStart": [{"hooks": [{"type": "command", "command": "seed-hook-command --token sk-seed"}]}]}
DECIDES = "can approve or change tool calls"
PRE_TOOL_DECIDES = "can block, change or approve tool calls"
EFFECTS = {"Stop": "can block stopping and keep Claude working", "SubagentStop": "can block the subagent from stopping",
           "TeammateIdle": "can keep the teammate working", "TaskCompleted": "can keep the task open",
           "TaskCreated": "can cancel the task"}
NEVER = "never runs: if is set on an event without tool calls"
MCP = "MCP tool hook; server and tool withheld"
UNKNOWN = ("hooks contains an event Claude Code doesn't document; its name was withheld and its hooks were not "
           "evaluated.")
EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PermissionRequest", "PostToolUse", "PostToolBatch",
          "SubagentStart", "SubagentStop", "TaskCreated", "TaskCompleted", "Stop", "SessionEnd")


def read_file(*args, **kwargs):
    from stay_safe import claude
    return claude.read_file(*args, **kwargs)


class ClaudeProgramSettingsCase(ConfigCase):
    def read(self, settings, scope=None):
        path = self.config(json.dumps(settings), "settings.json")
        return read_file(path, "settings-1", **({"scope": scope} if scope else {}))

    def hooks(self, entries):
        return {entry["name"]: (entry["observations"],
                                entry["facts"].get("configured_program", entry["facts"].get("network_access")))
                for entry in entries if entry["kind"] == "hook"}


BACKING = {
    "human reviewer": [("approvals_reviewer", "user")],
    "approval never": [("approval_policy", "never")],
    "approval on-request": [("approval_policy", "on-request")],
    "sandbox workspace-write": [("sandbox_mode", "workspace-write")],
    "sandbox read-only": [("sandbox_mode", "read-only")],
    "required approval policies": [("allowed_approval_policies", "configured list")],
    "required sandbox modes": [("allowed_sandbox_modes", "configured list")],
    "server writes": [("mcp_servers.*.default_tools_approval_mode", "writes")],
    "server prompt": [("mcp_servers.*.default_tools_approval_mode", "prompt")],
    "server enabled_tools": [("mcp_servers.*.enabled_tools", "named allowlist")],
    "server tool approve": [("mcp_servers.*.tools.*.approval_mode", "approve")],
    "server off": [("mcp_servers.*.enabled", "false")],
    "app writes": [("apps.*.default_tools_approval_mode", "writes inherited from _default"),
                   ("mcp_servers.*.default_tools_approval_mode", "writes")],
    "app prompt": [("mcp_servers.*.default_tools_approval_mode", "prompt")],
    "app tool approve": [("apps.*.tools.*.approval_mode", "approve")],
    "app destructive off": [("apps.*.destructive_enabled", "false inherited from _default")],
    "app default tools": [("apps.*.default_tools_enabled", "true")],
    "app off": [("apps.*.enabled", "false")],
    "app tool off": [("apps.*.tools.*.enabled", "false")],
    "inherit core": [("shell_environment_policy.inherit", "core")],
    "inherit none": [("shell_environment_policy.inherit", "none")],
    "network off": [("sandbox_workspace_write.network_access", "false")],
    "writable roots": [("sandbox_workspace_write.writable_roots", "paths under workspace-write")],
    "hook block": [("hooks.PreToolUse", "command or MCP tool handler with onFailure block")],
    "hook terminal scope": [("hooks.PreToolUse", "command or MCP tool handler with onFailure unset or continue")],
}
CONFIRMED = {"documented", "documented in source"}
WHAT_TO_DO_SETTINGS = {
    ("approvals_reviewer", 1): {'approvals_reviewer = "user"': "human reviewer"},
    ("approval_policy", 1): {'approvals_reviewer = "user"': "human reviewer",
                             'approval_policy = "on-request"': "approval on-request",
                             "allowed_approval_policies": "required approval policies",
                             'sandbox_mode = "workspace-write"': "sandbox workspace-write",
                             'sandbox_mode = "read-only"': "sandbox read-only", "writable_roots": "writable roots"},
    ("sandbox_mode", 1): {'sandbox_mode = "workspace-write"': "sandbox workspace-write",
                          "allowed_sandbox_modes": "required sandbox modes",
                          'sandbox_mode = "read-only"': "sandbox read-only", "--sandbox read-only": "sandbox read-only",
                          "writable_roots": "writable roots"},
    ("mcp_servers", 2): {'default_tools_approval_mode = "writes"': "server writes",
                         'default_tools_approval_mode = "prompt"': "server prompt",
                         'approval_policy = "never"': "approval never", "enabled_tools": "server enabled_tools",
                         'approval_mode = "approve"': "server tool approve", "enabled = false": "server off"},
    ("mcp_servers", 4): {'approval_mode = "prompt"': "server prompt", 'approval_policy = "never"': "approval never"},
    ("apps", 2): {'default_tools_approval_mode = "writes"': "app writes",
                  'default_tools_approval_mode = "prompt"': "app prompt",
                  'approval_policy = "never"': "approval never", 'approval_mode = "approve"': "app tool approve",
                  "destructive_enabled = false": "app destructive off", "default_tools_enabled": "app default tools",
                  "enabled = false": "app off"},
    ("apps", 4): {'approval_mode = "prompt"': "app prompt", 'approval_policy = "never"': "approval never",
                  "enabled = false": "app tool off"},
    ("shell_environment_policy", 1): {'inherit = "core"': "inherit core", 'inherit = "none"': "inherit none"},
    ("sandbox_workspace_write", 2): {"network_access = false": "network off"},
    ("hooks", 2): {'onFailure = "block"': "hook block", "onFailure": "hook block", '"block"': "hook block",
                   "PreToolUse": "hook terminal scope"},
}
NOT_SETTINGS = {"HOME", "PATH", "set", "pattern", '["git", "status"]', '["git"]', "notify",
                "default_permissions", "sandbox_mode", '"permissionDecision": "ask"', "/etc/codex/requirements.toml"}


def passed(label):
    return f"`<{label}>`"


FILE = WHERE = passed("config-1")
SHOW = "; show only what you change."
TOP = "near the top of the file, before any `[section]`"
PLACEHOLDERS = ("`<config-1>` and similar labels stand for a file you passed with `--config` or `--rules`; put its "
                "path in before you paste. ")
NOTE = ("*Before you change anything:* {placeholders}Codex reads the whole file to edit it. The app, profiles and flags "
        "such as `--ask-for-approval`, `--sandbox`, `--profile` and `-c` can override any file. Codex can allow or "
        "block a tool call without asking you. This report does not test which calls Codex allows.")


def block(what, where, ask, check=None):
    parts = [f"*What to do:* {what}", f"*Change it:* {where}, or ask Codex: \"{ask}{SHOW}\""]
    return "\n\n".join(parts + ([f"*Check:* {check}"] if check else []))


def group_prompt(table, file=FILE):
    return block(
        f'To request approval by default, set `default_tools_approval_mode = "prompt"` under `[{table}]`. '
        "Individual tools can still have their own approval settings.",
        f"under `[{table}]`",
        f'Edit {file} to set `default_tools_approval_mode = "prompt"` under `[{table}]`')


def tool_prompt(tool, kind, name, table, file=FILE):
    return block(
        f'To request approval for this tool, set `approval_mode = "prompt"` under `[{table}]`. Other tools keep their own settings.',
        f"under `[{table}]`",
        f"Edit {file} to set `approval_mode = \"prompt\"` for the `{tool}` tool of my `{name}` {kind}")


def destructive_app(name, file=FILE):
    return block(
        "If you use this app only to read data, set `destructive_enabled = false` and leave `default_tools_enabled` unset (tools the app marks as not "
        "destructive stay on; tools marked destructive, or not marked, turn off). Stricter: `enabled = false`, if you "
        "don't need the app.",
        f"under `[apps.{name}]`, removing any `default_tools_enabled` line there",
        f"Edit {file} to set `destructive_enabled = false` for my `{name}` app and remove its `default_tools_enabled` "
        "line if it has one")


def destructive_tool(tool, app, file=FILE):
    return block(
        "Keep this tool if you need it to change data in the service. Setting `enabled = false` turns "
        "off this tool. Other tools in the app keep their own settings.",
        f"under `[apps.{app}.tools.{tool}]`",
        f"Edit {file} to set `enabled = false` for the `{tool}` tool of my `{app}` app")


def program_server(name, file=FILE, where=WHERE):
    return block(
        "Keep it if you use tools from this server. Setting `enabled = false` stops Codex from starting this "
        "program through this server entry and makes those tools unavailable.",
        f"under `[mcp_servers.{name}]`",
        f"Edit {file} to set `enabled = false` for my `{name}` MCP server",
        check="This file does not identify which feature uses this program. Ask your local agent to "
              "check installation records for the configured program without running it or sharing its path or "
              "arguments. If the records do not identify it, leave its purpose unknown.")


SAVED_STILL = "commands a saved approval allows still run outside the sandbox."
ASK = "If you want Codex to ask before running some commands it currently blocks, choose "
ORDINARY = "Ordinary commands can still run inside the sandbox without asking you."
APPROVAL_ADMIN = ('On Linux or macOS, an administrator can block "never" for everyone on this computer by setting '
                  '`allowed_approval_policies` in `/etc/codex/requirements.toml` to list the allowed choices.')
SANDBOX_ADMIN = ('On Linux or macOS, an administrator can block "danger-full-access" for everyone on this computer by '
                 'setting `allowed_sandbox_modes` in `/etc/codex/requirements.toml` to list the allowed choices.')


def commands(sandbox=None, file=FILE, where=WHERE, other=None, profile=False):
    check = f"Look for `approval_policy` and `sandbox_mode` in {where}."
    keep = f"Edit {file} to set `approval_policy = \"on-request\"` without changing `sandbox_mode`"
    approval_only = f"`approval_policy` {TOP}"
    if profile:
        mode = f"This file sets `sandbox_mode` to `{sandbox}`. " if sandbox else ""
        return block(
            f'{ASK}`approval_policy = "on-request"`. {ORDINARY} '
            f"For read-only access, check that any profile you use blocks writes. Even then, {SAVED_STILL} {APPROVAL_ADMIN}",
            approval_only, keep, f"{mode}Review `default_permissions` in {profile} and any profile it names.")
    if sandbox == "read-only":
        return block(
            f"{ASK}`approval_policy = \"on-request\"` and keep `sandbox_mode = \"read-only\"` (commands still can't "
            f"write files). {ORDINARY} But {SAVED_STILL} {APPROVAL_ADMIN}",
            approval_only, keep, check)
    if sandbox == "workspace-write":
        return block(
            f"{ASK}`approval_policy = \"on-request\"` and keep `sandbox_mode = \"workspace-write\"` (commands can still "
            f"write in your workspace). {ORDINARY} Stricter: also `sandbox_mode = \"read-only\"` "
            f"(commands can't write files). Either way, {SAVED_STILL} {APPROVAL_ADMIN}",
            approval_only, keep, check)
    if other:
        value, label = other
        return block(
            f"{ASK}`approval_policy = \"on-request\"` without loosening the "
            f"`sandbox_mode = \"{value}\"` in `{label}`. {ORDINARY} But {SAVED_STILL} {APPROVAL_ADMIN}",
            approval_only, keep, check)
    if sandbox is None:
        return block(
            f'{ASK}`approval_policy = "on-request"` with `sandbox_mode = "read-only"` '
            f"(commands can't write files). {ORDINARY} "
            'If you want commands to write in your workspace, choose `sandbox_mode = "workspace-write"` '
            f'instead and review any extra folders in `writable_roots`. Either way, {SAVED_STILL} {APPROVAL_ADMIN}',
            TOP, f'Edit {file} to set `approval_policy = "on-request"` and `sandbox_mode = "read-only"`', check)
    return block(
        f"{ASK}`approval_policy = \"on-request\"` with `sandbox_mode = \"workspace-write\"` (commands can write in your "
        f"workspace and in any extra folders in `writable_roots`, so review that list). {ORDINARY} Stricter: "
        f"`sandbox_mode = \"read-only\"` (commands can't write files). Either way, {SAVED_STILL} {APPROVAL_ADMIN}",
        TOP,
        f"Edit {file} to set `approval_policy = \"on-request\"` and `sandbox_mode = \"workspace-write\"`", check)


def full_access_tools(file=FILE, other=None):
    primary = block(
        'To let Codex ask when a tool requests approval, set `approval_policy = "on-request"` at the top of the file. '
        'This leaves the filesystem sandbox off.',
        "`approval_policy` " + TOP,
        f'Edit {file} to set `approval_policy = "on-request"` without changing `sandbox_mode`')
    if other:
        sandbox_edit = f'Set `sandbox_mode = "read-only"`, as `{other}` does (commands can\'t write files).'
    else:
        sandbox_edit = ('Set `sandbox_mode = "workspace-write"` (commands can write in your workspace and in any '
                        'extra folders in `writable_roots`, so review that list). Stricter: '
                        '`sandbox_mode = "read-only"` (commands can\'t write files).')
    return (primary + '\n\n*Alternative if you want to keep prompts off:* Keep `approval_policy = "never"` '
            "and restrict the sandbox so Codex refuses tool calls that require approval. " + sandbox_edit)


def sandbox(file=FILE, other=None):
    if other:
        return block(
            f"Set `sandbox_mode = \"read-only\"`, as `{other}` does (commands can't write files). "
            "Keep full access only if the task needs to change files you cannot limit to specific folders. " + SANDBOX_ADMIN,
            TOP, f"Edit {file} to set `sandbox_mode = \"read-only\"`")
    return block(
        "Set `sandbox_mode = \"workspace-write\"` (commands can write in your workspace and in any extra folders in "
        "`writable_roots`, so review that list). Stricter: "
        "`sandbox_mode = \"read-only\"` (commands can't write files). "
        "Keep full access only if the task needs to change files you cannot limit to specific folders. " + SANDBOX_ADMIN,
        TOP, f"Edit {file} to set `sandbox_mode = \"workspace-write\"`")


ENV_CHECK = ("To see which common API key or token names a command receives, rerun your stay-safe command with "
             "only `--check-env` in the Codex session you want to check. A run in another terminal checks only "
             "that command. Codex can keep a helper running after you close it. After you remove a token or "
             "change this setting, run `codex app-server daemon restart`.")


def environment(file=FILE):
    return block(
        "Keep inherited variables when commands need them, for example to authenticate. "
        "Set `inherit = \"core\"` (commands get only core variables, such as `HOME` and `PATH`, plus any you list "
        "under `set`). Stricter: `inherit = \"none\"` (no inherited variables).",
        "under `[shell_environment_policy]` (inside its `{ }` if it's on one line)",
        f"Edit {file} to set `inherit = \"core\"` under `[shell_environment_policy]`", ENV_CHECK)


def network(file=FILE):
    return block(
        "Keep network access if commands need to fetch dependencies or call a service. Set "
        "`network_access = false` to restrict network access for workspace-sandboxed commands. Commands that "
        "need a connection may stop working.",
        "under `[sandbox_workspace_write]`",
        f"Edit {file} to set `network_access = false` under `[sandbox_workspace_write]`")


def saved(line, file=None, where=None):
    file = where = file or passed("rules-1")
    return block(
        "Keep this shortcut if you want matching commands to skip a prompt outside the sandbox. To narrow it, "
        'add words to its `pattern`, for example `["git", "status"]` instead of `["git"]`. '
        f"Deleting line {line} removes this approval; another rule can still allow the same command.",
        f"on line {line}, add the next words of the command you meant to the `pattern` list",
        f"Edit {file} to replace line {line} with a rule that allows only <the command you meant>",
        f"Open {where} and read line {line}: its `pattern` lists the words a command must start with.")


def notify(file=FILE, where=WHERE):
    return block(
        "When a turn finishes, this program can receive your messages for the turn and Codex’s last reply. "
        "Keep it for its alert or automation. Removing `notify` stops that handoff. Built-in terminal notifications "
        "have a separate setting.",
        "delete the `notify` setting, including any lines its list continues on",
        f"Edit {file} to remove the `notify` setting",
        "If you don’t recognize the alert, ask your local agent to identify the first program in `notify` from "
        "installation records without running it or sharing private values.")


TERMINAL_SCOPE = ("For shell commands, `PreToolUse` checks only commands Codex starts directly, so check "
                  "`sandbox_mode` for the limits on commands Codex types into an open terminal.")
HOOK_FAILS_OPEN = ("When a hook here fails to start, exits with an error, times out, or answers in a form Codex "
                   "doesn't accept, such as `\"permissionDecision\": \"ask\"` or exit code 2 with nothing on stderr, "
                   'Codex runs the tool call anyway. To stop the call instead, set `onFailure` to `"block"` on each hook '
                   "you rely on (Codex 0.173.0 or later). A hook Codex skips, such as an untrusted project hook, doesn't "
                   "run at all, so `onFailure` doesn't apply to it.")


def hooks(event, file=FILE, where=WHERE, failure=""):
    return block(
        f"Keep these hooks if you rely on their automation at {event}. Removing them stops the commands "
        "configured for that event here. Hooks for other events stay in place." + (" " + failure if failure else ""),
        f"delete the `{event}` entry under `hooks`, with every hook in it",
        f"Edit {file} to remove my `{event}` hooks",
        "Read the command or script in each of these hooks before deciding which to keep.")


RULES = 'prefix_rule(pattern=["git", "seed-rule-word"], decision="allow")\n'
SECOND_FILE = passed("config-2")

WHO_APPROVED = "\n\n*Who decides:* Already approved."
WHO_UNKNOWN = "\n\n*Who decides:* We couldn't determine who decides."
EXPECTED = {
    ("codex_ai_approval_reviewer", "config-2:approvals_reviewer"):
        '*What to do:* For repositories you don\'t control, set `approvals_reviewer = "user"` so you can decide on requests yourself. '
        'After this change, for requests to leave the sandbox: You decide. This does not revoke saved approvals.',
    ("commands_without_prompts", "config-1:approval_policy"): commands("danger-full-access"),
    ("unrestricted_filesystem", "config-1:sandbox_mode"): sandbox(),
    ("automatic_tools", "config-1:approval_policy"): full_access_tools(),
    ("configured_program", "config-1:notify"): notify(),
    ("configured_program", "config-1:mcp_servers.github"): program_server("github"),
    ("self_described_tools", "config-1:mcp_servers.github"): group_prompt("mcp_servers.github"),
    ("automatic_tools", "config-1:mcp_servers.search"): group_prompt("mcp_servers.search"),
    ("self_described_tools", 'config-1:mcp_servers."team.wiki"'):
        group_prompt('mcp_servers."team.wiki"'),
    ("automatic_tools", "config-1:mcp_servers.docs.tools.publish"):
        tool_prompt("publish", "MCP server", "docs", "mcp_servers.docs.tools.publish"),
    ("self_described_tools", "config-1:mcp_servers.docs.tools.lookup"):
        tool_prompt("lookup", "MCP server", "docs", "mcp_servers.docs.tools.lookup"),
    ("automatic_tools", "config-1:apps.calendar"): group_prompt("apps.calendar") + WHO_APPROVED,
    ("destructive_tools", "config-1:apps.calendar"): destructive_app("calendar"),
    ("destructive_tools", "config-1:apps.drive"): destructive_app("drive"),
    ("self_described_tools", "config-1:apps.drive"): group_prompt("apps.drive"),
    ("automatic_tools", "config-1:apps.files.tools.delete"):
        tool_prompt("delete", "app", "files", "apps.files.tools.delete") + WHO_APPROVED,
    ("destructive_tools", "config-1:apps.files.tools.delete"): destructive_tool("delete", "files") + WHO_APPROVED,
    ("destructive_tools", "config-1:apps.files.tools.read"): destructive_tool("read", "files") + WHO_UNKNOWN,
    ("self_described_tools", "config-1:apps.files.tools.read"): tool_prompt("read", "app", "files", "apps.files.tools.read"),
    ("configured_program", "config-1:hooks.PreToolUse"):
        hooks("PreToolUse", failure=TERMINAL_SCOPE + " " + HOOK_FAILS_OPEN),
    ("environment_inheritance", "config-1:shell_environment_policy"): environment(),
    ("legacy_sandbox_credential_reads", "config-2:sandbox_mode"): block(
        "This mode limits writes. To also limit reads of credential files, use a permission profile that keeps "
        "the write limits you need and adds [filesystem deny entries]"
        "(https://learn.chatgpt.com/docs/permissions#deny-reads-with-exact-paths-or-globs) "
        "for your credential directories.",
        f"if you also want to restrict credential reads, replace `sandbox_mode` with `default_permissions` {TOP} "
        "and define the profile's write limits and read denies in `[permissions.<name>.filesystem]`",
        f"Edit {SECOND_FILE} to replace `sandbox_mode` and any `[sandbox_workspace_write]` settings with "
        "a named permission profile that preserves my write limits and denies reads of my credential directories. "
        "Select it with `default_permissions` and keep my `approval_policy`",
        f"If you switched to a profile to restrict credential reads, review `default_permissions` and "
        f"the selected profile’s filesystem entries in {SECOND_FILE}. Check that the write limits and "
        "credential-directory denies match what you intended."),
    ("workspace_write_without_prompts", "config-2:sandbox_mode"):
        "*What to do:* Keep backups and anything you can't lose outside the workspace and `writable_roots`.",
    ("network_access", "config-2:sandbox_workspace_write.network_access"): network(SECOND_FILE),
    ("saved_approval", "rules-1:prefix_rule.1"): saved(1),
}


def what_to_do(finding):
    paragraphs = finding.split("\n\n")
    return "\n\n".join(paragraphs[2:-1])


def options(text):
    return [text.split("\n\n", 1)[0][len("*What to do:* "):]]


USER_READ_ONLY = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
USER_WORKSPACE = 'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n'
COMMANDS_KEY = ("commands_without_prompts", "config-2:approval_policy")


class WhatToDoCase(ConfigCase):
    def run_cli(self, *args, env=None):
        run = run_checkout(ROOT, *args, cwd=self.root, env=env)
        self.assertEqual(run.stderr, closing_line(run.stdout) if run.returncode == 2 else "")
        return run

    def findings(self, *args, env=None):
        risks = json.loads(self.run_cli(*args, "--format", "json", env=env).stdout)["risks"]
        markdown = self.run_cli(*args, env=env).stdout
        found = {}
        for item in finding_items(markdown):
            trace = re.fullmatch(r"\*Rule `(\w+)` · (?:setting|rules entry) `(.+?)` = `.*`\*", item.split("\n\n")[-1])
            self.assertIsNotNone(trace, item)
            found[trace.groups()] = what_to_do(item)
        self.assertCountEqual(found, [(risk["rule"], risk["entry"]) for risk in risks])
        self.assertEqual(len(found), len(risks))
        return found

    def files(self, *texts):
        return [arg for index, text in enumerate(texts, 1)
                for arg in ("--config", str(self.config(text, f"file-{index}.toml")))]

    def explicit(self):
        return ["--config", str(self.config(FIRST, "first.toml")), "--config", str(self.config(SECOND, "second.toml")),
                "--rules", str(self.config(RULES, "selected.rules"))]
