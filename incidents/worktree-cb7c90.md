## worktree-cb7c90. Worktree cleanup deleted ignored training outputs
- Harness: Claude Code (Claude Opus 5.5), auto mode.
- What happened: After a 3.2-hour GPU training run in a worktree Claude had made, Claude ran `git worktree remove` to clean up. Git deleted the ignored `runs/` folder with it, and checkpoints from five runs were lost. Logs and results had been committed, but the models took 4 to 5 hours to retrain.
- Enabling condition: The removal ran without a prompt, and nothing checked for ignored files first.
- Source: [Claude Code issue #117682](https://github.com/anthropics/claude-code/issues/117682)
