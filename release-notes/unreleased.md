# Unreleased

- The first screen identifies approvals and hooks from shared Claude Code settings, names the file to edit for bypass mode and explains quiet scans with incomplete checks.
- When project instructions ask Claude Code to run a Node script without review, the full report shows who decides about that command and suggests a prompt when it would change a saved approval.

- When `hooks`, `permissions`, `permissions.allow`, `permissions.ask`, `permissions.deny`, `sandbox`, `sandbox.filesystem` or `enabledPlugins` has the wrong type in project settings, stay-safe names the field and warns that Claude Code may skip the file. This follows the [settings guide](https://code.claude.com/docs/en/settings#fix-a-broken-settings-file) and [schema](https://github.com/SchemaStore/schemastore/blob/5e3e9063eb6dc7aec2bbe2cbbf851533610af7b7/src/schemas/json/claude-code-settings.json). Live Claude Code behavior was not checked.

- The short report flags Claude Code project `SessionStart` commands that may run at startup and points to `--full` for reviewing the branch with hooks off.
- The short report skips duplicate setup steps and explains approvals and project hooks. When the checkout sets a different push address for `origin`, `--expect-repo` reports no comparison and exits 2.
- `--expect-repo OWNER/REPO` compares the checkout's configured GitHub `origin` with the repository you meant to open, reading Git's configuration files only. Every format shows whether it matches, differs or wasn't compared, on its own line apart from the startup hook warnings. A difference exits 3.
- Claude Code inspection gaps now use the source list’s labels for managed settings. An unreadable drop-in is identified by number without exposing its filename or location.

- The short report counts WebFetch and GitHub merge approvals separately from running code or installing packages, counts overlapping Git publishing actions once and shows how to create and undo a first Claude Code settings file.

- The short report points to `--other-project ../NAME` when commands can read neighboring projects without asking. Selected folders show who decides for sandboxed commands, commands outside the sandbox and the Read tool where applicable.

- Claude Code reports now distinguish GitHub repository file deletion from local deletion and package installation. Moving the GitHub rule to ask or deny keeps the configured prompt or block visible.

- When Claude Code may skip settings, the report names the file and setting to fix before rescanning. It warns when a project file could hide risks and leaves the decision open if only a rule in that file blocks an action.
- Claude Code sharing warnings now say when `git push` asks first or a deny rule blocks it as written. The full report keeps that detail when another approval could still let code reach others through your account.
- Claude Code reports now connect a broad `psql` approval to `DATABASE_URL` in the same settings context. Whether the database accepts changes remains unknown.
- When a top-level Claude Code project setting has the wrong JSON type, the opening names the file Claude Code may skip and the setting to fix. This check follows the published settings reference and pinned schema. Live Claude Code behavior was not checked.
- The short report now shows when Codex commands can read tokens passed from your terminal and suggests setting `inherit = "core"`.
- For opaque Codex connector IDs, the short report shows whether `github.create_issue` is set to approve or prompt and marks the service identity as unchecked.
- In Claude Code auto mode, the full report now says who decides before subagents start and workflows run, and where to check Claude Code spending. The short report shows the same lines when it has room.
- The first screen now warns about affected MCP servers with open warnings and names the top finding when it would otherwise give an all-clear. The full report puts the published advice beside the affected server, even after a fix is available.
- When an `Edit` rule protects `~/.claude/CLAUDE.md` in auto or bypass mode, Claude Code reports show whether the Edit tool asks you or is blocked, naming the rule at its settings file in the full report. Bash commands outside the sandbox keep their own warnings.
- The short report explains what agents can read, send or post and groups the remaining counts. It names who reviews Codex sandbox requests and where to check the session. The full report keeps ordinary read details and posting steps and says when skipped local settings can change who decides.
- Claude Code reports now point to the skill file where you can narrow or remove `allowed-tools` and explain when the approval clears.
- The short report now shows when a local Codex `notify` program can receive your messages for the turn and the final reply.
- Codex reports now show who answers requests to leave the sandbox, which commands can run without a request, and how to check the current session with `/status`.
- When an enabled MCP server in the Claude Code or Codex settings Stay Safe reads uses the documented address or package of a listed financial service, such as Stripe or Mercury, the report names the service in one line and says Stay Safe hasn't checked what it can do with your money. To check a Codex project's `.codex/config.toml`, select it with `--config`. Findings, counts and the exit status don't change.
- A Codex permission profile that only adds entries under `:workspace_roots` now keeps the workspace-write finding.
- `--records FILE` checks one project file without opening it. For each agent, reports say whether it could read the file, whether command network access could send it out, and who decides.
- With `--records`, Claude Code scans show how a selected file could leave in Gmail text or GitHub comments and replies. Blocking one tool leaves the others visible.
- A Codex permission profile with `network.enabled = true` and no network proxy now gives the network finding.
- The short report counts a Codex app tool as preapproved only when its approval policy supports that. The full report still flags enabled tools that can change or delete data.

- Claude Code’s short report names the remaining ways to send files through curl, wget or the GitHub CLI when you restrict one approval.
- When the same Codex settings file selects live search and explicitly approves the GitHub issue or comment tool, the report names the tools still approved and shows how to set each to `prompt`.
- Claude Code’s full report explains that the scan checks only certain phrases for requests to run programs without review. It labels recognized requests as program instructions.
- Claude Code findings and actions now say who decides each approval: already approved, another AI (auto mode), blocked by a deny rule, you (an ask rule), or that a hook before the tool call leaves it open, naming the hook. With `autoMode.classifyAllShell` on, the warning about messages from other sessions stays and says the classifier checks those commands. Named Codex app tools report the answer for `approve` and for prompts from the tool, app, `apps._default` or top-level reviewer.
- When a Codex permission profile still lets commands read `~/.ssh` or `~/.aws`, the first screen names which folder.
- `--other-project ../NAME` checks folders beside the project without opening them. For each agent, reports say whether commands, and for Claude Code its file tools, could read each one, and how to close the routes still open.
- When the same Codex settings select live search and explicitly approve `apps.github.tools.create_issue`, the report shows how web results could influence a post and how to request review while keeping search.
- With `--records`, Codex reports now flag when live search results could influence sending the selected file by command.
- Claude Code reports show how to give sandboxed `npm install` a writable project cache and keep the tip on a rescan that finds npm use.
- On Linux and macOS, `stay-safe destination save` saves a private review of the model address in this project's `.claude/settings.json`. Later, `stay-safe destination` says whether the project now sets one, changed its destination, kept it or removed it, and repeats the gateway warning. `stay-safe destination delete` deletes the review. The ordinary report is unchanged.
