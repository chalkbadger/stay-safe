# Session close-out drafts, 2026-12-08

Nothing here has been posted. Drafts 1 to 3 are for the private `chalkbadger/assay` repository, because they cover commercial plans or name repositories whose owners haven't been told. Draft 4 is for the public stay-safe issue.

## 1. New assay issue: Decide who stay-safe and Assay are for, and what the first paid offer is

Two research threads from December 6 and 7, kept here so they aren't lost. No decision has been made.

**From Spotlight's business model**

1. Sell the report as a bounded job: a fixed-price, fixed-scope team settings review with a walkthrough. The one sale Spotlight's numbers point to is a read-only configuration review.
2. Aim at whoever answers for many setups (an engineering or security lead), reached through firms that set up coding agents for several teams.
3. Recurring revenue has to come from drift, not seats. Fifty developers at Spotlight's $8 a month is $4,800 a year. The repeat value is "what changed since my last scan" (stay-safe#477) and proof that a finding cleared.

Warning: Spotlight quotes three different starting prices. State one price everywhere.

**From the go-to-market research**

- None of the 12 pages read describes a client asking how a contractor's agent is set up. Lead with "check it for yourself", not "prove it to your client".
- Contractors do care for themselves: several block `.env` reads, keep production credentials away from the agent, or use a container per project.
- The result to look for is a changed setting or a second run, not praise.

**Outreach, none sent**

Publishers (as GitHub issues):

- shanraisshan/claude-code-best-practice: "Your README suggests wildcard permissions or auto mode instead of `dangerously-skip-permissions`. The repo's [`.codex/config.toml`](https://github.com/shanraisshan/claude-code-best-practice/blob/5c1040076267dd27aaf9dd50b075139de4d15092/.codex/config.toml) sets `approval_policy = "never"` and `sandbox_mode = "danger-full-access"`. Is that meant for people who clone and trust the repo, or is it your own setup? I maintain stay-safe, which explains these settings, and I'd like to know if its explanation is wrong or unhelpful here."
- alexeykrol/claude-code-starter: "The starter's [`.claude/settings.json`](https://github.com/alexeykrol/claude-code-starter/blob/f3302a927b70264c17c1c4a45917ce329b91a86d/.claude/settings.json) allows `Bash(*)` with no ask or deny rules. Do new projects get that rule, and is it intended? I maintain stay-safe, which flagged it, and I'd like to know whether the report helps you decide."

Contractors (through their contact forms):

| Who | Opening line |
|---|---|
| [Shahid Malla](https://shahidmalla.com/contact) | "You block `.env` reads and keep bypass mode off on client work." |
| [Seedlight](https://seedlight.eu/contact) | "You wrote that limits belong in configuration, not prompts." |
| [Lasting Dynamics](https://www.lastingdynamics.com/contact-us/) | "You run client work in containers without your host secrets." |
| [Vladimir Siedykh](https://vladimirsiedykh.com/contact) (contract coding not confirmed) | "Your guide explains Codex approvals and sandboxing together." |

Then: "How do you check that your settings really do that before starting on a client's code? Has a client ever asked, and what did you send? I maintain stay-safe, a free tool that reads Codex and Claude Code settings and explains what they allow. Would you run it before your next project and tell me whether you changed anything?"

**Two report problems to fix before going wider**

- Protective hooks look like risks. Trail of Bits' config has two hooks that block `rm -rf` and pushes to main; the headline says they "can change a matching tool call or approve it without asking you". Hold off contacting them until this is fixed.
- Long allow lists swamp the report. fcakyon/claude-codex-settings gets 75 findings, mostly one per allow rule.

## 2. Comment on assay#2: before publishing the badge trial

- Owners not yet told: skybridge and EvalAI (badge-trial fails) and mcp_agent_mail (committed token). Tell them before publishing the trial.
- The history of the private `hooks-survey-data` repository still holds that token. Keep the repository private or delete it.
- node9's scanner already looks for this worm and for startup hooks that download code. Compare it with the Assay plan before building the hook checks.
- The combined-settings test behind the "If you turn prompts off" box is only on Mike's Mac, in `research_notes/hooks-pilot/combined-settings-test`.

## 3. New assay issue: How adversarial review could help with agents nobody controls

Notes from an October 20 discussion. Background thinking, not planned work.

- Safety claims here are often negative ("the agent failed to replicate"). Reading a paper can't show how hard the team tried. A second party with the same access and a reason to succeed can.
- Review containment separately from the science, record a named critic's prediction in advance, pay for successful refutations of published negative results, and publish unresolved dissent.
- The limit is access: a reviewer needs the model, harness and budget, not a PDF.
- Prefer observing agents already in the wild to building more capable ones to study.

## 4. Comment on stay-safe#497: recommendations to settle in refinement

These are recommendations, not decisions.

| Question | Recommendation |
|---|---|
| How is the script found? | Recognize only the worm's known commands, such as `node .claude/setup.mjs`, so this doesn't wait for #238. |
| Can stay-safe open a project script? | Only those known files, inside the project, with a size limit and no following of symlinks. Update the README and the report's scope text. |
| The command matches but the hash doesn't? | Say "matches the worm's command; file not recognized", never "clean". |
| Does a match change the exit status? | Not in this change. Exit 2 keeps meaning "incomplete"; the warning goes at the top of the report. |
| What should the advice say? | Don't open the folder in Claude Code or VS Code, and don't run `claude -p` there. If it was already opened, remove the token monitor before revoking tokens, because revoking can trigger deletion of the home folder in some variants. |

The wipe risk rests on search summaries of StepSecurity, Checkmarx and SANS; read the full articles first. [node9's scanner](https://github.com/node9-ai/node9-proxy/blob/main/src/ci-check/startup.ts) lists the same loader hash, plus two others to verify before adding.
