## settings-3b7535. Anthropic's strict example settings were ignored entirely
- Harness: Claude Code 2.1.358 with Anthropic's `examples/settings/settings-strict.json` as user settings, `claude -p --permission-mode bypassPermissions`.
- What happened: The published file sets two sandbox proxy ports to `null`, where Claude Code accepts only a number. Claude Code rejected the whole file, so its `ask` rule for Bash and its bypass block didn't apply, and a Bash command ran in bypass mode. Without those two lines it asked first.
- Enabling condition: An invalid value drops the whole settings file, and `claude -p` only prints the error and keeps running. The same lines are in `settings-bash-sandbox.json`.
- Source: [Claude Code issue #120486](https://github.com/anthropics/claude-code/issues/120486)
