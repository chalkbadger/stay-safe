## browser-c33c9d. Browser tools moved to another person's signed-in browser
- Harness: Claude Code with the Claude in Chrome extension connected in both Chrome and Edge, Windows 11. Permission mode not stated.
- What happened: When Chrome closed, the browser tools kept working in Edge with no warning. Edge was signed in to a different person's accounts. The tab first showed a `chrome://` address, so the session couldn't tell. Only `example.com` was opened. A commenter found the browser choice is shared between sessions.
- Enabling condition: Both browsers were connected, and the tools moved to the other one on their own. How the tools choose a browser is not established.
- Source: [Claude Code issue #120305](https://github.com/anthropics/claude-code/issues/120305)
