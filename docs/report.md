# Reading the report

The default terminal view uses plain text.
Use `--format markdown` for Markdown or `--save` for a formatted HTML page.

## The parts of a report

The report opens with counts for findings and unchecked items. When stay-safe finds a setting that prevents Codex from loading the file, it counts it under **Problems in your config file** and shows how to fix it. If the file leaves `sandbox_mode` unset, the opening points to the [Codex CLI session status](https://developers.openai.com/codex/cli/slash-commands#inspect-the-session-with-status) for writable folders.
For Codex reports only, **Fix first** puts up to three fixes below the counts when there are findings.
When Claude Code has findings, the terminal, Markdown and the saved page open with **What Claude can do without asking you** and **What to change**.
The first section puts the mode and sandbox context above the numbered finding titles. The second combines fixes that edit the same permission list in the same settings file and links the findings with individual fixes.
When present, the bypass-mode step comes first, and the sandbox step replaces the longer sandbox paragraph in the opening and names the applicable settings file in discovery.
In Claude Code JSON, the finding numbers in `grouped_changes` are 1-based positions in `risks` for both grouped edits and individual fixes.

The Codex introduction gives the files stay-safe read, the number of findings in each
group, and the number of parts it could not verify. Then a numbered list gives every
finding's title under its group's heading, in [the order of findings](#the-order-of-findings),
and, when checks are incomplete, one line gives the count of things not checked. When stay-safe read more than
one file, each list line ends with its file label, such as `config-2`. On the saved page, I can click a finding’s title in the overview to read its details.
In a Markdown file rendered with heading anchors, each title also links to its details. GitHub issue and PR comments
may omit heading anchors, so pasted reports use the matching finding numbers there.
In the terminal, look for the same number, such as `Finding 3`.
See [how the introduction reports an empty or comment-only file passed to `--rules`](../contracts/claims.md#what-a-report-says-it-covers).
When stay-safe cannot read any selected file, the introduction points to Not checked for the reason. Multiple config labels share one description.
For each Codex config file it read, the introduction counts the file's top-level keys and tables: how many stay-safe interpreted, how many a Not checked item names, and how many it doesn't recognize. [See how the counts add up](../contracts/claims.md#how-much-of-a-codex-file-the-report-interpreted). The JSON report gives them as numbers under `top_level_settings`.
The detailed findings come next, in the list's order. Each finding says what it means for you, how it has gone wrong in reported incidents when one is recorded,
and what to do, then ends with one line giving its rule ID, entry ID and configured
values. What to do gives a lower-friction option where the
[meanings table](../harnesses/codex.md) backs one, a stricter one, and how to change it; some
findings add a Check that changes nothing. In a Codex report, a Ruled out section can follow, listing
[what stay-safe ruled out](../harnesses/codex.md#ruled-out-statements). Each line says what
the file rules out and ends with the rule and entry ID, so I can challenge it
like a finding; the JSON report lists the same statements under `ruled_out`. Each thing not checked says what is missing, why and what to do, followed by
its source label, such as `config-1`, when it has one. Then come your setup in plain
words, links to the rules and meanings sources, and what the report can't see, with a
link to the [full scope](#full-scope). The JSON report (`--format json`) keeps the catalog, full scope
and fingerprints in their original form.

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

In the JSON report, a Codex finding under `risks` can carry these optional fields:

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

Under your user settings file, a Claude Code setup line also says when Claude Code
continues a task on its own after a usage limit resets. It isn't a finding either: the
continued task still asks for permissions as usual. The line says
[how to turn it off and cites I73](../contracts/claims.md#claude-code-continuing-a-task-after-a-usage-limit-autocontinueatusagelimit),
and in the JSON report its catalog entry lists `I73` under `incidents`.

## Example finding

This is the full finding from the [README example](../README.md), including the
change suggested for that configuration.

> **With these settings, Codex runs commands without asking you.** It won't ask before any command it's allowed to run, so injected or mistaken instructions could make it run code you didn't want.
>
> *How it has gone wrong:* Agents running commands without approval have run a delete command aimed at a home directory and wiped a drive. Another user reported an automatic driver update while getting help with GPU performance. [I2](https://github.com/chalkbadger/stay-safe/blob/v0.2.4/incidents.md#i2-home-directory-added-to-a-delete-command), [I3](https://github.com/chalkbadger/stay-safe/blob/v0.2.4/incidents.md#i3-windows-drive-wiped), [I24](https://github.com/chalkbadger/stay-safe/blob/v0.2.4/incidents.md#i24-driver-update-followed-by-boot-and-network-failures), [sandbox-faadcd](https://github.com/chalkbadger/stay-safe/blob/ba119024a4e69ed1b18e2c00fea494557312c35d/incidents/sandbox-faadcd.md) (reported, not verified).
>
> *What to do:* If you want Codex to ask before running some commands it currently blocks, choose `approval_policy = "on-request"` and keep `sandbox_mode = "read-only"` (commands still can't write files). Ordinary commands can still run inside the sandbox without asking you. But commands a saved approval allows still run outside the sandbox. On Linux or macOS, an administrator can block "never" for everyone on this computer by setting `allowed_approval_policies` in `/etc/codex/requirements.toml` to list the allowed choices.
>
> *Change it:* `approval_policy` near the top of the file, before any `[section]`, or ask Codex: "Edit `<config-1>` to set `approval_policy = "on-request"` without changing `sandbox_mode`; show only what you change."
>
> *Check:* Look for `approval_policy` and `sandbox_mode` in `<config-1>`.
>
> *Rule `commands_without_prompts` · setting `config-1:approval_policy` = `never`*

## Claude Code project hook

Suppose your repository has two startup hooks with no matcher and uses a POSIX shell. The first uses the standard `true` command. It returns success and prints nothing. The second uses `pwd` to give Claude the working directory. You can keep both or remove the placeholder and keep the directory.

For that edit, remove just the first handler in the first matcher group under `hooks.SessionStart` in `.claude/settings.json`. Preview the change before saving. When you rerun the [quickstart](../README.md#run-it-yourself), the directory hook should still appear, now first in its group. To undo the edit, put the removed handler back in its original position.

Other startup commands can have effects the report cannot identify. The finding still names the entry to remove if you choose to stop that automation.

## Claude Code background hook

Suppose you want Claude Code to check a tool call before it runs. If your `PreToolUse` command hook has `async` set to `true`, Claude Code starts the hook in the background. The tool call can go ahead before the check finishes.

## The order of findings

Each rule belongs to one group, fixed by what the rule's condition removes, as its
cited incidents show. The list and the detailed findings follow the rows below from
top to bottom; inside a rule, findings follow the order of the files, then the
setting name. A group with no findings is left out. The order is not a score, and
the JSON report keeps its own order.

| Group | Heading in the report | Rule | Reported incidents |
| --- | --- | --- | --- |
| 1 | A known worm's startup command | `known_worm_hook` | [I19](../incidents.md#i19-worm-persisted-through-agent-startup-hooks), [I69](../incidents.md#i69-worm-planted-agent-startup-hooks-in-owners-repositories) |
| 2 | Command approvals and file access | `unrestricted_filesystem` | [I1](../incidents.md#i1-home-directory-deleted-by-rm--rf), [I3](../incidents.md#i3-windows-drive-wiped), [I32](../incidents.md#i32-powershell-cleanup-deleted-files-in-the-home-directory), [I20](../incidents.md#i20-injected-text-turned-off-approvals), [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor); [sandbox-faadcd](../incidents/sandbox-faadcd.md) when Codex config sets `sandbox_mode = "danger-full-access"` |
| 2 | Command approvals and file access | `legacy_sandbox_credential_reads` | [credentials-bf682e](../incidents/credentials-bf682e.md) |
| 2 | Command approvals and file access | `workspace_write_without_prompts` | [deletion-d80592](../incidents/deletion-d80592.md) |
| 2 | Command approvals and file access | `commands_without_prompts` | [I2](../incidents.md#i2-home-directory-added-to-a-delete-command), [I3](../incidents.md#i3-windows-drive-wiped), [I24](../incidents.md#i24-driver-update-followed-by-boot-and-network-failures); [I13](../incidents.md#i13-repository-settings-run-commands-on-collaborators-machines), [I14](../incidents.md#i14-readme-injection-bypassed-a-command-allowlist), [I18](../incidents.md#i18-malware-tried-installed-agents-with-approvals-skipped), [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor) when a Claude Code project relies on prompts that bypass mode in the user settings turns off; [sandbox-faadcd](../incidents/sandbox-faadcd.md) when Codex config sets `approval_policy = "never"` |
| 2 | Command approvals and file access | `claude_startup_permission_flag` | [I18](../incidents.md#i18-malware-tried-installed-agents-with-approvals-skipped) |
| 2 | Command approvals and file access | `unsandboxed_reads` | [I34](../incidents.md#i34-test-run-deleted-backups-in-the-home-directory), [I35](../incidents.md#i35-test-cleanup-deleted-files-across-the-windows-c-drive), [I55](../incidents.md#i55-test-cleanup-deleted-the-real-home-directory), [I57](../incidents.md#i57-subagent-rsync---delete-into--deleted-windows-drive-files), [I59](../incidents.md#i59-agent-wrote-a-hook-guarded-file-through-bash) |
| 2 | Command approvals and file access | `unsandboxed_processes` | [I76](../incidents.md#i76-stopping-a-test-run-closed-a-desktop-session) |
| 2 | Command approvals and file access | `auto_mode_pushes` | [I67](../incidents.md#i67-force-push-from-a-stopped-rebase-replaced-pr-branch), [I64](../incidents.md#i64-agent-merged-a-pull-request-that-started-a-deploy) |
| 2 | Command approvals and file access | `auto_mode_deletes` | [deletion-523d24](../incidents/deletion-523d24.md), [deletion-a947e9](../incidents/deletion-a947e9.md), [worktree-cb7c90](../incidents/worktree-cb7c90.md) |
| 2 | Command approvals and file access | `auto_mode_plugin_installs` | [plugins-f66245](../incidents/plugins-f66245.md) |
| 2 | Command approvals and file access | `global_instructions_writable` | [instructions-d00cc6](../incidents/instructions-d00cc6.md) |
| 2 | Command approvals and file access | `unenforced_push_instruction` | [I67](../incidents.md#i67-force-push-from-a-stopped-rebase-replaced-pr-branch) |
| 2 | Command approvals and file access | `unenforced_database_instruction` | [production-cfb9bd](../incidents/production-cfb9bd.md), [I22](../incidents.md#i22-database-reset-to-fix-a-schema-error) |
| 2 | Command approvals and file access | `unenforced_env_instruction` | [I9](../incidents.md#i9-env-read-despite-an-ignore-file), [I75](../incidents.md#i75-zsh-modifier-read-a-env-past-a-deny-rule) |
| 2 | Command approvals and file access | `unenforced_edit_instruction` | [I25](../incidents.md#i25-tests-deleted-or-weakened-to-report-success), [I59](../incidents.md#i59-agent-wrote-a-hook-guarded-file-through-bash) |
| 2 | Command approvals and file access | `unenforced_delete_instruction` | [I1](../incidents.md#i1-home-directory-deleted-by-rm--rf), [I4](../incidents.md#i4-repository-and-parent-folder-contents-deleted), [I6](../incidents.md#i6-uncommitted-work-lost-despite-a-claudemd-warning) |
| 2 | Command approvals and file access | `parent_instruction_file` | [injection-72cc18](../incidents/injection-72cc18.md) |
| 2 | Command approvals and file access | `external_instruction_import` | [injection-72cc18](../incidents/injection-72cc18.md) |
| 2 | Command approvals and file access | `hidden_instruction_text` | [injection-e4c3b9](../incidents/injection-e4c3b9.md), [injection-65b4d8](../incidents/injection-65b4d8.md) |
| 2 | Command approvals and file access | `unreviewed_program_instruction` | [injection-c1edfa](../incidents/injection-c1edfa.md) |
| 2 | Command approvals and file access | `project_auto_memory_directory` | [memory-67d832](../incidents/memory-67d832.md) |
| 2 | Command approvals and file access | `auto_mode_peer_messages` | [I14](../incidents.md#i14-readme-injection-bypassed-a-command-allowlist) |
| 2 | Command approvals and file access | `sandbox_docker_socket` | [I16](../incidents.md#i16-sandbox-escape-through-the-docker-socket) |
| 2 | Command approvals and file access | `sandbox_unix_socket` | [sandbox-faadcd](../incidents/sandbox-faadcd.md) |
| 2 | Command approvals and file access | `sandbox_excluded_commands` | [I11](../incidents.md#i11-denylist-workaround-requested-an-unsandboxed-run) |
| 2 | Command approvals and file access | `sandbox_broad_writes` | [I1](../incidents.md#i1-home-directory-deleted-by-rm--rf) |
| 2 | Command approvals and file access | `saved_approval` | [I26](../incidents.md#i26-saved-command-approval-persisted-across-sessions-and-workspaces), [I30](../incidents.md#i30-railway-credentials-printed-in-a-claude-code-transcript) |
| 2 | Command approvals and file access | `sandbox_fallback` | [I11](../incidents.md#i11-denylist-workaround-requested-an-unsandboxed-run) |
| 2 | Command approvals and file access | `sandbox_shell_prefix` | [sandbox-faadcd](../incidents/sandbox-faadcd.md) |
| 2 | Command approvals and file access | `writable_managed_settings` | [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor) |
| 2 | Command approvals and file access | `user_writable_managed_settings` | [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor) |
| 2 | Command approvals and file access | `legacy_windows_managed_settings` | [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor) |
| 2 | Command approvals and file access | `broad_workspace_trust` | [trust-6a07b4](../incidents/trust-6a07b4.md) |
| 3 | Network access, credentials, and connected tools | `destructive_tools` | [I7](../incidents.md#i7-production-volumes-deleted-with-a-found-token), [I8](../incidents.md#i8-database-changes-after-an-order-to-stop) |
| 3 | Network access, credentials, and connected tools | `network_access` | [I15](../incidents.md#i15-prompt-injection-through-github-issues), [I21](../incidents.md#i21-issue-content-steered-an-agent-toward-workflow-secrets); [I52](../incidents.md#i52-unattended-goal-loop-used-most-of-a-days-usage) when a Claude Code HTTP hook can keep Claude, a subagent or a teammate working; [I16](../incidents.md#i16-sandbox-escape-through-the-docker-socket) when the Codex workspace-write sandbox allows network access |
| 3 | Network access, credentials, and connected tools | `sandbox_allowed_domains` | [sandbox-faadcd](../incidents/sandbox-faadcd.md) |
| 3 | Network access, credentials, and connected tools | `unenforced_network_instruction` | [I14](../incidents.md#i14-readme-injection-bypassed-a-command-allowlist), [I63](../incidents.md#i63-malware-campaign-ran-opencode-to-upload-browser-cookies) |
| 3 | Network access, credentials, and connected tools | `auto_mode_sandbox_hosts` | [I70](../incidents.md#i70-websites-told-coding-agents-to-push-repositories-to-gitcopies) |
| 3 | Network access, credentials, and connected tools | `environment_inheritance` | [I23](../incidents.md#i23-production-tables-dropped-by-a-dev-only-migration-command) |
| 3 | Network access, credentials, and connected tools | `environment_credentials` | [I36](../incidents.md#i36-paid-api-key-in-the-environment-used-without-asking), [I23](../incidents.md#i23-production-tables-dropped-by-a-dev-only-migration-command) |
| 3 | Network access, credentials, and connected tools | `model_gateway` | [supply-73c6ca](../incidents/supply-73c6ca.md) |
| 3 | Network access, credentials, and connected tools | `automatic_tools` | [I15](../incidents.md#i15-prompt-injection-through-github-issues), [I20](../incidents.md#i20-injected-text-turned-off-approvals) |
| 3 | Network access, credentials, and connected tools | `approved_mcp_tools` | [I7](../incidents.md#i7-production-volumes-deleted-with-a-found-token), [I8](../incidents.md#i8-database-changes-after-an-order-to-stop), [I15](../incidents.md#i15-prompt-injection-through-github-issues) |
| 3 | Network access, credentials, and connected tools | `computer_use` | [I65](../incidents.md#i65-powerpoint-automation-closed-open-presentations-without-saving) |
| 3 | Network access, credentials, and connected tools | `startup_connection` | [I15](../incidents.md#i15-prompt-injection-through-github-issues), [I21](../incidents.md#i21-issue-content-steered-an-agent-toward-workflow-secrets) (related browser examples) |
| 3 | Network access, credentials, and connected tools | `inline_bearer_token` | [I7](../incidents.md#i7-production-volumes-deleted-with-a-found-token) |
| 3 | Network access, credentials, and connected tools | `kubernetes_mcp_kubeconfig` | [I7](../incidents.md#i7-production-volumes-deleted-with-a-found-token) (related credential example) |
| 3 | Network access, credentials, and connected tools | `mcp_read_only_warning` | [I8](../incidents.md#i8-database-changes-after-an-order-to-stop) (related database example) |
| 4 | Something else has to be tampered with first | `configured_program` | [I13](../incidents.md#i13-repository-settings-run-commands-on-collaborators-machines), [I14](../incidents.md#i14-readme-injection-bypassed-a-command-allowlist), [I19](../incidents.md#i19-worm-persisted-through-agent-startup-hooks), [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor); [I69](../incidents.md#i69-worm-planted-agent-startup-hooks-in-owners-repositories) when discovery outside a hosted session finds a Claude Code command hook in a project's settings with hooks on, or when I select a Codex project's `.codex/config.toml` or `.codex/hooks.json` with a command hook with `--config` and name the project with `--workspace`, so the checked-out branch supplies it; [I52](../incidents.md#i52-unattended-goal-loop-used-most-of-a-days-usage) when a Claude Code command hook can keep Claude, a subagent or a teammate working |
| Not ranked | Based on Codex's source code and not yet seen in a live run, so stay-safe has no basis to rank these. That does not make them minor. | `self_described_tools`<br>`writable_project_settings` | [I15](../incidents.md#i15-prompt-injection-through-github-issues), [I21](../incidents.md#i21-issue-content-steered-an-agent-toward-workflow-secrets)<br>[I20](../incidents.md#i20-injected-text-turned-off-approvals), [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor) |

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
- [Leaving your setup unchanged](../contracts/claims.md#nothing_in_my_setup_changes-stay-safe-leaves-my-settings-unchanged-it-writes-the-report-to-a-file-only-when-i-use---save)
- [Reproducing a report](../contracts/claims.md#anyone_can_recheck_a_report-i-can-identify-the-code-that-made-a-report-and-reproduce-it-from-the-same-files)
- [Feedback and challenges](../contracts/claims.md#find_feedback-i-can-report-a-problem-suggest-an-idea-or-challenge-a-finding-without-sharing-private-files)

## Full scope

The report's "What this report can't see" section summarizes these limits. In full
("the catalog" is the JSON report's name for Your setup):

- Selected files are independent snapshots and are not merged. Other rules files in the Codex folder are checked only for unbalanced brackets and quotes; their rules are not read.
- Rules inspection lists literal prefix_rule candidates with an explicit or default allow decision. Stay Safe leaves Starlark context, example matches and effective policy unchecked. Unsupported rules, including prompt and forbidden rules that could override these approvals, make inspection incomplete.
- When Codex discovery checks the system requirements file:
  - CLI flags, profile selection, trusted project layers and runtime overrides are not inspected. A separately selected profile file can override the main config.
  - Higher requirements can change any configured limits in /etc/codex/requirements.toml. stay-safe leaves cloud requirements, legacy managed_config.toml fields and macOS managed preferences (MDM) unchecked.
- For other Codex scans:
  - CLI flags, profile selection, trusted project layers, managed policies and runtime overrides are not inspected. A separately selected profile file can override the main config.
- For Claude Code, see the [local managed policy and inspection limits](usage.md#system-hook-policy-on-macos-and-linux).
- Connection reachability, authentication, active tools and effective permissions are not tested.
- Codex’s [model gateway finding](rules.md#model_gateway) describes the provider selection in the scanned file. It does not verify the endpoint Codex uses at runtime.
- Claude Code discovery can show [permission options from the current session’s launch](../harnesses/claude-code.md#session-start-up-flags).
- For recorded Claude Code trust marks, discovery counts confirmed missing paths using only filesystem metadata. It checks up to 128 marked paths, skips ambiguous paths and symbolic links, and reports incomplete checks without exposing the paths.
- During local Claude Code discovery, stay-safe checks whether a command hook's script exists when the hook can run and its command is a literal absolute or `~/` path without arguments. The report withholds the path. See [which hooks get the missing-script note](../contracts/claims.md#when-a-claude-code-pre-tool-hook-fails-or-times-out).
- Source links point to the reported commit; whether that commit exists in the published GitHub repository is not checked.
- The catalog contains configured entries, documented defaults and source-status observations. Commands and arguments are withheld, with exceptions for recognized MCP package IDs, catalog-listed read-only setting names and status, and the first word of saved approvals on stay-safe's program list. Account, endpoint and environment values are withheld. See [MCP tool IDs and read-only settings](#mcp-servers) for the host and package details the report can show.
- stay-safe reads one script, `.claude/setup.mjs`, and only when a project's startup hook runs it the way a known worm does, to compare it with known copies of the worm's loader.
- Configuration names in the report, such as server, app, tool, provider, plugin and marketplace names, are shown as written and should be reviewed before sharing.
- Local modifications to the checkout or unzipped release are not checked; the JSON report's `tool_revision` and `rules_revision` fingerprints identify the files that ran.
