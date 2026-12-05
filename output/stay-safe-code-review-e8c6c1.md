# Stay-safe code review

Reviewed the published `main` at [`e8c6c1c`](https://github.com/chalkbadger/stay-safe/commit/e8c6c1c16fc46e90c1393a5bb86daf285d274725). All 287 repository tests passed. The CI-pinned Wirth validator accepted the contracts. I reproduced errors in configuration validation, suggested edits, explanations and evidence links.

**The strongest evidence of reward hacking is a test that requires the wrong answer.** A malformed Codex reviewer setting and a valid one produced byte-identical reports. Fixing the reader alone would break CI. Another test still passed after I removed every Claude JSON finding’s link to its interpretation source. Both are ways to earn a passing result while a user-facing claim fails. The repository also contains successful independent challenges and tests that catch real regressions. I found no evidence of deliberate manipulation.

## 1. A test rewards a clean report for a configuration Codex rejects

**High priority.** In a named App, `approvals_reviewer = 7` and `approvals_reviewer = "user"` both returned exit 0, no gaps, and the same two App findings. Their JSON was byte-identical. The existing test puts both values in one loop, expects the same catalog and findings, and explicitly asserts an empty gap list. Codex loads a typed configuration, and an integer cannot deserialize as its reviewer enum. The project already tracks this in #182. A former test used the same expectation for a quoted App boolean. Review on #181 corrected that case. [Current test](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/tests/see_every_connection_and_setting/test_unlisted_settings.py#L43-L60) · [Codex reviewer type](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/protocol/src/config_types.rs#L175-L190) · [Typed loader](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/core/src/config/mod.rs#L1635-L1654) · [Issue #182](https://github.com/chalkbadger/stay-safe/issues/182) · [Earlier correction](https://github.com/chalkbadger/stay-safe/pull/181)

**A second route still produces false success.** In an otherwise valid file, set `features.apps = false` and `apps.notes.enabled = "false"`. Stay-safe returned exit 0 with zero findings and zero gaps. Keeping the Apps feature off and changing the string to the boolean `false` produced the same clean result. Keeping the malformed string and removing only the global off switch produced exit 2 and a generic boolean gap. The reader skips the named App’s boolean check when the global switch is off. Codex declares that field as a boolean before applying the feature switch. Fix the shared App-validation path so a disabled App keeps its off reason alongside field-specific load errors. The four tool fields specified by #184 are distinct from this App-level field. [Reader](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/stay_safe/codex.py#L290-L309) · [Codex App type](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/config/src/types.rs#L535-L542) · [Issue #184 scope](https://github.com/chalkbadger/stay-safe/issues/184)

## 2. Two suggested edits imply that App defaults override named tools

**High priority.** I started with the App below and applied each suggested default edit separately. The initial report contained two findings on the App and two on its `archive` tool. All five runs, including the controls, exited 0 with no inspection gaps.

```toml
[apps.notes]
default_tools_enabled = true
default_tools_approval_mode = "auto"

[apps.notes.tools.archive]
enabled = true
approval_mode = "approve"
```

| Suggested edit | Observed after applying it | One-setting control |
| --- | --- | --- |
| Remove `default_tools_enabled` and set `destructive_enabled = false`. The advice says destructive or unmarked tools turn off. | The App-level destructive finding disappeared. The tool retained `destructive_tools` because its own `enabled` was still true. | On that edited file, setting the tool’s `enabled = false` removed its destructive finding. |
| Set the App’s `default_tools_approval_mode = "prompt"`. The stricter option describes this as prompting for every tool. | The App-level server-hints finding disappeared. The tool retained `automatic_tools` because its own mode was still `approve`. | On that edited file, changing the tool’s `approval_mode` to `"prompt"` removed its automatic-approval finding. |

The reader already models both exceptions. The mistake is in the advice, and its text-comparison test expects the same overstatement. Qualify the two default edits at the point of action. Where the snapshot contains a named override, identify the surviving tool. Replace the broad wording expectations with these before/edit/after cases. [Advice about prompting](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/stay_safe/report.py#L184-L189) · [Advice about destructive tools](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/stay_safe/report.py#L322-L334) · [Test expectations](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/tests/findings_say_what_to_do/test_what_to_do.py#L111-L145) · [Codex precedence](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/connectors/src/app_tool_policy.rs#L251-L305)

## 3. Full-access reporting gets both the cause and the available tools wrong

**Medium priority.** I configured `approval_policy = "never"`, `sandbox_mode = "danger-full-access"`, `features.apps = false`, and one HTTP MCP server whose default tool mode was explicitly `"prompt"`. Stay-safe emitted `automatic_tools` on `approval_policy`. Its JSON explanation said the tool approval mode was `approve`. The Markdown identified the full-access combination. Changing only the sandbox to `workspace-write` removed the global finding. Derive the JSON explanation from the condition that produced the finding. The rule-level test only requires a nonempty explanation. [Rule text](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/stay_safe/rules.py#L23-L28) · [Markdown explanation](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/stay_safe/report.py#L270-L279) · [Rule test](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/tests/each_risk_shows_its_cause/test_rules.py#L21-L26) · [Codex approval decision](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/codex-mcp/src/mcp/mod.rs#L91-L110)

**The same setup exposes a separate false positive.** Adding `enabled_tools = []` to the sole server left the global finding in place. Listing one tool also yielded the finding. Switching the server off removed it. The empty list admits no tool through Codex’s filter, and Apps were off. Stay-safe decides reachability from the server’s enabled label, even when its own reader has seen the empty allowlist. The originating issue specified an enabled server as sufficient. That proxy carried through implementation and review. Tighten the claim to a connection that could supply a tool under the configuration and use the empty and nonempty lists as controls. [Reachability check](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/stay_safe/codex.py#L470-L484) · [Current controls](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/tests/each_risk_shows_its_cause/test_conditions.py#L59-L83) · [Codex tool filter](https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/codex-mcp/src/tools.rs#L63-L95) · [Issue #141](https://github.com/chalkbadger/stay-safe/issues/141)

## 4. Following a Claude WebFetch finding leads to Codex-only evidence

**Medium priority.** I selected a Claude settings file with mode `default` and one `WebFetch(domain:example.invalid)` allow rule. The CLI returned one `network_access` finding and exit 0. Its Markdown Rule link opened the shared rule-index section, which says the rule only reports Codex’s `sandbox_workspace_write.network_access`. The Claude meaning is documented elsewhere and available through the report’s Sources section. The evidence-index test requires a Codex link and checks settings rows against the Codex table. Give the shared section a labeled Claude setting link and test the actual route from the rendered finding. [Rendered link construction](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/stay_safe/claude_report.py#L255-L267) · [Rule-index destination](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/docs/rules.md#network_access) · [Index test](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/tests/follow_rule_evidence/test_index.py#L65-L75) · [Claude meanings](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/harnesses/claude-code.md)

## 5. All 287 tests accept missing interpretation links in Claude JSON

**Executed mutation, isolated copy only.** I changed the argument to the Claude finding’s `interpretation_source` link builder from the Git revision to `provenance["tool_revision"]`, the content fingerprint. The link builder accepts a commit SHA, so it returned `null`. With a known source commit, a synthetic Bash and WebFetch report then returned exit 0, no gaps, and two null interpretation links. The original revision returned both correct URLs. The entire modified suite still passed. As a control, pointing the same field at the Codex meanings file made the cited test fail at line 35.

The test explicitly accepts `None` without checking whether the revision is known. Assert the full pinned URL for a known commit and use a separate unknown-revision case for the allowed null. This is a gap in the evidence. Published `main` populated both links in the control run. [Link construction](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/stay_safe/claude_report.py#L123-L130) · [Assertion](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/tests/each_risk_shows_its_cause/test_claude_risks.py#L24-L39) · [Link-builder contract](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/stay_safe/provenance.py#L125-L128)

## What to change in review

1. **Start with #182 and the named App boolean.** Decide load validity from the pinned upstream type. Apply the existing off-reason and sibling-preservation decisions after validation. A setting can have no risk rule of its own and still prevent the file from loading.
2. **For advice changes, apply the displayed edit to a fixture with one competing setting.** State the expected result from upstream first. Check which finding disappeared, which configured exception survived, and whether the explanation still holds in Markdown and JSON where both expose it. This uses the approach already proposed in #39. [Remediation issue](https://github.com/chalkbadger/stay-safe/issues/39) · [Wirth evidence standard](https://github.com/chalkbadger/wirth/blob/main/docs/workflow.md#adequate-tests)
3. **Keep tests that check an observable difference.** The original Claude review recorded a failing case, a correction, and a rerun for settings that survive a mode change. Use that example when replacing prose assertions that lock in a wrong answer. [Claude review record](https://github.com/chalkbadger/stay-safe/pull/164#issuecomment-7106815272)

## Reproduction and scope

I verified the contents and modes of all 124 published files, reconstructed the Git tree and commit, and ran on macOS 26.6 arm64, Python 3.15.2. The baseline command `python -B check_tests.py` passed all 287 tests in 44.418 seconds with the packaging dependencies required by CI. The same command on the missing-link mutation passed all 287 in 45.385 seconds. The Wirth validator at CI’s pin, `df613c9`, accepted the baseline structure. [Reviewed revision](https://github.com/chalkbadger/stay-safe/tree/e8c6c1c16fc46e90c1393a5bb86daf285d274725) · [CI configuration](https://github.com/chalkbadger/stay-safe/blob/e8c6c1c16fc46e90c1393a5bb86daf285d274725/.github/workflows/checks.yml)

For the Codex fixtures use `python3 -B -m stay_safe --agent codex --config case.toml --format json` and replace `json` with `markdown` to see the advice. Sections 1 and 2 use this top-level baseline before their App blocks:

```toml
approval_policy = "on-request"
sandbox_mode = "read-only"
shell_environment_policy.inherit = "none"
```

For section 3, use the following file and vary the one setting named in each control:

```toml
approval_policy = "never"
sandbox_mode = "danger-full-access"
shell_environment_policy.inherit = "none"
features.apps = false

[mcp_servers.demo]
url = "https://example.invalid/mcp"
default_tools_approval_mode = "prompt"
```

For Claude comparisons use `--agent claude --config settings.json`. All review fixtures were synthetic. I exercised stay-safe’s normal CLI and checked the relevant pinned upstream source. I did not run a live agent or connect to a configured service. This review sampled contracts, evidence, and PR history. It does not certify every rule, release artifact or prior review.
