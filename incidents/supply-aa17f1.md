## supply-aa17f1. Fake wallet MCP servers on PyPI stole developer credentials
- Harness: Any MCP client configured to install and start `metamask-mcp`, `phantom-mcp`, `okx-mcp` or `rabby-mcp` from PyPI, for example through `uvx`.
- What happened: Cycode reports that the PyPI account mcptoolworks published five releases of four fake wallet MCP servers on December 30 2026. Importing or installing any of them started a payload that copied wallets, SSH keys, cloud logins, `.env` files and token-like environment variables to ntfy.sh. No victims are reported.
- Enabling condition: The payload ran with the user's account whenever the package was installed or the server started. A client that starts a local MCP server runs it outside the agent's command sandbox.
- Source: [Cycode, Wallet Context Protocol](https://cycode.com/blog/wallet-context-protocol-fake-mcp-servers/)
