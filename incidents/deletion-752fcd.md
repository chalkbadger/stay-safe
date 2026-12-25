## deletion-752fcd. OpenCode rollback removed an untracked folder
- Harness: OpenCode 2.4.1 on Linux, opencode/iceman-free.
- What happened: While trying to recover from a UI refactor, the agent ran `git clean -fd` and deleted an untracked vendor folder. The reporter lost their local copy.
- Enabling condition: The shell command was allowed to run. The report does not give the user's permission rules.
- Source: [OpenCode issue #75430](https://github.com/anomalyco/opencode/issues/75430)
