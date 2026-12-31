# Unreleased

- Codex reports now show who answers requests to leave the sandbox, which commands can run without a request, and how to check the current session with `/status`.
- A Codex permission profile that only adds entries under `:workspace_roots` now keeps the workspace-write finding.
- `--records FILE` checks one project file without opening it. For each agent, reports say whether it could read the file, whether command network access could send it out, and who decides.
- A Codex permission profile with `network.enabled = true` and no network proxy now gives the network finding.
