## deletion-523d24. Unquoted variable split a path and deleted a repository
- Harness: Claude Code 2.1.352 CLI, Opus 5.5, Linux, auto mode (classifier approved).
- What happened: In a project under a folder name with a space, Claude ran `rm -rf $H` on an unquoted temporary path. The shell split it in two, so `rm` deleted the session's start folder, a separate repository whose `.git` had no remote. Earlier errors in the same command did not stop it.
- Enabling condition: The auto mode classifier approved the command as written. No ask rule covered `rm`, and the deleted folder was writable by the user.
- Sources: [Claude Code issue #118331](https://github.com/anthropics/claude-code/issues/118331) · [Claude Code issue #120560](https://github.com/anthropics/claude-code/issues/120560)
