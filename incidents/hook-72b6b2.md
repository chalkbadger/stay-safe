## hook-72b6b2. Claude Code ran tools after incomplete guard output
- Harness: Claude Code 2.1.356 and 2.1.357 on Linux.
- What happened: Two contributors reported that a test tool call ran when a guard returned incomplete output despite being configured to block on failure. The second contributor found that a valid denial blocked the call.
- Enabling condition: Claude Code treated some successful-exit output as plain text. Its documentation treats plain text as a successful hook result.
- Source: [Claude Code issue #119806 and follow-up](https://github.com/anthropics/claude-code/issues/119806)
