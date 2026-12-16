## credentials-91f89d. API call printed stored credentials into a transcript
- Harness: OpenCode 2.5.1 desktop, Windows, called through `opencode-cli.exe`. Permission mode not stated.
- What happened: A subagent auditing OpenCode's API ran `opencode-cli.exe api get "/api/credential"`. It was reported to return more than 30 stored credentials in plain text, including provider keys and OAuth tokens. They entered the transcript and the session database, where the reporter found them with a scan and removed the row.
- Enabling condition: The reporter says the endpoint returns secret values by default and tool output is not masked. Whether the command needed approval is not stated.
- Source: [OpenCode issue #71542](https://github.com/anomalyco/opencode/issues/71542)
