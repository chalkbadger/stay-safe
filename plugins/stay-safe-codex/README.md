# Stay Safe for Codex

Load this opt-in plugin for a short settings check when you start Codex and
warnings when a patch targets an extra writable folder outside your project.

## Install and trust

Use Codex CLI 0.179.0 or later. Install the scanner first, with Python 3.9 or later:

```sh
pipx install stay-safe==0.3.11
```

Then add the chalkbadger marketplace at the release tag and install the plugin:

```sh
codex plugin marketplace add chalkbadger/stay-safe --ref v0.3.11
codex plugin add stay-safe@chalkbadger
```

To work from a checkout instead, install the scanner from it into an active
virtual environment, then run `codex plugin marketplace add .` from the checkout.

From the project you want to check, start Codex. Open `/hooks`, review and trust
Stay Safe's `SessionStart` and `PreToolUse` hooks, then start a new session.
Review the hooks again when Codex asks after an update. Use the checkout install
above to try the edit hook before it ships in a release. On Python 3.9 and
3.10, start Codex from the Python environment where Stay Safe is installed so
the edit hook can use its bundled TOML reader.
[Codex hook trust](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks)

Each new session with the trusted hook runs the local Codex scan and makes one
HTTPS GET to the [signed chalkbadger data file](https://chalkbadger.com/data/stay-safe-v1.json.signed).
The request sends no settings or report data. Stay Safe matches configured pins
locally and keeps the response and report in memory. Session startup continues
when the scanner is unavailable, the scan runs out of time, or the download
fails.

## Verify the plugin

The updated scanner adds the short findings and unchecked count to the startup
notice. An older scanner still shows its one-line notice. For a manual edit
when available or the detailed report, ask the check skill for the command to
run in a separate terminal. Older scanners already print the detailed report
without `--full`.

Send the first message in the new session and look for the **Stay Safe** hook
notice. A matching public warning appears first. The notice gives the
publication date when the scan used the data and flags incomplete checks.

Find `check (stay-safe)` under `/skills` → **List skills**. Select the skill
to insert `$stay-safe:check`, then send it to get the short and full report commands. Run
the command in a separate local terminal.

## Check an edit outside the project

In a disposable project, list a disposable folder outside it under
`sandbox_workspace_write.writable_roots` in `~/.codex/config.toml` (or
`$CODEX_HOME/config.toml`). Start Codex in workspace-write mode and ask it to
add a harmless file in that folder using `apply_patch`. Look for a Stay Safe
hook message naming the configured folder. It appears once per folder per
session. Review the folder in `writable_roots` if you want approval for future
edits there. Codex still decides when to ask.

The edit hook reads the legacy list in your Codex home. It checks local
`apply_patch` calls against the project's working directory. Other config
layers, permission profiles, shell commands, MCP tools and input typed into an
open terminal are outside this check. If the hook can't read the write settings,
it reports the gap. The edit hook sends no network requests.

Codex gives plugins no way to ask before a command runs, so this plugin has no
worktree-removal prompt. Your usual Codex approval settings still apply.
[Codex hook behavior](https://learn.chatgpt.com/docs/hooks#pretooluse)

## Remove

Exit Codex and remove the plugin to stop its hooks. Other hooks and approval
settings stay in place. To remove the local marketplace entry too, run the
second command. You can delete the empty notice markers in
`~/.codex/stay-safe-edit-notices` (or the same folder under `$CODEX_HOME`) after
exiting Codex.

```sh
codex plugin remove stay-safe@chalkbadger
codex plugin marketplace remove chalkbadger
```
