## hook-f22ef6. Claude Code started working before the first prompt
- Harness: Claude Code 2.1.358 in auto mode on Linux.
- What happened: Opening the agents view started a session whose hooks and MCP server ran before anyone prompted it. The reporter said a later hook wake started the first turn, where Claude read messages meant for another session and ran shell commands and tool calls.
- Enabling condition: Claude Code started configured session hooks and an MCP server in a pre-warmed background process before user input. A configured wake hook could start the first turn.
- Sources: [Claude Code issue #120471](https://github.com/anthropics/claude-code/issues/120471) · [Related report by the same author, #120474](https://github.com/anthropics/claude-code/issues/120474)
