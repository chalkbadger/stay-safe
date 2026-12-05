# Niraj’s hook-reader handoff

Proposed edits for maintainer review. The date in #270 and the two reporting choices in #263 are proposals. Each issue below has the exact passage to change and a new comment for its discussion.

## [#262 — Unsupported HTTP hooks under SessionStart are reported as active network access](https://github.com/chalkbadger/stay-safe/issues/262)

**Add below the support table**

#258 introduces the event and its version note. This issue owns the behavior of each event and handler combination, including what happens to the matching skill command.

On Claude Code v2.1.332 and later, an enabled `prompt` or `agent` handler on `PreSkillShellCommand` cannot run. Claude Code blocks each injected shell command that matches the hook. Show that consequence beside the configured handler in the catalog. [Event behavior](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L1659-L1669)

**Replace the first Success bullet**

- Identify each unsupported handler by event, type and position. Explain that it cannot run. For both `PreSkillShellCommand` cases, also explain that Claude Code blocks matching injected shell commands. An unsupported pair alone produces no program or network finding and no inspection gap. Check both types, with a matching command as the example, and check the ordinary skipped case separately with `SessionStart` and `http`.

**New comment**

Correction to the [earlier acceptance note](https://github.com/chalkbadger/stay-safe/issues/262#issuecomment-7265143827). The five-row table describes which handlers can run. It misses a consequence for the user. If an enabled `prompt` or `agent` handler matches on `PreSkillShellCommand`, Claude Code cannot run the handler and blocks the matching injected shell command. The catalog should say both. Arjun’s `SessionStart` HTTP example remains the control for an unsupported handler without that effect. [Pinned reference](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L1659-L1669)

## [#263 — Claude hook validation accepts malformed optional fields without reporting inspection gaps](https://github.com/chalkbadger/stay-safe/issues/263)

**Replace the last sentence of Change**

Use the Claude Code docs at `cd01e4e` from the start. Link this snapshot directly while #270 is open. Check the documented type and values for each field on each applicable handler. [Matchers](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L276-L286) · [Handler fields](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L419-L460) · [HTTP and MCP fields](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L501-L552)

**Replace Success items 2 and 3**

2. With an otherwise valid, enabled `PreToolUse` command hook and `"async": "true"`, keep the `configured_program` finding. Say that the file configures a command and that stay-safe could not determine whether it runs in the foreground or background. Identify the field and hook position in the gap. Omit claims that the command runs, approves, blocks or rewrites a call. Check the report with that hook alone so a sibling cannot supply the finding.
3. With an object-valued `matcher` on a `PreToolUse` group, report one gap for that field at the event and group position. List each recognizable child by kind and position with its details withheld. Its match is unknown. Children in this group supply no active program or network finding and no claim that they can approve calls or read files. A valid handler beside one with a malformed handler field, and a valid group beside the malformed group, still receive their own applicable reporting. Check the positions in any combined finding. Valid field values produce no malformed-field gap.

**New comment**

Use `cd01e4e` now. With a valid command and a malformed `async`, the reader can still tell the user which command hook is configured. The revised Success items keep that finding, name the bad field and withhold execution and decision claims. A malformed group matcher affects every child’s match, so keep their catalog positions, flag the group, and attribute findings only to eligible handlers outside it.

## [#258 — Claude analyzer skips the documented PreSkillShellCommand hook event](https://github.com/chalkbadger/stay-safe/issues/258)

**Add to Change**

Land this after #270. This issue introduces the event, its version note and its `if` behavior. #262 builds on this change and owns handler support and the blocking effect of unsupported `prompt` and `agent` handlers.

**New comment**

#258 lands after #270 and introduces the event once. #262 uses that event to check the full support table. This keeps the version and filter behavior in one PR and the unsupported-handler exception in the next.

## [#270 — Move the Claude Code docs pin and list what changed](https://github.com/chalkbadger/stay-safe/issues/270)

**Add to Change**

weiks is targeting Monday, November 30, to land the reference update. If it is still open that day, post the revised target here and link the draft PR if available. Niraj can use `cd01e4e` directly for #263 and for preparing #258. Land #258 after this update.

**New comment**

The target for landing the pin is Monday, November 30. #263 can cite the selected snapshot immediately. If the pin slips, this issue will carry the revised date so Niraj can keep preparing #258.

## [#250 — Track Claude Code launch and parity with the Codex checker](https://github.com/chalkbadger/stay-safe/issues/250)

**Add ahead of the “Correct what ships today” checklist**

The first hook release candidate is one stay-safe commit containing #263, #258 and #262, with the documentation update from #270. Start with #263 now. weiks owns the pin update in parallel. Land #258 after #270 and #262 after #258. weiks owns #259 and #261 separately. Neither issue gates this candidate.

Niraj is invited to lead. A reply on this tracker is enough to accept. Once he accepts, assign him here. Run the fresh #253 hunt on the candidate commit and record Niraj’s recommendation on inviting outside testers.

**New comment**

@NirajBhattarai, start with #263 using `cd01e4e`. The first release candidate contains #263, #258 and #262. weiks owns #270 in parallel. Land #258 after the pin, then #262 on top. #259 and #261 are separate. A reply here is enough to take the lead. Once the three fixes are together, run #253 against that commit and tell us whether you’d bring in outside testers.
