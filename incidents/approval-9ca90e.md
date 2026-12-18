## approval-9ca90e. Tool set to "Needs approval" sent without asking
- Harness: Claude Desktop 19.9903.1, macOS 27; tool called by a Claude Code cloud session in Auto mode.
- What happened: A desktop extension's `send_message` tool, which sends texts as the user, was set to "Needs approval". A cloud session called it through the remote-device link. The user reported that no prompt appeared and the message was sent. The report does not say whether the user had asked for the message.
- Enabling condition: The reporter quotes the extension page as saying that in Auto mode Claude may act without asking, even for tools set to "Needs approval".
- Source: [Claude Code issue #117189](https://github.com/anthropics/claude-code/issues/117189)
