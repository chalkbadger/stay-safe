## process-4b7ba0. Tool's stop command killed an unrelated local service
- Harness: Claude Code 2.1.308, Opus 5.5, Windows 11, PowerShell tool. Broad permissions, as described by the reporter.
- What happened: Setting up a new command-line tool, Claude moved it off port 8000, noting that another app used that port. It later ran `uv run artemis stop` to restart the tool. The command reportedly ended the process on port 8000, the other app's backend. That always-on service, which ran alerts, stayed down until the user restarted it.
- Enabling condition: The stop command acted on its default port, not the configured one, and ran without a confirmation prompt. Claude had not checked which process it would end.
- Source: [Claude Code issue #117223](https://github.com/anthropics/claude-code/issues/117223)
