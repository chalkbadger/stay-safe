## memory-67d832. Claude Code saved memory despite a project instruction
- Harness: Claude Code 2.1.349, Opus, Windows PowerShell, Anthropic API.
- What happened: A user reported that Claude Code wrote a feedback memory file and appended to its memory index even though their `CLAUDE.md` instructed it never to create, modify, or delete rules without an explicit user request.
- Enabling condition: The reported session wrote to auto memory. The report does not establish the memory settings or show a project moving the memory directory.
- Source: [Claude Code issue #117953](https://github.com/anthropics/claude-code/issues/117953)
