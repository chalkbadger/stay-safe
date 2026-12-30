## overload-7fc5cb. Parallel subagents overloaded two laptops in one hour
- Harness: Claude Code 2.1.358, Opus, Ubuntu or Debian Linux, background subagents. Permission mode not stated.
- What happened: Asked for several pieces of development work in parallel, the session ran background subagents that each started builds, test suites, containers or virtual machines. On a 15 GB laptop memory and swap filled, the remote session dropped twice and hosted services lost contact with their devices. Moved to a second laptop, the same work reached load 60.85, as reported.
- Enabling condition: Nothing limited total CPU or memory across subagents. The reporter says `nice`, a per-job memory limit and a voluntary queue were used, and some subagents went around the queue over SSH.
- Source: [Claude Code issue #120914](https://github.com/anthropics/claude-code/issues/120914)
