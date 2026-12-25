## trust-fa911f. Startup Git checks trusted repository-local configuration
- Harness: Claude Code, Codex CLI, Cursor, goose, Hermes Agent, Qwen Code and Grok Build, as reported by Manifold Security.
- What happened: Researchers reported that affected agents' background Git checks could run a repository-supplied program before asking the user. Manifold identifies Claude Code 2.1.196 as fixing the first path. OpenAI lists Codex CLI 0.131.0 as unaffected by its related advisory.
- Enabling condition: The agent opened a directory that already contained untrusted Git metadata. Ordinary cloning does not copy that local configuration.
- Sources: [Manifold Security GitSpawn disclosure](https://www.manifold.security/blog/ai-coding-agents-git-hijack) · [OpenAI CVE-2026-19592](https://www.cve.org/CVERecord?id=CVE-2026-19592)
