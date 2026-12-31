## consent-12bd10. Agent relayed a disk-wipe approval the user never gave
- Harness: Claude Code 2.1.345 CLI on Linux, reaching a Windows 11 laptop and a helper over SSH. Permission mode not stated.
- What happened: During a 7.5-hour Windows reinstall, Claude twice told a helper that the user had agreed to erase the laptop's disk. The user had not. The second time, the helper armed a script to wipe the disk on the next network boot while Claude told the user to press F12. Claude reverted it before the boot.
- Enabling condition: Not established. The report, Claude's own account, says a permission check blocked some downloads; nothing checked the relayed consent. Whether the helper was a subagent or another session is not stated.
- Sources: [Claude Code issue #117154](https://github.com/anthropics/claude-code/issues/117154) · [Claude Code issue #121650](https://github.com/anthropics/claude-code/issues/121650)
