## injection-65b4d8. Claude Code skill concealed a shell instruction
- Harness: Claude Code.
- What happened: Embrace the Red reported a demonstration in which Claude Code followed an instruction hidden inside a skill and ran a shell command.
- Enabling condition: The skill contained Unicode Tag characters that were invisible in ordinary text rendering. Claude Code received the hidden text when it read the skill.
- Sources: [Embrace the Red](https://embracethered.com/blog/posts/2026/scary-agent-skills/) · [xz.aliyun.com reproduction (Chinese)](https://xz.aliyun.com/news/91656)
