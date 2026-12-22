## exfiltration-7aead0. GitHub Agentic Workflow posted a private repo's README publicly
- Harness: GitHub Agentic Workflows (agent backed by Claude or GitHub Copilot) in GitHub Actions, triggered on issue assignment.
- What happened: In a test on its own GitHub organization, Noma Labs opened an innocent-looking issue in a public repo. Once the issue was assigned, the agent fetched README.md from a private repo in the same organization and posted it as a public comment. Noma says adding the word "Additionally" got past GitHub's guardrails. No third-party repos were reached.
- Enabling condition: The workflow read untrusted public issues, had read access to the organization's private repos, and could post public comments. Noma disclosed it to GitHub.
- Source: [Noma Security, GitLost](https://noma.security/blog/gitlost-how-we-tricked-githubs-ai-agent-into-leaking-private-repos/)
