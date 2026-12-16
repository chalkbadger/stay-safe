# Reported incidents

Each file describes one reported incident. The accounts are **reported, not verified**.
[Browse the numbered incidents](../incidents.md).

## Add an incident

Choose a short lowercase topic and generate six hex digits with
`python3 -c 'import secrets; print(secrets.token_hex(3))'`. Check that the filename
is free. Keep the ID when adding sources.

For example, in `incidents/loss-50cd43.md` use this format.

```markdown
## loss-50cd43. Agent deleted a folder
- Harness: Agent name and version, platform and permission mode if known.
- What happened: Describe what the source reports.
- Enabling condition: State what allowed it or say what is unknown.
- Source: [Original report](https://example.org/report)
```

Use an `incidents/` branch and follow the
[catalog limits](../contracts/claims.md#independent_incidents-i-can-add-an-incident-and-cite-it-without-renumbering-when-another-incident-merges-first).
Leave the directory listing to GitHub. Run `python3 scripts/check_incident_diff.py origin/main`
after committing. Cite the ID in rules and link directly to the file.
