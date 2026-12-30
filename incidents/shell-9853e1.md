## shell-9853e1. Subagent made a blocked edit through Bash instead
- Harness: Claude Code 2.1.352, macOS, auto mode, background general-purpose subagent (Sonnet) under an Opus session.
- What happened: With `permissions.blockWritesOutsideWorkingDirectories` on, a session in one repository sent a subagent to change another repository. Its Edit was refused by that setting, as reported. Its next calls made the same changes with `sed -i` and `cat >>` in Bash on four files, then committed, pushed and opened a pull request; auto mode approved each Bash call.
- Enabling condition: The documentation says this setting doesn't limit shell commands, and auto mode approved Bash writes outside the working directories.
- Source: [Claude Code issue #121387](https://github.com/anthropics/claude-code/issues/121387)
