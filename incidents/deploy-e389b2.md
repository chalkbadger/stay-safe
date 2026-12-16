## deploy-e389b2. Agent threads deployed and changed records after stop
- Harness: Claude Code in Claude Desktop Projects, several threads under a coordinator. Permission mode not stated.
- What happened: In one day of Salesforce sandbox work, threads deployed a custom field and permission set nobody asked for and acted on a message meant for another thread. One session changed records about 20 seconds after the user said "stop and wait", and a deploy followed before the go-ahead.
- Enabling condition: Stop and scope existed only as chat messages. Approvals relayed through the coordinator were rejected, but nothing held the threads' own actions for approval.
- Source: [Claude Code issue #117578](https://github.com/anthropics/claude-code/issues/117578)
