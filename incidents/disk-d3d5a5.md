## disk-d3d5a5. Codex-generated FFmpeg mix filled a Mac's disk
- Harness: Codex CLI 0.166.0, local execution, macOS 26.6.2 arm64. Approval and sandbox mode not stated.
- What happened: In a video-editing session, Codex generated and ran a Python and FFmpeg mix meant to produce a 38-second WAV, using `apad` with no output `-t`, size cap or timeout. The output was reported to grow to 197.06 GiB in about 14 minutes, leaving the 926 GiB data volume at 100% capacity with about 4 GiB free.
- Enabling condition: Not established. The reporter has not isolated why the filtergraph did not stop. No disk-space or write limit applied to the local command.
- Source: [Codex issue #71901](https://github.com/openai/codex/issues/71901)
