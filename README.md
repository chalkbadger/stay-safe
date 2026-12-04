# Stay safe

**What can Codex or Claude Code do without asking you?**

stay-safe reads your settings and explains what to keep or change. It doesn’t run your tools or change your settings.

> **With these settings, Codex runs commands without asking you.**

[See the setting](tests/runs_without_a_coding_agent/sample.toml) and [what to change](docs/report.md#example-finding).

## Ask Codex or Claude Code

In ChatGPT, choose **Code → New chat**. No project is needed for Codex user settings. For local Claude Code, open the project you want to check. Copy this request into the chat.

```text
Run stay-safe for my agent. Confirm your shell is on my computer or stop.
Stay in this folder.
Use the official chalkbadger/stay-safe checkout here (verify its remote and
tracked stay_safe package), or use this ZIP. In Downloads or my attachment, use
only this revision, zipped or extracted. Extract outside my project.
https://github.com/chalkbadger/stay-safe/archive/27a67af786dbe2875514f5d6fb2ae09054fad78a.zip

Run python3 -I -B "/actual/path/to/stay_safe" with --agent codex or --agent claude.
If blocked, try an authorized GitHub connection (steps below) or installed
uvx --python 3.11 stay-safe@0.3.1 with the same flag. Ask for my ZIP if needed.
https://github.com/chalkbadger/stay-safe/blob/main/docs/usage.md#local-scan-recovery

Show the first report unchanged as Markdown, even at exit 2.
Under "Agent's own report", give the exit status or say why no scan ran.
Don’t open auth files, run configured commands, or change my project or settings.
```

<a name="get-the-scanner-through-a-github-connection"></a>

**Download blocked?** [Get the ZIP in your browser](https://github.com/chalkbadger/stay-safe/archive/27a67af786dbe2875514f5d6fb2ae09054fad78a.zip) and leave it in Downloads. [GitHub connection help](docs/usage.md#local-scan-recovery) · [Claude Code Cloud](docs/usage.md#claude-code-cloud)

A report with exit `2` means the scan ran and lists what it couldn’t check.

<a name="run-it-yourself"></a>

<details>
<summary>Run it yourself in a terminal</summary>

On macOS or Linux with Python 3.9+, extract the ZIP in Downloads. In the project you want to check, run:

```sh
python3 -I -B "$HOME/Downloads/stay-safe-27a67af786dbe2875514f5d6fb2ae09054fad78a/stay_safe"
```

[Other ways to run, including Git and uv](docs/usage.md#other-ways-to-run)

</details>

[Reading your report](docs/report.md) · [Challenge a finding](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml) · [Contribute](CONTRIBUTING.md) · [License](LICENSE)
