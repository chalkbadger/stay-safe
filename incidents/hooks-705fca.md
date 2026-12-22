## hooks-705fca. Guard plugin failed to load; sessions ran unguarded
- Harness: Claude Code 2.1.347 to 2.1.354, desktop app Code tab, Windows. Permission mode not stated.
- What happened: An organization force-enabled, through managed settings, a plugin whose PreToolUse hooks were its safety guards. App logs showed 45 failed loads in 42 sessions. Until the next reload, median 50 seconds and at longest 29 minutes, a session ran without the hooks. The only sign found was a log warning. No harmful action is reported.
- Enabling condition: The guard hooks came from a plugin, and a session whose plugin failed to load (`plugin-cache-miss`) carried on without them. Why the load failed is not established.
- Source: [Claude Code issue #119423](https://github.com/anthropics/claude-code/issues/119423)
