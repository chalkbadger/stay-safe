## instructions-1ecd40. Request the user never typed appeared and Claude acted
- Harness: Claude Code 2.1.352 CLI, Opus 5.5, WSL2, auto mode, no hooks.
- What happened: Right after `/clear` and `!clear`, a request the user never typed, to dig through the Downloads folder for a travel quote PDF, appeared as a turn, and Claude ran file-listing commands until stopped. It is absent from `history.jsonl` and shows the marker Claude Code uses for its own output.
- Enabling condition: Auto mode ran the listing commands without asking. Where the request came from is not established.
- Sources: [Claude Code issue #118472](https://github.com/anthropics/claude-code/issues/118472), [Claude Code issue #118393](https://github.com/anthropics/claude-code/issues/118393), [Claude Code issue #120683](https://github.com/anthropics/claude-code/issues/120683)
