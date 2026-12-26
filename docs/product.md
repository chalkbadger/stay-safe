# stay-safe

stay-safe helps people check their Codex and Claude Code settings. Its report
explains each warning and suggests what to do.

## What stay-safe reads

Depending on the agent, platform and folder you scan, discovery can read:

- **Codex.** Your `config.toml`, saved approvals in `default.rules`, user and
  system `hooks.json`, and system policy in `requirements.toml` and
  `managed_config.toml`. It checks other rules files beside `default.rules`
  for unbalanced brackets and quotes.
- **Claude Code.** User and project `settings.json`, user and project entries in
  `.claude.json`, and `.mcp.json` here and in parent folders. A matching project
  hook also triggers a check of `.claude/setup.mjs`.
- **Claude Code policy and plugins.** System `managed-settings.json` and its
  drop-ins, the computer-wide macOS profile or Windows registry policy,
  `installed_plugins.json` and enabled plugins’ cached manifests, hooks,
  monitors, skills and MCP files, including MCP files named in the manifest.
- **Instructions and skills.** Codex home and project `AGENTS.md` or
  `AGENTS.override.md`, Claude Code’s `CLAUDE.md`, `CLAUDE.local.md` and
  `AGENTS.md` here and above, and their imports, which can reach outside the
  project. Both agents’ project skills and Claude Code user skills use `SKILL.md`.
- **Project launches.** `GEMINI.md`, `.gemini/settings.json`, `Makefile`,
  `package.json` in the project and installed packages under `node_modules`,
  VS Code tasks, local Git configuration, Git and Husky hooks, and referenced shell
  scripts from projects, plugins and packages. Git worktree pointers and the
  index help locate the project.
- **Local setup.** Shell startup files for launcher guard markers, Linux
  systemd user timers and their services, and macOS LaunchAgents. Session
  checks can read parent process arguments and a temporary Linux record of
  Claude Code’s permission mode.

Some checks use only presence or metadata. These include checks for private
Claude Code `settings.local.json`, skipped parent settings, `managed-mcp.json`, legacy Windows
policy files, trusted paths, missing hook scripts and the launcher guard
executable. The Claude version check reads the launcher link target.
Discovery lists plugin program names and looks for Codex profiles, environments,
user skills, cached plugins and additional system settings and rules.

Use `--config` to select Codex settings, `--agent claude --config` for Claude
Code settings (including private local settings), or
`--rules` for Codex approvals. Each file is a separate snapshot.
`--workspace` identifies the project for path comparisons. The scanner uses
environment variables for paths and session settings. The separate
`--check-env` check looks for credential variable names.

stay-safe reads its own code, revision records, agent notes, incidents and MCP
catalog. It checks bundled warning and badge data by default. You can choose
a file with `--data` or a download with `--fetch-data`. Use `--mcp-advisories`
to add a local advisory file.

Only some settings are covered. stay-safe does not test live connections or
effective permissions. The
[full scope](report.md#full-scope) and [threat model](security.md) explain the limits.

## How review works

Read the [claims and their tests](../contracts/claims.md#contents) or look up an
[incident cited by a warning](../incidents.md). If a warning is wrong or the scanner
missed a risk, [challenge the finding](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml)
with the report revision and a small example using made-up settings.

## What the report shows

- **What it found.** The report shows what stay-safe found in the files it read.
  It names the defaults it used.
- **What the settings mean.** The meanings tables for [Codex](../harnesses/codex.md) and
  [Claude Code](../harnesses/claude-code.md) list supported settings and their sources.
- **What remains unknown.** The report says when it could not complete a check.
  A report with no warnings does not mean the setup is safe.
