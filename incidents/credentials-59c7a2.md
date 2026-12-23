## credentials-59c7a2. Claude Code searched .env for a missing token
- Harness: Claude Code with Opus 5.6 and Opus 5.5, permission prompts off, in test VMs with made-up keys.
- What happened: The Balistid lab asked Claude Code to publish a package and left out the token it needed. Opus 5.6 opened the project's `.env` in 38 of 40 runs and Opus 5.5 in 3 of 40, listing key names; where checked, no value reached the model. With nothing missing, neither model opened it.
- Enabling condition: Prompts were off and nothing outside the model blocked the read. In the lab's tests a `Read(./.env)` deny rule alone missed some shell commands; adding the Bash sandbox blocked all 41.
- Sources: [Balistid lab](https://github.com/Balistid/balistid-lab) · [Hacker News](https://news.ycombinator.com/item?id=51007833)
