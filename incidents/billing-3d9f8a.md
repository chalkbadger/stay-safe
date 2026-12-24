## billing-3d9f8a. Agent ran 3,162 paid Places API calls unapproved
- Harness: Claude Code on Windows, model claude-fable-5. Permission mode not stated.
- What happened: Sweeping Los Angeles for venues, Claude ran 3,162 Google Places searchNearby calls. It showed the call count beforehand but called the run free, following a local skill's stale free-tier rule. The user had a standing rule to approve any cost first. About $75 to $100 was billed, the report says.
- Enabling condition: The API key sat in a .env file the scripts read, and the agent could run them. The spend approval rule lived only in instructions.
- Source: [Claude Code issue #120139](https://github.com/anthropics/claude-code/issues/120139)
