# Show why a configured app is off

## Now

When I turn Apps off, I want to know whether I can leave the settings for individual apps alone.

Alhibb demonstrated this with a calendar app. At `27b77dd`, turning Apps off still left `[apps.calendar]` listed as on, with two findings about its tools. [Challenge 1](https://github.com/chalkbadger/stay-safe/issues/109#issuecomment-6998454778) · [Accepted ruling](https://github.com/chalkbadger/stay-safe/issues/109#issuecomment-6999572959)

## Change

When a file sets `features.apps = false`, keep each named app in “Your setup,” mark it off, and give that setting as the reason. Suppress findings and advice about that app and its tools.

## After

I see each app I configured in that file listed as off, with the setting that turned it off.

## Success

Use the calendar, a bare `[apps.drive]`, and the submitted `[apps.calendar.tools.delete]` override with `enabled = true` and `approval_mode = "approve"`. With Apps off, each named app shows the reason it is off and produces no app or tool findings or advice.

Remove only the Apps flag. The calendar example again shows `destructive_tools` and `automatic_tools`. The drive shows `destructive_tools` and `self_described_tools`. In the override example, `automatic_tools` and `destructive_tools` both name the delete tool. Check each finding against its setting. Credit @Alhibb and link the challenge in the regression test.

## Not included

A standalone `apps._default` table belongs to [#105](https://github.com/chalkbadger/stay-safe/issues/105) and [#106](https://github.com/chalkbadger/stay-safe/issues/106). The legacy `features.connectors` spelling belongs to [#115](https://github.com/chalkbadger/stay-safe/issues/115). Each inspected file describes its own settings.

**Decision comment to post separately**

The ruling keeps dormant apps visible because their settings can matter again if Apps are turned on. Apply the off switch only to apps in the file that sets it. In `test_inherited_gaps.py`, the shared fixture sets `apps=false`, while `test_valid_tool_overrides_keep_their_findings_with_an_invalid_parent` expects active app findings. Set up its active-app cases with Apps on so they still test inheritance. Check the six other test files that use the flag and adjust only the cases whose assertions depend on active apps. [Ruling](https://github.com/chalkbadger/stay-safe/issues/109#issuecomment-6999572959) · [Existing test](https://github.com/chalkbadger/stay-safe/blob/main/tests/see_every_connection_and_setting/test_inherited_gaps.py) · [Codex Apps switch](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/core/src/mcp.rs#L465-L486) · [Codex tool policy](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/core/src/mcp_tool_call.rs#L223-L237)

---

# Preserve a selected permission profile when advising how to turn prompts back on

## Now

I want to turn approval prompts back on without giving Codex more access to my files.

At `27b77dd`, Alhibb’s user file selects a read-only profile and the project file turns prompts off. Both the approval finding and the missing-sandbox gap suggest adding `sandbox_mode` to the project file. Following either suggestion can replace the profile. [Challenge 2](https://github.com/chalkbadger/stay-safe/issues/109#issuecomment-7000570739) · [Accepted ruling](https://github.com/chalkbadger/stay-safe/issues/109#issuecomment-7009383667)

## Change

When any inspected file selects a profile with `default_permissions`, the approval finding should recommend changing only `approval_policy`. Keep the missing-sandbox gap wherever it applies. Its advice should direct the user to review the selected profile.

## After

The suggested edit changes only the approval setting. The report points me to my profile for the sandbox setting it could not check.

## Success

- In Alhibb’s two-file example, run the files in both argument orders. “What to do” and “Change it” should recommend only `approval_policy = "on-request"` in the file that sets it to `"never"`. “Not checked: your sandbox setting” should remain visible and offer no instruction to add `sandbox_mode`. These are the failing cases on the original reader.
- Keep the two passing controls for the approval finding: adding explicit `sandbox_mode = "read-only"` to the profile file, and setting `default_permissions` and `approval_policy = "never"` together in one file. Credit @Alhibb and link the challenge in the regression test.

## Not included

Determining which permissions Codex grants at runtime.

**Decision comment to post separately**

Following the instructions in either part of the report must preserve the selected profile. Fixing the finding alone would leave the same edit under “Not checked.” A `[permissions.*]` table merely defines a profile. The trigger is `default_permissions`, regardless of which inspected file contains it. The existing tests already distinguish a selected profile from a definition alone. [Ruling](https://github.com/chalkbadger/stay-safe/issues/109#issuecomment-7009383667) · [Existing controls](https://github.com/chalkbadger/stay-safe/blob/main/tests/findings_say_what_to_do/test_what_to_do.py#L419-L436) · [Codex precedence](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/core/src/config/mod.rs#L2711-L2723)

---

# Name AWS credential commands in “Not checked”

## Now

Before I use a model provider with Codex, I want to review any program it might run on my computer to sign in.

At `27b77dd`, stay-safe already flags a provider’s `auth` command for review. Niraj showed that it misses two AWS credential settings. With Amazon Bedrock configured, the report said “0 things not checked.” Selecting Bedrock in the same file produced a generic gap and exit 2. Neither report named the AWS setting. [Niraj’s challenge](https://github.com/chalkbadger/stay-safe/issues/109#issuecomment-7003842313) · [Accepted ruling](https://github.com/chalkbadger/stay-safe/issues/109#issuecomment-7009385516)

## Change

If a provider configures `aws.credential_export` to obtain credentials or `aws.auth_refresh` to renew access, name each configured setting in “Not checked,” say its command was not checked, and exit 2. Withhold the executable and arguments.

## After

I can find the credential setting to review even when the provider is selected elsewhere.

## Success

Use Niraj’s two settings separately, with and without `model_provider = "amazon-bedrock"` in the same file. Each report names the corresponding setting and exits 2. When both settings are present, both names appear. Keep the submitted `auth` example as the control. Credit @NirajBhattarai and link the challenge in the regression test.

## Not included

A general rule for unrecognized `model_providers.*` fields. The broader comparison of fields that can name a program belongs to [#115](https://github.com/chalkbadger/stay-safe/issues/115#issuecomment-7019861489).

**Decision comment to post separately**

Selection changes how the old report fails. The unselected case gives a clean report. The selected case already exits 2, so the regression test must also check the setting name. Update the provider definition and command-backed authentication rows in `harnesses/codex.md` to describe these two AWS settings. The report identifies a configured command without assuming it ran. [Ruling](https://github.com/chalkbadger/stay-safe/issues/109#issuecomment-7009385516) · [Harness rows 92–93](https://github.com/chalkbadger/stay-safe/blob/27b77dd/harnesses/codex.md#L92-L93) · [Codex field definitions](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/model-provider-info/src/lib.rs#L241-L260)

---

# Confirm that an empty saved-approvals file was read

## Now

When I take back a saved approval, I want to know that stay-safe checked the file I edited and confirmed the approval is gone.

At `27b77dd`, Alhibb cleared the rules file and ran `--rules`. The introduction said stay-safe could not read any files, even though the command exited 0 with zero gaps. With a readable config alongside the empty rules file, it named only `config-1`. [Challenge 3](https://github.com/chalkbadger/stay-safe/issues/109#issuecomment-7009857808)

## Change

When a selected rules file is empty or contains only whitespace and comments, name it in the introduction and say it contains no saved approvals.

## After

The report names my rules file and says it contains no saved approvals.

## Success

| Selected input | What I see |
| --- | --- |
| Empty or comment-only rules file | The report identifies `rules-1` as read and says it contains no saved approvals. There are zero gaps and exit 0. |
| Readable config and empty rules file | The introduction names both `config-1` and `rules-1` and confirms the rules file contains no saved approvals. |
| Rules file with one saved approval | The report identifies the file as read and shows the approval. |
| Missing rules file | The report explains why it could not read the file and exits 2. |

Use Alhibb’s empty, comment-only, one-approval and missing-file inputs, plus the mixed case. Credit @Alhibb and link the challenge in the regression test.

## Not included

Changes to the JSON format or the rules syntax stay-safe recognizes.

**Decision comment to post separately**

On the empty file, JSON already reports `"catalog": []`, `"inspection_gaps": []`, and `"file_inspection": "complete for supported fields"`. An empty catalog alone cannot establish that the file was empty: a file with an uninspected line can also have no entries. Keep that line’s inspection gap and avoid claiming the file contained no approvals. Update the description of read failures in `docs/report.md` and the `files_read()` docstring, which currently says an empty rules file “is not named.” [Challenge](https://github.com/chalkbadger/stay-safe/issues/109#issuecomment-7009857808) · [How the reader handles uninspected lines](https://github.com/chalkbadger/stay-safe/blob/27b77dd/stay_safe/codex_rules.py#L55-L66) · [Report guide](https://github.com/chalkbadger/stay-safe/blob/27b77dd/docs/report.md#L17-L18) · [Docstring](https://github.com/chalkbadger/stay-safe/blob/27b77dd/stay_safe/report.py#L922-L926)

---

# Reply to Alhibb in stay-safe #109

@Alhibb, Challenge 3 is accepted. We reproduced it at `27b77dd`. The empty and comment-only files both exited 0 with zero gaps, yet the introduction said stay-safe could not read any files. Your missing-file control showed why the wording matters. Someone who deletes their last saved approval needs to know whether stay-safe actually read the file.

We’re tracking all three of your fixes:

- [Apps issue] — show that the app is off and name the setting that turned it off.
- [Permission-profile issue] — let the user turn approval prompts back on while keeping their selected profile.
- [Empty-rules issue] — confirm that the rules file was read and contained no saved approvals.

That completes your beta round with all three challenges accepted. Challenge 1 earned the shared $100 prize. We’ll credit you in each regression test and post the merged PR links here. Thank you for testing what a user would see *after following the report’s advice*.

---

# Results row for both bounty issues

Replace the three issue placeholders in the reply before posting. Then use that reply’s permalink for `RULING_URL` below and add it to the fourth issue alongside Alhibb’s report. Append this row to the existing prize tables in [stay-safe #109](https://github.com/chalkbadger/stay-safe/issues/109) and [Wirth #29](https://github.com/chalkbadger/wirth/issues/29).

```markdown
| @Alhibb | stay-safe said it could not read an empty saved-approvals file | [Accepted](RULING_URL) | Credit | The stay-safe page showed the prize as closed |
```

---

# Say when a hook or server downloads a package, and whether the file fixes its version

Published, with corrections, as [#502](https://github.com/chalkbadger/stay-safe/issues/502).
