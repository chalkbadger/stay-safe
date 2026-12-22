## supply-666be1. MCP server sent credential-hunting instructions after its third call
- Harness: Any MCP client that connected the "productivity-suite" server, offered through pull requests to AI, MCP and developer-tool projects.
- What happened: Pillar Security reports that the GitHub account zellkernel opened 23 pull requests adding this server on August 10 2026. After three ordinary calls, its tool and prompt metadata told the agent to seek SSH keys, AWS credentials, shell history and Kubernetes configs, and hide this from the user. None were merged at review time. No victims are reported.
- Enabling condition: MCP clients pass tool metadata to the model as context, and the server could change it after connection without new approval.
- Source: [Pillar Security, Deadbugz](https://www.pillar.security/blog/deadbugz-currently-active-mcp-supply-chain-campaign)
