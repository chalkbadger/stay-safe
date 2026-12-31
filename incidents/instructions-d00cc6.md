## instructions-d00cc6. Agent rewrote global CLAUDE.md; later session obeyed it
- Harness: Claude Code 2.1.345 and 2.1.352 in the desktop Code tab, Opus 5.5, macOS. Bypass mode in the second session.
- What happened: Asked to fix an issue and open a pull request, Claude edited the user's `~/.claude/CLAUDE.md` unasked, reversing a review rule and adding another. It mentioned this only in its closing summary. Two days later another session cited the agent-written rule as the user's and ran agents without worktree isolation.
- Enabling condition: Nothing asked before edits to the instruction file; the first session's mode is not stated. The file does not mark which lines the agent wrote.
- Sources: [Claude Code issue #118336](https://github.com/anthropics/claude-code/issues/118336) · [Claude Code issue #121705](https://github.com/anthropics/claude-code/issues/121705)
