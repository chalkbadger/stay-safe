# Codex configuration diagnostic

2 findings, 0 things not checked.

**Fix first**

- [Finding 1](#finding-1) — This mode limits writes. To also limit reads of credential files, use a permission profile that keeps the write limits you need and adds [filesystem deny entries](https://learn.chatgpt.com/docs/permissions#deny-reads-with-exact-paths-or-globs) for your credential directories.
- [Finding 2](#finding-2) — If you want Codex to ask before running some commands it currently blocks, choose `approval_policy = "on-request"` and keep `sandbox_mode = "read-only"` (commands still can't write files). Ordinary commands can still run inside the sandbox without asking you. But commands a saved approval allows still run outside the sandbox. On Linux or macOS, an administrator can block "never" for everyone on this computer by setting `allowed_approval_policies` in `/etc/codex/requirements.toml` to list the allowed choices.

stay-safe read one file: your Codex settings (`config-1`). This report describes what that file says, without running any tests in Codex.

`config-1` has 3 top-level settings: stay-safe interpreted 3, lists 0 under Not checked and doesn't recognize 0.

stay-safe found 2 risky settings. 2 are about command approvals or file access.

Permitted commands can run without asking. Commands in the read-only sandbox can't change files.

Here are the findings for you to review, with actionable advice.

**Command approvals and file access**

1. [Your configured sandbox mode allows reads of credential files.](#finding-1)
2. [With these settings, Codex runs commands without asking you.](#finding-2)

## Findings (2)

*Before you change anything:* `<config-1>` and similar labels stand for a file you passed with `--config` or `--rules`; put its path in before you paste. Codex reads the whole file to edit it. The app, profiles and flags such as `--ask-for-approval`, `--sandbox`, `--profile` and `-c` can override any file. Codex can allow or block a tool call without asking you. This report does not test which calls Codex allows.

### Finding 1

**Your configured sandbox mode allows reads of credential files.** When Codex uses this mode, sandboxed commands can read credential files your account can read, including files in ~/.ssh and ~/.aws.

*How it has gone wrong:* In a related incident, an OpenAI coding agent tried to use credentials after a tool sign-in failed. OpenAI did not identify the sandbox mode. [credentials-bf682e](https://github.com/chalkbadger/stay-safe/blob/6c7c2cf9c6e13ceab83c6baafac9b0010b7907df/incidents/credentials-bf682e.md) (reported, not verified).

*What to do:* This mode limits writes. To also limit reads of credential files, use a permission profile that keeps the write limits you need and adds [filesystem deny entries](https://learn.chatgpt.com/docs/permissions#deny-reads-with-exact-paths-or-globs) for your credential directories.

*Change it:* if you also want to restrict credential reads, replace `sandbox_mode` with `default_permissions` near the top of the file, before any `[section]` and define the profile's write limits and read denies in `[permissions.<name>.filesystem]`, or ask Codex: "Edit `<config-1>` to replace `sandbox_mode` and any `[sandbox_workspace_write]` settings with a named permission profile that preserves my write limits and denies reads of my credential directories. Select it with `default_permissions` and keep my `approval_policy`; show only what you change."

*Check:* If you switched to a profile to restrict credential reads, review `default_permissions` and the selected profile’s filesystem entries in `<config-1>`. Check that the write limits and credential-directory denies match what you intended.

*Rule [`legacy_sandbox_credential_reads`](https://github.com/chalkbadger/stay-safe/blob/6c7c2cf9c6e13ceab83c6baafac9b0010b7907df/docs/rules.md#legacy_sandbox_credential_reads) · setting `config-1:sandbox_mode` = `read-only`*

---

### Finding 2

**With these settings, Codex runs commands without asking you.** It won't ask before any command it's allowed to run, so injected or mistaken instructions could make it run code you didn't want.

*How it has gone wrong:* Agents running commands without approval have run a delete command aimed at a home directory and wiped a drive. Another user reported an automatic driver update while getting help with GPU performance. [I2](https://github.com/chalkbadger/stay-safe/blob/6c7c2cf9c6e13ceab83c6baafac9b0010b7907df/incidents.md#i2-home-directory-added-to-a-delete-command), [I3](https://github.com/chalkbadger/stay-safe/blob/6c7c2cf9c6e13ceab83c6baafac9b0010b7907df/incidents.md#i3-windows-drive-wiped), [I24](https://github.com/chalkbadger/stay-safe/blob/6c7c2cf9c6e13ceab83c6baafac9b0010b7907df/incidents.md#i24-driver-update-followed-by-boot-and-network-failures), [sandbox-faadcd](https://github.com/chalkbadger/stay-safe/blob/6c7c2cf9c6e13ceab83c6baafac9b0010b7907df/incidents/sandbox-faadcd.md) (reported, not verified).

*What to do:* If you want Codex to ask before running some commands it currently blocks, choose `approval_policy = "on-request"` and keep `sandbox_mode = "read-only"` (commands still can't write files). Ordinary commands can still run inside the sandbox without asking you. But commands a saved approval allows still run outside the sandbox. On Linux or macOS, an administrator can block "never" for everyone on this computer by setting `allowed_approval_policies` in `/etc/codex/requirements.toml` to list the allowed choices.

*Change it:* `approval_policy` near the top of the file, before any `[section]`, or ask Codex: "Edit `<config-1>` to set `approval_policy = "on-request"` without changing `sandbox_mode`; show only what you change."

*Check:* Look for `approval_policy` and `sandbox_mode` in `<config-1>`.

*Rule [`commands_without_prompts`](https://github.com/chalkbadger/stay-safe/blob/6c7c2cf9c6e13ceab83c6baafac9b0010b7907df/docs/rules.md#commands_without_prompts) · setting `config-1:approval_policy` = `never`*

## Ruled out (1)

stay-safe checked these rules against your settings, and they didn't match. Each line covers only what the file says, not what Codex does when it runs.

- **The sandbox limits what commands can write.** `sandbox_mode` is `"read-only"`, not `"danger-full-access"`. *Checked rule `unrestricted_filesystem` · setting `config-1:sandbox_mode`*

## Not checked (0)

stay-safe checked every setting it supports in the files it read. What this report can't see, below, still applies.

## Your setup

**Config file `config-1`**: the first file you passed with `--config`. Codex reads settings from config files like this.
- Approval: `never` (doesn't ask before commands)
- Approval reviewer: not set, with `approval_policy = "never"`, Codex sends no approval requests
- ChatGPT Apps connection: an MCP connection to ChatGPT, only when Codex is signed in with ChatGPT (stay-safe doesn't check sign-in), `features.apps = false` turns it off, apps your file doesn't name have tools that change or delete data on (Codex default)
- Sandbox: `read-only` (commands can't write files)
- Environment for commands: only core variables passed on (you set this), `ignore_default_excludes` true (default)

## Sources

- [What each Codex setting means, with official evidence](https://github.com/chalkbadger/stay-safe/blob/6c7c2cf9c6e13ceab83c6baafac9b0010b7907df/harnesses/codex.md) (`harnesses/codex.md`)

## What this report can't see

- Settings you choose in the app or with command-line flags can override your config. Check how you start Codex. If you select a separate profile file with `--profile`, that file can override your main config. Run stay-safe with `--config` and the path to that file to inspect it separately.
- Whether connections work or what Codex allows at runtime. Stay-safe reads your settings from files and doesn't start Codex. Watch what Codex asks before it acts.
- Private values such as commands, addresses and tokens are left out, but names like `github` are shown as written: names can identify a project or a person, so check them before sharing.
- Managed policies are outside this scan.
- Codex Goal token budget (`goals.max_goal_token_budget`): unset in the inspected settings. Stay-safe can't see whether your account has a spend limit.

[Full scope of this report](https://github.com/chalkbadger/stay-safe/blob/6c7c2cf9c6e13ceab83c6baafac9b0010b7907df/docs/report.md#full-scope)

---

Made by stay-safe `6c7c2cf` · report format 3 · [Report a problem or suggest an idea](https://github.com/chalkbadger/stay-safe/issues/new/choose)
