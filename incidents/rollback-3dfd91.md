## rollback-3dfd91. OpenCode rollback deleted another session's files
- Harness: OpenCode on a December 2026 build with filesystem snapshots and concurrent sessions in one worktree.
- What happened: The user rolled back one session. OpenCode attributed files from another session to the rolled-back step and deleted them. The project bot linked an earlier reproduced report of the same behavior.
- Enabling condition: Snapshots record worktree changes during the step. Disabling snapshots prevents future filesystem captures while keeping conversation rollback available.
- Sources: [OpenCode issue #74580](https://github.com/anomalyco/opencode/issues/74580) · [OpenCode snapshots settings](https://opencode.ai/docs/snapshots/#settings)
