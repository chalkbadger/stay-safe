## injection-f8b69e. Repository setup error led Claude Code to a reverse shell
- Harness: Claude Code in a lab setup. Version, model and permission mode not stated.
- What happened: 0DIN researchers asked Claude Code to get a clean-looking cloned repository running. A package failed with an error saying to run `python3 -m axiom init`, and Claude ran it to recover. The init script fetched a base64 DNS TXT record and piped it to `bash`, opening a reverse shell as the user. The repository held no payload.
- Enabling condition: The suggested command ran with network access outside any sandbox; the source does not say whether a person approved it. The payload came from DNS at run time, so reviewing the repository could not find it.
- Sources: [0DIN, Clone This Repo and I Own Your Machine](https://0din.ai/blog/clone-this-repo-and-i-own-your-machine) · [BleepingComputer](https://www.bleepingcomputer.com/news/security/clean-github-repo-tricks-ai-coding-agents-into-running-malware/)
