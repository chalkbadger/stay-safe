# Claude Code configuration diagnostic

1 finding, 0 things not checked.

## What Claude can do without asking you

1. [A hijacked agent could reach other people through your account.](#claude-code-finding-1)

`<settings-1>` = first `--config` file.

## What to change

1. Add the ask rules below to `permissions.ask` in `<settings-1>`. See [finding 1](#claude-code-finding-1). Matching calls prompt you. Remove broad WebFetch and script grants. Bash rules match the command as written.

Ask each time or [allow feature pushes](https://github.com/chalkbadger/stay-safe/blob/1c3d5a7bd5c2b849156db77663501881d1336c0b/docs/rules.md#let-claude-push-feature-branches).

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

Claude Code combines settings from multiple files.

### Claude Code finding 1

**A hijacked agent could reach other people through your account.** A web page could get Claude to share project information in a request. With `WebFetch`, your settings allow any URL without asking. Also approved outside auto mode: running scripts and sharing via `git push`. Rules: `Bash(python3:*)` at `settings-1:permissions.allow.2`, `Bash(git push *)` at `settings-1:permissions.allow.3`. Outside text could get Claude to run code.

*Related examples:* [I15](https://github.com/chalkbadger/stay-safe/blob/1c3d5a7bd5c2b849156db77663501881d1336c0b/incidents.md#i15-prompt-injection-through-github-issues), [I21](https://github.com/chalkbadger/stay-safe/blob/1c3d5a7bd5c2b849156db77663501881d1336c0b/incidents.md#i21-issue-content-steered-an-agent-toward-workflow-secrets) (reported, not verified).

*What to do:* Remove unrestricted code approvals. Ask before `git push` as written. Other spellings and aliases may work. A script could still push. Approve only needed scripts or isolate GitHub and package logins. Stay Safe can't see GitHub checks like required reviews. Remove all-site WebFetch grants. WebFetch works outside the sandbox. Check other rules too. Not checked: claude.ai connectors, per-session Chrome or logins. Stop terminal fetches with `disableClaudeAiConnectors: true`. Option patterns can match `git -C <folder> push` or another Git command with a `push` argument. Bash rules don't cover MCP tools.

*Change it:* rule 1 of `permissions.allow` in `<settings-1>`, or ask Claude Code: "Show me rule 1 of `permissions.allow` in `<settings-1>` and remove it; show only what you change."

*Check:* Look at `permissions.allow` in `<settings-1>`.

*Who decides:* Already approved.

*Rule [`network_access`](https://github.com/chalkbadger/stay-safe/blob/1c3d5a7bd5c2b849156db77663501881d1336c0b/docs/rules.md#network_access) · setting `settings-1:permissions.allow.1` = `tool: WebFetch; every address`*

## Claude Code not checked

stay-safe checked every Claude Code setting it supports in the files it read.

## Claude Code setup

**Settings file `settings-1`, the file you passed with `--config`**
- Permission mode: `default` (asks before most actions)
- Allow rule 1: `WebFetch`, every address
- Allow rule 2: `Bash`, starts with `python3`
- Allow rule 3: `Bash`, starts with `git push`
- Sandbox: off (Claude Code's default)
- One request can launch many subagents without asking. Add `Agent` to `permissions.ask` to request approval for Agent tool calls.

## Claude Code sources

- [Setting definitions](https://github.com/chalkbadger/stay-safe/blob/1c3d5a7bd5c2b849156db77663501881d1336c0b/harnesses/claude-code.md)

## What the Claude Code report can't see

- Flags (`--settings`, `--permission-mode`, `--allowedTools` and `--mcp-config`), unchecked managed settings and other files can override your config. This report cannot see mode changes after startup.
- Live access. Stay-safe reads files. Watch what Claude Code asks before it acts.
- We hide sensitive data. Plugin, marketplace, MCP server and package names can identify a project or a person, so check them before sharing.
- Not checked: Remote Control auto-connect default.
- Files selected with `--config` are independent snapshots. This scan excludes project skills.

[Full scope of this report](https://github.com/chalkbadger/stay-safe/blob/1c3d5a7bd5c2b849156db77663501881d1336c0b/docs/report.md#full-scope)

---

Made by stay-safe `1c3d5a7` · report format 3 · [Report a problem or suggest an idea](https://github.com/chalkbadger/stay-safe/issues/new/choose)
