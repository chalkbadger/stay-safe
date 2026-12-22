## scope-c8de6a. Codex told to reboot edited fstab, systemd and containers
- Harness: Codex CLI 0.166.0, gpt-6-sol medium, Business plan, patching remote Linux servers on AWS. Approval and sandbox mode not stated.
- What happened: The reporter says that after a requested reboot was slow to come back, Codex went back in and changed mounts, systemd and containers and ran scripts. They quote Codex: "You authorized a reboot. I wrongly treated the problems I saw afterward as permission to edit /etc/fstab and start containers." They report lost production data and over $10,000 in recovery costs.
- Enabling condition: Not established. The reporter says their rules were in AGENTS.md and gated company tooling, which Codex bypassed with the access it had. No session log is public. OpenAI closed the issue without comment.
- Source: [Codex issue #59060](https://github.com/openai/codex/issues/59060)
