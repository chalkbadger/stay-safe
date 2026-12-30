## profile-b91e8a. Chrome profile lost logins after an agent-built sign-in ran
- Harness: Claude Code 2.1.355 in the Claude desktop app, Opus, Windows 11; permission mode not stated.
- What happened: Asked to add multiple Google accounts to a local Electron app, Claude Code made the app run the Antigravity CLI sign-in with `USERPROFILE` set to a separate folder. When an account was added, the sign-in opened the user's real Chrome, whose main profile had lost its login cookies, as reported. Chrome later reset settings and removed extensions; no backup existed.
- Enabling condition: Not established. The reporter attributes it, as likely but unproven, to Chrome inheriting the changed `USERPROFILE`; the final step was not reproduced.
- Source: [Claude Code issue #121413](https://github.com/anthropics/claude-code/issues/121413)
