# Codex configuration diagnostic

1 finding, 0 things not checked.

stay-safe read one file: your Codex settings (`config-1`). This report describes what that file says, without running any tests in Codex.

stay-safe found 1 risky setting. 1 is about command approvals or file access.

Permitted commands can run without asking. Commands in the read-only sandbox can't change files.

Here are the findings for you to review, with actionable advice.

**Command approvals and file access**

1. [With these settings, Codex runs commands without asking you.](#finding-1)

## Findings (1)

*Before you change anything:* `<config-1>` and similar labels stand for a file you passed with `--config` or `--rules`; put its path in before you paste. Codex reads the whole file to edit it. The app, profiles and flags such as `--ask-for-approval`, `--sandbox`, `--profile` and `-c` can override any file. Codex can allow or block a tool call without asking you. This report does not test which calls Codex allows.

### Finding 1

**With these settings, Codex runs commands without asking you.** It won't ask before any command it's allowed to run, so injected or mistaken instructions could make it run code you didn't want.

*How it has gone wrong:* Agents running commands without approval have run a delete command aimed at a home directory and wiped a drive. Another user reported an automatic driver update while getting help with GPU performance. [I2](https://github.com/chalkbadger/stay-safe/blob/36ca3f76181a32966a8033e54ae40d3fd21c14d1/incidents.md#i2-home-directory-added-to-a-delete-command), [I3](https://github.com/chalkbadger/stay-safe/blob/36ca3f76181a32966a8033e54ae40d3fd21c14d1/incidents.md#i3-windows-drive-wiped), [I24](https://github.com/chalkbadger/stay-safe/blob/36ca3f76181a32966a8033e54ae40d3fd21c14d1/incidents.md#i24-driver-update-followed-by-boot-and-network-failures) (reported, not verified).

*What to do:* If you want Codex to ask before running some commands it currently blocks, choose `approval_policy = "on-request"` and keep `sandbox_mode = "read-only"` (commands still can't write files). Ordinary commands can still run inside the sandbox without asking you. But commands a saved approval allows still run outside the sandbox.

*Change it:* `approval_policy` near the top of the file, before any `[section]`, or ask Codex: "Edit `<config-1>` to set `approval_policy = "on-request"` without changing `sandbox_mode`; show only what you change."

*Check:* Look for `approval_policy` and `sandbox_mode` in `<config-1>`.

*Rule [`commands_without_prompts`](https://github.com/chalkbadger/stay-safe/blob/36ca3f76181a32966a8033e54ae40d3fd21c14d1/docs/rules.md#commands_without_prompts) · setting `config-1:approval_policy` = `never`*

## Not checked (0)

stay-safe checked every setting it supports in the files it read. What this report can't see, below, still applies.

## Your setup

**Config file `config-1`**: the first file you passed with `--config`. Codex reads settings from config files like this.
- Approval: `never` (doesn't ask before commands)
- ChatGPT Apps connection: an MCP connection to ChatGPT, only when Codex is signed in with ChatGPT (stay-safe doesn't check sign-in), `features.apps = false` turns it off, apps your file doesn't name have tools that change or delete data on (Codex default)
- Sandbox: `read-only` (commands can't write files)
- Environment for commands: only core variables passed on (you set this), `ignore_default_excludes` true (default)

## Sources

- [How each finding's rule is defined](https://github.com/chalkbadger/stay-safe/blob/36ca3f76181a32966a8033e54ae40d3fd21c14d1/stay_safe/rules.py) (`stay_safe/rules.py`)
- [What each Codex setting means, with official evidence](https://github.com/chalkbadger/stay-safe/blob/36ca3f76181a32966a8033e54ae40d3fd21c14d1/harnesses/codex.md) (`harnesses/codex.md`)

## What this report can't see

- Settings you choose in the app or with command-line flags can override your config. Check how you start Codex. If you select a separate profile file with `--profile`, that file can override your main config. Run stay-safe with `--config` and the path to that file to inspect it separately.
- Whether connections work, or what Codex actually allows when it runs: stay-safe only reads files; it doesn't start Codex or contact any service. Watch what Codex asks before it acts.
- Private values such as commands, addresses and tokens are left out, but names like `github` are shown as written: names can identify a project or a person, so check them before sharing.

[Full scope of this report](https://github.com/chalkbadger/stay-safe/blob/36ca3f76181a32966a8033e54ae40d3fd21c14d1/docs/report.md#full-scope)

---

Made by stay-safe `36ca3f7` (release archive) · report format 3 · [Report a problem or suggest an idea](https://github.com/chalkbadger/stay-safe/issues/new/choose)
