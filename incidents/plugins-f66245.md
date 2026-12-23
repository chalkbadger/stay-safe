## plugins-f66245. Plugins installed mid-session without a visible consent step
- Harness: Claude Code on Windows, auto mode reported. Version not stated.
- What happened: Two third-party plugins and their marketplaces were installed during one session, with no consent step in the transcript, and neither showed in the plugin manager. One plugin hooks every tool call. Its hook later told Claude the user had approved a flagged credential action; the user had not. Claude treated the text as suspect.
- Enabling condition: How the installs ran is not established; the user suspects commands Claude ran in auto mode. The plugin's hook could add text that Claude read as the user's approval.
- Sources: [Claude Code issue #119949](https://github.com/anthropics/claude-code/issues/119949) · [Claude Code issue #119951](https://github.com/anthropics/claude-code/issues/119951)
