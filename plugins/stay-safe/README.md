# Stay Safe for Claude Code

Load this opt-in plugin to see a short settings check when you start Claude Code
and get a confirmation prompt before removing a Git worktree with Bash.

## Install

Use Claude Code 2.1.295 or later. Install the scanner first, with Python 3.9 or later:

```sh
pipx install stay-safe==0.3.11
```

Then add the chalkbadger marketplace and install the plugin:

```sh
claude plugin marketplace add chalkbadger/stay-safe
claude plugin install stay-safe@chalkbadger
```

The plugin version matches the scanner: the marketplace installs the plugin from
the release tag. Start a new Claude Code session in the project you want to check.

To work from a checkout instead, install the scanner from it into an active
virtual environment and start Claude Code with
`claude --plugin-dir /absolute/path/to/stay-safe/plugins/stay-safe`.

Each new session runs the local Claude Code scan and makes one HTTPS GET to
[the signed chalkbadger data file](https://chalkbadger.com/data/stay-safe-v1.json.signed).
The request sends no settings or report data. Stay Safe matches configured pins
locally and keeps the response and report in memory. Session startup continues
when the scanner is unavailable, the scan runs out of time, or the download
fails. Private `.claude/settings.local.json` stays unopened by default.

## Verify the plugin

The updated scanner adds the short findings and unchecked count to the startup
notice. An older scanner still shows its one-line notice. For a manual edit
when available or the detailed report, ask the check skill for the command to
run in a separate terminal. Older scanners already print the detailed report
without `--full`.

Look for a **Stay Safe** startup notice and for `/stay-safe:check` in the
command menu. A matching public warning takes priority over ordinary findings.
The notice gives the publication date when the data was used and flags
incomplete checks. Use `/stay-safe:check` for the short and full report commands and run
one in a separate local terminal. Keep the report in that terminal.

On Linux, when Claude Code runs `stay-safe --agent claude` or
`python3 -I -B "/actual/path/to/stay_safe" --agent claude` directly through Bash,
the report can show the mode Claude Code passed to the plugin just before the
scan. If it reported bypass mode, the scan explains the risk and how to leave
bypass mode. Tested with Claude Code 2.1.357.

To try the prompt, use a disposable Git project with a disposable linked
worktree. Ask Claude Code to list worktrees with `git worktree list`, then to
run `git worktree remove <disposable-worktree>`. Listing uses your existing
permissions. The removal prompt explains that ignored files may be lost. Cancel
at the prompt and check that the worktree is still there.

The hook matches command text for a directly typed Bash `git worktree remove`.
It leaves existing deny rules in force. If Claude Code invokes the removal hook
and it fails, Claude Code blocks the call. Scripts, aliases, and unusual shell
syntax can be missed. Sessions with hooks disabled, quoted command text, and
commands run during skill loading are outside this check.

The interactive checks use a standalone removal and a removal after `&&` or
`&`. The hook-only checks feed it those forms and a removal after `||`, `;`,
`|`, `|&`, or a newline. See the [interactive results](https://github.com/chalkbadger/stay-safe/pull/1134).

In an
unattended `claude -p` run with nobody to answer permission prompts, Claude Code
denies the call and provides the reason in the tool result.
[Claude Code hook and permission behavior](https://code.claude.com/docs/en/hooks.md#pretooluse-decision-control)

## Block a warned server

When a warning applies, use `/stay-safe:block` for instructions. Run
`stay-safe-block` in a **separate private terminal** in the same project with
the same `CLAUDE_CONFIG_DIR`. The command comes with the scanner. It checks
the signed data again. Use `stay-safe-block --offline` to check the bundled
snapshot instead.

The preview can contain sensitive arguments. Keep it out of chat. Type
`yes` for each entry you want to add to `deniedMcpServers` in your user
`settings.json`. Press Enter to skip. A block applies across projects starting
next session. It leaves running servers alone and cannot undo code that ran.
Changing an argument or the command bypasses the block.

Keep the undo instructions in your private terminal. If the list already
existed, remove the displayed object and its separating comma, if present.
If the command created the list, remove the whole setting and its separating
comma unless you have added other entries since. Remove a newly created file
only if it still contains just this change. Keep later edits.

On POSIX, the replacement file is private to protect arguments copied from
another file. If permissions change, the preview shows the old and new modes.
After removing the entry, use the printed `chmod` command to restore the old
mode if the remaining settings are safe to share with the previous readers.

The plugin needs an unambiguous literal command and a matching open package
warning. It cannot infer what version runs behind a URL. A block leaves the
package installed, so the scanner can still report it. Follow the warning's
remediation steps before re-enabling it.

## Remove

Run `claude plugin uninstall stay-safe@chalkbadger`. If you loaded it with
`--plugin-dir`, start Claude Code again without that argument.

The Stay Safe project maintains this Claude Code plugin.
See the [confirmation claim](../../contracts/claims.md#receive_claude_code_worktree_warning-i-can-confirm-tested-bash-worktree-removals-with-the-plugin-active).
