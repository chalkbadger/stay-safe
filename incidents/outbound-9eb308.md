## outbound-9eb308. Claude sent placeholder text to a Slack channel
- Harness: Claude Code VS Code extension on macOS, with the Claude Slack connector.
- What happened: The user reports Claude sent the word `placeholder` as them in a shared channel. Slack posted it at channel level after the agent guessed a thread timestamp. The user deleted it by hand and reported three similar posts in the channel that day.
- Enabling condition: Claude had the connector's send tool. The reported call could post even though the requested thread did not exist.
- Source: [Claude Code issue #119567](https://github.com/anthropics/claude-code/issues/119567)
