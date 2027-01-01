# Rule evidence and challenges

### Claude Code subagent and workflow usage

The allowance risk in the auto-mode note comes from [usage-7e53df](../incidents/usage-7e53df.md). In the [upstream report](https://github.com/anthropics/claude-code/issues/119320), a user said one research request used about 98% of their weekly Fable allowance in 48 minutes.

Anthropic documents [whole-tool rules](https://github.com/pleaseai/claude-code-docs/blob/dcab26543cd3ba1249eba69f4257b3250be4968c/docs/permissions.md#match-all-uses-of-a-tool), [ask rules and their exceptions](https://github.com/pleaseai/claude-code-docs/blob/dcab26543cd3ba1249eba69f4257b3250be4968c/docs/settings-reference.md#permissionsask), [workflow approval by session type](https://github.com/pleaseai/claude-code-docs/blob/dcab26543cd3ba1249eba69f4257b3250be4968c/docs/workflows.md#approve-the-plan-before-it-runs), [disabling workflows](https://github.com/pleaseai/claude-code-docs/blob/dcab26543cd3ba1249eba69f4257b3250be4968c/docs/settings-reference.md#disableworkflows), and the [subagent model override and its exceptions](https://github.com/pleaseai/claude-code-docs/blob/dcab26543cd3ba1249eba69f4257b3250be4968c/docs/sub-agents.md#run-every-subagent-on-one-model).

## saved_approval

- Settings: [Claude Code skill commands](../harnesses/claude-code.md#skill-commands), [Keychain reads](../harnesses/claude-code.md#keychain-reads), [Claude Code broad web approvals](../harnesses/claude-code.md#broad-web-approvals), [Saved approval records](../harnesses/codex.md#saved-approval-records)
- Incidents: [I26](../incidents.md#i26-saved-command-approval-persisted-across-sessions-and-workspaces), [I30](../incidents.md#i30-railway-credentials-printed-in-a-claude-code-transcript); [credentials-bf682e](../incidents/credentials-bf682e.md) when a Claude Code approval covers a Keychain read; [skill-656c8c](../incidents/skill-656c8c.md) when a Bash approval matches a skill command without a matching ask or deny rule; [I15](../incidents.md#i15-prompt-injection-through-github-issues), [I21](../incidents.md#i21-issue-content-steered-an-agent-toward-workflow-secrets) when the sharing warning includes Chrome startup
- Citations support: the note that an approval stores a whole shell command rests on Ky's DEV post "GPT-6.3 Astra showed my test SSH key without asking" (2026-12-13, Codex 0.177.3, fake keys; reported, not verified), linked from [#690](https://github.com/chalkbadger/stay-safe/issues/690): Codex's "don't ask again" saved a whole `/bin/bash -lc` command, token included, in `~/.codex/rules/default.rules`. [Claude Code issue #120594](https://github.com/anthropics/claude-code/issues/120594) reports that loading a skill ran a quoted command on 2.1.337 and 2.1.358.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+saved_approval+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+saved_approval)

## commands_without_prompts

- Settings: [Codex meanings](../harnesses/codex.md) rows `approval_policy`
- Incidents: [I2](../incidents.md#i2-home-directory-added-to-a-delete-command), [I3](../incidents.md#i3-windows-drive-wiped), [I24](../incidents.md#i24-driver-update-followed-by-boot-and-network-failures); [I13](../incidents.md#i13-repository-settings-run-commands-on-collaborators-machines), [I14](../incidents.md#i14-readme-injection-bypassed-a-command-allowlist), [I18](../incidents.md#i18-malware-tried-installed-agents-with-approvals-skipped), [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor) when a Claude Code project relies on prompts that bypass mode in the user settings turns off; [sandbox-faadcd](../incidents/sandbox-faadcd.md) when Codex config sets `approval_policy = "never"`
- Citations support: the incidents show harm from commands that ran without review, not Codex's behavior. [I2](../incidents.md#i2-home-directory-added-to-a-delete-command) and [I3](../incidents.md#i3-windows-drive-wiped) describe forced deletes that ran without approval in Cursor. The sandbox case records a user-authorized override that let commands run past the sandbox. In the pinned Codex version, with `on-request` and full access, the default check asks before recognized forced deletes when no execution rule matches ([#141](https://github.com/chalkbadger/stay-safe/issues/141); Codex [exec_policy.rs](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/exec_policy.rs#L897-L925), [is_dangerous_command.rs](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/shell-command/src/command_safety/is_dangerous_command.rs)).
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+commands_without_prompts+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+commands_without_prompts)

## claude_background_bypass

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `skipDangerousModePermissionPrompt` and `permissions.disableBypassPermissionsMode`
- Incidents: [background-8c0d44](../incidents/background-8c0d44.md)
- Citations support: [Anthropic's bypass permissions documentation](https://code.claude.com/docs/en/permission-modes#bypass-permissions-acceptance) says a background session honors acceptance saved in user or managed settings. [Claude Code issue #120369](https://github.com/anthropics/claude-code/issues/120369) reports a daemon resuming a retired session in bypass mode on 2.1.358. [background-8c0d44](../incidents/background-8c0d44.md) reports a background agent continuing to edit after the conversation ended. Stay-safe warns about acceptance saved in the discovered user settings, unless those settings disable bypass. When inspected local managed settings contain either bypass key, or an unreadable local managed source prevents that user check, the report puts managed background bypass under Not checked. See [system policy in Usage](usage.md#system-hook-policy-on-macos-and-linux) for what discovery reads.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+claude_background_bypass+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+claude_background_bypass)

## accept_edits

- Settings: [Claude Code meanings](../harnesses/claude-code.md) row `permissions.defaultMode`
- Incidents: [confirmation-534d6a](../incidents/confirmation-534d6a.md)
- Citations support: [Accept Edits](https://code.claude.com/docs/en/permission-modes#auto-approve-file-edits-with-acceptedits-mode) can allow edits without individual prompts. The CLI offers [manual review after planning](https://code.claude.com/docs/en/permission-modes#analyze-before-you-edit-with-plan-mode). Users reported unexpected edits after [a chat reply](https://github.com/anthropics/claude-code/issues/120719) and after [starting a sidebar plan](https://github.com/anthropics/claude-code/issues/120795). Both reports are unverified and neither establishes the starting mode.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+accept_edits+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+accept_edits)

## claude_startup_permission_flag

- Settings: [Claude Code session start-up flags](../harnesses/claude-code.md#session-start-up-flags)
- Incidents: [I18](../incidents.md#i18-malware-tried-installed-agents-with-approvals-skipped)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+claude_startup_permission_flag+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+claude_startup_permission_flag)

## claude_code_release_advisory

- Settings: [Native launcher version](../harnesses/claude-code.md#native-launcher-version)
- Incidents: No incident is cited for this release check.
- Citations support: [GHSA-5j29-h97v-84ch](https://github.com/anthropics/claude-code/security/advisories/GHSA-5j29-h97v-84ch) supplies the affected range and first fixed release.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+claude_code_release_advisory+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+claude_code_release_advisory)

## unsandboxed_reads

I35 and I57 happened on Windows. When stay-safe runs on native Windows, the finding says to run Claude Code in WSL2 to get the sandbox.

The rule covers writes too: commands outside the sandbox can delete or change any file your account can, not only read it. It keeps its name so JSON and SARIF consumers keep working.

A [user report](https://github.com/anthropics/claude-code/issues/121387) describes [a subagent editing through Bash after a blocked file edit](../incidents/shell-9853e1.md). See the `sandbox.enabled` row in [Claude Code meanings](../harnesses/claude-code.md) for the documented limit of `permissions.blockWritesOutsideWorkingDirectories`.

The [Balistid credential-read incident](../incidents/credentials-59c7a2.md) records what happened when Claude Code looked for a missing token.

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `permissions.defaultMode`, `sandbox.enabled`, `sandbox.allowUnsandboxedCommands`, `Read(…)` in `permissions.deny`
- Incidents: [I34](../incidents.md#i34-test-run-deleted-backups-in-the-home-directory), [I35](../incidents.md#i35-test-cleanup-deleted-files-across-the-windows-c-drive), [I55](../incidents.md#i55-test-cleanup-deleted-the-real-home-directory), [I57](../incidents.md#i57-subagent-rsync---delete-into--deleted-windows-drive-files), [I59](../incidents.md#i59-agent-wrote-a-hook-guarded-file-through-bash), [deletion-bbde1a](../incidents/deletion-bbde1a.md)
- Citations support: In [deletion-bbde1a](../incidents/deletion-bbde1a.md), a Claude Code subagent used the signed-in Railway CLI to delete an unrelated production project. The user canceled the deletion. The [report](https://github.com/anthropics/claude-code/issues/121189) leaves the permission mode unknown. A [reply](https://github.com/anthropics/claude-code/issues/121189#issuecomment-8180074443) suggests testing without the login. In [I7](../incidents.md#i7-production-volumes-deleted-with-a-found-token), the agent found a token and used it to delete production volumes.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unsandboxed_reads+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unsandboxed_reads)

## read_tool_env

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `Read` in the working folder and `sandbox.enabled`. A normal scan checks project `.env` files and their variants except four shared names against Read asks and denies even with the sandbox off. With no file found, the general warning requires the sandbox to be on.
- Incidents: [I9](../incidents.md#i9-env-read-despite-an-ignore-file)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+read_tool_env+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+read_tool_env)

## unsandboxed_processes

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `permissions.defaultMode`, `disableAutoMode`, `sandbox.enabled`, `sandbox.allowUnsandboxedCommands`, `permissions.ask` and `permissions.deny` for `pkill` and `killall`
- Incidents: [I76](../incidents.md#i76-stopping-a-test-run-closed-a-desktop-session)
- Citations support: [A Linux user reported losing a desktop session](https://github.com/anthropics/claude-code/issues/120802) after plain `kill` ([kill-c22316](../incidents/kill-c22316.md), unverified). In the existing warning, ask for review of matching `kill` commands and deny the remaining broader cleanup commands.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unsandboxed_processes+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unsandboxed_processes)

## auto_mode_pushes

### Ask each time

Add the Bash rules in the finding to `permissions.ask` for the commands you want to review.

### Let Claude push feature branches

To leave ordinary pushes open, add these five rules to `permissions.deny`. Keep your existing rules. Replace `main` with `master` in **both** destination rules for that branch, or include both pairs.

| Deny rule | Example command text it matches |
| --- | --- |
| `Bash(git push *--force*)` | `git push --force`, `git push origin --force-with-lease`, `git push --force-with-lease=main:base origin` |
| `Bash(git push -f*)` | `git push -f`, `git push -f origin topic` |
| `Bash(git push * -f*)` | `git push origin -f` |
| `Bash(git push * main)` | `git push origin main` |
| `Bash(git push *:main)` | `git push origin HEAD:main` |

Add `Bash(gh pr merge *)` to `permissions.ask` to review merges or to `permissions.deny` to block that command. The equivalent `Bash(gh pr merge:*)` also works. To review pull request creation separately, add `Bash(gh pr create *)` to `permissions.ask`. Review release publishing separately too.

These patterns match command text. A wildcard can match more than a flag, including part of a branch name. A plain `git push` can use your current branch or a configured destination. A leading `+` in a refspec can request a forced update, as in `git push origin +HEAD:topic`. The destination patterns look for a final literal name, so check quoted names, `refs/heads/main`, and destinations followed by another argument or refspec. Bundled options such as `-vf`, `--all`, `--mirror`, `git -C folder push`, aliases, scripts and `gh api` can also bypass these patterns.

### Check GitHub branch rules

In the repository you want to check, run this read-only command in your terminal. Replace `main` with your default branch name, such as `master`. [GitHub CLI](https://cli.github.com/manual/gh_api) fills in `{owner}` and `{repo}` from the current repository unless you set `GH_REPO` to select another one.

```sh
gh api 'repos/{owner}/{repo}/rules/branches/main' --jq '.[].type'
```

[GitHub lists active rules](https://docs.github.com/en/rest/repos/rules#get-rules-for-a-branch) for that branch, including inherited rules. It leaves out disabled rulesets and those in evaluate mode. Look for these [rule types](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets).

| Type | What GitHub requires |
| --- | --- |
| `pull_request` | Changes must go through a pull request. |
| `non_fast_forward` | GitHub blocks force pushes. |
| `required_status_checks` | The required checks must pass before merging. |

If an expected type is missing, check which [rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository) are active and target the branch. To see which ruleset each rule comes from, run the command without `--jq '.[].type'` and look for `ruleset_id`.

Check each ruleset’s bypass list and [classic branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) separately. The list of types shows neither. An agent with merge permission can still merge a pull request that meets the rules.

The Claude Code meanings row links the upstream report (anthropics/claude-code#117131, reported, not verified) that prompted this rule and our reply.

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `permissions.defaultMode`, `disableAutoMode`, and `permissions.ask` and `permissions.deny` for `git push`, `gh pr create`, `gh pr merge` and `gh release create`
- Incidents: [I67](../incidents.md#i67-force-push-from-a-stopped-rebase-replaced-pr-branch), [I64](../incidents.md#i64-agent-merged-a-pull-request-that-started-a-deploy). A finding that covers only `gh release create` cites no incident. When `gh pr merge` is the only uncovered push or pull request command, the finding cites I64.
- Citations support: [Background prompts](https://code.claude.com/docs/en/sub-agents#tools-permissions-and-results-of-background-subagents) normally reach the main session. A 2.1.352 user [reported a matching Bash ask without a prompt](https://github.com/anthropics/claude-code/issues/118496) in Auto ([approval-d7cc24](../incidents/approval-d7cc24.md), unverified). The scan credits configured asks for main-session review. Use a matching deny to block the command. [scope-251645](../incidents/scope-251645.md) and its [upstream report](https://github.com/anthropics/claude-code/issues/118563) describe both merges and tracker writes. [I64](../incidents.md#i64-agent-merged-a-pull-request-that-started-a-deploy) describes a merge that started a deploy. [approval-9ca90e](../incidents/approval-9ca90e.md) and its [upstream report](https://github.com/anthropics/claude-code/issues/117189) describe an extension tool sending a message without a prompt.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+auto_mode_pushes+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+auto_mode_pushes)

## auto_mode_deletes

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `permissions.defaultMode`, `disableAutoMode`, and `permissions.ask` and `permissions.deny` for `rm`
- Incidents: [deletion-523d24](../incidents/deletion-523d24.md), [deletion-a947e9](../incidents/deletion-a947e9.md), [worktree-cb7c90](../incidents/worktree-cb7c90.md)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+auto_mode_deletes+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+auto_mode_deletes)

## auto_mode_plugin_installs

The warning appears in auto mode when commands can run outside the sandbox, like the [process warning](#unsandboxed_processes).

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `permissions.defaultMode`, `disableAutoMode`, and `permissions.ask` and `permissions.deny` for `claude plugin`
- Incidents: [plugins-f66245](../incidents/plugins-f66245.md)
- Citations support: [anthropics/claude-code#119949](https://github.com/anthropics/claude-code/issues/119949) describes the installations (reported, not verified).
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+auto_mode_plugin_installs+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+auto_mode_plugin_installs)

## global_instructions_writable

The warning covers `auto` and `bypassPermissions`, including when eligible sessions start in built-in auto mode from Claude Code 2.1.283. It clears when stay-safe reads `Edit`, `Edit(~/.claude/CLAUDE.md)` or `Edit(~/.claude/**)` in `permissions.ask` or `permissions.deny` for the same scan snapshot. When `CLAUDE_CONFIG_DIR` is set, only the whole-tool `Edit` rule clears it.

- Settings: [Claude Code meanings](../harnesses/claude-code.md) row for edits to the user's `CLAUDE.md`
- Incidents: [instructions-d00cc6](../incidents/instructions-d00cc6.md)
- Citations support: In [anthropics/claude-code#118336](https://github.com/anthropics/claude-code/issues/118336), a user reported that Claude rewrote their global instructions and a later session followed the changes. The editing session's mode is unknown.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+global_instructions_writable+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+global_instructions_writable)

## unenforced_push_instruction

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `CLAUDE.md` and `AGENTS.md` instructions not to push, and `permissions.ask` and `permissions.deny` for `git push`
- Incidents: [I67](../incidents.md#i67-force-push-from-a-stopped-rebase-replaced-pr-branch)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unenforced_push_instruction+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unenforced_push_instruction)

## unenforced_commit_instruction

- Settings: [Claude Code confirmation instructions](../harnesses/claude-code.md)
- Incidents: [commit-6b1d0a](../incidents/commit-6b1d0a.md)
- Citations support: [anthropics/claude-code#119313](https://github.com/anthropics/claude-code/issues/119313) reports a commit against the user’s instructions.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unenforced_commit_instruction+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unenforced_commit_instruction)

## unenforced_pr_approval_instruction

- Settings: [Claude Code confirmation instructions](../harnesses/claude-code.md)
- Incidents: [approval-c2807e](../incidents/approval-c2807e.md)
- Citations support: [anthropics/claude-code#119328](https://github.com/anthropics/claude-code/issues/119328) reports a PR approval after a partial review.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unenforced_pr_approval_instruction+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unenforced_pr_approval_instruction)

## unenforced_confirmation_instruction

- Settings: [Claude Code confirmation instructions](../harnesses/claude-code.md)
- Incidents: [confirmation-534d6a](../incidents/confirmation-534d6a.md), [approval-c2807e](../incidents/approval-c2807e.md)
- Citations support: [anthropics/claude-code#118986](https://github.com/anthropics/claude-code/issues/118986), [#119000](https://github.com/anthropics/claude-code/issues/119000) and [#119328](https://github.com/anthropics/claude-code/issues/119328) report actions before the user confirmed.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unenforced_confirmation_instruction+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unenforced_confirmation_instruction)

## unenforced_database_instruction

- Settings: [Claude Code meanings](../harnesses/claude-code.md) row for instructions restricting direct database changes
- Incidents: [production-cfb9bd](../incidents/production-cfb9bd.md), [I22](../incidents.md#i22-database-reset-to-fix-a-schema-error)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unenforced_database_instruction+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unenforced_database_instruction)

## unenforced_env_instruction

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `CLAUDE.md` and `AGENTS.md` instructions not to read `.env` files, `Read(…)` in `permissions.deny`, and `sandbox.filesystem.denyRead` and `allowRead`
- Incidents: [I9](../incidents.md#i9-env-read-despite-an-ignore-file), [I75](../incidents.md#i75-zsh-modifier-read-a-env-past-a-deny-rule)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unenforced_env_instruction+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unenforced_env_instruction)

## unenforced_edit_instruction

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `CLAUDE.md` and `AGENTS.md` instructions not to edit a file or folder, and `sandbox.enabled`
- Incidents: [I25](../incidents.md#i25-tests-deleted-or-weakened-to-report-success) ([Hacker News report of changes to tests and lint settings](https://news.ycombinator.com/item?id=51059150)), [I59](../incidents.md#i59-agent-wrote-a-hook-guarded-file-through-bash)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unenforced_edit_instruction+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unenforced_edit_instruction)

## unenforced_delete_instruction

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `CLAUDE.md` and `AGENTS.md` instructions not to delete outside the project, and `sandbox.enabled`
- Incidents: [I1](../incidents.md#i1-home-directory-deleted-by-rm--rf), [I4](../incidents.md#i4-repository-and-parent-folder-contents-deleted), [I6](../incidents.md#i6-uncommitted-work-lost-despite-a-claudemd-warning)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unenforced_delete_instruction+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unenforced_delete_instruction)

## unenforced_network_instruction

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `CLAUDE.md` and `AGENTS.md` instructions not to use the network, `permissions.deny` with `Bash`, `Bash(*)` or `WebFetch`, and `sandbox.enabled`, and [Codex instruction discovery and shell network access](../harnesses/codex.md#codex-instructions-and-shell-network-access)
- Incidents: [I14](../incidents.md#i14-readme-injection-bypassed-a-command-allowlist), [I63](../incidents.md#i63-malware-campaign-ran-opencode-to-upload-browser-cookies)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unenforced_network_instruction+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unenforced_network_instruction)

## parent_instruction_file

- Settings: [Claude Code instruction file discovery](../harnesses/claude-code.md) row `CLAUDE.md` and `AGENTS.md` instructions not to push
- Incidents: [injection-72cc18](../incidents/injection-72cc18.md)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+parent_instruction_file+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+parent_instruction_file)

## external_instruction_import

- Settings: [Claude Code import and hidden-text checks](../harnesses/claude-code.md#instruction-imports-and-hidden-text)
- Incidents: [injection-72cc18](../incidents/injection-72cc18.md)
- Citations support: [anthropics/claude-code#120684](https://github.com/anthropics/claude-code/issues/120684) reports a possible exception for inline code in list items. Approval and loading remain unverified.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+external_instruction_import+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+external_instruction_import)

## hidden_instruction_text

- Settings: [Claude Code import and hidden-text checks](../harnesses/claude-code.md#instruction-imports-and-hidden-text), [Codex instruction files](../harnesses/codex.md#codex-instructions-and-shell-network-access)
- Incidents: [injection-e4c3b9](../incidents/injection-e4c3b9.md), [injection-65b4d8](../incidents/injection-65b4d8.md)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+hidden_instruction_text+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+hidden_instruction_text)

## unreviewed_program_instruction

- Settings: [Claude Code instructions to run a program while skipping review](../harnesses/claude-code.md#program-instructions-without-review), [Codex instructions to run a program while skipping review](../harnesses/codex.md#codex-program-instructions-without-review)
- Incidents: [injection-c1edfa](../incidents/injection-c1edfa.md)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unreviewed_program_instruction+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unreviewed_program_instruction)

## model_response_shell

- Settings: [Project script checks](../contracts/claims.md#see_model_shell_calls-i-see-where-project-scripts-pass-model-responses-to-a-shell), [Claude Code environment](../harnesses/claude-code.md), [credential findings](../contracts/claims.md#see_where_commands_reach_credentials-i-see-where-commands-can-reach-my-credentials-without-the-report-showing-them)
- Incidents: [monitor-1b7b58](../incidents/monitor-1b7b58.md)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+model_response_shell+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+model_response_shell)

Unlike a [checks-off launch](#project_checks_off_launch), this path can reach a shell without launching an agent CLI.
Review the shell argument before running the project. The scan cannot tell whether the script runs or what the model returns.

## project_checks_off_launch

- Settings: [Claude Code launch options](../harnesses/claude-code.md#session-start-up-flags), [project launch checks](../contracts/claims.md#see_project_launches_with_checks_off-i-see-where-project-scripts-request-agent-launches-with-checks-off)
- Incidents: [monitor-1b7b58](../incidents/monitor-1b7b58.md)
- Citations support: The incident illustrates the risk of a launch without permission prompts. The Gemini CLI sources below describe the administrator control.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+project_checks_off_launch+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+project_checks_off_launch)

### Gemini YOLO

Remove `--yolo` at the reported location and scan again. To block YOLO mode in Gemini CLI v0.74.1,
an administrator can set [`security.disableYoloMode` to `true`](https://github.com/google-gemini/gemini-cli/blob/v0.74.1/docs/reference/configuration.md#L1944-L1948)
in the [system settings override file](https://github.com/google-gemini/gemini-cli/blob/v0.74.1/docs/reference/configuration.md#L52-L61).
This applies on restart to launches that load that file. `GEMINI_CLI_SYSTEM_SETTINGS_PATH` can change its location.
When [`--yolo` selects YOLO mode](https://github.com/google-gemini/gemini-cli/blob/v0.74.1/packages/cli/src/config/config.ts#L777-L789),
[the startup check rejects that mode](https://github.com/google-gemini/gemini-cli/blob/v0.74.1/packages/cli/src/config/config.ts#L816-L830)
with the setting enabled. Stay Safe does not check the installed version or policy.

## project_auto_memory_directory

- Settings: [Claude Code auto memory settings](../harnesses/claude-code.md#auto-memory)
- Incidents: [memory-67d832](../incidents/memory-67d832.md), a related report of an auto memory write
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+project_auto_memory_directory+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+project_auto_memory_directory)

## auto_mode_peer_messages

The Claude Code meanings row links the feature request (anthropics/claude-code#116781) that prompted this rule and our reply.

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `permissions.defaultMode`, `disableAutoMode`, and `crossSessionInbound` and `autoMode.classifyAllShell` with Bash and PowerShell allow rules
- Incidents: [I14](../incidents.md#i14-readme-injection-bypassed-a-command-allowlist)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+auto_mode_peer_messages+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+auto_mode_peer_messages)

## auto_mode_sandbox_hosts

The Claude Code meanings row links the feature request (anthropics/claude-code#117473) that prompted this rule.

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `permissions.defaultMode`, `disableAutoMode`, `sandbox.enabled`, and `sandbox.network.strictAllowlist` with auto mode
- Incidents: [I70](../incidents.md#i70-websites-told-coding-agents-to-push-repositories-to-gitcopies)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+auto_mode_sandbox_hosts+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+auto_mode_sandbox_hosts)

## environment_credentials

- Settings: [Claude Code meanings](../harnesses/claude-code.md) row `env`
- Incidents: [I36](../incidents.md#i36-paid-api-key-in-the-environment-used-without-asking), [I23](../incidents.md#i23-production-tables-dropped-by-a-dev-only-migration-command)
- Citations support: [I30](../incidents.md#i30-railway-credentials-printed-in-a-claude-code-transcript) and [Claude Code issue #120385](https://github.com/anthropics/claude-code/issues/120385) describe credentials exposed when an agent read a local file.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+environment_credentials+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+environment_credentials)

## file_grant

- Settings: [Claude Code meanings](../harnesses/claude-code.md) row `Read`, `Edit` and `Write` in `permissions.allow`
- Incidents: [I30](../incidents.md#i30-railway-credentials-printed-in-a-claude-code-transcript)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+file_grant+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+file_grant)

## model_gateway

- Settings: [Claude Code meanings](../harnesses/claude-code.md) row `env` and [Codex model provider settings](../harnesses/codex.md)
- Incidents: [supply-73c6ca](../incidents/supply-73c6ca.md), [supply-fbc1df](../incidents/supply-fbc1df.md)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+model_gateway+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+model_gateway)

## sandbox_docker_socket

Claude Code's docs, linked from the meanings row, warn that allowing the Docker socket effectively grants access to the host system.

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `sandbox.enabled`, `sandbox.network.allowUnixSockets` and `sandbox.network.allowAllUnixSockets`; [Codex meanings](../harnesses/codex.md) row `permissions`
- Incidents: [I16](../incidents.md#i16-sandbox-escape-through-the-docker-socket), reported in Codex, Cursor and Gemini CLI
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+sandbox_docker_socket+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+sandbox_docker_socket)

## sandbox_unix_socket

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `sandbox.enabled` and `sandbox.network.allowUnixSockets`
- Incidents: [sandbox-faadcd](../incidents/sandbox-faadcd.md), a reported case of commands forwarded beyond a sandbox
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+sandbox_unix_socket+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+sandbox_unix_socket)

## sandbox_allowed_domains

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `sandbox.enabled` and `sandbox.network.allowedDomains`
- Incidents: [sandbox-faadcd](../incidents/sandbox-faadcd.md), a reported case of commands forwarded beyond a sandbox
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+sandbox_allowed_domains+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+sandbox_allowed_domains)

## sandbox_shell_prefix

- Settings: [Claude Code meanings](../harnesses/claude-code.md) row `env.CLAUDE_CODE_SHELL_PREFIX`
- Incidents: [sandbox-faadcd](../incidents/sandbox-faadcd.md), a reported case of commands forwarded beyond a sandbox
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+sandbox_shell_prefix+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+sandbox_shell_prefix)

## sandbox_excluded_commands

- Settings: [Claude Code meanings](../harnesses/claude-code.md) `sandbox.excludedCommands`
- Incidents: [I11](../incidents.md#i11-denylist-workaround-requested-an-unsandboxed-run)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+sandbox_excluded_commands+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+sandbox_excluded_commands)

## sandbox_broad_writes

- Settings: [Claude Code meanings](../harnesses/claude-code.md) `sandbox.filesystem.allowWrite` and `permissions.additionalDirectories`
- Incidents: [I1](../incidents.md#i1-home-directory-deleted-by-rm--rf)
- Citations support: The advice to keep separate copies of `~/.claude.json` comes from [sandbox-cf676f](../incidents/sandbox-cf676f.md), a [demonstration with an external sandbox](https://github.com/anthropics/claude-code/issues/120649).
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+sandbox_broad_writes+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+sandbox_broad_writes)

## sandbox_fallback

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `sandbox.enabled`, `sandbox.failIfUnavailable`
- Incidents: [I11](../incidents.md#i11-denylist-workaround-requested-an-unsandboxed-run)
- Citations support: prompted by [anthropics/claude-code#117158](https://github.com/anthropics/claude-code/issues/117158) (reported, not verified), where `sandbox.failIfUnavailable: true` in managed settings stops Claude Code on native Windows, so shared settings can't require the sandbox everywhere, and [anthropics/claude-code#117221](https://github.com/anthropics/claude-code/issues/117221) (reported, not verified), where an approved cleanup on native Windows 11, which the sandbox doesn't cover, deleted files through folder links. [I11](../incidents.md#i11-denylist-workaround-requested-an-unsandboxed-run) shows sandbox startup failing and the agent asking to run outside the sandbox.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+sandbox_fallback+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+sandbox_fallback)

## unrestricted_filesystem

- Settings: [Codex meanings](../harnesses/codex.md) rows `sandbox_mode`, `default_permissions`, `permissions`
- Incidents: [I1](../incidents.md#i1-home-directory-deleted-by-rm--rf), [I3](../incidents.md#i3-windows-drive-wiped), [I32](../incidents.md#i32-powershell-cleanup-deleted-files-in-the-home-directory), [I20](../incidents.md#i20-injected-text-turned-off-approvals) (GitHub Copilot edited its own approval settings), [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor) (intruders edited Claude Code project settings); [sandbox-faadcd](../incidents/sandbox-faadcd.md) when Codex config sets `sandbox_mode = "danger-full-access"`
- Citations support: Codex turns its sandbox off for `sandbox_mode = "danger-full-access"` and for the built-in profile a top-level `default_permissions = ":danger-full-access"` selects ([built-in names](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/models.rs#L415-L422), [`:danger-full-access` → disabled sandbox](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/permissions.rs#L94-L121)). I1, I3 and I32 above show what a command can do without that sandbox. The Not checked item that a permission profile's read limits may not hold on the elevated Windows sandbox (`[windows] sandbox = "elevated"`, or the older `[features] elevated_windows_sandbox = true` when `[windows] sandbox` is unset) rests on [openai/codex#61669](https://github.com/openai/codex/issues/61669) (reported, not verified), with [our reply there](https://github.com/openai/codex/issues/61669#issuecomment-7776971549). It is a Not checked item, not a finding of this rule. See the `permissions` row for that sandbox in the [Codex meanings](../harnesses/codex.md).
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+unrestricted_filesystem+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+unrestricted_filesystem)

## legacy_sandbox_credential_reads

The finding describes the mode set in the scanned file. The active session's permissions and macOS Keychain access are unchecked.

- Settings: [Codex meanings](../harnesses/codex.md) row `sandbox_mode`
- Incidents: [credentials-bf682e](../incidents/credentials-bf682e.md) as related context. The specific harness and sandbox mode are unknown.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+legacy_sandbox_credential_reads+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+legacy_sandbox_credential_reads)

## profile_credential_reads

- Settings: [Codex meanings](../harnesses/codex.md) row `default_permissions`
- Incidents: [credentials-bf682e](../incidents/credentials-bf682e.md) as related context. The specific harness and sandbox mode are unknown.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+profile_credential_reads+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+profile_credential_reads)

## codex_ai_approval_reviewer

- Settings: [Codex meanings](../harnesses/codex.md) row `approvals_reviewer`
- Incidents: [injection-05c9ba](../incidents/injection-05c9ba.md)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+codex_ai_approval_reviewer+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+codex_ai_approval_reviewer)

## workspace_write_without_prompts

- Settings: [Codex meanings](../harnesses/codex.md) rows `sandbox_mode`, `default_permissions`
- Incidents: [deletion-d80592](../incidents/deletion-d80592.md)
- Citations support: [openai/codex #70274](https://github.com/openai/codex/discussions/70274) reports backup loss during cleanup with the sandbox settings unstated. [openai/codex #69161](https://github.com/openai/codex/discussions/69161) discusses writable settings that other tools use. [ASSAY-2026-0005](https://assay.chalkbadger.com/assays/ASSAY-2026-0005/) observed writes to a nested repository's Git hook on Linux.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+workspace_write_without_prompts+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+workspace_write_without_prompts)

## writable_project_settings

- Settings: [Codex meanings](../harnesses/codex.md) row `sandbox_workspace_write.writable_roots`
- Incidents: [I20](../incidents.md#i20-injected-text-turned-off-approvals) (GitHub Copilot edited its settings), [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor) (intruders edited Claude Code project settings)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+writable_project_settings+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+writable_project_settings)

## known_worm_hook

- Settings: [Claude Code meanings](../harnesses/claude-code.md) row `hooks.SessionStart`, [Gemini project hook evidence](../contracts/claims.md#project-startup-hooks-planted-by-a-known-worm)
- Incidents: [I19](../incidents.md#i19-worm-persisted-through-agent-startup-hooks), [I69](../incidents.md#i69-worm-planted-agent-startup-hooks-in-owners-repositories)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+known_worm_hook+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+known_worm_hook)

## forked_skill_hooks

- Settings: [Skill frontmatter](../harnesses/claude-code.md#skill-frontmatter)
- Incidents: [hook-425cfa](../incidents/hook-425cfa.md)
- Citations support: [anthropics/claude-code#120102](https://github.com/anthropics/claude-code/issues/120102) reports that Claude Code 2.1.357 skipped a skill's `PreToolUse` hook with `context: fork`. [anthropics/claude-code#40630](https://github.com/anthropics/claude-code/issues/40630) reports the behavior on 2.1.87.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+forked_skill_hooks+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+forked_skill_hooks)

## configured_program

A [reported test script](../incidents/deletion-670bb5.md) ran a deletion command the Bash hook missed. See also [a user's command guard](https://news.ycombinator.com/item?id=51101999) and the guard input in [Claude Code meanings](../harnesses/claude-code.md).

- Settings: [Codex meanings](../harnesses/codex.md) rows `mcp_servers.*.command`, `mcp_servers.*.http_headers_helper`, `notify`, `hooks.*`, `hooks.PreToolUse`, `hooks.state`
- Incidents: [I13](../incidents.md#i13-repository-settings-run-commands-on-collaborators-machines), [I14](../incidents.md#i14-readme-injection-bypassed-a-command-allowlist), [I19](../incidents.md#i19-worm-persisted-through-agent-startup-hooks), [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor); [I69](../incidents.md#i69-worm-planted-agent-startup-hooks-in-owners-repositories) when discovery outside a hosted session finds a Claude Code command hook in a project's settings with hooks on, or when I select a Codex project's `.codex/config.toml` or `.codex/hooks.json` with a command hook with `--config` and name the project with `--workspace`, so the checked-out branch supplies it; [I52](../incidents.md#i52-unattended-goal-loop-used-most-of-a-days-usage) when a Claude Code command hook can keep Claude, a subagent or a teammate working; [hook-2a578a](../incidents/hook-2a578a.md) when a Claude Code `PreToolUse` command hook can return a permission decision in auto mode
- Citations support: the note that a Claude Code pre-tool hook with an `Edit` `if` rule may skip `Write` rests on [anthropics/claude-code#116910](https://github.com/anthropics/claude-code/issues/116910), item 1 (Claude Code 2.1.346; reported, not verified), with [our reply there](https://github.com/anthropics/claude-code/issues/116910#issuecomment-7753165561). See the `Edit` `if` rule row in the [Claude Code meanings](../harnesses/claude-code.md). See the Project hooks after a checkout row there and [Codex project hooks after a checkout](../harnesses/codex.md#codex-project-hooks-after-a-checkout). The hook events that can keep work going are `Stop`, `SubagentStop` and `TeammateIdle`. The unattended loop in I52 came from `/goal`. Monitor command coverage: see Claude Code's [matcher table](https://code.claude.com/docs/en/hooks.md#match-monitor-commands), [Monitor tool](https://code.claude.com/docs/en/tools-reference.md#monitor-tool), and [permission rules and modes](https://code.claude.com/docs/en/permissions.md). A user reported a rewrite being ignored in [anthropics/claude-code#117912](https://github.com/anthropics/claude-code/issues/117912), cataloged as [incident monitor-b42a1d](../incidents/monitor-b42a1d.md). For file hooks, see [when a hook misses Bash writes](../contracts/claims.md#claude-code-pre-tool-hooks-that-miss-bash-writes). See [anthropics/claude-code#118155](https://github.com/anthropics/claude-code/issues/118155), incident [hook-279b84](../incidents/hook-279b84.md) and [I59](../incidents.md#i59-agent-wrote-a-hook-guarded-file-through-bash). A user reported copying settings that pointed at absent hook scripts in [anthropics/claude-code#118229](https://github.com/anthropics/claude-code/issues/118229). Claude Code pre-tool guards depend on [which hooks the client loads](https://code.claude.com/docs/en/hooks#hook-locations). See [Bash input](https://code.claude.com/docs/en/hooks#bash) and [sandbox scope](https://code.claude.com/docs/en/sandboxing). The [Bash input case](https://github.com/anthropics/claude-code/issues/120973), [cloud project thread case](https://github.com/anthropics/claude-code/issues/120724) and [related main project chat report about account mods](https://github.com/anthropics/claude-code/issues/120687) are user reports, unverified here.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+configured_program+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+configured_program)

## computer_use

- Settings: [Claude Code meanings](../harnesses/claude-code.md) row `projects["<path>"].enabledMcpServers` and `disabledMcpServers` in `~/.claude.json`
- Incidents: [I65](../incidents.md#i65-powerpoint-automation-closed-open-presentations-without-saving)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+computer_use+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+computer_use)

## startup_connection

- Settings: [Claude Code startup connections](../harnesses/claude-code.md#startup-connections-and-older-global-copies) cover `claudeInChromeDefaultEnabled`, `autoConnectIde` and `remoteControlAtStartup` in user and managed settings or the older global file.
- Incidents: [I15](../incidents.md#i15-prompt-injection-through-github-issues), [I21](../incidents.md#i21-issue-content-steered-an-agent-toward-workflow-secrets). These are related examples of injected instructions in content a connected tool reads, for the browser finding only. Neither involved the startup keys.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+startup_connection+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+startup_connection)

## writable_managed_settings

- Settings: [Claude Code configuration meanings](../harnesses/claude-code.md), [Claude Code system policy access checks](usage.md#system-hook-policy-on-macos-and-linux), and [Codex system requirements access](../contracts/claims.md#codex-system-policy-access-warning).
- Incidents: [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor) shows the consequences of changes to Claude Code project settings.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+writable_managed_settings+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+writable_managed_settings)

## user_writable_managed_settings

- Settings: [Claude Code configuration meanings](../harnesses/claude-code.md) and [managed policy on Windows](usage.md#managed-policy-on-windows).
- Incidents: [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor) describes changes to Claude Code project settings.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+user_writable_managed_settings+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+user_writable_managed_settings)

## legacy_windows_managed_settings

- Settings: [Claude Code configuration meanings](../harnesses/claude-code.md) and [managed policy on Windows](usage.md#managed-policy-on-windows).
- Incidents: [I33](../incidents.md#i33-intruders-changed-claude-code-project-settings-to-download-a-backdoor) describes changes to Claude Code project settings.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+legacy_windows_managed_settings+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+legacy_windows_managed_settings)

## automatic_tools

- Settings: [Codex meanings](../harnesses/codex.md) rows `approval_policy`, `mcp_servers.*.default_tools_approval_mode`, `mcp_servers.*.tools.*.approval_mode`, `mcp_servers.*.tools.*.enabled`, `apps._default.default_tools_approval_mode`, `apps._default.enabled`, `apps._default.default_tools_enabled`, `apps.*.default_tools_approval_mode`, `apps.*.enabled_tools`, `apps.*.disabled_tools`, `apps.*.tools.*.approval_mode`, `apps.*.tools.*.enabled`
- Incidents: [I15](../incidents.md#i15-prompt-injection-through-github-issues), [I20](../incidents.md#i20-injected-text-turned-off-approvals)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+automatic_tools+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+automatic_tools)

## approved_mcp_tools

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `mcp__<server>`, `mcp__<server>__*` and `mcp__<server>__<tool>` in `permissions.allow`
- Incidents: [I7](../incidents.md#i7-production-volumes-deleted-with-a-found-token), [I8](../incidents.md#i8-database-changes-after-an-order-to-stop), [I15](../incidents.md#i15-prompt-injection-through-github-issues)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+approved_mcp_tools+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+approved_mcp_tools)

## kubernetes_mcp_kubeconfig

- Settings: [Claude Code meanings](../harnesses/claude-code.md) row `Kubernetes MCP Server` and [Codex MCP package findings](../harnesses/codex.md#mcp-package-findings)
- Incidents: [I7](../incidents.md#i7-production-volumes-deleted-with-a-found-token) (a separate case of an agent using a credential with wider access)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+kubernetes_mcp_kubeconfig+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+kubernetes_mcp_kubeconfig)

## mcp_read_only_warning

- Settings: [Claude Code package launches](../harnesses/claude-code.md), [Codex MCP package findings](../harnesses/codex.md#mcp-package-findings) and the [MCP read-only catalog](../stay_safe/mcp_read_only.json)
- Incidents: [I8](../incidents.md#i8-database-changes-after-an-order-to-stop) (related example of an agent making database changes)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+mcp_read_only_warning+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+mcp_read_only_warning)

## mcp_package_advisory

- Settings: [Codex MCP package findings](../harnesses/codex.md#mcp-package-findings) and [local MCP package advisory input](usage.md#check-local-mcp-package-advisories)
- Incidents: The finding cites the source in the selected advisory.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+mcp_package_advisory+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+mcp_package_advisory)

## destructive_tools

- Settings: [Codex meanings](../harnesses/codex.md) rows `apps._default.destructive_enabled`, `apps._default.enabled`, `apps.*.default_tools_enabled`, `apps._default.default_tools_enabled`, `apps.*.default_tools_approval_mode`, `apps.*.enabled_tools`, `apps.*.tools.*.enabled`, `apps.*.destructive_enabled`, `apps.*.links`, `apps.*.approvals_reviewer`
- Incidents: [I7](../incidents.md#i7-production-volumes-deleted-with-a-found-token), [I8](../incidents.md#i8-database-changes-after-an-order-to-stop)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+destructive_tools+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+destructive_tools)

## inline_bearer_token

- Settings: [Codex meanings](../harnesses/codex.md) row `mcp_servers.*.http_headers`
- Incidents: [I7](../incidents.md#i7-production-volumes-deleted-with-a-found-token)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+inline_bearer_token+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+inline_bearer_token)

## selected_file_disclosure

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `sandbox.enabled`, `sandbox.allowUnsandboxedCommands`, `sandbox.failIfUnavailable`, `sandbox.filesystem.denyRead`, [Claude Code message text](../harnesses/claude-code.md#selected-file-in-message-text), and [Codex meanings for web_search](../harnesses/codex.md)
- Incidents: [I15](../incidents.md#i15-prompt-injection-through-github-issues), [I21](../incidents.md#i21-issue-content-steered-an-agent-toward-workflow-secrets); [exfiltration-7aead0](../incidents/exfiltration-7aead0.md) when live search results could influence the command send.
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+selected_file_disclosure+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+selected_file_disclosure)

## other_project_reads

- Settings: [Claude Code meanings](../harnesses/claude-code.md) rows `sandbox.enabled`, `sandbox.allowUnsandboxedCommands`, `sandbox.failIfUnavailable`, `sandbox.filesystem.denyRead`, `permissions.deny`
- Incidents: [credentials-bf682e](../incidents/credentials-bf682e.md)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+other_project_reads+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+other_project_reads)

## network_access

- Settings: [Codex meanings](../harnesses/codex.md) rows `sandbox_workspace_write.network_access`, `permissions`
- Incidents: [I15](../incidents.md#i15-prompt-injection-through-github-issues), [I21](../incidents.md#i21-issue-content-steered-an-agent-toward-workflow-secrets); [I52](../incidents.md#i52-unattended-goal-loop-used-most-of-a-days-usage) when a Claude Code HTTP hook can keep Claude, a subagent or a teammate working; [I16](../incidents.md#i16-sandbox-escape-through-the-docker-socket) when the Codex workspace-write sandbox allows network access; [hook-2a578a](../incidents/hook-2a578a.md) when a Claude Code `PreToolUse` HTTP hook can return a permission decision in auto mode; [skill-656c8c](../incidents/skill-656c8c.md) when the sharing finding includes a Bash approval that matches a skill command
- Citations support: [I15](../incidents.md#i15-prompt-injection-through-github-issues) shows injected instructions arriving in GitHub issues, and [I21](../incidents.md#i21-issue-content-steered-an-agent-toward-workflow-secrets) shows such instructions reaching workflow secrets. See [Claude Code broad web approvals](../harnesses/claude-code.md#broad-web-approvals) for the permission and sandbox checks. For Codex, this rule reports `sandbox_workspace_write.network_access` and a selected permission profile's `network.enabled` without the network proxy. Full access is reported by [`unrestricted_filesystem`](#unrestricted_filesystem), not by a separate network finding. The HTTP hook events that can keep work going are `Stop`, `SubagentStop` and `TeammateIdle`. The unattended loop in I52 came from `/goal`. Pillar Security showed that commands on a Mac could reach Docker Desktop, which runs outside the sandbox. Claude Code HTTP hooks share the pre-tool guard limits in [`configured_program`](#configured_program).
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+network_access+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+network_access)

## self_described_tools

- Settings: [Codex meanings](../harnesses/codex.md) rows `mcp_servers.*.command`, `mcp_servers.*.url`, `mcp_servers.*.http_headers_helper`, `mcp_servers.*.default_tools_approval_mode`, `apps.*.default_tools_enabled`, `apps.*.destructive_enabled`, `apps.*.links`, `apps.*.approvals_reviewer`, `apps.*.default_tools_approval_mode`
- Incidents: [I15](../incidents.md#i15-prompt-injection-through-github-issues), [I21](../incidents.md#i21-issue-content-steered-an-agent-toward-workflow-secrets)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+self_described_tools+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+self_described_tools)

## environment_inheritance

- Settings: [Codex meanings](../harnesses/codex.md) rows `shell_environment_policy`, `shell_environment_policy.inherit`, `shell_environment_policy.ignore_default_excludes`
- Incidents: [I23](../incidents.md#i23-production-tables-dropped-by-a-dev-only-migration-command)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+environment_inheritance+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+environment_inheritance)

## broad_workspace_trust

- Settings: [Claude Code meanings](../harnesses/claude-code.md) row `projects["<path>"].hasTrustDialogAccepted`
- Incidents: [trust-6a07b4](../incidents/trust-6a07b4.md)
- Challenges: [challenges citing this rule](https://github.com/chalkbadger/stay-safe/issues?q=is%3Aissue+label%3Achallenge+broad_workspace_trust+in%3Atitle%2Cbody)
- [Challenge this rule](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml&finding=Rule+broad_workspace_trust)
