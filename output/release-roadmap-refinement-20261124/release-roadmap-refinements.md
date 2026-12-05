# Smaller release roadmap

November 24, 2026 · [stay-safe at 5807d15](https://github.com/chalkbadger/stay-safe/commit/5807d1579c11eac3f2b2f064adbe862fa7f396d2)

**Published.** The goal is a first substantive reply to a challenge within two business days. Bounties are currently closed and the five outreach messages carry no offer. [#211 decision](https://github.com/chalkbadger/stay-safe/issues/211#issuecomment-7147107607) · [#215 decision](https://github.com/chalkbadger/stay-safe/issues/215#issuecomment-7147111098)

**Proposed.** Keep the report sample on #208, the challenge history and independent count on #211, and the pinned “start here” links on #215. These issues remain public after closure. The README links directly to the sample and index. Use one public install to satisfy #149 and #207. Keep #212’s four actual runs and #213’s single challenge link as agreed.

The #208 trade is visible. An issue comment shows the complete unedited Markdown report and its external evidence links. It does not demonstrate the saved HTML appearance, and some in-page jumps may be unavailable. The #211 trade is that challenge history lives on GitHub rather than in a downloaded checkout. Keep one row per case, including the historical bounty submissions and any unanswered challenges. [Report formats](https://github.com/chalkbadger/stay-safe/blob/5807d1579c11eac3f2b2f064adbe862fa7f396d2/docs/report.md#the-parts-of-a-report) · [Existing challenge route](https://github.com/chalkbadger/stay-safe/blob/5807d1579c11eac3f2b2f064adbe862fa7f396d2/CONTRIBUTING.md#share-feedback)

## Net impact

Across #207–#215, the live bodies contain **1,770 words** after the two published corrections. The proposal contains **1,165**, a cut of **605 words (34%)**. The previous review draft contained 2,131 words on the same basis. Counts include the untouched #212 and #213 and exclude section headings, posting footers and decision comments.

| Files | Release and outreach issues #207–#215 | Additional product work #199, #203, #204, #206 |
| --- | ---: | ---: |
| `README.md` | −3 to +4 | 0 |
| `.github/workflows/checks.yml` | +2 to +6 | 0 |
| `docs/report.md` | +1 to +2 for #213 | +15 to +45 for the pairing example |
| `docs/usage.md`, release version pins | 0 net, replace in place | +8 to +22 for CLI behavior |
| `harnesses/codex.md`, `contracts/claims.md` | 0 | +10 to +30 for pinned meanings and path disclosure |
| `stay_safe/codex.py` and config line attribution | 0 | +40 to +160 |
| `stay_safe/cli.py`, `stay_safe/report.py` and SARIF output | 0 | +65 to +200 |
| `tests/`, synthetic fixtures and any upload test support | 0 to +30 | +120 to +360 |
| **Estimated net authored lines** | **0 to +42** | **+258 to +817** |

The combined planning estimate is **roughly +260 to +860 authored lines**. These are estimates from the current requirements, not a measured diff. The low end reuses committed fixtures, including #199’s mixed finding and gap for #208. #206’s source-line mapping and repeat-upload proof create the widest uncertainty. A vendored copy of the currently published OASIS SARIF schema in its original formatting would add **3,389 data lines** separately. #204 still needs offline validation against the pinned official schema. [Existing README check](https://github.com/chalkbadger/stay-safe/blob/5807d1579c11eac3f2b2f064adbe862fa7f396d2/tests/runs_without_a_coding_agent/test_readme.py) · [Existing workflow](https://github.com/chalkbadger/stay-safe/blob/5807d1579c11eac3f2b2f064adbe862fa7f396d2/.github/workflows/checks.yml) · [Private export](https://github.com/chalkbadger/stay-safe/issues/204) · [Code Scanning follow-up](https://github.com/chalkbadger/stay-safe/issues/206) · [OASIS schema](https://github.com/oasis-tcs/sarif-spec/blob/main/sarif-2.1/schema/sarif-schema-2.1.0.json)

The four #212 runs, three independent people’s answered challenges, public install and repeat Code Scanning upload still take real work. Their evidence stays on the relevant issue or implementation PR. No generated sample, challenge-history file, new workflow for the badge or second launch tracker is needed.

## Proposed GitHub edits

The seven issue bodies and decision comments below are drafts. #212 and #213 keep their live text. Retitle #211 to “Index challenges and show who filed them” if its index moves to the issue. Other titles and labels carry forward.

## [#207](https://github.com/chalkbadger/stay-safe/issues/207) Release 0.3.x and keep the README pinned to it

### Now

The install instructions still point to v0.2.4. #149 and PR #150 prepared 0.3.0.

### Change

Publish the first 0.3.x after #199. Include #203, #204 and #206 if merged by then. Ship the rest in a later 0.3.x.

### After

I can install the advertised version and reproduce its report.

### Success

Use the existing publishing procedure. In a clean directory, install from PyPI and run the #199 fixture. Record the version, commit, finding, gap and exit 2 once for #149 and #207. Match the README and usage pins, tag, ZIP and release notes to each published version.

### Not included

New publishing procedures.

---
_Generated by [Claude Code](https://claude.ai/code)_

**Proposed decision comment**

Reuse the first public install as evidence for #149 and #207. #199 is the sole feature gate.

## [#208](https://github.com/chalkbadger/stay-safe/issues/208) Link a sample report from the README

### Now

The README shows an excerpt. Seeing a whole report requires an install.

### Change

Link “See a sample report” beside the excerpt to a permanent comment on this issue containing the CLI’s unedited Markdown output.

### After

I open the full report in one click, see a finding and an unchecked item, and can follow the rule to its evidence and challenge link.

### Success

Use a committed synthetic fixture under `tests/`, reusing #199’s if it fits. Record the revision, source form, command and exit 2 outside the report. Regenerate and compare the Markdown. Open the README link signed out. Preserve the existing zero-gap excerpt.

### Not included

Saved HTML presentation, hosting and an upload form.

---
_Generated by [Claude Code](https://claude.ai/code)_

**Proposed decision comment**

Use a rendered issue comment as the full sample. Readers can inspect it before installation. Saved-page styling and some in-page jumps are specific to HTML.

## [#209](https://github.com/chalkbadger/stay-safe/issues/209) README: lead with challengeability and state what stay-safe is today

### Now

The README asks three useful questions. Its challenge route appears below the quick start.

### Change

Rewrite the existing opening in a few lines. Keep the questions. Say what the pinned release reads for Codex and Claude Code, its Unix and pre-1.0 status, and how coding agents and people build and review it.

### After

Before installing, I know what the release covers and how to challenge a finding’s rule, source and evidence.

### Success

Check the rendered opening against the pinned release, usage and product docs. Link the existing challenge form, full scope and Wirth. Keep the install and excerpt checks passing.

### Not included

Adoption counts, “alpha” wording and a wider README rewrite.

---
_Generated by [Claude Code](https://claude.ai/code)_

**Proposed decision comment**

Edit the existing opening and keep the reader questions and quick start.

## [#210](https://github.com/chalkbadger/stay-safe/issues/210) Run the checks on main and show the result

### Now

Checks runs on PRs. Its recovery job fetches the PR head archive.

### Change

Enable pushes to `main` in the same workflow. Link its `main` push badge from the README.

### After

I can follow the badge to the checks for the pushed commit.

### Success

Run the full matrix on both events. Fetch the PR head repository and SHA, including forks, or the pushed repository and SHA. Link both passing runs after merge.

### Not included

Additional checks, platforms or workflows.

---
_Generated by [Claude Code](https://claude.ai/code)_

**Proposed decision comment**

Use one workflow and badge. The archive check needs the correct source on each event.

## [#211](https://github.com/chalkbadger/stay-safe/issues/211) Index challenges and show who filed them

### Now

Challenges and responses are spread across issues and the historical bounty thread.

### Change

Keep one public index in a maintainer comment on this issue. Link it from the README’s “Challenge a finding” section. Say “We aim to give challenges a first substantive reply within two business days.”

### After

I can find what was disputed, the response, the filer’s relationship and the current independent count, including zero.

### Success

At a recorded date reconcile all open and closed `challenge` issues and identifiable submissions in #109. Give each case one row linking its original record and outcome, including pending cases. Apply the product attribution rules, record paid or bounty involvement, and identify unverified relationships. Count #214’s qualifying cases here.

### Not included

Recruitment, new bounty terms and the phrase “peer reviewed.”

---
_Generated by [Claude Code](https://claude.ai/code)_

**Proposed decision comment**

Use this issue as the public index and update the same comment when cases change. The two-business-day first-reply goal is already recorded.

## [#214](https://github.com/chalkbadger/stay-safe/issues/214) Get the first independent challenges

### Now

The project needs public examples of independent challenges receiving an answer.

### Change

Once #211 is available, invite unpaid people outside project ownership to challenge a claim. Tell invitees their submissions, relationships and responses will be public.

### After

I can read three different people’s challenges and the maintainer’s answers in the #211 index.

### Success

Link three filed and substantively answered cases from three people whose recorded relationships establish independence. Record each once in #211. Keep this launch item open until three qualify.

### Not included

Paying for submissions or counting invitations, automated submissions or unverified cases. #215 tracks the five separate maintainer messages.

---
_Generated by [Claude Code](https://claude.ai/code)_

**Proposed decision comment**

Count people whose challenges received answers, using the attribution and evidence already in #211.

## [#215](https://github.com/chalkbadger/stay-safe/issues/215) Track prelaunch product, release and outreach readiness

### Now

Publishing the first release, contacting maintainers and launching publicly require different evidence.

### Change

Use this issue as the pinned “start here” tracker. Link the [challenge form](https://github.com/chalkbadger/stay-safe/issues/new?template=challenge.yml) and #205. Keep evidence in the issue that owns it.

### After

I can see which milestone is ready and follow its evidence.

### Success

- [ ] **First 0.3.x** — #207 verifies a public release containing #199, its only feature gate.
- [ ] **First maintainer outreach** — #207’s first release, #208, #209, #211, #212 and #203. The audr, AIHound, Betterleaks and agentscrub messages each quote the tool’s exact command and one-line observed result from #212. The Snyk Agent Scan message identifies #203’s saved data.
- [ ] **Public launch** — all retained work above, plus #204’s released private export, #206’s alert on the correct repository file and line with the same identity on repeat upload, #210’s `main` checks and badge, #213’s challenge link, #214’s three answered independent challenges and this pinned tracker.

### Not included

Bounties are currently closed (#109). These messages carry no bounty offer. Sending the five messages is separate work. #205 records parked #200–#202. Contact with clauditor, AgentShield, Trail of Bits skills and Cisco skill-scanner waits for a published claim about each.

---
_Generated by [Claude Code](https://claude.ai/code)_

**Proposed decision comment**

Pin #215 itself and keep each milestone’s evidence with its owner. Bounties are currently closed.
