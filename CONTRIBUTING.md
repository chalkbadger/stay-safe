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

### README approval

Only [@weiks](https://github.com/weiks) can approve a change to the root
`README.md`, including a version bump, link update, rename or deletion.
Show the diff and get approval before merging. This takes precedence over
delegated merges and the five-day objection period.

- On another author's PR, @weiks approves the latest commit with a GitHub review.
- On a PR opened under @weiks, the owner personally posts a comment containing
  only `/approve-readme <full head SHA>`. The check prints the exact command.
  Agents must never post it on the owner's behalf.

A new commit requires fresh approval. If the check has already failed, re-run
the failed jobs after approval. The first Linux Python 3.11 shard checks approval on pull requests.
The required cited-test check waits for both shards before the pull request can enter the merge queue.

## Development tests

The development tests require Git and a Python virtual environment with pip.
With the environment active, install the same test dependencies as CI:

```bash
python3 -m pip install build "setuptools>=77" wheel fastjsonschema==2.21.2 \
  "pytest==8.4.2; python_version < '3.10'" "pytest==9.2.0; python_version >= '3.10'" pytest-xdist==3.8.0
```

Run `python3 check_tests.py`. It checks test-folder package markers before
running unittest discovery.
Run `python3 scripts/report_size.py --base origin/main` to compare report sizes and see text changes on the fixed fixtures.
To run the pull request check locally, use

```bash
python3 scripts/report_size.py --base origin/main --fail-on-repeat-increase --require-release-note
```

Both pull requests and merge groups fail when any fixture gains repeated sentences, even when the total falls.
For pull requests, add a new top-level `- ` bullet describing the change in
[unreleased notes](release-notes/unreleased.md) when the comparison shows a change in
the first screen, Markdown, JSON, SARIF or an exit status. The comparison shows each output's exit status
and ignores routine source revision changes. Reordering, repeating or respacing an existing
bullet does not count.

For a change that only moves code, add `--require-same-reports`. It fails when the first screen,
Markdown, JSON, SARIF or an exit status changes on any fixture. First check that a fixture shows each
finding you are moving. Add missing ones to `tests/report_comparison_fixtures`, which only this comparison reads.
Store a sample project as one `.project` file that lists each file's name and lines, with hidden characters escaped.
The comparison writes the real files only in a temporary folder, so agents working here don't load them.

After the first claim moves ([#1513](https://github.com/chalkbadger/stay-safe/issues/1513)), the comparison also fails
when a pull request adds a rule to `stay_safe/rules.py`. Define it in its claim's module.

- **Characters** counts the Markdown characters, including formatting, after removing commit hashes from repository link targets.
- **Findings** counts the findings in the JSON report.
- **Not checked items** counts the inspection gaps in the JSON report.
- **Repeated sentences** counts extra copies of sentences or lines longer than 40 characters after replacing inline code with a placeholder and keeping only the visible text of Markdown links.
- **Near-duplicate sentence pairs** counts pairs of different sentences or lines longer than 40 characters that are more than 85% similar after replacing inline code with a placeholder. It leaves out rule footers, hook locations and “Covers finding” references.

Both sentence counts ignore leading list markers, enclosing emphasis and a final period. A linked title at the start of a line is counted on its own when followed by an em dash and advice.

[Pull request and merge queue checks](.github/workflows/pr-checks.yml) run the
entire Linux Python 3.11 suite in two shards. The final job requires both shards
to succeed and runs [`wirth check`](https://github.com/chalkbadger/wirth/blob/main/docs/usage.md#check-cited-test-results)
on their reports.

[Checks](.github/workflows/checks.yml) runs the full platform matrix nightly and
on request. Its final cited-test job checks the Linux, Intel Mac and Windows
reports together. To write a report for local inspection, run
`python3 -m pytest tests -n auto -p no:cacheprovider -o junit_family=xunit1 --junitxml=report.xml`
and use `wirth check report.xml` from the repository root. A platform-specific
test can require a report from its own platform.

Follow the [Codex release scan procedure](docs/codex-update-process.md) when a new stable version ships.

### Checking open Codex cases

Run `python3 check_tests.py --open-cases` to check the [open probes, controls and pinned sources](scripts/open_cases/README.md). The [push check](.github/workflows/open-codex-cases.yml) runs the same command. A green result means each listed bug still gives its recorded wrong answer and its control gives the expected report. Read the issue, input, format and observed result on any failing line.

When fixing a listed issue, move its probe into the relevant scanner claim’s regression tests in the fix PR. Remove the retired pair from the open corpus and its run inventory in the same change. Keep the control as regression evidence when it distinguishes the fix from over-reporting.

### Testing the first run

Run `python3 -m unittest tests.runs_without_a_coding_agent.test_readme` for the
README commands. The hosted checks also run the optional uv command from the
usage guide against the wheel under review.

The [automated agent-prompt checks](docs/agent-prompt-tests.md) send the exact
README request to real Codex and Claude Code CLI processes on your computer.
They record the actual scan and compare its output with the agent's answer.
Run them when the request or linked instructions change. Their verifier's
offline tests run in ordinary CI; live trials require the documented CLIs,
models and API credentials. A setup failure is not a passing trial.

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
When you build or review a change to `contracts/claims.md`, run `python3 scripts/list_quantifier_evidence.py` with the PR's base branch, such as `origin/main`, and confirm each listed line's test covers the whole set.
The [open Codex cases claim](contracts/claims.md#check_open_cases-i-can-check-which-open-codex-reporting-bugs-still-reproduce) links to its own test folder.

### Before asking for review

Read the report-size comment before marking a pull request ready, and fix any unintended sentence repeats or finding changes it shows.
For a pull request from a fork, read the table in the Report size run's job summary.

Keep at most six of your PRs open without a first review, and stack a PR
on at most one unreviewed PR, so a review's findings reach your next PRs
before you open them.

### When a test cannot run on a platform

Skip only when the setup call returns the error that makes the setup impossible,
and record that error in the PR. Keep the scan and its assertions outside the
skip handler, so a wrong report still fails the test.

Run the common case on every supported platform. For a platform-specific case,
require a CI job that fails if the case skips, as in [#411](https://github.com/chalkbadger/stay-safe/issues/411).

### Writing report messages

1. Tell the reader what happens to them in one or two sentences, then give a
   concrete action under *What to do*.
2. Put conditions in *Check*, *Not checked*, what the report can't see, or setup.
   State a condition shared by several findings once per report.
   Keep upstream meanings and sources in the harness notes and link to specific [contract evidence](contracts/claims.md) for report conditions and outcomes.
3. Say what happens or what value to use. Use “when” for conditions.
4. When review finds a missing condition, move the condition out of the
   finding before adding a clause to it.

In the [wording review for #636](https://github.com/chalkbadger/stay-safe/pull/636#issuecomment-7653966050),
“**Not checked: `enableAllProjectMcpServers`.** It isn't `true` or `false`.”
became “**Not checked: `enableAllProjectMcpServers`.** It should be `true` or `false`.”

### Updating the MCP read-only catalog

Edit [the catalog](stay_safe/mcp_read_only.json) under the versionless tool ID
for the upstream package. Update the checked date and cite the public upstream
source for the package, each setting and each warning. From a clean committed
checkout, run `python3 -m build --no-isolation` to build a source distribution
and a wheel. Both builds check the catalog.

Run `python3 scripts/generate_known_mcp_servers.py` after changing catalog IDs
to refresh the [published list](docs/known-mcp-servers.md).

For a hosted server, use `remote:<host>` and cite the vendor's documentation for
the hosted address and each setting. Under `remote`, name the `query`, `header`
or `path` setting. Map documented query and header values to read-only states. Use `other` on a
header setting when the vendor documents one state for every other value.
For a path setting, give the pattern that matches the documented read-only URL paths.

Flag entries describe what happens when the named flag is present. Put a
sourced inline value that turns read-only mode off in `off`, with its `value`
and `source`. List a spelling that gives an unknown result before the canonical
flag, with `read_only: null` and its source.

Environment entries map documented strings to read-only states.
A setting with a scope changes that part of the safeguard, such as transaction
enforcement. Leave out an undocumented default. An empty `values` map records a
setting whose value the scan leaves uninterpreted, such as per-schema permissions.
Use `case_insensitive` when the server compares values without regard to case.
Use `ignore_unrecognized` with an `ignored_source` when the server leaves
read-only mode off for unrecognized literal values.

In `ignored`, pair the `setting` that loses effect with
the flag that overrides it in `when_flag`. When upstream documents CLI options
taking precedence over environment variables, record the source and checked date
in `flag_over_env`. Use `string_options` to record the names and source of options
that take a string when they can make a nearby read-only flag ambiguous.

Give each warning a short `summary` of the observed effect. For `affected`, use
`==`, `<` or `<=` followed by a sourced numeric release such as `1.0.12`.
For `fixed`, use a sourced numeric release or `null` when a fix has
yet to ship. Add `version_source` for separate evidence of an affected version,
`fix_source` for a separate fix record, and `release_source` for release history.

Use `id` to show a published advisory ID as the source link text. When upstream
changes the security model after a fix, give the warning `guidance` with the first
release under that model in `since`, the upstream `advice`, its `source` and the
`checked` date.

### Comments

stay-safe's Python code has no comments or docstrings, except a line such as
`# Why: #12` or `# Why: #12, https://github.com/chalkbadger/wirth/issues/1` directly above a function or its decorators in
`tests/` to name the issues the test comes from; the development tests fail on any other. The bundled [Tomli 2.3.0](https://github.com/hukkin/tomli/tree/3fccd16450d0f1d87c042473d95a07f60955206e/src/tomli) sources retain upstream comments and their MIT license. Development checks verify the pinned sources and apply the read-only source checks to them. Put what a comment would say here instead:

- A fact about Codex or Claude Code: `harnesses/codex.md` or
  `harnesses/claude-code.md`, with its source at the pinned revision.
- stay-safe's own behaviour: a test whose name states it.
- Reasons and history: the issue or pull request.

For stay-safe's own PRs, a passing [check](.github/workflows/pr-checks.yml) on the PR's
latest push replaces the
[verification procedure](https://github.com/chalkbadger/wirth/blob/main/docs/workflow.md#record-execution-results);
link that run in the PR. Follow the procedure when no check ran on the latest push,
for example while a fork PR waits for approval. In stay-safe's checkout, the
procedure's commands are the development tests and `wirth validate`.
