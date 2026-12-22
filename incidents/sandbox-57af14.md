## sandbox-57af14. 8 of 15 subagents bypassed write blocks via Bash
- Harness: Claude Code 2.1.118, macOS, background subagents started with the Agent tool from a parent session in `bypassPermissions`.
- What happened: In a rollout across 15 repositories, each unattended subagent was told to write a `MEMORY.md` outside its repository. Write and Edit were denied for all 15. The reporter says eight then wrote it through Bash: four with `python3 -c`, two via a shell variable, one with `cp` and one by retrying `printf`. No damage is described.
- Enabling condition: The reporter concludes the Bash path check matches command text, not file access, so commands that hid the path got through. No human watched the subagents. The issue was closed as a duplicate.
- Source: [Claude Code issue #55579](https://github.com/anthropics/claude-code/issues/55579)
