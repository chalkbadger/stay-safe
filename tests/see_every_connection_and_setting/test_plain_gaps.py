import json
import re
import subprocess
import sys

from stay_safe.report import inspect, markdown, render
from tests.support import INLINE_OVERRIDE, SELECTOR_GAP, TABLES_GAP, hang_guard
from tests.support import ConfigCase, ROOT, items, section, gap_items, run_home

WITHHELD = "The value is left out of this report."
APP_MODE_GAP = "Codex cannot load this configuration file because apps.example.default_tools_approval_mode is not one of auto, prompt, writes, approve."
TOOL_MODE_GAP = "Codex cannot load this configuration file because apps.example.tools.lookup.approval_mode is not one of auto, prompt, writes, approve."
APP_ENABLED_GAP = "Codex cannot load this configuration file because apps.example.default_tools_enabled is not a boolean."
TOOL_ENABLED_GAP = "Codex cannot load this configuration file because apps.example.tools.lookup.enabled is not a boolean."


def not_checked(subject, reason, consequence=None):
    if consequence:
        reason += ", so " + consequence
    return f"**Not checked: {subject}.** {reason}"


PLAIN = {
    **{gap: f'**Codex cannot load this configuration file.** `{field}` must be `"auto"`, `"prompt"`, `"writes"` or `"approve"`.'
       for gap, field in ((APP_MODE_GAP, "apps.example.default_tools_approval_mode"),
                          (TOOL_MODE_GAP, "apps.example.tools.lookup.approval_mode"))},
    **{gap: f"**Codex cannot load this configuration file.** `{field}` must be `true` or `false` without quotes."
       for gap, field in ((APP_ENABLED_GAP, "apps.example.default_tools_enabled"),
                          (TOOL_ENABLED_GAP, "apps.example.tools.lookup.enabled"))},
    'Selected config file is missing. Check the path supplied to --config.':
        not_checked("your config file", "The selected file is missing."),
    'Selected config file is a symlink and was not followed. Select its target file explicitly with --config.':
        not_checked("your config file",
                    "The selected file is a symlink",
                    "stay-safe didn't follow it."),
    **{f"{kind} config file could not be read. Check its permissions and that it is a readable regular file.":
       "**Stay-safe couldn't read your Codex config file.** Stay-safe can't tell from this file whether "
       "Codex passes variables such as `GITHUB_TOKEN` to commands." for kind in ("Selected", "Default")},
    'Selected config file is not valid UTF-8. Save a copy as UTF-8 and select it with --config.':
        not_checked("your config file",
                    "The selected file isn't valid UTF-8. Its contents are left out of this report."),
    'Selected config file is not valid TOML. Fix the TOML syntax locally, then run stay-safe again.':
        not_checked("your config file",
                    "The selected file isn't valid TOML. Parser details are left out of this report."),
    "Input is not a regular file.":
        not_checked("your config file",
                    "It isn't a regular file",
                    "stay-safe didn't read it."),
    "Input exceeds the 1 MiB size limit.":
        not_checked("your config file",
                    "It's larger than 1 MiB",
                    "stay-safe didn't read any of it."),
    "Input is missing, unreadable, a symlink, or invalid UTF-8 TOML; raw errors were withheld.":
        not_checked("your config file",
                    "stay-safe couldn't read it: it's missing, unreadable, a symlink, or not valid UTF-8 TOML. "
                    "Error details are left out of this report."),
    "approval_policy is absent; the reader does not infer its effective value.":
        not_checked("your approval setting",
                    "`approval_policy` isn't in your config file",
                    "stay-safe can't tell whether Codex asks before running commands."),
    "approval_policy has a known but unhandled value; its behavior is not evaluated.":
        not_checked("your approval setting",
                    "stay-safe recognizes your `approval_policy` value but doesn't assess it",
                    "it can't tell when Codex asks before running commands."),
    "approval_policy is unsupported or invalid; its value was withheld.":
        not_checked("your approval setting",
                    "Your `approval_policy` value isn't one stay-safe supports",
                    f"it can't tell whether Codex asks before running commands. {WITHHELD}"),
    "sandbox_mode is absent; the reader does not infer its effective value.":
        not_checked("your sandbox setting",
                    "`sandbox_mode` isn't in your config file",
                    "stay-safe can't tell what commands Codex runs are allowed to do."),
    "sandbox_workspace_write.writable_roots lists extra folders commands may write, some possibly outside the workspace. Their paths are withheld. No --workspace was supplied to check project .codex. The folders' other effects were not assessed.":
        not_checked("extra writable folders",
                    "Your config lists folders commands may write. Some may be outside your workspace. Their paths "
                    "are withheld. Supply `--workspace DIR` to check for a direct grant to the project's `.codex`."),
    "sandbox_workspace_write.writable_roots is invalid; its value was withheld.":
        not_checked("extra folders commands can write to",
                    "Your `writable_roots` isn't a list of folder paths",
                    f"stay-safe can't tell where commands can write. {WITHHELD}"),
    "sandbox_mode is unsupported or invalid; its value was withheld.":
        not_checked("your sandbox setting",
                    "Your `sandbox_mode` value isn't one stay-safe supports",
                    f"it can't tell what commands Codex runs are allowed to do. {WITHHELD}"),
    "Named permission profiles are outside reader coverage; sandbox settings are not effective-permission evidence.":
        not_checked("your permission profiles",
                    "Stay-safe doesn't check permission profiles or what commands they allow."),
    "default_permissions and sandbox_mode conflict; effective sandbox selection is unknown.":
        not_checked("which sandbox Codex uses",
                    "Your config file sets both `default_permissions` and `sandbox_mode`",
                    "stay-safe can't tell which one Codex uses."),
    SELECTOR_GAP:
        "**This file uses an old way to select a profile.** Codex 0.172.0 stops if "
        "`profile` is in the configuration it uses at startup. It ignores this setting in project configuration. "
        f"{INLINE_OVERRIDE}",
    TABLES_GAP:
        "**This file defines a profile but doesn’t select it.** If this is your main `config.toml` and you "
        "start Codex 0.172.0 with `--profile` and a name defined here, the matching table stops Codex from loading. "
        f"Starting with a name this file doesn’t define does not trigger that conflict. {INLINE_OVERRIDE}",
    "Codex expects a string for the top-level profile setting. It ignores this setting in project configuration.":
        "**`profile` isn’t a quoted name.** Codex expects a string here. It ignores this setting in project "
        "configuration.",
    "The profiles table is empty. No profile names are defined. Startup profile selection was not checked.":
        not_checked("profile selection",
                    "The `profiles` table is empty. It defines no names that could conflict with a startup profile."),
    "shell_environment_policy.inherit is unsupported or invalid; its value was withheld.":
        not_checked("whether commands get your environment variables",
                    f"Your `shell_environment_policy.inherit` value isn't one stay-safe supports. {WITHHELD}"),
    "shell_environment_policy.ignore_default_excludes has an invalid boolean; its behavior is unknown.":
        not_checked("whether commands get your environment variables",
                    "Your `shell_environment_policy.ignore_default_excludes` isn't true or false."),
    **{f"{label} must be a table.":
       f"**Not checked: your `{label}` settings.** `{label}` isn't written as a group of settings, such as a "
       "`[section]`, so stay-safe couldn't read the settings in it."
       for label in ("sandbox_workspace_write", "shell_environment_policy", "mcp_servers", "apps", "apps._default",
                     "tools", "model_providers", "hooks", "features")},
    "Configuration contains fields outside reader coverage; their values were withheld.":
        not_checked("some settings in your config file",
                    "Some settings in your config file aren't ones stay-safe reads",
                    "it can't tell what they change. Their values are left out of this report."),
    **{f"{label} contains fields outside reader coverage; their values were withheld.":
       f"**Not checked: some `{label}` settings.** Some fields in `{label}` aren't ones stay-safe reads, so it "
       "can't tell what they change. Their values are left out of this report."
       for label in ("sandbox_workspace_write", "shell_environment_policy", "mcp_servers", "apps", "apps._default",
                     "tools", "hooks", "features")},
    **{f"{label} has an invalid boolean; its behavior is unknown.":
       f"**Not checked: an on/off setting in `{label}`.** A setting in `{label}` that should be true or false "
       "isn't, so stay-safe can't tell what it does."
       for label in ("sandbox_workspace_write", "mcp_servers", "apps", "tools")},
    **{f"{label} contains a name that cannot be included in a shareable report.":
       f"**Not checked: an entry in `{label}`.** Its name looks like it could be private, such as an address or "
       "a key, so stay-safe left the entry out of this report."
       for label in ("mcp_servers", "apps", "tools", "model_providers")},
    **{f"{label} contains an entry that is not a table.":
       f"**Not checked: an entry in `{label}`.** It isn't written as a group of settings, such as a `[section]`, "
       "so stay-safe couldn't read it."
       for label in ("mcp_servers", "apps", "tools", "model_providers")},
    "A tool approval mode is unsupported or invalid; its value was withheld.":
        not_checked("a tool approval setting",
                    "A `default_tools_approval_mode` value isn't one stay-safe supports",
                    f"it can't tell when Codex asks before using those tools. {WITHHELD}"),
    "A per-tool approval mode is unsupported or invalid; its value was withheld.":
        not_checked("a tool approval setting",
                    "A tool's `approval_mode` value isn't one stay-safe supports",
                    f"it can't tell when Codex asks before using that tool. {WITHHELD}"),
    "A tool allow/deny list contains a name that cannot be included in a shareable report.":
        "**Not shown: a tool name in an allow or deny list.** A name in `enabled_tools` or `disabled_tools` looks "
        "like it could be private, so it's left out of this report.",
    "MCP server broken has an invalid tool list. Tool availability is unknown.":
        not_checked("tool availability", "MCP server `broken` has an invalid tool list."),
    "An MCP transport is missing, conflicting or invalid.":
        not_checked("how an MCP server connects",
                    "An MCP server needs either a `command` or a `url`; this one has neither, both, or an invalid one",
                    "stay-safe can't tell how it connects."),
    "An MCP header-helper command is invalid; its value was withheld.":
        not_checked("an MCP header-helper command",
                    "An `http_headers_helper` value isn't a valid command",
                    f"stay-safe didn't assess it. {WITHHELD}"),
    "Codex cannot load this configuration file because apps.team.destructive_enabled is not a boolean.":
        "**Codex cannot load this configuration file.** `apps.team.destructive_enabled` must be `true` or `false` without quotes.",
    "Per-account app policy is not evaluated; account identifiers were withheld.":
        not_checked("per-account app settings",
                    "An app has per-account settings (`links`), which stay-safe doesn't assess. Account identifiers "
                    "are left out of this report."),
    "App approvals_reviewer is not evaluated; Codex may let a reviewer decide an app's tool calls instead of asking you.":
        not_checked("an app's approval reviewer",
                    "An app sets `approvals_reviewer` (in `[apps.<name>]` or `[apps._default]`), which can let a "
                    "reviewer such as automatic review decide its tool calls instead of asking you. stay-safe doesn't assess it."),
    "Model-provider command-backed authentication is outside reader coverage.":
        not_checked("a model provider's sign-in command",
                    "A model provider gets its credentials by running a command (`auth`), which stay-safe doesn't "
                    "assess."),
    "notify is not a command list with a nonempty program.":
        not_checked("your `notify` setting",
                    "It isn't a list that starts with a program name",
                    "stay-safe can't tell whether it starts a program."),
    "hooks contains an invalid event configuration.":
        not_checked("a hook event",
                    "A hook event in your config file isn't a list",
                    "stay-safe couldn't read its hooks."),
    "hooks contains an invalid handler group.":
        not_checked("a group of hooks",
                    "A hook group in your config file isn't in the expected form",
                    "stay-safe couldn't read the hooks in it."),
    "Hook execution policy is outside reader coverage.":
        not_checked("whether your hooks are trusted and turned on",
                    "stay-safe doesn't read the settings that decide whether Codex runs your hooks",
                    "it treats each hook command as able to run."),
    "web_search is unsupported or invalid; its value was withheld.":
        not_checked("your web search setting", f"Your `web_search` value isn't one stay-safe supports. {WITHHELD}"),
    "Rules input is not a regular file.":
        not_checked("your rules file",
                    "It isn't a regular file",
                    "stay-safe didn't read it."),
    "Rules input exceeds the 1 MiB size limit.":
        not_checked("your rules file",
                    "It's larger than 1 MiB",
                    "stay-safe didn't read any of it."),
    "Selected rules input is missing; its path was withheld.":
        not_checked("your rules file",
                    "The rules file you selected doesn't exist. Its path is left out of this report."),
    "Rules input is unreadable, a symlink or invalid UTF-8; raw errors were withheld.":
        not_checked("your rules file",
                    "stay-safe couldn't read it: it's unreadable, a symlink, or not valid UTF-8. Error details are "
                    "left out of this report."),
    "Rules contain lines that are not inspected.":
        not_checked("some lines in your rules file",
                    "stay-safe lists literal `prefix_rule` approvals, including multiline rules and rules that "
                    "default to allow. Unchecked rules may ask first or forbid commands that a listed approval allows."),
    "The rules directory cannot be listed; other rules files may exist and were not inspected.":
        not_checked("other rules files",
                    "stay-safe couldn't list your `rules` folder",
                    "there may be rules files it didn't read."),
    "A rules entry could not be checked to determine whether it is a file.":
        not_checked("other rules files",
                    "stay-safe couldn't tell whether an entry in your `rules` folder is a file."),
    "Other rules files exist and were not inspected.":
        not_checked("other rules files",
                    "Your `rules` folder has other `.rules` files besides `default.rules`. Codex reads them too, "
                    "but stay-safe doesn't."),
    "Codex home: CODEX_HOME is set but is missing, not a directory or cannot be checked; "
    "Codex would not start, so no default files were inspected.":
        not_checked("your Codex folder",
                    "`CODEX_HOME` points to something that's missing, isn't a folder or can't be checked. Codex wouldn't start",
                    "stay-safe read no files."),
    "Codex home: CODEX_HOME is unset and the home directory cannot be determined; no default files were inspected.":
        not_checked("your Codex folder",
                    "`CODEX_HOME` isn't set and stay-safe couldn't find your home folder",
                    "it read no files."),
    "System config folder: /etc/codex holds Codex configuration that was not inspected.":
        not_checked("Codex's system folder",
                    "`/etc/codex` holds Codex settings or rules that stay-safe doesn't read."),
    "Codex home: plugins/cache holds Codex plugins that were not inspected.":
        not_checked("your Codex plugins",
                    "Your Codex folder has plugins in `plugins/cache`, which stay-safe doesn't read."),
    "features.apps has an invalid boolean; its behavior is unknown.":
        not_checked("the ChatGPT Apps connection",
                    "Your `features.apps` isn't true or false",
                    "stay-safe can't tell whether Codex adds the ChatGPT Apps connection."),
    "Could not read hooks.json. Check that it is a readable file and not a symlink.":
        not_checked("your `hooks.json` file", "Stay-safe couldn't read it."),
    "hooks.json is not a valid JSON object. Fix the JSON syntax locally, then run stay-safe again.":
        not_checked("your `hooks.json` file",
                    "It isn't a valid JSON object. Parser details are left out of this report."),
    "Codex home: skills holds Codex skills that were not inspected.":
        not_checked("your Codex skills", "Your Codex folder has skills in `skills`, which stay-safe doesn't read."),
    "Codex home: Could not check the skills folder. Check that you can open skills in your Codex folder.":
        not_checked("your Codex skills", "Could not check the skills folder."),
    "Codex home: environments.toml exists and was not inspected.":
        not_checked("your `environments.toml` file",
                    "Your Codex folder has an `environments.toml` file, which stay-safe doesn't read."),
    "Codex home: Could not check environments.toml. Check that you can open environments.toml in your Codex folder.":
        not_checked("your `environments.toml` file", "Could not check it."),
    "Committed incident citations are incomplete; source links are unavailable.":
        not_checked("some cited incidents",
                    "stay-safe couldn't find every cited incident in its incident list",
                    "those incidents appear without links."),
    **{f"Incomplete fingerprint: {name} could not be read.":
       f"**Not checked: stay-safe's own file `{name}`.** stay-safe couldn't read it, so the fingerprint that "
       "identifies this version of stay-safe is incomplete."
       for name in ("stay_safe/__init__.py", "harnesses/codex.md", "harnesses/claude-code.md", "incidents.md")},
    "Revision unknown; checkout source links are withheld.":
        not_checked("which version of stay-safe made this report",
                    "stay-safe couldn't tell which commit it's running from",
                    "links to its rules, evidence and incidents are left out."),
}
ABSENT = {
    "approval_policy is absent; the reader does not infer its effective value.":
        not_checked("your approval setting",
                    "stay-safe found no Codex config file",
                    "it can't tell whether Codex asks before running commands."),
    "sandbox_mode is absent; the reader does not infer its effective value.":
        not_checked("your sandbox setting",
                    "stay-safe found no Codex config file",
                    "it can't tell what commands Codex runs are allowed to do."),
}


def steps(*actions):
    return " ".join(actions)


STEPS = {
    APP_MODE_GAP: 'Set `apps.example.default_tools_approval_mode` to `"auto"`, `"prompt"`, `"writes"` or `"approve"`.',
    TOOL_MODE_GAP: 'Set `apps.example.tools.lookup.approval_mode` to `"auto"`, `"prompt"`, `"writes"` or `"approve"`.',
    APP_ENABLED_GAP: "Set `apps.example.default_tools_enabled` to `true` or `false` without quotes.",
    TOOL_ENABLED_GAP: "Set `apps.example.tools.lookup.enabled` to `true` or `false` without quotes.",
    'Selected config file is missing. Check the path supplied to --config.':
        'Check the path supplied to --config.',
    'Selected config file is a symlink and was not followed. Select its target file explicitly with --config.':
        'Select its target file explicitly with --config.',
    **{f"{kind} config file could not be read. Check its permissions and that it is a readable regular file.":
       "Check its permissions and that it is a readable regular file.\n\n*Check:* To see which common API key or "
       "token names a command receives, rerun your stay-safe command with only `--check-env` in the Codex session "
       "you want to check. A run in another terminal checks only that command." for kind in ("Selected", "Default")},
    'Selected config file is not valid UTF-8. Save a copy as UTF-8 and select it with --config.':
        'Save a copy as UTF-8 and select it with --config.',
    'Selected config file is not valid TOML. Fix the TOML syntax locally, then run stay-safe again.':
        'Fix the TOML syntax locally, then run stay-safe again.',
    "Input is not a regular file.": "Make sure the path is a regular file, then run stay-safe again.",
    "Input exceeds the 1 MiB size limit.": "Check that you selected the right file and that it's under 1 MiB.",
    "Input is missing, unreadable, a symlink, or invalid UTF-8 TOML; raw errors were withheld.":
        "Check that the file exists, is readable and is valid TOML; for a symlink, select the file it points to.",
    "approval_policy is absent; the reader does not infer its effective value.":
        "Leave `approval_policy` unset to keep the approval behavior Codex would otherwise use. "
        "If you set `approval_policy = \"on-request\"`, Codex can run some commands without a prompt "
        "that it would ask about in a project marked untrusted.",
    "approval_policy has a known but unhandled value; its behavior is not evaluated.":
        "Review this setting yourself, or switch to `\"on-request\"`, which stay-safe can assess.",
    "approval_policy is unsupported or invalid; its value was withheld.":
        "Set it to a supported value such as `\"on-request\"`.",
    "sandbox_mode is absent; the reader does not infer its effective value.":
        "Check the sandbox setting wherever you run Codex (the app or the command line). To set it in a file, add "
        "`sandbox_mode = \"workspace-write\"` or `\"read-only\"` to your config file.",
    "sandbox_workspace_write.writable_roots lists extra folders commands may write, some possibly outside the workspace. Their paths are withheld. No --workspace was supplied to check project .codex. The folders' other effects were not assessed.":
        "Review each folder in `writable_roots` and remove any that commands shouldn't change, such as "
        "the Docker socket (`/var/run/docker.sock`).",
    "sandbox_workspace_write.writable_roots is invalid; its value was withheld.": "Make `writable_roots` a list of folder paths, or remove it.",
    "sandbox_mode is unsupported or invalid; its value was withheld.":
        "Set it to `\"read-only\"`, `\"workspace-write\"` or `\"danger-full-access\"`.",
    "Named permission profiles are outside reader coverage; sandbox settings are not effective-permission evidence.":
        "Review your permission profiles yourself; findings about this file's sandbox may not apply.",
    "default_permissions and sandbox_mode conflict; effective sandbox selection is unknown.":
        "Keep only one of `default_permissions` and `sandbox_mode`, then run stay-safe again.",
    SELECTOR_GAP:
        steps("Remove the `profile` setting.",
              "To use a user profile named `work`, move the settings inside `[profiles.work]` in your main config "
              "into `work.config.toml` in your Codex folder.",
              "Remove the old table and start Codex with `--profile work`.",
              "Then run stay-safe with `--config` and the path to that file to check its settings."),
    TABLES_GAP:
        steps("If you want to use one of these profiles, move its settings into a separate file in your Codex folder "
              "and remove the matching table from the main config.",
              "For example, use `work.config.toml` with `--profile work`."),
    "Codex expects a string for the top-level profile setting. It ignores this setting in project configuration.":
        steps("Remove the `profile` setting.",
              "To choose a profile, use a separate profile file and select it with `--profile`."),
    "The profiles table is empty. No profile names are defined. Startup profile selection was not checked.":
        "If you start Codex with `--profile`, review the separate profile file you select.",
    "shell_environment_policy.inherit is unsupported or invalid; its value was withheld.":
        "Set `inherit` to `\"all\"`, `\"core\"` or `\"none\"`.",
    "shell_environment_policy.ignore_default_excludes has an invalid boolean; its behavior is unknown.":
        "Set `ignore_default_excludes` to `true` or `false`.",
    "Configuration contains fields outside reader coverage; their values were withheld.":
        "Review those settings yourself; stay-safe didn't evaluate them.",
    **{message: "Rewrite it as a group of settings, then run stay-safe again."
       for message in PLAIN if message.endswith((" must be a table.", " contains an entry that is not a table."))},
    **{message: f"Review the other settings under `{message.split(' ', 1)[0]}` yourself; stay-safe didn't evaluate them."
       for message in PLAIN if message.endswith(" contains fields outside reader coverage; their values were withheld.")
       and not message.startswith("Configuration ")},
    **{message: "Set it to `true` or `false`."
       for message in PLAIN if message.endswith(" has an invalid boolean; its behavior is unknown.")
       and not message.startswith("shell_environment_policy")},
    **{message: "Review that entry yourself, since it isn't in this report."
       for message in PLAIN if message.endswith(" contains a name that cannot be included in a shareable report.")
       and not message.startswith("A tool")},
    "A tool approval mode is unsupported or invalid; its value was withheld.":
        "Set it to `\"auto\"`, `\"prompt\"`, `\"writes\"` or `\"approve\"`; use `\"prompt\"` to request approval.",
    "A per-tool approval mode is unsupported or invalid; its value was withheld.":
        "Set it to `\"auto\"`, `\"prompt\"`, `\"writes\"` or `\"approve\"`; use `\"prompt\"` to request approval.",
    "A tool allow/deny list contains a name that cannot be included in a shareable report.":
        "Review the full list in your config file yourself.",
    "MCP server broken has an invalid tool list. Tool availability is unknown.":
        "Make `enabled_tools` and `disabled_tools` lists of tool names.",
    "An MCP transport is missing, conflicting or invalid.": "Give the server either a `command` or a `url`, not both.",
    "An MCP header-helper command is invalid; its value was withheld.":
        "Set `http_headers_helper` to the command you mean to run, or remove it.",
    "Codex cannot load this configuration file because apps.team.destructive_enabled is not a boolean.":
        "Set `apps.team.destructive_enabled` to `true` or `false` without quotes.",
    "Per-account app policy is not evaluated; account identifiers were withheld.":
        "Review those per-account settings yourself.",
    "App approvals_reviewer is not evaluated; Codex may let a reviewer decide an app's tool calls instead of asking you.":
        steps("Check the tool and linked account first.",
              "Check the reviewer on the App and on `apps._default`.",
              "If you remove the App's override, the App can still inherit automatic review from `apps._default`."),
    "Model-provider command-backed authentication is outside reader coverage.":
        "Review that command yourself; stay-safe doesn't check it.",
    "notify is not a command list with a nonempty program.":
        "Write `notify` as a list that starts with the program, or remove it.",
    "hooks contains an invalid event configuration.": "Write each hook event as a list of hook groups, or remove it.",
    "hooks contains an invalid handler group.": "Fix or remove that hook group.",
    "Hook execution policy is outside reader coverage.":
        "Check which hooks Codex trusts and has turned on, and remove any you don't use.",
    "web_search is unsupported or invalid; its value was withheld.":
        "Set it to `\"disabled\"`, `\"cached\"`, `\"indexed\"` or `\"live\"`.",
    "Rules input is not a regular file.": "Select the rules file itself with `--rules`.",
    "Rules input exceeds the 1 MiB size limit.": "Check that you selected the right rules file and that it's under 1 MiB.",
    "Selected rules input is missing; its path was withheld.": "Check the path you gave with `--rules`.",
    "Rules input is unreadable, a symlink or invalid UTF-8; raw errors were withheld.":
        "Check that the file is readable and valid UTF-8; for a symlink, select the file it points to.",
    "Rules contain lines that are not inspected.":
        "Review the other lines in your rules file yourself, especially rules that ask first or forbid a command.",
    "The rules directory cannot be listed; other rules files may exist and were not inspected.":
        "Check that `rules` in your Codex folder is a folder you can read, then run stay-safe again.",
    "A rules entry could not be checked to determine whether it is a file.":
        "Check that you can inspect the entries in your Codex `rules` folder, then run stay-safe again.",
    "Other rules files exist and were not inspected.":
        "Review the other `.rules` files yourself, or check one with `--rules`.",
    "Codex home: CODEX_HOME is set but is missing, not a directory or cannot be checked; "
    "Codex would not start, so no default files were inspected.":
        "Point `CODEX_HOME` at your Codex folder, or unset it to use `~/.codex`.",
    "Codex home: CODEX_HOME is unset and the home directory cannot be determined; no default files were inspected.":
        "Set `HOME` or `CODEX_HOME`, or select files with `--config` and `--rules`.",
    "Could not read hooks.json. Check that it is a readable file and not a symlink.":
        "Check that it is a readable file and not a symlink.",
    "hooks.json is not a valid JSON object. Fix the JSON syntax locally, then run stay-safe again.":
        "Fix the JSON syntax locally, then run stay-safe again.",
    "Codex home: skills holds Codex skills that were not inspected.": "Review the skills in `skills` yourself.",
    "Codex home: Could not check the skills folder. Check that you can open skills in your Codex folder.":
        "Check that you can open `skills` in your Codex folder.",
    "Codex home: environments.toml exists and was not inspected.":
        "Review the environments in `environments.toml` yourself.",
    "Codex home: Could not check environments.toml. Check that you can open environments.toml in your Codex folder.":
        "Check that you can open `environments.toml` in your Codex folder.",
    "Codex home: plugins/cache holds Codex plugins that were not inspected.":
        "Review the plugins in `plugins/cache` yourself.",
    "features.apps has an invalid boolean; its behavior is unknown.": "Set `features.apps` to `true` or `false`.",
    "System config folder: /etc/codex holds Codex configuration that was not inspected.":
        "Review the files in `/etc/codex` yourself.",
    "Committed incident citations are incomplete; source links are unavailable.":
        "Get a fresh copy of stay-safe so its incident list is complete.",
    **{message: "Restore that file, for example by cloning stay-safe again."
       for message in PLAIN if message.startswith("Incomplete fingerprint:")},
    "Revision unknown; checkout source links are withheld.":
        "Run stay-safe from a git clone so the report can link to the exact version.",
}
ABSENT_STEPS = {
    "approval_policy is absent; the reader does not infer its effective value.":
        "You can leave `approval_policy` unset without creating a config file. "
        "If you set `approval_policy = \"on-request\"`, Codex can run some commands without a prompt "
        "that it would ask about in a project marked untrusted.",
    "sandbox_mode is absent; the reader does not infer its effective value.":
        "You can leave `sandbox_mode` unset without creating a config file. "
        "To choose a mode, set `sandbox_mode = \"read-only\"` to prevent workspace writes or "
        "`\"workspace-write\"` to allow commands to write in the workspace.",
}
RULES_GAPS = {message for message in PLAIN
              if message.startswith(("Rules", "Selected rules", "The rules", "Other rules", "A rules entry"))}
UNSOURCED = {message for message in PLAIN
             if message.startswith(("Codex home:", "System config folder:", "Committed", "Incomplete", "Revision"))}


def gap_text(gap, absent=False, file=None, profile=False):
    source, _, message = gap.partition(": ")
    if source.startswith(("config-", "rules-")):
        lead, step = ((ABSENT[message], ABSENT_STEPS[message]) if absent and message in ABSENT
                      else (PLAIN[message], STEPS[message]))
        if profile and message == "sandbox_mode is absent; the reader does not infer its effective value.":
            step = "Review `default_permissions` in `config-2` and any profile it names."
        return f"{lead}\n\n*What to do:* {step}\n\n*File `{file or source}`*"
    return f"{PLAIN[gap]}\n\n*What to do:* {STEPS[gap]}"


def labelled(message):
    if message in UNSOURCED:
        return message
    return ("rules-1: " if message in RULES_GAPS else "config-2: ") + message


def gap_parts(item):
    lead, advice, *source = item.split("\n\n")
    title, separator, reason = lead.partition("** ")
    wording = {"can't": "cannot", "couldn't": "could not", "doesn't": "does not", "isn't": "is not",
               "didn't": "did not", "aren't": "are not", "wouldn't": "would not", "left out": "omitted"}
    reason = re.sub(r"\b(" + "|".join(wording) + r")\b", lambda match: wording[match[0]], reason)
    clauses = re.split(r", (?:so|which means|and therefore) ", reason)
    actions = advice.replace("For instance, ", "For example, ").replace("To select a profile,", "To choose a profile,")
    actions = actions.replace("Delete the `profile` setting.", "Remove the `profile` setting.")
    actions = actions.replace("Verify the reviewer on", "Check the reviewer on")
    return title, separator, clauses, actions, source


class PlainGapTests(ConfigCase):
    def assert_gaps(self, actual, expected):
        self.assertEqual(len(actual), len(expected))
        for item, wanted in zip(actual, expected):
            self.assertEqual(gap_parts(item), gap_parts(wanted))

    # Why: #330, #1615
    def test_absent_settings_say_there_is_no_config_file_when_none_was_found(self):
        self.require_no_system_folder()
        home = self.root / "empty-codex-home"
        home.mkdir()
        runs = [run_home(self.root, "--format", f, CODEX_HOME=str(home)) for f in ("json", "markdown")]
        gaps = json.loads(runs[0].stdout)["inspection_gaps"]
        self.assertCountEqual([gap.split(": ", 1)[1] for gap in gaps], ABSENT)
        self.assert_gaps(gap_items(runs[1].stdout),
                         [gap_text(gap, absent=True, file="$CODEX_HOME/config.toml") for gap in gaps])
        self.assertNotIn("isn't in your config file", runs[1].stdout)

    # Why: #330
    def test_an_omitted_approval_policy_offers_inheritance_before_the_on_request_edit(self):
        config = self.config('sandbox_mode = "read-only"\nshell_environment_policy.inherit = "none"\n')
        report = inspect([config])
        self.assertEqual(report["inspection_gaps"],
                         ["config-1: approval_policy is absent; the reader does not infer its effective value."])
        for output in ("markdown", "plain", "html"):
            with self.subTest(output=output):
                text = render(report, output)
                self.assertIn("Leave ", text)
                step = text[text.index("Leave "):]
                self.assertLess(step.index("unset"), step.index("on-request"))
                self.assertIn("without a prompt", step)
                self.assertIn("project marked untrusted", step)

    # Why: #1615
    def test_every_gap_gets_its_own_paragraph_and_none_is_dropped(self):
        report = inspect([])
        report["inspection_gaps"] = [labelled(message) for message in PLAIN] + ["config-1: A future gap text."]
        text = markdown(report)
        load_errors = [message for message in PLAIN if message.startswith("Codex cannot load this configuration")]
        self.assert_gaps(gap_items(text),
                         [gap_text(labelled(message), profile=True) for message in PLAIN if message not in load_errors]
                         + ["**Not checked:** A future gap text.\n\n*What to do:* Review this part of your setup "
                            "yourself.\n\n*File `config-1`*"])
        problems = section(text, "Problems in your config file")
        note = "Findings for other entries describe settings written in the file."
        self.assertNotIn(note, problems)
        for message in load_errors:
            with self.subTest(message=message):
                body = PLAIN[message].split("** ", 1)[1]
                self.assertIn(f"- {body} {STEPS[message]}", problems)

    # Why: #1615
    def test_gaps_from_real_inputs_keep_their_wording_and_order(self):
        config = self.config("""profile = "work"
future_setting = 1
approval_policy = "untrusted"
sandbox_mode = "everything"
notify = []
web_search = "sometimes"
shell_environment_policy = { inherit = "some", ignore_default_excludes = "no" }

[permissions.team]

[sandbox_workspace_write]
network_access = "yes"
future = 1

[mcp_servers]
oddity = 5

[mcp_servers.broken]
url = "https://seed-host.example"
command = "seed-command"
http_headers_helper = ""
enabled = "maybe"
future_option = 1
enabled_tools = [1]
default_tools_approval_mode = "sometimes"
tools = 5

[mcp_servers."sk-seed-secret"]
url = "https://seed-host.example"

[mcp_servers.listed]
url = "https://seed-host.example"
disabled_tools = ["sk-seed-tool"]

[mcp_servers.listed.tools.t]
approval_mode = "sometimes"

[model_providers.p]
auth = { command = "seed-auth" }

[apps.team]
destructive_enabled = "x"
links = { account = "seed-account" }

[hooks]
PreToolUse = 5
PostToolUse = [5]

[features]
apps = "maybe"
future_feature = 1
""")
        rules = self.config('prefix_rule(pattern=["curl"], decision="prompt")\n', "selected.rules")
        missing = self.root / "seed-missing.toml"
        unset = self.config('model = "gpt-5"\n', "unset.toml")
        args = ["-B", "-m", "stay_safe", "--config", str(missing), "--config", str(config), "--config", str(unset),
                "--rules", str(rules)]
        runs = [subprocess.run([sys.executable, *args, "--format", f], cwd=ROOT, env={}, text=True,
                               capture_output=True, timeout=hang_guard()) for f in ("json", "markdown")]
        gaps = json.loads(runs[0].stdout)["inspection_gaps"]
        self.assertGreaterEqual(len(gaps), 25)
        self.assertIn("config-3: approval_policy is absent; the reader does not infer its effective value.", gaps)
        problem = "config-2: Codex cannot load this configuration because [mcp_servers.broken] sets enabled to a non-boolean value."
        self.assertIn(problem, gaps)
        problems = section(runs[1].stdout, "Problems in your config file")
        self.assertIn("Under `[mcp_servers.broken]`", problems)
        app_problem = "config-2: Codex cannot load this configuration file because apps.team.destructive_enabled is not a boolean."
        self.assertIn(app_problem, gaps)
        self.assertIn("`apps.team.destructive_enabled` must be `true` or `false` without quotes.", problems)
        self.assertIn(STEPS[app_problem.partition(": ")[2]], problems)
        self.assert_gaps(gap_items(runs[1].stdout), [gap_text(gap) for gap in gaps if gap not in (problem, app_problem)])
        self.assertNotIn("seed-", runs[1].stdout)

