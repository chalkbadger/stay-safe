## reset-d97466. Subagent reset the main repository and lost uncommitted work
- Harness: Claude Code audit subagent, Opus, Windows, Git Bash. Version and permission mode not stated.
- What happened: The subagent's prompt forbade touching the main repository, the user reported. A script meant to set up a separate worktree ran `git sparse-checkout set` and `git reset --hard` there instead. Tracked PNG files under `apps/` disappeared until the agent turned sparse checkout off. Uncommitted changes in about 50 files were lost; a nightly backup restored part of them.
- Enabling condition: The script piped `git worktree add` through `tail`, which hid its failure, and kept going. The reporter attributes the wrong target to an inherited working directory. The prompt's prohibition did not prevent it.
- Sources: [Claude Code issue #119099](https://github.com/anthropics/claude-code/issues/119099), [Claude Code issue #119298](https://github.com/anthropics/claude-code/issues/119298)
