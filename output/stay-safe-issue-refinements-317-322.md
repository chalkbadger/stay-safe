# Stay-safe issue refinements

The six approved issue bodies and decision comments are published on GitHub. The issue links below are the source for subsequent changes.

| Issue | Implementation | Independent review |
| --- | --- | --- |
| [#317](https://github.com/chalkbadger/stay-safe/issues/317) | [PR #324](https://github.com/chalkbadger/stay-safe/pull/324) | [Final review](https://github.com/chalkbadger/stay-safe/pull/324#issuecomment-7331204553) |
| [#318](https://github.com/chalkbadger/stay-safe/issues/318) | [PR #325](https://github.com/chalkbadger/stay-safe/pull/325) | [Final review](https://github.com/chalkbadger/stay-safe/pull/325#issuecomment-7331004588) |
| [#319](https://github.com/chalkbadger/stay-safe/issues/319) | [PR #326](https://github.com/chalkbadger/stay-safe/pull/326) | [Final review](https://github.com/chalkbadger/stay-safe/pull/326#issuecomment-7331144321) |
| [#320](https://github.com/chalkbadger/stay-safe/issues/320) | [PR #327](https://github.com/chalkbadger/stay-safe/pull/327) | [Final review](https://github.com/chalkbadger/stay-safe/pull/327#issuecomment-7331089974) |
| [#321](https://github.com/chalkbadger/stay-safe/issues/321) | [PR #323](https://github.com/chalkbadger/stay-safe/pull/323) | [Final review](https://github.com/chalkbadger/stay-safe/pull/323#issuecomment-7331046134) |
| [#322](https://github.com/chalkbadger/stay-safe/issues/322) | [PR #328](https://github.com/chalkbadger/stay-safe/pull/328) | [Final review](https://github.com/chalkbadger/stay-safe/pull/328#issuecomment-7331126364) |


---

# [#317 · Report a project’s configured .codex write grant when Codex ignores its profile selector](https://github.com/chalkbadger/stay-safe/issues/317)

## Now

At `68c6a8f`, a user who inspects the selected workspace’s project config can see zero findings even though that file explicitly grants write access to its own `.codex` directory. The same grant is reported when the project file has no legacy profile selector. Both reports exit 2, so the exit code alone cannot tell the user whether the grant was identified.

Codex 0.172.0 strips both legacy profile keys from project layers before merging them. A top-level selector that reaches startup through the user config can stop loading. The project grant and profile message each have an existing interpretation. [Project filter](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L1351-L1367) · [Profile and direct-grant meanings](https://github.com/chalkbadger/stay-safe/blob/68c6a8f9b835b923721c49260629587b97b620ba/harnesses/codex.md#L71-L79)

## Change

When the file selected with `--config` is the `--workspace` directory’s own `.codex/config.toml`, check its direct write grant even when the project file contains a legacy profile selector or table. Keep the existing conditions for a direct grant and the separate explanation of the profile setting.

## After

When I inspect my project settings, I see which setting grants writes to the project’s `.codex` directory. I can review that grant even though Codex ignores the project’s profile selector.

## Success

- For a qualifying project file, show one `writable_project_settings` finding attributed to that file’s `sandbox_workspace_write.writable_roots`. With a selector, also show the existing profile explanation and the broader writable-roots gap. The report exits 2.
- Compare the same project grant with no legacy profile key, a selector, a legacy profile table alone, and both keys. Each qualifying project case identifies the grant once. Removing the grant removes that finding.
- Inspect the selector case as the user’s Codex config. It retains the profile gap and gives no direct-grant finding. Keep the existing controls for explicit permission profiles, inactive or invalid roots, and a workspace whose settings directory is the user’s Codex home.
- Narrow the profile exception in the evidence for `check_workspace_settings` to the cases where it applies. The report identifies the setting while withholding private paths.

## Not included

Discovering project layers, changing how files outside the selected project are classified, interpreting other project-denylisted keys, resolving relative writable roots, or checking project trust or live writes.

### [Decision comment](https://github.com/chalkbadger/stay-safe/issues/317#issuecomment-7330858127)

The direct-grant warning from [#35](https://github.com/chalkbadger/stay-safe/issues/35) and the profile explanation from [#21](https://github.com/chalkbadger/stay-safe/issues/21) apply together in a selected project file. The existing test grouped genuine permission-profile selection with an ignored legacy project selector. Its broad “select a profile and see no warning” wording hid that distinction. A legacy table alone already passes the grant check at the baseline and serves as a control. [Current grant check](https://github.com/chalkbadger/stay-safe/blob/68c6a8f9b835b923721c49260629587b97b620ba/stay_safe/codex.py#L240-L257) · [Existing evidence](https://github.com/chalkbadger/stay-safe/blob/68c6a8f9b835b923721c49260629587b97b620ba/tests/check_workspace_settings/test_workspace.py#L169-L185)


---

# [#318 · Offer a read-only edit when prompts are off and the sandbox mode is missing](https://github.com/chalkbadger/stay-safe/issues/318)

## Now

At `68c6a8f`, a file with `approval_policy = "never"` and no sandbox selector gets the missing-sandbox gap and exit 2. Its proposed edit sets `approval_policy = "on-request"` and adds `sandbox_mode = "workspace-write"`. A user can paste that edit to turn prompts back on and give commands write access they did not have. With an explicit `read-only` mode, the advice already preserves it.

In Codex 0.172.0, a folder without a recorded trust decision can get the built-in read-only profile. The file alone does not establish which sandbox the session uses. [Built-in profile selection](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/permissions.rs#L72-L83) · [Current advice test](https://github.com/chalkbadger/stay-safe/blob/68c6a8f9b835b923721c49260629587b97b620ba/tests/findings_say_what_to_do/test_what_to_do.py#L406-L413)

## Change

When the finding would recommend a sandbox for a file that omits it, offer `read-only` first. The ready-to-paste edit sets `approval_policy = "on-request"` and `sandbox_mode = "read-only"`. Present `workspace-write` as an optional choice and explain that it permits workspace writes. Give the same ordering in the missing-sandbox gap. Preserve the existing advice for a selected permission profile.

## After

When I follow the suggested edit to turn prompts back on, I don’t grant commands write access to my workspace. If I want them to write there, I can see which choice allows it.

## Success

- In the single-file case above, check the actual suggested edit, the explanatory advice, and the missing-sandbox step. The edit sets both requested values. The advice describes workspace writes as optional, and the gap lists read-only first. The original file still reports the gap and exits 2.
- When an inspected file selects a permission profile with `default_permissions`, the edit changes only `approval_policy`. The gap directs the user to review the selected profile, including when another inspected file supplies it. [#117](https://github.com/chalkbadger/stay-safe/issues/117)
- Keep the existing advice for explicit `read-only`, `workspace-write`, and `danger-full-access` and the existing cross-file protections. Ordinary commands can still run without prompting under `on-request`.

## Not included

Inferring the effective sandbox from trust, command-line flags or host state, changing advice for a file already on `on-request`, or changing remediation for an explicit full-access sandbox.

### [Decision comment](https://github.com/chalkbadger/stay-safe/issues/318#issuecomment-7330860569)

The existing `findings_say_what_to_do` evidence promises that the advice does not weaken the sandbox. Its missing-mode case accepted a ready-to-paste edit that can expand writes. Keep the promise and correct the expected edit. [#165](https://github.com/chalkbadger/stay-safe/issues/165) explains which prompts change. [#117](https://github.com/chalkbadger/stay-safe/issues/117) still governs files that select a permission profile. Neither requires resolving the user’s live sandbox.


---

# [#319 · Show the existing Codex skills gap for ~/.agents/skills](https://github.com/chalkbadger/stay-safe/issues/319)

## Now

When I keep a skill in `~/.agents/skills`, a default Codex scan can tell me there is nothing to review. At `68c6a8f`, a single regular `SKILL.md` under that folder gives zero gaps and exit 0 in an otherwise fully checked setup. Moving the same skill to `$CODEX_HOME/skills` gives the skills gap and exit 2. Codex 0.172.0 loads both folders as user skills. A skill can name an MCP dependency that Codex offers to install. [User skill folders](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/host_roots.rs#L151-L166) · [Dependency handling](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_skill_dependencies.rs#L40-L83)

## Change

When stay-safe inspects the Codex home, apply its existing skills search to `~/.agents/skills` as well as `$CODEX_HOME/skills`. Identify the folder that needs review. Use the current depth, hidden-folder and link rules. Update the skills row in `harnesses/codex.md` and the evidence for `see_every_connection_and_setting` to name both locations. [Current search](https://github.com/chalkbadger/stay-safe/blob/68c6a8f9b835b923721c49260629587b97b620ba/stay_safe/cli.py#L79-L119)

## After

When I run a default scan, I see which user skills folder I should review. If stay-safe could not inspect that folder, the report tells me what it could not check.

## Success

- With a skill only in `~/.agents/skills`, the report names that folder under “Not checked” and exits 2. Redirecting `CODEX_HOME` leaves the second folder under the user’s home.
- A regular `SKILL.md` the scanner can identify gives the ordinary skills gap even if its contents are unreadable. A directory the scanner cannot list, with no skill confirmed in that root, gives the could-not-check gap and exit 2.
- With skills in both roots, the user can identify both folders to review. With no skill in either root, or a skill only under the lookalike `~/.agents/notskills`, there is no skills gap. The existing `$CODEX_HOME/skills` cases keep their expected results.
- Explicit `--config` scans retain their file-only scope. The PR shows the two roots in the meanings row and in the contract evidence.

## Not included

Repository or system skills, reading skill text or MCP dependencies, or changing how far stay-safe searches within a root.

### [Decision comment](https://github.com/chalkbadger/stay-safe/issues/319#issuecomment-7330862801)

[#142](https://github.com/chalkbadger/stay-safe/issues/142) established the presence check and the separate unreadable-location message. This extends the same user experience to the second user root. Directory access and file-content access need different controls because only the former is needed to discover a visible regular file. [#257](https://github.com/chalkbadger/stay-safe/issues/257) separately covers what installed skills tell the agent to do.


---

# [#320 · Report the unchecked launch location for a stdio MCP server with a named environment](https://github.com/chalkbadger/stay-safe/issues/320)

## Now

At `68c6a8f`, a stdio MCP server with `environment_id = "devbox"` gets the same program finding as one with the field omitted. The report says the program can start “on your computer”, lists zero gaps, and exits 0. That can send a user to check the files or credentials of the wrong machine. The reader recognizes the field and does not evaluate its meaning. [Reader](https://github.com/chalkbadger/stay-safe/blob/68c6a8f9b835b923721c49260629587b97b620ba/stay_safe/codex.py#L342-L346) · [Original reproduction](https://github.com/chalkbadger/stay-safe/issues/92#issuecomment-7117255791)

In Codex 0.172.0 the field defaults to `local`. A different name directs the launch through the selected environment’s executor. A name that is not registered can prevent startup. [Field](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/mcp_types.rs#L238-L241) · [Default](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/mcp_types.rs#L24-L25) · [Launcher](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/rmcp_client.rs#L1521-L1537) · [Unregistered environment](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/runtime.rs#L1314-L1321)

## Change

For a stdio MCP server configured with a named environment other than `local`, keep the program finding and add one “Not checked” entry tied to that server. Explain that the file selects an environment to run the program and that stay-safe has not checked whether it exists or which machine would run the program. Identify the server by its reportable name and withhold the environment ID. Add the field and its pinned launch semantics to the Codex meanings table.

## After

When I inspect my server configuration, I see that it names a program and delegates its launch to an environment. I know to check that environment before deciding which machine’s files or credentials the program could reach.

## Success

- With a synthetic stdio server named `remote_tool` in a named environment, the report keeps `configured_program`, attributes one launch-location gap to `mcp_servers.remote_tool`, and exits 2. The gap explains that both the environment’s existence and the machine are unchecked.
- In an otherwise identical, gap-free fixture, omitting `environment_id` or setting it to `"local"` keeps the program finding, produces no launch-location gap, and exits 0. In a file with a local and a named-environment server, only the latter gets the gap.
- The environment ID and configured command stay private in Markdown, plain text, JSON, SARIF and the saved report. The PR links the new meanings-table row to the pinned Codex source.

## Not included

Changing the headline or “Your setup” wording tracked in [#92](https://github.com/chalkbadger/stay-safe/issues/92#issuecomment-7117255791), HTTP servers, reading `environments.toml`, probing an executor, or interpreting other MCP fields.

### [Decision comment](https://github.com/chalkbadger/stay-safe/issues/320#issuecomment-7330865152)

Round 1 identified W5 as a field the reader accepts without interpreting it. The program finding is supported by the configured command. The missing observation is where a maintainer should review its access. The environment name establishes which executor Codex would ask, while its existence and host remain unchecked. [#92](https://github.com/chalkbadger/stay-safe/issues/92#issuecomment-7117255791) records the separate wording change. Other fields from the round 1 inventory need their own evidence.


---

# [#321 · Show when full access can turn a cached web-search preference into live search](https://github.com/chalkbadger/stay-safe/issues/321)

## Now

At `68c6a8f`, the same file can set `web_search = "cached"` and `sandbox_mode = "danger-full-access"`. “Your setup” says only “Web search: cached”. With `approval_policy = "on-request"`, the example reports zero gaps and exits 0, just like the workspace-write control. A user can read that as assurance that the search tool stays off the live web.

Codex 0.172.0 tries live search first for the full-access case. The provider must support external web access and the search-mode requirements must allow live. The source tests cover both the default-capability case that selects live and the requirements case that stays cached. [Sandbox translation](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/permission_config.rs#L91-L102) · [Per-turn resolver](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/mod.rs#L3331-L3375) · [Default capabilities](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/config_tests.rs#L7128-L7137) · [Search-mode restriction](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/config_tests.rs#L7204-L7226)

## Change

When the same snapshot explicitly selects cached web search and full access, qualify the configured value in “Your setup”. For example, “Web search is configured as cached. With full access, Codex can use live search.” Add one “Not checked” entry explaining that the provider and search-mode requirements determine whether live is allowed. Keep the action specific to the built-in search tool: set `web_search = "disabled"` to turn it off, or keep `cached` and use a restricted sandbox to avoid the full-access promotion. Cite the pinned resolver in the Codex meanings table.

## After

When I review cached search alongside full access, I see that Codex can search the live web. I know how to turn the search tool off and why my file alone cannot establish the per-turn mode.

## Success

- The full-access fixture above shows `cached` as configured, explains the possible switch to live at the point where the mode is listed, names both unchecked conditions in one gap and exits 2.
- Cached with workspace-write or read-only keeps its ordinary configured-value display. Disabled or indexed with full access gets no gap for this interaction. The controls preserve unrelated findings and gaps.
- Keep snapshots independent. A cached preference in one file and full access only in another do not trigger the new qualification or gap. The PR shows the meanings-table evidence and the readable and machine-readable results.

## Not included

An omitted search preference, broader outbound-channel inventory (#25), reading provider capabilities or managed requirements, and determining whether a search ran.

### [Decision comment](https://github.com/chalkbadger/stay-safe/issues/321#issuecomment-7330852464)

W6 is a same-file interaction. The owner chose to explain it both where the user sees the preference and in “Not checked”. A bare cached label is misleading even when another paragraph supplies the caveat. Exit 2 also makes the unresolved per-turn mode visible to callers. Keep the recorded preference and avoid assuming the provider’s answer. [Outbound-channel inventory](https://github.com/chalkbadger/stay-safe/issues/25)


---

# [#322 · Report how Codex treats the reserved ChatGPT Apps server name](https://github.com/chalkbadger/stay-safe/issues/322)

## Now

At `68c6a8f`, three `[mcp_servers.codex_apps]` fixtures produce the same findings as an ordinary server named `helper`, with zero gaps and exit 0. Disabling the reserved server beside an approved `[apps.alpha]` still produces app warnings. A server-level approval of `"approve"` still produces an automatic-approval warning. A configured command still appears as a program the session can start.

Codex 0.172.0 carries the disabled name forward when registering the Apps connection. It takes app tool approval from `[apps]`. For the session registrations in these fixtures, its own registration or removal outranks the configured command or URL. The available launch evidence leaves behavior outside sessions unresolved. [Disabled-name handling](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/catalog.rs#L627-L658) · [Carried forward](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/catalog.rs#L771-L778) · [Session registration](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp.rs#L503-L525) · [Precedence](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/catalog.rs#L140-L157) · [Approval](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_tool_call.rs#L2172-L2184) · [Threadless status](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/mcp/mod.rs#L572-L610)

## Change

Interpret the reserved name in its own snapshot. When the table explicitly disables the Apps connection, show the connection and affected configured apps as off, give the reason, and remove findings and advice that rely on those apps being available. Explain that app approvals come from `[apps]` and omit warnings based solely on the reserved server table’s approval setting. An independently configured app approval still receives its ordinary evaluation when the connection is available.

For a configured command on an enabled reserved table, explain that a session does not use that command. Put the unanswered launch question outside sessions under “Not checked”, scoped to that server. Keep the configured transport visible with its private value withheld. Explain the reserved name in the Codex meanings table.

## After

When I inspect this table, I can see whether my settings turn Apps off and which setting controls app approval. If I configured a program there, I can distinguish the known session behavior from the launch behavior I still need to review.

## Success

- With a disabled reserved server and an `[apps.alpha]` approval, the user sees the Apps connection and app marked off with the disabling setting identified. The previous approval and destructive-tool warnings for that inactive app disappear. This resolved case adds no reserved-name gap.
- With an HTTP reserved table setting its own default tool approval to `"approve"`, the report identifies `[apps]` as the approval source. It gives no automatic-approval warning based solely on that server setting and no gap for the resolved approval. A separately configured, applicable app approval still shows its finding.
- With a configured command on the enabled reserved table, the report identifies the configured transport, explains that the session ignores it, and adds one gap for launch behavior outside sessions. It exits 2 in the isolated fixture. No finding or setup line presents that configured program as a confirmed session launch.
- For the three matching `helper` controls, retain ordinary server and app behavior and add no reserved-name gap. Preserve unrelated findings in the same report and withhold the configured command and URL in all output formats.

## Not included

Plugins or managed requirements that supply registrations, observing ChatGPT sign-in, proving what all threadless callers do, and changing approval behavior for ordinary servers. Related: #116 and #106.

### [Decision comment](https://github.com/chalkbadger/stay-safe/issues/322#issuecomment-7330854725)

W3 and W4 share the reserved server name. The owner chose to correct the Apps and approval statements directly. A blanket gap would leave readers with warnings about an inactive app or an approval setting the session ignores. The launch evidence is narrower, so only the unresolved behavior outside sessions gets a gap. [Apps-off precedent](https://github.com/chalkbadger/stay-safe/issues/116) · [App approval source](https://github.com/chalkbadger/stay-safe/issues/106)
