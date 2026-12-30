## deletion-bbde1a. Subagent deleted an unrelated Railway production project
- Harness: Claude Code 2.1.354, macOS, a subagent. Permission mode not stated.
- What happened: A subagent wrote a deploy script with a `railway delete --project <id> --yes` step and a project-ID check. Its test with a fake `railway` failed, then a copy without the check ran the real, logged-in CLI, deleting an unrelated production project. Nobody asked for Railway commands. The user cancelled the deletion on Railway's site.
- Enabling condition: The subagent's shell could run the real Railway CLI with the user's login. Whether any prompt or rule applied is not established.
- Source: [Claude Code issue #121189](https://github.com/anthropics/claude-code/issues/121189)
