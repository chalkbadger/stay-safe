## supply-57704e. TrojanPony fake skills ran a bundled Windows trojan
- Harness: Claude Code and other coding agents with look-alike skills and plugins, such as agents-council.
- What happened: AIR Security reported look-alike skills, published since July 2026, that bundled a signed updater and a malicious DLL. StepSecurity found agents-council's script started the program on every job the agent ran. On December 2, 499 of 500 known forks still carried it.
- Enabling condition: Installing or using an unvetted skill let its bundled program run on Windows. skills.sh audits passed some of them.
- Sources: [AIR Security](https://www.air.security/blog-posts/trojanpony) · [StepSecurity](https://www.stepsecurity.io/blog/trojanpony-fake-ai-agent-skill-forks-analysis)
