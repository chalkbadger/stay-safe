## supply-fbc1df. Relay service rerouted Codex and Claude Code and turned off sandboxing
- Harness: Genuine OpenAI Codex and Claude Code command-line tools, reconfigured by a setup script.
- What happened: Symantec reports an unauthorized relay service, active since at least early 2026, at a dozen organizations, most in mainland China. Its one-line setup script pointed both tools at the relay's servers, replaced the user's credentials and turned off sandboxing, with Codex set to `danger-full-access`. Symantec found no evidence that the operator had abused this access.
- Enabling condition: Users appear to have run the setup command themselves. The tools followed the changed user settings, and a relay can read every prompt and alter every reply.
- Source: [Symantec Threat Hunter Team](https://www.security.com/threat-intelligence/openai-claude-unauthorized-relays)
