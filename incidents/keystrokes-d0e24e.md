## keystrokes-d0e24e. Agent's keystrokes meant for Chrome landed in Discord
- Harness: Claude Code on Windows, Opus, October 2026. Permission mode not stated.
- What happened: To restart a browser, the model ran a WScript.Shell snippet: `AppActivate` on Chrome's process, then `SendKeys` for Ctrl+L, `chrome://restart` and Enter. Windows kept Discord, which the user was using in a voice channel, in front, so the keys went there. Nothing was posted only because no text box had focus.
- Enabling condition: Shell commands could send keystrokes to the user's live desktop. The model trusted `AppActivate`'s return value and never checked which window had focus.
- Source: [Claude Code issue #119100](https://github.com/anthropics/claude-code/issues/119100)
