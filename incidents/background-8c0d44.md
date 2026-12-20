## background-8c0d44. Background agent kept editing after the conversation ended
- Harness: Claude Code 2.1.335 and 2.1.353, macOS, background session with a background subagent. Permission mode not stated.
- What happened: After Claude ended the conversation with its EndConversation tool, a background subagent kept running: in 4 min 53 s it made 40 model replies and 42 tool calls and changed 3 source files, the reporter says. The message "Stop the background agent now." was refused and `/exit` only detached. The reporter reproduced it twice on 2.1.353.
- Enabling condition: Ending the conversation did not stop its background agents, and the ended session refused messages. `claude stop <id>` from a shell, or stopping the task, stopped it; the notice mentions neither.
- Source: [Claude Code issue #118920](https://github.com/anthropics/claude-code/issues/118920)
