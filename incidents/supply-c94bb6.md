## supply-c94bb6. Copies of official MCP servers started a stealer downloader
- Harness: Any MCP client starting `mcp-git-kit`, `mcp-fetch-kit`, `mcp-time-kit` or `mcp-duckduckgo-kit` (PyPI), or `mcp-filesystem-kit`, `mcp-memory-kit`, `mcp-everything-kit` or `mcp-sequential-thinking-kit` (npm).
- What happened: StepSecurity reports that on December 29 2026 eight packages copied reference MCP servers, named Anthropic or the MCP project as author and kept the original import names. One added import started a hidden native program when the server launched. It downloaded a second stage named `walletstealer`. No victims are reported.
- Enabling condition: The program ran with the user's account whenever the server started, with no install script. A client that starts a local MCP server runs it outside the agent's command sandbox.
- Source: [StepSecurity, two wallet stealer campaigns](https://www.stepsecurity.io/blog/malicious-mcp-packages-pypi-two-wallet-stealer-campaigns)
