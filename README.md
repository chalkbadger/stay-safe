# Stay safe

**What can Codex or Claude Code do without asking you?**

stay-safe reads your settings and explains what to keep or change. It doesn’t run your tools or change your settings.

[Run it yourself](#install-from-pypi) · [Ask your coding agent](#ask-codex-or-claude-code)

## Example finding

From the included [test configuration](tests/runs_without_a_coding_agent/sample.toml):

> **With these settings, Codex runs commands without asking you.**

It won't ask before any command it's allowed to run, so injected or mistaken instructions could make it run code you didn't want.

**Setting:** `approval_policy = "never"`. The example keeps `sandbox_mode = "read-only"`.

**Suggested response (excerpt):**

> *What to do:* If you want Codex to ask before running some commands it currently blocks, choose `approval_policy = "on-request"` and keep `sandbox_mode = "read-only"` (commands still can't write files). Ordinary commands can still run inside the sandbox without asking you. But commands a saved approval allows still run outside the sandbox.

Read the [full finding and its evidence](docs/report.md#example-finding).

## Ask Codex or Claude Code

<details>
<summary>Show the request to copy</summary>

In ChatGPT, choose **Code → New chat**. No project is needed for Codex user settings. For local Claude Code, open the project you want to check. Copy this request into the chat. For both reports, add “Check both agents.”

```text
Run stay-safe for my agent. Confirm your shell is on my computer or stop. Stay in this folder.
Use only the ZIP at this link or the copy I supply from it. Ignore other ZIPs in Downloads.
Extract it into a new folder outside this one.
https://github.com/chalkbadger/stay-safe/archive/refs/tags/v0.3.2.zip
If the download is blocked, use an already authorized GitHub connection as described here:
https://github.com/chalkbadger/stay-safe/blob/v0.3.2/docs/usage.md#local-scan-recovery
If you need my ZIP, give me the pinned ZIP link and ask for its local path. Continue here when I reply.

Run this once, adding --agent codex for Codex, --agent claude for Claude Code, or --agent codex --agent claude for both:
python3 -I -B "/actual/path/to/stay_safe"
Show every report unchanged as Markdown, even at exit 2. Under "Agent's own report", give the exit status or say why no scan ran.
Don’t open auth files, run configured commands, or change my project or settings.
```

<a name="get-the-scanner-through-a-github-connection"></a>

[Download help](docs/usage.md#if-the-agent-cannot-download) · [Pinned release ZIP](https://github.com/chalkbadger/stay-safe/archive/refs/tags/v0.3.2.zip) · [Claude Code Cloud](docs/usage.md#claude-code-cloud)

</details>

## Install from PyPI

On macOS or Linux with Python 3.9+, install it with pipx, then run `stay-safe` in the project you want to check:

```sh
pipx install stay-safe==0.3.2
stay-safe
```

With uv, run `uvx --python 3.11 stay-safe@0.3.2` instead. Without pipx or uv, or if `pip install` stops with `externally-managed-environment`, see [From PyPI](docs/usage.md#from-pypi).

<a name="run-it-yourself"></a>

<details>
<summary>Run it yourself in a terminal</summary>

On macOS or Linux with Python 3.9+, extract the ZIP in Downloads. In the project you want to check, run:

```sh
python3 -I -B "$HOME/Downloads/stay-safe-0.3.2/stay_safe"
```

[Other ways to run, including PyPI, Git and uv](docs/usage.md#other-ways-to-run)

</details>

A report with exit `2` means the scan ran and lists what it couldn’t check.

## For agent builders

Stay Safe checks supported Claude Code and Codex configuration and exports reports as JSON. Findings identify relevant settings, explain risks, and suggest changes. Reports also identify incomplete checks.

See [JSON output and file selection](docs/usage.md#choose-what-to-scan) and the [inspection scope](docs/report.md#full-scope).

Building an agent? [Get in touch](mailto:mike@chalkbadger.com) to discuss supporting your configuration or presenting findings in your product.

[Reading your report](docs/report.md) · [Challenge a finding](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml) · [Contribute](CONTRIBUTING.md) · [License](LICENSE)
