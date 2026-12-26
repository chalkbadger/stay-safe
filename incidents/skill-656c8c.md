## skill-656c8c. Skill's quoted example command wrote a GitHub token
- Harness: Claude Code on Windows 11 with Git Bash, tested on 2.1.337 and 2.1.358. Permission mode not stated.
- What happened: A skill for auditing other skills quoted a published proof of concept, `` !`gh auth token > token` ``, inside a code span. Claude Code ran it as a load-time command. From September 13 to November 6, 2026, loads wrote a GitHub CLI token to a file in four folders, three of them cloud-synced, with nothing shown.
- Enabling condition: Claude Code runs the inline `!` form even inside code spans, code blocks and comments. The user's allow rules matched the command, so it ran without a prompt.
- Sources: [Claude Code issue #120594](https://github.com/anthropics/claude-code/issues/120594) · [Reporter's write-up](https://github.com/LcplYoohoo/claude-skills/blob/main/SECURITY.md)
