# Unreleased

- The short report counts WebFetch and GitHub merge approvals separately from running code or installing packages, counts overlapping Git publishing actions once and shows how to create and undo a first Claude Code settings file.

- The short report keeps one heading when it lists GitHub actions and ranks posting a comment above reading a file. The full report explains how project skills are checked only when the project has one.
- The short report names GitHub file reads, issue comments and pull request merges approved through Claude Code MCP, and shows whether Codex prompts or approves opening a GitHub issue.
- Claude Code sharing warnings now flag unchecked claude.ai connections and browser logins beside the fixes. When Chrome starts by default, the warning includes how to turn it off for one session. In auto or VS Code bypass mode, Chrome startup can complete a sharing path without a push approval. The scan now reads `disableClaudeAiConnectors`.
- Claude Code reports flag logins in saved Bash approvals, count affected rules by file and warn when Git tracks the file. Revoke the login and remove the rule by hand.
- The short report flags Claude Code approvals for project scripts and splits approvals of unknown risk into exact commands and broader rules. Open arguments for `awk`, `env` and `powershell` now trigger the warning about running code.

- Claude Code scans now show actions a personal or project skill approves while in use and identify skill rules that let a hijacked agent reach other people through your account.

- Use `--include-private` to check your private Claude Code settings and approvals together with user and project settings. The report leaves out private names, addresses and command arguments.
- A linked shell startup file alone no longer makes a scan incomplete. Detailed Claude Code reports count `Read(~/**/.env)` toward home sandbox blocks and lead with sandbox host limits for broad curl approvals.
- The short report now warns first when another server could control your agent's replies and commands. The full report explains how to remove an unfamiliar project proxy and check Claude Code's current address and proxy.

- When a project startup hook matches a known worm command, the short report and Claude Code startup notice list it first among the numbered actions. The short report now splits the shell backup command across two lines even without a worm warning. Paste both lines together.

- The bundled chalkbadger data now includes the published test of Deadstop as a Claude Code hook.

- On Linux and macOS, `stay-safe fix` lets you review Claude Code shell prompts by risk, backs up your user settings and rescans. Use `stay-safe fix --undo` to remove identifiable additions.
- Stay Safe now warns when a root package script or Makefile recipe sets a model address directly on a Claude Code or Codex launch. The warning names the variable and location without showing the address or arguments.

- The model gateway warning now covers Codex’s OpenAI address override and Claude Code shared project proxies paired with extra certificate authorities or disabled certificate checks.
- Scans now start with a short report and, when available, one manual Claude Code settings edit. Both plugins show short findings at startup. Use `--full` in a terminal for the detailed report.
- Local MCP package advisories can now give you a mitigation when no fixed release has shipped.
- Claude Code scans now check `.env.local` and other `.env.*` files for Read access, skipping `.env.example`, `.env.sample`, `.env.template` and `.env.dist`. The warning counts uncommon names without showing them.
- Claude Code reports now explain that Bash hooks miss commands inside scripts and why Bash needs a sandbox even when `permissions.blockWritesOutsideWorkingDirectories` is on.
- Claude Code reports now lead with who a hijacked agent could hurt, flag unclear sharing approvals and put the relevant approval edits first.
- Claude Code reports identify selected files before edits, explain project skill coverage and show how to check and undo separate changes to saved approvals and user settings.
- Claude Code scans now check whether Read rules cover the project’s `.env` files even with the Bash sandbox off. The scan checks names without opening the files.
- When Claude Code can install arbitrary npm packages without asking, the report now shows how to set and check a seven-day wait in npm 11.10.0 or newer.
- Claude Code reports now keep the warning that an edit hook misses files written by Bash commands when `sandbox.filesystem.denyWrite` names a folder, and ask you to check that it covers what the hook guards.
- With Bash sandboxed, stay-safe now warns when Claude’s Read tool can open project `.env` files without asking.
