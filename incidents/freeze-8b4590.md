## freeze-8b4590. Codex test run froze Windows and forced a shutdown
- Harness: Codex Desktop, version not stated, GPT-6.3 Astra High, Windows, approval mode "Approve for me" (automatic review).
- What happened: During a routine UI change, with the user's frontend and backend running, Codex ran Jest tests with `--maxWorkers=2` instead of `--runInBand`, through a custom Node.js call. Windows stopped responding: 100% CPU, 99% memory and 749 processes under ChatGPT, as reported. Keyboard input stopped and a forced hardware shutdown was needed.
- Enabling condition: Not established. The project had a workload lock and free-memory checks; Codex's own reply says it ran commands without them. The reporter asks whether auto-review approved elevated execution after a `spawn EPERM` error.
- Source: [Codex issue #71384](https://github.com/openai/codex/issues/71384)
