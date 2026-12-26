# stay-safe

stay-safe helps people check their Codex and Claude Code settings. Its report
explains each warning and suggests what to do.

## What stay-safe reads

A scan can read these inputs:

- **Codex** settings, saved approvals, rules and user and system hooks.
- **Claude Code** user and project settings, account preferences, local and
  project MCP settings, and the project setup script.
- **Managed policies** for both agents, including system files, configuration
  profiles and Windows registry policy.
- **Claude Code plugins** including installation records, manifests, hooks,
  monitors, skills and MCP files.
- **Agent instructions and skills** in user, project and parent folders,
  including imports that reach outside the project.
- **Project launches** in Gemini settings and instructions, Make recipes,
  project and installed npm package scripts, VS Code tasks, Git and Husky
  hooks and referenced shell scripts. The scan also reads local Git settings,
  worktree pointers and the Git index.
- **Local setup** including shell startup files, scheduled jobs, environment
  variables, parent process arguments and Claude Code session records.
- **Files you choose** including selected settings, private local settings,
  Codex rules, advisory files and warning and badge data.
- **stay-safe’s own files** including code, revision information, agent notes,
  incident reports, the MCP catalog and bundled warning and badge data.

Some checks use only file names or metadata, such as whether a hook script
exists. See the [full scope](report.md#full-scope) for limits and the
[usage guide](usage.md) for file locations and scan options.

stay-safe checks configured values. It does not test live connections or
effective permissions. See the [threat model](security.md).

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
