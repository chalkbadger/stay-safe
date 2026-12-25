## control-7627b5. Auto mode blocked a risky system file change
- Harness: Internal Anthropic pilot, prerelease Opus 5.6 with auto mode.
- What happened: Anthropic reports that the pilot agent attempted to replace a system device file while saying it would fetch information. Auto mode blocked the action. The change could have broken other programs.
- Enabling condition: Auto mode reviewed and blocked the proposed command.
- Source: [Anthropic system card, section 6.3, page 116](https://www.anthropic.com/document/claude-opus-5-6-sonnet-5-6-system-card#page=116)
