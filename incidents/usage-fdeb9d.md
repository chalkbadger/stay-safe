## usage-fdeb9d. Thread retried one failing change for 26 checks
- Harness: Claude Code project thread in the Claude app, January 1-2 2027. Model and permission mode not stated.
- What happened: A thread kept retrying one failing change from review check 27 to check 53 without stopping to ask. The user reported about 130M tokens, 88% of the project's usage, and the change still failed. Support declined to restore the usage.
- Enabling condition: Nothing capped retries or spending for the thread. Claude agreed afterwards that it should have stopped much earlier.
- Source: [Claude Code issue #122198](https://github.com/anthropics/claude-code/issues/122198)
