# Stay safe

**What have I allowed my agent to do?**

Can Claude Code [push to my default branch without asking me](contracts/claims.md#whether-claude-code-in-auto-mode-could-push-or-open-pull-requests)? Can Codex [change its own settings](contracts/claims.md#codex-sandbox-and-approval-warnings)? Can commands [read my credentials](contracts/claims.md#see_where_commands_reach_credentials-i-see-where-commands-can-reach-my-credentials-without-the-report-showing-them)?

Stay Safe reads your agent settings, saved approvals and project instructions. It shows you where that access comes from and what to change if it’s more than you want. The scan doesn’t run your tools or change your settings.

[Explore the settings we check](contracts/claims.md#check-specific-settings) · [Install in a terminal](#install-from-pypi)

## Example finding

> **With these settings, Codex runs commands without asking you.** It won't ask before any command it's allowed to run, so injected or mistaken instructions could make it run code you didn't want.
>
> *How it has gone wrong:* Agents running commands without approval have run a delete command aimed at a home directory and wiped a drive. Another user reported an automatic driver update while getting help with GPU performance. [I2](https://github.com/chalkbadger/stay-safe/blob/v0.2.4/incidents.md#i2-home-directory-added-to-a-delete-command), [I3](https://github.com/chalkbadger/stay-safe/blob/v0.2.4/incidents.md#i3-windows-drive-wiped), [I24](https://github.com/chalkbadger/stay-safe/blob/v0.2.4/incidents.md#i24-driver-update-followed-by-boot-and-network-failures), [sandbox-faadcd](https://github.com/chalkbadger/stay-safe/blob/ba119024a4e69ed1b18e2c00fea494557312c35d/incidents/sandbox-faadcd.md) (reported, not verified).
>
> *What to do:* If you want Codex to ask before running some commands it currently blocks, choose `approval_policy = "on-request"` and keep `sandbox_mode = "read-only"` (commands still can't write files). Ordinary commands can still run inside the sandbox without asking you. But commands a saved approval allows still run outside the sandbox. On Linux or macOS, an administrator can block "never" for everyone on this computer by setting `allowed_approval_policies` in `/etc/codex/requirements.toml` to list the allowed choices.
>
> *Change it:* `approval_policy` near the top of the file, before any `[section]`, or ask Codex: "Edit `<config-1>` to set `approval_policy = "on-request"` without changing `sandbox_mode`; show only what you change."
>
> *Check:* Look for `approval_policy` and `sandbox_mode` in `<config-1>`.
>
> *Rule `commands_without_prompts` · setting `config-1:approval_policy` = `never`*

[See full report](docs/example-report.md) · [Example settings](tests/runs_without_a_coding_agent/sample.toml)

## What stay-safe checks

Each claim says what you see, and links the tests that show it.

- [Run a scan](contracts/claims.md#run-a-scan) without an agent, for one agent or both, and leave your settings unchanged.
- [Read the report](contracts/claims.md#read-the-report): each warning's cause, what to do about it, and what still needs checking.
- [Check specific settings](contracts/claims.md#check-specific-settings): credentials, what Claude Code can do without asking, the sandbox, hooks, plugins and MCP servers, and Codex settings it won't load.
- [Find places in a project that start an agent without permission prompts](contracts/claims.md#see_project_launches_with_checks_off-i-see-where-project-scripts-request-agent-launches-with-checks-off): hooks, project instructions, VS Code tasks, Git hooks, npm scripts and scheduled jobs, for Claude Code, Codex and Gemini CLI.
- [Share and verify a report](contracts/claims.md#share-and-verify-a-report) without exposing secrets, and reproduce it.
- [Follow agent releases](contracts/claims.md#for-maintainers-follow-agent-releases) that change what the report says.
- [Contribute incidents](contracts/claims.md#for-maintainers-contribute-incidents) without renumbering.

**See what you've already approved.** Each time you choose "don't ask again", your agent keeps that permission. Since these permissions are stored in private files, we add `--include-private` to see what they let your agent do in this project, and whether a password was saved with one. Command details and passwords stay out of the report.

What stay-safe doesn't do:

- It reads the files related to your agent's settings. It [never runs anything](contracts/claims.md#programs-a-run-starts).
- It doesn't watch your agent while it works, so it can't see what the agent actually does.
- It can't see or limit what you spend.

## Ask Codex or Claude Code

In ChatGPT, choose **Code → New chat**. No project is needed for Codex user settings. For local Claude Code, open the project you want to check. Copy this request into the chat. For both reports, add “Check both agents.”

```text
Run Stay Safe for my agent on the computer your shell is on, and say which computer that is.
Read and follow these instructions; if you cannot read them, stop and tell me:
https://github.com/chalkbadger/stay-safe/blob/84441bda35836f7421583f9b18169d041491cd7a/docs/local-scan-prompt.txt
```

[Read the full instructions](https://github.com/chalkbadger/stay-safe/blob/84441bda35836f7421583f9b18169d041491cd7a/docs/local-scan-prompt.txt).

<a name="get-the-scanner-through-a-github-connection"></a>

**Download blocked?** [Get the ZIP in your browser](https://github.com/chalkbadger/stay-safe/archive/refs/tags/v0.3.12.zip) and reply in the same chat with its full path. [GitHub connection help](docs/usage.md#local-scan-recovery) · [Claude Code Cloud](docs/usage.md#claude-code-cloud)

Exit `0` means the scan ran and read every setting it supports in your files. Exit `2` means the scan ran and the report lists what it couldn’t check. Exit `1` means no report was printed; read the error. See [exit status](docs/usage.md#exit-status).

## Install from PyPI

On macOS or Linux with Python 3.9+, install it with pipx, then run `stay-safe` in the project you want to check:

```sh
pipx install stay-safe==0.3.12
stay-safe --include-private
```

With uv, run `uvx --python 3.11 stay-safe@0.3.12 --include-private` instead. Without pipx or uv, or if `pip install` stops with `externally-managed-environment`, see [From PyPI](docs/usage.md#from-pypi).

<a name="run-it-yourself"></a>

## Run it yourself in a terminal

On macOS or Linux with Python 3.9+, extract the ZIP in Downloads. In the project you want to check, run:

```sh
python3 -I -B "$HOME/Downloads/stay-safe-0.3.12/stay_safe" --include-private
```

[Other ways to run, including PyPI, Git and uv](docs/usage.md#other-ways-to-run)

## Use it inside Claude Code

An opt-in plugin shows a short Stay Safe notice when you start Claude Code and asks you to confirm before Claude removes a Git worktree with Bash. You need Claude Code 2.1.295 or later. First install the scanner, as above:

```sh
pipx install stay-safe==0.3.12
```

Then install the plugin:

```sh
claude plugin marketplace add chalkbadger/stay-safe
claude plugin install stay-safe@chalkbadger
```

When a local MCP server you use has an open warning, the plugin can help you block it. Run `stay-safe-block` in a private terminal to see the exact change. It goes into your Claude Code user settings only when you type `yes`, and Claude Code won’t start that server in your next session. [How blocking works and how to undo it](plugins/stay-safe/README.md#block-a-warned-server)

Each new session tries one download of chalkbadger's public data, which carries none of your settings. [What the plugin checks and where it stops](plugins/stay-safe/README.md)

## Use it inside Codex

An opt-in plugin shows a short Stay Safe notice when you start Codex. You need Codex CLI 0.179.0 or later and the scanner, installed as above with `pipx install stay-safe==0.3.12`. Then install the plugin:

```sh
codex plugin marketplace add chalkbadger/stay-safe --ref v0.3.12
codex plugin add stay-safe@chalkbadger
```

In Codex, open `/hooks` and trust Stay Safe's `SessionStart` hook, then start a new session. To remove it, run `codex plugin remove stay-safe@chalkbadger`. [What the Codex plugin checks](plugins/stay-safe-codex/README.md)

## For agent builders

Building an agent? Let’s explore making its security settings easier for your users to understand.

See how Stay Safe checks supported Claude Code and Codex configuration and [exports reports as JSON](docs/usage.md#choose-what-to-scan).

[Get in touch](mailto:mike@chalkbadger.com) · [What Stay Safe checks](docs/report.md#full-scope)

[Reading your report](docs/report.md) · [Challenge a finding](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml) · [Contribute](CONTRIBUTING.md) · [License](LICENSE)
