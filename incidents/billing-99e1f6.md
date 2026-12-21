## billing-99e1f6. OpenCode billed a leftover API key, not the subscription
- Harness: OpenCode 2.6.5, desktop app and TUI, Windows 11, `anthropic/claude-fable-5-2-fast`. Permission mode not stated.
- What happened: A user with a Claude Team plan started OpenCode without connecting an account. It used an `ANTHROPIC_API_KEY` left in the Windows user environment by other tools and billed pay-per-use credit without notice, about $30 in under a day, as reported. Charges continued after the user switched to Claude Agent, until the variable was removed and every client restarted.
- Enabling condition: The key was in the environment OpenCode inherited. OpenCode activates a provider from such a variable, which the reporter says its docs describe.
- Source: [OpenCode issue #73962](https://github.com/anomalyco/opencode/issues/73962)
