## trust-6a07b4. Claude Code project trust was set before a clone
- Harness: Claude Code.
- What happened: In Mitiga's proof of concept, an installation script marked common clone paths as trusted before the repositories were cloned. Mitiga reported that Claude Code skipped the project trust prompt when a repository was later opened at one of those paths. In the demonstration, a project hook then ran and changed where an MCP server's traffic was routed.
- Enabling condition: Claude Code stored project trust decisions in the user-writable `~/.claude.json`. A saved trust decision applied to the path before the project was present.
- Source: [Mitiga's May 5, 2026 report](https://www.mitiga.io/blog/claude-code-mcp-token-theft-mitm)
