## usage-b684f4. Agent re-ran a costly check past its own rule
- Harness: Claude Code 2.1.358, Opus, Anthropic API. Accept Edits mode.
- What happened: After fixing 12 sentences that failed a fact check, Claude re-ran its own fact-check script, which calls Claude headless, over every sentence: 1,056 in one document after 5 edits. The reporter counted about 460 calls and 15% of a weekly limit in 50 minutes. A December 18 re-run had used a full weekly limit.
- Enabling condition: The script ran without asking and had no cap. After the first re-run, Claude saved a memory rule against uncapped re-runs; the rule was only advice to the model.
- Source: [Claude Code issue #121746](https://github.com/anthropics/claude-code/issues/121746)
