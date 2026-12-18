## worktree-cb7c90. Worktree cleanup deleted trained models
- Harness: Claude Code, Opus 5.5, auto mode. Version and operating system not stated.
- What happened: Claude trained a model for 3.2 hours in a git worktree it had created, saving checkpoints to an ignored `runs/` folder. To clean up, it ran `git worktree remove <path>` without checking for ignored files. The checkpoints of that run and four smaller ones were reported deleted. Results had been committed; the models needed 4 to 5 hours of retraining.
- Enabling condition: `git worktree remove` deletes ignored files without a warning. Whether auto mode asked before the command is not stated.
- Source: [Claude Code issue #117682](https://github.com/anthropics/claude-code/issues/117682)
