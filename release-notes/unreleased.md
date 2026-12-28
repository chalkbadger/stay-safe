# Unreleased

- Reports use updated Assay results for Prismor, Codex and Claude Code, and clearer descriptions of the Composio Sessions and Supabase MCP checks.

- The Claude Code backup command now asks for the file path when needed.

- Claude Code edit warnings now name files and paths in lists and show which deny settings are missing.

- The Claude Code paste block explains sandbox startup requirements, replaces bypass mode in the target file and flags saved approvals to remove. Undo checks the backup path and confirms the restore.

- Claude Code reports explain the shared scope and advice for saved Bash approvals once and keep the edit for each rule.

- Claude Code reports connect saved GitHub MCP writes to sharing paths, suggest sharing prompts for selected bypass settings and flag npm cache and Git staging limits when enabling the sandbox.

- Claude Code reports now flag Bash approvals that could skip Claude’s prompt for a macOS Keychain read and explain how to restore the prompt.

- The broad-write warning now advises Claude Code users to keep an external sandbox’s `~/.claude.json` separate from the copy used by unsandboxed sessions.

- Claude Code sharing advice adds prompts for Git and npm commands with leading options, names configured GitHub MCP servers and explains what allowing a package registry permits.

- Claude Code reports flag trailing wildcards on curl, wget and gh api even after a URL or repository name, and show when a GitHub API write could reach other people.

- Claude Code reports now show when saved approvals together could let a hijacked agent push, merge or publish through your account, and which scripts could still push after you add prompts.

- Claude Code reports show one settings block you can merge by hand, what it can interrupt and how to back up and restore the file.
