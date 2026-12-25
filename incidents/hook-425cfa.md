## hook-425cfa. Guard hook in a forked skill never ran
- Harness: Claude Code 2.1.357, a project skill with a PreToolUse hook in its frontmatter. The same behavior was reported on 2.1.87.
- What happened: Run inline, the skill's hook blocked a Read of a protected file. With only `context: fork` added, the hook never started, the read went through and returned the file's contents, and no warning appeared in the output or the debug log, the reporter says.
- Enabling condition: In the reported run, Claude Code skipped the skill's frontmatter hook in the forked subagent. Nothing outside the skill guarded the file.
- Sources: [Claude Code issue #120102](https://github.com/anthropics/claude-code/issues/120102) · [Claude Code issue #40630](https://github.com/anthropics/claude-code/issues/40630)
