# Claude reader hunt | Five checks on current main

**Decision.** Keep the planned hook release candidate. In parallel, use the permission-mode issues to put the source of each decision into the reader. Start regression work with two edits to the same pair of files. A reader that recommends changing the wrong file can still pass a test that checks only whether a finding disappears.

## What ran

The source under test was [stay-safe `fd5422f`](https://github.com/chalkbadger/stay-safe/commit/fd5422f8ebed03e24580fdf0c97b29349696aa38). The working checkout predated the four fixes. The five checks used a temporary snapshot reconstructed from a known Git tree and the changed files verified against their Git blob hashes. The short revision `17485e2` quoted in the previous hunt did not resolve in this repository. Some early generated reports inherited the earlier archive revision in their source links. The archive stamp was corrected. The tests below checked reader behavior and did not rely on those links.

| Check | Coverage | Observed result |
|---|---|---|
| Precedence | 62 fixture and entry-point combinations, 99 CLI runs | A project `plan` left a user bypass finding in place. A user `auto` also kept its gap under project `plan`. The catalog could show contradictory sandbox values without identifying the superseded one. |
| Gaps and output | 12 fixtures in five formats. JSON, Markdown and SARIF used the CLI. Plain and HTML used the renderers. | Five malformed handlers on one event collapsed to one gap with no positions. Twelve malformed permission rules grouped into one Markdown block with all 12 positions intact. SARIF notifications agreed with the JSON gaps. No synthetic private marker appeared in the five formats tested. |
| Field validation | 195 discovered-user JSON cases | All 48 mixed permission-list cases identified the bad entry's position and retained the valid sibling or the deny/ask caveat. Five optional hook fields accepted malformed shapes without a corresponding gap. A malformed permissions parent also generated a misleading missing-mode diagnosis. |
| Advice | 21 before/edit/after comparisons, 84 CLI runs across JSON and Markdown | Editing a superseded user setting could clear the bypass finding. For seven helper or workspace-command settings, removing the project setting as advised revealed the user's setting. Fixing one malformed allow-list entry preserved its two valid siblings. |
| Hook behavior | 187 JSON reports. 34 events × five handlers, 12 scope/matcher controls and five malformed-field cases. | In the 170-pair matrix, 48 cases disagreed with the updated pin or omitted the documented outcome. These concern a small set of shared rules already covered by the hook issues. |

These are targeted synthetic checks with overlapping inputs. Their counts describe each test's reach. They do not estimate the percentage of user configurations affected. Only the Claude Code version was queried (2.1.311). Claude Code runtime behavior was not observed. Documentation supplied the independent expectation for supported cases.

## Three cases worth keeping as release regressions

### 1. Changing the wrong file still clears the warning

Start with `{"permissions":{"defaultMode":"bypassPermissions"}}` in synthetic user settings and `{"permissions":{"defaultMode":"plan"}}` in shared project settings. Use ordinary Claude discovery in the synthetic project. Start each edit from the baseline.

| Input | Observed stay-safe result | Expected decision among these files |
|---|---|---|
| Baseline | One user bypass finding, zero gaps, exit 0 | The project supplies plan. Keep the user value visible with its wider scope. |
| Change only user bypass to default | The finding disappears, exit 0 | The inspected project still supplies plan. Editing the user file changed the default for other projects unnecessarily. |
| Remove only the project's mode | The original user finding persists, exit 0 | The user file now supplies bypass. Report its relevance here. |
| Add a project-local settings file to the baseline | Discovery names it as unread and exits 2 | Limit the conclusion to the inspected files. |
| Explicitly select the user and shared files with repeated `--config` | The user snapshot retains its bypass finding | Each selected file has its own assessment. |

Add project `auto` and `bypassPermissions` as separate cases. The documented CLI treats them differently. A project `auto` selects the built-in default and a project `bypassPermissions` selects Manual on applicable versions. A lower user mode can be the wrong answer in both cases. [Mode documentation](https://code.claude.com/docs/en/permission-modes#which-mode-a-session-starts-in) · [#280](https://github.com/chalkbadger/stay-safe/issues/280) · [#259](https://github.com/chalkbadger/stay-safe/issues/259)

### 2. The same apparent type mistake can affect one entry or a whole file

Compare a user file containing a valid `PreToolUse` hook and `"cleanupPeriodDays":30` with the same file containing `"cleanupPeriodDays":"wrong"`. Both produced the same hook finding, zero gaps and exit 0. In the documented noninteractive example, the malformed value prevents the file's hook from taking effect. A separate malformed permission rule in that example is skipped individually. Record how far an error reaches for each supported field and run valid sibling controls both inside the affected file and in another file. [Documented example](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/settings.md#L206-L220) · [#283](https://github.com/chalkbadger/stay-safe/issues/283) · [#263](https://github.com/chalkbadger/stay-safe/issues/263)

### 3. Configured handlers need distinct outcomes

The 48 hook discrepancies break down into two unsupported HTTP combinations reported as network access, 20 unsupported agent handlers credited with file-read capability, 20 unsupported prompt handlers cataloged without the documented skipped outcome, one unsupported MCP handler given a server-check gap, and all five handler types under `PreSkillShellCommand` treated as undocumented. A blocked matching injected command is a separate outcome from an ignored handler. In the matcher controls, all four exact `web-fetch` user/project × start/stop cases received a program finding. The eight ordinary or mixed controls retained a finding appropriate to their scope. [Hook support table](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L4076-L4119) · [Event behavior](https://github.com/pleaseai/claude-code-docs/blob/cd01e4e53ddb17ef5416871c94d76fad1ad130f1/docs/hooks.md#L1659-L1669) · [#282](https://github.com/chalkbadger/stay-safe/issues/282)

## Implementation and evidence

1. **Permission modes.** Use #280 and #259 for the first change. Retain every configured value with its source. For discovery, compute the conclusion among inspected files, the source or fallback that explains it, and any relevant unread override. Let the catalog, findings and edit instructions consume that one result. Keep explicit files independent. Record runtime evidence before extending the same policy to malformed higher layers, nested sandbox keys or Desktop SSH.
2. **Gaps.** Begin with the hook fields in #263. Record a stable code, source scope, field, and numeric group and item positions. Store remediation and supporting evidence separately. Deduplicate only identical occurrences. Preserve the current version 3 string output during an internal migration. Test redaction before exposing structured fields, especially for user-provided values.
3. **Hooks.** Use one event-by-handler table for the supported behavior and a separately sourced expectation table for the tests. Keep the release scope in #250. Check the #282 matcher/source combinations separately. Run the candidate hunt on the exact combined commit before extending the reader to plugin hooks. [Release candidate](https://github.com/chalkbadger/stay-safe/issues/250) · [Candidate hunt](https://github.com/chalkbadger/stay-safe/issues/253)
4. **Advice.** Add the before/edit/after pairs immediately. Assert which file supplies the relevant value, what the user's edit should change, what becomes applicable afterward, and which unrelated restrictions and gaps survive. For helpers, distinguish removing one definition from eliminating the configured capability. [Remediation protocol](https://github.com/chalkbadger/stay-safe/issues/39)
5. **The next hunt.** Keep separate totals for correct decisions, wrong decisions, declared gaps and unverified cases. Add a few realistic synthetic user/project files and track how many answerable decisions receive generic gaps. Recheck JSON and human-facing output, independent explicit snapshots and any claim-bearing public format. Seek a versioned runtime observation only for claims whose expected behavior matters and remains unsettled.
