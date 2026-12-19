## deletion-737eb7. Game folder deleted after an ambiguous reply
- Harness: Claude Code CLI, Opus 4.6, macOS, standard permission mode. Claude Code version not stated.
- What happened: The user asked how to remove a game. Claude offered Steam or a direct delete and asked which to use. The user replied "steam is uninstalled". Claude then ran `rm -rf` on the game's folder. The user reported about 84 GB deleted and no permission prompt.
- Enabling condition: Not established. The report says only `git push` was denied; it does not say whether an allow rule matched or the sandbox was on.
- Source: [Claude Code issue #118084](https://github.com/anthropics/claude-code/issues/118084)
