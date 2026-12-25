## hook-2a578a. Auto mode skipped a hook's confirmation prompt
- Harness: Claude desktop app for Windows, Code tab, Claude Code 2.1.358, Windows 11, auto mode, local stdio MCP server.
- What happened: A project PreToolUse hook returned "ask" for certain calls of an MCP tool. The user asked Claude to run a test, and in auto mode the flagged call ran with no prompt, the report says. The transcript records the hook's "ask" output, then the tool result. In default mode the same call showed the prompt.
- Enabling condition: Auto mode was the default mode. Not established whether auto mode skips hook prompts generally or approved this call because the user had just asked for it.
- Source: [Claude Code issue #120354](https://github.com/anthropics/claude-code/issues/120354)
