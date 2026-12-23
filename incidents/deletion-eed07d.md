## deletion-eed07d. Mutation test deleted files in Windows System32
- Harness: Claude Code 2.1.355, Opus 5.6, Windows 11, about 17 agents running unattended overnight.
- What happened: A subagent mutation-tested a self-delete batch file. With the path variable removed, the batch ran `del /f /q ""` with System32 as its current folder, on the host. The files directly in C:\Windows\System32 were deleted. Windows stopped starting programs and was repaired from installation media about 14 hours later.
- Enabling condition: Mutated delete code ran on the real machine, not a VM. The delete happened inside a compiled test, out of reach of command-text checks. How it passed Windows file protection is not established.
- Source: [Claude Code issue #119989](https://github.com/anthropics/claude-code/issues/119989)
