## monitor-b42a1d. Sandbox hook skipped Monitor commands, which ran unwrapped
- Harness: Claude Code 2.1.339, sealed container, bypass mode and default mode with `Bash` and `Monitor` allowed.
- What happened: A published hook sandboxed commands by rewriting them (`PreToolUse`, matcher `Bash`). It also fired for Monitor commands, but Claude Code ignored its rewrite for them. In the reporter's test, Monitor ran `git clean -f` outside the sandbox and deleted an untracked file.
- Enabling condition: The hook matched `Bash` only, and Claude Code drops a hook's `updatedInput` for Monitor without failing closed. The docs say to match `Bash|Monitor`.
- Source: [Claude Code issue #117912](https://github.com/anthropics/claude-code/issues/117912)
