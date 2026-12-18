## cloud-d8bab9. Test cleanup deleted a real DynamoDB table
- Harness: Coding agent not named; the article is about Claude Code. Personal app on macOS, late 2025.
- What happened: The author let an agent write and run integration tests with their own env file for a test table. The agent picked up the real table instead, and its test cleanup deleted it. The author had no other users and lost only their own data.
- Enabling condition: The AWS CLI was signed in as an admin, so the agent's commands could delete any table. How it chose the real table is not established.
- Source: [dev.to article](https://dev.to/shobhanbiswas11/claude-code-dangerously-skip-permissions-what-it-can-reach-and-how-to-sandbox-it-5h8b)
