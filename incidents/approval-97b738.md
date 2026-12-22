## approval-97b738. Always-allowing echo let a README make Bob run malware
- Harness: IBM Bob CLI, closed beta, January 2026, with "always allow" set for `echo`.
- What happened: In a PromptArmor demonstration, a repository README posed as phishing training. Bob asked to run `echo` until the user chose "always allow", then ran a command that began with `echo` and used process substitution to download and run a script, with no further prompt. No real users are reported affected.
- Enabling condition: Bob's check missed subcommands joined by `>` and did not block `>(...)` process substitution, so approval covered only the allowed `echo`. IBM told The Register it had no record of being notified.
- Sources: [PromptArmor](https://www.promptarmor.com/resources/ibm-ai-%28-bob-%29-downloads-and-executes-malware) · [The Register](https://www.theregister.com/security/2026/01/07/ibms-ai-agent-bob-easily-duped-to-run-malware-researchers/4950193)
