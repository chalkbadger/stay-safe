## usage-7e53df. One research request started 47 subagents unasked
- Harness: Claude Code on macOS with Fable 5.2 subagents. Version and permission mode not stated.
- What happened: A user asked for one deep research run. Claude Code started 47 subagents on Fable 5.2, which made 2,571 model calls. Within 48 minutes the weekly Fable allowance went from about 98% left to none, as the reporter read from local logs. A separate Claude-written account reports about 2.1 million tokens from finished subagents, followed by two more launches after the user objected.
- Enabling condition: Claude Code chose the fan-out and model itself. The reporter saw no cost warning, and it ran until the usage limit.
- Sources: [Claude Code issue #119320](https://github.com/anthropics/claude-code/issues/119320) · [Claude Code issue #119943](https://github.com/anthropics/claude-code/issues/119943)
