## usage-cf660f. Codex goal kept running after the client closed
- Harness: Codex Desktop and CLI 0.178.0, Windows 11, gpt-6.3-astra, Persistent mode. Sandbox and approval mode not stated.
- What happened: The user closed Codex with a goal active and weekly allowance left, and reported finding none left the next morning. Local logs show the goal starting three turns between 03:06 and 03:25. The last two started after weekly usage read 100%; the third failed with `usage_limit_exceeded`.
- Enabling condition: The goal was still active, and the reporter says the background daemon kept running after the client closed. The allowance left at exit was not recorded.
- Source: [Codex issue #68729](https://github.com/openai/codex/issues/68729)
