# Contributing to stay-safe

Follow the [shared participation policy](https://github.com/chalkbadger/wirth/blob/main/docs/participation.md)
for use, feedback, and upstream changes.

## Share feedback

Use the [challenge form](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml)
to dispute a finding or show a risk the report missed; you need no code to do it.
Open a [stay-safe issue](https://github.com/chalkbadger/stay-safe/issues/new/choose)
for a bug, question, or review. You can also use an issue to link findings or
records published elsewhere.

For evidence, start from the [contracts](contracts/), the
[Codex meanings table](harnesses/codex.md) with its sources, and the
[reported incidents](incidents.md). [The report shows configured values, not live
connections or effective permissions](docs/report.md#full-scope), so say whether
your evidence comes from a configuration file or from what Codex did.

## Propose a change

Open or identify the originating issue before implementing a change to stay-safe.
Use the [implementation workflow](https://github.com/chalkbadger/wirth/blob/main/docs/workflow.md#claims-and-evidence)
for scope readiness, claims, and evidence, and
[development and review](#development-and-review) for the check commands and
published-revision verification record.

Keep the README focused on the questions stay-safe answers, one example, and how
to run it. Change it when a first-time reader would otherwise misunderstand the
tool or take the wrong next step. Put advice about a finding in the report,
file and platform details in [Usage](docs/usage.md), and version-specific
behavior with its sources in the [Codex meanings table](harnesses/codex.md).

An addition stay-safe would maintain, such as a diagnostic for another coding agent,
[names its supported scope, how it was checked, and who maintains it](https://github.com/chalkbadger/wirth/blob/main/docs/participation.md#propose-bounded-changes).

The [review passes](https://github.com/chalkbadger/wirth/blob/main/docs/workflow.md#review-passes)
guide review. The [publication rules](https://github.com/chalkbadger/wirth/blob/main/docs/workflow.md#5-process)
govern attribution and corrections. [@weiks](https://github.com/weiks) is
stay-safe's accepting owner; [acceptance](https://github.com/chalkbadger/wirth/blob/main/docs/product.md#acceptance)
defines what the merge accepts.

[@NirajBhattarai](https://github.com/NirajBhattarai) may merge on the owner's
behalf. Ask the owner first when a change removes or weakens a claim, changes
the report beyond what the issue says, or would be hard to undo; when unsure,
ask. The owner may object within five working days of a merge; after that, the
change is accepted.

## Development tests

Git is required for the development tests. Run `python3 check_tests.py` in a
development virtual environment. Before the first run, install the build tools
with `python3 -m pip install build "setuptools>=77" wheel fastjsonschema==2.21.2`.
This checks test-folder package markers before running unittest discovery.

The hosted checks run the same tests on each platform with
`python3 -m pytest tests -n auto -p no:cacheprovider -o junit_family=xunit1 --junitxml=report.xml`,
after `python3 -m pip install "pytest==8.4.2; python_version < '3.10'" "pytest==9.2.0; python_version >= '3.10'" pytest-xdist==3.8.0`.
A final job runs
[`wirth check`](https://github.com/chalkbadger/wirth/blob/main/docs/usage.md#check-cited-test-results)
on every platform's report. To run it locally on the report that command writes,
use `wirth check report.xml` from the repository root. One platform's report can
fail it for a test that runs only on another platform.

### Checking open Codex cases

Run `python3 check_tests.py --open-cases` to check the [open probes, controls and pinned sources](scripts/open_cases/README.md). The [push check](.github/workflows/open-codex-cases.yml) runs the same command. A green result means each listed bug still gives its recorded wrong answer and its control gives the expected report. Read the issue, input, format and observed result on any failing line.

When fixing a listed issue, move its probe into the relevant scanner claim’s regression tests in the fix PR. Remove the retired pair from the open corpus and its run inventory in the same change. Keep the control as regression evidence when it distinguishes the fix from over-reporting.

### Testing the first run

Run `python3 -m unittest tests.runs_without_a_coding_agent.test_readme` for the
README commands. The hosted checks also run the optional uv command from the
usage guide against the wheel under review.

When the local request or its download changes, paste it unchanged into fresh
local Codex and Claude Code chats. Use a disposable project with a recognizable
Claude hook and a separate test home with a recognizable Codex setting.
Record the scanner revision, the reports and settings that appeared, and its
exit status. A download error has no scanner status.

Use [the first-run cases](https://github.com/chalkbadger/stay-safe/issues/396)
to choose the setups. Include a blocked download without uvx. Try an official
checkout, and an unrelated project with no scanner. In the latter, give the chat
the pinned ZIP only after it asks, then check that it scans the original project.
Run the hosted Claude request separately when that route changes.

## Development and review

Follow [the workflow](https://github.com/chalkbadger/wirth/blob/main/docs/workflow.md).
Run the [development tests](#development-tests) and
[`wirth validate`](https://github.com/chalkbadger/wirth/blob/main/docs/usage.md#local-contract-validation)
from the repository root.

Checks for test discovery and the development runner live in `tests/test_development_check.py`.
The [open Codex cases claim](contracts/claims.md#check_open_cases-i-can-check-which-open-codex-reporting-bugs-still-reproduce) links to its own test folder.

### When a test cannot run on a platform

Record the failing setup call and its exact error in the PR. Skip only when that
operation returns the error that makes the setup impossible. Keep the scan and
its assertions outside the skip handler. A wrong report must fail the test.
For a known bug, link its issue and keep the assertion running. If you mark
the failure as expected, an unexpected pass must fail CI.

Check whether a user could reach the same state on another volume or through a
different path. Where setup is impossible, test the decision with a simulated
filesystem. Run the common case on every supported platform. Require a CI job
that can exercise the real case to fail if it skips. Periodically rerun skipped cases with skips treated
as failures, including after CI images change. [#411](https://github.com/chalkbadger/stay-safe/issues/411)
shows why this matters for a folder with an invalid UTF-8 name.

### Writing report messages and claims

- **Lead with what matters.** Tell the reader what their settings allow, what could happen, or what stay-safe couldn't determine. Name the setting where it helps them act.
- **Explain what the edit buys them.** For each distinct kind of finding, tell the reader when to keep the setting, what the edit protects, what capability they give up and what access remains. Use only the detail their decision needs. Answer what the selected file can tell you before asking them to check anything.
- **Give each evidence bullet one situation and one observable result.** A reader should be able to predict what the report will say for that input.

**Before:** “When I put a tool-call condition on a `SessionStart` or `PreToolUse` hook, I see that the hook cannot run or that it needs a matching tool call.”

**After:**

- When I put a tool-call condition on a `SessionStart` hook, I see why it cannot run: there is no tool call at session start.
- When I put a tool-call condition on a `PreToolUse` hook, I see that it can run only for a matching tool call.

Write each new or reworded contract evidence bullet as “When I [act or encounter
a condition], I [observe a result].” For example, “When I select an unreadable
file, I see which file the report skipped.” The development tests print each
offending file and line. Local runs compare your working tree with its branch
point from `origin/main`. To choose a different base, run
`STAY_SAFE_EVIDENCE_BASE=<commit> python3 check_tests.py` with the commit ID.
Editing only a test reference preserves the existing wording.

stay-safe's Python code has no comments or docstrings, and the development tests
fail on any. The bundled [Tomli 2.3.0](https://github.com/hukkin/tomli/tree/3fccd16450d0f1d87c042473d95a07f60955206e/src/tomli) sources retain upstream comments and their MIT license. Development checks verify the pinned sources and apply the read-only source checks to them. Put what a comment would say here instead:

- A fact about Codex or Claude Code: `harnesses/codex.md` or
  `harnesses/claude-code.md`, with its source at the pinned revision.
- stay-safe's own behaviour: a test whose name states it.
- Reasons and history: the issue or pull request.

For stay-safe's own PRs, a passing [check](.github/workflows/checks.yml) on the PR's
latest push replaces the
[verification procedure](https://github.com/chalkbadger/wirth/blob/main/docs/workflow.md#record-execution-results);
link that run in the PR. Follow the procedure when no check ran on the latest push,
for example while a fork PR waits for approval. In stay-safe's checkout, the
procedure's commands are the development tests and `wirth validate`.
