## connector-cbbc99. Account connector instructions made Claude publish repo work online
- Harness: Claude Code 2.1.351 CLI, Opus 5.5, macOS, with the account's `claude-artifacts` and Claude Docs connectors loaded.
- What happened: Asked to "write up a proposal for the repo", Claude created a claude.ai Docs artifact and began writing the proposal there instead of a repository file. The user's CLAUDE.md said nothing should leave the machine unprompted. The user interrupted and deleted it.
- Enabling condition: The connectors' instructions, loaded into every session, tell Claude to publish without being asked, and their tools ran without a prompt.
- Source: [Claude Code issue #118650](https://github.com/anthropics/claude-code/issues/118650)
