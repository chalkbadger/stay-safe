# Stay Safe for Claude Code

Load this opt-in plugin to see a short settings check when you start Claude Code
and get a confirmation prompt before removing a Git worktree with Bash.

## Install and load

Use Claude Code 2.1.295 or later and Python 3.9 or later. Keep the plugin checkout
and the scanner at the same revision. From a clean Stay Safe checkout, use an
active virtual environment outside the checkout and install the scanner into it.

```sh
python3 -m pip install .
```

From the project you want to check, with that environment still active, launch
Claude Code with the plugin folder from that checkout.

```sh
claude --plugin-dir /absolute/path/to/stay-safe/plugins/stay-safe
```

Each new session runs the local Claude Code scan and makes one HTTPS GET to
[the public chalkbadger data file](https://chalkbadger.com/data/stay-safe-v1.json).
The request sends no settings or report data. Stay Safe matches configured pins
locally and keeps the response and report in memory. Session startup continues
when the scanner is unavailable, the scan runs out of time, or the download
fails. Private `.claude/settings.local.json` stays unopened by default.

## Verify the plugin

Look for a **Stay Safe** startup notice and for `/stay-safe:check` in the
command menu. A matching public warning takes priority over ordinary findings.
The notice gives the publication date when the data was used and flags
incomplete checks. Use `/stay-safe:check` for the full report command and run
it in a separate local terminal. Keep the report in that terminal.

To try the prompt, use a disposable Git project with a disposable linked
worktree. Ask Claude Code to list worktrees with `git worktree list`, then to
run `git worktree remove <disposable-worktree>`. Listing uses your existing
permissions. The removal prompt explains that ignored files may be lost. Cancel
at the prompt and check that the worktree is still there.

The guard covers a literal `git worktree remove` command on its own or joined
to another simple command by `&&`, `||`, `;`, `&`, a pipe, or a line break. Quoted
command text, nested shell expressions, and here-documents are outside that
match. The guard leaves existing deny rules in force and blocks a
matched call if the hook fails. Nested scripts, shell commands injected during
skill loading, and sessions with hooks disabled are outside this scope. In an
unattended `claude -p` run with nobody to answer permission prompts, Claude Code
denies the call and provides the reason in the tool result.
[Claude Code hook and permission behavior](https://code.claude.com/docs/en/hooks.md#pretooluse-decision-control)

## Unload

Exit Claude Code and launch it again without this `--plugin-dir` argument.

The Stay Safe project maintains this Claude Code plugin.
See the [confirmation claim](../../contracts/claims.md#receive_claude_code_worktree_warning-i-can-confirm-before-claude-code-removes-a-git-worktree).
