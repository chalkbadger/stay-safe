# Drafts for three repository owners

Posted December 7, 2026: [happier #1149](https://github.com/happier-dev/happier/issues/1149), [adaline gateway #249](https://github.com/adaline/gateway/issues/249), [prismor #1188](https://github.com/PrismorSec/prismor/issues/1188). Checked against each repository's default branch on December 7, 2026. Nothing from the repositories was run.

---

## 1. happier-dev/happier

**Title:** Claude Code hook `prevent-destructive-git.sh` doesn't block anything

The `PreToolUse` hook in [`.claude/hooks/prevent-destructive-git.sh`](https://github.com/happier-dev/happier/blob/8ac55b5b5cb4b8d1d260cd5d249208317f0c0ebd/.claude/hooks/prevent-destructive-git.sh) looks like it never blocks a command in Claude Code. I found this by reading the script and haven't run it.

- **Field names:** it reads `tool` and `args.command`. Claude Code [sends](https://code.claude.com/docs/en/hooks) `tool_name` and `tool_input.command`, so the script exits 0 at its first check.
- **Exit code:** it ends with `exit 1`, which by default lets the command continue. Blocking needs `exit 2`, with the message on stderr.

`.claude/settings.json` also allows `Bash(git:*)`, so commands such as `git reset --hard` can run without a prompt once the folder is trusted.

**Suggested fix**

- Read `tool_name` and `tool_input.command`.
- Send the message to stderr and use `exit 2`.
- Change the override too. An `export ALLOW_DESTRUCTIVE_GIT=1` that Claude runs in its shell won't reach the hook, so it would need to be set before Claude Code starts.

Once it works, it will also block every `git checkout` and `git switch`, which may be broader than you want. If this file is generated, the template needs the same change.

I found this while reading Claude Code hooks in public repositories for [stay-safe](https://github.com/chalkbadger/stay-safe). An AI assistant helped with the review and this report.

---

## 2. adaline/gateway

**Title:** Claude Code hook protecting `.env` and lockfiles doesn't block edits

The `PreToolUse` hook in [`.claude/settings.json`](https://github.com/adaline/gateway/blob/ce1b5afb1b496d64e9af82f01260227281138b18/.claude/settings.json) prints "BLOCKED: Protected file" but looks like it lets the edit through.

The command has this shape:

```sh
match && (echo 'BLOCKED: Protected file' >&2; exit 2) || exit 0
```

`exit 2` only leaves the parentheses. The shell then treats that as a failure and runs `|| exit 0`, so the hook finishes with 0 and Claude Code continues. I confirmed the exit code with a stand-in command of the same shape.

**Suggested fix**

```sh
if jq -r '.tool_input.file_path // empty' | grep -qE '(\.env|package-lock\.json|pnpm-lock\.yaml|\.production)'; then echo 'BLOCKED: Protected file' >&2; exit 2; fi
```

With sample input, this returns 2 for `.env` and 0 for an ordinary source file. Backslashes need doubling inside the JSON. The hook covers only the Edit and Write tools, so shell commands can still change these files.

I found this while reading Claude Code hooks in public repositories for [stay-safe](https://github.com/chalkbadger/stay-safe). An AI assistant helped with the review and this report.

---

## 3. PrismorSec/prismor

**Title:** Make the dogfood hooks opt-in for contributors, or explain them in CONTRIBUTING.md

This is a hardening suggestion, not a vulnerability report.

Opening this repository in Claude Code and trusting the folder runs Prismor from the working tree on every prompt and most tool calls. `CLAUDE.md` explains this and gives the off switch, `PRISMOR_DOGFOOD=0`. `README.md` and `CONTRIBUTING.md` don't mention it, so a new contributor may not know before they start.

Three effects could surprise people ([commit `2a782e9`](https://github.com/PrismorSec/prismor/tree/2a782e929597b66cd3a665d3f269b6b07e3e90e0), from reading the code):

1. **Reviewing a pull request can run its code.** In an already trusted checkout, switching to a PR branch means the next hook runs that branch's Python with the reviewer's permissions, before they have necessarily read it. `PRISMOR_DOGFOOD=0` isn't a reliable defense here, because the check is in a settings file the PR can also change.
2. **It reaches outside the checkout.** It keeps state in `~/.prismor` and, on macOS and Linux, can start a background process that exits after 30 idle minutes.
3. **Without PyYAML, prompts are blocked.** If no Python with PyYAML is found, the `UserPromptSubmit` hook exits 2, which makes Claude Code reject the prompt. `dev-hook.py` deliberately avoids that when the working tree is broken ("never swallow the user's prompt").

**Suggestions**

- Make it opt-in, for example only when `PRISMOR_DOGFOOD=1`, and have maintainers set that.
- Or add a short note to `CONTRIBUTING.md` covering what runs, what it writes and how to turn it off.
- Advise reviewing outside PRs with hooks disabled in your own user settings, or in a disposable environment.
- Exit 0 with a warning on `UserPromptSubmit` when PyYAML is missing.

Other repositories whose hooks run project scripts share the first point. It stands out here because the hooks load so much of the project's code.

I found this while reading Claude Code hooks in public repositories for [stay-safe](https://github.com/chalkbadger/stay-safe). An AI assistant helped with the review and this report.
