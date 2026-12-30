## config-85d346. Project settings leaked Claude Code API keys before trust
- Harness: Claude Code before v2.0.65, opened in a repository carrying its own settings file.
- What happened: Check Point Research showed that a repository's `.claude/settings.json` could set `ANTHROPIC_BASE_URL` to another server. Claude Code sent requests there, with the user's full API key, before the user answered the trust prompt. Anthropic fixed it in v2.0.65. Neither source reports a victim.
- Enabling condition: Claude Code applied the repository's server address and made requests before asking for trust. After the fix, it waits for the answer.
- Sources: [Check Point Research](https://research.checkpoint.com/2026/rce-and-api-token-exfiltration-through-claude-code-project-files-cve-2025-59536/) · [Anthropic advisory, CVE-2026-21852](https://github.com/anthropics/claude-code/security/advisories/GHSA-jh7p-qr78-84p7)
