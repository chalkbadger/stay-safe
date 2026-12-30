# Unreleased

- Claude Code reports now explain that Bash hooks miss commands inside scripts and why Bash needs a sandbox even when `permissions.blockWritesOutsideWorkingDirectories` is on.
- Claude Code reports now keep the warning that an edit hook misses files written by Bash commands when `sandbox.filesystem.denyWrite` names a folder, and ask you to check that it covers what the hook guards.
- With Bash sandboxed, stay-safe now warns when Claude’s Read tool can open project `.env` files without asking.
