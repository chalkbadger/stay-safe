## hook-f72f9c. Guard hooks timed out under load; calls went ahead
- Harness: Claude Code on Windows 11, two project PreToolUse command hooks with `timeout: 10`. Permission mode not stated.
- What happened: With the machine at 100% CPU, hook runs took 11.7 to 32 seconds, past their timeout. Tool calls went ahead with no warning to the session, the reporter says, and four hook processes were left running. A commenter saw the same silence in the terminal under lighter load.
- Enabling condition: A hook that fails or times out lets the call continue to normal permission checks unless the hook sets `"onFailure": "block"`. These hooks were written to fail open.
- Sources: [Claude Code issue #120321](https://github.com/anthropics/claude-code/issues/120321) · [Claude Code issue #120864](https://github.com/anthropics/claude-code/issues/120864)
