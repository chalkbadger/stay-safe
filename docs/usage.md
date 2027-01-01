# Using stay-safe

Start in the project where you use your agent. The [README](../README.md#run-it-yourself) gives the Python command and a [prompt for either agent](../README.md#ask-codex-or-claude-code).

In this checkout, `python3 -m stay_safe` prints a short report. Add `--full`
to the same command for the details. With the updated package, use
`stay-safe --full`. Earlier pinned releases already print the detailed report.

Before applying a suggested edit, read the full report for prerequisites and
trade-offs. For manual edits, back up each file privately outside the repository once. Merge
the JSON by hand. Keep the first backup through later edits. To undo, restore
each changed file from its own original copy. Repeat the scan from the same
folder with the original paths in place of the placeholders.

## Check saved approvals in this project

Run `stay-safe --include-private` (in a checkout, `python3 -m stay_safe --include-private`)
to check private Claude Code settings together with user and shared project settings.
Stay Safe checks `.claude/settings.local.json` in the starting folder. On Linux and macOS
it also checks the repository root or the main checkout of a linked worktree.
The report can name recognized actions such as `git push`. It leaves out private names,
addresses and command arguments.
A file that can’t be read safely stays under **Not checked**.

Without the flag, discovery leaves these files unopened. Startup plugins leave them
unopened too. Each [`--config` selection](#check-your-private-hook-switch) stands
alone and that report can show names.

For the documented uvx command, the private rerun uses the installed package version
and the running Python version. This relies on uv’s `archive-v*` cache layout, tested
with uvx 0.8.22. A different layout may show `stay-safe` instead. If you used a local
wheel or Git URL, add `--include-private` to your original command to keep that source.

## Check the repository you meant to open

Before you trust a project's startup hook, name the GitHub repository you meant to open:

```sh
python3 -m stay_safe --expect-repo OWNER/REPO
```

stay-safe reads the checkout's Git configuration files, without running Git or a hook and without a network request, and compares your name with the checkout's one `origin` URL of the form `https://github.com/OWNER/REPO`. Case doesn't matter, and a trailing `.git` or `/` on the origin is accepted. Other remotes, such as `upstream`, don't count. From a submodule, or a linked worktree whose main checkout keeps its Git folder in `.git`, stay-safe reads the configuration its `.git` file points to. The report shows one line, apart from what the project can start or resume, and repeats neither name:

- `Expected repository: the configured origin matches.` The exit status is unchanged. A match doesn't make a startup or resume hook safe, and its warning stays as it was.
- `Expected repository: the configured origin differs.` The exit status is `3`.
- `Expected repository: not compared.` The reason is under Not checked, and the exit status is `2`.

stay-safe reads the checkout's `config`, `~/.gitconfig`, `$XDG_CONFIG_HOME/git/config` (by default `~/.config/git/config`) and `/etc/gitconfig`. The [Not compared evidence](../contracts/claims.md#not-compared) lists the origins, files, settings and environment variables that give that result.

The line describes the configured origin. It doesn't prove who owns the repository or where Git fetches from. JSON gives `expected_repository` (`match`, `mismatch` or `unknown`) in its first report, and SARIF gives the first run an `expectedRepository` property. `--config`, `--rules`, `--workspace` and `--startup-summary` refuse `--expect-repo`, since they don't scan this checkout alone. See the [expected repository claim](../contracts/claims.md#check_the_repository_i_expected-when-i-name-the-github-repository-i-meant-to-open-i-see-whether-this-checkouts-configured-origin-matches-it) for the checked cases.

## Review Claude Code shell prompts

Run `stay-safe fix` (in a checkout, `python3 -m stay_safe fix`) yourself in
a private terminal outside Claude Code. Use Linux or macOS with a local
filesystem supporting atomic exchange. On other systems use the manual edit.

This command includes the same private settings as `--include-private`. Review the exact rules privately. They can
contain command arguments. Each question groups rules for one risk.
Type `yes` to add that group to your **user** `permissions.ask` list.
Enter skips the group. EOF ends the questions.
After the questions, the command saves your choices together, keeps your
approvals and mode, and scans once more. Exit 2 means checks were incomplete.
Use `--include-private --full` for the detailed report on these approvals.

These rules can affect other projects. A matching ask takes precedence over
an allow when both load. [Policy, modes and hooks](../harnesses/claude-code.md#saved-shell-prompts)
can change what happens. A scan checks saved settings and cannot verify a live prompt.

After verifying the private copy, the command saves the first backup as `~/claude-settings-backup.json`, outside
`~/.claude`. A missing file gets a `.absent` marker instead. Later backups
get a unique suffix. Keep the backups and their private
`~/.stay-safe-fix-*` recovery folders out of Git. Atomic exchange requires
your home and Claude Code folder to be on the same filesystem. The new
settings file is private (0600).
If interrupted, check the file and the printed backup before retrying.

Run `stay-safe fix --undo` or `python3 -m stay_safe fix --undo` to review
removing the latest identifiable additions. Undo keeps later edits and leaves
the backup in place. Repeat to undo earlier runs, newest first. Even after
an editor replaces the file, undo offers a recorded addition when it appears
exactly once. Check that you still want to remove it before typing `yes`.
Restoring a whole backup can discard later edits.

## Use Stay Safe in Claude Code

The [opt-in Claude Code plugin](../plugins/stay-safe/README.md) shows a short
startup notice and asks for confirmation before direct Bash worktree removal.
When you load the plugin, each new session uses one fixed HTTPS GET for the
public chalkbadger data. The scan and package matching run locally.

## Find and cancel old logins

Run `stay-safe logins` or, from this checkout, `python3 -m stay_safe logins`.
Run it on its own, without scan options or paths. It prints a checklist in
your terminal. The month (UTC) tells you when a file changed. Only the
service can tell you whether a login still works.

The checklist checks file metadata in conventional home locations. It skips
custom locations and key names, project and managed files, other profiles,
system credential stores, and cloud or company accounts. You decide what
to revoke in your accounts.

## Compare a project's model destination with your review

The report warns when `.claude/settings.json` sets `ANTHROPIC_BASE_URL`, but it
keeps the address private, so two reports can't tell you whether it changed.
On Linux or macOS, after you review a project, run from its folder:

```sh
stay-safe destination save      # save or replace your review
stay-safe destination           # compare with it; writes no review
stay-safe destination delete    # delete your review
```

From this checkout, use `python3 -m stay_safe destination`. Each form takes no
other options or paths. Comparing writes no review and no other file of
stay-safe's; without `-B`, Python itself may write bytecode to its cache.

The comparison says whether the project now sets a model address, whether its
destination changed, whether it is the same or whether it no longer sets one.
Only the scheme, host and port count: host case and an explicit default port
don't, and a path or query difference still counts as the same destination.
It exits `0` for the same, `3` for a difference and `2` when comparison is
unavailable, for example without a saved review for this folder, with an
unreadable file, a value that isn't one `http` or `https` address whose host is
a DNS name, IPv4 address or bracketed IPv6 address, or another
gateway name such as `ANTHROPIC_BEDROCK_BASE_URL` in the same file, or when
`.claude` is a link to another folder. A difference
stays reported until you save again. When the project sets an address, the
gateway warning and the setting to check follow.

This compares the project's shared file only. Local, user and managed settings,
`--settings` files and your shell can also set the address. The ordinary report
never reads or mentions your review, and a scan never writes one.

The review is kept outside the project in `~/.stay-safe-destinations`, see
[the threat model](security.md#saved-destination-reviews). A review belongs to the folder's path, so a
fresh clone in the same place compares with the old review; delete it first.

## Read local Claude Code activity

From this checkout on Linux or macOS, choose the folder where you started
Claude Code and two inclusive UTC dates. Use the physical path or a relative
path such as `.` from that folder.

```bash
python3 -m stay_safe activity . 2026-01-01 2026-01-07
```

The command reads conversation files locally. The first line counts matching
main sessions by recorded starter and gives the total number of matching
helper transcripts. Each main session appears on its earliest matching UTC
day, in date order. Session numbers refer only to this report. Helpers with
one starter label fit on the same line. A bare helper count means another
agent started those helpers. Different labels get separate counts.

```text
Claude Code activity: 2 sessions (1 you, 1 from another session), 2 helpers
2026-01-02  Session 1  you  2 helpers
2026-01-03  Session 2  started from Session 1
No record does not mean nothing ran. An agent running as you can change these records.
```

A group with no matching main session appears on its first matching helper
day and adds only to the helper total. Exit 0 describes the records checked.
Deleted or disabled history can hide activity. Exit 1 means invalid arguments.

Exit 2 means “Not checked.” Counts cover the bucket inspected, including
entries whose project or date could not be established. For record errors, a file
counts once per reason. Two bad timestamps in one file count once. If that
file also has unreadable JSON, it counts under both reasons. An oversized
line stops the file. Unknown launch origins and unsupported link methods
count by link. Other counts use the named unit, such as folders, directory
entries or cycles. Adding these counts cannot tell you how many sessions
are missing.

### Supported records

The [Claude directory](https://code.claude.com/docs/en/claude-directory) and
[subagent documentation](https://code.claude.com/docs/en/sub-agents) describe
`~/.claude/projects/<project>/<session>.jsonl` and
`<session>/subagents/agent-<id>.jsonl` under the same project.
An absolute `CLAUDE_CONFIG_DIR` replaces `~/.claude`. The
[Agent SDK reader](https://github.com/anthropics/claude-agent-sdk-python/blob/6194733ee06e0a032d1c34afaafe0363d23aeb1e/src/claude_agent_sdk/_internal/sessions.py#L103-L118)
replaces each character outside ASCII letters and digits with a dash in the project key.
Use paths up to 200 characters. Two folders can share a key. The initial
user or assistant entry with matching session, role and transcript shape
must give the exact selected path in `cwd`. If it names another project,
the reader skips that session and its helpers, even if a later row matches.
Later entries can move into a subfolder or worktree and back. The date
filter applies to each valid entry. A helper can start in a worktree if
the main transcript establishes the project, even outside the date range.
Otherwise the helper needs its own exact initial match.

A session folder can be empty. The reader skips the documented
[`tool-results` and `mcp-tasks` entries](https://code.claude.com/docs/en/claude-directory)
by exact name without opening them. It also skips the session title
(`custom-title.json`) at that level. Directly under `subagents` it skips
`model-calls` and a valid `agent-<id>.prefix.json` paired with the matching
`agent-<id>.jsonl`. Titles, model logs and prompt prefixes supply no
independent session or starter evidence. The reader never opens them.
A lone prefix may mean the transcript is missing, so it produces a gap.
Lookalikes and these names in unsupported locations also produce gaps.
[Artifact cases](https://github.com/chalkbadger/stay-safe/pull/1768#issuecomment-8221157665) and [package evidence](https://github.com/chalkbadger/stay-safe/pull/1768#issuecomment-8220948336)
describe the limits of this check.

Stay Safe checks the structure of each JSON object and requires a nonempty
record type. It reads launch and activity fields from `derived-from`, `user`
and `assistant` rows. It ignores other record types, including new events.
Unreadable opening records can hide the starter. Later unrelated errors
leave an established starter in place and still produce a gap.

The tested subset uses a UUID session filename, matching `sessionId`, a
`message` object with matching role, an absolute `cwd`, a UTC `timestamp` ending in Z (seconds or milliseconds),
and `isSidechain` false for main entries or true with matching `agentId`
for helpers. IDs for helpers and workflow runs use ASCII letters, digits,
underscores or dashes up to 128 characters. Synthetic examples exercise these
assumptions. Claude Code can change its format. Unsupported entries, other
layouts or lines larger than 4 MiB can leave the report incomplete.

- “another agent” uses the [SDK's spawning tool or parent agent ID](https://github.com/anthropics/claude-agent-sdk-python/blob/6194733ee06e0a032d1c34afaafe0363d23aeb1e/src/claude_agent_sdk/_internal/sessions.py#L1595-L1604)
  in the helper's adjacent `agent-<id>.meta.json`.
- “a script” identifies a [workflow worker](https://code.claude.com/docs/en/workflows)
  in the [SDK's workflow directory](https://github.com/anthropics/claude-agent-sdk-python/blob/6194733ee06e0a032d1c34afaafe0363d23aeb1e/src/claude_agent_sdk/_internal/sessions.py#L1475-L1479)
  (`subagents/workflows/<run>/`) without a recorded spawning agent.
- “started from Session N” uses a leading `derived-from` v1 record for a
  subprocess. Its single `claude_code_session` link must name a different
  parent UUID and repeat the child's UUID in `started`. The number refers
  to a main session in this selection. Otherwise the parent is outside
  the selection. A direct launch and a shell script can leave the same link.
  A malformed, conflicting or unknown-version link gives “Not checked.”
- A later v1 `compact` link names the same session. An initial v1 `clear`
  link names a different session. Both use `claude_code_session` without
  `started` and leave the prompt attribution in place.
- A leading v1 `launch` link of type `unknown` must include `id` (null or
  a different UUID) and the current session in `started`. A missing or
  malformed ID makes the marker invalid. A valid launch link still leaves
  the launch origin unresolved. It produces a gap, as does an unknown
  link method. Neither supplies a
  launching parent. Conflicting origins leave the starter unknown.
- Without a launching parent, the first conversation entry must be a user prompt
  with an explicit null `parentUuid`. The reader checks `promptSource`,
  `turnOrigin` and `entrypoint` in that order, regardless of version.
  `typed / human / cli` gives “you” and `sdk / human / claude-desktop` gives
  “you, in the desktop app”. Both mean Claude Code recorded a person.
  This cannot prove identity. Automation can imitate typing.
  `sdk / sdk / sdk-cli` gives “a program (claude -p or the SDK)”.
  Missing or unknown labels stay unknown even if a later prompt has them.
- “starter not recorded” covers entries without reliable launch evidence.
  A cleaned environment can leave no parent link. Turning session saving off
  can leave no record.

Some records contain the parent link and others omit it. Without a link,
the parent remains unknown. Stay Safe never matches sessions by timing.
It can still show a recorded input channel. With neither signal it prints
“starter not recorded.”

The [recorded observations](https://github.com/chalkbadger/stay-safe/pull/1768#issuecomment-8221134211)
include terminal and desktop labels and missing fields in records from older
Claude Code versions and the desktop app (2.1.311–2.1.347). Restricting the
reader to the original version sample hid recognized starters, so it uses
the labels themselves. The [Linux 2.1.358 loopback trial](https://github.com/chalkbadger/stay-safe/pull/1768#issuecomment-8207604593)
confirmed the terminal and print-mode labels. Other version and label
combinations remain unverified as Claude Code behavior. The
[synthetic tests](../tests/read_claude_activity/test_activity.py) check how
Stay Safe reads them, including entries without a version, and exercise
the supplied 2.1.357–358 v1 subprocess shape.

In the Linux loopback trial, the parent's Bash tool ran a shell script that
launched `claude -p` with the inherited environment. Neither transcript
contained a `derived-from` row or a `dataFlowOn` field. A direct child
also lacked the link. This trial did not verify production of the v1 marker.
Mac behavior is unverified.

## Choose what to scan

From the project where you use your agent, run the quickstart with no flags to check the agents stay-safe finds. Codex discovery looks in its user folder. Claude Code discovery looks for `settings.json` under `$CLAUDE_CONFIG_DIR` or `~/.claude`, and for `.claude/settings.json` and `.mcp.json` in the current directory. It also looks for `.mcp.json` in each folder above the current one and lists those servers, naming each file by its relative path, such as `../.mcp.json`. A project settings file or a `.mcp.json` in the current directory alone is enough for a Claude Code report; one in a folder above it isn't.

The Claude Code setup section names [parent settings files Claude Code skips](../contracts/claims.md#see_when_claude_code_skips_my_settings-i-see-when-claude-code-skips-settings-in-a-parent-folder) by relative path, such as `../.claude/settings.local.json`. Discovery checks whether those files exist and leaves them unopened.

Claude Code discovery searches the starting folder and its subfolders for `.env` and [`.env.*` files except four shared names](report.md#claude-code-discovery-and-selected-files) without opening them. It skips `.git`, `node_modules` and linked folders, stops after 50,000 entries and reports incomplete searches. Selecting a settings file skips this search.

Claude Code discovery also looks for its [project instruction files](../harnesses/claude-code.md) in the current directory and every folder above it. The report names a file such as `../AGENTS.md` by its relative path. It warns about files above the Git project, or above the scanned folder outside Git. For instructions, the outermost superproject is the project when you start in a submodule. A linked worktree keeps its own root. The warning also applies to files in `~`, `~/Downloads` and `/` when you start there or below. An unreadable file that qualifies still gets the warning, and its path appears under Not checked. Discovery leaves `~/.claude/CLAUDE.md` outside the parent-folder check. See the [instruction file claim](../contracts/claims.md#see_instructions_above_my_claude_project-i-see-which-instruction-files-above-my-project-can-reach-claude-code-sessions-started-in-it) for checked cases.

stay-safe follows imports from those project instruction files. It names the importing file and the broad location of any imports outside the folder you run it in, including when you run it from a subfolder of a Git project and the import reaches the repository root. It checks both discovered files and followed imports for hidden text. It withholds imported paths and hidden characters. See [instruction imports and hidden text](../harnesses/claude-code.md#instruction-imports-and-hidden-text) for the checks and limits.

Append `--agent codex` or `--agent claude` to choose one agent. Append `--agent codex --agent claude` to request both. A requested agent with an unavailable settings folder gets an inspection gap alongside the other agent’s report. With neither agent detected and no flags, stay-safe assesses Codex defaults. A nonempty, decodable `CODEX_HOME` or a nonempty `CLAUDE_CONFIG_DIR` selects that folder even when it cannot be inspected.

To check inline headers before sharing a Codex settings file, add `--check-header-credentials` to the same command.

To scan a particular Claude file, append `--agent claude --config /path/to/settings.json`. Bare `--config` selects Codex. Each selected file is an independent snapshot. Only Codex accepts `--rules`. Both file options skip `.claude.json` and `.credentials.json` and report a gap.

Claude Code command hooks appear as programs and HTTP hooks as network access. Commands and addresses are withheld. Outside private discovery, each `enabledPlugins` entry in the JSON catalog lists `on` or `off`, then a plugin field: ``the plugin `ID` `` when the ID has exactly one `@`, uses only letters, digits, `.`, `_` and `-`, and is at most 100 characters, and `a plugin whose name stay-safe withholds` otherwise. When a settings file turns a plugin on, discovery also reads `plugins/installed_plugins.json` in the Claude Code folder and, in that plugin's cached copy, `hooks/hooks.json`, `.claude-plugin/plugin.json`, `.mcp.json` and `monitors/monitors.json`. It also reads [local JSON files declared for MCP in the plugin manifest](../harnesses/claude-code.md). It lists program names in the plugin's `bin/` folder. Discovery also checks the plugin's `skills/*/SKILL.md` instructions and bounded shell-script references from its hooks and skills. A named script may be in `bin/`. Discovery also reads the top-level `mcpServers` of `~/.claude.json`, or of `$CLAUDE_CONFIG_DIR/.claude.json` when that variable is set, and lists those servers as user scope. It also lists the servers in this project's entry under `projects` there as local scope for this project, and reads that entry's `enabledMcpServers` and `disabledMcpServers` to mark servers you turned off in `/mcp` and to report `computer-use` when this project turns it on; for other projects it gives how many local-scope servers they have. Discovery reports whether `hasTrustDialogAccepted` marks this project as trusted and counts the absolute project keys with a Boolean true flag. Discovery reads three startup settings from the same file. `claudeInChromeDefaultEnabled` can connect to Chrome, `autoConnectIde` can connect to a running IDE, and the older `remoteControlAtStartup` can connect interactive sessions to Remote Control. See the [startup settings and precedence](../harnesses/claude-code.md#startup-connections-and-older-global-copies). These findings describe configured defaults. Live connection state is outside discovery. Project paths and other account data stay out of the report. For private approvals, see [Check saved approvals in this project](#check-saved-approvals-in-this-project). Local discovery on macOS and Linux also checks for an unread local file at the repository root, or at the main checkout for a linked worktree. An older copy can still exist in the starting folder. [Claude Code’s local settings locations](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings.md#L83-L95). A `.mcp.json` in the starting folder is also named as unchecked, with exit status 2. See the [Claude Code meanings table](../harnesses/claude-code.md) for supported settings and sources.

Discovery checks known project skills for literal launches in Claude Code’s `.claude/skills/` and Codex’s `.agents/skills/` and `.codex/skills/`. The [checks-off launch check](rules.md#project_checks_off_launch) follows a named shell script for one hop when it can establish the folder. See the [launch evidence](../contracts/claims.md#see_project_launches_with_checks_off-i-see-where-project-scripts-request-agent-launches-with-checks-off) for supported sources and inspection gaps.

With `--format json`, a single report is an object with a `harness` field. For two agents the outer object contains a `reports` array, with Codex first and Claude Code second.

### Match MCP packages with chalkbadger records

Markdown and JSON show linked warnings, related incidents and Assay badges
beside supported Codex and Claude Code MCP packages. A warning compares the configured
version with the releases the published data names. Its scope and advice explain
which setups it concerns. A badge names its tested release and displays
Enforced for a boundary badge or Guarded for a pattern badge.
Prismor's installed Claude Code hooks show Assay badges beside the settings file's `hooks` entry when the hook runs Prismor's dispatcher from outside the project.

A plain run checks the copy bundled with stay-safe offline. Save the [signed data
file](https://chalkbadger.com/data/stay-safe-v1.json.signed) and use `--data FILE`
to check it offline, or use `--fetch-data` for one HTTPS GET during the scan.
The request includes no information from your setup. The scanner keeps the
download in memory and verifies the signature before using either copy.

When the data names the exact rule ID of a finding, the finding links to the
chalkbadger warning and related incidents it has not already cited.

The report names the data source and publication date. If the file cannot be
read or its signature cannot be verified, the report lists the failed check under
**Not checked** and keeps the local settings findings. If a supplied or
downloaded copy was published before the bundled one, the gap shows both dates.
Use the bundled copy or choose a newer file.

### Check local MCP package advisories

Run `python3 -m stay_safe --mcp-advisories FILE` to add published advisory
findings for npm and PyPI MCP packages in Codex and Claude Code. The scanner
reads the selected JSON file locally and also checks the bundled advisories.
Use public summaries and source links you are comfortable sharing in reports.

Use the [bundled catalog's package keys and warning fields](../stay_safe/mcp_read_only.json).
Each package entry contains a `warnings` array. Every local record needs the
advisory `id`, `summary`, `source` and `checked` date. You can keep the optional
`version_source`, `fix_source` and `release_source` links when copying a record.
The report cites the record's `source` link. Here is a fictional example.

```json
{
  "npm:@example/sample-mcp": {
    "warnings": [{
      "id": "TEST-2026-001",
      "affected": "<2.0.0",
      "fixed": "2.0.0",
      "summary": "The server can return stale notes.",
      "source": "https://advisories.example/npm/TEST-2026-001",
      "checked": "2026-12-25"
    }]
  }
}
```

Use `npm:` or `pypi:` before the package name and keep the version out of the key.
For a published fix, use `==`, `<`, or `<=` before the numeric affected release
and give a numeric fixed release with no operator. For npm, give all three
version components in `fixed`. For `<`, give a fixed release at or above the boundary. For `<=` or
`==`, give one above the boundary. Use a direct public HTTPS link without
credentials or a query string.

When no fixed release has shipped, replace both `affected` and `fixed` with
a one-line `mitigation`. This matches any version of the configured package.
The warning alone doesn't establish that the server uses HTTP.

For example, [Pluto Security](https://pluto.security/blog/cvss-10-in-bytedance/)
reported a source-only fix for two ByteDance servers in HTTP mode
([Hacker News discussion](https://news.ycombinator.com/item?id=51100638)).
Save this JSON as `local.json` and run `python3 -m stay_safe --mcp-advisories local.json`.
If you cannot use stdio, remove the server. For the filesystem server, use `npm:@agent-infra/mcp-server-filesystem`
as the key and describe file access in the summary.

```json
{
  "npm:@agent-infra/mcp-server-commands": {
    "warnings": [{
      "id": "network-5cc55a",
      "summary": "HTTP has no authentication.",
      "mitigation": "Use stdio. Drop --port and its value.",
      "source": "https://pluto.security/blog/cvss-10-in-bytedance/",
      "checked": "2026-12-30"
    }]
  }
}
```

See [local advisory evidence](../contracts/claims.md#local-mcp-package-advisories)
for matching, pin advice and inspection gaps.

### Load the Codex plugin

The [Stay Safe plugin for Codex](../plugins/stay-safe-codex/README.md) shows a
short settings notice when a new session starts. It downloads the public data at
startup and bundles a `check` skill with the full local report command.

### Check your private hook switch

To inspect the private file on its own, select it from its folder:

```sh
python3 -I -B /path/to/stay-safe/stay_safe --agent claude --config .claude/settings.local.json
```

If the file sets `disableAllHooks: true`, the report shows its hooks as turned off.

### Check Git status for local settings

Discovery names the local settings copies it leaves unread. Check Git status yourself from the folder named in the report, such as your starting folder, the repository root, or the main checkout of a linked worktree.

First check whether Git already tracks that copy:

```sh
git -c core.fsmonitor=false ls-files --error-unmatch -- .claude/settings.local.json
```

If Git lists the file, it is tracked. An ignore rule leaves it tracked. If Git reports that the path did not match any files, check the ignore rules:

```sh
git -c core.fsmonitor=false check-ignore -q -- .claude/settings.local.json
```

Exit status 0 means ignored and 1 means unignored. Another status means the check failed. These commands leave the file and the repository unchanged and disable Git's filesystem monitor for the check.

### System hook policy on macOS and Linux

During local Claude Code discovery, stay-safe reads `managed-settings.json` and the visible `.json` files in `managed-settings.d/` under the system folder. That folder is `/Library/Application Support/ClaudeCode/` on macOS and `/etc/claude-code/` on Linux. On macOS it also checks the computer-wide profile at `/Library/Managed Preferences/com.anthropic.claudecode.plist`. The report lists each document's path, read status and configured `allowManagedHooksOnly` switch when present. [Managed settings files and precedence](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/managed-settings.md#L97-L152) · [macOS profile location](https://www.originhq.com/research/policyhelper)

The report follows the documented local source order, with the profile first and the system file and alphabetically ordered drop-ins forming one source. It shows the behavior and sources that would contribute based on the readable documents. If a gap could change that choice, the report says that stay-safe can't determine which source Claude Code uses. Fetched remote settings rank above the local sources. Stay-safe leaves remote policy, the server-managed cache and per-user profiles unread. It reports when a chosen source specifies `policyHelper` and leaves its output unchecked. For sandbox and bypass settings, see the [configured settings evidence](../contracts/claims.md#claude-code-managed-sandbox-and-bypass-settings). Credential paths and other private policy values stay out of the report.

When the resolved local policy sets `allowManagedHooksOnly: true`, the report marks discovered user and project hooks and their findings as blocked if that policy applies. It also marks discovered plugin hooks and, for Claude Code 2.1.310 or later, plugin monitors, except when that policy force-enables the plugin's exact `plugin@marketplace` ID. Check with your administrator before relying on a marked hook or monitor. [What the switch controls](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L3631-L3640)

For contributors using `resolve_managed_policy`, the combined file-source data is exact for top-level single values such as `allowManagedHooksOnly`. It replaces earlier values with later ones. The `enabledPlugins` map merges by plugin ID. The sandbox and bypass checks use the contributing documents to resolve individual settings and name their sources. [Drop-in merge rules](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/managed-settings.md#split-a-file-based-policy-across-teams) · [Managed merge precedence](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/managed-settings.md#compose-every-managed-source)

A missing source or switch gives no gap. A linked, unreadable or malformed source, a file over 1 MiB or a switch value other than a Boolean gives an inspection gap and exit status 2. A selected `--config` snapshot or Codex-only scan leaves these managed sources unopened.

Stay-safe checks the owner and mode of readable system policy files, the system folder, `managed-settings.d/` and the folders above the system folder. It checks `managed-mcp.json` by metadata and leaves its contents unread. The folder checks still run when the system folder is empty because it could accept policy files. The warning names the path and the owner or mode condition. On macOS, the `admin` group counts as administrators alongside GID 0. A sticky folder above the system folder protects the root-owned child on that path. A sticky system folder or drop-in folder can still accept new policy files. ACLs and other access controls remain unchecked.

On Linux, owner or group ID `65534` can represent an unmapped account or group in a sandbox. Stay-safe gives one inspection gap for ambiguous ownership and still checks the other-write bit.

A symbolic link is judged by its text. The report keeps the inspection gap and adds a warning when the text points outside the system folder or leaves its destination uncertain. The scan leaves the link target unopened and withholds its text, as well as account and group names. A warning alone leaves the scan complete.

### Managed policy on Windows

Local Claude Code discovery checks the `Settings` value under `SOFTWARE\Policies\ClaudeCode` in HKLM and HKCU, plus `managed-settings.json` and the visible JSON drop-ins under `C:\Program Files\ClaudeCode\`. The report lists the documents in local precedence order and shows which sources would supply policy. HKCU applies only when no administrator document is present. A missing source adds no inspection gap. An unreadable source gives an inspection gap and exit status 2. The scan leaves linked policy files and folders unopened. Private policy values stay out of the report. [Managed settings files and precedence](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/managed-settings.md#L97-L160)

The report warns when HKCU supplies the local policy or when the legacy `C:\ProgramData\ClaudeCode\managed-settings.json` file remains. Stay-safe checks the legacy file's presence by metadata and leaves its contents unread. Windows file and registry ACLs, remote settings, the server-managed cache and host-supplied policy remain unchecked. [Legacy file advisory](https://github.com/advisories/GHSA-5cwg-9f6j-9jvx)

## Check which credential names a command receives

From this checkout, run `python3 -m stay_safe --check-env` in an interactive terminal. With an installed version that supports the check, run `stay-safe --check-env`. Use the same stay-safe launcher as for the report, with only `--check-env`. Run it as a command in the Codex or Claude Code session you want to check. A run in a separate terminal describes the command in that terminal.

To check a command inside Codex or Claude Code, ask it:

> Run the same stay-safe launcher with only `--check-env` in an interactive terminal in this session. Show me the recipient notice and wait for my reply. Only type “Show matching names” if I choose it here. If you cannot pause for my reply, stop.

Anyone who can read that terminal can see the names you reveal. In an agent session, choosing **Show matching names** makes them visible to the agent. Press Enter to finish with the names withheld. The ordinary report, including saved HTML and exports, leaves the check to you.

| Service | Known names |
| --- | --- |
| [GitHub CLI](https://cli.github.com/manual/gh_help_environment) | `GH_TOKEN`, `GITHUB_TOKEN` |
| [OpenAI API](https://developers.openai.com/api/docs/quickstart) | `OPENAI_API_KEY` |
| [Anthropic API](https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/python) | `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN` |
| [Gemini API](https://ai.google.dev/gemini-api/docs/api-key) | `GEMINI_API_KEY`, `GOOGLE_API_KEY` |
| [AWS](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-envvars.html) | `AWS_SECRET_ACCESS_KEY` |

The check matches each known name as written. It also matches shell variable names ending in an underscore and a known name, such as `PAID_GEMINI_API_KEY`. The full name starts with an ASCII letter or underscore and uses only ASCII letters, digits and underscores. An empty variable still counts as present. If your commands do not need access to a service, start your session without its listed variables and run the check again. The check reads only names. Credentials stored under other names go undetected.

If you also need to inspect names outside that list, run the following Unix command in your own terminal. It prints every variable name that command receives. The names can identify private projects.

```sh
awk 'BEGIN { for (name in ENVIRON) print name }'
```

## Claude Code Cloud

1. In Claude Desktop, start a new Code session outside Projects and choose an Anthropic-hosted environment under **Cloud**. You can also start at [claude.ai/code](https://claude.ai/code).
2. Connect just the repository you want to check, choose its branch, and paste this message:

```text
Before using any tools, confirm from session details or my answers that Anthropic
hosts this Code session, exactly one repository is connected, and I opened it
outside Claude Projects. If any fact is false or I can’t confirm it, say “No scan ran”.
Tell me to open https://claude.ai/code outside Projects with one repository in an
Anthropic-hosted environment, then stop. If a fact is missing, ask me and wait.
A missing or empty Project field leaves that fact unknown.

Only after confirmation, read the instructions below without changing the checkout
or its Git metadata. If you can’t read them that way, say “No scan ran” and stop.
Otherwise follow them and show me the report.
https://github.com/chalkbadger/stay-safe/blob/v0.3.13/docs/claude-cloud-prompt.txt
```

Claude uses the released scanner to read the settings. If you change a setting, paste the same message again to see what changed.

## Python setup

The released scanner runs on Python 3.9 or newer. In a terminal, check the Python you will use:

```sh
python3 --version
```

If it reports 3.9 or newer, continue with the Git or ZIP instructions below. If the command
is missing or the version is older, use a supported Python already installed, or
install one yourself:

- **macOS:** follow [Python's official macOS installation guide](https://docs.python.org/3/using/mac.html).
  Choose a currently supported release from [python.org](https://www.python.org/downloads/macos/).
- **Linux:** follow [Python's official Unix guidance](https://docs.python.org/3/using/unix.html#getting-and-installing-the-latest-version-of-python)
  and your distribution's instructions for installing a supported Python alongside
  its system Python.

Keep the operating system's Python. After installation, open a new terminal and
verify the command for the version you installed. For example, if you installed
Python 3.15:

```sh
python3.15 --version
```

Replace `python3.15` with your installed version's command, or its
quoted absolute executable path. Use that same interpreter wherever these
instructions say `python3`. Installing a newer version does not necessarily change
what `python3` launches. No pip install or uv is needed for the clone/ZIP flow.

The older-Python error may suggest an recognized command on your PATH. If another
supported version is installed, verify and use its command as above. Releases
before this guidance may say to install Python and run `python3.11`; use the version
you actually installed instead.

## Other ways to run

Keep your terminal in the project you want to scan. Append `--agent codex` or `--agent claude` to select one agent.

### From PyPI

The published package needs Python 3.9 or newer. Use the first of these routes that you have.

On an older Python, pip, pipx and a virtual environment don't say that your Python is too old. They end with:

```text
ERROR: Could not find a version that satisfies the requirement stay-safe==0.3.13 (from versions: none)
ERROR: No matching distribution found for stay-safe==0.3.13
```

If `python3 --version` reports a version before 3.9, [select or install a newer Python](#python-setup), or use the `uvx` command below, which downloads its own Python.

With uv, run the release without installing it:

```sh
uvx --python 3.11 stay-safe@0.3.13 --include-private
```

With pipx, install it once, then run `stay-safe --include-private` from your project:

```sh
pipx install stay-safe==0.3.13
```

Otherwise, install it into its own virtual environment, then run it from your project:

```sh
python3 -m venv "$HOME/.stay-safe" &&
  "$HOME/.stay-safe/bin/python" -m pip install stay-safe==0.3.13
"$HOME/.stay-safe/bin/stay-safe" --include-private
```

On Debian and Ubuntu, if `python3 -m venv` says `ensurepip is not available`, install the package it names, then run the commands again.

Plain `pip install stay-safe` stops with `error: externally-managed-environment` on Ubuntu 24.04, Debian 12 and later, Alpine, Arch, and Homebrew's Python on macOS. The error protects the Python your system uses, and nothing is installed. Use one of the routes above instead of `--break-system-packages` or `sudo pip`. macOS has no `pip` command until you install one, so these instructions use `python3 -m pip`.

If your shell says `stay-safe: command not found` or `stay-safe: not found` after an install, the folder holding the command isn't on your `PATH`, the list of folders your shell searches. After pipx, run `pipx ensurepath`, then open a new terminal. After a pip install outside a virtual environment, run the command by its full path:

```sh
"$(python3 -m site --user-base)/bin/stay-safe"
```

You can instead add the folder pip names in its `not on PATH` warning to your `PATH`. Don't run `python3 -m stay_safe` from your project: Python looks in that folder first, so a `stay_safe` folder there would run in place of the scanner.

### Tagged release

#### With Git

```sh
scanner_dir=$(mktemp -d) &&
  git -C "$scanner_dir" init --quiet &&
  git -C "$scanner_dir" fetch --quiet --depth=1 https://github.com/chalkbadger/stay-safe.git refs/tags/v0.3.13 &&
  git -C "$scanner_dir" checkout --quiet --detach FETCH_HEAD &&
  python3 -I -B "$scanner_dir/stay_safe"
```

#### Without Git

[Download the release ZIP](https://github.com/chalkbadger/stay-safe/archive/refs/tags/v0.3.13.zip) and extract it in Downloads. From your project, run:

```sh
python3 -I -B "$HOME/Downloads/stay-safe-0.3.13/stay_safe" --include-private
```

If you extracted the ZIP elsewhere, use its absolute path.

## Options

Python 3.9 and 3.10 use the bundled Tomli parser. No separate installation is needed. From this checkout:

```sh
python3 -m stay_safe
python3 -m stay_safe --config /path/to/config.toml
python3 -m stay_safe --config /path/to/user.toml --config /path/to/project.toml
python3 -m stay_safe --config /path/to/config.toml --format json
python3 -m stay_safe --rules /path/to/default.rules
python3 -m stay_safe --config /path/to/config.toml --rules /path/to/default.rules
python3 -m stay_safe --save
```

Explicit `--config` and `--rules` options inspect only the selected files as
independent snapshots. With Codex, a selected file named `hooks.json` is read as a Codex hooks file in JSON
([Codex hooks in a selected `hooks.json`](../harnesses/codex.md#codex-hooks-in-a-selected-hooksjson)). Select at most one rules file. The report goes to standard
output and nothing is written. Redirect it to a new file to share it; never redirect onto an input file.

To check whether a Codex settings file explicitly grants sandboxed commands write access to a
project’s `.codex` directory, name the project you use with Codex:

```sh
python3 -m stay_safe --workspace /path/to/project --config /path/to/config.toml
```

You can also use `--workspace DIR` with the usual Codex settings discovery. Without `--agent`, you
then always get a Codex report, even if stay-safe finds only Claude Code settings. Discovery checks [project MCP declarations](../harnesses/codex.md#project-mcp-declarations)
in `.codex/config.toml` from the named directory (by default, the current directory) through the Git root.
Outside Git it checks just that directory. With explicit files, `--workspace` supplies a directory
for comparison and selects no additional files. Use a direct
path to the project. stay-safe compares each file's absolute and home-relative roots after applying
Codex's path normalization. A home-relative root needs an absolute `HOME`. If it is missing or
relative, the report names those unchecked entries and still reports any independent direct grant.
Other relative roots, unresolved aliases and the wider effects of the
folders remain under “Not checked.”
See the [Codex meanings](../harnesses/codex.md) for the configured boundary.

### Check one file you select

Claude Code scans also check whether the same file could leave as Gmail email, reply or forward text, a GitHub issue comment or a pull request reply. An enabled [supported server](../harnesses/claude-code.md#selected-file-in-message-text) can prompt even without an allow rule. Claude's decision is separate from Gmail's default confirmation. Actual service policy and account access are unchecked. Use `--full` for the tool rules to block, then rescan to see which routes remain.

To check a file and see the separate command-network decision, name it from the project root:

```sh
python3 -m stay_safe --records records/customers.csv
python3 -m stay_safe --workspace /path/to/project --config /path/to/config.toml --records records/customers.csv
```

The path must be relative, with no `..`, `~`, wildcard or trailing `/`, and name an existing regular file with no link on the way. stay-safe checks the path with `lstat` and never opens the file. Claude Code paths start at the folder you run in. Codex needs `--workspace DIR`, and its result speaks for commands only. With `--config` or `--rules`, add `--workspace`. With Claude Code, `--workspace` must name the folder you run in. A file you also pass as a scan input is refused, and a discovered input that is the selected file is skipped and listed under Not checked. Reports call it "the selected file" and leave out its path, and the rescan command shows `--records FILE`. For each agent, a line gives the read step, the send step through command network access and who decides. When both steps are open, a [`selected_file_disclosure`](rules.md#selected_file_disclosure) finding says how to close either. A step stay-safe can't place is listed under Not checked.

### Check folders beside your project

To ask whether code you run in this project could read other projects next to it, name each folder:

```sh
python3 -m stay_safe --other-project ../trading --other-project ../clients
```

Each value is `../` and one folder name, with no wildcard, `~`, `/` or `\` in the name. The folder must exist and not be a link; stay-safe checks it with `lstat` and never opens, lists or searches it. When `--config`, `--rules`, `--workspace`, `--mcp-advisories` or `--data` is at or under a selected folder, or, during discovery, your home folder, `CLAUDE_CONFIG_DIR` or `CODEX_HOME` is, the scan stops before reading anything. `..` is the folder above the one you run in for Claude Code and above `--workspace DIR` for Codex; with `--config` or `--rules`, add `--workspace`. Reports call the folders "other project 1", "other project 2" and so on, in the order you gave them, and leave out their names and paths; the rescan command shows `../NAME`, or `../N1`, `../N2` for several, and continues on a second line when it would pass 80 columns. A file the scan would otherwise read at or under a selected folder, such as a `CLAUDE.md` import, is skipped and listed under Not checked.

When commands can read neighboring projects without asking, the short report suggests `--other-project ../NAME`. For each selected folder, check who decides before a read. Claude Code shows commands in the sandbox, commands outside it and the Read tool where applicable. In default mode the Read tool asks before [reading outside the working directories](https://github.com/pleaseai/claude-code-docs/blob/dcab26543cd3ba1249eba69f4257b3250be4968c/docs/permissions.md#allow-a-file-tool-outside-the-working-directories) unless a rule changes that decision. Codex shows the command decision for each selected configuration. JSON keeps the combined command and file-tool reach alongside the individual decisions.

For Claude Code, a `Read(…)` deny rule that covers the whole folder, such as `Read(//path/to/trading/**)` or a parent folder with `/**`, blocks the file tools. It blocks commands too when `sandbox.enabled` and `sandbox.failIfUnavailable` are `true` and `sandbox.allowUnsandboxedCommands` is `false`, because [Claude Code merges `Read` denies into the sandbox](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/sandboxing.md#L700). A `sandbox.filesystem.denyRead` entry blocks commands only, since [it doesn't stop the Read tool](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/sandboxing.md#L42). An `allowRead` entry narrower than the deny that covers the folder reopens it; a wider one doesn't ([overlap rules](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/sandboxing.md#L291-L297)), and one on the same path leaves commands not decided. `sandbox.filesystem.disabled` counts only from user or managed settings ([scope](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings-reference.md#L1638)). An `ask` rule, `additionalDirectories` or a prompt isn't a block. A rule for a path inside the folder, an unread settings file and a mode other than `default`, `manual`, `acceptEdits`, `bypassPermissions`, `dontAsk` or `auto` leave that route not decided; a file-name pattern such as `~/**/.env` leaves the rest of the folder readable. `permissions.blockReadsOutsideWorkingDirectories` isn't counted, since folders added with `--add-dir` in a session aren't visible to the scan: with it on, the file-tool route, and the command route under the sandbox, stay not decided. For Codex, the answer covers commands: every `sandbox_mode` reads outside the project, and a permission profile with root reads does too unless a `deny` entry could touch the folder, which stays not decided. stay-safe never reports a Codex folder as blocked. An [`other_project_reads`](rules.md#other_project_reads) finding names the routes still open, the setting responsible and the smallest change for each. A route stay-safe can't place is listed under Not checked.

With [`web_search = "live"`](../harnesses/codex.md) in the same Codex settings, live results could influence that command send if available. Stay-safe checks neither availability nor content. [exfiltration-7aead0](../incidents/exfiltration-7aead0.md) is direct evidence of the three-step pattern. In GitHub Agentic Workflows, a public issue led an agent to read a remote private file and post its contents in a public comment. That incident does not establish the Codex route.

## How files are found

For a Codex report with no file arguments, the reader looks for `config.toml`, `hooks.json` and `rules/default.rules`
under `$CODEX_HOME`. If the variable is unset or empty, the reader falls back to `~/.codex`.
It uses the same fallback for invalid UTF-8 on Unix or an unpaired UTF-16 surrogate on Windows, as
Codex does. See [hooks in the Codex home](../contracts/claims.md#hooks-in-the-codex-home)
and [limits on checking them](../contracts/claims.md#limits-on-checking-hooks-in-the-codex-home).
A normal Codex scan also reads [system hooks](../contracts/claims.md#system-hooks-in-a-normal-codex-scan)
from `/etc/codex/hooks.json`.
On macOS and Linux, Your setup also shows the [sandbox and approval limits](../contracts/claims.md#codex-system-sandbox-and-approval-requirements),
[plugin locks](../contracts/claims.md#codex-system-plugin-requirements) and [MCP server allowlist](../contracts/claims.md#codex-system-mcp-requirements)
configured in `/etc/codex/requirements.toml` ([OpenAI's managed configuration guide](https://developers.openai.com/codex/enterprise/managed-configuration)).

It also shows supported top-level `approval_policy`, `approvals_reviewer` and `sandbox_mode` values
from `/etc/codex/managed_config.toml`. When that file is present, the scan keeps the
[system folder gap](../contracts/claims.md#limits-on-checking-codex-system-requirements)
and leaves the effect on your configured warnings unchecked.

Other `.rules` files in that `rules/` directory are not read; their
presence, or a `rules/` directory that cannot be listed, is an [inspection gap](../contracts/claims.md#see_every_connection_and_setting-i-see-supported-settings-and-saved-approvals-from-my-files-with-defaults-identified).
So are plugins in `plugins/cache`, user skills and an
`environments.toml` file, which are not read, an `environments.toml` that is not a
file, and a failure to check the last three. The default scan looks for visible user
skills under `$CODEX_HOME/skills` and `~/.agents/skills`. It skips hidden folders, including the bundled
`.system` folder. A
`CODEX_HOME` that is missing or not a directory, or a home directory that cannot
be determined, is an inspection gap and no defaults are assessed.

When automatic discovery finds no default configuration file, the report identifies
its absence and assesses documented defaults (shell environment, the ChatGPT Apps connection). Approval and sandbox
settings remain unknown, so this assessment still exits `2`. See the
[inspection contract](../contracts/claims.md#see_every_connection_and_setting-i-see-supported-settings-and-saved-approvals-from-my-files-with-defaults-identified) for the behavior and checks.

## Export findings as SARIF

```sh
python3 -m stay_safe --format sarif > stay-safe.sarif
```

Open the file in a SARIF 2.1.0 viewer. Each agent has a run containing findings
as results and inspection gaps as warnings in its invocation. A logical location
identifies the setting. Each result's `properties.incidents` lists the incident
IDs its finding cites, in the same order as the JSON report's `incidents`.
Review visible configuration names before sharing.
A complete inspection with no findings produces no results or warnings and exits 0.
An incomplete inspection still writes the document and exits 2. For example, if
your selected rules file is missing, its run contains a warning about the file.

## Save the report as a page: `--save`

`--save` also writes the report as a self-contained page, `stay-safe-report.html`, in
the current directory for an installed package, or the stay-safe folder for a clone
or ZIP, replacing the one from the previous run. It prints the same report,
then one last line with a command that opens the page: `open '<path>'` on macOS,
`xdg-open '<path>'` elsewhere, with the path quoted for the shell. Paste that command to
read the formatted report in your browser; stay-safe doesn't run it. Attach the file to
share it; the last line names the saved location, so leave it out when you share the
printed report. The page has the same content as the Markdown
report, and no scripts or network requests: it uses only document structure, text and link
elements ([HTML element index](https://html.spec.whatwg.org/multipage/indices.html#elements-3)), and its headings
carry the [anchors GitHub gives them](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#section-links), so the report's own links work on the page. It is the only file stay-safe's code writes,
and only with `--save`; without `-B`, Python itself may write bytecode to its cache. If the page can't be written, for example in a read-only sandbox,
stay-safe says so in one line and prints the report. `--save` can't be combined
with `--format json` or `--format sarif`.

## Symlinks

A symlinked configuration or rules file is refused and reported as an inspection gap.
On Unix, stay-safe opens configuration and rules files with `O_NOFOLLOW`, which
[fails when the last part of the path is a link](https://pubs.opengroup.org/onlinepubs/9799919799/functions/open.html).
On native Windows, a symbolic link, junction or other reparse point in the input
path gives an inspection gap.

## Platforms

Stay-safe runs on Linux, macOS and native Windows. CI runs the full suite with
Python 3.9, 3.10, 3.11 and the latest stable 3.x on Linux for every pull request,
and on macOS after each merge to `main`, nightly and when run by hand. A release
is published only from a commit whose macOS run passed.

On GitHub-hosted Windows, CI uses Python 3.11 to check the file readers and
Claude Code managed policy. It compares the fixture home's Markdown and JSON
reports with the same scan on Linux, allowing for platform-specific policy
and sandbox guidance.

## Exit status

Use `--fail-on-findings` to exit `3` when any report has a finding. This takes precedence over `2`. With [`--expect-repo`](#check-the-repository-you-meant-to-open), a configured origin that differs also exits `3`. Claude Code start-up flags listed separately in Markdown do not trigger exit status `3` in any output format. The short report counts gaps under **Not checked**. Detailed formats also summarize incomplete checks on stderr.

Without the option or when there are no findings, the usual statuses apply.

- `0`: the report was printed and every setting stay-safe supports in the files it read was inspected. It is not a safety score: the report can still list findings.
- `2`: the scan was incomplete. In detailed formats the last line on stderr says how many, and where to read them. In Markdown that is the Codex report's Not checked or Problems in your config file heading and the Claude Code report's Claude Code not checked heading. In JSON it is `inspection_gaps`, and in SARIF `toolExecutionNotifications`. In each detailed format the line counts config problems and things not checked separately, for example "1 config problem and 1 thing not checked." When one run prints both reports, the count covers both.
- `1`: no report was printed, for example because the arguments were invalid, Python is too old, or `--check-env` ran outside an interactive terminal. Read the error on stderr, not the output.

See [the inspection-limits contract](../contracts/claims.md#understand_inspection_limits-i-can-tell-what-the-report-establishes-and-what-needs-further-checking)
for what accompanies a report with gaps.

## Local scan recovery

Use this route only if the chat can read the public repository and save files to a local temporary folder. No private repository or settings file needs to go through GitHub.

1. Read the Git tree of `chalkbadger/stay-safe` at the commit identified by the release tag in the ZIP link. Resolve that tag to its full commit ID before copying files. Copy the tracked files under `stay_safe/` and `incidents/` (when present), plus `harnesses/codex.md`, `harnesses/claude-code.md`, and `incidents.md`, into a new temporary folder outside the project. Preserve their paths and bytes.
2. Check each file against its blob ID in that tree before executing any code. Git hashes the bytes of `blob `, the decimal file size, a NUL byte, and the file content with SHA-1. Then replace the literal `$Format:%H$` line in `stay_safe/release.txt` with that full commit ID, as Git does when creating the ZIP. Keep the final newline.
3. From the original working directory, run the Python command in the [local run instructions](local-scan-prompt.txt) with the path to the temporary copy and the selected agent flag. If any file is unavailable or fails verification, discard the temporary copy.

If you have no GitHub connection, [download the pinned ZIP](#without-git) in your browser. If chat can’t read Downloads, attach the ZIP or give the agent a local path it can read.

## If the agent cannot download

[Download the release ZIP](#without-git) on the computer where your local agent runs. Reply with the ZIP’s full path in the same chat. The agent should continue from your original project. The report identifies its commit as a release archive. [How the scanner identifies its source](report.md#the-commit-and-release-archives).
