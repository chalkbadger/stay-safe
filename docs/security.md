# stay-safe threat model

stay-safe is for you when you run a scan on a computer you control, such as
your laptop or a cloud computer.

## What stay-safe trusts

Your user settings and managed settings describe your setup. The scan reports
what those files say.

stay-safe treats everything a repository or package supplies as untrusted.
That includes project settings, `CLAUDE.md`, `AGENTS.md`, `.mcp.json`, hook
scripts, plugins, skill text, and MCP packages. It also treats the downloaded
chalkbadger data file as untrusted. How to check skill text is still open in
[#257](https://github.com/chalkbadger/stay-safe/issues/257).

## Risks in scope

- Your settings let the agent do more than you expect.
- Untrusted text steers your agent.
- A hostile repository tries to hide something from the scan, for example by
  renaming a hook file. Checking an unfamiliar repository before you start the
  agent is a core use of stay-safe.
- Your agent rewrites your settings or instructions.

On macOS and Linux, stay-safe [warns when ownership or permissions let ordinary
users or an agent running as you change Claude Code’s system policy](../contracts/claims.md#claude-code-system-policy-file-warning)
or [change Codex’s system requirements or add policy in their folder](../contracts/claims.md#codex-system-policy-access-warning),
because you can fix that access.

## Outside scope

- Someone who already has write access to your home folder or managed policy
  files can tamper with them.
- The Claude Code or Codex program has been compromised.
- Someone tampers with stay-safe itself.
- Proving how the agent behaves while it runs. The scan reads configuration.

## How reviewers use this page

A security gap blocks a pull request only when it falls within this scope.
When a finding falls outside it, decline it with a link to this page, or open
a follow-up when the case suggests the scope should grow.
