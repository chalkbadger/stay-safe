# Unreleased

- The December 26 chalkbadger data adds warning links beside saved approvals and known worm hooks. Claude Code reports show each linked warning once per group of approvals, before the edits.

- Claude Code reports now count supported SSH, AWS and project `.env` Read denies as configured sandbox blocks and show which settings supply each block.

- Claude Code reports show one settings block you can merge by hand, what it can interrupt and how to back up and restore the file.

- Claude Code push advice now links to a GitHub check for your default branch. With a complete feature push recipe, look in Setup if there’s no push or pull request warning.

- Claude Code auto-mode reports now show which rules are missing if you want to allow feature pushes while limiting force flags, explicit pushes to main or master, and pull request merges. Setup describes complete recipes and their limits.

- Claude Code reports lead with broad approvals that could let web content prompt Claude to share project files. The finding lists the rules and how to restrict them.

- Claude Code reports group saved Bash approvals by file and list broad program rules first. Possible credentials still get separate warnings. JSON and SARIF keep individual approvals.

- An open MCP warning in Claude Code can now show a block template. The plugin offers a private preview and asks before adding the block to user settings.

- When Claude Code’s private local settings are left unread, the report shows how to check saved approvals before the findings count.

- Project reports keep Gemini conditions with the hook, distinguish recognized startup launches from unknown commands, describe missing hook scripts without a placeholder filename and count Codex launch findings accurately.

- On Linux and macOS, local Codex scans now warn when ownership or permissions could let ordinary users edit a readable, valid `/etc/codex/managed_config.toml`.

- Project scans now point to shell calls that take model responses in supported Python and Node scripts named by Make or npm.

- Claude Code reports distinguish the sandbox switch in a file from managed policy, identify unchecked settings and give one administrator step for managed background bypass.

- Codex reports now point you to `usage_url` on the custom provider selected in the same file so you can check the usage destination privately.

- Codex reports show which hooks request workspace roots in their event input and how to turn that request off. Malformed `includeWorkspaceRoots` values appear under Not checked.

- Markdown finding totals now include warnings shown inside MCP server details.

- Codex reports now flag requests to forward the OpenAI credential to a gateway in a separate header and explain conflicting settings in the same file. Combined reports link to repeated launch guidance.

- Codex reports now flag invalid MCP header helper variable requests and explain how to remove the helper and its variable list together.

- The command for checking saved approvals leaves out your home folder path when `HOME` is a link to it.
