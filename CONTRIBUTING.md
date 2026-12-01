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

## Development and review

Follow [the workflow](https://github.com/chalkbadger/wirth/blob/main/docs/workflow.md).
Run the [development tests](README.md#develop) and
[`wirth validate`](https://github.com/chalkbadger/wirth/blob/main/docs/usage.md#local-contract-validation)
from the repository root.

Contributor test-runner checks live in `tests/test_development_check.py`, outside
the product-claim folders.

Write each new or reworded contract evidence bullet as “When I [act or encounter
a condition], I [observe a result].” For example, “When I select an unreadable
file, I see which file the report skipped.” The development tests print each
offending file and line. Local runs compare your working tree with its branch
point from `origin/main`. To choose a different base, run
`STAY_SAFE_EVIDENCE_BASE=<commit> python3 check_tests.py` with the commit ID.
Editing only a test reference preserves the existing wording.

Give new behavior its own claim when a reader could accept it on its own, worded as
what they can tell from the report; the evidence bullets under it are the technical
cases that show it. Append bullets to an existing claim only for detail of that
claim's behavior ([claim rule](https://github.com/chalkbadger/wirth/blob/main/docs/product.md#contracts)).
Contract text names no observed Codex or Claude Code version. The version, inputs
and result of a run go in `harnesses/codex.md` or `harnesses/claude-code.md`, and the
bullet says what I see, such as "I see that Claude Code skipped such a hook in our
test". A minimum version the docs state, such as "needs Claude Code v2.1.332 or
later", may stay.

stay-safe's Python code has no comments or docstrings, and the development tests
fail on any. Put what a comment would say here instead:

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
