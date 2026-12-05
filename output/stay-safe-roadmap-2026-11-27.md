# Stay-safe roadmap and Claude Code launch plan

November 27, 2026 · 77 open issues · 6 open pull requests · Latest public release **v0.3.0** · All seven checks passed on **83c68e9**. [Release](https://github.com/chalkbadger/stay-safe/releases/tag/v0.3.0) · [Main CI](https://github.com/chalkbadger/stay-safe/actions/runs/46065975977)

**Recommendation.** Publish the next 0.3.x with the private SARIF export and Claude helpers already merged. In parallel, start the independent challenge round and build discovery of Claude’s project-local approvals. Use the release and outreach work already completed. A broader Claude launch should answer a reader’s first question when they run the advertised command in their repository. Which permissions have I already saved here?

## 1. Repository roadmap

| Order | Work | Evidence that completes it |
|---|---|---|
| Now | Refresh [#215](https://github.com/chalkbadger/stay-safe/issues/215). The first release exists, the maintainer outreach material is ready, and the main-push CI and badge were verified. Confirm the tracker is pinned. Review and send the five prepared maintainer messages when ready. | Link the release and CI records. Four messages have a recorded tool run, and the Snyk message uses a saved synthetic example. The tracker records the drafts as unsent. [Outreach status](https://github.com/chalkbadger/stay-safe/issues/215) · [CI and badge proof](https://github.com/chalkbadger/stay-safe/issues/210#issuecomment-7198403823) |
| Now, in parallel | Start [#214](https://github.com/chalkbadger/stay-safe/issues/214). Also recruit for the [#43](https://github.com/chalkbadger/stay-safe/issues/43) usability round. | The challenge index records a substantive answer for each of three verified independent people. It currently records **0/3**. The usability round records three people’s experience running and interpreting the checker. A feedback session alone satisfies no challenge criterion. [Challenge index](https://github.com/chalkbadger/stay-safe/issues/211#issuecomment-7147613949) |
| Next release | Cut a new 0.3.x from tested main. Include [#204](https://github.com/chalkbadger/stay-safe/issues/204) (merged in [#219](https://github.com/chalkbadger/stay-safe/pull/219)) and the nine Claude helper settings. Update the tag, package, README pins and release notes together. | A clean install from the published package emits private SARIF, reports a synthetic Claude helper, and identifies the correct release revision. Compare with the source ZIP. Current v0.3.0 includes project hooks and predates the export and helpers. [Tag comparison](https://github.com/chalkbadger/stay-safe/compare/v0.3.0...83c68e949842c8410d3262908c8a0545d4b048b1) |
| Public launch under the written checklist | Finish [#206](https://github.com/chalkbadger/stay-safe/issues/206). Decide the opt-in repository location behavior, attribute the finding to the selected tracked file and line, and provide stable identity across uploads. | One synthetic file, two uploads, the same GitHub alert ID and the intended line. Keep private paths withheld for ordinary exports. Record the result with the release, challenge count and pin in [#215](https://github.com/chalkbadger/stay-safe/issues/215). [Existing proposal](https://github.com/chalkbadger/stay-safe/issues/206#issuecomment-7147925386) |
| Codex correctness | Prioritize [#243](https://github.com/chalkbadger/stay-safe/pull/243) and [#179](https://github.com/chalkbadger/stay-safe/pull/179). The former can restore a missing environment finding. The latter addresses invalid server configuration presented as active. Check the reverse transport case in [#186](https://github.com/chalkbadger/stay-safe/issues/186) and the invalid-value cases [#182](https://github.com/chalkbadger/stay-safe/issues/182) and [#183](https://github.com/chalkbadger/stay-safe/issues/183) against current main. | The current Codex pin supports the interpretation, the affected case changes, a valid sibling/control retains its result, and the latest PR head passes CI. |
| Next product milestone | Start [#235](https://github.com/chalkbadger/stay-safe/issues/235) with the first-run prompt-submit hook. Then compare two selected snapshots of a credential-bound HTTP MCP server when only the origin changes. | First deliver a warning that says what data the hook receives and an edit that clears it. Before the second delivery, settle what comparison data stays local and how to delete it. Verify no recipient or credential-reference names escape in shared output. |

**Tracker cleanup.** Four open issues have the literal `tracking` label. [#215](https://github.com/chalkbadger/stay-safe/issues/215) owns launch. [#205](https://github.com/chalkbadger/stay-safe/issues/205) has delivered the companion example and now collects reader questions. [#101](https://github.com/chalkbadger/stay-safe/issues/101) still orders the old PyPI release, rule index and feedback round. The first two are closed, and [#43](https://github.com/chalkbadger/stay-safe/issues/43) remains. [#81](https://github.com/chalkbadger/stay-safe/issues/81) records a walkthrough and its follow-ups. Keep [#163](https://github.com/chalkbadger/stay-safe/issues/163) and [#235](https://github.com/chalkbadger/stay-safe/issues/235) visible alongside those four as the Claude and exposure milestones. [#115](https://github.com/chalkbadger/stay-safe/issues/115) organizes Codex correctness checks. [#109](https://github.com/chalkbadger/stay-safe/issues/109) preserves the bounty history with cash awards closed.

**Close the loop on delivered issues.** Match [#203](https://github.com/chalkbadger/stay-safe/issues/203), [#208](https://github.com/chalkbadger/stay-safe/issues/208), [#210](https://github.com/chalkbadger/stay-safe/issues/210), [#212](https://github.com/chalkbadger/stay-safe/issues/212) and [#213](https://github.com/chalkbadger/stay-safe/issues/213) to the pairing, sample report, push CI, four outreach runs and challenge link already recorded. For [#49](https://github.com/chalkbadger/stay-safe/issues/49) and [#82](https://github.com/chalkbadger/stay-safe/issues/82), check any remaining installation or reader acceptance evidence. Keep [#200](https://github.com/chalkbadger/stay-safe/issues/200)–[#202](https://github.com/chalkbadger/stay-safe/issues/202) parked until the companion example produces a reader question worth addressing. [Companion pilot](https://github.com/chalkbadger/stay-safe/issues/205) · [Old delivery index](https://github.com/chalkbadger/stay-safe/issues/101)

### All open PRs

| PR | Current state | Next action |
|---|---|---|
| [#248](https://github.com/chalkbadger/stay-safe/pull/248) · OpenCode incident I37 | Ready for review, mergeable, seven checks passed. No submitted review. | Review the incident attribution. Independent of the release work. |
| [#243](https://github.com/chalkbadger/stay-safe/pull/243) · shell environment / [#244](https://github.com/chalkbadger/stay-safe/issues/244) | Open, merge blocked. The head workflow reports `action_required` and ran zero jobs. The PR now links its issue. | Check the outstanding reader wording and regression case, authorize the reviewed revision’s workflow as appropriate, then review the tested head. [Run](https://github.com/chalkbadger/stay-safe/actions/runs/46044359536) |
| [#179](https://github.com/chalkbadger/stay-safe/pull/179) · incompatible MCP fields / [#172](https://github.com/chalkbadger/stay-safe/issues/172) | Draft with merge conflicts. The recorded head passed CI against an older base. | Rebase first among the drafts. Retest valid controls and rejected configurations at the current pin. Coordinate [#186](https://github.com/chalkbadger/stay-safe/issues/186), which covers the other direction. |
| [#177](https://github.com/chalkbadger/stay-safe/pull/177) · sibling rules files / [#176](https://github.com/chalkbadger/stay-safe/issues/176) | Draft with merge conflicts. Previous head passed. | Retain regular-file, directory and symlink controls on current main. |
| [#178](https://github.com/chalkbadger/stay-safe/pull/178) · empty App links / [#175](https://github.com/chalkbadger/stay-safe/issues/175) | Draft with merge conflicts. Previous head passed. | Check the empty-map warning against current main, then rebase if still needed. |
| [#180](https://github.com/chalkbadger/stay-safe/pull/180) · non-Unicode Codex home / [#174](https://github.com/chalkbadger/stay-safe/issues/174) | Draft with merge conflicts. Previous head passed. | Recover after the higher-impact report corrections. Preserve its valid native-path controls. |

## 2. Claude Code launch and parity

**Available today.** The released command is `uvx --python 3.11 stay-safe@0.3.0 --agent claude` on Unix. It reads user settings and shared project settings, supports explicit file snapshots, and reports permission mode, Bash and WebFetch allowances, basic sandbox settings and hooks. Terminal, Markdown, saved HTML and JSON are available. The report links settings to advice and supporting evidence. [Release scope](https://github.com/chalkbadger/stay-safe/releases/tag/v0.3.0) · [Release meanings](https://github.com/chalkbadger/stay-safe/blob/v0.3.0/harnesses/claude-code.md)

**Merged since release.** Main adds `apiKeyHelper`, `awsAuthRefresh`, `awsCredentialExport`, `gcpAuthRefresh`, `otelHeadersHelper`, `statusLine`, `fileSuggestion`, `processWrapper` and `sshHostCommands`. It accounts for the source and timing where applicable, including project values ignored for user/managed-only settings. Private SARIF covers both harnesses. There are no open Claude implementation PRs. [Current meanings](https://github.com/chalkbadger/stay-safe/blob/83c68e949842c8410d3262908c8a0545d4b048b1/harnesses/claude-code.md) · [Output formats](https://github.com/chalkbadger/stay-safe/blob/83c68e949842c8410d3262908c8a0545d4b048b1/docs/usage.md#export-findings-as-sarif)

### What the checker actually printed

These are runs of the release-tag and main checker source, using synthetic settings in disposable homes and projects. They exercised the CLI on macOS without starting either agent, any configured program or a service. A control selected default permissions and explicitly enabled sandboxing with sandboxed Bash auto-approval set to false. The figures below count findings and inspection gaps. The scope text still names general exclusions when the gap count is zero.

| Fixture | v0.3.0 | Main at 83c68e9 |
|---|---|---|
| Control | 0 findings, 0 gaps, exit 0 | Same |
| Command hook only in shared project settings | 1 program finding, 0 gaps, exit 0 | Same |
| User `statusLine` command | 0 findings, 1 unsupported-setting gap, exit 2 | 1 program finding, 0 gaps, exit 0 |
| Broad Bash approval only in project-local settings, ordinary discovery in a Git repo | 0 findings, 0 gaps, exit 0 | Same |
| Same local file explicitly selected | 1 saved-approval finding, 0 gaps, exit 0 | Same |
| Stdio server only in project `.mcp.json` alongside the control user settings | 0 findings, 0 gaps, exit 0 | Same |
| Enabled plugin in user settings | 0 findings, 1 unsupported-setting gap, exit 2 | Same |
| Identical Bash allow and deny rules in one file | 1 saved-approval finding, 1 unchecked deny-match gap, exit 2 | Same |

A further check reproduced [#226](https://github.com/chalkbadger/stay-safe/issues/226) on main. With a lower-priority invalid `disableAllHooks` and project value `true`, Markdown tells the reader hooks are treated as on and also lists the hook as turned off. A string-valued `async` still produced an approval-capable hook finding with zero gaps. An empty HTTP hook allowlist still produced a conditional network finding with zero gaps. Settle the pinned behavior for those cases before promoting the hook checker. [Hook follow-up](https://github.com/chalkbadger/stay-safe/issues/226)

### Delivery plan

| Milestone | Work | Acceptance |
|---|---|---|
| 1. Publish the current checker | Release the merged helper work. Update README, package summary and product introduction to say which Claude files are read. Link a complete Claude sample and the Claude meanings from shared rule records. Fix the generic unsupported-setting advice that still cites helpers now covered. | A new reader can install the tagged version, run it in a synthetic repo and trace one hook or helper from its source to its action and evidence. Check terminal, Markdown, HTML, JSON and SARIF for withheld commands and values. [README](https://github.com/chalkbadger/stay-safe/blob/83c68e949842c8410d3262908c8a0545d4b048b1/README.md) · [Rule index](https://github.com/chalkbadger/stay-safe/blob/83c68e949842c8410d3262908c8a0545d4b048b1/docs/rules.md) · [Package metadata](https://github.com/chalkbadger/stay-safe/blob/83c68e949842c8410d3262908c8a0545d4b048b1/pyproject.toml) |
| 2. Promote Claude as a checker of saved project permissions | Under [#163](https://github.com/chalkbadger/stay-safe/issues/163), split out discovery of `.claude/settings.local.json` and add source attribution and precedence for supported settings. Resolve [#226](https://github.com/chalkbadger/stay-safe/issues/226), reuse the comparisons in [#166](https://github.com/chalkbadger/stay-safe/issues/166), and make an existing unsupported project MCP file visible as a gap until its reader lands. | A local-only saved approval appears in a plain run from the repo root and a subdirectory. Cover linked worktree and file-location exceptions against the pinned docs. Test conflicting user/project/local values and exact allow/ask/deny examples. Unknown or unreadable sources get a specific limitation. Repeated explicit files stay independent. [#80](https://github.com/chalkbadger/stay-safe/issues/80) separately answers whether the local file could be committed. [Claude settings locations](https://code.claude.com/docs/en/settings) |
| 3. Bring the principal Codex questions to Claude | Read project `.mcp.json` and distinguish configured stdio commands and remote endpoints, env/header value presence, and the settings that enable or restrict servers. Expand supported permission patterns and sandbox file/network controls. Add managed-file discovery or accurate policy-source gaps within the file-only contract. | A fixture shows what can start, what can be contacted, which rule or layer controls it, and what remains unknown. Use enabled/disabled, matched/unmatched, overridden and malformed controls. Protect account and credential files. A configured server establishes no live connection. [Codex comparison](https://github.com/chalkbadger/stay-safe/blob/83c68e949842c8410d3262908c8a0545d4b048b1/harnesses/codex.md) · [Claude MCP reference](https://code.claude.com/docs/en/mcp) |
| 4. Extend hooks and maintain the answers | [#246](https://github.com/chalkbadger/stay-safe/issues/246) handles plugin hooks once project-specific installation identity and inspected cache/source are settled. Put script identification [#238](https://github.com/chalkbadger/stay-safe/issues/238) before change history [#239](https://github.com/chalkbadger/stay-safe/issues/239). Record what remains unchecked in skills/subagents. Add a Claude documentation/version review process comparable to Codex’s. | Tie a plugin hook to an applicable local record, keep private details out of exports, and name ambiguous cases. Require a reliable script identity and an explicit private baseline before promising change detection. Refresh pinned evidence and rerun fixtures when relevant upstream behavior changes. [Plugin scope decision](https://github.com/chalkbadger/stay-safe/issues/246#issuecomment-7218428199) · [Codex update process](https://github.com/chalkbadger/stay-safe/blob/83c68e949842c8410d3262908c8a0545d4b048b1/docs/codex-update-process.md) |

**Launch decision.** The current feature set supports a release advertised as checking Claude user and shared project settings. I would require milestone 2 before promoting saved Claude permissions, and milestone 3 before claiming comparable approvals, program and connection coverage. Plugin history can follow. Those are product recommendations. The repository’s existing public-launch checklist lives in [#215](https://github.com/chalkbadger/stay-safe/issues/215).

## Open issue inventory

Every open issue is assigned once below. The grouping is a proposed working order. It preserves original issue titles and the project’s public challenge records.

### Delivery trackers

Keep #215 as launch owner. Retire #101’s obsolete ordering after linking #43. Use #205 and #81 as feedback records.

- [#215](https://github.com/chalkbadger/stay-safe/issues/215) Track prelaunch product, release and outreach readiness
- [#101](https://github.com/chalkbadger/stay-safe/issues/101) Track the next three deliveries and the parked backlog
- [#205](https://github.com/chalkbadger/stay-safe/issues/205) Track the one-example companion pilot and reader feedback
- [#81](https://github.com/chalkbadger/stay-safe/issues/81) User feedback: report navigation, evidence clarity, and quiet monitoring

### Public launch and feedback

Release the export, demonstrate the repeat alert, invite independent challengers and run the three-person usability protocol.

- [#204](https://github.com/chalkbadger/stay-safe/issues/204) Export findings and inspection gaps as SARIF 2.1.0
- [#206](https://github.com/chalkbadger/stay-safe/issues/206) Show stay-safe findings as GitHub Code Scanning alerts for a config file in the repository
- [#214](https://github.com/chalkbadger/stay-safe/issues/214) Get the first independent challenges
- [#43](https://github.com/chalkbadger/stay-safe/issues/43) Run a three-user feedback round with a repeatable protocol

### Verify evidence, then close or record the remainder

Most work has landed or has a verification record. Compare each original acceptance check with its evidence. Keep any missing checks explicit.

- [#203](https://github.com/chalkbadger/stay-safe/issues/203) Pair one flagged MCP server with its configured Codex approval setting
- [#208](https://github.com/chalkbadger/stay-safe/issues/208) Link a sample report from the README
- [#210](https://github.com/chalkbadger/stay-safe/issues/210) Run the checks on main and show the result
- [#212](https://github.com/chalkbadger/stay-safe/issues/212) Record four first-wave tool runs for prelaunch outreach
- [#213](https://github.com/chalkbadger/stay-safe/issues/213) Link the published companion description to the existing challenge form
- [#49](https://github.com/chalkbadger/stay-safe/issues/49) Run stay-safe with one command: uvx stay-safe
- [#82](https://github.com/chalkbadger/stay-safe/issues/82) Add a linked findings overview before the detailed report
- [#166](https://github.com/chalkbadger/stay-safe/issues/166) Test Claude Code permission findings against cases that change the answer

### Current Codex patches and related wrong answers

Recover the two consequential fixes first. Use #115 to link surviving regression cases for the current Codex version.

- [#244](https://github.com/chalkbadger/stay-safe/issues/244) shell_environment_policy finding dropped when exclude/include_only/set/filters present
- [#172](https://github.com/chalkbadger/stay-safe/issues/172) Report MCP settings rejected for the selected transport
- [#186](https://github.com/chalkbadger/stay-safe/issues/186) Report stdio-only args, env, env_vars and cwd on HTTP MCP servers
- [#182](https://github.com/chalkbadger/stay-safe/issues/182) Report an invalid approvals_reviewer on a named App or the App defaults
- [#183](https://github.com/chalkbadger/stay-safe/issues/183) Report non-boolean temporary-directory exclusions in workspace-write configuration
- [#175](https://github.com/chalkbadger/stay-safe/issues/175) Skip the per-account App policy warning when links is empty
- [#176](https://github.com/chalkbadger/stay-safe/issues/176) Report only regular sibling files when checking saved Codex rules
- [#174](https://github.com/chalkbadger/stay-safe/issues/174) Use the default Codex home when its environment override is not valid Unicode
- [#115](https://github.com/chalkbadger/stay-safe/issues/115) Test the Codex reader and draft challenges for wrong reports

### Claude launch and coverage

Launch from #163. Recheck the hook edge cases. Separate local-file discovery from Git exposure, and defer history until script identity is reliable.

- [#163](https://github.com/chalkbadger/stay-safe/issues/163) Add a Claude Code harness and check every installed agent by default
- [#226](https://github.com/chalkbadger/stay-safe/issues/226) Tidy three edge cases in Claude Code hook reporting
- [#80](https://github.com/chalkbadger/stay-safe/issues/80) Claude Code harness: report whether .claude/settings.local.json could be committed
- [#246](https://github.com/chalkbadger/stay-safe/issues/246) Report the hooks that enabled Claude Code plugins add
- [#238](https://github.com/chalkbadger/stay-safe/issues/238) Name the repository script a Claude Code hook runs
- [#239](https://github.com/chalkbadger/stay-safe/issues/239) Report Claude Code hooks and hook scripts added or changed since my last run

### Data exposure and configuration changes

Start with the data one hook receives. Define private comparison state before promising recipient-change warnings. Defer combined findings until the underlying channels are understood.

- [#235](https://github.com/chalkbadger/stay-safe/issues/235) Track the exposure milestone for changed recipients and data shared with helpers
- [#25](https://github.com/chalkbadger/stay-safe/issues/25) Inventory configured outbound channels and their control boundaries
- [#26](https://github.com/chalkbadger/stay-safe/issues/26) Compare report snapshots for changes in supported observations
- [#58](https://github.com/chalkbadger/stay-safe/issues/58) Define how users inspect private details after a report
- [#92](https://github.com/chalkbadger/stay-safe/issues/92) Name the program a server or notify setting starts when it is on the program list
- [#34](https://github.com/chalkbadger/stay-safe/issues/34) Track a combined finding for data access, untrusted input and outbound capability

### Other Codex coverage

Triage against reader evidence and false negatives. Coordinate the cross-harness plugin work with #246.

- [#228](https://github.com/chalkbadger/stay-safe/issues/228) Report a configured write grant to the project’s .codex/config.toml
- [#22](https://github.com/chalkbadger/stay-safe/issues/22) Interpret supported granular approval categories
- [#24](https://github.com/chalkbadger/stay-safe/issues/24) Explain configured plugin and marketplace exposure
- [#27](https://github.com/chalkbadger/stay-safe/issues/27) Describe saved approvals by supported capabilities
- [#33](https://github.com/chalkbadger/stay-safe/issues/33) Explain approval and sandbox boundaries together
- [#40](https://github.com/chalkbadger/stay-safe/issues/40) Explain permission sources beyond selected profiles
- [#79](https://github.com/chalkbadger/stay-safe/issues/79) Report where saved approvals are stored and whether they may contain a secret

### Challenges and prior bounty

Preserve attribution and outcomes. Keep challenge records accessible beside the rule. The bounty is closed to new cash awards.

- [#8](https://github.com/chalkbadger/stay-safe/issues/8) Challenge: trusted projects in [projects] are not reported
- [#10](https://github.com/chalkbadger/stay-safe/issues/10) Challenge: findings on the MCP server and notify the Codex app writes itself
- [#11](https://github.com/chalkbadger/stay-safe/issues/11) Challenge: does MCP approval advice apply when the host supplies approval policy?
- [#105](https://github.com/chalkbadger/stay-safe/issues/105) Challenge: `automatic_tools` misses the approval default when no app is named
- [#106](https://github.com/chalkbadger/stay-safe/issues/106) Challenge: `automatic_tools` misses the approval default when no app is named
- [#107](https://github.com/chalkbadger/stay-safe/issues/107) Challenge: tests miss a saved pattern that mixes words with other values
- [#108](https://github.com/chalkbadger/stay-safe/issues/108) Challenge: tests miss a system rules file that sits beside other files
- [#109](https://github.com/chalkbadger/stay-safe/issues/109) Draft bounty: show a wrong answer in stay-safe’s Codex report

### Evidence, sources and validation

Prioritize a case when it can change a finding, its advice or a published claim. #124 is a reference question against an older Codex pin.

- [#23](https://github.com/chalkbadger/stay-safe/issues/23) Record MCP approval behavior on one named host and build
- [#36](https://github.com/chalkbadger/stay-safe/issues/36) List incidents supported only by secondary sources
- [#37](https://github.com/chalkbadger/stay-safe/issues/37) Distinguish direct incident support from related examples
- [#38](https://github.com/chalkbadger/stay-safe/issues/38) Record OS-level evidence of diagnostic file and network behavior
- [#39](https://github.com/chalkbadger/stay-safe/issues/39) Verify a bounded set of remediation edits and review the generated edit prompts
- [#70](https://github.com/chalkbadger/stay-safe/issues/70) Environment and network findings cite the wfx-loot secret stealer
- [#71](https://github.com/chalkbadger/stay-safe/issues/71) Link stronger sources for otherwise unchanged incident entries
- [#74](https://github.com/chalkbadger/stay-safe/issues/74) Program findings cite the GhostAction folder-open stealer
- [#104](https://github.com/chalkbadger/stay-safe/issues/104) Show on each incident which rules cite it
- [#124](https://github.com/chalkbadger/stay-safe/issues/124) Are we describing Codex permissions correctly?

### Reader experience and stored reports

Use #43 to choose the next improvement. #51 records the earlier pilot.

- [#28](https://github.com/chalkbadger/stay-safe/issues/28) Group repeated finding explanations without losing attribution
- [#51](https://github.com/chalkbadger/stay-safe/issues/51) Pilot user session, 2026-11-11: notes and where each point is tracked
- [#64](https://github.com/chalkbadger/stay-safe/issues/64) Give a selected rules file the same failure reasons as a selected config file
- [#84](https://github.com/chalkbadger/stay-safe/issues/84) Show a clearly labeled evidence route for each finding
- [#85](https://github.com/chalkbadger/stay-safe/issues/85) Review one finding at a time in the saved HTML report
- [#91](https://github.com/chalkbadger/stay-safe/issues/91) Warn when --save puts the report inside a Git repository

### Parked companion guidance

Reopen the product decision when #205 records a concrete reader problem. #200 precedes #201 and #202.

- [#200](https://github.com/chalkbadger/stay-safe/issues/200) Parked — companion guidance for a gap a reader needs help checking
- [#201](https://github.com/chalkbadger/stay-safe/issues/201) Parked — links from individual Codex gaps to further checks
- [#202](https://github.com/chalkbadger/stay-safe/issues/202) Parked — companion guidance on incidents that no rule cites

### Isolation, repeat use and process

Leave parked while collecting feedback. These change workflow, isolation advice or product scope.

- [#20](https://github.com/chalkbadger/stay-safe/issues/20) Pin Wirth development instructions and account for live dependencies
- [#54](https://github.com/chalkbadger/stay-safe/issues/54) Idea: re-run on a schedule, and advise at the moment Codex asks for approval
- [#55](https://github.com/chalkbadger/stay-safe/issues/55) Idea: runaway token use on unattended runs
- [#86](https://github.com/chalkbadger/stay-safe/issues/86) Offer isolation as an alternative and state the report's machine assumption
- [#87](https://github.com/chalkbadger/stay-safe/issues/87) Reference page: what to check when you isolate Codex
- [#88](https://github.com/chalkbadger/stay-safe/issues/88) Provide a tested explicit macOS filesystem allowlist as an alternative to :minimal

