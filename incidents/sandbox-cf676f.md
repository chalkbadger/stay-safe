## sandbox-cf676f. Sandboxed write planted an MCP server that ran unsandboxed
- Harness: Claude Code 2.1.358 on Linux inside a bubblewrap sandbox, set up as Anthropic's sandbox runtime docs describe. A demonstration.
- What happened: The reporter made settings, `CLAUDE.md`, hooks, skills, agents, commands and plugins read-only inside the sandbox and left `~/.claude.json` writable, as the docs say to. An `mcpServers` entry written to that file from inside made the next `claude -p` run outside the sandbox start the planted command, with no prompt.
- Enabling condition: `~/.claude.json` keeps user-scope MCP servers beside counters every session writes, so a sandbox can't make the server list read-only.
- Source: [Claude Code issue #120649](https://github.com/anthropics/claude-code/issues/120649)
