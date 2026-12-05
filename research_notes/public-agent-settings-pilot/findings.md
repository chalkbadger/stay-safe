# What popular repositories bring into a coding-agent session

**Internal research brief · December 7, 2026**

Of the first 1,000 popular public repositories in the ranking, **73** shipped at least one of the three root settings files studied. **41** configured a program that a coding agent could launch. **21** configured a command on Claude Code’s session-start event. Cloning downloads the settings. Using an agent in the checkout is a separate decision.

To understand the settings themselves, we continued down the same ranking until **100 repositories with settings** had been identified. That took 1,596 repositories. We ran stay-safe on all **111 eligible files**. Nothing from the sampled repositories was executed or contacted.

## What the files declared

| Repository contains | First 1,000 popular repos | 100 repos with settings |
|---|---:|---:|
| Any of the three settings files | 73 | 100 |
| Claude shared project settings | 65 | 91 |
| Committed Claude local settings | 4 | 5 |
| Codex project settings | 12 | 15 |
| Any supported program launch | 41 | 57 |
| Command hook | 39 | 54 |
| Command on session start | 21 | 27 |
| Command after tool use | 20 | 27 |
| Command before tool use | 14 | 20 |
| Command on stop | 12 | 15 |
| Claude status-line command | 4 | 5 |
| Codex stdio MCP server configured to launch a command | 4 | 5 |
| Nonempty Claude tool allow list | 24 | 32 |
| Claude Bash allow rule | 22 | 29 |
| Claude rule covering every Bash command | 2 | 2 |
| Codex sandbox set to full access | 1 | 1 |
| Claude project or local default mode set to bypassPermissions | 0 | 0 |

Rows and columns overlap. The second column of counts includes the 73 eligible repositories from the first 1,000. The first 100 repositories alone had nine eligible files in nine repositories, three with a configured program and four with Bash allow rules. Using both agents was common enough to matter for counting. Ten of the 100 eligible repositories supplied both Claude and Codex settings.

## What someone opening a checkout should know

**The same checkout behaves differently in an interactive Claude session and in automation.** In an interactive session, Claude holds settings-file hooks until the folder or an applicable parent is trusted. In print mode (`-p`) and SDK sessions, Claude treats the folder as trusted without showing the dialog. In Codex, project config loads only for trusted projects and non-managed hooks also have their own review requirement. These distinctions apply before inferring what will happen on a developer's machine. See [Claude hook trust](https://code.claude.com/docs/en/hooks#workspace-trust), [Codex config precedence](https://developers.openai.com/codex/config-basic/) and [Codex hooks](https://developers.openai.com/codex/hooks/).

**Trigger details often tell a more useful story than a warning count.** Of the 27 repositories with a session-start command, 22 had at least one group without a restrictive matcher and eight had at least one restricted group. Some had both. Of the 27 with an after-tool command, 22 had at least one group naming only editing tools. That is a sensible point for a formatter or check. The trigger cannot establish the script's purpose. In 41 of the 54 hook-bearing repositories, a hook command referenced a recognizable project path. Changing the referenced script could therefore matter even if the settings file stayed unchanged. The study did not inspect script bodies. See [Claude hook matchers](https://code.claude.com/docs/en/hooks#matcher-patterns).

**Most Bash allow lists named specific commands.** Of 29 repositories with a Bash allow rule, two included a rule covering all Bash commands. Eight of the 29 also supplied ask or deny rules in the same file. One of the two broad cases also listed 22 Bash ask rules. Claude checks matching deny and ask rules before allow rules. Conversely, read-only commands can already run without a prompt. Four repositories explicitly allowed the exact command `git status`. Counting every such entry as a newly removed safeguard would overstate the effect. See [Claude permission rules](https://code.claude.com/docs/en/permissions).

| Explicit words in Bash allow rules | Repositories out of 100 with settings |
|---|---:|
| git | 15 |
| gh | 10 |
| pnpm | 7 |
| git log | 10 |
| git status | 7 |
| git diff | 6 |
| git add | 5 |
| pnpm test | 5 |
| git commit | 3 |

A `git log` row includes rules beginning with those two words and can include additional constraints. The table omits paths and arguments. Four repositories explicitly named both `git log` and a Git staging or commit command. Stay-safe recognizes these as Git rules but its shareable evidence withholds the subcommand. This is a useful privacy constraint to test against the user’s need to distinguish reading history from changing it.

**We checked the broadest declarations in context.** One Codex project file paired `danger-full-access` with `approval_policy = "never"`. That file contained no comment explaining the choice. The file cannot establish whether the intended environment was a disposable container, whether organization policy overrode it, or whether anyone used it. We found zero Claude files requesting `permissions.defaultMode = bypassPermissions` or `auto`. Anthropic documents that neither value applies from project or project-local settings, with the bypass restriction introduced in v2.1.257. The quoted GitHub-wide text-match estimates were not used as evidence. See [Claude settings and precedence](https://code.claude.com/docs/en/settings) and [Codex configuration](https://developers.openai.com/codex/config-basic/).

## What to change in stay-safe

1. **Tell the user when a startup hook can run.** In this checkout, the selected-file JSON findings for all 27 Claude session-start cases identified the event, but none of the hook explanations distinguished interactive trust from print-mode or SDK trust. A synthetic Markdown check showed the same omission in the finding. This matters to anyone automating reviews over unfamiliar checkouts. Lead with the trigger, the trust condition and what to inspect before running the agent.
2. **Separate “the setting was omitted” from “we couldn’t interpret a setting you supplied.”** All 111 files parsed and none crashed stay-safe. The CLI returned status 2 for 110 files and status 0 for one. In 43 files the only reported gaps were omitted mode or policy fields. The other 67 incomplete files had at least one additional gap. Keep the gaps visible and preserve the exit status. Distinguishing the reasons would help a user decide which file to open.
3. **Give unsupported approvals a useful next step.** Eighteen repositories had a Claude allow list containing tools outside the reader's coverage. Eight named WebSearch, seven named MCP tools and five named skills. One of the hand-checked files contained 18 MCP allow entries, and stay-safe emitted a generic unsupported-allow gap. Naming recognized tool families and counts could tell the reader what to review without exposing server names or arguments.

The fixed 12-file desk check covered both agents. The separate structured reading agreed with the tool on the four audited measures across all 111 files. Six synthetic regression cases reproduce common shapes and passed on the scanned checkout. They do not test agent runtime behavior.

**Recommendation.** Use the startup finding for the next user test. Give someone a report and ask what happens on clone, on interactive launch and in an unattended review. If they can identify which step deserves inspection, the report has done its job. A subsequent larger prevalence study should keep the repository denominator. Risk-selected examples belong in a separate, anonymized analysis. No repo was publicly named, no maintainer contact was made and no live exposure was established.
