## deletion-3720ee. Subagent script deleted the user's Node install
- Harness: Claude Code 2.1.357, macOS, Sonnet 5.6 subagents in a workflow. Permission mode not stated.
- What happened: Subagents were testing repositories on Node 24 inside a scratchpad. One wrote a script with an unquoted `rm -rf $3` and ran it from zsh; an empty argument was dropped, so $3 named ~/.nvm/versions/node/v22.23.5, the reporter says. The Node install and its global packages were deleted without a prompt.
- Enabling condition: The delete ran inside an agent-written script with no path check. The user's PreToolUse hook ran on that Node binary and blocked every tool afterwards, including stopping the workflow.
- Source: [Claude Code issue #120150](https://github.com/anthropics/claude-code/issues/120150)
