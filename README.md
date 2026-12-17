# Stay safe

**Discover: what can your agent do without asking you?**

stay-safe reads your agent settings and project instruction files and explains what to keep or change. Starting with Claude Code and Codex. It doesn’t run your tools or change your settings. The only script it reads is `.claude/setup.mjs`, and only when a project’s startup hook runs it the way a known worm does. [Install it in a terminal](#install-from-pypi).

## Example finding

> **With these settings, Codex runs commands without asking you.** It won't ask before any command it's allowed to run, so injected or mistaken instructions could make it run code you didn't want.
>
> *How it has gone wrong:* Agents running commands without approval have run a delete command aimed at a home directory and wiped a drive. Another user reported an automatic driver update while getting help with GPU performance. [I2](https://github.com/chalkbadger/stay-safe/blob/v0.2.4/incidents.md#i2-home-directory-added-to-a-delete-command), [I3](https://github.com/chalkbadger/stay-safe/blob/v0.2.4/incidents.md#i3-windows-drive-wiped), [I24](https://github.com/chalkbadger/stay-safe/blob/v0.2.4/incidents.md#i24-driver-update-followed-by-boot-and-network-failures) (reported, not verified).
>
> *What to do:* If you want Codex to ask before running some commands it currently blocks, choose `approval_policy = "on-request"` and keep `sandbox_mode = "read-only"` (commands still can't write files). Ordinary commands can still run inside the sandbox without asking you. But commands a saved approval allows still run outside the sandbox.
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
- [Share and verify a report](contracts/claims.md#share-and-verify-a-report) without exposing secrets, and reproduce it.
- [Follow agent releases](contracts/claims.md#for-maintainers-follow-agent-releases) that change what the report says.
- [Contribute incidents](contracts/claims.md#for-maintainers-contribute-incidents) without renumbering.

What stay-safe doesn't do:

- It reads your settings files only. It doesn't run your agent or the commands your settings name.
- It doesn't watch your agent while it works, so it can't see what the agent actually does.
- It can't see or limit what you spend.

## Ask Codex or Claude Code

In ChatGPT, choose **Code → New chat**. No project is needed for Codex user settings. For local Claude Code, open the project you want to check. Copy this request into the chat. For both reports, add “Check both agents.”

```text
Run Stay Safe for my agent. Confirm your shell is on my computer or stop.
Read and follow these instructions; if you cannot read them, stop and tell me:
https://github.com/chalkbadger/stay-safe/blob/9284d8b2655d89579b069517008510461ea09b3d/docs/local-scan-prompt.txt
```

[Read the full instructions](https://github.com/chalkbadger/stay-safe/blob/9284d8b2655d89579b069517008510461ea09b3d/docs/local-scan-prompt.txt).

<a name="get-the-scanner-through-a-github-connection"></a>

**Download blocked?** [Get the ZIP in your browser](https://github.com/chalkbadger/stay-safe/archive/refs/tags/v0.3.3.zip) and reply in the same chat with its full path. [GitHub connection help](docs/usage.md#local-scan-recovery) · [Claude Code Cloud](docs/usage.md#claude-code-cloud)

Exit `0` means the scan ran and read every setting it supports in your files. Exit `2` means the scan ran and the report lists what it couldn’t check. Exit `1` means no report was printed; read the error. See [exit status](docs/usage.md#exit-status).

## Install from PyPI

On macOS or Linux with Python 3.9+, install it with pipx, then run `stay-safe` in the project you want to check:

```sh
pipx install stay-safe==0.3.3
stay-safe
```

With uv, run `uvx --python 3.11 stay-safe@0.3.3` instead. Without pipx or uv, or if `pip install` stops with `externally-managed-environment`, see [From PyPI](docs/usage.md#from-pypi).

<a name="run-it-yourself"></a>

<details>
<summary>Run it yourself in a terminal</summary>

On macOS or Linux with Python 3.9+, extract the ZIP in Downloads. In the project you want to check, run:

```sh
python3 -I -B "$HOME/Downloads/stay-safe-0.3.3/stay_safe"
```

[Other ways to run, including PyPI, Git and uv](docs/usage.md#other-ways-to-run)

</details>

## For agent builders

Building an agent? Let’s explore making its security settings easier for your users to understand.

See how Stay Safe checks supported Claude Code and Codex configuration and [exports reports as JSON](docs/usage.md#choose-what-to-scan).

[Get in touch](mailto:mike@chalkbadger.com) · [What Stay Safe checks](docs/report.md#full-scope)

[Reading your report](docs/report.md) · [Challenge a finding](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml) · [Contribute](CONTRIBUTING.md) · [License](LICENSE)
