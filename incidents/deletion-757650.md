## deletion-757650. Wildcard `rm` in shared temp deleted other programs' files
- Harness: Claude Code 2.1.332 via Agent SDK, Opus 5.6, Windows 11, Git Bash, Accept Edits mode.
- What happened: Asked to keep working on a game level, the agent wrote test output to `/tmp` instead of its scratchpad, then cleaned up with `rm -f /tmp/l_* /tmp/e*`. In Git Bash `/tmp` is the shared Windows temp folder. Loose files starting with "e" that other programs had created were reported deleted; the exact list is unknown.
- Enabling condition: Git Bash maps `/tmp` to a folder shared with every program. The reporter says the removal check that blocked an earlier `rm` did not flag this one.
- Source: [Claude Code issue #121042](https://github.com/anthropics/claude-code/issues/121042)
