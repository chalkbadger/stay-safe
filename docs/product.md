# stay-safe

stay-safe helps people check their Codex and Claude Code settings. Its report
explains each warning and suggests what to do.

It reads Codex settings and saved approvals, and Claude Code user and project settings and the project's `CLAUDE.md` and `AGENTS.md` files. Only some settings are covered.
It does not test live connections or what Codex will actually allow. The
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
