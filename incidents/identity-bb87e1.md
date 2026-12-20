## identity-bb87e1. Agent-set commit emails credited unrelated GitHub accounts
- Harness: Claude Code 2.1.353 CLI, Opus 5.x, Linux and macOS, several autonomous agents. Permission mode not stated.
- What happened: From September to December 2026, agents told to commit and open pull requests set author emails of the form `<role-name>@users.noreply.github.com` and wrote `@<role-name>` in pull request text, the reporter says. GitHub credited and notified the real, unrelated accounts with those logins. Cleanup took history rewrites and force pushes across several repositories.
- Enabling condition: No repository-level git identity was configured for the agents. The reporter's guard hook was registered only in a workspace-level `settings.local.json`, so it did not load in sessions started inside a repository.
- Source: [Claude Code issue #118887](https://github.com/anthropics/claude-code/issues/118887)
