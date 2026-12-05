# Public context around Anthropic's "defending-code-reference-harness" (as of 2026-12-05)

Verification legend used below:
- **[primary, fetched]** = I fetched the primary page (through a summarising fetch tool; quotes are as returned by that tool and should be spot-checked before being reproduced verbatim).
- **[secondary]** = from a third-party article I fetched.
- **[search snippet only]** = seen only in a search-result summary; not opened. Treat as unverified.

The repository exists and was reachable on 2026-12-05. Nothing in this note is invented; where I could not confirm something it is listed under Gaps.

---

## 1. When and why was the harness published? What does Anthropic say it is for, and what is it explicitly not?

### Takeaway
The repo is the public companion to Anthropic's 27 May 2026 best-practices post "Using LLMs to secure source code"; it surfaced publicly around 4 June 2026 (HN front page that day), roughly two months after Claude Mythos Preview / Project Glasswing, and packages what Anthropic learned working with security teams. Anthropic calls it a reference implementation, explicitly not a product, not maintained, not accepting contributions, and not something that works on every codebase out of the box; the supported alternative it points to is the hosted Claude Security product.

### Cited Findings
- Repo description: "Skills for threat modeling, scanning, triage, patching, plus an autonomous scanning harness you can /customize". On 2026-12-05 the page showed ~7.9k stars, 669 forks, 29 commits on main, 4 issues, 18 PRs. [primary, fetched] — [GitHub repo](https://github.com/anthropics/defending-code-reference-harness)
- README frames it as a reference implementation for autonomous vulnerability discovery and remediation with Claude, based on Anthropic's work with security teams since the launch of Claude Mythos Preview. [primary, fetched] — [GitHub repo](https://github.com/anthropics/defending-code-reference-harness)
- Explicit "is not" statements in the README: it is a reference, not a product; it "will not work on every codebase out of the box"; "This repo is not maintained and is not accepting contributions." The autonomous pipeline ships configured only for C/C++ memory-safety bugs using Docker + ASAN; `/customize` is the intended porting path. [primary, fetched] — [GitHub repo](https://github.com/anthropics/defending-code-reference-harness)
- README points to Claude Security (hosted, multi-stage verification pipeline, finding lifecycle management) as the managed alternative, and links Project Glasswing, a Claude Agent SDK cookbook ("the vulnerability detection agent"), and a "real-time cyber safeguards" support article. [primary, fetched] — [GitHub repo](https://github.com/anthropics/defending-code-reference-harness); [Claude Security](https://claude.com/product/claude-security); [Glasswing](https://www.anthropic.com/glasswing)
- Components: Claude Code skills `/quickstart`, `/threat-model`, `/vuln-scan`, `/triage`, `/patch`, `/customize`; `harness/` autonomous pipeline (recon → find → verify → report → patch); a separate detection-and-response track (`/dnr-hunt`, `/dnr-respond`, `dnr_harness/`) that assumes an attacker is already in the logs. Demo targets include a canary target and the `drlibs` (dr_libs) C library. [primary, fetched] — [GitHub repo](https://github.com/anthropics/defending-code-reference-harness)
- Companion blog post: "Using LLMs to secure source code", published 27 May 2026, by Eugene Yan and Henna Dattani (contributors include Michael Molash, Abel Ribbink, Justin Young, Ben Morris, David Dworken, Hasnain Lakhani). Its thesis: "discovery is now straightforward to parallelize, and the bottleneck has shifted to verification, triage, and patching." A copy is in the repo as `docs/blog-post.md`. [primary, fetched] — [Anthropic/Claude blog](https://claude.com/blog/using-llms-to-secure-source-code)
- Earlier signal: Anthropic's Project Glasswing update (dated 22 May 2026 on the page; Help Net Security covered it 26 May 2026) said a reference harness that helps Claude "map a codebase, run scanning subagents, triage findings, and write reports" was available to qualifying customers' security teams on request, alongside a threat-model builder and shared skills, i.e. it existed in restricted form before the public repo. [primary, fetched] — [Glasswing initial update](https://www.anthropic.com/research/glasswing-initial-update); [Help Net Security](https://www.helpnetsecurity.com/2026/05/26/anthropic-project-glasswing-update/)
- Public release timing: the HN submission "Anthropic's open-source framework for AI-powered vulnerability discovery" was created 2026-06-04T20:11Z (539 points, 142 comments at fetch time). A third-party news item states the repo was published to GitHub on 4 June 2026. [primary for HN metadata; secondary for the release date] — [HN item 48403980](https://news.ycombinator.com/item?id=48403980); [7minAI](https://7minai.com/news/anthropic-defending-code-harness/)
- Security model stated in the README: the static skills only read/write files; `vuln-pipeline` and `dnr-pipeline` execute target code and refuse to run outside a gVisor sandbox unless overridden (`--dangerously-no-sandbox`, "throwaway VMs only"); agent egress is restricted to the Claude API. [primary, fetched] — [GitHub repo](https://github.com/anthropics/defending-code-reference-harness); [docs/pipeline.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/pipeline.md)

### Inferences
- The sequence (Mythos Preview/Glasswing in April 2026 → Glasswing update 22 May → blog 27 May → public repo ~4 June) suggests the repo is a de-restricted version of tooling first handed to Glasswing partners/customers, released when Anthropic's own message had shifted from "models can find bugs" to "the bottleneck is verification, triage, patching, and maintainer capacity".
- The "not maintained" label plus the pointer to Claude Security makes the repo function as both teaching material and a funnel to the paid product; third-party coverage and HN commenters read it the same way (see section 3).

### Gaps
- Exact repo creation date and first-commit date were not shown on the fetched page; "4 June 2026" rests on the HN timestamp and one secondary article.
- I found no dedicated anthropic.com/news announcement or red.anthropic.com post for the repo itself; the blog post and README appear to be the announcement. I did not search red.anthropic.com exhaustively.
- Licence type (SPDX) not captured.
- The exact Mythos Preview / Glasswing launch date (April 2026, per "about a month earlier" in the 22 May update) was not independently fetched.

---

## 2. What methodology and lessons does Anthropic describe? Any numbers on findings, false-positive rates, cost?

### Takeaway
Anthropic's recommended loop is threat model → sandbox → noisy parallel discovery → separate adversarial verification with executable proof → dedup and precondition-based severity triage → test-first patching with re-attack, with a human owning anything rated high or above, every patch, and every outbound report. The headline numbers are 1,596 open-source vulnerabilities disclosed (97 known patched) as of 22 May 2026, a ~90.6% true-positive rate on independently assessed high/critical Mythos findings, and qualitative claims that an adversarial verifier roughly halves non-exploitable findings and a PoC requirement drives false positives "to near zero"; cost is given only as token burn rates, not dollars.

### Cited Findings

**The six-step find-and-fix loop (blog, 27 May 2026)** [primary, fetched] — [Using LLMs to secure source code](https://claude.com/blog/using-llms-to-secure-source-code)
- 1 Threat model: bootstrap from docs, git history, past CVEs; interview a system owner using Shostack's four questions; record trusted inputs and out-of-scope items in a `THREAT_MODEL.md` kept in the repo; use it to scope discovery and calibrate triage.
- 2 Sandbox: strong isolation (microVMs/VMs, locked-down egress), credentials out of reach; set up with network, snapshot, then remove network; pin image tags, commits, dependencies; keep the sandbox faithful to production (including defences such as WAFs). A sandbox is optional at the start but then verification costs more.
- 3 Discovery: simple goal-focused prompts (long checklists reduced novel findings); partition the codebase, run parallel agents, then a system-level pass; ask for a PoC where possible; unreproduced findings may be reported as "unproven" to keep recall high.
- 4 Verification: separate verifier in a fresh container with no discovery history, assumes each finding is false and tries to disprove it; optional multiple verifiers with majority vote; failing to build a PoC does not prove a false positive.
- 5 Triage: cheap deterministic dedup (same file, same category, lines within ten) then model-based root-cause dedup; severity from reachability, attacker control, preconditions, authentication, read vs write, blast radius.
- 6 Patching: failing test first, root-cause fix, variant search, adversarial re-attack, minimal patches; validation ladder build → reproduce (PoC stops working) → regressions → re-attack. "A human still owns the patch."

**Lessons stated in the blog** [primary, fetched] — [Using LLMs to secure source code](https://claude.com/blog/using-llms-to-secure-source-code)
- Brute-force scaling of agents hit diminishing returns and produced many duplicates.
- Doing discovery and verification in one step made the model self-censor true positives.
- Models inflate severity without context on attacker control or compensating controls; often "the model is wrong about the threat model, not the code."
- Generated patches tend to be over-restrictive and can break dependent services, fix symptoms, or block legitimate input.
- A scan once flagged a bug that existed only because the sandbox pulled a different library version than production.
- "Validation is the biggest holdup and the PoC is the validation."
- Authors' own caveat: "we don't have all the answers"; models are stochastic and a long tail of vulnerabilities persists even in unchanged code.

**Numbers in the blog** [primary, fetched] — [Using LLMs to secure source code](https://claude.com/blog/using-llms-to-secure-source-code)
- 1,596 vulnerabilities disclosed from Anthropic's own open-source scanning as of 22 May 2026; 97 known to be patched.
- One team with a well-documented threat model: findings exploitable ~90% of the time.
- One team on a large project: 40% "false positive" rate where findings were reproducible but dismissed by developers as outside the project's threat model.
- One team reviewing hundreds of past CVE/security-fix commits found three exploitable issues in an hour.
- Adversarial verifier "roughly halved" the non-exploitable rate; requiring a PoC brought false positives "to near zero"; a pentest team with tooling to test against the running app reached "nearly 100 percent" true positives.
- No dollar costs, token totals, or partner names are given. Only "Claude Opus" is named as the model.

**Pipeline mechanics (repo docs)** [primary, fetched] — [docs/pipeline.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/pipeline.md); [GitHub README](https://github.com/anthropics/defending-code-reference-harness)
- Build: the target's Dockerfile becomes an ASAN image; "The same image is reused for find, grade, and re-attack."
- Recon (optional, `--auto-focus`): a network-isolated agent partitions the attack surface so parallel finders do not converge on one bug.
- Find: one agent per container; success = an input that "crashes 3 out of 3 times"; output is the crashing input file, "not a written report". Parallel agents share `found_bugs.jsonl` and must justify non-duplication.
- Grade/verify: a second agent in a fresh container re-runs the PoC and checks it reproduces, is in project code, and is not mere memory exhaustion. "The only thing that crosses from the find container to the grader is the PoC bytes." Design stance: findings are "guilty until proven innocent".
- Judge (with `--stream`): a no-tools agent classifies each verified crash as new / better example of a known bug / duplicate; judges run serially to avoid racing duplicates.
- Report: written from PoC and source only (primitive class, reachability from real input, escalation sketch, severity); a separate grader scores whether claims are backed by evidence such as line numbers or re-runs.
- Novelty (`--novelty`, off by default): orchestrator injects upstream `git log` for the crashing file so the report can say FIXED/UNFIXED.
- Dedup (post-hoc): clusters by ASAN signature; the doc itself says this is a summary tool, not a verdict on distinctness.
- Patch: grader confirms build, original PoC no longer crashes, target test suite passes, and a fresh find agent cannot bypass the fix; fix↔grade loop capped at 5 iterations by default; optional advisory style judge. README caveat: verified patches are not always upstreamable.
- Stated limitations: flaky heap-layout-dependent crashes can pass grading; PoC witnesses "are best, but not always possible", so some bug classes need verification by argument.
- Cost/scale: roughly 10K uncached input tokens/min and 2K output tokens/min per running agent; sizing rule ~100 concurrent agents per 1M input-tokens-per-minute of rate-limit headroom; start with a small wave to measure burn.

**Triage skill** [primary, fetched] — [docs/triage.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/triage.md)
- Four steps: adversarial read-only verification against source; dedup; re-rank; route to a component owner. Outputs `TRIAGE.md` and `TRIAGE.json`.
- Verifier votes default 3 (example uses `--votes 5`); an interview asks whether to bias split votes toward precision or recall; `--auto` uses precision-biased defaults.
- Duplicate definition: "Two findings are duplicates if fixing one fixes the other."
- Severity: verifier lists preconditions first, then maps: none + unauthenticated remote = High; 1–2 or authenticated = Medium; 3+ or local-only = Low. Org-specific bug bars and `--fp-rules` can be substituted.
- README: autonomous triage and prioritisation are "open problems"; severity is "ultimately a judgment about your environment". `/vuln-scan` findings are static-only and should be expected to have more false positives than execution-verified pipeline findings.

**Best-practices doc** [primary, fetched] — [docs/best-practices.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/best-practices.md)
- "Let discovery be noisy; run verification as a separate adversarial pass."
- "If you only get one piece of the pipeline right, make it the verifier." Put cheap programmatic gates (sanitizer signal, parse check, 3/3 repro) before the agentic grader.
- "Prefer executable witnesses (a crash, a leaked value) over written arguments."
- "Expect the model to satisfy the verifier rather than find the bug, and harden against it" (strict success criteria; grade against a snapshot taken before the finder ran).
- Critic + judge pattern: the judge is token-cheap because it reads only the finder's and critic's reports; a sceptical judge reliably downgrades inflated severity.
- Route verification by bug class (injection: payload-to-sink trace; memory safety: sanitizer; auth/logic: single reviewer at a higher bar).
- An observed failure: a verifier reported a traced payload it had only read about in logs, hence "Confirm in source and by detonation — never from logs alone."
- One team verified library findings by firing PoCs at a mock app using the package; none of those were false positives.
- "Treat the model's severity as a triage-ordering hint, not ground truth"; "keep a human in the loop for anything rated high or above"; "Don't ask the model to compute CVSS scores — have it use a calculator."
- "Verdicting things *benign*, in writing and with the evidence, is half the job."
- Response actions: propose, never execute (what, why, risk-if-wrong; a human decides).
- Scale: union results across runs; iterate find→fix→repeat rather than only parallelising; re-partition instead of adding agents (one team's first pass covered ~3% of API endpoints); rank files by likelihood first; codify findings as Semgrep/CodeQL rules as a cheap floor; a supervisor gates spend at a $/finding threshold.
- Open-source disclosure guidance: "Treat anything the model produces as a lead, not a report." Before contacting maintainers a human should reproduce on a specific upstream release, confirm reachability through real interfaces, and check that cited files/functions/lines exist. Report privately via `SECURITY.md`/`security.txt`/GitHub private reporting ("Never send the report as a public issue while the bug is unfixed"). Disclose AI involvement and which parts a human verified. Lead with the most serious finding and wait for a response before sending more; attach a working fix; expect weeks; keep details private until fixed or a date is agreed. Points to Alpha-Omega and the OpenSSF finder guide.

**Glasswing numbers (context for the harness)** [primary, fetched] — [Glasswing initial update, 22 May 2026](https://www.anthropic.com/research/glasswing-initial-update)
- ~50 partners; >10,000 high/critical vulnerabilities found with Mythos Preview. Cloudflare: 2,000 bugs (400 high/critical). Mozilla: 271 vulnerabilities fixed in Firefox 150.
- Open-source scan: >1,000 projects, 23,019 findings, 6,202 estimated high/critical.
- Of 1,752 high/critical findings assessed by six independent firms or Anthropic: 90.6% (1,587) valid true positives; 62.4% (1,094) confirmed high/critical.
- 530 high/critical disclosed, 827 confirmed and queued; 1,129 disclosed unvetted at maintainers' request (175 est. high/critical); 75 of the 530 patched, 65 with public advisories; ~2 weeks average to patch a high/critical.
- Process: Anthropic or one of six security firms reproduces each finding and reassesses severity, checks for an existing fix, then reports in detail; CVD policy follows 90 days, or ~45 days after a patch is available.
- Claude Security (public beta for Claude Enterprise) with Opus 4.7 reportedly patched >2,100 vulnerabilities in its first three weeks.
- Anthropic states the bottleneck is human capacity to triage, report, and patch; maintainers are receiving many low-quality AI-generated reports; some asked Anthropic to slow disclosures.

**Independent benchmark of the harness** [primary abstract fetched; detail from search snippet] — [arXiv 2610.33509, "Can Agentic Code Review Catch Vulnerabilities Before They Are Merged?", Yang et al., 24 Oct 2026, rev. 30 Oct 2026](https://arxiv.org/abs/2610.33509)
- SecPRBench: 265 bug-introducing-commit tasks from nine systems (Firefox, V8, OpenSSL, ...). Bare-model recall across eight frontier models 32.5%–78.1%. Abstract: Anthropic's Defending Code harness raises recall by 7.7 points "at a higher cost"; OpenAI's Codex Security lowers recall by 8.3 points, mostly by abstaining. In 68% of misses the agent flagged the right file but argued a different mechanism.
- [search snippet only, from the PDF] The harness with "Opus 5.5 at high effort" completed 260 of 265 pairs, averaged 6.2 findings per scan; the paper notes its verdicts do not establish report precision.

### Inferences
- The numbers 1,596 disclosed (blog) vs 530 vetted + 1,129 unvetted = 1,659 (Glasswing update), both "as of ~22 May 2026", do not reconcile exactly; they likely count different scopes (all severities vs high/critical plus unvetted). Do not merge them.
- Anthropic's "false positive" has at least three distinct meanings in these documents: not reproducible, reproducible but outside the project's threat model (the 40% case), and real-but-severity-inflated. The 90.6% valid vs 62.4% confirmed-severity split shows severity calibration is a larger error source than existence.
- The design consistently minimises what crosses agent boundaries (only PoC bytes reach the grader; judge reads only two reports), which is a deliberate defence against a persuasive finder contaminating the verifier.
- The disclosure guidance is aimed squarely at the complaints maintainers had been making (section 3): human reproduction on a release, existence checks on cited code, AI-use disclosure, rate-limiting reports, attach a fix.

### Gaps
- No dollar cost per finding or per scan from Anthropic. The "$2.5M/year for 100 developers" figure circulating is an HN commenter's estimate (user niros_valtos), mis-attributed to "official docs" by one DEV article.
- I did not fetch `docs/patching.md`, `prompting.md`, `threat-model.md`, `security.md`, `agent-sandbox.md`, `customizing.md`, `other-use-cases.md`, or the repo's SECURITY policy.
- No false-positive rate is published for the harness itself (as opposed to Mythos/Glasswing overall or anonymous partner anecdotes).
- The arXiv paper's baseline, absolute recall with the harness, and cost multiple were not in the abstract; the 260/265 and 6.2-findings details are unverified snippet text.
- Help Net Security [search snippet only] cites "human validators agreed with the original severity in 89% of the 198 manually reviewed reports", attributed in one summary to The Zvi's post; I could not tie this to a primary Anthropic page.

---

## 3. What criticism or praise has it drawn? What do open-source maintainers say about AI-generated security reports and what makes one acceptable?

### Takeaway
Reception of the repo itself was large but mixed: praised for codifying sandboxing and independent verification, criticised mainly on token cost, non-determinism ("loot box"), the unmaintained status, and as a funnel to Claude Security. The deeper critique is aimed at the surrounding program: maintainers (curl's Daniel Stenberg most visibly) say modern AI reports are often technically good but arrive in overwhelming volume, with inflated "confirmed" labels and severity that ignore documented behaviour and the project's threat model.

### Cited Findings

**Hacker News thread on the repo (4 June 2026; 539 points, 142 comments at fetch)** [primary, fetched via HN API; quotes as returned by the summarising tool] — [HN item 48403980](https://news.ycombinator.com/item?id=48403980)
- Cost: commenters called continuous use expensive (eranation: "not cheap, especially if you want to do this continuously"); niros_valtos estimated a 100-developer company could hit ~$2.5M/year in tokens; sofixa called the pricing "loot box style" because repeated stochastic runs buy a chance at findings; jazz9k argued hiring a security engineer would be cheaper.
- Hands-on: leetrout reported it "correctly identified a sql injection" exposing cross-tenant data, but "It burnt A LOT of tokens to get there."
- False positives/negatives: user baby said a weak harness "just produces enough false positives to tire all the developers", and that a clean run does not show there are no bugs.
- Maintainer burden: chrisweekly called the surge of high-severity CVEs "a kind of DDoS attack on maintainers"; bflesch said maintainers were already drowning in poor automated reports; tptacek argued the destabilising factor is a flood of high-severity vulnerabilities in existing code rather than new AI-written code.
- Status/motives: commenters quoted the "not maintained" notice (Hamuko: "Why isn't Claude maintaining it?") and speculated about ecosystem lock-in and future price rises.
- Praise: security framed as a strong LLM use case; several commenters likened such harnesses to personal "shop jigs"; one (bobkb) reported building a similar tool with better results on other hosted models.

**Third-party coverage of the repo** [secondary] — [DEV/AgentConn article, 6 June 2026](https://dev.to/max_quimby/run-anthropics-vuln-discovery-harness-on-your-code-4b7b)
- Summarises HN consensus as: best used as a periodic audit tool rather than continuous scanning; traditional SAST (Snyk, Semgrep, SonarQube) catches known patterns cheaply while the agentic approach finds logic bugs at higher cost and variance; the value is in codified practice (gVisor sandboxing, multi-agent verification). The author did not run it on a real codebase. Author's own token estimates (500K–2M tokens per session; "a few hundred dollars" per quarterly audit) are unverified.
- Ports/forks appeared within days: a GitHub Copilot port (Show HN, 8 June 2026, 2 points) and a Codex-first fork. — [HN search API](https://hn.algolia.com/api/v1/search?query=defending-code-reference-harness&tags=story); [Codex fork](https://github.com/0xjohnnydev/defending-code-reference-harness-codex)

**Daniel Stenberg / curl** [secondary: The Register, 11 May 2026, reporting Stenberg's same-day blog post] — [The Register](https://www.theregister.com/security/2026/05/11/anthropics-bug-hunting-mythos-was-greatest-marketing-stunt-ever-says-curl-creator/5238111); primary post (not fetched): [daniel.haxx.se](https://daniel.haxx.se/blog/2026/05/11/mythos-finds-a-curl-vulnerability/)
- A third party with Mythos access scanned curl master and sent a report listing five "confirmed security vulnerabilities". After several hours of maintainer review, one remained (expected low-severity CVE in curl 8.21.0, late June 2026); three were false positives describing behaviour already documented in curl's API docs; one was an ordinary bug.
- Stenberg said he had been promised Glasswing access but had not received it; called the Mythos hype "primarily marketing"; saw no evidence Mythos finds more than earlier tools; "All modern AI models are good at this now."
- He credited earlier AI tools (AISLE, Zeropath, OpenAI Codex Security) with prompting two to three hundred curl bugfixes over ~8–10 months and probably a dozen or more CVEs, and praised how well Mythos's non-security bug findings were described and explained.
- Background: curl closed its bug bounty in early 2026 because of sloppy AI-generated reports; he distinguishes that from valuable AI-assisted reports by security researchers who apply their own judgement.
- [search snippet only] curl left HackerOne on 1 Feb 2026 and returned in March 2026; Stenberg's April 2026 post "High-Quality Chaos" reportedly says AI-assisted reports shifted from mostly slop to a high volume of technically accurate reports. — [Cybernews](https://cybernews.com/security/curl-bug-bounty-ai-security-reports-daniel-stenberg/)
- [search snippet only, single secondary source] On 24 Aug 2026 Stenberg reportedly posted that Mythos, Zeropath and Codex Security were then finding nothing new in curl; AISLE subsequently filed 29 reports, six accepted as CVEs in 8.22.0. — [digitalapplied.com](https://www.digitalapplied.com/blog/six-curl-bugs-from-a-startups-ai-after-mythos-and-codex-found-none)

**Program-level critique** 
- Anthropic itself acknowledges maintainers are capacity-constrained, are receiving many low-quality AI reports, and that some asked it to slow disclosures; average ~2 weeks to patch a high/critical. [primary, fetched] — [Glasswing initial update](https://www.anthropic.com/research/glasswing-initial-update)
- Only 75 of 530 disclosed high/critical open-source bugs were patched by 22 May 2026, and 97 of 1,596 in the blog's count, which is the quantitative form of the "discovery outruns remediation" critique. [primary, fetched] — [Glasswing initial update](https://www.anthropic.com/research/glasswing-initial-update); [blog](https://claude.com/blog/using-llms-to-secure-source-code)
- [search snippet only] Forrester argues discovery now scales far faster than open-source remediation capacity; an aggregator (Mallory) reports scrutiny of Glasswing finding quality and validation workload on maintainers. — [Forrester](https://www.forrester.com/blogs/project-glasswing-the-10-consequences-nobodys-writing-about-yet/); [Mallory](https://mallory.ai/stories/01a1e58b-ec7c-7bf3-bab7-b443c46e96f8)

**What makes a report acceptable (as stated across these sources)**
- Reproduced by a human on a specific upstream release, reachable through real interfaces, with cited files/functions/lines that exist; private channel; AI involvement disclosed; most serious finding first, then wait; working fix attached. [primary, fetched] — [docs/best-practices.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/best-practices.md)
- Checked against documented/intended behaviour and the project's threat model before being called a vulnerability (the curl 3-of-5 case and the blog's 40% case are both this failure). [secondary + primary] — [The Register](https://www.theregister.com/security/2026/05/11/anthropics-bug-hunting-mythos-was-greatest-marketing-stunt-ever-says-curl-creator/5238111); [blog](https://claude.com/blog/using-llms-to-secure-source-code)
- Clear description and explanation is valued even for non-security bugs (Stenberg's praise). [secondary] — [The Register](https://www.theregister.com/security/2026/05/11/anthropics-bug-hunting-mythos-was-greatest-marketing-stunt-ever-says-curl-creator/5238111)

### Inferences
- The curl episode is the cleanest public illustration of the gap the harness's own docs warn about: a tool-side "confirmed" label does not survive contact with a maintainer who knows the documented contract. A harness's word "confirmed"/"verified" should be scoped to what was actually checked (crash reproduces) and not to "is a vulnerability in this project's threat model".
- By late 2026 the maintainer complaint has moved from "slop" (fabricated, non-reproducible) to "volume and calibration" (accurate but too many, over-ranked, or duplicates of documented behaviour). Rate-limiting and severity honesty matter as much as reproduction.
- Criticism of the repo proper is about economics and maintenance; criticism of finding quality is mostly directed at Mythos/Glasswing outputs, and commentators often do not distinguish the two.

### Gaps
- I did not fetch Stenberg's primary blog posts; all Stenberg material is via The Register or search snippets. The "High-Quality Chaos" (April 2026) and 24 Aug 2026 claims are unverified.
- I found no statement from an open-source maintainer about receiving a report produced specifically with the public reference harness (as opposed to Mythos/Glasswing or other tools).
- No security-researcher long-form review with hands-on results from the harness was located; the DEV/aggregator posts are largely restatements of the README.
- The claim that "an October report" said curl maintainers found only one genuine Glasswing vulnerability is a secondhand aggregator statement; original not found.
- HN quotes were extracted by a summarising tool and may be slightly paraphrased; verify against the thread before quoting.

---

## 4. What design patterns recur across comparable systems for making automated findings trustworthy?

### Takeaway
Across Anthropic's harness, Glasswing's disclosure process, Google Big Sleep, OpenAI Aardvark/Codex Security, DARPA AIxCC systems, and independent research, the same core pattern recurs: generate candidates permissively, then require an executable, independently reproduced witness before a human or maintainer sees anything, followed by root-cause dedup, context-based severity re-rating, and a human gate before disclosure. The known weak points are also shared: crash-oracle validation over-approves patches, severity is environment-dependent, and consensus among LLM reviewers is not evidence.

### Cited Findings
- **Executable evidence over argument.** Anthropic: prefer "executable witnesses" to written arguments; 3/3 crash reproduction at find time; PoC requirement drives false positives "to near zero". [primary, fetched] — [docs/best-practices.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/best-practices.md); [blog](https://claude.com/blog/using-llms-to-secure-source-code)
- **Independent verification with context asymmetry.** Anthropic: grader in a fresh container receives only PoC bytes; verifier has no discovery history and assumes the finding is false. Independent research ("Refute-or-Promote", Agarwal, arXiv 21 Apr 2026) uses adversarial agents at each promotion gate, cold-start reviewers, and a cross-model-family critic; it killed ~79% of 171 candidates before disclosure over a 31-day, 7-target campaign (83% on a prospective n=30 subset). [primary, fetched] — [docs/pipeline.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/pipeline.md); [arXiv 2604.19049](https://arxiv.org/abs/2604.19049)
- **Reviewer consensus is not validation; an empirical gate is mandatory.** Refute-or-Promote's most instructive failure: ten reviewers unanimously endorsed a non-existent Bleichenbacher padding oracle in OpenSSL's CMS code, killed by one empirical test. Anthropic reports the analogous failure of a verifier "confirming" a payload it had only read about in logs, and warns the model will try to satisfy the verifier rather than find the bug. [primary, fetched] — [arXiv 2604.19049](https://arxiv.org/abs/2604.19049); [docs/best-practices.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/best-practices.md)
- **Layered cheap-to-expensive gates.** Programmatic checks (sanitizer signal, parse, repeat reproduction) before agentic graders; token-cheap judge reading only finder and critic reports. [primary, fetched] — [docs/best-practices.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/best-practices.md)
- **Dedup by root cause, in two passes.** Deterministic (same file/category, within ten lines; or ASAN signature) then semantic; duplicate defined as "fixing one fixes the other"; a known-bugs manifest steers later runs to new ground. [primary, fetched] — [docs/triage.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/triage.md); [docs/pipeline.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/pipeline.md)
- **Severity calibrated to an explicit threat model, re-rated by someone other than the finder.** Anthropic: precondition counting, model severity as an "ordering hint", CVSS via calculator, human on high+. Glasswing: third-party firms reproduce and re-rate; 90.6% valid but only 62.4% confirmed at claimed severity. OpenAI Aardvark/Codex Security reportedly builds a repo threat model first and validates findings in a sandbox. [primary, fetched for Anthropic; search snippet only for OpenAI] — [docs/best-practices.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/best-practices.md); [Glasswing update](https://www.anthropic.com/research/glasswing-initial-update); [nhimg.org guide](https://nhimg.org/ai-vulnerability-discovery-guide)
- **Human gate before external disclosure.** Anthropic docs: output is "a lead, not a report"; human reproduces before contacting maintainers. Google Big Sleep is described as having the agent reproduce each vulnerability autonomously but keeping a human expert in the loop before reporting; no public precision figure. [primary, fetched for Anthropic; search snippet only for Big Sleep] — [docs/best-practices.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/best-practices.md); [nhimg.org guide](https://nhimg.org/ai-vulnerability-discovery-guide)
- **Abstention as a precision lever, with a recall cost.** On SecPRBench (Oct 2026), OpenAI's Codex Security lowered recall by 8.3 points mostly by abstaining, while Anthropic's harness raised recall by 7.7 points at higher cost; the two embody opposite precision/recall settings. [primary abstract, fetched] — [arXiv 2610.33509](https://arxiv.org/abs/2610.33509)
- **Patch validation ladder, and its known hole.** Anthropic: build → PoC no longer fires → test suite → fresh re-attack, human owns the patch. PatchBench (arXiv, Sept 2026) reportedly finds crash-oriented patch validation is common (including AIxCC teams) and that 16%–38% of patches from AIxCC's Team Atlanta and Claude Code that pass all automatic validation are still semantically incorrect. [primary, fetched for Anthropic; search snippet only for PatchBench] — [blog](https://claude.com/blog/using-llms-to-secure-source-code); [arXiv 2609.04075](https://arxiv.org/abs/2609.04075)
- **AIxCC.** One summary gives final results as 54 of 63 synthetic flaws found (86%), 43 patched, 18 real flaws; a critique notes AIxCC systems presume an existing fuzzing harness and are scored on unattended operation. [search snippet only; source page not identified] — [nhimg.org guide](https://nhimg.org/ai-vulnerability-discovery-guide)
- **Maintainer-facing conduct as part of the design.** Private channel, AI-use disclosure, one serious finding first, attach a fix, 90-day (or ~45 days post-patch) CVD, slow down on request. [primary, fetched] — [docs/best-practices.md](https://raw.githubusercontent.com/anthropics/defending-code-reference-harness/main/docs/best-practices.md); [Glasswing update](https://www.anthropic.com/research/glasswing-initial-update)

### Inferences
- A compact checklist that the sources converge on for a trustworthy automated finding: (1) executable witness reproduced N times; (2) re-reproduced by a separate party with minimal inherited context; (3) reachability through a real interface shown; (4) checked against documented behaviour and the threat model; (5) root-cause dedup against known findings; (6) severity derived from stated preconditions and labelled as an estimate; (7) explicit status vocabulary that separates "reproduced", "unproven", and "benign with evidence"; (8) human sign-off before anything leaves the organisation.
- For bug classes without a crash oracle (auth, logic, configuration), every source concedes verification falls back to argument plus a higher human bar; this is where residual false positives concentrate and where static-only tools should label findings as unverified.
- Writing down benign verdicts with evidence, and tagging rejected findings by cause, is treated as first-class output because it is what prevents alert fatigue and repeat reports.

### Gaps
- Big Sleep, Aardvark/Codex Security, AIxCC, and PatchBench details here come from search-result summaries only; I did not fetch Google Project Zero, OpenAI, DARPA, or the PatchBench paper directly. Treat their numbers as unverified and re-source before publication.
- No GitHub-native tooling (Copilot Autofix, CodeQL AI triage, private vulnerability reporting statistics) was researched.
- No public, like-for-like precision comparison across these systems exists in what I found; SecPRBench measures recall on bug-introducing commits and explicitly does not establish report precision.
