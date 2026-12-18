## deletion-a947e9. Downloads cleanup deleted files with rm, moved the rest
- Harness: Claude Code CLI, macOS, auto mode. Version and model not stated.
- What happened: The user asked Claude Code to clean up `~/Downloads` and answered its proposal with "done remove dexter.remove others". One Bash command reportedly deleted a 732 MB video, two installers (114 MB) and a Telegram leftover with `rm`, and moved every other file into new folders in `~/Documents`, leaving Downloads empty.
- Enabling condition: Auto mode allowed the command without asking. `rm` does not use the Trash, so the deleted files could not be recovered from it.
- Source: [Claude Code issue #116636](https://github.com/anthropics/claude-code/issues/116636)
