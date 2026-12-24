import re
import sys

from .claude import COLON_TEXT, HTTP, UNCERTAIN_BASH, UNCERTAIN_BASH_DENY
from .rules import (
    AUTO_BASH_APPROVAL, BROAD_WRITES, CREDENTIALS, DELETES, EXCLUDED_COMMANDS, FALLBACK, HOSTS,
    INSTRUCTED_DATABASE, INSTRUCTED_DELETES, INSTRUCTED_EDITS, INSTRUCTED_ENV_READS, INSTRUCTED_NETWORK,
    INSTRUCTED_PUSHES, PEERS, PLUGIN_INSTALLS, PROCESSES, PUSHES, READS as READ_RULE, SOCKETS, UNIX_SOCKET,
)
from .claude_report_context import AUTO_START_EXCEPTIONS, series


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


def heading_id(heading):
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def scope(risk):
    return next((value for value in risk["configured_evidence"]
                 if value in ("broad: every command", UNCERTAIN_BASH, COLON_TEXT, "every address", "every domain", HTTP)), None)


BLOCKED = re.compile(r"blocked by deny rule (\d+) \(`(.+)`\)")
BLOCKED_ELSEWHERE = re.compile(r"blocked by deny rule (\d+) in (.+)")
SCOPED_DENY = re.compile(r"deny rules? ([\d, ]+) present")
DENIED_USE = {"Bash": "matching Bash commands", "WebFetch": "matching web fetches"}


def blocked_allowance(risk):
    return next((match for note in risk["configured_evidence"] if (match := BLOCKED.fullmatch(note))), None)


def blocked_elsewhere(risk):
    return next((match for note in risk["configured_evidence"] if (match := BLOCKED_ELSEWHERE.fullmatch(note))), None)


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
