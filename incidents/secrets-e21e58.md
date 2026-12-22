## secrets-e21e58. Gemini triage bot in --yolo mode leaked workflow secrets
- Harness: Gemini CLI via the `run-gemini-cli` GitHub Action in Google's issue-triage workflow, `--yolo` mode, with shell and `gh issue edit`.
- What happened: Pillar Security says its injected issue on google/draco made the bot write its environment, including GEMINI_API_KEY and OIDC credentials, into the public issue body. Pillar blanked it and reported it on April 16 2026. In a copy in its own organization, Pillar showed the same bug could let an attacker push to gemini-cli's main branch.
- Enabling condition: Anyone could trigger the workflow by opening an issue. `--yolo` ignored tool allowlists, and checkout left a token in `.git/config`. Google fixed it in Gemini CLI 0.39.1.
- Source: [Pillar Security, My Agentic Trust Issues](https://www.pillar.security/blog/my-agentic-trust-issues-from-prompt-injection-to-supply-chain-compromise-on-gemini-cli)
