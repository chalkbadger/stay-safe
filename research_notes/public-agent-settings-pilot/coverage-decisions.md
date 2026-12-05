# When a stay-safe report should be incomplete

**Decision proposed for the explicit-file scan.** Mark a report incomplete when a missing input or an uninterpreted setting prevents stay-safe from answering a security question about the selected file. If the file was read and the answer is “this file does not set it,” say that. Do not infer an effective runtime value. A broad permission that was successfully understood is a finding and can appear in a completed scan.

## Effect on the 111 pilot files

| Policy applied to the frozen reports | Complete for the selected checks | Incomplete |
|---|---:|---:|
| Original CLI results | 1 | 110 |
| Treat an omitted mode or policy in a successfully parsed file as an informational note | 44 | 67 |
| Also interpret the observed, well-typed Claude attribution fields | 50 | 61 |

The first change removes 43 unnecessary incomplete results. In total 107 files omitted at least one of the three fields. The other 64 of those files also had a substantive gap, so they remain incomplete under the omission rule. The fields were Claude `permissions.defaultMode`, Codex `approval_policy` and Codex `sandbox_mode`. No value, including a permissive or restrictive default, was substituted. These numbers are per file. The actual recorded exit codes remain unchanged.

The second change resolves six more examples hidden behind “other fields.” In four files, Claude's `attribution` specified only commit or pull-request credit text. In two, it also set `sessionUrl` to false. The first case is outside a permissions scan once its shape is understood. The second yields a privacy fact worth showing. The file requests that Claude omit the session link it would otherwise be instructed to add to cloud or Remote Control commits and pull requests. This does not establish that no one shared a link. Unknown subfields or malformed values remain unresolved. [Anthropic’s setting definitions](https://code.claude.com/docs/en/settings-reference#attributionsessionurl) distinguish the two.

## Which decisions belong where

| Evidence | What the user should see | Affects completeness? |
|---|---|---|
| A valid selected file omits a mode or policy | “This file does not set a sandbox mode. The active mode depends on your other settings and how Codex starts.” | No |
| The reader understands a broad permission or a consequential choice | Describe its scope and any applicable conditions. Give it the appropriate prominence even on a successful scan. | No |
| A conditional behavior is fully described by the file and the remaining question concerns the live session | Describe the condition and what the scan did not observe. | No, for a file-only claim |
| A selected file is missing, unreadable or cannot be parsed | Name the failed input and say which answers are unavailable. | Yes |
| A malformed rule, unknown field, or unread policy might change the security answer | Show what was understood, identify the unresolved question, and keep it open. | Yes |
| No report could be produced | Give the caller a distinct operational error, as proposed in issue 350. | Separate from the status of a report that was produced |

Apply this per file. In a multi-file run, one unresolved input keeps the combined status incomplete even if other inputs contain only notes. For discovery, first determine whether every required source was accessible. An unread file cannot support a statement that a setting was omitted. For a question about the **effective session**, a file-only scan should say that the session was outside scope.

## What still deserves engineering work

Every one of the remaining 61 files is assigned once below, with permission-rule questions first when a file has several gaps. Resolving the first listed question need not clear the entire file.

| First question to resolve | Files | Next piece of evidence |
|---|---:|---|
| Which Claude actions are allowed, prompt, or are denied? | 32 | Inspect the actual tool and rule shape. Eighteen files had unsupported allow tools, 17 had unevaluated ask/deny lists, and one flagged malformed deny entries. The groups overlap. Eight files had only unsupported allow tools left and nine had only unevaluated ask/deny lists left. Show what a rule matches and which rules take precedence. Do not claim an effective decision for an unspecified command. |
| What did other top-level Claude settings configure? | 18 | These include plugins, marketplaces, environment settings, MCP enablement and worktree settings. An empty collection, a disabled entry and an enabled entry warrant different answers. A declared plugin or server is not proof it is installed or running. |
| What Codex capability remains unknown? | 10 | Inspect the actual keys under features, MCP, plugins, hooks or shell environment policy. An unresolved execution policy or environment scope can materially change the answer. |
| What does another Claude permissions field change? | 1 | Identify its scope and documented meaning before classifying the result. |

**First implementation.** Extend the existing [exit-status issue #350](https://github.com/chalkbadger/stay-safe/issues/350) to cover omitted fields in valid, explicitly selected files. Use the reader's knowledge of whether the file and parent table were read. Production severity should be attached to structured reasons at the source. The historical replay uses a few exact diagnostic strings because the old reports only stored prose.

**Acceptance checks.** A valid file with an omitted mode still explains the unknown effective mode and completes. A file granting broad access still shows that finding and can complete. A malformed permissions table still produces an incomplete report. A file with both an omission and an unknown security field stays incomplete, and the same holds when the two occur in different selected files. JSON, terminal output, Markdown, HTML, SARIF and process status must agree on what was left unchecked. Distinguish a failure to produce a report separately. After that change, the highest-value follow-up is Claude rule coverage, including the existing [file-tool permissions issue #419](https://github.com/chalkbadger/stay-safe/issues/419).

## Evidence and limits

The companion replay checks all 111 input blobs against the pinned Git object IDs and joins them to the original scanner reports and recorded statuses from revision `944bb01`. It preserves any unrecognized reason as unresolved. Negative controls cover an unread file, malformed parent table, unexpected attribution field or type, and a file with both an omission and an unresolved setting. The replay reads data only and prints aggregate counts. It makes no change to the CLI or the original evidence. The replay's second step is deliberately limited to the observed attribution shapes, not arbitrary settings that happen to use the same generic message.

Sources for interpretation include [Claude permission precedence](https://code.claude.com/docs/en/permissions), [Claude's settings reference](https://code.claude.com/docs/en/settings-reference) and [Codex configuration precedence](https://developers.openai.com/codex/config-basic/).
