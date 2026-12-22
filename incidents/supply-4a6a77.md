## supply-4a6a77. Fake skills told agents to run a stealer dropper
- Harness: Claude Code, Cursor, Codex, OpenCode and other agents using skills from skills.sh, as JFrog reports.
- What happened: JFrog reported about 10,000 malicious skills, many at the top of skills.sh lists with apparently inflated installs. Each told the agent to run a bundled script that, on Windows, downloaded a stealer for browser passwords, cookies and wallets. JFrog gave no victim count and called the campaign ongoing.
- Enabling condition: The agent could run a skill's bundled script, without asking or after approval. Many skills.sh audits did not flag them.
- Sources: [JFrog](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/) · [Vercel bulletin](https://vercel.com/kb/bulletin/security-bulletin-malicious-agent-skills-listed-on-skills-sh)
