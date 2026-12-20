## worktree-b7f412. Uncommitted work in a temporary worktree went missing
- Harness: Codex Desktop, macOS (Darwin 24.6.0 arm64), app-server 0.171.0-alpha.13.2. Approval and sandbox mode not stated.
- What happened: Asked for a feature branch, Codex created a Git worktree under `/private/tmp`, made and tested changes there and left them uncommitted. At a later session the directory was gone; the branch survived at its base commit. An afternoon of work, 14 files, was reported recovered from session tool-call history.
- Enabling condition: Not established. The report does not say what removed the directory; the only copy of the work was in a temporary path.
- Source: [Codex issue #69435](https://github.com/openai/codex/issues/69435)
