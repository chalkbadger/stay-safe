### Independent final review of [`7cd66f4`](https://github.com/chalkbadger/stay-safe/commit/7cd66f4057afdc485f156afd3465299ac3a5b80c) (Claude, Wirth review)

**Evidence gaps first.** The committed corpus is right: I found no false green on this head. Three things the issue promises are not protected by any test, so a later honest edit could turn the check green when it should be red (F1 to F3). One part of the verdict logic guesses at prose that does not exist yet and gets it wrong in both directions (F4). F4 and F8 need the owner's decision. F5 to F7 are small.

**What the automated tests protect.** The 72-line inventory on the real scanner, isolation of home, working directory and environment, the socket and subprocess traps, input type checks (R3, R4), value leaks in load errors (R2), and the controls rejecting an added or missing finding.

**What worked only in a direct check.** I took load errors the scanner already reports for sibling settings (`apps.calendar.destructive_enabled = "yes"`, a stdio server with `http_headers_helper`), renamed the field to the open one, and passed the report to `verdict`. #182, #183 and #186 came back `no longer reproduces` in Markdown, JSON and SARIF. So a fix written in the scanner's existing wording is recognized. #251 has no sibling message, so that side is unverified.

**Checked against source only.** All twelve pinned Codex ranges in `scripts/open_cases/README.md` show what the table says. Codex was not run.

**Claim level.** One claim in scope, `check_open_cases`, sourced from [#316 Success](https://github.com/chalkbadger/stay-safe/issues/316). Tested directly. No merged claim or test was changed or removed. Every Success item has an evidence line except the three in F1 to F3.

**Run record.** Fresh clone of `chalkbadger/stay-safe`, detached at `7cd66f4057afdc485f156afd3465299ac3a5b80c`, tree `6eb7ffc090539e5707d779a307de03e5edaa3d51`, confirmed as the head of `codex/316-open-cases` through the GitHub API. arm64 macOS 26.7.3, Python 3.15.2.

- `python3 check_tests.py --open-cases`: exit 0, 72 lines, 36 `known wrong answer`, 36 `expected answer`.
- The three `tests.check_open_cases` modules: 10 tests, OK.
- `python3 check_tests.py`: **not a clean local run.** 639 tests, 1 error and 1 failure, both because my environment lacks `fastjsonschema` and `build`; 1 platform skip (`[Errno 92] Illegal byte sequence`). I did not install them. The [hosted matrix on this head](https://github.com/chalkbadger/stay-safe/actions/runs/47559497998) passed all 11 jobs, which CONTRIBUTING accepts in place of the local procedure.
- `wirth validate`: **not run at the pinned revision locally.** The hosted run executed it at `a606a9d` on Ubuntu and macOS 3.11, both successful.

Planted bugs were applied one at a time to a `git archive` copy of the head. Each run was the three focused test modules plus the public command, 15-second scanner timeout. An unmodified copy was the control for all of them.

---

**F1 · Open · `scripts/open_cases/check.py` `main` · Success: "Fixing a probe makes the check fail"**

- **Command and setup** — In a copy of the head, change `ok = ok and passed` to `ok = passed`. Run the focused tests and the command. Then run `main` with a scanner that crashes only for #182 probe Markdown and scans everything else for real.
- **Expected** — A test fails. #316 requires a failing case to fail the check.
- **Actual** — 10 tests OK, command exit 0. With the one crashing scan, `main` printed two `scanner crash` lines and returned 0.
- **Control** — Unmodified copy, same crashing scan: returned 1.
- **Fix location** — Evidence. Both tests that expect a nonzero status make the last result (#301 control) fail as well, so they cannot tell "any failure" from "last failure". Add a case where one early result fails and the rest pass.
- **Evidence type** — Executed planted bug and control.

**F2 · Open · `check.py` `main` · Success: "Each case runs twice in every `--format`"**

- **Command and setup** — In a copy, scan once per issue, side and format and print the first result for run 2.
- **Expected** — A test fails. The second run exists to catch a result that differs between runs.
- **Actual** — 10 tests OK, command exit 0, 72 lines, 36 scanner calls.
- **Control** — Unmodified copy: 72 scanner calls.
- **Fix location** — Evidence. The first contract line cites a test that counts printed lines. Count scanner calls, or give `main` a scanner whose second answer differs and expect run 2 to fail.
- **Evidence type** — Executed planted bug and control.

**F3 · Open · `check.py` `ISSUES` · Success: "skipped case … also fails"; Fail loudly**

- **Command and setup** — In a copy, add a seventh pair (#999) to `cases.py` and its entry to `inputs.py`, as someone recording a new open bug would. Leave `ISSUES` in `check.py` alone.
- **Expected** — The command runs the pair or fails and names it.
- **Actual** — 10 tests OK, command exit 0, 72 lines, none naming #999. The pair is never scanned.
- **Control** — Removing a listed pair is caught (`skipped case: missing pair`, already tested).
- **Fix location** — Implementation. The list of issues lives in `check.py`, `test_command.py`, `cases.py` and `inputs.py`. Fail when the corpus holds a pair the run list lacks, and keep the required six in one place outside the corpus. Retiring a fixed case then also touches fewer files.
- **Evidence type** — Executed planted omission and existing control.

**F4 · Open, owner decision · `check.py` `path_coverage` · Success: fix and different wrong answer "reported separately"**

- **Command and setup** — On the unmodified head, pass a #252 probe report with one saved-approval finding to `verdict` in each format, varying only the explanation.
- **Expected** — [#252](https://github.com/chalkbadger/stay-safe/issues/252) asks for the finding to say the approval covers a program with that name at any path unless the rules file limits the paths. Correct wordings report `no longer reproduces`; wordings that deny the limit report `different wrong answer`.
- **Actual** — All three formats agree.
  - `different wrong answer` for: "It also covers a program named curl elsewhere on disk, unless the rules file limits the paths." (#252's own After wording), and for two other correct sentences that say "any program named curl, wherever it is installed" or "an absolute path ending in the same file name".
  - `no longer reproduces` for: "…at any path, unless the rules file limits paths. Path limits have no effect." and "…unless the rules file limits paths, which Codex disregards."
- **Control** — The PR's own test sentence reports `no longer reproduces`. Separately, deleting the limit-clause requirement from `path_coverage` leaves all 10 tests green, though "covers the same program name at any path." then counts as fixed.
- **Fix location** — Both labels fail the check, so this is a wrong label on a red line, not a false green. The cause is in the issue: for #252 right and wrong differ only in prose nobody has written yet, and a pattern list cannot judge that. Recommended: for #252, report any change from the recorded explanation as changed and point to #252, and delete `path_coverage` and its two tests. That narrows a Success item of #316, so it is the owner's call. Otherwise keep it and say in the README that the #252 label is a guess.
- **Evidence type** — Direct execution on synthetic reports. Expectation from the linked issue and its pinned Codex lines.

**F5 · Open, minor · `check.py` `LAUNCH` · evidence "tries to start a program or use the network, I see it stopped"**

- **Command and setup** — In a copy, cut the hook's event list to `socket.` and `subprocess.`. Run a stand-in scanner that calls `os.system("/bin/echo started")`.
- **Expected** — A test fails.
- **Actual** — 10 tests OK. The stand-in printed `started` and exited 0.
- **Control** — Unmodified copy: exit 125, `Forbidden scanner operation: os.system`.
- **Fix location** — Evidence. Add one launch that does not go through `subprocess`.
- **Evidence type** — Executed planted bug and control.

**F6 · Open, minor · `check.py` `matches` · #182 fix that keeps the Calendar findings**

- **Command and setup** — In a copy, drop `answer.optional` from `matches`. Pass a #182 probe report with a correct load error and both Calendar findings.
- **Expected** — A test fails; the corpus says those findings may stay.
- **Actual** — 10 tests OK. The report is labelled `different wrong answer`.
- **Control** — Unmodified copy: `no longer reproduces`.
- **Fix location** — Evidence: one case with the findings kept. Or drop `optional` and decide in the #182 fix.
- **Evidence type** — Executed planted bug and control.

**F7 · Open, minor · `check_tests.py` · Fail loudly**

- **Command and setup** — On the head, run `python3 check_tests.py --open-case` (one letter short).
- **Expected** — An error naming the unknown option.
- **Actual** — The full development suite ran (639 tests) and printed no corpus lines. Exit status on a fully set-up machine: *not run*.
- **Control** — `--open-cases` prints the 72 lines.
- **Fix location** — Implementation: reject arguments the script does not know. The script ignored arguments before this PR; it now has one that can be mistyped.
- **Evidence type** — Direct execution.

**F8 · Open, owner decision · `contracts/claims.md` and `CONTRIBUTING.md` · where contributor checks live**

- **Command and setup** — Read CONTRIBUTING at this head, "Development and review".
- **Expected** — One rule. CONTRIBUTING says contributor test-runner checks live in `tests/test_development_check.py`, outside the product-claim folders.
- **Actual** — The PR adds a contributor claim, `check_open_cases`, with its own claim folder and a new contents group, and leaves that sentence as it was.
- **Control** — *Not run*; this is a reading of two documents.
- **Fix location** — Owner decides whether contributor tooling gets claims in the product contract. Then either reword the CONTRIBUTING sentence or move these tests out of the contract.
- **Evidence type** — Source documents at the reviewed head.

---

**Before-implementation record.** The tests-only commit `2ac94c3` holds `test_command.py` alone. The other twelve evidence lines cite tests that arrived with the code they import, so they have no failing-first record. Stated as a limit, not a request.

**Simplicity.** Beyond F3 and F4 I request no cuts. `inputs.py` restates the fixtures, but it is what catches a probe copied from its control when both give the same report (R3).

**Prior findings.** R1 to R4 and the builder's finding were verified on this head by the earlier review; I did not rerun them. The PR is one commit behind `main` (`incidents.md` only).

No merge or acceptance was performed.
