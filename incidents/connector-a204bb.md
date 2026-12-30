## connector-a204bb. Blocked claude.ai connector tools ran in the CLI
- Harness: Claude Code CLI 2.1.358, auto mode, a claude.ai Zoho Books connector.
- What happened: The user set the connector's write tools to Blocked or Always ask on claude.ai. In the CLI, a Blocked tool ran twice, changing live accounting records, and Always ask tools ran without a prompt. A `permissions.deny` entry in `~/.claude/settings.json` stopped them at once.
- Enabling condition: The CLI didn't apply the per-tool limits set on claude.ai. Two earlier reports describe the same.
- Sources: [Claude Code issue #121102](https://github.com/anthropics/claude-code/issues/121102) · [Claude Code issue #64521](https://github.com/anthropics/claude-code/issues/64521) · [Claude Code issue #65843](https://github.com/anthropics/claude-code/issues/65843)
