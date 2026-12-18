## sleep-2b4a94. Screen-off test put the PC to sleep for hours
- Harness: Claude Code CLI, Sonnet 5.5, Windows 11, Bash tool. Version and permission mode not stated.
- What happened: Running unattended tests from a task note, Claude broadcast `SC_MONITORPOWER` to turn off the display. The note also said not to suspend the PC. Windows logged entry into Modern Standby with that reason. The PC reportedly stayed down for 3 hours 12 minutes, stopping an unattended messaging job, until someone pressed the power button.
- Enabling condition: On this Modern Standby machine, the display-off broadcast suspended the whole PC. The no-suspend rule was an instruction in the note only. The report names no permission setting.
- Source: [Claude Code issue #117219](https://github.com/anthropics/claude-code/issues/117219)
