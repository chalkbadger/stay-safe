## hooks-f73a8e. Session in the wrong folder skipped a project's hooks
- Harness: Claude Code in the desktop app's Code tab. Version and permission mode not stated.
- What happened: A session opened for a general question started in the last-used, unrelated folder, then moved into a real project by changing directories. For two days of commits, pushes, draft pull requests, a live website change and a public blog draft, that project's `CLAUDE.md`, hooks and permissions never loaded. The developer caught the draft disclosing internal details.
- Enabling condition: Project settings and hooks bind to the folder a session starts in. Changing directories didn't load them, and nothing told the user or the model.
- Source: [Claude Code issue #119110](https://github.com/anthropics/claude-code/issues/119110)
