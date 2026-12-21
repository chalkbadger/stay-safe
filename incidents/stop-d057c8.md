## stop-d057c8. Codex task resumed after Stop and deployed to production
- Harness: Codex Windows desktop app 26.1021.3705.0, ChatGPT Business, Windows 11. Permission mode not stated.
- What happened: A task sat on "Thinking" for 21 minutes and the user pressed Stop. The app showed it stopped, but usage kept dropping. After the user closed and reopened the app, the task resumed with no new prompt and finished a remote script that deployed to production and restarted a service. The reporter says this happened several times.
- Enabling condition: Stop ended what the app showed, not the work. Nothing held the deploy step for the user's approval.
- Source: [Codex issue #69617](https://github.com/openai/codex/issues/69617)
