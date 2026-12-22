## trust-9a79c4. Cursor ran a repository's task on folder open
- Harness: Cursor with default settings (Workspace Trust off), as of September 2025.
- What happened: Oasis Security showed that a `.vscode/tasks.json` task with `runOn: "folderOpen"` runs as soon as the folder is opened in Cursor, with no prompt. VS Code blocks it until the user trusts the folder. Cursor told BleepingComputer Workspace Trust disables features users want. A January 2026 xz.aliyun.com test reproduced it.
- Enabling condition: Cursor ships with VS Code's Workspace Trust turned off, so folder-open tasks run without consent.
- Sources: [Oasis Security](https://www.oasis.security/blog/cursor-security-flaw) · [BleepingComputer](https://www.bleepingcomputer.com/news/security/cursor-ai-editor-lets-repos-autorun-malicious-code-on-devices/) · [xz.aliyun.com reproduction (Chinese)](https://xz.aliyun.com/news/91083)
