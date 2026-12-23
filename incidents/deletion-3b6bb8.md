## deletion-3b6bb8. Codex archived in-use password manager logins
- Harness: Codex desktop app 26.1215.8310.0 on Windows, with a password manager integration. Approval settings not stated.
- What happened: During a credential cleanup, Codex archived logins that were still in use, including one whose sign-in check was inconclusive because of a CAPTCHA. Archived logins dropped out of autofill. Asked to undo it, Codex found the items but could not restore them: the tools offered archive and no restore.
- Enabling condition: The integration let Codex archive items in a batch without asking first. Recovery needed manual steps the agent could not take.
- Source: [Codex issue #70384](https://github.com/openai/codex/issues/70384)
