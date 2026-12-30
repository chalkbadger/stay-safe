# Claude Code configuration diagnostic

1 finding, 0 things not checked.

## What Claude can do without asking you

1. [A hijacked agent could reach other people through your account.](#claude-code-finding-1)

`<settings-1>` is the first `--config` file.

## What to change

1. Add the ask rules below to `permissions.ask` in `<settings-1>`. See [finding 1](#claude-code-finding-1). Matching calls prompt you. Remove broad WebFetch and script grants. Bash rules match the command as written.

Ask each time or [allow feature pushes](https://github.com/chalkbadger/stay-safe/blob/40e5619d79783c90fb6dce30031bb7b076c46146/docs/rules.md#let-claude-push-feature-branches).

- Prompts can pause unattended work.

Before you edit, copy `<settings-1>`. Keep this private settings copy out of Git and delete it when done.

Merge into `<settings-1>`. Merge objects, replace shown values, append missing items, keep the rest. Handle saved approvals (step 1) and other steps manually.

```json
{
 "permissions":{
  "ask":[
   "Bash(git push *)",
   "Bash(git -* push)",
   "Bash(git -* push *)"
  ]
 }
}
```

Rescan with the same options. To undo, copy your backup over `<settings-1>`.

stay-safe read your Claude Code settings in `settings-1` without starting Claude Code.

## Claude Code findings

Claude Code combines files.

### Claude Code finding 1

**A hijacked agent could reach other people through your account.** A web page could get Claude to share project information in a request. With `WebFetch`, your settings allow a web request without asking. You have a WebFetch allow rule for every web address. Together, your settings allow running scripts and sharing via `git push` without asking outside auto mode. Approvals: `Bash(python3:*)` at `settings-1:permissions.allow.2`, `Bash(git push *)` at `settings-1:permissions.allow.3`. Outside text could get Claude to run code.

*Related examples:* [I15](https://github.com/chalkbadger/stay-safe/blob/40e5619d79783c90fb6dce30031bb7b076c46146/incidents.md#i15-prompt-injection-through-github-issues), [I21](https://github.com/chalkbadger/stay-safe/blob/40e5619d79783c90fb6dce30031bb7b076c46146/incidents.md#i21-issue-content-steered-an-agent-toward-workflow-secrets) (reported, not verified).

*What to do:* Ask before `git push` as written. Other spellings and aliases can still work. A script could still push. Approve only needed scripts and packages or keep GitHub and package logins out of reach. Stay Safe can't see GitHub protections such as required reviews. Remove all-site WebFetch grants. WebFetch works outside the sandbox. Remove this grant. Check other rules too. Option patterns can match `git -C <folder> push` or another Git command with a `push` argument. Bash rules don't cover MCP tools.

*Change it:* rule 1 of `permissions.allow` in `<settings-1>`, or ask Claude Code: "Show me rule 1 of `permissions.allow` in `<settings-1>` and remove it; show only what you change."

*Check:* Look at `permissions.allow` in `<settings-1>`.

*Rule [`network_access`](https://github.com/chalkbadger/stay-safe/blob/40e5619d79783c90fb6dce30031bb7b076c46146/docs/rules.md#network_access) · setting `settings-1:permissions.allow.1` = `tool: WebFetch; every address`*

## Claude Code not checked

stay-safe checked every Claude Code setting it supports in the files it read.

## Claude Code setup

**Settings file `settings-1`, the file you passed with `--config`**
- Permission mode: `default` (asks before most actions)
- Allow rule 1: `WebFetch`, every address
- Allow rule 2: `Bash`, starts with `python3`
- Allow rule 3: `Bash`, starts with `git push`
- Sandbox: off (Claude Code's default)

## Claude Code sources

- [Setting definitions](https://github.com/chalkbadger/stay-safe/blob/40e5619d79783c90fb6dce30031bb7b076c46146/harnesses/claude-code.md)

## What the Claude Code report can't see

- Flags (`--settings`, `--permission-mode`, `--allowedTools` and `--mcp-config`), unchecked managed settings and other files can override your config. This report cannot see mode changes after startup.
- Live connections or permissions. Stay-safe reads files. Watch what Claude Code asks before it acts.
- Commands, addresses and tokens are hidden. Plugin, marketplace, MCP server and package names can identify a project or a person, so check them before sharing.
- The scan misses claude.ai connector tools and instructions plus the Remote Control auto-connect default. Stop terminal connector fetches with `disableClaudeAiConnectors: true`.
- Files selected with `--config` are independent snapshots. This scan excludes project skills.

[Full scope of this report](https://github.com/chalkbadger/stay-safe/blob/40e5619d79783c90fb6dce30031bb7b076c46146/docs/report.md#full-scope)

---

Made by stay-safe `40e5619` · report format 3 · [Report a problem or suggest an idea](https://github.com/chalkbadger/stay-safe/issues/new/choose)
