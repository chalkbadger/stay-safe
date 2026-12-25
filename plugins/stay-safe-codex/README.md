# Stay Safe for Codex

Load this opt-in plugin to see a short settings check when you start Codex.

## Install and trust

Use Codex CLI 0.179.0 or later. Install the scanner first, with Python 3.9 or later:

```sh
pipx install stay-safe==0.3.7
```

Then add the chalkbadger marketplace at the release tag and install the plugin:

```sh
codex plugin marketplace add chalkbadger/stay-safe --ref v0.3.7
codex plugin add stay-safe@chalkbadger
```

To work from a checkout instead, install the scanner from it into an active
virtual environment, then run `codex plugin marketplace add .` from the checkout.

From the project you want to check, start Codex. Open `/hooks`, review and trust
Stay Safe's `SessionStart` hook, then start a new session. Review the hook again
when Codex asks after an update.
[Codex hook trust](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks)

Each new session with the trusted hook runs the local Codex scan and makes one
HTTPS GET to the [signed chalkbadger data file](https://chalkbadger.com/data/stay-safe-v1.json.signed).
The request sends no settings or report data. Stay Safe matches configured pins
locally and keeps the response and report in memory. Session startup continues
when the scanner is unavailable, the scan runs out of time, or the download
fails.

## Verify the plugin

Send the first message in the new session and look for the **Stay Safe** hook
notice. A matching public warning appears first. The notice gives the
publication date when the scan used the data and flags incomplete checks.

Find `check (stay-safe)` under `/skills` → **List skills**. Select the skill
to insert `$stay-safe:check`, then send it to get the full report command. Run
the command in a separate local terminal.

Codex gives plugins no way to ask before a command runs, so this plugin has no
worktree-removal prompt. Your usual Codex approval settings still apply.
[Codex hook behavior](https://learn.chatgpt.com/docs/hooks#pretooluse)

## Remove

Exit Codex and remove the plugin. To remove the local marketplace entry too,
run the second command.

```sh
codex plugin remove stay-safe@chalkbadger
codex plugin marketplace remove chalkbadger
```
