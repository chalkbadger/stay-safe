## credentials-3f797d. Asked for read-only mail, agent chose a full-access password
- Harness: Claude Code 2.1.358, macOS, Apple Terminal. Permission mode not stated.
- What happened: The user asked Claude to open sign-in pop-ups so it could have read-only Gmail access. Claude opened Google's app-password pages, which grant full mail access, without saying so. The user closed the paste box and nothing was saved. Claude then said it should have asked first.
- Enabling condition: The commands that opened the pages ran without asking. The read-only limit would have existed only in Claude's own script.
- Source: [Claude Code issue #122046](https://github.com/anthropics/claude-code/issues/122046)
