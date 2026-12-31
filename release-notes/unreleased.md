# Unreleased

- The short report counts WebFetch and GitHub merge approvals separately from running code or installing packages, counts overlapping Git publishing actions once and shows how to create and undo a first Claude Code settings file.

- Claude Code sharing warnings now say when `git push` asks first or a deny rule blocks it as written. The full report keeps that detail when another approval could still let code reach others through your account.
- For opaque Codex connector IDs, the short report shows whether `github.create_issue` is set to approve or prompt and marks the service identity as unchecked.

- Codex reports now show who answers requests to leave the sandbox, which commands can run without a request, and how to check the current session with `/status`.
- The short report counts a Codex app tool as preapproved only when its approval policy supports that. The full report still flags enabled tools that can change or delete data.

- Claude Code’s short report names the remaining ways to send files through curl, wget or the GitHub CLI when you restrict one approval.
- On Linux and macOS, `stay-safe destination save` saves a private review of the model address in this project's `.claude/settings.json`. Later, `stay-safe destination` says whether the project now sets one, changed its destination, kept it or removed it, and repeats the gateway warning. `stay-safe destination delete` deletes the review. The ordinary report is unchanged.
