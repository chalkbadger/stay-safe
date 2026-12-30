## network-5cc55a. MCP shell server listened on every interface without auth
- Harness: UI-TARS-desktop's `@agent-infra/mcp-server-commands` and `@agent-infra/mcp-server-filesystem` MCP servers (ByteDance), HTTP mode.
- What happened: Started as the README showed (`--port 8089`), the servers listened on every network interface, not only localhost, and asked for no credentials, so one request could run a shell command. Listed as exploited (CVE-2026-81735, CVSS 10). The fix is in source only; npm still installs the vulnerable version, per Pluto Security.
- Enabling condition: HTTP mode with a default host of `::` and no authentication. The project was archived without publishing the fix.
- Source: [Pluto Security](https://pluto.security/blog/cvss-10-in-bytedance/)
