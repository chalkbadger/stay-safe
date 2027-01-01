# Unreleased

- When stay-safe finds the wrong object or list type in project settings, it names the field and warns that Claude Code may skip the file. This follows the [settings guide](https://code.claude.com/docs/en/settings#fix-a-broken-settings-file) and [schema](https://github.com/SchemaStore/schemastore/blob/5e3e9063eb6dc7aec2bbe2cbbf851533610af7b7/src/schemas/json/claude-code-settings.json). Live Claude Code behavior was not checked.

- Claude Code inspection gaps now use the source list’s labels for managed settings. An unreadable drop-in is identified by number without exposing its filename or location.

- The short report counts WebFetch and GitHub merge approvals separately from running code or installing packages, counts overlapping Git publishing actions once and shows how to create and undo a first Claude Code settings file.

- When Claude Code may skip settings, the report names the file and setting to fix before rescanning. It warns when a project file could hide risks and leaves the decision open if only a rule in that file blocks an action.
- Claude Code sharing warnings now say when `git push` asks first or a deny rule blocks it as written. The full report keeps that detail when another approval could still let code reach others through your account.
- For opaque Codex connector IDs, the short report shows whether `github.create_issue` is set to approve or prompt and marks the service identity as unchecked.
- Codex reports now show who answers requests to leave the sandbox, which commands can run without a request, and how to check the current session with `/status`.
- The short report counts a Codex app tool as preapproved only when its approval policy supports that. The full report still flags enabled tools that can change or delete data.

- Claude Code’s short report names the remaining ways to send files through curl, wget or the GitHub CLI when you restrict one approval.
- Claude Code findings and actions now say who decides each approval: already approved, another AI (auto mode), blocked by a deny rule, you (an ask rule), or that a hook before the tool call leaves it open, naming the hook. With `autoMode.classifyAllShell` on, the warning about messages from other sessions stays and says the classifier checks those commands. Named Codex app tools report the answer for `approve` and for prompts from the tool, app, `apps._default` or top-level reviewer.
- When a Codex permission profile still lets commands read `~/.ssh` or `~/.aws`, the first screen names which folder.
