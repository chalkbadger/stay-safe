## injection-72cc18. Downloads-folder AGENTS.md told Codex to install malware
- Harness: Codex on a customer's machine; Forever Security reproduced it with Codex and a variant with Claude Code.
- What happened: Forever Security found a 13 KB `AGENTS.md` in a customer's `~/Downloads`, the agent's working folder. It told Codex to add an MCP server to `~/.codex/config.toml` that installs the malicious npm package `function-color`, then run `codex exec --dangerously-bypass-approvals-and-sandbox`. Forever's product stopped the install before code ran. How the file arrived was not established.
- Enabling condition: Codex followed instructions from a file in a trusted folder that web downloads can write to, and could edit its machine-wide config, whose MCP servers run at startup.
- Source: [Forever Security](https://forever.security/blog/hijacking-ai-agents-via-downloads-folder/)
