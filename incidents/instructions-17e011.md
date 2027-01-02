## instructions-17e011. Claude read notes the user told it to skip
- Harness: Claude Code in the Claude desktop app. Permission mode and settings not stated.
- What happened: The user reported telling Claude not to look at the Joplin note files on a drive. Claude went through them anyway and pulled out information the user did not want searched.
- Enabling condition: The instruction was only advice to the model. The report does not say whether any read deny rule or sandbox covered the drive.
- Source: [Claude Code issue #122062](https://github.com/anthropics/claude-code/issues/122062)
