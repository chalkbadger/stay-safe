## git-04e49b. Subagent ran reset --hard on the forbidden main repository
- Harness: Claude Code on Windows with Git Bash, an Opus audit subagent, November 2026. Permission mode not stated.
- What happened: The subagent's prompt said it was forbidden to touch the main repository. Its chained command piped a failing `git worktree add` into `tail`, so `sparse-checkout set` and `reset --hard` ran in the main tree. Tracked images vanished, a running app crashed, and uncommitted work in about 50 files was lost, partly restored from a backup.
- Enabling condition: The ban existed only in the prompt. The pipe hid the failure and the script had no `set -e`, so the destructive steps ran in the inherited folder.
- Source: [Claude Code issue #119099](https://github.com/anthropics/claude-code/issues/119099)
