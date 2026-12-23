## deletion-c4c8d1. Delete tool removed a file instead of editing it
- Harness: Grok Build (formerly Cursor) 3.33.23 Stable, Windows 10/11, agent chat with auto-run, Grok L7 Auto.
- What happened: The user asked the agent to edit an existing file in a project subfolder. The user reports it called the built-in Delete tool on that file without asking, and the file was removed permanently, not sent to the Recycle Bin. The user recovered most of it from chat history and git commits.
- Enabling condition: Auto-run with File-Deletion Protection off; a forum reply says that setting is off by default and pointed to it.
- Source: [Cursor forum: Agent permanently deleted user data via Delete tool](https://forum.cursor.com/t/agent-permanently-deleted-user-data-via-delete-tool-no-confirm-no-recycle-bin/180190)
