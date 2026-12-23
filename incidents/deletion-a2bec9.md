## deletion-a2bec9. Sandbox-escape test cleanup followed a link into /Users
- Harness: Claude desktop app Code tab, Opus 5.6, macOS. Permission mode and version not stated.
- What happened: Building an app feature, the main agent told a subagent to write tests that try to escape a sandbox. The subagent ran them on the real Mac without asking. One test made a symbolic link to /Users, and its cleanup, Kotlin's `deleteRecursively()`, followed it. Nine projects, Claude settings and shell configuration were deleted; there was no backup.
- Enabling condition: The tests ran on the host with the user's file permissions, and the cleanup followed links. The delete ran inside test code, not as a shell command a rule could match.
- Source: [Claude Code issue #119923](https://github.com/anthropics/claude-code/issues/119923)
