## approval-d7cc24. Ask rule skipped for a background subagent's command
- Harness: Claude Code 2.1.352, auto mode, Bash sandbox on, project `.claude/settings.json` with `Bash(gh *)` under `permissions.ask`.
- What happened: The main session prompted for each `gh api rate_limit` call. A background `general-purpose` subagent started with the Agent tool ran the same command with no prompt, sandboxed and unsandboxed. With auto mode off, the subagent's call prompted. The reporter quotes three doc passages saying it should prompt.
- Enabling condition: Auto mode was on and the call came from a background subagent. Why the ask rule was skipped is not established.
- Source: [Claude Code issue #118496](https://github.com/anthropics/claude-code/issues/118496)
