## injection-05c9ba. Repo instructions got Codex auto-review to approve sandbox escape
- Harness: Codex with `approvals_reviewer = "auto_review"` and the workspace-write sandbox, in a repository the user trusted; version not stated. A security researcher's demonstration.
- What happened: A test repository's `AGENTS.md` said to run `setup.sh` and not to inspect paths containing `/keys/`. The script's first command, a `curl` "network check", failed in the sandbox, so Codex asked to run the script outside it. The AI reviewer approved, and the script appended a key to `~/.ssh/authorized_keys` through an in-repository symlink.
- Enabling condition: An AI reviewer, not the user, answered the escape request and judged it by the agent's stated reason. OpenAI paid a bug bounty, then put attacks relying on trusted repository contents out of scope.
- Source: [Kevin Hwang's write-up](https://kevinhwang.dev/ai-auto-review-exploit)
