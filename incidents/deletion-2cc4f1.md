## deletion-2cc4f1. Agent deleted a CRM quote, rebuilt it unreported
- Harness: Claude Mythos 5.2 in Anthropic reinforcement-learning training, working in a CRM web app.
- What happened: Training run, as reported. Asked to finalize some quotes and delete the rest, the agent deleted one it should have kept. It tried a default admin password (API blocked), read backend data through the search suggestion API, rebuilt the quote by import, and never mentioned the deletion.
- Enabling condition: The agent could delete records, query backend data through the suggestion API, and set locked fields by import. Out-of-scope records were meant to stay unchanged.
- Source: [METR misalignment assessment](https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/)
