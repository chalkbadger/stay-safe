# Stay-safe 0.3.0 PR review · final verification

All seven PRs are merged. #138 and #140 landed in the previous review. The five remaining PRs landed in order. I verified that the files and modes in each merge matched the commit I tested. Final main is [08ca918](https://github.com/chalkbadger/stay-safe/commit/08ca918b7c30adde8f81f0dbbcc330cc06ea8dec).

## What changed the merge decision

| Earlier blocker | Check I repeated | Result |
|---|---|---|
| #145 gave incompatible edits for the same file | Inspect one full-access config and a second config that sets read-only. Try both `on-request` and `never`. Remove the second config as a control. | With both files, the filesystem finding and new approval finding agree on `read-only`, including the suggested edit. With the full-access file alone, the first suggestion is `workspace-write`. |
| #148 treated a permission error as an empty skills folder | In a temporary Codex home, check a readable linked skill, deny access to its target’s parent, then restore access. Test the link at the skills root and inside it. | Readable produced the skills gap and exit 2. Denied produced “Could not check the skills folder” and exit 2. Restoring access brought back the skills gap. A genuinely absent skills folder exited 0. |

**#145 wording to keep.** “Set `sandbox_mode = "read-only"`, as `config-2` does” now appears in both findings in the two-file case. The suggested edit preserves the approval policy. Against the previous implementation, the new regression test failed twice. Against the reviewed implementation, it passed. [Advice selection](https://github.com/chalkbadger/stay-safe/blob/0aa7f5957cacad9e67c6819aa52ac8f5f5f8dbf4/stay_safe/report.py#L416-L428) · [Two-file test](https://github.com/chalkbadger/stay-safe/blob/0aa7f5957cacad9e67c6819aa52ac8f5f5f8dbf4/tests/findings_say_what_to_do/test_what_to_do.py#L536-L555)

**#148 wording to keep.** “Could not check the skills folder” tells the reader what happened when access was denied. The reader now distinguishes a missing path from a failed file-status check. The two new tests produced three assertion failures against the previous implementation and passed against the reviewed implementation. The earlier two-route test still found the visible skill. A bundled-only setup still exited 0. [Skills reader](https://github.com/chalkbadger/stay-safe/blob/27b1ca16c6709566e9902809191f5d1e730173aa/stay_safe/cli.py#L100-L145) · [Permission tests](https://github.com/chalkbadger/stay-safe/blob/27b1ca16c6709566e9902809191f5d1e730173aa/tests/see_every_connection_and_setting/test_skills_and_environments.py#L190-L260)

## Verification by PR

| PR | Reviewed head | Local tests passed | GitHub jobs passed | Merge |
|---|---|---:|---|---|
| [#145](https://github.com/chalkbadger/stay-safe/pull/145) | [0aa7f59](https://github.com/chalkbadger/stay-safe/commit/0aa7f5957cacad9e67c6819aa52ac8f5f5f8dbf4) | 231 | [7/7](https://github.com/chalkbadger/stay-safe/actions/runs/45087480732) | [2ffa9ab](https://github.com/chalkbadger/stay-safe/commit/2ffa9abade052bff7081d0538119149a58701fa9) |
| [#146](https://github.com/chalkbadger/stay-safe/pull/146) | [7ae0c97](https://github.com/chalkbadger/stay-safe/commit/7ae0c97092c4fecd660812ade2574ae375ceb464) | 231 | [7/7](https://github.com/chalkbadger/stay-safe/actions/runs/45087916687) | [1323de6](https://github.com/chalkbadger/stay-safe/commit/1323de61fe4ca7b673a21bfc85acb69a22c2a97e) |
| [#147](https://github.com/chalkbadger/stay-safe/pull/147) | [4c2f879](https://github.com/chalkbadger/stay-safe/commit/4c2f87959b1cc2910e49574e97c3fd3afa5f779b) | 233 | [7/7](https://github.com/chalkbadger/stay-safe/actions/runs/45087917595) | [5c327a0](https://github.com/chalkbadger/stay-safe/commit/5c327a02d00f53dcae3575e31a227f2e69e61bd4) |
| [#148](https://github.com/chalkbadger/stay-safe/pull/148) | [27b1ca1](https://github.com/chalkbadger/stay-safe/commit/27b1ca16c6709566e9902809191f5d1e730173aa) | 244 | [7/7](https://github.com/chalkbadger/stay-safe/actions/runs/45088068070) | [828065a](https://github.com/chalkbadger/stay-safe/commit/828065a003fa6bf72b696e5dfa2aa111fb81f0fa) |
| [#150](https://github.com/chalkbadger/stay-safe/pull/150) | [9162cfd](https://github.com/chalkbadger/stay-safe/commit/9162cfdeedc8c405e034913210e805c8be83e304) | 244 | [7/7](https://github.com/chalkbadger/stay-safe/actions/runs/45088116545) | [08ca918](https://github.com/chalkbadger/stay-safe/commit/08ca918b7c30adde8f81f0dbbcc330cc06ea8dec) |

On #146, a deliberately broken citation anchor failed the rule-index test. Reversing the sentence while keeping its links intact passed, as expected for a link check. The reviewed wording identifies the Cursor incidents and limits the Codex claim to an unmatched command. Its macOS 3.11 CI job passed on the second attempt. [Rule text](https://github.com/chalkbadger/stay-safe/blob/7ae0c97092c4fecd660812ade2574ae375ceb464/docs/rules.md#L10-L16) · [CI run](https://github.com/chalkbadger/stay-safe/actions/runs/45087916687)

On #147, either Windows hook field spelling produced the configured-program finding. Removing the snake-case alias in a disposable copy caused its cited test to fail. [Hook cases](https://github.com/chalkbadger/stay-safe/blob/4c2f87959b1cc2910e49574e97c3fd3afa5f779b/tests/each_risk_shows_its_cause/test_hooks.py#L86-L106)

## Repeat the three checks that caught the blockers

From the repository root on the final commit:

```sh
python3 -B -m unittest \
  tests.findings_say_what_to_do.test_what_to_do.WhatToDoTests.test_full_access_advice_matches_the_read_only_edit_when_another_file_sets_read_only \
  tests.see_every_connection_and_setting.test_skills_and_environments.SkillsAndEnvironmentsTests.test_permission_error_on_a_linked_skills_folder_reports_failure \
  tests.see_every_connection_and_setting.test_skills_and_environments.SkillsAndEnvironmentsTests.test_unreadable_parent_of_a_linked_skills_folder_reports_failure
```

The independent runs used synthetic files on macOS arm64 with Python 3.15.2. The live-permissions case ran as a non-root user. I ran `python3 check_tests.py` and the repository’s pinned Wirth validator at each reviewed head and again at the final main commit. All 244 tests and the three focused regression tests passed on final main. I built the wheel and source distribution from that clean commit. Both contain version 0.3.0 and the exact source stamp `08ca918b7c30adde8f81f0dbbcc330cc06ea8dec`.

The version bump prepares 0.3.0. Publication and verification of the public install are tracked in [release issue #149](https://github.com/chalkbadger/stay-safe/issues/149). The merge prerequisite for the Opus rerun is satisfied.
