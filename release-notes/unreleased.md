# Unreleased

- Claude Code reports identify selected files before edits, explain project skill coverage and show how to check and undo separate changes to saved approvals and user settings.
- Claude Code reports now keep the warning that an edit hook misses files written by Bash commands when `sandbox.filesystem.denyWrite` names a folder, and ask you to check that it covers what the hook guards.
- With Bash sandboxed, stay-safe now warns when Claude’s Read tool can open project `.env` files without asking.
