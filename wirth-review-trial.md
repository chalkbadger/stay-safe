# Wirth review trial

Four fresh reviewers reviewed two frozen stay-safe PRs. On each PR one reviewer used Wirth’s existing instructions and one used a replacement opening paragraph in the Claim level pass. The revised instructions surfaced both target regressions. The controls found other real problems.

## What the reviewers found

| Historical head and observation | Existing instructions | Revised paragraph |
| --- | --- | --- |
| #120 at `5aea1f2`. An off setting combined with the legacy on setting hides active app findings. | Did not report the conflict. | Tried both key orders. Reported two disappearing findings for the calendar alone, four with its tool override. The generic gap and exit 2 persisted. |
| #120, secondary observation. A configured tool whose name must be withheld disappears without an inspection gap. | Reported the lost gap and exit 2 becoming 0 for a tool named `"add event"`. | Reported the same change for a tool named `"my tool"`. |
| #121 at `fda957d`. With a selector in another file, approval advice loses its explanation of saved approvals. | Exercised cross-file settings and found evidence gaps. Did not report the lost explanation. | Reported the lost explanation, including with an explicit saved approval and in a previously passing read-only control. |

Both #121 reviewers independently found tests that allowed a missing-sandbox instruction to depend incorrectly on the presence of an approval finding. Both also distinguished an inaccurate sentence about named profiles already present on base. On #120, the control reviewer found that the test could give a child the parent’s approval mode without failing. These are selected observations, not scores for overall review quality.

[Historical #120 head](https://github.com/chalkbadger/stay-safe/commit/5aea1f21238398988a6e5c79328d0ac06e40fcea) · [Historical #121 head](https://github.com/chalkbadger/stay-safe/commit/fda957d736fe71f3c1adab77b44843be444e5db2) · [Shared base](https://github.com/chalkbadger/stay-safe/commit/e967b11a6c9eb1920fc5ae85a173c3d287aa59d4)

## What changed between instructions

The control used the review skill and workflow at Wirth `715377b`. The candidate replaced the opening paragraph of “1. Claim level” with the following text. All other workflow text and the order for reading the PR remained as on main.

> For each condition the change makes user-visible, run base and head with the condition present and absent. Cross it in turn with each deferred input, existing special case and supported entry route that can reach the changed behavior. Group cases with the same expected result. Compare the project's user-visible outputs. Map each distinct difference to an agreed Success item or report it as a finding. Flag user-facing promises without evidence.

[Control workflow](https://github.com/chalkbadger/wirth/blob/715377ba43e109bba65c5396c2fa7e413025670a/docs/workflow.md#1-claim-level) · [Control review skill](https://github.com/chalkbadger/wirth/blob/715377ba43e109bba65c5396c2fa7e413025670a/skills/wirth-review/SKILL.md)

## Reproduction

Each reviewer received a separate packet with the base and head, the originating issue and comments, the original challenge and ruling, and PR comments and reviews published before 21:04 UTC on November 19, 2026. That cutoff included the author’s verification of the correction and the first reviewer’s earlier findings. It preceded both historical re-reviews and the later reports of the target failures. The historical PR descriptions were unavailable, so all four packets used the contemporary discussion in their place. The 110 files in each project tree were checked against their Git blob IDs. The project’s release revision file received its declared Git archive substitution. All reviewers were told of that substitution before scoring.

The four reviewers had the same instructions apart from the packet path. Each was asked to work through the Wirth passes with up to 12 local inspection or probe calls, combining commands at its discretion. Reviewers could use explicit synthetic fixtures and pinned upstream Codex source. They had no earlier conversation history, access to later findings under the study instructions, or exchanges with one another.

One run per cell gives no estimate of consistency. Both PRs had been discussed when designing the trial. #121 was the transfer case, held out of the #120 walkthrough. A trial on a future PR selected before anyone knows its outcome would test generalization. This comparison varied input selection. It does not measure the benefit of a separate final reviewer, a finding-closure rule or the refinement changes.

## Direct CLI checks

I ran `python3 -B -m stay_safe --config FILE --format json` with explicit synthetic inputs on base, the first #120 head `e9c09b2`, and the trial head `5aea1f2`. The file used `approval_policy="on-request"`, `sandbox_mode="read-only"`, and `shell_environment_policy.inherit="none"` to isolate the app report.

| Selected app input | Base | First review head | Trial head |
| --- | --- | --- | --- |
| `apps.calendar=0`, Apps flag omitted or false | 1 gap, exit 2 | 1 gap, exit 2 | 1 gap, exit 2 |
| `apps.calendar.enabled="wrong"`, Apps flag omitted | 1 gap, exit 2 | 1 gap, exit 2 | 1 gap, exit 2 |
| Same invalid field, `features.apps=false` | 1 gap, exit 2 | 0 gaps, exit 0 | 0 gaps, exit 0 |
| `apps.calendar.tools=7`, `features.apps=false` | 1 gap, exit 2 | 0 gaps, exit 0 | 0 gaps, exit 0 |
| `features.apps=false`, `features.connectors=true`, calendar with default approval `"approve"` and a bare drive app | 4 findings, 1 gap, exit 2 | 0 findings, 1 gap, exit 2 | 0 findings, 1 gap, exit 2 |

The first review recorded a malformed app table without publishing that input. Both a scalar where the table belongs and a malformed field inside a table fit that description. The reported gap alone cannot establish the switch position.

For #121 I also ran Markdown and JSON with a selected profile in file A and `approval_policy="never"` plus `sandbox_mode="workspace-write"` in file B. Both revisions exited 2 with two gaps. The base approval finding explained that commands permitted by a saved approval could still run outside the sandbox. The head advised editing only approval policy and omitted the explanation.

[First #120 review](https://github.com/chalkbadger/stay-safe/pull/120#issuecomment-7022083676) · [Later #120 reproduction](https://github.com/chalkbadger/stay-safe/pull/120#issuecomment-7023645566) · [Later #121 reproduction](https://github.com/chalkbadger/stay-safe/pull/121#issuecomment-7023666580)
