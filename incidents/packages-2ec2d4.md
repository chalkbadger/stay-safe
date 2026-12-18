## packages-2ec2d4. Agent add-ons named npm packages nobody owned
- Harness: AI skills, plugins and MCP configs for Claude Code, Codex and other agents.
- What happened: AIR Security found 784 npm names that add-ons tell agents to install with `npx` or `npm install` were registered by others. One security firm took 760 on December 13 and 14 as empty placeholders; anonymous accounts took 24 earlier. Nothing harmful was found in them yet.
- Enabling condition: The add-ons name packages without owning them or pinning a version, so whoever registers the name decides what an agent runs.
- Source: [AIR Security report](https://www.air.security/blog-posts/finders-keepers)
