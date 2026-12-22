## supply-134d0a. Cline triage bot injection led to rogue npm release
- Harness: Claude Code via `anthropics/claude-code-action@v1`, Claude Opus 4.5, in Cline's GitHub issue-triage workflow, with Bash allowed.
- What happened: Adnan Khan reported on January 1 2026 that an issue title could make the bot run commands and poison the Actions cache used by release workflows. Another actor used his proof of concept against Cline and took publish tokens. Cline says a token missed in rotation published `cline@2.3.0` on February 17, installing OpenClaw, live about eight hours.
- Enabling condition: Anyone could trigger the bot (`allowed_non_write_users: "*"`), the issue title went into the prompt, and the triage and nightly release workflows shared one cache.
- Sources: [Adnan Khan, Clinejection](https://adnanthekhan.com/posts/clinejection/) · [grith, A GitHub Issue Title Compromised 4,000 Developer Machines](https://grith.ai/blog/clinejection-when-your-ai-tool-installs-another)
