## remote-7af8af. Rejected Remote Control messages ran hours later as input
- Harness: Claude Desktop 19.39161.4 on macOS, Claude Code 2.1.353, a scheduled-task session in auto mode with Remote Control on.
- What happened: While the session was paused, the user wrote two messages from a Remote Control client, which showed them as rejected. Hours later, when the session resumed, both arrived 160 ms apart as human input and were injected into the running turn. Nothing harmful ran, but the session would have acted on any stale instruction in them.
- Enabling condition: The replayed messages carried no send time, so the model couldn't tell them from new ones, and auto mode acts on user input without asking.
- Source: [Claude Code issue #119005](https://github.com/anthropics/claude-code/issues/119005)
