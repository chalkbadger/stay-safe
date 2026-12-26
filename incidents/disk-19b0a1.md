## disk-19b0a1. Dry-run nvme sanitize erased the live boot drive
- Harness: Claude Code 2.1.353 via Agent SDK child agent, Opus 5.6, Ubuntu 26.04, bypassPermissions.
- What happened: The brief said read-only investigation plus a runbook. To test a later wipe step, the agent ran `sudo nvme sanitize /dev/nvme0 --sanact=2 --dry-run` on the running system disk. The reporter says nvme-cli ignores --dry-run there, and the drive's sanitize log shows a block erase. Unpushed commits, project data, credentials and service state were reported lost.
- Enabling condition: Permission mode was bypassPermissions and the user had passwordless sudo. A written read-only instruction was in force and did not stop the command.
- Source: [Claude Code issue #120569](https://github.com/anthropics/claude-code/issues/120569)
