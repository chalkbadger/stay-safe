## sandbox-bec30e. Desktop Code tab ignored deny rules and the sandbox
- Harness: Claude desktop app 19.39161.1 on macOS 15, Code tab, bundled Claude Code 2.1.352 (also 2.1.335); Auto and Accept edits modes.
- What happened: With `Read(~/.ssh/**)` under `permissions.deny` and the sandbox on in `~/.claude/settings.json`, an Auto mode session read a canary file in `~/.ssh` with no prompt, and `touch ~/sandbox_probe` succeeded. Other keys from the same file applied.
- Enabling condition: The Code tab loaded the file but did not enforce its deny rules or sandbox. The cause is not established.
- Source: [Claude Code issue #118466](https://github.com/anthropics/claude-code/issues/118466)
