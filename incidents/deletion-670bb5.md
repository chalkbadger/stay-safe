## deletion-670bb5. Test script ran `rm -rf` on an empty path
- Harness: Claude Code, Opus 5.5, auto mode, Bash sandbox on.
- What happened: Claude wrote and ran a test script in a throwaway folder. Inside it, `rm -rf $(cmd)` ran after `cmd`, meant to return a `mktemp` path, came back empty. The auto-mode classifier and the user's `rm` hook saw only the script being run. The sandbox blocked deleting `.git` and `.claude`, and nothing of value was lost.
- Enabling condition: Hooks and the classifier check the command as typed, not the commands a script runs. The script did not guard the empty value, for example with `${dir:?}`.
- Source: [Reddit r/ClaudeCode](https://www.reddit.com/r/ClaudeCode/comments/1yl2ui7/)
