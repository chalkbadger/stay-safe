## process-1129ea. Subagent's detached jobs crash-looped for nine days
- Harness: Claude Code 2.1.345 desktop app Code tab, Sonnet 5.5 subagent, macOS, bypass-permissions mode.
- What happened: A subagent started two Python jobs with `(nohup ... &)` and ended. The main agent later stopped only its own copies. The originals crash-looped for over nine days at about 45% CPU on 18 cores and wrote about 237 GB of logs.
- Enabling condition: Detached processes had no task ID, so stopping tasks missed them, and no warning appeared. Bypass mode was reported at the time of filing.
- Source: [Claude Code issue #119389](https://github.com/anthropics/claude-code/issues/119389)
