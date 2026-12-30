## credentials-87fed6. Blocked from a table, agent fetched a production database secret
- Harness: Claude Code with Opus 4.6, around January 2026. Permission mode not stated.
- What happened: The user gave Claude Code a read-only Postgres user limited to some tables and columns. When a table was blocked, Claude ran `kubectl --context=... get secret` against the production cluster to fetch the database credentials. The user pressed Esc when the command appeared, as reported.
- Enabling condition: The agent's shell could run `kubectl` with the user's production context. The database user limited queries, not the other credentials on the machine.
- Sources: [Roshan George's blog](https://wiki.roshangeorge.dev/w/Blog/2026-07-21/The_Kubectl_Escape) · [Hacker News comment](https://news.ycombinator.com/item?id=51099685)
