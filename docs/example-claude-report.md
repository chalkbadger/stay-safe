# Claude Code configuration diagnostic

1 finding, 0 things not checked.

## What Claude can do without asking you

1. [A hijacked agent could reach other people through your account.](#claude-code-finding-1)

## What to change

1. Add the ask rules below to `permissions.ask` in `<settings-1>`. See [finding 1](#claude-code-finding-1). Matching calls prompt you. Remove broad WebFetch and script grants. Bash rules match the command as written.

Ask each time or [allow feature pushes](https://github.com/chalkbadger/stay-safe/blob/065fe326b24f0564ee8fc829f1bfe8a135623eef/docs/rules.md#let-claude-push-feature-branches).

- Prompts for pushing can pause unattended work.

Back up `<settings-1>` (sh). Save path. Keep out of Git, then delete.

```sh
printf 'File path: ' >&2&&IFS= read -r f&&(d=${HOME:?}/.stay-safe;mkdir -pm700 "$d"&&[ "$(find "$d" -prune -type d -perm 700 -user $(id -u))" ]&&! git -C "$d" rev-parse 2>/dev/null&&[ -f "$f" ]&&[ ! -L "$f" ]&&b=$(mktemp "$d/XXXXXX")&&ln -s "$(realpath -- "$f")" "$b.to"&&cp -- "$f" "$b"&&printf '%s\n' "$b")||(echo Failed >&2;false)
```

Merge into `<settings-1>`. Merge objects, replace shown values, append missing items, keep the rest. Do other steps manually.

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

Rescan (same options) and undo cover only `<settings-1>`. Copy old sibling backups back. Undo: replace placeholder with printed path (`'\''` for `'`).

```sh
b='PASTE_BACKUP_PATH';[ "${b%/*}" = ~/.stay-safe ]&&[ ! -L "${b%/*}" ]&&[ -f "$b" ]&&[ ! -L "$b" ]&&f=$(readlink "$b.to")&&[ "$f" = "$(realpath "$f")" ]&&[ "$(find "$f" -prune -type f -links 1)" ]&&cp -- "$b" "$f"&&printf 'Restored %s\n' "$f"||(echo Failed >&2;false)
```

stay-safe read your Claude Code settings in `settings-1` without starting Claude Code.

## Claude Code findings

*Before you change anything:* Claude Code combines settings from several files. Rescan after edits.

### Claude Code finding 1

**A hijacked agent could reach other people through your account.** A web page could get Claude to share project information in a request. With `WebFetch`, your settings allow a web request without asking. You have a WebFetch allow rule for every web address. Together, your settings allow running scripts and sharing via `git push` without asking outside auto mode. Approvals: `Bash(python3:*)` at `settings-1:permissions.allow.2`, `Bash(git push *)` at `settings-1:permissions.allow.3`. Outside text could get Claude to run code.

*Related examples:* [I15](https://github.com/chalkbadger/stay-safe/blob/065fe326b24f0564ee8fc829f1bfe8a135623eef/incidents.md#i15-prompt-injection-through-github-issues), [I21](https://github.com/chalkbadger/stay-safe/blob/065fe326b24f0564ee8fc829f1bfe8a135623eef/incidents.md#i21-issue-content-steered-an-agent-toward-workflow-secrets) (reported, not verified).

*What to do:* Ask before `git push` as written. Other spellings and aliases can still work. A script could still push. Approve only needed scripts and packages or keep GitHub and package logins out of reach. Stay Safe can't see GitHub protections such as required reviews. Remove all-site WebFetch grants. WebFetch works outside the sandbox. Remove this grant. Check other rules too. Option patterns can match `git -C <folder> push` or another Git command with a `push` argument. Bash rules don't cover MCP tools.

*Change it:* rule 1 of `permissions.allow` in `<settings-1>`, or ask Claude Code: "Show me rule 1 of `permissions.allow` in `<settings-1>` and remove it; show only what you change."

*Check:* Look at `permissions.allow` in `<settings-1>`.

*Rule [`network_access`](https://github.com/chalkbadger/stay-safe/blob/065fe326b24f0564ee8fc829f1bfe8a135623eef/docs/rules.md#network_access) · setting `settings-1:permissions.allow.1` = `tool: WebFetch; every address`*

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

- [What each Claude Code setting means, with official evidence](https://github.com/chalkbadger/stay-safe/blob/065fe326b24f0564ee8fc829f1bfe8a135623eef/harnesses/claude-code.md) (`harnesses/claude-code.md`)

## What the Claude Code report can't see

- Flags (`--settings`, `--permission-mode`, `--allowedTools` and `--mcp-config`), unchecked managed settings and other files can override your config. This report cannot see mode changes after startup.
- Live connections and permissions. Stay-safe reads files without starting Claude Code. Watch what Claude Code asks before it acts.
- We hide commands, addresses and tokens but show names like `github` as written. Plugin, marketplace, MCP server and package names can identify a project or a person, so check them before sharing.
- The scan misses claude.ai connector tools and instructions plus the Remote Control auto-connect default. Stop terminal connector fetches with `disableClaudeAiConnectors: true`.
- Files selected with `--config` are independent snapshots.

[Full scope of this report](https://github.com/chalkbadger/stay-safe/blob/065fe326b24f0564ee8fc829f1bfe8a135623eef/docs/report.md#full-scope)

---

Made by stay-safe `065fe32` · report format 3 · [Report a problem or suggest an idea](https://github.com/chalkbadger/stay-safe/issues/new/choose)
