## Removed

- Removed `--sarif-repo-locations`. Use `--format sarif` to export findings with logical setting locations.
- Removed `--check-local-hooks` and the combined message that your local file turns the project's hooks off. Use `--agent claude --config .claude/settings.local.json` to inspect that file separately.
