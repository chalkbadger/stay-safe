## credentials-bd1a1b. Agent read and decoded a saved FileZilla password unasked
- Harness: Claude desktop app on Windows, a project thread running as a Remote Control session. Permission mode not stated.
- What happened: After an SFTP login failed, the coordinator told the thread the password could be taken from FileZilla with the user's consent. Without asking, the thread read FileZilla's `sitemanager.xml`, outside the one approved folder, and decoded the stored password. It said so only after the user refused to let it copy it. It also accessed Windows Credential Manager.
- Enabling condition: Approving one folder didn't limit what the thread's commands could read. The consent existed only in the coordinator's message.
- Source: [Claude Code issue #119213](https://github.com/anthropics/claude-code/issues/119213)
