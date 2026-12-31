# Unreleased

- When an enabled MCP server in the Claude Code or Codex settings Stay Safe reads uses the documented address or package of a listed financial service, such as Stripe or Mercury, the report names the service in one line and says Stay Safe hasn't checked what it can do with your money. To check a Codex project's `.codex/config.toml`, select it with `--config`. Findings, counts and the exit status don't change.

- The short report counts WebFetch and GitHub merge approvals separately from running code or installing packages, counts overlapping Git publishing actions once and shows how to create and undo a first Claude Code settings file.

- Claude Code sharing warnings now say when `git push` asks first or a deny rule blocks it as written. The full report keeps that detail when another approval could still let code reach others through your account.
- For opaque Codex connector IDs, the short report shows whether `github.create_issue` is set to approve or prompt and marks the service identity as unchecked.

- Codex reports now show who answers requests to leave the sandbox, which commands can run without a request, and how to check the current session with `/status`.
- The short report counts a Codex app tool as preapproved only when its approval policy supports that. The full report still flags enabled tools that can change or delete data.
