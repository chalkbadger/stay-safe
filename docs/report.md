# Reading the report

The default view lists up to three things your settings could allow and counts
the remaining actions in the heading. One finding can explain several actions.
The report counts other findings separately and flags approvals whose risk it
cannot assess. Check **Not checked** for gaps. An uncertain startup mode or
unread file can prevent the scan from determining what runs without asking.

Use `--full` for the detailed report described below, in plain text in a
terminal or Markdown when redirected.
Use `--format markdown` for Markdown or `--save` for a formatted HTML page.
See the [Codex report](example-report.md) or the [Claude Code report](example-claude-report.md)
generated from [synthetic settings](../tests/runs_without_a_coding_agent/settings.json).

## Checking a model address

Remove unfamiliar project settings before opening the project in your agent, because trusting the folder puts its settings into effect.
Claude Code's `/status` shows the address and proxy for just that session.
Codex's `/status` shows the provider's name, not its address, so check `openai_base_url` and the selected provider's `base_url` in `config.toml`.

Stay Safe hasn't tested [LuLu](https://objective-see.org/products/lulu) on macOS or [OpenSnitch](https://opensnitch.org/) on Linux, two options for seeing which servers each program connects to.

## The parts of a report

When you scan both agents, a summary above the two standalone reports links to each report. It gives the counts and highlights a risk for each agent with findings. Claude Code's session count stays separate.

Each report opens with counts for findings and unchecked items. When stay-safe finds a setting that prevents Codex from loading the file, it counts it under **Problems in your config file** and shows how to fix it. If the file leaves `sandbox_mode` unset, the opening points to the [Codex CLI session status](https://developers.openai.com/codex/cli/slash-commands#inspect-the-session-with-status) for writable folders.

When an agent has numbered findings, **What to change** lists changes in order of the first finding they cover. Follow the finding numbers to the details. The overview uses short links. Each numbered detail starts with its full title.

Project launch details can start with the location instead. Follow the
overview link to the locations and repair.
When several locations share a detail number, each location counts as one finding.
JSON and SARIF list those findings separately.

Codex lists changes below the counts. Different repairs for the same setting have separate entries. When findings share a repair for the same target, their numbers appear together. Follow the links for the exact edit. The same setting in another file has a separate entry.

Claude Code shows **What Claude can do without asking you** before **What to change**. The mode and sandbox context precede the numbered findings. A mode reported by Claude Code refers to the moment before the scan. In a cloud checkout, the command links name project settings whose use by the runtime is unchecked. Changes to the same permission list in the same file share a step. Findings with individual fixes have separate links. The sandbox step names the applicable file in discovery.
A [broad web approval](../harnesses/claude-code.md#broad-web-approvals) can put project files at risk. When the checked settings show one, Claude Code findings start there. The terminal, Markdown and saved page group these approvals together for the scan or selected snapshot. Other saved Bash approvals count as one finding per settings file. Follow the summary to see each rule by position. An approval that may contain a credential gets its own finding. JSON and SARIF keep one entry per approval.
When Claude Code has start-up flag findings, the terminal, Markdown and the saved page show them once under **This session's start-up flags**, with a separate count.
In Claude Code JSON, the finding numbers in `grouped_changes` are 1-based positions in `risks` for both grouped edits and individual fixes.

The Codex introduction gives the files stay-safe read, the number of findings in each
group, and the number of parts it could not verify. Then a numbered list gives a short label or
launch location for each numbered detail under its group's heading, in [the order of findings](#the-order-of-findings),
and, when checks are incomplete, one line gives the count of things not checked. When stay-safe read more than
one file, each list line ends with its file label, such as `config-2`. On the saved page, I can click an overview entry to read its details.
In a Markdown file rendered with heading anchors, each entry also links to its details. GitHub issue and PR comments
may omit heading anchors, so pasted reports use the matching finding numbers there.
In the terminal, look for the same number, such as `Finding 3`.
See [how the introduction reports an empty or comment-only file passed to `--rules`](../contracts/claims.md#what-a-report-says-it-covers).
When stay-safe cannot read any selected file, the introduction points to Not checked for the reason. Multiple config labels share one description.
For each Codex config file it read, the introduction counts the file's top-level keys and tables as interpreted, not checked, or not recognized. [See how the counts add up](../contracts/claims.md#how-much-of-a-codex-file-the-report-interpreted). The JSON report gives them as numbers under `top_level_settings`.
The detailed findings come next, in the list's order. Each finding says what it means for you, how it has gone wrong in reported incidents when one is recorded,
and what to do, then ends with one line giving its rule ID, entry ID and configured
values. What to do gives a lower-friction option where the
[meanings table](../harnesses/codex.md) backs one, a stricter one, and how to change it.
When a Claude Code finding points to a numbered step, that step gives the edit instructions.
Some findings add a Check that changes nothing. In a Codex report, a Ruled out section can follow, listing
[what stay-safe ruled out](../harnesses/codex.md#ruled-out-statements). Each line says what
the file rules out and ends with the rule and entry ID, so I can challenge it
like a finding; the JSON report lists the same statements under `ruled_out`. Each thing not checked says what is missing, why and what to do, followed by
its source label, such as `config-1`, when it has one. Then come your setup in plain
words, links to the rules and meanings sources, and what the report can't see, with a
link to the [full scope](#full-scope). The JSON report (`--format json`) keeps the catalog, full scope
and fingerprints in their original form.

In format 3 JSON, each agent’s `sources` lists inputs within the scan’s scope. Each entry has a
`source` label and a `status` of `read` or `skipped`. A skipped entry gives a `reason`, for example
when discovery excludes private project settings. Selected files use numbered labels in place
of paths. A read can still leave settings unchecked. Look in `inspection_gaps` for details,
including missing selections and failed reads. The inventory omits missing files and parent-folder
entries. Claude Code’s separate `sources_read` lists the settings and connection sources it read,
which can include a parent MCP file. Codex discovery [does not read the project’s
`.codex/config.toml`](https://github.com/chalkbadger/stay-safe/issues/1576).

Codex discovery on macOS and Linux lists the system file's configured requirements under Your setup
and in the JSON report's `system_requirements` field. See the checks for
[sandbox and approval limits](../contracts/claims.md#codex-system-sandbox-and-approval-requirements)
and [plugin locks](../contracts/claims.md#codex-system-plugin-requirements).

### MCP servers

When setup lists an MCP server, it ends with a link to [Chalkbadger's tool list](https://chalkbadger.com/#tools).
JSON gives the notice as `mcp_server_tests` after `catalog`, with `question`,
`link_text`, `url`, and `note`. See [the checks for this notice](../contracts/claims.md#finding-published-tests-for-listed-mcp-servers).

For a Claude Code or Codex MCP server with a recognized command package, the
list can show its tool ID and pin. In JSON, those fields are in the entry's
`tool` object.

For a Claude Code or Codex server whose URL host matches the bundled catalog, the list
shows `remote:<host>` as its tool ID. See [what stays private](../contracts/claims.md#hosted-mcp-server-addresses).

When setup withholds an MCP image or host, look for the [known-server list](known-mcp-servers.md)
and the request form below the server list. JSON includes the notice as
`mcp_server_withholding` with `note`, `list_url`, and `request_url`.

For a cataloged hosted server or a recognized command package with a known read-only setting,
the list explains what the file configures and links to the source. In JSON, its `catalog` entry
has a `read_only` object with `status` (`on`, `not_turned_on`, `ignored`, or `unknown`), `message`, and `source`. The check uses
the [bundled catalog](../stay_safe/mcp_read_only.json), including documented
defaults. It shows the setting name and the configured status. Runtime environment and
actual server permissions remain outside the check.

A JSON finding can carry a `title` field. When it is absent, the first sentence of `explanation` is the title.

When several checks-off launch options share a location, the JSON finding keeps the
additional identifiers in `related_entries`. SARIF lists the identifiers together under
`logicalLocations`. Launch access context appears in JSON `scope` and SARIF `projectLaunchScope`.

Codex groups configured sandbox answers by file in JSON `sandbox_decisions`.
For command findings, SARIF result properties include `decision`, `decisionFor`,
`sandboxDecisions` and `sessionCheck`.

In the JSON report, a Codex finding under `risks` can carry these optional fields:

- `decision` gives the answer for the request described by the reviewer finding or the specific operation in `decision_for` on a command finding.
- `advice` gives the administrator sentence for the approval policy or sandbox mode warning.
- `credential_warning`: when a saved approval may hold a literal credential ([which forms stay-safe checks](../harnesses/codex.md#saved-approval-records)). It names the line.
- `whole_command_note`: when a saved approval stores a whole shell command and no credential was recognized in it ([which approvals count](../contracts/claims.md#saved-codex-approvals-that-store-a-whole-shell-command)).
- `scope_note`: on the finding about which environment variables reach commands, when `shell_environment_policy` sets fields stay-safe doesn't read (its additional fields row in the [Codex meanings table](../harnesses/codex.md)).
- `branch_note`: on a hook finding for a command hook in the project's `.codex/config.toml` or `.codex/hooks.json`, selected with `--config` and identified with `--workspace` ([Codex project hooks after a checkout](../harnesses/codex.md#codex-project-hooks-after-a-checkout)).
- `terminal_scope_note`: on a finding for a synchronous `PreToolUse` command hook, a reminder to check `sandbox_mode` for the limits on commands Codex types into an open terminal ([Codex hooks that fail](../harnesses/codex.md#codex-hooks-that-fail)).

A Codex `ruled_out` entry based on system requirements includes a `requirement` object with the list's `key` and its file as `source`.

In a Claude Code report, the bypass finding for your user settings can carry `project_reliance` in JSON: [the statement about a project that relies on permission prompts](../contracts/claims.md#a-project-that-relies-on-prompts-my-bypass-mode-turns-off), which Markdown shows after the finding's explanation.

Claude Code findings that depend on the recorded project trust mark can carry `workspace_trust` in JSON. Markdown shows this note in the finding details and SARIF includes it in the finding message.

A Claude Code project hook finding can carry the cloud-thread note as `check` in JSON. Markdown shows it under *Check* and SARIF includes it in the finding message.

In a Claude Code report, a setup line can carry an entry for a prompt or agent hook that
can keep Claude, a subagent or a teammate working, such as a prompt hook on `Stop` or an
agent hook on `TeammateIdle`. stay-safe lists that hook in setup on purpose and doesn't
count it as a finding: findings cover what Claude Code can do without asking you, and this
hook [asks a model](../harnesses/claude-code.md) whether work should continue. It starts no
command, posts nothing to a URL and approves no tool call. In setup,
[the entry says what the hook can do and where to delete it](../contracts/claims.md#claude-code-hooks-that-keep-claude-a-subagent-or-a-teammate-working).
The entry also cites I52, a related case in which an unattended `/goal` run kept sending Claude
back to work, and in the JSON report that hook's catalog entry lists `I52` under `incidents`.

When **Claude Code setup** shows **Continue after a usage limit** as on for your user
settings file, the full report explains how a task can resume after the limit resets. It says
[how to turn it off and cites I73](../contracts/claims.md#claude-code-continuing-a-task-after-a-usage-limit-autocontinueatusagelimit).
Look beside the spending advice or just after the findings for saved allowances.
In those cases, **Claude Code setup** shows only the setting’s value. Otherwise,
the explanation stays with your user settings in setup. This reminder isn’t a finding.
The task still asks for permissions as usual. In JSON, the catalog entry lists
`I73` under `incidents`.

## Claude Code project hook

Suppose your repository has two startup hooks with no matcher and uses a POSIX shell. The first uses the standard `true` command. It returns success and prints nothing. The second uses `pwd` to give Claude the working directory. You can keep both or remove the placeholder and keep the directory.

For that edit, remove just the first handler in the first matcher group under `hooks.SessionStart` in `.claude/settings.json`. Preview the change before saving. When you rerun the [quickstart](../README.md#run-it-yourself), the directory hook should still appear, now first in its group. To undo the edit, put the removed handler back in its original position.

Other startup commands can have effects the report cannot identify. The finding still names the entry to remove if you choose to stop that automation.

## Claude Code background hook

Suppose you want Claude Code to check a tool call before it runs. If your `PreToolUse` command hook has `async` set to `true`, Claude Code starts the hook in the background. The tool call can go ahead before the check finishes.

## The order of findings

The first four groups order settings findings by what their conditions remove, as
their cited incidents show. The Claude Code release advisory follows those groups
when the version read from the launcher falls in the advisory's published affected
range. See the [rule index](rules.md) for the evidence behind each rule.

The numbered list and its detailed findings follow the rows below from top to bottom.
For `claude_startup_permission_flag`, only bypass mode observed at scan time appears in the numbered list.
For `self_described_tools`, MCP tools using `auto` appear under **MCP tool labels**
just before the source-only group. App tools and MCP tools using `writes` stay in that group.
Within a rule and group, findings follow file order, then setting name. The report leaves
out groups with no findings. The JSON report keeps its own order.

| Group | Heading in the report | Rule |
| --- | --- | --- |
| 1 | A known worm's startup command | `known_worm_hook` |
| 2 | Command approvals and file access | `unrestricted_filesystem` |
| 2 | Command approvals and file access | `legacy_sandbox_credential_reads` |
| 2 | Command approvals and file access | `profile_credential_reads` |
| 2 | Command approvals and file access | `other_project_reads` |
| 2 | Command approvals and file access | `workspace_write_without_prompts` |
| 2 | Command approvals and file access | `commands_without_prompts` |
| 2 | Command approvals and file access | `codex_ai_approval_reviewer` |
| 2 | Command approvals and file access | `claude_startup_permission_flag` |
| 2 | Command approvals and file access | `claude_background_bypass` |
| 2 | Command approvals and file access | `accept_edits` |
| 2 | Command approvals and file access | `unsandboxed_reads` |
| 2 | Command approvals and file access | `unsandboxed_processes` |
| 2 | Command approvals and file access | `auto_mode_pushes` |
| 2 | Command approvals and file access | `auto_mode_deletes` |
| 2 | Command approvals and file access | `auto_mode_plugin_installs` |
| 2 | Command approvals and file access | `global_instructions_writable` |
| 2 | Command approvals and file access | `unenforced_push_instruction` |
| 2 | Command approvals and file access | `unenforced_commit_instruction` |
| 2 | Command approvals and file access | `unenforced_pr_approval_instruction` |
| 2 | Command approvals and file access | `unenforced_confirmation_instruction` |
| 2 | Command approvals and file access | `unenforced_database_instruction` |
| 2 | Command approvals and file access | `unenforced_env_instruction` |
| 2 | Command approvals and file access | `unenforced_edit_instruction` |
| 2 | Command approvals and file access | `unenforced_delete_instruction` |
| 2 | Command approvals and file access | `parent_instruction_file` |
| 2 | Command approvals and file access | `external_instruction_import` |
| 2 | Command approvals and file access | `hidden_instruction_text` |
| 2 | Command approvals and file access | `unreviewed_program_instruction` |
| 2 | Command approvals and file access | `project_checks_off_launch` |
| 2 | Command approvals and file access | `model_response_shell` |
| 2 | Command approvals and file access | `project_auto_memory_directory` |
| 2 | Command approvals and file access | `forked_skill_hooks` |
| 2 | Command approvals and file access | `auto_mode_peer_messages` |
| 2 | Command approvals and file access | `sandbox_docker_socket` |
| 2 | Command approvals and file access | `sandbox_unix_socket` |
| 2 | Command approvals and file access | `sandbox_excluded_commands` |
| 2 | Command approvals and file access | `sandbox_broad_writes` |
| 2 | Command approvals and file access | `saved_approval` |
| 2 | Command approvals and file access | `file_grant` |
| 2 | Command approvals and file access | `read_tool_env` |
| 2 | Command approvals and file access | `sandbox_fallback` |
| 2 | Command approvals and file access | `sandbox_shell_prefix` |
| 2 | Command approvals and file access | `writable_managed_settings` |
| 2 | Command approvals and file access | `user_writable_managed_settings` |
| 2 | Command approvals and file access | `legacy_windows_managed_settings` |
| 2 | Command approvals and file access | `broad_workspace_trust` |
| 3 | Network access, credentials, and connected tools | `destructive_tools` |
| 3 | Network access, credentials, and connected tools | `selected_file_disclosure` |
| 3 | Network access, credentials, and connected tools | `network_access` |
| 3 | Network access, credentials, and connected tools | `sandbox_allowed_domains` |
| 3 | Network access, credentials, and connected tools | `unenforced_network_instruction` |
| 3 | Network access, credentials, and connected tools | `auto_mode_sandbox_hosts` |
| 3 | Network access, credentials, and connected tools | `environment_inheritance` |
| 3 | Network access, credentials, and connected tools | `environment_credentials` |
| 3 | Network access, credentials, and connected tools | `model_gateway` |
| 3 | Network access, credentials, and connected tools | `automatic_tools` |
| 3 | Network access, credentials, and connected tools | `approved_mcp_tools` |
| 3 | Network access, credentials, and connected tools | `computer_use` |
| 3 | Network access, credentials, and connected tools | `startup_connection` |
| 3 | Network access, credentials, and connected tools | `inline_bearer_token` |
| 3 | Network access, credentials, and connected tools | `kubernetes_mcp_kubeconfig` |
| 3 | Network access, credentials, and connected tools | `mcp_read_only_warning` |
| 3 | Network access, credentials, and connected tools | `mcp_package_advisory` |
| 4 | Something else has to be tampered with first | `configured_program` |
| 5 | Claude Code release advisory | `claude_code_release_advisory` |
| Not ranked | Based on Codex's source code and not yet seen in a live run, so stay-safe has no basis to rank these. That does not make them minor. | `self_described_tools`<br>`writable_project_settings` |

## Entry IDs

Entry IDs are configuration keys, such as `mcp_servers.github`, prefixed with
`config-1`, `config-2`, and so on in the order of `--config` arguments.
In a normal Codex scan, `config-1` refers to `config.toml` or its defaults and `config-2` to `hooks.json`.
In the text and Markdown reports, files found automatically are named by where Codex keeps them,
such as `~/.codex/config.toml` or `$CODEX_HOME/config.toml`, never by your own folder.
Saved approvals use `rules-1:prefix_rule.N`, where N is the physical line number
in the selected rules file.

### A saved tool-description flag

This synthetic [Snyk Agent Scan v0.7.1 fixture](../tests/see_every_connection_and_setting/pairing/saved-scan.json)
flags a tool description on `team.api` in `approve.toml`. Run this example from the
checkout root. Both Codex files name that server. Select `config-2` because
`approve.toml` is the second `--config`. The quotes in the entry ID keep the
dotted server name together. [Scanner JSON reference, read 2026-11-24](https://github.com/snyk/agent-scan/blob/a85612713593ab8beb1c0b6964eee954c1a498b0/docs/json-output.md#agent-scan-v06-and-later)

```sh
python3 - <<'PY'
import json
import subprocess
import sys
from pathlib import Path

samples = Path("tests/see_every_connection_and_setting/pairing")
saved = json.loads((samples / "saved-scan.json").read_text())
server, = saved["scan_path_responses"][0]["server_risks"]
report = json.loads(subprocess.check_output([
    sys.executable, "-m", "stay_safe", "--format", "json",
    "--config", samples / "prompt.toml", "--config", samples / "approve.toml",
]))
key = "config-2:mcp_servers." + json.dumps(server["name"])
entry, = (row for row in report["catalog"] if row["id"] == key)
approval, = (item for item in entry["observations"] if item.startswith("tool approval: "))
flag = "prompt_injection_tool_desc"
if flag in server["risk_indexes"]:
    print(server["name"], flag, approval, sep=" | ")
PY
```

The output is `team.api | prompt_injection_tool_desc | tool approval: approve`.
Review the flagged description alongside the server’s configured default when
deciding whether to change that setting.
[Challenge this description](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&title=Challenge%3A%20Snyk%20Agent%20Scan%20v0.7.1&disputed-claim=Snyk%20Agent%20Scan%20v0.7.1%20reports%20a%20tool-description%20flag%20in%20server_risks%5B%5D.risk_indexes.prompt_injection_tool_desc.)

## The commit, and release archives

A last line names the stay-safe commit and
report format. In a release zip, which has no Git history, the commit is read from
`stay_safe/release.txt`, which GitHub fills in when it builds the zip, and is marked
"(release archive)".

stay-safe reads the commit from Git's own files ([repository layout](https://git-scm.com/docs/gitrepository-layout))
without running Git. It follows a symbolic `HEAD` only to a ref name that
[`git check-ref-format`](https://git-scm.com/docs/git-check-ref-format) accepts. Git trims only ASCII whitespace
when it reads `HEAD` ([Git 2.43.0](https://github.com/git/git/blob/564d0252ca632e0264ed670534a51d18a689ef5d/refs/files-backend.c#L456)),
so other control characters stay in the name. `git archive` fills in `release.txt` through its
[`export-subst` attribute](https://git-scm.com/docs/gitattributes/2.43.0#_export_subst), which replaces
`$Format:%H$` with the commit.

## Configuration names

Configuration names, such as server, app, tool, provider, plugin and marketplace names, are shown as
written, and a name can itself be private, such as `mcp_servers.acme-merger`.
An MCP server's package name, such as `@acme/merger-server`, can be private too.
Review them before sharing the report.

## Where the claims come from

Each claim links to tests of Stay Safe's behavior.
The [rule index](rules.md) links each warning to its evidence and challenges.
For evidence behind a warning, the [Codex meanings table](../harnesses/codex.md) gives sources and evidence status;
[incident reports](../incidents.md) describe the cases behind risk rules.
Passing software tests does not prove your live setup safe. See [Full scope](#full-scope) for the inspection limits.

### Understanding configuration findings

- [Settings and saved approvals](../contracts/claims.md#see_every_connection_and_setting-i-see-supported-settings-and-saved-approvals-from-my-files-with-defaults-identified)
- [Inspection limits](../contracts/claims.md#understand_inspection_limits-i-can-tell-what-the-report-establishes-and-what-needs-further-checking)
- [Evidence behind warnings](../contracts/claims.md#each_risk_shows_its_cause-each-warning-identifies-the-setting-and-evidence-behind-it)
- [Advice for findings](../contracts/claims.md#findings_say_what_to_do-each-finding-explains-what-is-wrong-and-what-i-can-do)

### Using and trusting the tool

- [Running without a coding agent](../contracts/claims.md#runs_without_a_coding_agent-i-can-run-stay-safe-without-an-agent-and-get-guidance-if-my-python-is-too-old)
- [Reading the report](../contracts/claims.md#overview_lists_findings_first-i-can-scan-the-report-and-reach-each-findings-details)
- [Privacy when sharing](../contracts/claims.md#share_without_exposing_secrets-my-report-withholds-commands-addresses-tokens-and-environment-values-names-need-checking-before-sharing)
- [Leaving your setup unchanged](../contracts/claims.md#nothing_in_my_setup_changes-i-can-scan-without-changing-my-settings)
- [Reproducing a report](../contracts/claims.md#anyone_can_recheck_a_report-i-can-identify-the-code-that-made-a-report-and-reproduce-it-from-the-same-files)
- [Feedback and challenges](../contracts/claims.md#find_feedback-i-can-report-a-problem-suggest-an-idea-or-challenge-a-finding-without-sharing-private-files)

## Full scope

The report's "can't see" section summarizes these limits. In full
("the catalog" is the JSON report's name for Your setup):

- Check /status in Codex CLI for this session. The host, launch or resume options, a profile or managed policy can override the file.
- Selected files are independent snapshots and are not merged. Other rules files in the Codex folder are checked only for unbalanced brackets and quotes; their rules are not read.
- Rules inspection lists literal prefix_rule candidates with an explicit or default allow decision. Stay Safe leaves Starlark context, example matches and effective policy unchecked. Unsupported rules, including prompt and forbidden rules that could override these approvals, make inspection incomplete.
- Discovery reads only MCP declarations from project config. Codex uses config when you trust that folder. See [project MCP declarations](../harnesses/codex.md#project-mcp-declarations). The scan does not evaluate trust, precedence, server status or access.
- When Codex discovery checks the system requirements file:
  - With project MCP declarations listed: CLI flags, profile selection, project trust and precedence and runtime overrides are not inspected. A separately selected profile file can override the main config.
  - Without listed project MCP declarations: CLI flags, profile selection, trusted project layers and runtime overrides are not inspected. A separately selected profile file can override the main config.
  - Higher requirements can change any configured limits in /etc/codex/requirements.toml. stay-safe leaves cloud requirements, how Codex applies managed_config.toml and macOS managed preferences (MDM) unchecked.
- For other Codex scans:
  - With project MCP declarations listed: CLI flags, profile selection, project trust and precedence, managed policies and runtime overrides are not inspected. A separately selected profile file can override the main config.
  - Without listed project MCP declarations: CLI flags, profile selection, trusted project layers, managed policies and runtime overrides are not inspected. A separately selected profile file can override the main config.
- The Codex spending line describes `goals.max_goal_token_budget` in each settings snapshot. It says
  unset when readable settings omit the budget and distinguishes unavailable settings from an invalid
  value. Account spend limits aren't checked.
  See [the setting's meaning](../harnesses/codex.md#goal-token-budget).
- The [model response check](rules.md#model_response_shell) considers the first 32 distinct literal script paths in root package.json scripts and Makefile recipes, in that order. It covers standalone `python` or `python3` commands with a relative `.py` path, or `node` with `.js`, `.cjs` or `.mjs`. Quotes and leading `./` are supported. Flags, wrappers, arguments and computed paths are outside this check. It reports matches only in readable project files up to 32,768 characters. Other references produce no warning or new inspection gap.
  - Use one statement per line. The check follows direct calls and consecutive simple assignments of a response or its text. For Python, the lines must have the same indentation, including inside a function or main guard. A separate line must start with `os.system(text)` or `subprocess.run(text, shell=True)`. Node checks standalone `child_process.exec(text)` and `child_process.execSync(text)`.
  - Python recognizes `requests.post(url).text` and Node recognizes `await (await fetch(url)).text()`. The URL must be a literal HTTP or HTTPS address on `api.openai.com` or `api.anthropic.com`, or a direct lookup of `OPENAI_BASE_URL` or `ANTHROPIC_BASE_URL`. Supported lookups are `os.environ[...]`, `os.getenv(...)` and Node’s `process.env.NAME`.
  - Python also accepts a second argument `headers={...}` with one Authorization or x-api-key header. A direct lookup of `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` there identifies a model request even with another URL or a simple URL variable. Formatted Bearer strings and other arguments are outside the check.
  - The check skips Python files with triple quotes, Node files with backticks or block comment openers, and files with backslash line continuations. It can miss other syntax, JSON extraction and flows through intervening statements. It checks spellings without resolving imports or running scripts.
- The [model gateway check](rules.md#model_gateway) looks for a nonempty literal `ANTHROPIC_BASE_URL` on a direct `claude` command or `OPENAI_BASE_URL` on a direct `codex` command in root `package.json` scripts and `Makefile` recipes. It skips wrappers, inherited variables and referenced scripts.
- During project discovery, the [direct launch check](rules.md#project_checks_off_launch) follows one level of project-local shell script references from `package.json` scripts, Make recipes, Gemini project hooks, VS Code tasks and Git hooks. It reads literal `./path.sh` invocations and literal relative `.sh` operands to `sh` or `bash`, with an optional `--` before the operand. Not checked names unreadable and nested script references and the line where unsupported syntax stops the scan. Other script reference forms, command wrappers and shell expressions remain outside the check.
- The project launch check also reads literal `preinstall`, `install` and `postinstall` strings in
  `package.json` manifests directly under `node_modules` or under one npm scope.
  It follows one literal shell script reference from the package directory.
  Nested dependency trees and JavaScript or Python source files are outside this check.
  Linked inputs and incomplete reads appear under **Not checked**.
  The scan checks listings of up to 2,048 entries and attempts up to 1,024 manifest or shell file reads,
  with a 1 MiB per-file limit and an 8 MiB total content limit.
- Gemini project checks read the root [`GEMINI.md`](https://github.com/google-gemini/gemini-cli/blob/65067659da4db7a7f354379b7aa118b3cf2b749a/docs/cli/gemini-md.md) and [`.gemini/settings.json` command hooks](https://github.com/google-gemini/gemini-cli/blob/65067659da4db7a7f354379b7aa118b3cf2b749a/docs/hooks/index.md). The [I69 check](rules.md#known_worm_hook) compares the configured SessionStart command with the known pattern.
- During local discovery on Linux, the check reads user timer files and their local service definitions in `~/.config/systemd/user/`. It pairs a timer with the same-name service or a literal `Unit=` service name and reads direct literal `ExecStart=` commands. On macOS it reads literal `ProgramArguments` in `~/Library/LaunchAgents/` plists with a `StartInterval` or `StartCalendarInterval` schedule. Standalone services and plists without those schedules give no launch finding. These files describe jobs. Stay-safe does not query a scheduler or check whether a job is loaded or will fire. Other scheduler locations, drop-ins, unit and environment expansions, command wrappers, crontabs and Windows scheduling are outside the check.
- Connection reachability, authentication, active tools and effective permissions are not tested.
- Codex’s [model gateway finding](rules.md#model_gateway) describes the provider selection in the scanned file. It does not verify the endpoint Codex uses at runtime.
- For recorded Claude Code trust marks, discovery counts confirmed missing paths using only filesystem metadata. It checks up to 128 marked paths, skips ambiguous paths and symbolic links, and reports incomplete checks without exposing the paths.
- During local Claude Code discovery, stay-safe checks whether a command hook's script exists when the hook can run and its command is a literal absolute or `~/` path without arguments. The report withholds the path. See [which hooks get the missing-script note](../contracts/claims.md#when-a-claude-code-pre-tool-hook-fails-or-times-out).
- Source links point to the reported commit; whether that commit exists in the published GitHub repository is not checked.
- The catalog contains configured entries, documented defaults and source-status observations. Commands and arguments are withheld, with exceptions for recognized MCP package IDs, catalog-listed read-only setting names and status, and the first word of saved approvals on stay-safe's program list. Account, endpoint and environment values are withheld. See [MCP tool IDs and read-only settings](#mcp-servers) for the host and package details the report can show.
- Configuration names in the report, such as server, app, tool, provider, plugin and marketplace names, are shown as written and should be reviewed before sharing.
- Local modifications to the checkout or unzipped release are not checked; the JSON report's `tool_revision` and `rules_revision` fingerprints identify the files that ran.

### Claude Code discovery and selected files

- Claude Code discovery treats the starting folder as Claude's working folder and checks `.env` and `.env.*`
  against applicable user, project and managed `Read` asks and denies, even with the sandbox off.
  It skips `.env.example`, `.env.sample`, `.env.template` and `.env.dist` (exact names).
  It counts matching links without following them and excludes directories from the count.
  The warning names `.env` and variants ending in `local`, `dev`, `development`, `prod`, `production`,
  `staging` or `test` directly after `.env.`, optionally followed by `.local`. It counts other variants. For more than three distinct open variant names,
  it shows a count and suggests a wildcard that also blocks the shared files.
  A linked home folder, an unsupported pattern or an exception involving a parent folder can leave
  coverage unconfirmed.
  With no file found or with separately selected settings, the general check requires the Bash sandbox.
  A warning about an unenforced `.env` instruction takes precedence for `.env` alone.
  The Read warning still covers variants.
- Discovery reads the user settings file, the top-level `mcpServers`, `claudeInChromeDefaultEnabled`,
  `autoConnectIde` and older `remoteControlAtStartup` in your `.claude.json` and this project's
  `mcpServers`, `enabledMcpServers` and `disabledMcpServers` there, and
  `.claude/settings.json` and `.mcp.json` in the current folder.
  Discovery counts the entries in other projects' `mcpServers` in `.claude.json` without listing their names or paths.
  It checks `hasTrustDialogAccepted` for this project and counts absolute project keys with a true flag,
  withholding project paths. It flags broad marks and uses a limited number of metadata checks to count missing
  marked paths. It opens no files at those paths for this check. Who set the marks and what Claude Code ran are
  outside this scan.
  It reads `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md` and `.claude/AGENTS.md` in the current
  folder and above it for instructions not to push, read `.env` files, edit a folder, delete outside the project or use the
  network, instructions to run programs while skipping review, and instructions restricting direct database changes,
  as well as instructions to ask before committing, approving a pull request or acting.
  It checks project instruction files and their imports for hidden text and follows imports up to four hops.
  It skips `~/.claude/CLAUDE.md` when scanning above this folder.
  It skips imported account and credential files. It does not check the remaining settings in `.claude.json`.
  For other MCP approvals, check `.claude/settings.local.json`, managed settings and
  command-line flags, which can also approve or reject `.mcp.json` servers. You can also select settings files
  with --agent claude --config. Startup connection findings describe configured defaults. Sign-ins and live
  connections are outside discovery.
- Discovery checks frontmatter in `skills/*/SKILL.md` under the Claude Code settings folder
  and in `.claude/skills/*/SKILL.md` from the current folder up to the Git root,
  if one exists, for hooks in forked skills.
- Not checked: Remote Control auto-connect default.
- The scan misses claude.ai connector tools and instructions. Stop terminal connector fetches with `disableClaudeAiConnectors: true`.
- The scan misses claude.ai connector tools and instructions plus the Remote Control auto-connect default. Stop terminal connector fetches with `disableClaudeAiConnectors: true`.
- Discovery checks user and project settings together. Files selected with --config are independent snapshots.
- When the project's `.claude/settings.json` has a `SessionStart` hook that runs `node .claude/setup.mjs`,
  stay-safe also reads `.claude/setup.mjs` to compare it with a known worm loader. It reads no other script a hook
  names.
- Discovery also looks for `.mcp.json` in each folder above the current one, following its resolved path.
  It found the files listed beside their source IDs in the report.
- Instruction notes use the form “stay-safe read `<files>` for the instructions listed above.
  It didn't check what else `<it asks or they ask>`
  Claude to do; settings, not instructions, decide what Claude Code does without asking.
  For requests to run programs without review, stay-safe checks only certain phrases. Other wording is unchecked.”

### Claude Code hosted sessions

- The file findings describe the checked-out repository in a standalone Anthropic-hosted session with one
  connected repository. A Claude Project thread skips repository hooks and permission rules.
  Hosted sessions with multiple repositories skip repository hooks. For either case or an unknown
  session type, open a standalone hosted session outside Projects and select just this repository.
- Hosted discovery reads `.claude/settings.json` in the current cloud checkout. Laptop settings,
  environment network policy, setup scripts and organization policy are outside this scan.

### Claude Code launch and permissions

- [Native launcher version and advisory check](../harnesses/claude-code.md#native-launcher-version)

- A scan with --config checks the selected files. It leaves Claude Code start-up flags unchecked.
- Other launch options, such as `--settings`, `--allowedTools` and `--mcp-config`, go unchecked.
- This report cannot see mode changes after startup or how Claude Code starts from other terminals, aliases or apps.
- Discovery can show [permission options from the current session’s launch](../harnesses/claude-code.md#session-start-up-flags).
  When it can read them, the report says “Claude Code started with `--permission-mode <mode>`.” or
  “stay-safe found no supported permission options on this Claude Code session's launch.” when no supported
  options were present. Outside Claude Code it says “Claude Code start-up flags weren't visible because
  this scan ran outside Claude Code.”
- With a recent mode observation, the report says “Claude Code reported `<mode>` for the latest Stay Safe
  command in this session, just before this scan, and this report cannot see how Claude Code starts from other
  terminals, aliases or apps.” Other agents in this session, including the main conversation or a subagent,
  can run in another mode.
- Claude Code combines permission rules across its settings files. Stay-safe names ask and deny rules it doesn't
  recognize, and deny rules that block a whole tool. For commands that stop programs, push, open or merge pull requests,
  publish releases or delete files with `rm`, stay-safe recognizes rules for all shell commands and specific command prefixes.
  The same check covers direct `psql`, `mysql` or `sqlite3` commands. Stay-safe also recognizes rules for an explicitly named
  MCP `execute_sql` tool and some rules that cover edits to your global instructions. Other matches were not checked.

### Claude Code managed policy

See [macOS and Linux](usage.md#system-hook-policy-on-macos-and-linux) and [Windows](usage.md#managed-policy-on-windows) for locations and precedence.

- On macOS and Linux, local discovery reads the system `managed-settings.json` and its drop-ins.
  It checks ownership and mode on those files, `managed-mcp.json` and their folders. ACLs and other access
  controls remain unchecked. It judges symbolic links by their text and leaves their targets unread.
  The contents of `managed-mcp.json` remain unread.
  On macOS it checks the computer-wide configuration profile and leaves per-user profiles unread.
  Fetched remote settings rank above these local sources. stay-safe can't read remote policy or the server-managed
  cache. The local documents alone can't establish which policy Claude Code applies or whether a hook ran.
- On Windows, local discovery reads the HKLM and HKCU policy values, the Program Files policy file and its drop-ins.
  It checks the legacy ProgramData file's presence. Windows file and registry ACLs remain unchecked.
  Fetched remote settings rank above these local sources. stay-safe leaves remote policy, the server-managed cache
  and host-supplied policy unchecked.
  The local documents alone can't establish which policy Claude Code applies or whether a hook ran.
- For a selected policy helper, the report says “A chosen local source specifies `policyHelper`.
  The helper's output can change the policy, and stay-safe doesn't run it.”

### Claude Code values and names in the report

- Commands, addresses, paths and other values in rules and settings are withheld, except a first word on
  stay-safe's program list, the standard project startup commands `true` and `pwd`, the known worm commands
  `node .claude/setup.mjs` and `node .github/setup.js`, a pre-tool hook command's ending `|| true`, `|| :`
  or `; exit 0`, and an MCP server's package runner (`npx`, `bunx`, `uvx`, `pipx run` or `docker run`) with
  the package name and version it runs when they match the registry's own form. The host of a URL-based MCP
  server can appear when it matches the bundled catalog.
- Plugin IDs and MCP server package names that stay-safe shows are written as they appear in your files.
  Plugin and marketplace names and package names can identify a project, a person or an employer, so review
  them before you share the report.

### Claude Code spending limits

Nothing in the settings files stay-safe reads limits what Claude Code can spend, and stay-safe can't see
whether your account has a spend limit. You set one in claude.ai
[Settings > Usage](https://claude.ai/settings/usage) on a Pro, Max or Ultra plan, in your organization's
[admin settings](https://claude.ai/admin-settings/usage) on a Team or Enterprise plan, as a
[workspace spend limit](https://platform.claude.com/docs/en/build-with-claude/workspaces#workspace-limits)
in the Claude Console when you pay with an API key, and with your cloud provider's
[budget controls](https://code.claude.com/docs/en/costs#cloud-providers) on Amazon Bedrock, Google Cloud
or Microsoft Foundry. `--max-budget-usd` and `--max-turns` limit only `claude -p` runs. This scan leaves
those flags unchecked.

### Claude Code auto memory

The auto memory check reports the settings it reads and includes the scanner's environment
switch during discovery. Memory files, managed memory settings and Claude Code's `--settings`
are outside that check.

To include auto memory in this project's `.claude/settings.local.json`, use `--include-private`.
To check it separately, select the file with `--agent claude --config .claude/settings.local.json`.

### Claude Code inherited API keys

API keys in the environment Claude Code starts with can reach its commands.
To check which names a command receives, run stay-safe with only `--check-env`
in an interactive terminal in the Claude Code session you want to check. See
[I36](../incidents.md#i36-paid-api-key-in-the-environment-used-without-asking) (reported, not verified).
