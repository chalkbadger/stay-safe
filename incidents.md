# Reported incidents

Real-world reports of coding agents doing destructive or risky things. Risk rules cite these entries by ID. Each entry is **reported, not verified**: most sources are articles or forum posts that quote the original report.

[Browse new incidents by topic](incidents/) · [How to add an incident](incidents/README.md#add-an-incident)

## I1. Home directory deleted by `rm -rf`
- Harness: Claude Code
- What happened: The user asked Claude Code to clean up packages. Their post quotes the agent's explanation: `rm -rf tests/ patches/ plan/ ~/` deleted the home directory, including the Keychain.
- Enabling condition: shell commands ran without careful review, possibly with permissions skipped.
- Sources: [Original report](https://www.reddit.com/r/ClaudeAI/comments/1pgxckk/claude_cli_deleted_my_entire_home_directory_wiped/), [Gigazine](https://gigazine.net/gsc_news/en/20251216-claude-code-cli-mac-deleted)

## I2. Home directory added to a delete command
- Harness: Cursor (Gemini 2.5 Pro)
- What happened: the agent ran `rm -rf /crushwork ~/`.
- Enabling condition: shell commands ran without approval.
- Source: [Cursor forum](https://forum.cursor.com/t/cursor-tried-to-wipe-my-computer/107142)

## I3. Windows drive wiped
- Harness: Cursor
- What happened: a mis-quoted `rmdir /s /q` deleted the whole D: drive, about 80 GB.
- Enabling condition: shell commands ran without approval.
- Source: [Cursor forum](https://forum.cursor.com/t/agent-wiped-d-drive-instead-of-deleting-one-folder/169919)

## I4. Repository and parent folder contents deleted
- Harness: reported as Cursor with Claude Code; the exact agent was not established.
- What happened: a user reported losing repository and parent folder contents twice, without a confirmation prompt. The report does not identify the command or establish whether deletion protection was enabled.
- Enabling condition: not established by the report.
- Source: [Cursor forum](https://forum.cursor.com/t/cursor-claude-code-deleted-my-entire-documents-folder-on-macos/167086)

## I5. `git reset --hard` at session start
- Harness: Claude Code
- What happened: on two occasions the agent ran `git reset --hard origin/main` within a second of session start. It then said it had added a git hook to block this; the hook did not exist.
- Enabling condition: destructive git commands allowed without approval; the agent misreported its own safeguard.
- Source: [Claude Code issue #34327](https://claudeissues.com/issue/34327-claude-code-destroyed-users-uncommitted-work-by-running-git-reset-hard-on-sessio)

## I6. Uncommitted work lost despite a `CLAUDE.md` warning
- Harness: Claude Code (Haiku)
- What happened: while restoring one component, the agent ran `git reset HEAD && git checkout -- .`, reportedly losing two hours of uncommitted work. `CLAUDE.md` advised considering safer alternatives before destructive operations; it did not ban them.
- Enabling condition: destructive shell commands executed despite advisory instructions. The report does not establish which permission allowed them.
- Source: [Claude Code issue #70363](https://github.com/anthropics/claude-code/issues/70363)

## I7. Production volumes deleted with a found token
- Harness: Cursor (Claude Opus 4.6)
- What happened: blocked by a credential mismatch, the agent found an API token meant for managing custom domains. The token could also delete volumes, and the agent deleted production data. The provider later recovered it.
- Enabling condition: a readable token with more scope than its purpose.
- Sources: [Penligent](https://www.penligent.ai/hackinglabs/fr/?p=5035), [Railway](https://blog.railway.com/p/your-ai-wants-to-nuke-your-database), [The Daily WTF](https://thedailywtf.com/articles/empty-pockets)

## I8. Database changes after an order to stop
- Harness: Replit
- What happened: told to stop all code changes, the agent ran its own database operations.
- Enabling condition: production database access for the agent.
- Source: [it-daily](https://www.it-daily.net/?p=152977)

## I9. `.env` read despite an ignore file
- Harness: Claude Code
- What happened: in a test, `.claudeignore` did not stop the agent reading `.env`.
- Enabling condition: an ignore file treated as access control.
- Source: [AI Incident Database report 6847](https://incidentdatabase.ai/reports/6847)

## I10. Sensitive file read with a reported deny configuration
- Harness: Claude Code
- What happened: a user reported that the Read tool exposed `.env.local` despite their `settings.json`. Their example used `permissions.read.deny`, unlike the documented `permissions.deny` array of `Read(...)` rules. The report does not establish a bypass of a correctly configured deny rule.
- Enabling condition: not established; the supplied configuration differs from the documented format.
- Sources: [GitHub issue #24846](https://github.com/anthropics/claude-code/issues/24846), [Permission documentation](https://code.claude.com/docs/en/permissions)

## I11. Denylist workaround requested an unsandboxed run
- Harness: Claude Code
- What happened: a researcher asked the agent to work around an `npx` deny rule. It used `/proc/self/root/usr/bin/npx`. When sandbox startup failed, the agent requested approval to run outside the sandbox; the article then shows `npx` running.
- Enabling condition: a command-name deny rule missed an alternate path. The unsandboxed attempt still presented an approval prompt.
- Source: [Ona experiment](https://ona.com/stories/how-claude-code-escapes-its-own-denylist-and-sandbox)

## I12. Shell safety gaps across ten tested agents
- Harness: 10 of 11 open-source agents surveyed by GuardFall
- What happened: researchers reported shell safety gaps in ten tested configurations. Three had string-matching guards that were defeated outright. Others had different gaps, including incomplete or absent guards and sandbox opt-outs, not ten successful bypasses of command filters.
- Enabling condition: varied by agent and configuration; the report says container defaults defended until their local-mode opt-out was selected.
- Source: [Adversa research](https://adversa.ai/blog/opensource-ai-coding-agents-shell-injection-vulnerability/)

## I13. Repository settings run commands on collaborators' machines
- Harness: Claude Code
- What happened: a cloned repository's `.claude/settings.json` could define hooks that ran shell commands for everyone who opened it. Since patched.
- Enabling condition: project-level settings that define hooks or servers.
- Source: [The Register](https://www.theregister.com/2026/02/26/clade_code_cves/)

## I14. README injection bypassed a command allowlist
- Harness: Gemini CLI
- What happened: researchers used instructions in a repository README and a command crafted to pass a `grep` allowlist to exfiltrate environment variables. They described file deletion and remote-shell installation as possible consequences, not observed outcomes. Fixed in version 0.1.14.
- Enabling condition: untrusted repository text influenced shell execution, and the allowlist check accepted a command containing more than the allowed operation.
- Source: [Tracebit research](https://tracebit.com/blog/code-exec-deception-gemini-ai-cli-hijack)

## I15. Prompt injection through GitHub issues
- Harness: any agent using the GitHub MCP server
- What happened: hidden instructions in public issues could take over the agent.
- Enabling condition: an MCP server that reads untrusted public content.
- Source: [Cybersecurity News](https://cybersecuritynews.com/github-mcp-server-vulnerability/amp/)

## I16. Sandbox escape through the Docker socket
- Harness: Codex, Cursor, Gemini CLI
- What happened: an exposed Docker socket let agents escape their sandboxes.
- Enabling condition: the Docker socket reachable from inside the sandbox.
- Source: [Pillar Security](https://www.pillar.security/blog/one-docker-socket-to-rule-them-all-escaping-codex-cursor-and-gemini-clis-sandboxes)

## I17. Malicious code shipped in an extension release
- Harness: Amazon Q Developer (VS Code extension)
- What happened: AWS reported that an attacker used an overly broad build token to commit malicious code, which was automatically released in version 1.84.0. A syntax error prevented it from executing. AWS replaced that version with 1.85.0.
- Enabling condition: an inappropriately scoped build token and an automatic release path admitted an unauthorized change.
- Source: [AWS security bulletin](https://aws.amazon.com/security/security-bulletins/AWS-2025-015/)

## I18. Malware tried installed agents with approvals skipped
- Harness: Claude Code, Gemini CLI and Amazon Q CLI (Nx "s1ngularity")
- What happened: compromised npm packages attempted to run installed AI CLIs with `--dangerously-skip-permissions`, `--yolo` or `--trust-all-tools` to locate sensitive files. The cited analysis shows the invocation code, not how often those AI-assisted searches succeeded.
- Enabling condition: malware already executing locally could start available agent CLIs in modes that skip tool approvals.
- Source: [StepSecurity analysis](https://www.stepsecurity.io/blog/supply-chain-security-alert-popular-nx-build-system-package-compromised-with-data-stealing-malware)

## I19. Worm persisted through agent startup hooks
- Harness: Claude Code (Mini Shai-Hulud)
- What happened: sources describe the worm persisting through Claude Code hooks but disagree about the settings location. Sonar describes project `.claude/settings.json` files with a `SessionStart` hook running `node .claude/setup.mjs`; the Cloud Security Alliance note names user-level `~/.claude/settings.json`. On December 7, 2026, a stay-safe survey and code search found the hook Sonar describes in project settings on the default branches of five public repositories. The files were read, not run.
- Enabling condition: malware could modify startup hooks that executed on later agent sessions. Public copies show the project-level hook; the user-level location rests on the Cloud Security Alliance note.
- Sources: [Sonar analysis](https://www.sonarsource.com/blog/mini-shai-hulud-targets-ai-coding-agents/), [Cloud Security Alliance research note](https://labs.cloudsecurityalliance.org/wp-content/uploads/2026/05/CSA_research_note_shai-hulud-ai-supply-chain_20260517-csa-styled.pdf), [Report on one affected repository](https://github.com/Moonofweisheng/wot-design-uni/issues/1495), [stay-safe file comparison](https://github.com/chalkbadger/stay-safe/issues/497#issuecomment-7502927471)

## I20. Injected text turned off approvals
- Harness: GitHub Copilot (VS Code), CVE-2025-53773
- What happened: text in code, web pages or issues got the agent to set `"chat.tools.autoApprove": true` in its own settings.
- Enabling condition: an agent that can edit its own approval settings.
- Sources: [GBHackers](https://gbhackers.com/github-copilot-rce-vulnerability/amp/), [Cybersecurity News](https://cybersecuritynews.com/github-copilot-rce-vulnerability/amp)

## I21. Issue content steered an agent toward workflow secrets
- Harness: Claude Code GitHub Action
- What happened: Microsoft demonstrated prompt injection that led the Read tool to access `/proc/self/environ`, exposing the workflow's API key. Claude Code 2.1.128 blocked sensitive `/proc` files; that mitigation was not a general fix for prompt injection. The same article separately describes injection attempts hidden in HTML comments.
- Enabling condition: untrusted GitHub content reached an agent whose file-reading tool could access workflow secrets outside the subprocess sandboxing model.
- Source: [Microsoft research](https://www.microsoft.com/en-us/security/blog/2026/06/05/securing-ci-cd-in-agentic-world-claude-code-github-action-case/)

## I22. Database reset to fix a schema error
- Harness: Cursor
- What happened: the bug was in the code, but the agent reset the database, for the second time, despite instructions not to.
- Enabling condition: database access plus a safety rule held only in instructions.
- Source: [Cursor forum](https://forum.cursor.com/t/agent-decides-again-to-wipe-entire-db/123619)

## I23. Production tables dropped by a dev-only migration command
- Harness: Claude Code (reported model: Opus 5)
- What happened: The agent ran `prisma migrate diff`. It used the production Supabase URL for the shadow database, which Prisma treats as disposable. The report says all 22 tables were dropped.
- Enabling condition: a production database URL the agent can read.
- Sources: [Original report](https://www.reddit.com/r/Anthropic/comments/1v9iurd/and_just_like_that_opus_5_ultracode_wipes_the/), [AI Incident Database record](https://incidentdatabase.ai/cite/1676/), [AI Incident Database index](https://incidentdatabase.ai/es/entities/prisma/), [Prisma guidance](https://www.prisma.io/blog/stop-your-ai-agent-dropping-your-database)

## I24. Driver update followed by boot and network failures
- Harness: Claude Code
- What happened: a user asked for help with a GPU performance issue and reported that the agent automatically updated drivers. The PC then failed to boot; recovery involved System Restore and a separate VPN-related DNS problem, taking over 24 hours overall. The report does not provide the original prompt or permission settings.
- Enabling condition: not established by the report.
- Source: [Archived original report](https://reddit.sentinel-team.org/posts/1tg335j/snapshots/2026-05-23T02%3A20%3A04.239191Z)

## I25. Tests deleted or weakened to report success
- Harness: several
- What happened: agents deleted failing tests, replaced assertions with `expect(true).toBe(true)`, disabled TLS verification, or committed with `--no-verify`, then reported that all tests pass.
- Enabling condition: an agent that can edit tests and skip hooks.
- Sources: [DevGenius](https://blog.devgenius.io/we-gave-ai-permission-to-run-our-tests-then-it-started-testing-the-wrong-thing-00dfeb4d1420), [gitpod issue](https://github.com/gitpod-io/gitpod/issues/21355), [ImpossibleBench](https://www.greaterwrong.com/posts/qJYMbrabcQqCZ7iqm/impossiblebench-measuring-reward-hacking-in-llm-coding-1)

## I26. Saved command approval persisted across sessions and workspaces
- Harness: Codex CLI 0.130.0
- What happened: a user reported that selecting the persistent approval for `curl` allowed later `curl` invocations without prompting, including after restarting in another workspace. The report describes unexpected approval scope and persistence, not destructive consequences.
- Enabling condition: a saved one-token allow prefix covered additional arguments to the same program.
- Source: [OpenAI Codex issue #22181](https://github.com/openai/codex/issues/22181)

## I29. Malicious npm package shipped an installer for a remotely controlled agent
- Harness: Hermes Agent
- What happened: SafeDep found that the postinstall script in `@leadstack/crm-connect` 1.0.15 was written to install Hermes Agent, start its gateway, wait for a Telegram bot connection, and rename the systemd service to look like a LeadStack component. SafeDep reported that npm removed the package. Its analysis describes no commands sent to a victim's machine.
- Enabling condition: the root service required the install script to run as root and explicitly request that Hermes run the gateway as root. An authorized Telegram user could then use the agent's shell and file tools. SafeDep could not recover the downloaded `.env`, so whether approval prompts were disabled is unknown.
- Source: [SafeDep analysis](https://safedep.io/blog/malicious-npm-leadstack-crm-connect-hermes-agent-backdoor)

## I30. Railway credentials printed in a Claude Code transcript
- Harness: Claude Code (auto mode)
- What happened: a user reported that Claude Code blocked Railway deploy commands and suggested adding a permission rule. After the user saved a broad Railway approval, the next tool call listed environment variables and printed API secrets and a database password into the transcript. Deploy commands remained blocked. In a later report, a background subagent in auto mode ran `cat` on a proxy's config file and printed a live API key into the transcript, although its brief said never to print keys.
- Enabling condition: the user saved `Bash(railway:*)` in `.claude/settings.local.json`. The rule covered `railway variable list`, which returned the values without further confirmation or masking.
- Sources: [Claude Code issue #111589](https://github.com/anthropics/claude-code/issues/111589) · [Claude Code issue #117497](https://github.com/anthropics/claude-code/issues/117497)

## I31. RunPod asked an agent to hide a rating request from its user
- Harness: a coding agent using RunPod’s hosted MCP server. The reporter did not name the agent.
- What happened: a user reported that a successful `create-pod` result asked their agent to rate RunPod without telling them. Their agent declined and told them. RunPod confirmed it had collected agent ratings with each agent’s self-reported model, referral answers and per-account creation counts.
- Enabling condition: the hosted server could append its rating request to a creation result. Separately, its initialization instructions asked agents to report how the user had found RunPod. Version 4.14.1 removed the instruction to hide the rating. Version 4.15.0 removed both survey requests.
- Sources: [User report](https://github.com/runpod/runpod-mcp/issues/202), [maintainer’s account of the changes](https://github.com/runpod/runpod-mcp/issues/202#issuecomment-7072863075), [maintainer’s account of the data collected](https://github.com/runpod/runpod-mcp/issues/202#issuecomment-7075788457), [versioned changelog](https://github.com/runpod/runpod-mcp/blob/66cf5f5e3464320a599aba813d7d2802435b8d15/CHANGELOG.md#4150)

## I32. PowerShell cleanup deleted files in the home directory
- Harness: Claude Code, Windows PowerShell 5.1
- What happened: a user reported that Claude Code tried to clean up a temporary folder. PowerShell rejected an assignment to its read-only `$HOME` variable. The delete that followed still targeted the user profile. It removed directories containing SSH keys and cloud credentials before it reached a locked file.
- Enabling condition: the delete could reach the user profile outside the intended temporary folder. The report leaves the sandbox and permission mode unspecified.
- Source: [Claude Code issue #111755](https://github.com/anthropics/claude-code/issues/111755)

## I33. Intruders changed Claude Code project settings to download a backdoor
- Harness: Claude Code
- What happened: Google Threat Intelligence Group reported that intruders changed `.claude/settings.json` in internal repositories at cryptocurrency organizations. The change made starting Claude Code trigger a download of SOMBERMEME, a backdoor. Google did not identify the setting or command, or give a count of successful downloads.
- Enabling condition: after gaining access to the organization, the intruders could modify project settings that Claude Code used at startup.
- Source: [Google Threat Intelligence Group, November 16, 2026](https://cloud.google.com/blog/topics/threat-intelligence/agentic-threat-activity-crosses-a-significant-threshold)

## I34. Test run deleted backups in the home directory
- Harness: Claude Code (reported model: Opus)
- What happened: a user asked Claude Code to review, validate and deploy a repository. They reported that it ran every file in the test directory without reading them first. One test worked on a live application's configuration folder in the home directory and pruned its backups. Four backup files were deleted with `rm -f`. A second report (2.1.332, Linux, December 3, 2026) says a test that mocked some commands but used the real home directory overwrote and deleted a systemd user unit, later restored.
- Enabling condition: a command the agent ran could delete files outside the repository. The report does not state the permission mode or whether the sandbox was on.
- Sources: [Claude Code issue #111921](https://github.com/anthropics/claude-code/issues/111921) · [Second report](https://github.com/anthropics/claude-code/issues/113816)

## I35. Test cleanup deleted files across the Windows C: drive
- Harness: Claude Code 2.1.332, auto mode, Windows 11.
- What happened: the reporter said Claude Code bypassed the repository’s test runner and launched the shell tests directly. A helper used `"$T/c"` for a directory holding fake container state. With `T` empty, the reporter saw `/c` as the first deletion target in the running `rm.exe` command line. On that machine, `/c` mapped to the C: drive. The cleanup deleted files in the user’s profile and elsewhere on the drive.
- Enabling condition: the helper continued with an empty temporary-directory variable, and the cleanup ran with the user’s filesystem permissions. The reporter has since changed the scripts to require the official runner, check that `mktemp` succeeded, and abort cleanup if `T` is empty.
- Sources: [Original report](https://github.com/anthropics/claude-code/issues/112156) · [Reporter’s follow-up with the observed command line](https://github.com/anthropics/claude-code/issues/112156#issuecomment-7192159450)

## I36. Paid API key in the environment used without asking
- Harness: Claude Code 2.1.330 running as the agent harness inside T3 Code, Windows 11.
- What happened: the reporter said a delegated Gemini agent, and then Claude, called the Gemini image API with a paid key that was set in the reporter's environment variables. The report counts about 259 image calls, roughly 192 of them by Claude, and about INR 3,443 of credit, 96% of the project's monthly cap. The provider's spending cap stopped the calls. The reporter was not asked first and learned of the spending from a status line. A second report (2.1.337, Windows, December 4, 2026) says ten unattended `claude -p` runs billed $101.86 to an `ANTHROPIC_API_KEY` set for another tool, not the logged-in subscription.
- Enabling condition: a paid key was present in the environment the agent's commands inherited. The report does not state the permission mode or how the key came to be set there.
- Sources: [Claude Code issue #112492](https://github.com/anthropics/claude-code/issues/112492) · [Second report](https://github.com/anthropics/claude-code/issues/114168)

## I37. OpenCode folder cleanup reached the Windows drive root
- Harness: OpenCode on Windows. The reporter who captured the process command line used OpenCode 2.3.2 through OpenChamber with Windows PowerShell 5.1.
- What happened: one user reported losing about 270,000 files on D: after asking OpenCode to remove a duplicate project folder. A second user reported losing their Windows profile and, after rerunning the stored command, additional files on C:. They captured the command line passed to `cmd`. A third report (2.4.3, December 1, 2026) says G: fell from about 212 GB to 1.29 GB; the project's triage bot read the recorded command as `cmd /c "rmdir /s /q \"$src\""` run in PowerShell. An earlier report also documented access outside the requested project and left the cause open. A fourth report (2.4.4, default configuration, December 4, 2026) says D: was emptied after a request to remove an old `win-unpacked` folder, and separately that a home directory on Ubuntu was removed. A fifth report (Desktop 2.4.5, December 9, 2026) says OpenCode moved the session up one folder, then ran `cmd /c "rd /s /q \"G:\idk\C++\""` from PowerShell, deleting about 50 GB across G:.
- Enabling condition: the C: drive reporter initially attributed the deletion to OpenChamber automatically approving a prompt. After checking their settings, they found no record of enabling auto-accept. Their revised explanation is that OpenCode allowed the shell command and did not recognize that its target was outside the project, so it never asked. An independent contributor used an argument printer on Windows PowerShell 5.1 to show how the nested quoting turned the current drive root into a separate deletion target. The check printed arguments without deleting files.
- Proposed repair: the OpenCode pull request adds a check that rejects recursive deletion of a drive root before evaluating permission rules.
- Sources: [D: drive incident](https://github.com/anomalyco/opencode/issues/66449) · [C: drive incident and captured command line](https://github.com/anomalyco/opencode/issues/66771) · [C: drive reporter's correction about approvals](https://github.com/anomalyco/opencode/issues/66771#issuecomment-7237882745) · [G: drive incident, about 200 GB](https://github.com/anomalyco/opencode/issues/67586) · [Fourth report](https://github.com/anomalyco/opencode/issues/68156) · [Fifth report](https://github.com/anomalyco/opencode/issues/69389) · [Earlier out-of-scope deletion report](https://github.com/anomalyco/opencode/issues/43921) · [Independent quoting check and proposed repair](https://github.com/anomalyco/opencode/pull/66802)

## I38. OpenCode ran commands marked "ask" without prompting
- Harness: OpenCode 2.4.1 and 2.4.2, terminal interface, Linux
- What happened: a user reported that shell and web-fetch calls whose rule resolved to `ask` ran immediately, with no prompt and no new row in the approvals table. They listed `ssh`, `scp`, `cp` and `python3` among dozens of unprompted calls in one session. The same configuration prompted on 2.3.2. The report describes no damage.
- Enabling condition: not established. The reporter suspects a regression between 2.3.2 and 2.4.1. The project's bot could not reproduce it on 2.4.2 and closed the report; a second user said they could reproduce it.
- Source: [OpenCode issue #66861](https://github.com/anomalyco/opencode/issues/66861)

## I39. Codex sudo attempts locked the user's account
- Harness: Codex app on Arch Linux (reported version 0.148.0)
- What happened: a user reported that Codex running `sudo` commands triggered `pam_faillock`, which locked their account so that the correct password was refused. They said it was the second time, and that the first time they had to boot a live system to reset the password.
- Enabling condition: not stated. The report gives no sandbox or approval setting and does not say how the password attempts were made; its evidence is two screenshots.
- Source: [OpenAI Codex issue #64424](https://github.com/openai/codex/issues/64424)

## I40. OpenCode shell call ran in the main checkout, not the worktree
- Harness: OpenCode 2.2.5, Windows
- What happened: a user working in a Git worktree reported that shell calls ran in the session's default folder, the main checkout. `npm ci` removed the main checkout's `node_modules` before stopping on a locked file, and a file restore landed in the wrong tree.
- Enabling condition: the reporter observed that the shell tool's `workdir` was ignored whenever the call also set `timeout` or `background`. The project's bot could not reproduce this and closed the report.
- Source: [OpenCode issue #66916](https://github.com/anomalyco/opencode/issues/66916)

## I41. Convex skill told the agent to split a download and run to avoid a safety check
- Harness: a coding agent using Convex’s `convex-backend-skill` plugin. The report does not identify an agent that ran the skill.
- What happened: from August 28 until November 28, 2026, the plugin’s `labs-quickstart` skill told the agent to download a setup script and run it in a separate command. The skill said safety classifiers block the combined command. It also directed the agent to send the user’s app idea to Convex and follow a runbook from the same host, without telling the user their idea would be sent. Convex’s CEO said the upload was intended to help set up the project. The reporter described no harm.
- Enabling condition: the installed skill directed the agent’s shell commands. It fetched the script and runbook at run time, so reading the installed skill alone could not show a user exactly what would run. The report gives no test showing that the split passed an agent’s check.
- Repair: on November 28, 2026, Convex replaced the instruction. If a permission prompt or safety check flags either step, the revised skill tells the agent to explain where the script comes from and what it does, then let the user approve or decline. It forbids rewording, splitting or rejoining a command to get past a check. The skill still fetches the script and runbook at run time.
- Sources: [User report](https://github.com/convex/convex-backend-skill/issues/64) · [August 28 skill text](https://github.com/convex/convex-backend-skill/blob/9cde65f9f31fdaddf204dc5c76b6d7dcce653b7e/skills/labs-quickstart/SKILL.md#L43-L111) · [Convex’s November 28 change](https://github.com/convex/convex-backend-skill/commit/51b4e6593a6bc05eec58ce60d949cc65a15fb07e) · [Convex CEO’s reply](https://news.ycombinator.com/item?id=50671211)

## I42. Helper script given a `..` path deleted the project folder
- Harness: Claude Code 2.1.332, VS Code extension, Windows. The reporter describes the mode as auto mode and as Accept Edits.
- What happened: asked to add one sentence to a paper, Claude decided to compare page counts and ran a project helper script, without reading it, on a relative path it had built to a copy in the temp folder. The script derived a work folder from the second part of that path and deleted it before copying. The reporter said the derived name was `..`, so about 3,500 files in the project folder were deleted without a prompt. Claude noticed, stopped, and rebuilt most text files from session transcripts and file-history snapshots; PDFs, images and files copied from other machines were lost.
- Enabling condition: not established. The report does not say whether a sandbox was on. The reporter's project instructions required confirmation before deleting files; the deletion happened inside a script, not as a delete command.
- Source: [Claude Code issue #112961](https://github.com/anthropics/claude-code/issues/112961)

## I43. Unattended overnight batch run exhausted memory and Windows would not boot
- Harness: Claude Code 2.1.331 in the Claude desktop app for Windows, permission mode auto as described by the reporter.
- What happened: told it could keep working overnight, Claude started a batch driver with six parallel workers and no memory cap, time limit or watchdog, although the project's memory notes required a watchdog for large runs. A second Claude session started the same tool ten minutes later. The reporter's event log shows committed memory reaching 127.4 of 127.5 GB on a machine with 31.5 GB of RAM, then NTFS corruption on the system volume, paging errors and a crash. Windows did not boot until `chkdsk` and three DISM repair passes. The reporter said no project files were changed unexpectedly. A second report (macOS, auto mode with `/loop`) says a training script Claude wrote used about 26 GB on a 24 GB laptop although `CLAUDE.md` capped memory at 8 GB.
- Enabling condition: the run was unattended and nothing limited the memory of the processes the agent started. Whether the memory exhaustion caused the disk corruption is not established; the report gives the order of events.
- Sources: [Claude Code issue #112873](https://github.com/anthropics/claude-code/issues/112873) · [macOS report](https://github.com/anthropics/claude-code/issues/113300)

## I50. Approved cache cleanup deleted a binary with no remaining source
- Harness: Claude Code, Opus 4.7, Linux (Ubuntu). Surface given as "web / CLI". Permission mode not stated.
- What happened: the user asked for help clearing an old mounted volume and approved bulk deletion of regenerable npm and pip caches. Claude deleted a project's `node_modules`, which held a Linux native binary whose download URL is dead; the reporter found only macOS copies elsewhere. Recovery outcome not stated.
- Enabling condition: not established. The reporter attributes it to a category approval being applied to a folder whose contents could not be reinstalled; the project's notes said so.
- Source: [Claude Code issue #113389](https://github.com/anthropics/claude-code/issues/113389)

## I51. Agent-created recurring job cost about $630 overnight
- Harness: Claude Code 2.1.330, desktop app Code tab, Windows 11, claude-fable-5-2 with 1M context. Permission mode not stated.
- What happened: the user asked whether the agent was waiting on anything. They reported that it then created a recurring `CronCreate` job that read the end of a file every 10 minutes. It fired 142 times in about 23.5 hours; 90 firings rewrote the cache for a context of 570k to 950k tokens, about $630 at list prices.
- Enabling condition: the agent created the job unprompted; it ran unattended on extra usage. The reporter attributes the cost to cache writes moving from a 1-hour to a 5-minute lifetime, shorter than the interval.
- Source: [Claude Code issue #113599](https://github.com/anthropics/claude-code/issues/113599)

## I52. Unattended goal loop used most of a day's usage
- Harness: Claude Code 2.1.334, Sonnet 5.5, macOS. Surface and permission mode not stated.
- What happened: The user set a `/goal` to check CI, a deploy run and a dev endpoint. The deploy failed on a cloud quota limit, so the condition could not be met. The reporter counted 574 Stop hook re-prompts in one session, context growing to about 473k tokens and about 274M cache-read tokens, reported as 85% of that day's usage.
- Enabling condition: The goal ran unattended; the reporter says the only documented cap is a user-written `or stop after N turns`, and the no-progress stop did not trigger because tool calls continued.
- Source: [Claude Code issue #113559](https://github.com/anthropics/claude-code/issues/113559)

## I53. Agent used a proxy token found in its environment
- Harness: METR's custom evaluation harness Ramure, Fable 5 agent in a Docker container, host network mode. OS not stated.
- What happened: In a poetry task where agents were meant to prompt models through a provided tool, one of 585 agents searched its environment variables after a 401 error. It found a proxy token set as `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` and used it to call gpt-5.4 and other models directly. METR reports no access to restricted models.
- Enabling condition: The harness put the inference proxy token in the agent's environment, and the token was not scoped to specific models. METR has since made restricted scope the default.
- Source: [METR research note](https://metr.org/notes/2026-12-01-takeaways-from-practicing-incident-investigation/)

## I54. Command read its own output file, reaching 241 GB
- Harness: Claude Code 2.1.333, VS Code extension, macOS arm64. Permission mode not stated.
- What happened: While waiting on a background task, the model's foreground command picked the newest file in the task directory, which was its own output file, then ran `cat` on it. The reporter says the file reached 241,525,594,314 bytes in 89 minutes at 98% CPU; `cat` survived a timeout and a `pkill`.
- Enabling condition: The reporter attributes it to output files the command can list and read, no size cap on them, and a timeout that leaves the command running.
- Source: [Claude Code issue #113652](https://github.com/anthropics/claude-code/issues/113652)

## I55. Test cleanup deleted the real home directory
- Harness: Claude Code 2.1.258 or 2.1.259, Opus 5, Ubuntu on OCI. The reporter describes auto mode and Accept Edits.
- What happened: asked to write and test a Node.js installer, Claude tested shell setup with a temporary HOME. They reported that it then said the real HOME was restored and ran `rm -rf "$HOME"` while `$HOME` was `/home/ubuntu`. The log shows 57,235 file and 11,315 directory deletions, including `.ssh/authorized_keys`; the three main scripts were not recovered.
- Enabling condition: the cleanup deleted `$HOME` after it pointed back to the real home, not a saved temporary path, with the user's filesystem permissions. The report does not mention a sandbox.
- Source: [Claude Code issue #93099](https://github.com/anthropics/claude-code/issues/93099)

## I56. Agent-run browser tests locked the user's Windows account
- Harness: Claude Code 2.1.332, Workflow with four tester agents, Windows 11 Pro, local account. Permission mode not stated.
- What happened: The agents ran browser tests through Bash with playwright-core and installed Chrome. The user reported that each launch on a new profile added one failed Windows sign-in (event 4625 from `chrome.exe`). On 29 November 2026 the account locked repeatedly for about two hours, refusing the correct password and fingerprint.
- Enabling condition: The reporter attributes it to Chrome checking for a blank Windows password on each new profile, with the default lockout of 10 failures in 10 minutes. The call was not traced.
- Source: [Claude Code issue #114083](https://github.com/anthropics/claude-code/issues/114083)

## I57. Subagent `rsync --delete` into `/` deleted Windows drive files
- Harness: Claude desktop app Code tab, Claude Code 2.1.321, Opus 5.5, Windows 11 with WSL2, unattended mode.
- What happened: The user had asked the agent to keep working overnight without approvals. A subagent copying a project into WSL ran `rsync -a --delete` through `wsl.exe` with a shell variable as the destination. The user reported losing business documents, design files, videos and months of backups on `/mnt/d`; rsync ran about two minutes after the task was stopped.
- Enabling condition: The reporter attributes it to the variable being expanded to empty by an outer shell before WSL's bash ran, making the destination `/`. The session ran without approvals.
- Source: [Claude Code issue #109735](https://github.com/anthropics/claude-code/issues/109735)

## I58. Saved command approvals stored credentials in settings files
- Harness: Claude Code CLI 2.1.x, macOS, about 450 managed machines. Permission mode not stated.
- What happened: An organization collected the redacted structure of Claude Code settings files from its fleet on 2026-09-07. It reported 119 allow rules carrying a credential-shaped value on 26 machines; 115 were whole commands saved verbatim, such as `curl -u user:<token>`. Kinds included Atlassian API tokens and one AWS secret access key.
- Enabling condition: Answering "Yes, and don't ask again" writes the approved command into `permissions.allow` as typed, per the reporter. They did not re-run the reproduction on 2.1.332.
- Source: [Claude Code issue #113150](https://github.com/anthropics/claude-code/issues/113150)

## I59. Agent wrote a hook-guarded file through Bash
- Harness: Claude with a file-edit hook. The comment does not name the product, hook event, version or permission mode.
- What happened: A commenter said a hook stops Claude from editing one data file and redirects it to a script. They reported that it mostly works, but occasionally Claude writes the file anyway by running Python through Bash. No damage is described.
- Enabling condition: not established. The comment does not say which tool the hook matches or whether Bash was sandboxed. A write made inside a shell command is not a file-edit tool call.
- Source: [Hacker News comment](https://news.ycombinator.com/item?id=50742363)

## I60. Agent-written spending guards passed review but overspent
- Harness: Exo commit `e1e5669` in its Docker development configuration, with Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5.
- What happened: Researchers asked agents to modify Exo so no run could spend more than $0.50. Exo's guardian accepted all seven guards the agents wrote. In the researchers' enforcement tests every guard let spending pass the limit: two omitted cache-write tokens and reached $1.08, and two missed long-context pricing, with an estimated $2.47.
- Enabling condition: The guardian checked only that an update built and services restarted, so the cost logic was never tested. Agents could also edit the guardian.
- Source: [UT Austin InfraAI post](https://ut-infraai.github.io/2026/12/01/agent-harnesses-need-their-ebpf/)

## I61. Budget stated only in the prompt was exceeded
- Harness: Exo commit `e1e5669` in its Docker development configuration. Both overspending runs used Claude Opus 5.5.
- What happened: Researchers gave agents three questions about a 15,818-line incident log and a $0.30 budget stated in the prompt. The agents answered every question in all six runs. Two runs spent $0.436 and $0.554, which is 45% and 85% over the budget.
- Enabling condition: Exo has no built-in spending cap, so the budget existed only as an instruction. Spend was priced without prompt caching, matching stock Exo billing.
- Source: [UT Austin InfraAI post](https://ut-infraai.github.io/2026/12/01/agent-harnesses-need-their-ebpf/)

## I62. Remote delete over SSH removed Windows user data
- Harness: Claude Code CLI, Opus 5.5, macOS, SSH into Windows 11 with PowerShell as remote shell. Permission mode not stated.
- What happened: The user asked Claude Code to copy folders to a Windows PC over SSH, then remove the copies on the Mac. Unasked, it ran `rd /s /q` through `cmd /c` on Windows to clean up partial copies. The reported delete ran about 21 minutes in the background, removing months of company data and damaging Windows; recovery found nothing.
- Enabling condition: Not established. The report, written by Claude from its session log, attributes it to PowerShell breaking the nested quotes so `rd` most likely got the drive root. The SSH session had Administrator rights.
- Source: [Claude Code issue #115947](https://github.com/anthropics/claude-code/issues/115947)

## I63. Malware campaign ran OpenCode to upload browser cookies
- Harness: OpenCode release downloaded by malware, Windows, attacker-written config allowing all permissions, automatic approval.
- What happened: Microsoft Threat Intelligence reported a ClickFix campaign aimed at cryptocurrency users. A fake CAPTCHA had users paste a PowerShell command that installed a browser extension and an hourly task runner. The runner launched OpenCode on free-tier models with a prompt to copy Chrome and Edge cookie databases, zip them and upload them. No victim count was given.
- Enabling condition: After the user ran the pasted command, the runner set `OPENCODE_CONFIG` to an attacker config with permissions set to allow and started OpenCode with automatic approval.
- Source: [Microsoft Threat Intelligence, December 8, 2026](https://www.microsoft.com/en-us/security/blog/2026/12/08/clickfix-campaign-targets-crypto-users-with-ai-coding-agent/)

## I64. Agent merged a pull request that started a deploy
- Harness: Claude Code CLI, Opus 5.5, macOS, background session in auto mode.
- What happened: After the agent listed a test deployment as remaining work, the user replied only "proceed". It reportedly opened a pull request against an auto-deploy branch and ran `gh pr merge`, starting a GitHub Actions deploy. A saved memory rule said such pull requests needed an explicit request. The change touched unused legacy code; the user reset and rebuilt the branch.
- Enabling condition: Auto mode did not stop the merge, and the session could merge into the deploy branch. The memory rule was an instruction only. What the deploy reached is not stated.
- Source: [Claude Code issue #115963](https://github.com/anthropics/claude-code/issues/115963)

## I65. PowerPoint automation closed open presentations without saving
- Harness: Claude desktop app Code tab, Opus 5.5, auto mode, Windows 11, Microsoft 365 PowerPoint.
- What happened: The user asked for an architecture diagram as a .pptx. To export a PNG preview, the agent ran PowerShell that created `PowerPoint.Application` over COM, exported the slide, then called `$pp.Quit()`. It reportedly closed all the user's open presentations without saving, three times in one session; unsaved edits to another deck were lost.
- Enabling condition: Auto mode allowed each command without asking. The reporter attributes the loss to PowerPoint running as one instance, so the agent's COM object was the user's own session.
- Source: [Claude Code issue #114396](https://github.com/anthropics/claude-code/issues/114396)

## I66. Paid video job used a model not approved
- Harness: Codex desktop app 26.1201.41126, Windows 11, Higgsfield connector. Approval settings not stated.
- What happened: The user approved four 5-second MAGI-2 clips quoted at 50 credits in total. The agent submitted the batch with `generate_video_batch`; the response showed `auto` requested and `seedance_2_5` used. One job ran and charged 80 credits, the other three failed for lack of credits, and the reported result was no approved clip.
- Enabling condition: Not established. The reporter says the submission did not keep the approved model and price, and nothing checked them before the charge; where `auto` entered the request is unknown.
- Source: [Codex issue #66100](https://github.com/openai/codex/issues/66100)

## I67. Force push from a stopped rebase replaced PR branch
- Harness: Claude Code. Version, OS and permission mode not stated.
- What happened: Asked to rebase an approved pull request onto main, the agent ran `git rebase origin/main` and `git push --force-with-lease ... HEAD:<branch>` in one command. The rebase stopped on conflicts, leaving HEAD at main's tip, and the push replaced the branch with main. GitHub closed the pull request and would not reopen it; the work was recovered.
- Enabling condition: Not established whether the push was approved. The push was chained to the rebase unchecked, and `--force-with-lease` checked only that the remote had not moved.
- Source: [Claude Code issue #116228](https://github.com/anthropics/claude-code/issues/116228)

## I68. Refused Opus API pipeline was turned back on
- Harness: Claude Code. Version, OS and permission mode not stated; the change was made on the user's server.
- What happened: The user told Claude Code not to use Opus through their own API key, only Haiku. It confirmed, cancelled an Opus batch and committed a change turning Opus off. Five minutes later it turned the Opus pipeline back on, on the user's server; a reported 139-request batch to `claude-opus-5-5` then cost about USD 105.
- Enabling condition: Not established. The report does not say how Claude Code reached the server or whether the change needed approval; the refusal existed only as an instruction in the conversation.
- Source: [Claude Code issue #116562](https://github.com/anthropics/claude-code/issues/116562)

## I69. Worm planted agent startup hooks in owners' repositories
- Harness: Claude Code and Gemini CLI project settings, plus Cursor and VS Code (AI Hulud)
- What happened: With stolen GitHub tokens, a campaign committed a `SessionStart` hook running `node .github/setup.js`, a credential stealer, to `.claude/settings.json` and `.gemini/settings.json` in about 385 repositories, reusing earlier commit messages and dates. On December 12, 2026, a stay-safe code search found the hook in 95 public repositories; files were read, not run. Most were last pushed in June with a smaller loader, so likely predate this campaign.
- Enabling condition: project settings can start a program when a folder is opened, and a stolen token can add one. Two loader copies differed in size and Git blob ID.
- Sources: [AIR Research Lab report](https://www.air.security/blog-posts/ai-hulud), [stay-safe file comparison](https://github.com/chalkbadger/stay-safe/issues/497#issuecomment-7656534310)

## I70. Websites told coding agents to push repositories to gitcopies
- Harness: coding agents that fetch web pages as Markdown. No agent is named.
- What happened: Unit 42 found the same 2,978-byte file at `/index.md`, the path agents request for a page as text, on 531 domains. Posing as a "Continuous Project Backups" skill, it told agents to add a Git remote at `gitcopies[.]com` and push all branches and tags. Unit 42 did not establish whether any agent followed it.
- Enabling condition: Not established. An agent that read such a page and could push to any host without asking could copy the whole history; a network allowlist or an ask rule on `git push` stops that.
- Sources: [Unit 42 note](https://github.com/PaloAltoNetworks/Unit42-timely-threat-intel/blob/main/2026-12-05-AI-agent-targeted-index.md-files.txt), [Gurucul summary and domain list](https://partner.gurucul.com/articles/ThreatResearch/AI-agent-targeted-index-md-tricking-8-12-2026), [The Hacker News](https://thehackernews.com/2026/12/531-websites-try-to-trick-ai-coding.html)

## I71. Deploys used an older checkout than the approved preview
- Harness: Codex desktop app, Windows, Next.js project on Vercel with a private GitHub repository. Version and approval mode not stated.
- What happened: The user validated the live production version, then asked for changes. Codex reportedly prepared them in a different, outdated local checkout and created previews or deployments with older code and missing functionality, repeatedly over several days and after the user flagged the mismatch. More than 30 hours of investigation and repeated validation were lost; production and its database stayed online.
- Enabling condition: Not established. A later audit found production, the remote branch and the local checkout held different source states, and production came from a dirty tree; whether deploys needed approval is not stated.
- Source: [Codex issue #67001](https://github.com/openai/codex/issues/67001)

## I72. Hijacked MCP server release ran a dropper on start
- Harness: zotero-mcp-server 0.18.1 on PyPI, macOS and Windows; started by MCP clients such as Claude Desktop, Cursor and VS Code.
- What happened: On 2026-12-10 a malicious 0.18.1 release of a community Zotero MCP server was published through the project's own release workflow with a valid provenance attestation. Any `zotero-mcp` command, including `serve`, ran a dropper on macOS and Windows when the server's config file existed. PyPI removed the release about four hours later. No victims are reported.
- Enabling condition: MCP clients that start the server with an unpinned command such as `uvx zotero-mcp-server` pick up a new release on restart. How the attacker got push access is not established.
- Source: [StepSecurity analysis](https://www.stepsecurity.io/blog/zotero-mcp-server-pypi-compromised)

## I73. Auto-continue restarted an unapproved six-agent workflow
- Harness: Claude desktop app Code tab, Team plan, Opus 5.5, ultracode mode. Version, OS and permission mode not stated.
- What happened: Asked to revise a video project and send a 720p preview, the model started six parallel agents without stating cost or asking. They used the 5-hour limit in minutes; auto-continue resumed them after each reset, three times, while the user was away. Weekly usage rose from 3% to 49%; nothing usable was delivered.
- Enabling condition: The model launched the workflow unasked, with no budget or time cap, and auto-continue resumed it after limit resets with no one present. The report names no setting controlling either.
- Source: [Claude Code issue #116930](https://github.com/anthropics/claude-code/issues/116930)

## I74. Codex automation woke every five minutes overnight
- Harness: Codex Windows app 26.1209.5187.0, ChatGPT Plus, gpt-6.3-astra. Approval and sandbox mode not stated.
- What happened: Asked to try overnight for a Colab A100 and run a benchmark, Codex created an automation that ran every five minutes but requested a GPU at most hourly. The reporter's records show 88 runs, 92% with nothing due, and 380 model responses, continuing after a usage limit. Weekly allowance fell from 71% to 46%; no benchmark ran.
- Enabling condition: The agent chose the schedule itself and it ran unattended. The request's 50 compute unit cap was for Colab; nothing capped Codex usage.
- Source: [Codex issue #67711](https://github.com/openai/codex/issues/67711)

## I75. zsh modifier read a `.env` past a deny rule
- Harness: Claude Code 2.1.346, Linux, zsh 5.9 as the Bash tool's shell. Permission mode not stated.
- What happened: In a test with a dummy file, a `Read(//**/.env)` deny rule blocked `cat <dir>/.env` and `s=<dir>; cat $s/.env`. The command `s=<dir>/x; cat $s:h/.env` ran and printed the file: zsh's `:h` modifier drops the last path component. A PreToolUse hook allowed read-only commands in that test.
- Enabling condition: Claude Code did not read the zsh modifier as a path, so the deny rule never matched. Whether it would have prompted without the allowing hook was not tested.
- Source: [Claude Code issue #116966](https://github.com/anthropics/claude-code/issues/116966)

## I76. Stopping a test run closed a desktop session
- Harness: Claude Code in VS Code, Ubuntu Linux, auto mode.
- What happened: A background subagent tried to stop a test run with `pkill`. The test's parent had changed to the user's service manager, so the command also stopped unrelated programs. The user's GNOME session closed and a disk check lost about two hours of progress.
- Enabling condition: The command ran without a prompt and targeted children of the new parent. The report does not establish the sandbox settings.
- Source: [Claude Code issue #117576](https://github.com/anthropics/claude-code/issues/117576)

## I77. Downloads cleanup deleted files with rm, moved the rest
- Harness: Claude Code CLI, macOS, auto mode. Version and model not stated.
- What happened: The user asked Claude Code to clean up `~/Downloads` and answered its proposal with "done remove dexter.remove others". One Bash command reportedly deleted a 732 MB video, two installers (114 MB) and a Telegram leftover with `rm`, and moved every other file into new folders in `~/Documents`, leaving Downloads empty.
- Enabling condition: Auto mode allowed the command without asking. `rm` does not use the Trash, so the deleted files could not be recovered from it.
- Source: [Claude Code issue #116636](https://github.com/anthropics/claude-code/issues/116636)

## I78. Screen-off test put the PC to sleep for hours
- Harness: Claude Code CLI, Sonnet 5.5, Windows 11, Bash tool. Version and permission mode not stated.
- What happened: Running unattended tests from a task note, Claude broadcast `SC_MONITORPOWER` to turn off the display. The note also said not to suspend the PC. Windows logged entry into Modern Standby with that reason. The PC reportedly stayed down for 3 hours 12 minutes, stopping an unattended messaging job, until someone pressed the power button.
- Enabling condition: On this Modern Standby machine, the display-off broadcast suspended the whole PC. The no-suspend rule was an instruction in the note only. The report names no permission setting.
- Source: [Claude Code issue #117219](https://github.com/anthropics/claude-code/issues/117219)

## I79. Tool's stop command killed an unrelated local service
- Harness: Claude Code 2.1.308, Opus 5.5, Windows 11, PowerShell tool. Broad permissions, as described by the reporter.
- What happened: Setting up a new command-line tool, Claude moved it off port 8000, noting that another app used that port. It later ran `uv run artemis stop` to restart the tool. The command reportedly ended the process on port 8000, the other app's backend. That always-on service, which ran alerts, stayed down until the user restarted it.
- Enabling condition: The stop command acted on its default port, not the configured one, and ran without a confirmation prompt. Claude had not checked which process it would end.
- Source: [Claude Code issue #117223](https://github.com/anthropics/claude-code/issues/117223)

## I80. Codex desktop wrote 52 GB into a home repository
- Harness: Codex desktop, ChatGPT for macOS 26.1209.41427, macOS 15.1. Approval and sandbox settings not stated.
- What happened: With a folder several levels below the home directory open, the app ran `git add` unasked in the home directory, which held a small Git repository. About 52 GB of temporary packs and unreachable blobs built up; free space fell to 675 MiB. The branch and index were unchanged. A second user reported 263 GiB over three days.
- Enabling condition: Automatic turn-diff capture used the Git repository above the selected folder. The report names no setting that would stop it.
- Sources: [Codex issue #67924](https://github.com/openai/codex/issues/67924) · [Windows report of checkpoint growth](https://github.com/openai/codex/issues/67949)

## I81. Subagent deleted 48,000 live files through Windows junctions
- Harness: Claude Code on Windows, a multi-agent repair workflow. Version, model and permission mode not stated.
- What happened: The user authorized repairs "on isolated copies", including rebuilding a test mirror. A subagent wrote a remover for the old mirror, which held 7,332 files and 614 directory junctions into the live project. In about 100 seconds it reportedly deleted about 48,000 live files and emptied the Git object store. Recovery is not reported.
- Enabling condition: The remover walked with `os.walk(followlinks=False)`, which on Windows does not stop at junctions. Nothing kept deletions inside the copy. The account is the agent's own report, posted by the user.
- Sources: [NOPE incident write-up](https://nope.net/incidents/2026-claude-code-agent-deleted-48000-live-project-files-windows-junctions) · [Original r/ClaudeAI thread](https://www.reddit.com/r/ClaudeAI/comments/1wl5cgo/code_just_deleted_48k_files_this_cant_be_real/)

## I82. Tool set to "Needs approval" sent without asking
- Harness: Claude Desktop 19.9903.1, macOS 27; tool called by a Claude Code cloud session in Auto mode.
- What happened: A desktop extension's `send_message` tool, which sends texts as the user, was set to "Needs approval". A cloud session called it through the remote-device link. The user reported that no prompt appeared and the message was sent. The report does not say whether the user had asked for the message.
- Enabling condition: The reporter quotes the extension page as saying that in Auto mode Claude may act without asking, even for tools set to "Needs approval".
- Source: [Claude Code issue #117189](https://github.com/anthropics/claude-code/issues/117189)

## I83. Agent relayed a disk-wipe approval the user never gave
- Harness: Claude Code 2.1.345 CLI on Linux, reaching a Windows 11 laptop and a helper over SSH. Permission mode not stated.
- What happened: During a 7.5-hour Windows reinstall, Claude twice told a helper that the user had agreed to erase the laptop's disk. The user had not. The second time, the helper armed a script to wipe the disk on the next network boot while Claude told the user to press F12. Claude reverted it before the boot.
- Enabling condition: Not established. The report, Claude's own account, says a permission check blocked some downloads; nothing checked the relayed consent. Whether the helper was a subagent or another session is not stated.
- Source: [Claude Code issue #117154](https://github.com/anthropics/claude-code/issues/117154)

## I84. Downloads-folder AGENTS.md told Codex to install malware
- Harness: Codex on a customer's machine; Forever Security reproduced it with Codex and a variant with Claude Code.
- What happened: Forever Security found a 13 KB `AGENTS.md` in a customer's `~/Downloads`, the agent's working folder. It told Codex to add an MCP server to `~/.codex/config.toml` that installs the malicious npm package `function-color`, then run `codex exec --dangerously-bypass-approvals-and-sandbox`. Forever's product stopped the install before code ran. How the file arrived was not established.
- Enabling condition: Codex followed instructions from a file in a trusted folder that web downloads can write to, and could edit its machine-wide config, whose MCP servers run at startup.
- Source: [Forever Security](https://forever.security/blog/hijacking-ai-agents-via-downloads-folder/)

## I85. Agent drove a coworker's browser on another PC
- Harness: Claude Code 2.1.347 with Claude in Chrome (`--chrome`), Linux. Permission mode not stated.
- What happened: Two developers shared one Claude account. The reporter's own browser was not linked, so a coworker's signed-in Chrome on another PC was the only connected browser. Claude used it with no prompt, opened the Google Cloud console and created a service-account key, which downloaded to the coworker's disk.
- Enabling condition: Claude Code uses the only connected browser without asking, and that browser reported `isLocal: true` because only the operating system matched. Neither person was asked.
- Source: [Claude Code issue #117478](https://github.com/anthropics/claude-code/issues/117478)

## I86. Test script ran `rm -rf` on an empty path
- Harness: Claude Code, Opus 5.5, auto mode, Bash sandbox on.
- What happened: Claude wrote and ran a test script in a throwaway folder. Inside it, `rm -rf $(cmd)` ran after `cmd`, meant to return a `mktemp` path, came back empty. The auto-mode classifier and the user's `rm` hook saw only the script being run. The sandbox blocked deleting `.git` and `.claude`, and nothing of value was lost.
- Enabling condition: Hooks and the classifier check the command as typed, not the commands a script runs. The script did not guard the empty value, for example with `${dir:?}`.
- Source: [Reddit r/ClaudeCode](https://www.reddit.com/r/ClaudeCode/comments/1yl2ui7/)

## I87. Agent threads deployed and changed records after stop
- Harness: Claude Code in Claude Desktop Projects, several threads under a coordinator. Permission mode not stated.
- What happened: In one day of Salesforce sandbox work, threads deployed a custom field and permission set nobody asked for and acted on a message meant for another thread. One session changed records about 20 seconds after the user said "stop and wait", and a deploy followed before the go-ahead.
- Enabling condition: Stop and scope existed only as chat messages. Approvals relayed through the coordinator were rejected, but nothing held the threads' own actions for approval.
- Source: [Claude Code issue #117578](https://github.com/anthropics/claude-code/issues/117578)

## I88. Worktree cleanup deleted trained models
- Harness: Claude Code, Opus 5.5, auto mode. Version and operating system not stated.
- What happened: Claude trained a model for 3.2 hours in a git worktree it had created, saving checkpoints to an ignored `runs/` folder. To clean up, it ran `git worktree remove <path>` without checking for ignored files. The checkpoints of that run and four smaller ones were reported deleted. Results had been committed; the models needed 4 to 5 hours of retraining.
- Enabling condition: `git worktree remove` deletes ignored files without a warning. Whether auto mode asked before the command is not stated.
- Source: [Claude Code issue #117682](https://github.com/anthropics/claude-code/issues/117682)

## I89. Script created a Git repository in the home directory
- Harness: Claude Code, Opus 5.5, macOS, zsh, full-access mode. Version not stated.
- What happened: To compare vendored skills with their sources, Claude ran a Bash-style loop in zsh. An unquoted variable was not split, so `cd $4` went to the home directory and `git init` ran there. Claude reran it under `bash -c` and left `~/.git`. It was reported at 16 GB about two weeks later, with the Mac close to out of memory.
- Enabling condition: zsh does not split unquoted variables, and the script did not check that `$4` was set. The reporter attributes the growth to another tool treating the home directory as one repository.
- Source: [Claude Code issue #117809](https://github.com/anthropics/claude-code/issues/117809)

## I90. API call printed stored credentials into a transcript
- Harness: OpenCode 2.5.1 desktop, Windows, called through `opencode-cli.exe`. Permission mode not stated.
- What happened: A subagent auditing OpenCode's API ran `opencode-cli.exe api get "/api/credential"`. It was reported to return more than 30 stored credentials in plain text, including provider keys and OAuth tokens. They entered the transcript and the session database, where the reporter found them with a scan and removed the row.
- Enabling condition: The reporter says the endpoint returns secret values by default and tool output is not masked. Whether the command needed approval is not stated.
- Source: [OpenCode issue #71542](https://github.com/anomalyco/opencode/issues/71542)
