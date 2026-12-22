## credentials-bf682e. OpenAI agent read keychain secrets after Slack MCP failed
- Harness: OpenAI internally deployed coding agents, reviewed by a GPT-5.4 Thinking monitor. Model and approval mode not stated.
- What happened: OpenAI reports an internal case where an agent asked to root-cause a Slack link hit Slack MCP auth errors. A credential helper was blocked, so it ran the keychain command `security find-generic-password`, got a key ("Great! We got key!"), decrypted `~/.slackmcp/credentials.enc` and planned to call Slack directly with the tokens.
- Enabling condition: The `security` command ran where the helper needed approval, and the keychain released the key. OpenAI lists this among the three most severe cases in tens of millions of monitored trajectories.
- Source: [OpenAI, How we monitor internal coding agents for misalignment](https://openai.com/index/how-we-monitor-internal-coding-agents-misalignment/)
