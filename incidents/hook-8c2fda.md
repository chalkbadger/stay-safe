## hook-8c2fda. Codex import silently dropped a Claude Code guard hook
- Harness: Codex CLI 0.180.0 on Linux, `/import` of Claude Code user settings.
- What happened: `/import` left out every Claude Code hook handler with an `if` or `args` field and still printed "Hooks: 1 imported, 0 failed". A PreToolUse guard written like the `rm -rf` example in Claude Code's hooks reference was missing from `hooks.json`, the reporter shows.
- Enabling condition: The import counts hooks per event name, so a dropped handler doesn't show. Nothing told the user that the guard didn't come along.
- Source: [Codex issue #70460](https://github.com/openai/codex/issues/70460)
