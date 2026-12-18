## disk-59da24. Codex desktop wrote 52 GB into a home repository
- Harness: Codex desktop, ChatGPT for macOS 26.1209.41427, macOS 15.1. Approval and sandbox settings not stated.
- What happened: With a folder several levels below the home directory open, the app ran `git add` unasked in the home directory, which held a small Git repository. About 52 GB of temporary packs and unreachable blobs built up; free space fell to 675 MiB. The branch and index were unchanged. A second user reported 263 GiB over three days.
- Enabling condition: Automatic turn-diff capture used the Git repository above the selected folder. The report names no setting that would stop it.
- Sources: [Codex issue #67924](https://github.com/openai/codex/issues/67924) · [Windows report of checkpoint growth](https://github.com/openai/codex/issues/67949)
