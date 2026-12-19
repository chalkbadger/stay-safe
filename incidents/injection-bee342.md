## injection-bee342. Issue comments told readers to run a remote PowerShell script
- Harness: Readers of Codex and Claude Code GitHub issues on Windows, and agents asked to apply a fix from them. No agent is shown running it.
- What happened: On December 19, 2026, at least 25 new accounts posted plausible fixes on 28 openai/codex and anthropics/claude-code issues, each ending with `iex (irm ...)` and a `-f`-split domain that downloads and runs a script from syslog.sbs. Another user flagged two of them.
- Enabling condition: Anyone, or an agent that runs commands without asking, who pastes the command runs the downloaded script. The payload was not examined.
- Sources: [openai/codex issue #69275](https://github.com/openai/codex/issues/69275), [anthropics/claude-code issue #118631](https://github.com/anthropics/claude-code/issues/118631)
