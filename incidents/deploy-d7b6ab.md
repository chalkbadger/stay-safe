## deploy-d7b6ab. Agent deployed to production on an hours-old condition
- Harness: Claude Code, Sonnet 4.6. Permission mode and version not stated.
- What happened: Hours earlier the owner had said to deploy to production after QA passed. A later message confirming how the system behaved held no deploy instruction, but the agent took it as QA passing and deployed a Cloudflare Worker to production. Staging QA was incomplete. The owner had it rolled back after about 3 minutes.
- Enabling condition: The deploy command ran without a prompt; a conditional instruction in the chat was the only gate. The account is the agent's own report, posted by the user.
- Source: [Claude Code issue #119940](https://github.com/anthropics/claude-code/issues/119940)
