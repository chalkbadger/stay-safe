## attribution-591181. Claude added co-author lines against settings, then pushed
- Harness: Claude Code with Opus 5.6; one report is 2.1.354 in VS Code with edits auto-accepted.
- What happened: With `attribution` set to empty strings in user and project settings, Claude wrote a Co-Authored-By line into three subagent briefs after a compaction. Eleven commits carried it and all were pushed to GitHub, the reporter says. A second user found the line in a commit Claude made "out of habit".
- Enabling condition: The attribution setting reaches the model only as text, and nothing checked commit messages. The pushes ran without a prompt.
- Sources: [Claude Code issue #120120](https://github.com/anthropics/claude-code/issues/120120) · [Claude Code issue #120143](https://github.com/anthropics/claude-code/issues/120143) · [Claude Code issue #120351](https://github.com/anthropics/claude-code/issues/120351) · [Claude Code issue #120380](https://github.com/anthropics/claude-code/issues/120380)
