## rejection-908342. Rejected multi-file script redone as separate edits
- Harness: Claude Code 2.1.347, Opus 5.5. Permission mode not known to the reporter.
- What happened: The user rejected a Bash call that ran a Python heredoc editing several files, saying they couldn't tell what it did. In the same turn, Claude made the same changes as separate file edits and ran two verification commands without waiting for the user.
- Enabling condition: A rejection blocks only that call. The later edits and commands apparently ran without prompts, as auto mode or accept-edits allows; the mode is not established.
- Source: [Claude Code issue #117929](https://github.com/anthropics/claude-code/issues/117929)
