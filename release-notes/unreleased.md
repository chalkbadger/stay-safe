# Unreleased

- Reports no longer interpret some rarely used settings. When `allowedHttpHookUrls` applies to an HTTP hook in the files scanned together, its finding says that the match wasn't checked. Codex reports no longer flag non-boolean `exclude_slash_tmp` or `exclude_tmpdir_env_var`, an invalid App `approvals_reviewer`, `args`, `env`, `env_vars` or `cwd` on an HTTP MCP server, an unknown `onFailure` on a background hook, or `includeWorkspaceRoots`, and no longer name the MCP server with a malformed tool list. A scan whose only gap was one of these can now exit 0.

- Reports now match your MCP servers against the chalkbadger data published December 29, which adds test results for Langfuse, Bifrost, Postgres MCP Pro and the Filesystem and GitHub MCP servers.

- When a shared Claude Code project sets `manual` over user bypass, the report now shows normal terminal permission checks after pre-tool hook failures and explains where bypass can still apply.

- Claude Code reports now back up your user settings with a plain `cp` that asks before replacing an earlier backup. For other settings files, they say which file to copy.

- Claude Code reports no longer describe the HIPAA configuration when they explain the starting mode.

- Claude Code Auto reports still suggest reviewing plain `kill` when your rules already cover `pkill` and `killall`.

- Codex reports now identify ignored project settings, flag write roots above your workspace, explain when to restart after rule edits and clarify the limits of read denies in ChatGPT Work mode.

- Claude Code reports now explain Accept Edits, flag a reported limit of Auto Bash prompts, suggest reviewing plain `kill` in the process warning and account for configured workflow and subagent model controls.

- Claude Code reports now show when project Plan or sandbox settings override user settings, point to the project Auto key to remove, and explain when a user lock protects against project bypass.

- When shared project settings select Plan, Default, Accept Edits or Don't Ask over user bypass, Claude Code reports now explain pre-tool hook failures for terminal startup here and keep the hook fixes where bypass can still apply.

- Claude Code pre-tool findings now explain which clients a hook can guard and where to block sandboxed writes when a Bash hook checks command text.

- Claude Code reports now show Remote Control settings by file and explain what the scan misses about auto-connect defaults and claude.ai connectors.

- Project instruction checks now distinguish test prerequisites from push restrictions, flag possible Claude Code imports inside list backticks and point out claims of prior approval beside launches that skip permission prompts.

- Claude Code warnings about messages from other sessions, skill commands and sharing now leave out wildcard interpreter approvals that Auto drops. The report still explains when those approvals return.

- Claude Code reports now explain shell write limits, broad Git and SSH sandbox exclusions, and the risk of running writable scripts later. They now report managed command exclusions, suggest Windows path spelling and flag unchecked Desktop protections.

- Claude Code reports now group unchecked rules under one manual review step and keep the sandbox version check separate.

- The Codex report opening now counts and names the project files Stay Safe checked for MCP declarations, even when you have no user config.

- Codex setup now lists project MCP declarations by folder through the Git root, explains when trust matters and flags unread project files.

- Claude Code reports now point to the skill line and Bash rule that could let a command run without asking when the skill loads, even in a quoted example. The command stays private.

- The unsandboxed Bash warning now explains how signed-in command-line tools such as GitHub’s `gh` can change or delete resources using your login and reminds you to log out.

- With a custom Claude Code settings directory, Stay Safe explains that adding `Edit` to `permissions.ask` prompts before every file edit.

- Run `stay-safe activity PROJECT YYYY-MM-DD YYYY-MM-DD` to list recorded Claude Code sessions and helpers locally, with their starters when known, including recorded parent sessions.

- The project launch summary now links to the correct Claude Code credentials finding when the report lists start-up flags separately.
- Outside auto mode, the Claude Code report now flags a wildcard interpreter approval that could let a hijacked agent share through your account on its own.
- The Claude Code report explains when auto mode drops and restores interpreter approvals and why a curl wildcard starting at a local address can reach other addresses.
