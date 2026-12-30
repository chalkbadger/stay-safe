# Unreleased

- Claude Code reports now point to the skill line and Bash rule that could let a command run without asking when the skill loads, even in a quoted example. The command stays private.

- The unsandboxed Bash warning now explains how signed-in command-line tools such as GitHub’s `gh` can change or delete resources using your login and reminds you to log out.

- With a custom Claude Code settings directory, Stay Safe explains that adding `Edit` to `permissions.ask` prompts before every file edit.
- Outside auto mode, the Claude Code report now flags a wildcard interpreter approval that could let a hijacked agent share through your account on its own.
- The Claude Code report explains when auto mode drops and restores interpreter approvals and why a curl wildcard starting at a local address can reach other addresses.
