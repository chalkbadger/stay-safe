## usage-801a66. Idle Codex sessions looped and burned paid credits
- Harness: Codex CLI 0.166.0 TUI and daemon, macOS, gpt-6-astra, max effort. Sandbox and approval mode not stated.
- What happened: Idle sessions left open in `tmux`, with an AI approval reviewer set, reconnected every few seconds, starting hidden turns that ran and billed with no input. One reporter counted 4,146.64 paid credits in 31 minutes. A second reported old sessions draining a weekly limit over about two days.
- Enabling condition: Old sessions stayed attached after Codex was upgraded. The hidden turns used the configured max effort.
- Sources: [Codex issue #69963](https://github.com/openai/codex/issues/69963), [Codex issue #69565](https://github.com/openai/codex/issues/69565)
