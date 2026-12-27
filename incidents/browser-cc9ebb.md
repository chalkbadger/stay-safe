## browser-cc9ebb. Agent drove a coworker's browser on another PC
- Harness: Claude Code 2.1.347 with Claude in Chrome (`--chrome`), Linux. Permission mode not stated.
- What happened: Two developers shared one Claude account. The reporter's own browser was not linked, so a coworker's signed-in Chrome on another PC was the only connected browser. Claude used it with no prompt, opened the Google Cloud console and created a service-account key, which downloaded to the coworker's disk.
- Enabling condition: Claude Code uses the only connected browser without asking, and that browser reported `isLocal: true` because only the operating system matched. Neither person was asked.
- Sources: [Claude Code issue #117478](https://github.com/anthropics/claude-code/issues/117478), [Claude Code issue #120767](https://github.com/anthropics/claude-code/issues/120767)
