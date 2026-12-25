## disk-cb6439. Subagent's cat command filled a Mac's disk
- Harness: Claude Code 2.1.346, Claude Opus 5.6 subagent, macOS 27.0, case-insensitive APFS. Permission mode not stated.
- What happened: A subagent joined three files with `cat e2.fp e3.fp e4.fp > E4.fp`. The file grew to 38,212,455,881 bytes in about seven minutes and the volume reached 100%, the report says. Claude Code moved the command to the background after its 400-second timeout and did not stop it.
- Enabling condition: The output name differed from an input only in case, so on that volume cat appended to a file it was reading. The 5 GB background output limit does not cover files a command writes.
- Source: [Claude Code issue #120470](https://github.com/anthropics/claude-code/issues/120470)
