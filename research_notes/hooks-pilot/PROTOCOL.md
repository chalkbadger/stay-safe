# Hooks pilot: protocol

Written on 2026-12-07, before any pilot file was read.

## Question

In the most-starred public repositories that commit Claude Code project settings with hooks, what do those hooks do on the machine of someone who opens the repository?

## Sample

1. Walk public, non-fork GitHub repositories in descending star order (GraphQL repository search, `sort:stars-desc`).
2. For each, read `.claude/settings.json` at the root of the default branch, if present.
3. A repository enters the sample when that file parses as a JSON object with a non-empty `hooks` object.
4. Stop at 100 sampled repositories, or after 20,000 repositories walked, whichever comes first.

Recorded along the way: repositories walked, repositories with the file, repositories whose file does not parse, repositories with hooks.

The 80 files from the earlier targeted search are not part of this sample.

## What is read

- The settings file.
- Each file in the repository that a hook command names by a relative or `$CLAUDE_PROJECT_DIR` path.
- Nothing is run. Scripts that those scripts call are not followed.

## Categories, fixed in advance

Per hook entry: event; type (command, http, prompt, other); whether the command names a repository script, an inline command, or a package runner (`npx`, `uvx`, `bunx`, `pnpm dlx`).

Per repository, from the command text and the scripts it names (text signals, then a hand read of every flagged line in categories 5 to 9):

1. Notification or sound
2. Guard: can block or steer a tool call
3. Session notes or context for the agent
4. Formatter, linter, type check or tests
5. Installs packages or runs a package fetched at run time
6. Network call (`curl`, `wget`, `gh`, `git fetch/pull/push/clone`, HTTP libraries)
7. Lasting change outside the session (`git config`, shell startup files, schedulers, agent settings files)
8. Writes outside the project folder (home directory, temp folders)
9. Reads `.env` files or credential stores
10. Names a script that is not in the repository

## Reporting

Totals and method only; no repository is named in anything published. A serious finding is reported privately to the repository. Statements take the form "this file configures", not "this happened".

## Amendment 1: full run (2026-12-07, written before any full-run file was read)

### Why the walk changes

The pilot walk used 1,000-result search windows chained by a star ceiling. GitHub's own count for repositories above the pilot's cutoff is 10,793; the walk saw 7,108. The pilot sample is therefore "the first 100 found among about two thirds of those repositories", not the first 100 in strict star order. Its counts of repositories walked are too low by the same share. The reason for the shortfall is not established.

### Sample for the full run

1. Cover every public, non-fork repository with at least 500 stars, in star bands (`stars:A..B`) narrow enough that GitHub reports at most 1,000 repositories per band. A band is complete when the repositories received equal the count GitHub reports for it; the shortfall is recorded per band.
2. Read `.claude/settings.json` at the root of the default branch, as before.
3. The sample is the 1,000 most-starred repositories whose file parses as a JSON object with a non-empty `hooks` object, plus any tied with the 1,000th. If fewer than 1,000 exist at 500 stars or more, the sample is all of them; the floor is not lowered.

### Reading at this scale

- Categories and text signals are unchanged, with two additions fixed here: a script that checks `CLAUDE_CODE_REMOTE` is marked cloud-gated, and a hook command that itself starts a package runner is counted separately from a script that mentions one.
- Hand reading every flagged line is not feasible at this size. For each of categories 5 to 9, a random sample of 30 flagged repositories (Python `random.Random(20261207)`, drawn from the sorted list of flagged repository names) is hand read, and the share that holds up is reported beside the text-signal count.
- Every repository flagged for sending data to a host other than a package registry or its own git remote is hand read.

## Amendment 2: how often hooks change (2026-12-07, written before any commit history was read)

### Question

How often do the files an audit of a repository's hooks would cover change on the default branch?

### What is read

- For each of the 659 sampled repositories, the commit list GitHub returns for `.claude/settings.json` and for each hook script fetched in the full run (`commits?path=`). Only commit ids, dates and author names are read.
- For commits to `.claude/settings.json` in the last 365 days, the file at that commit and at the commit before it, to tell whether the `hooks` object changed. If there are too many to fetch, a random sample of repositories (same seed as Amendment 1) is used and the size stated.

### Measures, fixed here

- Windows end on 2026-12-07: the last 90 days (from 2026-09-08) and the last 365 days (from 2025-12-07). Dates are committer dates.
- A change is a commit that touches any script the hooks name today, or a settings commit that changes the `hooks` object. Settings commits that leave `hooks` unchanged are counted separately.
- Per repository: changes in each window, days with at least one change, and changes per month over the part of the window in which the settings file existed.
- Reported: the share of repositories with no change in 90 days, the median and upper tail of changes per month, the total across all 659, and the same by star band.

### Known limits, stated before collection

- Only scripts named by today's hooks are followed, so scripts dropped from hooks earlier are missed and past change is undercounted.
- Scripts called by scripts are not followed.
- Committer dates are not merge dates; a change merged by a merge commit carries the date it was written.
- A squashed pull request counts as one change.

## Amendment 3: corrections and publication (2026-12-07, after the results were known)

- The stay-safe tally counted only command hooks. It now counts every hook type. All 2,139 hooks the survey parsed appear in stay-safe's reports, 3 of them marked as skipped by Claude Code.
- Of the 659 files, 655 have at least one hook, 3 have an empty hook list and 1 has hooks in a form the survey could not parse.
- 408 files had the missing permission mode as their only gap. An earlier summary wrongly gave that reason for all 649.
- The package-runner count was redone by hand. See `package_runner_hand_check` in `results-full.json`.
- The owner decided to publish the data and name the repositories. The earlier rule to publish totals only no longer applies.
