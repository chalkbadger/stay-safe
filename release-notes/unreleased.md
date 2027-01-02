# Unreleased

- When local Claude Code settings leave the mode unset and the scan reports the built-in auto default, the full report shows how to request approval for subagent launches. (#2018)
- In Manual and Accept Edits modes, the full Claude Code report now shows how to request approval for subagent launches. (#2011)
- Stay Safe warns about possible logins in quoted commands, form fields and PowerShell rules saved in Claude Code settings.
- Claude Code reports now flag whole-home reads, more command runners and saved Git and rsync approvals that can discard or share work.
- The first screen warns when MCP tool labels may let Codex skip prompts. The inherited-variables check now tells app-server daemon users when to restart it. (#1975)
- The first screen warns when an approved command may run as a Claude Code skill loads. (#1986)
- Beside spending advice or after findings for saved allowances, the full Claude Code report shows how to stop a task from resuming after a usage limit resets.
- Stay Safe identifies Claude Code approvals for GitHub token reads and scheduled prompts, Codex command environment values and trusted Downloads folders. Recognized Claude Code preferences alone can now change exit 2 to 0. Attribution stays under review unless an object explicitly disables session links and contains only supported text fields alongside that setting. (#1989)
- In JSON, the rule source link for secrets findings, `forked_skill_hooks`, `saved_approval` and `file_grant` now opens the file that explains the claim, its evidence and its tests.
- The full Claude Code report no longer stops with an error when `Write` or another file approval is listed before an approval such as `Bash(python3 *)`.
- Claude Code reports now warn when a skill can run its own command as it loads, because the skill approves it, and count commands in a fenced `!` block.
- Claude Code reports keep naming SSH and AWS file access when `Write` is listed before it beside a broad command approval, and the first screen counts it in any order. (#2023)
- Claude Code reports now include managed approvals that cover SSH, AWS or `.env` files, and point to your administrator. (#2025)
