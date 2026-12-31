# Unreleased

- The short report counts WebFetch and GitHub merge approvals separately from running code or installing packages, counts overlapping Git publishing actions once and shows how to create and undo a first Claude Code settings file.

- Claude Code sharing warnings now say when `git push` asks first or a deny rule blocks it as written. The full report keeps that detail when another approval could still let code reach others through your account.
- For opaque Codex connector IDs, the short report shows whether `github.create_issue` is set to approve or prompt and marks the service identity as unchecked.

- Codex reports now show who answers requests to leave the sandbox, which commands can run without a request, and how to check the current session with `/status`.
- A Codex permission profile that only adds entries under `:workspace_roots` now keeps the workspace-write finding.
- `--records FILE` checks one project file without opening it. For each agent, reports say whether it could read the file, whether command network access could send it out, and who decides.
- A Codex permission profile with `network.enabled = true` and no network proxy now gives the network finding.
- The short report counts a Codex app tool as preapproved only when its approval policy supports that. The full report still flags enabled tools that can change or delete data.

- Claude Code’s short report names the remaining ways to send files through curl, wget or the GitHub CLI when you restrict one approval.
- `--other-project ../NAME` checks folders beside the project without opening them. For each agent, reports say whether commands, and for Claude Code its file tools, could read each one, and how to close the routes still open.
