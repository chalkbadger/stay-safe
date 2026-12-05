# stay-safe project profile (local checkout, December 5, 2026)

Method and scope note (read first). All findings come from static reading of the checkout at `/Users/gmw/Downloads/working/stay-safe`, `git log`/`git show`, and read-only `gh` queries against `chalkbadger/stay-safe`. No project code was run. Two states exist and are kept apart below:

- **LOCAL** = working tree at HEAD `b3ef8a0` (2026-11-26, "Report Claude Code helper commands…", PR #241). 388 commits, 154 tracked files. `pyproject.toml` says version 0.3.0. Only uncommitted tracked change: `incidents.md` (+56 lines, I35–I43).
- **REMOTE** = `origin/main` as already present in the local object store, `a3f0771` (2026-12-05), **398 commits ahead of LOCAL**, version 0.3.2 (released 2026-12-05). Read via `git show origin/main:<path>` and `gh`. I did not read the remote code line by line; remote facts are limited to file lists, diffs stats, headings, and selected files.

Source shorthand: `L:<path>` = file in the local checkout (absolute prefix `/Users/gmw/Downloads/working/stay-safe/`); `R:<path>` = https://github.com/chalkbadger/stay-safe/blob/main/<path>; issues/PRs = https://github.com/chalkbadger/stay-safe/issues/N.

---

## Q1. What exactly does the diagnostic check, by what mechanism, and what does a finding look like? How does it separate "configured value" from "confirmed live state"?

### Takeaway
stay-safe is a zero-dependency, read-only Python static analyzer of coding-agent *configuration files* (Codex `config.toml` + saved approval rules; Claude Code `settings.json`), not of code or live behavior. A reader turns each file into catalog entries carrying boolean "facts"; ten fixed rules (LOCAL) fire when a fact is true; each finding names rule ID, entry ID, configured value, cited incidents ("reported, not verified"), and concrete edit advice, while everything unparsed or unknowable becomes an "inspection gap" that forces exit status 2. Values (commands, URLs, tokens, env, paths) are withheld by construction; names are shown as written.

### Cited Findings

**What it is / audience**
- README pitch: "Check your Codex settings and saved approvals with three questions in mind": what have I allowed, which actions happen on their own vs. need approval, what to change. "pre-1.0 tool for Unix"; 0.2.4 = Codex only, 0.3.0 adds Claude Code user settings. "It can't confirm live connections or what the agent will allow." — L:README.md
- REMOTE README headline is now "What can Codex or Claude Code do without asking you?"; primary entry route is a paste-in prompt for Codex/Claude Code that downloads a pinned ZIP (v0.3.2) and runs `python3 -I -B <path>/stay_safe`; Python 3.9+ on REMOTE (a vendored `stay_safe/_tomli/` was added) vs. 3.11+ on LOCAL. — [R:README.md](https://github.com/chalkbadger/stay-safe/blob/main/README.md), `git diff --stat HEAD origin/main`
- Package description: "Read Codex configuration files and print a shareable safety report"; Apache-2.0; console script `stay-safe = stay_safe.cli:main`; no runtime dependencies. — L:pyproject.toml, L:docs/usage.md
- Part of "chalkbadger, which works on AI safety through adversarial peer review"; coding agents write/review changes using the sibling project Wirth; maintainer (@weiks) decides merges. — L:README.md, L:CONTRIBUTING.md

**Inputs and discovery (LOCAL)**
- Codex default: `config.toml` and `rules/default.rules` under `$CODEX_HOME` or `~/.codex`. Not read but reported as gaps when present: other `.rules` files, `hooks.json`, `plugins/cache`, `skills/` (looks only for a `SKILL.md`, depth ≤ 6, skips hidden folders), `environments.toml`, `/etc/codex` system config. — L:docs/usage.md, L:stay_safe/cli.py
- Claude Code: `settings.json` under `$CLAUDE_CONFIG_DIR` or `~/.claude`, plus `.claude/settings.json` in the current folder (project scope). `settings.local.json`, managed settings, `.mcp.json`, plugins, account data are outside discovery (LOCAL). — L:docs/usage.md, L:harnesses/claude-code.md
- CLI options: `--config FILE` (repeatable, each an independent snapshot labelled `config-1`, `config-2`…), `--rules FILE` (one, Codex only), `--workspace DIR` (compare Codex writable roots with the project's `.codex`), `--agent codex|claude`, `--format markdown|json|sarif`, `--save` (HTML page). With nothing selected it reports every agent whose settings folder exists. — L:stay_safe/cli.py, L:docs/usage.md
- Files named `.claude.json` or `.credentials.json` are refused and become an inspection gap ("Claude Code account and credential files are excluded"). — L:docs/usage.md, L:stay_safe/codex.py (`exclude_account_files`)
- Inputs are opened with `O_NOFOLLOW` (symlinks refused → gap), must be regular files, ≤ 1 MiB, valid UTF-8; raw OS errors are withheld. — L:docs/usage.md, L:stay_safe/codex_rules.py

**Mechanism**
- Pipeline: `read_file` (per-harness Reader) → entries `{id, kind, observations, facts}` + gap strings → `rules.evaluate(entries)` emits one risk per (entry, rule) where `entry["facts"][rule.id] is True` → `report.py` renders. — L:stay_safe/rules.py, L:stay_safe/report.py (`inspect`)
- Saved Codex approvals are matched by a single regex, `prefix_rule(pattern=[...], decision="allow")`, one line each; any other non-comment line is a gap ("Rules contain lines that are not inspected"). Only the first token is shown, and only if it is on a fixed 26-program list (git, gh, npm, …, curl, wget, ssh, bash, sh, rm, mv, cp, chmod); a one-token pattern is labelled "broad: one-token prefix". — L:stay_safe/codex_rules.py
- Unknown/unsupported settings: appearance/model preferences are skipped silently; any other unsupported setting is an inspection gap; only documented field names are echoed, other names withheld. — L:harnesses/claude-code.md ("Other fields" row), L:stay_safe/claude.py

**Rules (LOCAL: 10; REMOTE: 11)**
- LOCAL rule IDs with cited incidents: `saved_approval` (I26, I30), `commands_without_prompts` (I2, I3, I24), `unrestricted_filesystem` (I1, I3, I32, I20, I33), `writable_project_settings` (I20, I33), `configured_program` (I13, I14, I19, I33), `automatic_tools` (I15, I20), `destructive_tools` (I7, I8), `network_access` (I15, I21), `self_described_tools` (I15, I21; "Documented in source, not yet observed"), `environment_inheritance` (I23). — L:stay_safe/rules.py, L:docs/rules.md
- REMOTE adds `inline_bearer_token` (Codex `mcp_servers.*.http_headers`; cites I7) and rewords `automatic_tools`. — `git diff HEAD origin/main -- stay_safe/rules.py docs/rules.md`
- Claude Code findings reuse the same rule IDs (hook `command` → `configured_program`, hook `http` → `network_access`); Claude groups are "Shell commands and permission mode", "Network access", "Programs Claude Code starts". — L:stay_safe/claude.py (`FACTS`), L:stay_safe/claude_report.py (`GROUP_LABELS`)

**Severity model**
- There is no numeric severity or score. Findings are ordered by three named groups plus "Not ranked": (1) "Nothing stands between a mistaken or injected instruction and your computer"; (2) "Network access, credentials, and connected tools"; (3) "Something else has to be tampered with first"; Not ranked = source-only rules "not yet seen in a live run… That does not make them minor." "The order is not a score." — L:docs/report.md#the-order-of-findings
- SARIF emits every finding at `level: "warning"`. — L:stay_safe/report.py (`sarif_run`)
- Exit status: 0 = supported fields in selected files were inspected ("not a safety score"); 2 = report names inspection gaps, or invalid arguments. Findings alone do not change the exit status. — L:docs/usage.md#exit-status, L:stay_safe/cli.py

**Finding shape**
- Rendered finding parts: bold headline in user terms; *How it has gone wrong* (incident summary + links, tagged "(reported, not verified)"); *What to do* (a lower-friction option where the meanings table backs one, and a stricter one); *Change it* (where in the file, or a ready prompt to give the agent: "Edit `<config-1>` to set … show only what you change"); optional *Check* that changes nothing; final line `Rule <id> · setting <config-N:key> = <value>`. — L:docs/report.md#example-finding
- JSON report fields (LOCAL, `format_version: 3`): `harness`, `provenance`, `scope` (list of limits), `file_inspection` ("incomplete" | "complete for supported fields"), `catalog` (entries without internal facts), `risks` (each: `rule`, `entry`, `explanation`, `incidents`, `configured_evidence`, `rule_source`, `interpretation_source`), `incident_status` ("reported, not verified"), `incident_links`, `inspection_gaps`. Two agents → outer `{"reports": [...]}`. — L:stay_safe/report.py (`inspect`, `render_all`)
- Entry IDs are config keys prefixed with the snapshot label (e.g. `config-1:approval_policy`, `rules-1:prefix_rule.N` with physical line number). — L:docs/report.md#entry-ids
- Provenance: the report ends with the stay-safe commit and format version; the commit is read from `.git` files directly (never by running Git), from `stay_safe/release.txt` (filled by `git archive` `export-subst`) for ZIPs, or `package.txt` for wheels; JSON carries `tool_revision`/`rules_revision` SHA fingerprints of the source, harness tables and incidents file. — L:docs/report.md, L:stay_safe/provenance.py

**Inspection gaps ("Not checked")**
- Each gap says what is missing, why, and what to do, with its source label; unknown gaps fall back to "Review this part of your setup yourself." A report with no warnings "does not mean the setup is safe." — L:docs/report.md, L:docs/product.md, L:stay_safe/report.py (`GAPS`, `UNKNOWN_GAP`)
- Examples of gap triggers: absent `permissions.defaultMode`; `permissions.ask`/`deny` present (matches not evaluated); `mcp_tool` hooks (MCP servers outside Claude reader coverage); undocumented hook event; unreadable/symlinked file; unknown revision; incomplete fingerprint; missing incident citation. — L:stay_safe/claude.py, L:stay_safe/report.py

**Redaction / "private findings"**
- Withheld: account, endpoint, environment, saved-approval command (except a first word on the program list), other command/argument values, hook commands/args/URLs/prompts/`if` rules/matchers, writable-root paths, input file paths (auto-discovered files are named by convention, e.g. `~/.codex/config.toml`; explicit ones as `<config-1>`). — L:docs/report.md#full-scope, L:harnesses/claude-code.md
- Shown as written: server, app, tool, provider names — the report tells users to review these before sharing and to reproduce with made-up names if private. Tool names that "look like" secrets or exceed a pattern (`[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}`) are withheld. — L:README.md, L:stay_safe/codex.py (`NAME`), L:stay_safe/report.py (`WITHHELD_NOTE`)
- Tests seed "hard words" (`sk-private-secret`, `ghp_private-secret`, `github_pat_private-secret`, an email, `/private/path`, flags, newline/pipe values) and assert they never appear in any output format. — L:tests/support.py (`HARD_WORDS`), L:tests/share_without_exposing_secrets/

**SARIF 2.1.0 export (PR #219, issue #204)**
- One run per agent; `tool.driver.name = "stay-safe"`; rules carry `id` and `helpUri` → `docs/rules.md#<rule>` at the reported commit; each result = `ruleId`, `level: warning`, `message.text` = rule explanation, a `logicalLocations[].fullyQualifiedName` = entry ID (no physical file path); inspection gaps become `invocations[].toolExecutionNotifications` warnings and set `executionSuccessful: false`. — L:stay_safe/report.py (`sarif_run`), L:docs/usage.md#export-findings-as-sarif
- Validated in tests against a vendored SARIF 2.1.0 JSON schema using `fastjsonschema==2.21.2` (dev-only dependency). — L:tests/export_private_sarif/, L:.github/workflows/checks.yml
- Open follow-up: show findings as GitHub Code Scanning alerts with stable identity and line attribution (#206) — not done as of the Nov 27 roadmap. — L:output/stay-safe-roadmap-2026-11-27.md (untracked maintainer note)

**Configured vs. live**
- Stated limits: "Connection reachability, authentication, active tools and effective permissions are not tested"; "CLI flags, profile selection, trusted project layers, managed policies and runtime overrides are not inspected"; selected files are independent snapshots, never merged. — L:stay_safe/report.py (`SCOPE`), L:docs/report.md#full-scope
- The meanings tables phrase every row as "What the report can establish"; e.g. for `bypassPermissions`: "The file alone cannot establish the session mode." — L:harnesses/claude-code.md
- Evidence tiers are explicit: a rule may be "Based on Codex's source code, not yet seen in a live run"; incidents are "reported, not verified"; `docs/rules.md` has "Citations support:" notes saying when cited incidents show harm in another agent (Cursor) rather than Codex behavior. — L:docs/report.md, L:docs/rules.md
- Contributors are asked to "say whether your evidence comes from a configuration file or from what Codex did." — L:CONTRIBUTING.md
- AGENTS.md repeats this for agent-run diagnostics: show the code's report unchanged, put agent commentary under "Agent's own report", "Report configured values as configured values, not confirmed live connections or effective permissions." — L:AGENTS.md

### Inferences
- The finding model is closer to a linter with a completeness contract than to a vulnerability scanner: precision comes from only asserting what a pinned upstream source supports, and recall failures are surfaced as gaps rather than hidden. An external security-review harness with graded severity, confidence scores, or exploit validation has no direct analogue here.
- Because exit status encodes *inspection completeness* and not *risk*, stay-safe cannot currently gate CI on "no high-severity findings"; issue #350 ("Tell me from the exit status whether my report is complete") suggests the exit-code semantics are still a pain point.
- SARIF output is minimal (no severity levels beyond warning, no fingerprints/partialFingerprints, no physical locations), so de-duplication across runs in code-scanning UIs is not yet supported (consistent with open #206).

### Gaps
- I did not run the tool, so actual rendered output for the current tree was not observed; the example finding is the documented one.
- REMOTE `report.py`/`claude_report.py` grew substantially (+608/+688 lines changed); I did not verify whether `format_version` or the JSON field set changed after `b3ef8a0`.

---

## Q2. What is in harnesses/ and how is it used? What do docs/ say about threat model, design principles, and non-goals?

### Takeaway
`harnesses/` holds two "meanings tables" (`codex.md`, `claude-code.md`): per-setting statements of what the report can establish, each tied to an upstream source pinned to a commit and (for Codex) version ranges. They are the single source of semantic truth, shipped inside the package, fingerprinted into every report, and linked from findings. Docs define a narrow file-only scope with explicit non-goals and a "challengeable claims" review philosophy rather than a formal threat model.

### Cited Findings

**harnesses/**
- `harnesses/codex.md` (392 lines LOCAL): the Codex meanings table — settings checked, Codex sources used, evidence status; cited source ranges are pinned to Codex commits (current pin Codex 0.172.0, commit `3d86e43`). — L:harnesses/codex.md, L:docs/codex-scan-state.json
- `harnesses/claude-code.md` (78 lines LOCAL; ~250 more lines on REMOTE): rows for settings file locations, `permissions.defaultMode`, `bypassPermissions`, `permissions.allow` (`Bash`, `Bash(*)`, `WebFetch`, `WebFetch(domain:…)`), `permissions.ask`/`deny`, `sandbox.enabled`, `sandbox.autoAllowBashIfSandboxed`, project settings file, `hooks` (command/http/mcp_tool/prompt/agent), PreToolUse/PermissionRequest decision hooks, background (`async`/`asyncRewake`) hooks, `if`, exec form, `allowedHttpHookUrls`, project hooks before trust, `disableAllHooks` precedence, `apiKeyHelper`, `awsAuthRefresh`, `awsCredentialExport`, `gcpAuthRefresh`, `otelHeadersHelper`. Sources are a third-party mirror of Claude Code docs pinned at commit `161fdcb` (`pleaseai/claude-code-docs`). — L:harnesses/claude-code.md
- REMOTE adds rows for `processWrapper`, `sshHostCommands`, `statusLine`, `fileSuggestion`, "Standalone Claude Code Cloud", credential forms in saved Bash approvals (MySQL `-p`, curl `-u`, bearer header, `TOKEN`/`SECRET` assignments), `PreSkillShellCommand`, and tables of malformed hook-field values. — `git show origin/main:harnesses/claude-code.md` (headings only)
- Usage: bundled into wheel/sdist with `incidents.md` (`MANIFEST.in`, `setup.py`), hashed into report fingerprints (`provenance.SOURCE_FILES`), and each risk's `interpretation_source` links to `harnesses/codex.md` at the reporting commit. — L:setup.py, L:stay_safe/provenance.py, L:stay_safe/report.py
- Policy: Python code may contain no comments or docstrings (tests fail on any); "A fact about Codex or Claude Code" belongs in the harness table "with its source at the pinned revision"; stay-safe's own behavior belongs in a test whose name states it. — L:CONTRIBUTING.md, L:tests/test_development_check.py

**Upstream drift tracking (scripts/ + docs/)**
- `scripts/codex_drift.py` scans new stable Codex tags from a local source clone and reports changes to the meanings table's cited source ranges (with diff hunks) and added/removed/changed config-schema fields; it never advances its own progress record. "Unchanged cited lines do not establish unchanged behavior." — L:docs/codex-update-process.md, L:scripts/codex_drift.py
- `docs/codex-scan-state.json` records `last_scanned_tag: rust-v0.172.0`; `docs/codex-0.172.0-fields.md` is a per-release field review (which new fields affect the report, which are left unchecked). — L:docs/codex-scan-state.json, L:docs/codex-0.172.0-fields.md
- No equivalent drift process exists for Claude Code; the Nov 27 roadmap lists "Add a Claude documentation/version review process comparable to Codex's" as milestone 4. — L:output/stay-safe-roadmap-2026-11-27.md

**Threat framing in docs**
- README frames exfiltration as a three-step chain that must all line up: how an attacker gets in (untrusted issue text), what they can reach (private data), how they get it out (public reply/network). "The report can show which settings matter. You know who can file issues and what your logs contain." — L:README.md ("Could someone use Codex to take private data?")
- Finding groups encode the implicit threat model: injected or mistaken instructions → unrestricted commands/filesystem; network/credentials/connected tools; persistence via tampered config/programs. — L:docs/report.md#the-order-of-findings
- Supply-chain self-defense claims: no third-party deps; reads commit from Git files without executing Git; CI actions pinned by SHA; Wirth pinned by commit in CI. — L:docs/report.md, L:.github/workflows/checks.yml

**Design principles (docs/product.md "How review works")**
- "Claims are explicit" (every rule cites incidents); "Challenges and runs belong to their authors"; "Evidence settles disputes. A configuration rule changes when a challenge adds a fixture its tests fail on"; "Independence is labeled: same owner, different owner, or unknown"; "Danger is shown, not done. Attacks run only in a contained lab where every target is a tripwire"; "Rules are maintained centrally; evidence is not." — L:docs/product.md
- Open PR #441 "Cut unshipped review promises from the product page" and issue #439 indicate that parts of this page (e.g. lab runs, agent-drafted challenge records) describe aspirations not yet shipped. — https://github.com/chalkbadger/stay-safe/pull/441, https://github.com/chalkbadger/stay-safe/issues/439

**Safety constraints (and how enforced)**
- "It reads the files listed in Usage and changes nothing in your setup." The only file the code writes is `stay-safe-report.html`, only with `--save` (atomic temp file + `os.replace`). — L:README.md, L:docs/usage.md, L:stay_safe/save.py
- Enforced by an AST test: the package may import only an allowlist (`argparse, dataclasses, errno, hashlib, html, ipaddress, json, os, pathlib, posixpath, re, stat, sys, tomllib, unicodedata, urllib.parse`); `os` usage limited to `open, fdopen, fstat, environ, listdir, pathsep` with read-only flags (`O_RDONLY|O_NONBLOCK|O_NOFOLLOW`); banned names `exec, eval, compile, __import__, open, getattr, importlib, __builtins__, globals, vars`; only `save.py` may use `tempfile`, `os.replace`, `os.unlink`. No `subprocess`, no `socket`. — L:tests/nothing_in_my_setup_changes/test_read_only_source.py
- The saved HTML page has "no scripts or network requests." — L:docs/usage.md
- Agent-facing constraints (AGENTS.md and the README prompt): do not open auth files, do not print raw configuration, do not start configured commands, do not probe services, show the report unchanged including gaps and nonzero status. — L:AGENTS.md, L:README.md

**Non-goals / out of scope**
- Not inspected: live connections, auth, active tools, effective permissions, CLI flags, profile selection, trusted project layers, managed policies, runtime overrides, skills text, plugins, Codex `hooks.json`, `environments.toml`. Windows is untested ("runs only on Unix"). — L:docs/report.md#full-scope, L:docs/usage.md
- Local modifications to the checkout are not checked (fingerprints identify what ran). — L:docs/report.md#full-scope

### Inferences
- The harness tables function as a hand-curated, version-pinned specification of third-party agent semantics; correctness of the whole tool is bounded by how current and accurate those rows are. The Codex side has tooling for drift; the Claude side depends on a third-party docs mirror and manual review.
- There is no formal written threat model document (no STRIDE-style doc, no attacker capability list); the threat model is implicit in rules + incidents + the README three-step chain.

### Gaps
- I did not read `harnesses/codex.md` rows in full (only headings/row counts), so specific Codex row semantics are not profiled here beyond what `docs/rules.md` lists.
- "Contained lab / tripwire" attack runs mentioned in product.md: I found no lab code or lab results in the repository; treat as unshipped (inference supported by PR #441's title, not by reading its diff).

---

## Q3. What do incidents.md, stay-safe-issue-drafts.md, and the stay-safe-scan news material reveal about tracked threats and planned features?

### Takeaway
`incidents.md` is a numbered catalog of real-world agent mishaps and attacks (I1–I34 committed locally, I35–I43 uncommitted locally, up to I58 on remote) that serves as the evidence base for rules; most entries are accidental destructive actions, with a smaller set on prompt injection, config tampering, supply chain, and credential exposure. Only a minority of incidents are cited by any rule. The issue drafts show the "challenge → accepted ruling → regression test with credit" loop from a paid beta bounty.

### Cited Findings

**incidents.md**
- Header: "Real-world reports of coding agents doing destructive or risky things. Risk rules cite these entries by ID. Each entry is **reported, not verified**." Entry fields: Harness, What happened, Enabling condition, Source(s); some add Repair/Proposed repair. — L:incidents.md
- Themes by ID (titles): destructive deletes (I1–I6, I32, I34, I35, I37, I42); production data/infrastructure loss (I7, I8, I22, I23); secret reads despite ignore/deny config (I9, I10); sandbox/denylist workarounds (I11, I12, I16); repo-settings code execution on collaborators (I13); README/issue prompt injection (I14, I15, I20, I21); malicious extension/npm/malware abusing agents (I17, I18, I19, I29); saved approvals persisting (I26); credentials in transcripts/env (I30, I36); vendor instructing agent to hide something or evade safety checks (I31, I41); intruders editing Claude Code project settings (I33); permission prompts skipped (I38); account lockouts/resource exhaustion (I39, I43); tests weakened to pass (I25). — L:incidents.md
- Harnesses covered go beyond the two supported agents: Cursor, GitHub Copilot, OpenCode, T3 Code are cited as evidence. — L:incidents.md
- REMOTE adds I50–I58, e.g. "Agent-created recurring job cost about $630 overnight" (I51), "Agent used a proxy token found in its environment" (I53), "Saved command approvals stored credentials in settings files" (I58). IDs I27, I28, I44–I49 are absent from the heading list. — `git show origin/main:incidents.md`
- Rules cite only I1, I2, I3, I7, I8, I13, I14, I15, I19, I20, I21, I23, I24, I26, I30, I32, I33 (LOCAL). The rest are uncited; issues #104 ("Show on each incident which rules cite it"), #202 (parked: guidance on incidents no rule cites), #36/#71 (secondary-source incidents), #37 ("Distinguish direct incident support from related examples") track this. — L:stay_safe/rules.py, https://github.com/chalkbadger/stay-safe/issues/104, /202, /37

**Incident intake automation ("the scan")**
- Issue #371: "The daily round-up opens one pull request a day from an `incidents/<date>` branch that only adds entries or sources to `incidents.md`. It auto-merges when the catalog check and Checks pass… The run never changes `stay_safe/rules.py`." — https://github.com/chalkbadger/stay-safe/issues/371
- REMOTE CI job "Catalog change only adds" runs `scripts/check_incident_diff.py` on `incidents/*` branches: enforces add-only changes to the catalog file, sequential new IDs, title word limits, no removed source links. — [R:.github/workflows/incidents.yml](https://github.com/chalkbadger/stay-safe/blob/main/.github/workflows/incidents.yml), [R:scripts/check_incident_diff.py](https://github.com/chalkbadger/stay-safe/blob/main/scripts/check_incident_diff.py)
- Merged PRs of this type: #390 "Add 1 reported incident (I52)", #391 "Review: add a METR credential incident and a runaway output file (I53, I54)", #420 "Add 3 reported incidents (I56 to I58)…". — `gh pr list --state merged`
- `docs/codex-update-process.md` contains an addendum for "the existing scheduled task" that runs a roundup and the Codex release scan, with the instruction "do not merge changes." — L:docs/codex-update-process.md

**stay-safe-issue-drafts.md (untracked maintainer drafts, 2026-11-19)**
- Four issue drafts derived from bounty challenges, in a Now / Change / After / Success / Not included format (the Wirth issue format): (1) show why a configured app is off when `features.apps = false`; (2) preserve a selected permission profile when advising how to re-enable prompts (advice must not widen access); (3) name AWS credential commands (`aws.credential_export`, `aws.auth_refresh`) under "Not checked"; (4) confirm an empty saved-approvals file was read. Each requires crediting the challenger in the regression test. — L:stay-safe-issue-drafts.md
- Bounty context: issue #109 "Draft bounty: show a wrong answer in stay-safe's Codex report" — at `27b77dd` "all 215 tests pass. We want someone outside the project to show us a decision the report could lead a user to get wrong." Qualifying: wrong finding, missing promised finding, wrong advice, or a false claim of having checked something. One challenge earned "the shared $100 prize"; cash awards are now closed. — https://github.com/chalkbadger/stay-safe/issues/109, L:stay-safe-issue-drafts.md

**wirth-review-trial.md (untracked)**
- A small controlled trial: four fresh agent reviewers on two frozen stay-safe PRs (#120, #121), comparing Wirth's existing review instructions against a revised "claim level" paragraph ("For each condition the change makes user-visible, run base and head with the condition present and absent. Cross it in turn with each deferred input, existing special case and supported entry route…"). The revised text surfaced both target regressions; the author notes "One run per cell gives no estimate of consistency." — L:wirth-review-trial.md

### Inferences
- The incident catalog is far broader than the rule set: resource exhaustion, cost runaway, skills-as-instructions, test tampering and permission-prompt regressions are recorded but have no rule. The catalog doubles as a requirements backlog (see #257 skills, #55 runaway token use, #434 unattended-run hook).
- Advice safety ("following the report's advice must not make things worse") is treated as a first-class correctness property — two of four bounty-derived drafts are about advice, not detection.

### Gaps
- The "stay-safe-scan news material" itself is not in this checkout. A `stay-safe-scan` skill exists as an installed plugin outside the repository, and I did not open files outside the checkout per the constraints. What is reported above about the scan is inferred from issue #371, the incidents workflow, merged incident PRs and the scheduled-task addendum; the scan's sources, cadence details and selection criteria are unverified.
- `output/` and `review-packets/` (untracked) contain further maintainer notes (PR reviews, a Claude reader hunt, roadmap); only `output/stay-safe-roadmap-2026-11-27.md` was read (first ~120 lines).

---

## Q4. What do open issues and recent PRs/commits show about direction and pain points?

### Takeaway
Direction since late November is (a) Claude Code parity and correctness — hooks, helpers, precedence across user/project/local files, saved Bash approvals; (b) credential-in-approval detection; (c) launch readiness (README simplification, releases 0.3.0→0.3.2 in ten days, automated PyPI release); (d) making "clean" reports informative and coverage measurable. The dominant pain point is *wrong answers at the edges*: malformed values, cross-file precedence, and cases where upstream accepts/rejects config differently from the reader.

### Cited Findings
- Release cadence: v0.2.1 (Nov 11), v0.2.2 (Nov 12), v0.2.4 (Nov 15), v0.3.0 (Nov 26), v0.3.1 (Nov 29), v0.3.2 (Dec 5). — `gh release list -R chalkbadger/stay-safe`
- Roughly 88 open issues and 8 open PRs on Dec 5 (the Nov 27 roadmap counted 77 and 6). — `gh issue list`, `gh pr list`, L:output/stay-safe-roadmap-2026-11-27.md
- Recent local commits (Nov): SARIF export (#219), CI on main with badge (#221), `apiKeyHelper` (#192), cloud/telemetry helper commands with timing and precedence (#241), malformed profile settings (#242), Codex 0.172.0 pin and release checker (#131, #230), App tool reviewer (#234), sandbox-off explanation (#233), workspace `.codex` write-grant check (#227), Claude hooks grouped by kind (external contributor NirajBhattarai, #187/#162). — `git log --oneline`
- Recently merged on REMOTE (Dec 3–5): credential flags in saved Claude Code Bash approvals (#433); "Tell me whether Git can pick up my local Claude settings" (#403) (new modules `git_local_status.py`, `git_objects.py`, `repo_locations.py` on REMOTE); PreToolUse HTTP hook `onFailure` timeout semantics (#421); many README/usage rewrites (#392–#410); SARIF path-disclosure test (#423); 0.3.2 prep (#428). — `gh pr list --state merged`, `git diff --stat HEAD origin/main`
- Open PRs: saved Codex approvals that may contain credentials (#431, from issue #79); malformed `wait` field mis-reported as background hook (#442); preview effect of removing one startup hook (#305); isolate dev tests from the contributor's Claude Code session (#440); governance — "Let Niraj merge on the owner's behalf, with five working days for the owner to object" (#429). — `gh pr list`
- Open correctness issues (wrong answers): #259 bypassPermissions in project scope classified as active; #260 malformed Bash patterns classified as Git approvals; #261 `allowedHttpHookUrls` not evaluated; #280 project plan mode vs user bypass; #301 "Codex parser misses valid multiline and default-decision approval rules"; #329 project `.codex/config.toml` evaluated for keys Codex strips from project files; #182/#183/#186/#251 invalid Codex values; #254 tracking Codex files that Codex refuses but stay-safe reports without a load error. — `gh issue list`
- Open coverage issues: #246 hooks from enabled plugins; #257 what installed skills tell the agent to do; #24 plugin/marketplace exposure; #8 trusted projects in `[projects]` not reported; #22 granular approval categories; #25 inventory of outbound channels; #34 "combined finding for data access, untrusted input and outbound capability"; #228 write grant to project `.codex/config.toml`; #435 "prompt is the only check before Claude Code runs a command"; #436 local record retention. — `gh issue list`
- Open product/UX issues: #312 say what a report ruled out; #313 show how much of the file was interpreted; #314/#315 anonymous coverage sharing and opt-in alerts; #26/#239 diff against previous snapshot; #54 scheduled re-run and advice at approval time; #85 one-finding-at-a-time HTML; #350 exit status meaning; #293 stable identities for Claude gaps. — `gh issue list`
- Trust-in-tool issues: #38 "Record OS-level evidence of diagnostic file and network behavior"; #39 "Verify a bounded set of remediation edits and review the generated edit prompts"; #20 pin Wirth dev instructions; #91 warn when `--save` writes inside a Git repo. — `gh issue list`
- Community/process: #214 "Get the first independent challenges" (0/3 on Nov 27), #43 three-user feedback round, #268 "Get a contribution from someone with their own stake", #269 first-wave maintainer outreach messages; challenge issues carry labels `challenge`, `same-owner`, `pre-launch dry run`. — L:output/stay-safe-roadmap-2026-11-27.md, `gh issue list`
- Claude roadmap milestones (maintainer note, Nov 27): (1) publish helpers; (2) discover `.claude/settings.local.json` with precedence; (3) read project `.mcp.json` (stdio commands, remote endpoints, env/header presence), more permission patterns, sandbox file/network controls, managed-file discovery; (4) plugin hooks, script identification, change history, Claude docs/version review process. — L:output/stay-safe-roadmap-2026-11-27.md
- The same note records concrete false negatives on v0.3.0 and main@83c68e9: a broad Bash approval only in `settings.local.json` and a stdio server only in project `.mcp.json` both gave "0 findings, 0 gaps, exit 0". — L:output/stay-safe-roadmap-2026-11-27.md

### Inferences
- MCP coverage is asymmetric: Codex `mcp_servers.*` is well covered (command, url, headers helper, per-tool approval modes), while Claude Code MCP config (`.mcp.json`, `allowedMcpServers`, etc.) was still unread as of the Nov 27 note; I did not confirm whether REMOTE has since added it (the REMOTE harness headings show no `.mcp.json` row).
- The silent-false-negative class ("0 findings, 0 gaps, exit 0" when an unread file changes the answer) is the most serious known weakness relative to the tool's own contract, and several open issues (#312, #313, #253) are attempts to make that failure mode visible.
- Bus factor is low: one accepting owner, one recurring outside contributor being considered for merge rights (#429).

### Gaps
- Issue bodies were read for only seven issues (#109, #253, #257, #312, #315, #316, #371); other issue characterizations rely on titles and labels.
- I did not enumerate closed issues/challenges or the challenge index (#211) outcomes.

---

## Q5. How is quality assured today? Is there an evaluation corpus, detection benchmark, or false-positive tracking?

### Takeaway
Quality rests on a claims contract (`contracts/claims.md`: 17 user-voiced claims, ~186 bullet items locally, each mapped to a named unittest), a stdlib-`unittest` suite of synthetic fixtures (376 test functions in 79 files locally; 117 test files on remote), structural tests that enforce read-only behavior and redaction, a 4-cell OS×Python CI matrix plus old-Python jobs, `wirth validate`, and agent-run adversarial review/"wrong-answer hunts". There is **no corpus of real-world vulnerable or malicious configurations, no detection-accuracy benchmark, and no false-positive rate tracking**; false positives/negatives are handled case by case through the challenge form and converted to regression fixtures.

### Cited Findings

**Claims contract**
- `contracts/claims.md` has 17 claim sections (LOCAL), each "I …" statement with its originating issue and test folder; each bullet is a user-visible behavior followed by ``test_file.py::test_name``. Claims: `see_every_connection_and_setting`, `explain_profile_settings`, `understand_inspection_limits`, `check_workspace_settings`, `each_risk_shows_its_cause`, `findings_say_what_to_do`, `runs_without_a_coding_agent`, `overview_lists_findings_first`, `share_without_exposing_secrets`, `nothing_in_my_setup_changes`, `anyone_can_recheck_a_report`, `find_feedback`, `follow_rule_evidence`, `check_every_installed_agent`, `export_private_sarif`, `track_codex_releases`, `read_codex_release_review`. — L:contracts/claims.md
- REMOTE `contracts/claims.md` changed by +764/−… lines and claims are now numbered within task groups (PR #400). — `git diff --stat`, `gh pr list --state merged`
- Test folders are named after claims (`tests/<claim_id>/`). — `git ls-files`

**Tests and fixtures**
- `check_tests.py` verifies every test folder has `__init__.py` (so discovery cannot silently skip tests), then runs `python -m unittest discover -s tests -v`. — L:check_tests.py
- Fixtures are synthetic TOML/JSON, mostly inline strings in `tests/support.py` with seeded sentinel values (`seed-github-command`, `https://seed-search-host.example/mcp`) and "hard words"; a few file fixtures (`known.toml`, `meanings.json`, `sample.toml`, `inline-env.toml`, `pairing/*.toml`, a synthetic Snyk Agent Scan v0.7.1 `saved-scan.json`, a `companion_runs` fake Codex home). Tests set `HOME` to a temp dir and clear `CLAUDE_CONFIG_DIR`/`CODEX_HOME`. — L:tests/support.py, `git ls-files`
- Structural tests: AST allowlist for imports/`os` calls (read-only guarantee); no-comments/no-docstrings; README commands; release-archive and fingerprint reproducibility; SARIF schema validation; rule-index completeness (`tests/follow_rule_evidence/test_index.py`). — L:tests/nothing_in_my_setup_changes/test_read_only_source.py, L:tests/test_development_check.py, `git ls-files`
- Known test-isolation defect: "Development tests fail when the machine has `CLAUDE_CODE_REMOTE` set or the checkout has a `.claude/settings.json`" (#311; fix in open PR #440). — https://github.com/chalkbadger/stay-safe/issues/311

**CI (LOCAL `checks.yml`)**
- Job `test`: matrix ubuntu-latest/macos-latest × Python 3.11/3.x; installs build tools + `fastjsonschema`; runs `check_tests.py`; installs Wirth pinned by commit; runs `wirth validate` (contract ↔ tests validation). Job `old-python`: Python 3.9 must exit 2 with guidance. Job `python-recovery` (macOS): downloads the source ZIP for the commit, checks `release.txt` equals the SHA, verifies 3.9 failure message and 3.15 success with exact expected report lines. Actions pinned by SHA; `permissions: contents: read`. — L:.github/workflows/checks.yml
- REMOTE adds `incidents.yml` (add-only incident catalog check) and `release.yml` (on `vX.Y.Z` tag: tag must be on main, `scripts/set_version.py --check` aligns tag/pyproject/install commands, release notes must exist, tests, build, PyPI trusted publishing, then a `verify` job). — [R:.github/workflows/release.yml](https://github.com/chalkbadger/stay-safe/blob/main/.github/workflows/release.yml)
- For the project's own PRs, a passing check on the latest push replaces the manual Wirth verification record; fork PRs awaiting approval follow the manual procedure. — L:CONTRIBUTING.md

**Review process**
- Each PR builds from one originating issue (PR template); review follows Wirth "review passes"; AGENTS.md routes agents to Wirth skills for refining issues, implementing, and reviewing. — L:.github/pull_request_template.md, L:AGENTS.md, L:CONTRIBUTING.md
- Challenge form requires: rule ID/entry ID/exact warning text (or what was expected), report revisions (commit, format version, tool/rules revision), disputed claim, minimal synthetic reproduction with pinned sources, and labels observed behavior with harness version. — L:.github/ISSUE_TEMPLATE/challenge.yml
- `docs/rules.md` gives each rule a "challenges citing this rule" search link and a prefilled "Challenge this rule" link. — L:docs/rules.md
- "Hunts": Codex reader had "a bounty, two hunt passes and an audit (#109, #115). They found wrong answers that passing tests had missed"; the Claude reader had one pass (#166, found one wrong answer) and a broader hunt is open (#253) with classes: one setting cancels another, an unread file changes the answer, an unrecognized program-starting setting, value read differently upstream, following the advice. — https://github.com/chalkbadger/stay-safe/issues/253

**Evaluation corpus / benchmark / FP tracking**
- No directory or file in LOCAL or REMOTE trees is a corpus of real-world configurations, a labelled benchmark, or a metrics report; the file lists contain only synthetic fixtures. — `git ls-files`, `git ls-tree -r origin/main`
- Closest planned item: issue #316 "Keep open wrong answers as runnable cases and check them on every push" — a case file where each open issue has a probe (expected-per-pinned-source answer that currently mismatches) and a control; CI fails when a probe starts matching or a control changes. The author prototyped six Codex cases (#182, #183, #186, #251, #252, #301): "All six probes still gave the wrong answer and all six controls gave the right one." Not merged. — https://github.com/chalkbadger/stay-safe/issues/316
- Coverage measurement is proposed, not built: #313 ("Show how much of my file the report interpreted"), #314 (share coverage summary anonymously and compare). — `gh issue list`
- The only external-scanner comparison is a single synthetic pairing example with Snyk Agent Scan v0.7.1 output (joining a tool-description prompt-injection flag to stay-safe's configured approval mode) — a documentation example, not a benchmark. — L:docs/report.md#a-saved-tool-description-flag
- Past challenges and outcomes are indexed in an issue comment (#211), not in a structured dataset. — L:README.md
- Empirical verification of the tool's own read-only claim at OS level (file/network tracing) is an open research issue (#38), i.e. currently asserted via the AST test rather than measured. — https://github.com/chalkbadger/stay-safe/issues/38

**Release/packaging state**
- LOCAL: `pyproject.toml` 0.3.0; `docs/publishing.md` describes a manual `python -m build` + `uv publish` flow; build refuses a dirty checkout or missing full commit; wheel bundles `incidents.md` and both harness tables plus `package.txt` commit. Distribution routes: `git clone --branch vX`, GitHub tag ZIP, `uvx --python 3.11 stay-safe@0.3.0` (PyPI). — L:pyproject.toml, L:docs/publishing.md, L:setup.py, L:README.md
- REMOTE: 0.3.2 with tag-triggered trusted-publishing workflow, `release-notes/`, `scripts/set_version.py`. Supported versions = "the release the README installs and the latest main"; vulnerabilities via GitHub private reporting. — `git show origin/main:pyproject.toml`, L:SECURITY.md
- Untracked local artifacts `stay-safe-0.1.0/`, `stay-safe-0.1.0.zip`, `stay-safe-0.2.0.zip`, `stay-safe/` are older release copies (not examined).

### Inferences
- Borrowable-idea candidates for stay-safe from a typical security-review harness (inference; the comparison target was not examined here): a labelled corpus of real or realistic configs with expected findings; precision/recall or at least per-rule hit counts across that corpus; severity/confidence fields in JSON and SARIF; stable result fingerprints; mutation or differential testing against the upstream agent's actual config loader (many open bugs are "upstream reads this differently"); automated regression gating on known-open wrong answers (#316 is the embryonic form).
- Ideas an external harness could borrow from stay-safe (inference): explicit "inspection gap" accounting with a distinct exit status; claims-to-tests contract; per-rule evidence and challenge links; "reported, not verified"/"source-only, not observed" evidence tiers; AST-enforced read-only guarantee; redaction by construction with sentinel-leak tests; provenance fingerprints for reproducibility; advice-safety testing (applying the suggested edit must not widen access).
- Test counts measure breadth of specified behaviors, not detection accuracy: the bounty premise ("all 215 tests pass… show us a wrong answer") and the hunts that "found wrong answers that passing tests had missed" show the maintainers already treat the suite as insufficient evidence of correctness.

### Gaps
- Test pass/fail status on the local tree is unknown (tests were not run). CI status for REMOTE main was not queried.
- Exact current counts on REMOTE (rules beyond the one diffed, number of claims, number of test functions) were not computed beyond "117 test files".
- `wirth validate` semantics are defined in the external Wirth repository, which was not read; described here only as stay-safe's docs describe it.
- No information found on real-world usage numbers, PyPI downloads, or how many independent (different-owner) challenges exist beyond the Nov 27 note's "0/3".
