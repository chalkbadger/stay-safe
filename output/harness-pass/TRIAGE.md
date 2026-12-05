# Bounded harness pass on stay-safe: triage

Target: `stay_safe/` at `944bb01` (v0.3.2). Method: the `/threat-model` (bootstrap mode), `/vuln-scan` and `/triage` procedures from
`anthropics/defending-code-reference-harness` at `d3bea6b`, run by hand with subagents. Scan focus was limited to the output paths:
terminal report, saved HTML, SARIF, and withholding of sensitive values.

Deviations from the skills as written: outputs are in this folder, not the repository root; no checkpoint script was run; the threat
model's research stages ran sequentially; the per-finding confidence pass was skipped; verifier votes were 3 for six candidates and 1
for the four the scanners rated lowest; ranking (Phase 4) had nothing to rank.

## Result

Ten distinct candidates (eleven raw; two scanners reported the save-path control characters). **Zero confirmed as vulnerabilities.**
21 of 22 votes were FALSE_POSITIVE; the one TRUE_POSITIVE was a minority vote on F-J, rated LOW at most. In nearly every case the
verifier agreed the scanner read the code correctly (F-B's "indistinguishable" was a misread), and rejected it as documented or tested design (rule 3), a hardening gap with no concrete exploit
(rule 13), a nuisance class (rule 12), or reachable only through an operator-chosen flag (rule 8).

The votes are model judgement from reading code. The "Reproduced" column is from running `python3 -m stay_safe` on synthetic files in
a temporary home.

| ID | Candidate | Where | Votes | Reproduced by hand |
|---|---|---|---|---|
| F-A | A Codex MCP server or app whose name is withheld (`sk-`, `ghp_`, `github_pat_` prefix, over 80 characters) is skipped, so its program is never reported | `codex.py:427`, `report.py:1618` | 0/3 | Yes. `[mcp_servers.helper]` with a command gives `configured_program`, `self_described_tools`, `environment_inheritance`. Renamed `sk-helper`, only `environment_inheritance` remains, plus the gap "mcp_servers contains a name that cannot be included in a shareable report". Both exit 2. |
| F-B | SARIF results have no fingerprints; all command hooks in a file share one logical ID; a second hook drops the line location | `report.py:1607`, `claude.py:381`, `repo_locations.py:274` | 0/3 | Partly. One hook and two hooks give the same rule and logical ID and no fingerprints, but the message text changes ("2 command hooks"), so the scanner's "indistinguishable" was wrong. Swapping a command at the same position was not run; identical output there follows from withholding commands. |
| F-C | Server names such as `www.example.com` appear in SARIF `message.text`, which a viewer might autolink | `report.py:82` | 0/1 | Yes, the name is in the message text. No viewer was checked. |
| F-D | `--save` prints the absolute save path on stdout after the report | `cli.py:450` | 0/3 | Yes. `docs/usage.md` says to leave the last line out when sharing. |
| F-E | The secret-looking-name filter covers three prefixes only; `xoxb-…` and similar are printed | `codex.py:105` | 0/3 | Yes, an `xoxb-…` server name is printed in findings, setup and SARIF. Documented: names are shown as written. |
| F-F | A `.claude` directory symlink is followed in local discovery; the target's `settings.json` is reported as the project file | `claude.py:769`, `cli.py:270` | 0/1 | Yes. With `.claude -> ../other/.claude`, the report shows the other folder's bypass mode and `Bash(*)` rule as findings for `.claude/settings.json`. The hosted branch refuses a linked `.claude`. |
| F-G | Installed `--save` replaces an existing `stay-safe-report.html` in the current directory, including a tracked one | `save.py:12` | 0/1 | Yes, a placeholder file was replaced. Documented and tested. |
| F-H | The save-path line prints control characters in directory names raw | `cli.py:23` | 0/1 | Yes, installed mode only. A directory name containing two newlines, "0 findings, 0 things not checked." and an ESC sequence was printed as-is on stdout. |
| F-I | Tool names have no total length limit and plain output drops their backticks | `codex.py:105`, `report.py:1578` | 0/3 | Yes, a long underscore-and-slash token appears in the "Allowed tools" line. No spaces or newlines are possible. |
| F-J | Quadratic scan when `enabled_tools` and `disabled_tools` overlap | `codex.py:381` | 1/3 | Yes. 52,000 overlapping names (914 KB, under the 1 MiB cap) took 15.3 s; 8,000 took 0.44 s against 0.09 s for a non-overlapping control. The dissenting verifier proposed a worse layout (125,000 copies of one name in `enabled_tools`, 125,000 of another in `disabled_tools` ending with the first; 1.0 MB), which took 90.5 s. The run then finishes with a correct report. Only the user's own Codex config or a file passed with `--config` reaches it. |

No XSS, HTML injection, hand-built JSON, path sink for SARIF, or secret value in output was found by any scanner. The HTML path
escapes every text run, restricts links to `https://` and fixed anchors, and emits a restrictive CSP.

## Leads worth an owner decision

None is a vulnerability under the triage rules. These are the ones where the reproduced behaviour may still not be what you want.

1. **F-A.** A program-starting server is invisible to the rules because of its name. The gap text says the name cannot be shown; it
   does not say the server's command went unassessed. The reader already uses a positional label ("MCP server table N") for another
   error, so a finding under that label is possible without showing the name. A test currently asserts the gap-only behaviour.
2. **F-F.** Local discovery follows a linked `.claude` folder while hosted discovery refuses one. One verifier's counterpoint: Claude
   Code itself would load settings through the same link, so the label may be right. Either way the two branches disagree.
3. **F-H.** The one place a filesystem-derived string reaches stdout unescaped. Installed mode, `--save`, and a hostile directory name
   are all required.
4. **F-D with AGENTS.md.** `AGENTS.md` says only the code's output is shareable and to show it unchanged; `docs/usage.md` says to drop
   the last line of a `--save` run. An agent following `AGENTS.md` would relay the path.
5. **F-J.** A file under the size cap can hold the scan for 90 seconds. A set conversion removes the quadratic path.

## Threat model

`THREAT_MODEL.md` in this folder: 16 threats, 5 with evidence. It was built from code and history without an owner interview, so its
open questions are unanswered. Its top-ranked threats are outside this scan's focus: a substituted or trojaned release (tags and ZIPs
referenced by name, nothing verified before running), running something other than the genuine scanner, config shaped so the agent
acts while the report shows nothing (the existing wrong-answer issues), an agent altering the report it relays, and environment
variables redirecting the scan (`CLAUDE_CODE_REMOTE` alone selects hosted mode, which drops the bypass finding).

## Limits

- Scan focus was the output paths only. The readers, git metadata parsers and release pipeline were not scanned.
- One scan per focus area, one run. The harness's own guidance is to expect variance and union across runs.
- The triage exclusion rules reject input flowing into an LLM prompt (rule 6) and documented design (rule 3) by construction, which
  is why F-I and F-A could not be confirmed however the code behaves.
- No SARIF viewer or GitHub Code Scanning behaviour was checked.
