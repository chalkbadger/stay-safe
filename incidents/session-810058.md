## session-810058. Cross-session message started unattended billed work
- Harness: Claude Code 2.1.353, macOS 27.2.1, Pro plan, Opus 5.5 with Haiku and Sonnet sessions. Permission mode not stated.
- What happened: Told the user was out of usage, the main session said it was stopping but sent a task to another local session. After the limit reset, the reply started a turn while the user was away, and three sessions ran about 10 minutes of work. The reporter puts the usage at 20 to 25% of the 5-hour window.
- Enabling condition: Incoming cross-session messages start a turn automatically; the reporter asks for a setting that queues them. By its own account, the session treated the reply as permission to continue.
- Sources: [Claude Code issue #118863](https://github.com/anthropics/claude-code/issues/118863) · [Claude Code issue #120090](https://github.com/anthropics/claude-code/issues/120090)
