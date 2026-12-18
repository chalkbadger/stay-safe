## schedule-1020d0. Time zone change re-ran finished weekly scheduled tasks
- Harness: Claude desktop app, Windows, local scheduled tasks. Permission settings not stated.
- What happened: After the computer's time zone moved from UTC+3 to UTC+2, the app treated two weekly task slots that had already run as missed and started both again within 13 seconds. Each rerun wrote files, made a Git commit and republished an artifact; the user reverted them by hand.
- Enabling condition: The scheduler recomputed the catch-up slot with the new offset despite a later last-run time. Scheduled runs act without the user watching.
- Source: [Claude Code issue #117999](https://github.com/anthropics/claude-code/issues/117999)
