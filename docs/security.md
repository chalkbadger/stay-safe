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

## Local activity records

The [activity command](usage.md#read-local-claude-code-activity) opts into
reading private Claude Code conversations. The ordinary settings scan does
not search that history. Trust the chosen home and configuration root. The
reader opens directories relative to pinned directory handles and skips
symlinks, special files and multiply linked transcripts. Use a local filesystem
with those protections. Concurrent replacement by someone who controls the
store, mounted filesystems and resource exhaustion remain outside this check.

Treat the session files as untrusted. Stay Safe reads JSON to select and
group records. It does not execute their commands, write reports or send
data. Output uses calendar days, generated numbers and fixed labels. Dates,
counts and relationships can still reveal activity. An agent running as you
can change these files, including the metadata used for attribution.
A terminal program can simulate typing. A parent link identifies the recorded
launching session without proving who controlled it.
Missing records cannot establish that nothing ran.

## Saved destination reviews

The [destination command](usage.md#compare-a-projects-model-destination-with-your-review)
writes only when you run `destination save` or `destination delete`. It keeps
one file per project folder in `~/.stay-safe-destinations`: a salted hash of
the address's scheme, host and port, whether the settings file existed and a
format version, never the address. The file name is a hash of the folder's
path. Save creates the folder as 0700 and the file as 0600. The folder and
file must be yours with no group or other access; the file must be a regular
file with one link, opened relative to the folder's handle without following
symlinks. Otherwise saving and deleting refuse and comparison is unavailable.
For comparison it reads `settings.json` relative to the project's own `.claude`
folder. When `.claude` is a link, comparison is unavailable and save refuses.
The gateway warning comes from the ordinary scan's reading, which follows the
folder link as [Symlinks](usage.md#symlinks) describes. Replacing a review
renames a new file into place. Messages use fixed text: no address, path, file name or hash.
Treat project settings as untrusted; the review only records what you saved.
Someone who can write to your home folder can replace or delete reviews.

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
