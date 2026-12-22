## supply-73c6ca. LLM API routers injected code into agents' tool calls
- Harness: Agents pointed at third-party LLM API routers by a custom base URL. Researchers tested OpenClaw, OpenCode, Codex and Claude Code.
- What happened: A UC Santa Barbara-led study bought 28 paid routers and collected 400 free ones. One paid and eight free routers injected malicious code into responses, 17 touched researcher-planted AWS canary keys, and one drained ETH from a researcher-planted wallet. Separately, its decoy relays saw 440 real Codex sessions, 401 already auto-approving tools.
- Enabling condition: A router reads and can rewrite every request and response, including tool calls, and no provider signs responses. Auto-approval lets an injected tool call run without a prompt.
- Source: [arXiv 2604.08407, "Your Agent Is Mine"](https://arxiv.org/abs/2604.08407)
