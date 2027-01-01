# Codex configuration meanings

The table gives upstream meanings for settings the Codex reader sees in a file
snapshot. See [settings listed per file](../contracts/claims.md#codex-settings-listed-from-each-config-file) and [defaults when configuration is absent](../contracts/claims.md#codex-with-no-config-file-or-approval-left-unset). The interpretations do not
establish a session's effective policy, live access, or whether an incident will occur. CLI overrides,
selected profiles, project trust and precedence, managed policies and runtime state are
uninspected. Discovery reads project configuration only for [MCP declarations](#project-mcp-declarations).
Explicit file selections stay separate snapshots. The [scope text](../docs/report.md#full-scope)
depends on whether the scan lists project declarations and checks system requirements.
Missing approval or sandbox selectors are gaps; their defaults are not
inferred. The [tool-approval] and [shell-environment-input] sources define the
defaults below. The rules follow the selected file's policy,
not uninspected runtime layers or actual tool annotations. An open tool catalog can
retain a parent policy risk; a closed allowlist loses it when every allowed tool is
denied or has its own approval override. Without a tool override, the reader uses the
server or app default. Codex can also apply an account-specific or managed App policy
([order][app-unnamed-approval]). `apps._default` is a policy template for named apps;
[each_risk_shows_its_cause](../contracts/claims.md#each_risk_shows_its_cause-each-warning-identifies-the-setting-and-evidence-behind-it)
says which entry carries each resulting risk. An approval mode alone does not determine a live call’s outcome.
Tool overrides belong to named apps. Tool allow and deny lists (`enabled_tools`,
`disabled_tools`) apply only to MCP servers: Codex's [app settings][app-config] have neither.
Unsupported `apps._default.tools` blocks are skipped with a gap; they create no child tool
entries or risk facts.

Codex [requires typed App and tool settings][app-config]. A named App's `default_tools_enabled` and
each tool's `enabled` take unquoted booleans. The App's `default_tools_approval_mode` and each tool's
`approval_mode` take a supported approval mode. See [App load errors in the report](../contracts/claims.md#codex-app-settings-that-stop-codex-loading-the-file).

For a tool of an enabled app, Codex uses the first that is set: the tool's `enabled`,
the app's `default_tools_enabled`, then `destructive_enabled` from the app, then
`_default`, then `true` ([order][app-tool-policy], [tests][app-tool-policy-tests]).
When `destructive_enabled` decides and is `false`, tools marked destructive, or without a mark, are left out;
the report names where the value comes from. The rows below call this Codex's order.

`documented` means the interpretation is supported by the linked official source;
`documented in source` identifies behavior read at the cited implementation revision,
not observed in a live tool call. `documented: retired` and `documented: deprecated`
identify values the official reference retires or deprecates; both remain unhandled.
`inferred` identifies stay-safe's stated inference. `open` means the reader does not
handle that meaning. `confirmed by the maintainer` and `disputed` are available for
future review; no row currently claims either status.

The literal Catalog and Rules clauses are the expected observations and risk IDs
for the named entry in each independent fixture in
[meanings.json](../tests/see_every_connection_and_setting/meanings.json). `none` means no entry or no risk,
respectively. Gap says whether that fixture needs an inspection gap. The
[table test](../tests/see_every_connection_and_setting/test_meanings.py) compares the reader's result to these
authored expectations; it does not derive expectations from the reader or its rules.
Additional positive and negative cases live under
[tests/see_what_the_sandbox_stops](../tests/see_what_the_sandbox_stops/test_conditions.py).

Unless a row or section names another release,
Codex source links are pinned to OpenAI Codex `rust-v0.172.0`
(`3d86e43b075adeba2193ec5c22ac92f55afd82e6`). On 2026-11-25 we rechecked the cited
passages for the meanings below. The [release scan](https://github.com/chalkbadger/stay-safe/pull/131#issuecomment-7176657473)
lists new and changed configuration fields. The [0.172.0 field review](../docs/codex-0.172.0-fields.md)
explains how the report handles each change since 0.171.0.
The configuration reference was read on 2026-11-02 for retired values.
The `auto` default is defined by [AppToolApproval][tool-default].

For a confirmed project file that leaves out `shell_environment_policy.inherit`,
see the contract for [setup](../contracts/claims.md#codex-inheritance-left-unset-in-a-project-file)
and [findings](../contracts/claims.md#command-environment-findings-for-selected-codex-project-files).

| Setting | Value | Meaning stay-safe uses | Source | Status |
| --- | --- | --- | --- | --- |
| `approval_policy` | `never` | Permitted commands do not ask for approval; the sandbox remains separate. Catalog: `never`. Rules: `commands_without_prompts`. Gap: no. | [approval] | documented |
| `approval_policy` | `on-request` | The model decides when to request approval; this is not blanket preapproval. In a restricted sandbox, a command that no execution rule matches runs inside the sandbox without asking unless Codex flags it as dangerous, which `never` refuses and `on-request` can ask about ([fallback][restricted-commands]); a matching rule can still require a prompt, even for an ordinary command ([rules][rule-prompts]). If the setting is omitted in a project recorded as untrusted, Codex can use its more restrictive [inherited policy][inherited-approval]. Catalog: `on-request`. Rules: none. Gap: no. | [approval] | documented |
| `approval_policy` | `on-request with danger-full-access` | With no sandbox, a command that no execution rule matches runs without asking unless Codex flags it as dangerous ([decision][full-access-commands]); the flag covers forced deletes ([flag][dangerous-commands]). A matching rule can still ask; the reader does not read rules for this row. Catalog: `on-request`, `with danger-full-access, ordinary commands can run without asking`. Rules: `commands_without_prompts`. Gap: no. | [full-access-commands] | documented in source |
| `approval_policy` | `never with danger-full-access` | With `never`, Codex can skip an MCP or App tool prompt even when the tool requests one. This path requires strict automatic review to be off and uses the server’s effective permission profile ([approval][full-access-tools], [call][full-access-tool-call]). See [skipped prompts in the report](../contracts/claims.md#codex-mcp-server-tool-approval) and [which connections trigger the finding](../contracts/claims.md#codex-chatgpt-apps-which-apps-are-on-and-which-approval-applies). Catalog: `never`, `with danger-full-access, MCP and app tool calls can run without asking`. Rules: `commands_without_prompts`, `automatic_tools`. Gap: no. | [full-access-tools] | documented in source |
| `approval_policy` | `untrusted` | The configuration reference retires this unsupported value; the reader leaves it unhandled. Catalog: none. Rules: none. Gap: yes. | [configuration-reference] | documented: retired |
| `approval_policy` | `on-failure` | The configuration reference deprecates this spelling. Codex parses it as `on-request` ([alias][approval-alias]) and the reader leaves it unhandled. Catalog: none. Rules: none. Gap: yes. | [configuration-reference] | documented: deprecated |
| `approval_policy` | `granular` | A disabled category rejects requests in that category. Turning off sandbox-escalation prompts still permits certain dangerous commands to request approval within existing permissions ([decision][rule-prompts]). The reader leaves this policy unhandled. Catalog: none. Rules: none. Gap: yes. | [approval-granular] | open |
| `approvals_reviewer` | `auto_review` | From Codex `rust-v0.177.4`, the top-level setting picks who answers approval requests ([field][top-level-reviewer], [values][top-level-reviewer-values]). `auto_review` sends them to an AI reviewer. The [Auto-review docs][auto-review-docs] list escalated sandbox commands and MCP or app tool calls that need approval among the requests it answers. [How the reviewer changes ruled-out statements](../contracts/claims.md#what-a-codex-check-rules-out). A managed policy can require or forbid a reviewer; the reader doesn't check it. Catalog: `auto_review`, `an AI reviewer, not you, answers requests to run outside the sandbox or call tools that need approval`. Rules: `codex_ai_approval_reviewer` with on-request. Gap: no. | [top-level-reviewer] | documented in source |
| `approvals_reviewer` | `guardian_subagent` | Codex accepts this older spelling as `auto_review` ([alias][top-level-reviewer-values]); the reader treats it the same way. Catalog: `guardian_subagent`, `an AI reviewer, not you, answers requests to run outside the sandbox or call tools that need approval`. Rules: `codex_ai_approval_reviewer` with on-request. Gap: no. | [top-level-reviewer-values] | documented in source |
| `approvals_reviewer` | `user` | Codex sends approval requests to you ([values][top-level-reviewer-values]). [Ruled-out statements](../contracts/claims.md#what-a-codex-check-rules-out). Catalog: `user`, `Codex asks you`. Rules: none. Gap: no. | [top-level-reviewer-values] | documented in source |
| `approvals_reviewer` | `omitted` | From Codex 0.180.0, the CLI defaults to AI review in eligible workspace-write sessions ([default][top-level-reviewer-default]). Stay Safe uses the configured sandbox mode when the file establishes it. It leaves runtime eligibility unchecked. [Ruled-out statements](../contracts/claims.md#what-a-codex-check-rules-out). Catalog: `not set`, `from Codex 0.180.0, the CLI defaults to AI review in eligible workspace-write sessions`. Rules: `codex_ai_approval_reviewer` with on-request and workspace-write or an unestablished sandbox. Gap: no. | [top-level-reviewer-default] | documented in source |
| `approvals_reviewer` | `with approval_policy never` | With `approval_policy = "never"`, Codex sends no interactive approval requests to the reviewer ([Auto-review docs][auto-review-docs]), so the reader doesn't say who answers them. Catalog: `auto_review`, `with approval_policy never, Codex sends no approval requests`. Rules: none. Gap: no. | [top-level-reviewer] | documented in source |
| `approvals_reviewer` | `invalid` | Any other value fails to deserialize ([values][top-level-reviewer-values]), and Codex stops loading the configuration ([load][config-deserialize]). [Report for invalid reviewer values](../contracts/claims.md#who-answers-codex-approval-requests). Catalog: none. Rules: none. Gap: yes. | [top-level-reviewer-values] | documented in source |
| `sandbox_mode` | `read-only` | The legacy sandbox blocks writes and [allows reads across the filesystem][legacy-read-only-filesystem]. Catalog: `read-only`. Rules: `legacy_sandbox_credential_reads`. Gap: no. | [legacy-profile] | documented in source |
| `sandbox_mode` | `workspace-write` | The legacy sandbox permits workspace writes and [allows reads across the filesystem][legacy-workspace-filesystem]. Catalog: `workspace-write`. Rules: `legacy_sandbox_credential_reads`, `workspace_write_without_prompts`. Gap: no. | [legacy-profile] | documented in source |
| `sandbox_mode` | `danger-full-access` | The configured legacy policy [removes sandbox restrictions][unrestricted-policy]. `workspace-write` [protects the project’s top-level `.codex` directory by default][project-metadata-protection], even before it exists. `danger-full-access` removes that sandbox protection. Catalog: `danger-full-access`. Rules: `unrestricted_filesystem`. Gap: no. | [full-access-selection] | documented in source |
| `profile` | `top-level string` | Codex 0.172.0 rejects the old selector in the effective configuration. Its project loader [lists both legacy keys][project-profile-keys] and [removes them][project-profile-filter]. Stay-safe explains how to move the profile settings to a separate file. A selector alongside profile definitions produces one profile message. Codex 0.100.0 [selected an inline profile][historical-inline-selector] and could [use its sandbox setting ahead of the top-level setting][historical-inline-sandbox]. Catalog: none. Rules: none. Gap: yes. | [old-config-selector] | documented in source |
| `profiles.*` | `named tables without a selector` | In Codex 0.172.0 a matching `--profile` name conflicts with a table in the base user config. An [unrelated table can coexist with the selected file][unrelated-config-profile]. Stay-safe reports the condition without reading the startup flag or applying profile values. Catalog: none. Rules: none. Gap: yes. | [config-profile-loader] | documented in source |
| `default_permissions` | `:danger-full-access` | At a config file's top level, this built-in profile [maps to a disabled sandbox][builtin-full-access] ([built-in names][builtin-profile-names]), the same result as `sandbox_mode = "danger-full-access"`. The command and MCP tool approval paths and the cached web search fallback read the resulting profile, not the key that chose it ([commands][full-access-commands], [tools][full-access-tools], [web search][web-search-turn]), so the full-access rows above apply to it too. With this profile, those rows' catalog text says `with :danger-full-access, …` in place of `with danger-full-access, …`. Codex reserves names starting with `:` for built-in profiles ([reserved][reserved-profile-names]), so a `[permissions]` table can't redefine it. Codex reads `default_permissions` only at the top level; `[tui]` and `[profiles.*]` don't carry it. With a recognized `sandbox_mode` in the same file, [Codex selects the profile][sandbox-profile] and the sandbox warning identifies the ignored mode ([observed in 0.179.0](https://github.com/chalkbadger/stay-safe/issues/788#issuecomment-7831479456)). Incidents: I1, I3, I32. Catalog: `:danger-full-access`. Rules: `unrestricted_filesystem`. Gap: no. | [builtin-full-access] | documented in source |
| `default_permissions` | `selected with sandbox_mode` | With an unhandled profile or unsupported mode, the reader leaves the selection unresolved and suppresses legacy sandbox risk facts. Catalog: `danger-full-access`, `permission-profile selection is uninspected`. Rules: none. Gap: yes. | [schema] | open |
| `default_permissions` | `:workspace` | The built-ins start with root reads in [`:workspace`][builtin-workspace-filesystem] and [`:read-only`][builtin-profile-filesystem]. With a single selector, the reader follows [same-file inheritance][permissions-extends] and reports readable SSH and AWS directories within its [checked scope](../contracts/claims.md#credential-files-readable-in-codex-permission-profiles). [`:workspace` grants workspace writes][builtin-workspace-filesystem], [including when inherited][builtin-workspace-parent]. Codex accepts [`:project_roots` as an alias for `:workspace_roots`][workspace-roots-alias]. `:workspace` [holds `":workspace_roots"` with `"." = "write"`][builtin-workspace-roots] ([conversion][builtin-workspace-parent-table]), and Codex [merges a child profile into its parent][profile-merge] key by key. A child `:workspace_roots` table that leaves `"."` alone keeps workspace writes, and a scalar or a `"."` entry replaces them. Under `:project_roots`, only a table of denies keeps them. An exact `"deny"` for one file under `:workspace_roots` [wins over the wider write][deepest-entry] ([precedence][filesystem-deny]). See the [workspace-write finding conditions](../contracts/claims.md#codex-workspace-write-commands-that-can-delete-or-change-files). Catalog: `:workspace`. Rules: `profile_credential_reads`, `workspace_write_without_prompts`. Gap: yes. | [builtin-workspace-filesystem] | documented in source |
| `permissions` | `selected profile allows the Docker socket` | The [macOS sandbox consumes the socket list from the managed network proxy][seatbelt-managed-unix-sockets]. The all-sockets option also allows Unix sockets [under the Linux proxy policy][linux-proxy-unix-sockets]. The finding describes a configured grant. Catalog: `network.unix_sockets`. Rules: `sandbox_docker_socket`. Gap: yes. | [seatbelt-managed-unix-sockets] | documented in source |
| `permissions` | `selected profile enables network` | In the selected profile, [`network.enabled = true` enables sandbox network access][profile-network-enabled] for commands. Domain rules apply only with `features.network_proxy = true` ([Codex permissions docs](https://developers.openai.com/codex/permissions), read 2026-12-31). With the proxy on, the reader leaves domains under Not checked and reports no network finding. Catalog: `named permission profile selected`. Rules: `network_access`. Gap: yes. | [profile-network-enabled] | documented in source |
| `tui.default_permissions` | `directly in the TUI table` | The [TUI fields][tui-fields] exclude `default_permissions`, `sandbox_mode` and `approval_policy`. The [0.179.0 observation](https://github.com/chalkbadger/stay-safe/issues/787#issuecomment-7832770407) also covers all three keys. [Report check for misplaced permission settings](../contracts/claims.md#codex-permission-settings-in-the-tui-table). Catalog: `Codex ignores this setting in [tui]. It belongs at the top level, before the first table.`. Rules: none. Gap: no. | [tui-fields] | documented in source |
| `permissions` | `definitions without selection` | Unselected profile definitions remain unhandled without erasing the explicit legacy sandbox setting. Catalog: `danger-full-access`. Rules: `unrestricted_filesystem`. Gap: yes. | [schema] | open |
| `permissions` | `deny entry with elevated Windows sandbox` | Codex's sandbox enforces a profile's `deny` filesystem entries; `none` is an older spelling of `deny` ([mode][filesystem-deny]). Codex uses `[windows] sandbox` when it is set and otherwise falls back to `[features] elevated_windows_sandbox = true` ([resolution][windows-sandbox-legacy]). Users report that with the elevated sandbox, reads outside the folders a profile allows still succeed: [openai/codex#61669](https://github.com/openai/codex/issues/61669) (reported, not verified) · [our reply](https://github.com/openai/codex/issues/61669#issuecomment-7776971549). Any profile in the file counts, since the Codex app can pick a profile that `default_permissions` doesn't name. `[windows] sandbox = "unelevated"` gets no item, even beside the older setting, and so does a file with neither setting. The [Codex permissions guide](https://developers.openai.com/codex/permissions) covers Codex. A [macOS ChatGPT Work mode report](https://github.com/openai/codex/issues/70919) describes ignored read denies (reported, unverified). See [selected profile scope](../contracts/claims.md#codex-read-denies-and-work-mode). The Windows item applies independently of the two selected-profile findings. When the item appears, `windows` counts under Not checked. Catalog: none. Rules: none. Gap: yes. | [schema] | open |
| `sandbox_workspace_write.network_access` | `true` | This workspace-write option controls outbound network access. Catalog: `true`, `workspace-write option`. Rules: `network_access`. Gap: no. | [sandbox] | documented |
| `sandbox_workspace_write.network_access` | `false` | This workspace-write option restricts outbound network access for commands. Codex starts stdio MCP servers [outside the command sandbox](https://openai.com/index/inside-the-codex-sandbox/). Codex connects to HTTP MCP servers itself. See [the setup checks](../contracts/claims.md#codex-network-access-for-commands). Catalog: `false`, `workspace-write option`. Rules: none. Gap: no. | [sandbox] | documented |
| `sandbox_workspace_write.exclude_slash_tmp` | `boolean` | [Report check for workspace-write exclusions](../contracts/claims.md#codex-sandbox-exclusions-that-stop-codex-loading-the-file). Catalog: none. Rules: none. Gap: no. | [schema] | documented |
| `sandbox_workspace_write.exclude_slash_tmp` | `non-boolean` | Codex refuses to load the file in any sandbox mode. [Report check for invalid exclusions](../contracts/claims.md#codex-sandbox-exclusions-that-stop-codex-loading-the-file). Catalog: none. Rules: none. Gap: yes. | [schema] | documented |
| `sandbox_workspace_write.exclude_tmpdir_env_var` | `boolean` | [Report check for workspace-write exclusions](../contracts/claims.md#codex-sandbox-exclusions-that-stop-codex-loading-the-file). Catalog: none. Rules: none. Gap: no. | [schema] | documented |
| `sandbox_workspace_write.exclude_tmpdir_env_var` | `non-boolean` | Codex refuses to load the file in any sandbox mode. [Report check for invalid exclusions](../contracts/claims.md#codex-sandbox-exclusions-that-stop-codex-loading-the-file). Catalog: none. Rules: none. Gap: yes. | [schema] | documented |
| `sandbox_workspace_write.*` | `under read-only with valid values` | Other workspace-write options, such as `network_access`, are inactive in read-only mode. The non-boolean exclusion rows also apply in read-only mode. Catalog: `true`, `inactive or selection unknown`. Rules: none. Gap: no. | [schema] | documented |
| `sandbox_workspace_write.writable_roots` | `paths under workspace-write` | Codex adds the listed folders to its workspace roots. See [parent folder coverage](../contracts/claims.md#extra-write-roots-above-my-codex-workspace). Without a selected workspace the reader withholds the paths and leaves their effect unchecked. Catalog: none. Rules: none. Gap: yes. | [writable-roots] | documented in source |
| `sandbox_workspace_write.writable_roots` | `direct grant to project .codex` | Legacy workspace-write [passes the roots to its permission profile][legacy-profile]. Codex reads [typed root paths][roots-type] in their [configuration layer][roots-layer], [expands `~` and `~/` against the user's home][roots-home], and [folds `..` lexically][roots-parents]. The writable workspace alone protects its top-level `.codex`; a direct write grant to that directory permits writes to its project configuration. Codex [distinguishes this project layer from user Codex home and checks project trust][project-layer]. Its [project filter][project-profile-filter] removes the legacy profile selector before applying that layer, so the selected project file still supplies its direct grant. An [explicitly selected built-in :workspace ignores the legacy list][explicit-workspace]. Catalog: `selected workspace's .codex directory explicitly listed`. Rules: `writable_project_settings`. Gap: yes. | [project-settings-write] | documented in source |
| `mcp_servers.codex_apps` | `enabled stdio command` | Codex [registers or removes][apps-connection] its own ChatGPT Apps connection above the file's transport ([precedence][apps-server-precedence]). An explicit `enabled = false` [disables the name][apps-server-veto] across [registration updates][apps-server-veto-copy]. App calls take approval from [app policy][apps-server-approval]. Session tool filters come from the [winning registration][apps-server-winner]. The configured command's use by [callers outside sessions][apps-server-status] remains unchecked. Catalog: `configured enabled`, `configured stdio command withheld`, `Codex reserves this name for ChatGPT Apps and ignores this transport in sessions`, `app tool approval comes from [apps]`. Rules: none. Gap: yes. | [apps-connection] | documented in source |
| `mcp_servers.*.enabled` | `false` | A disabled server supplies no enabled program or tool condition. Catalog: `disabled`, `stdio; command withheld`, `tool approval: auto (default)`. Rules: none. Gap: no. | [mcp] | documented |
| `mcp_servers.*.command` | `nonempty command, no url` | An enabled stdio server starts a configured command. See [MCP package findings](#mcp-package-findings) for the details the report can show. Catalog: `configured enabled`, `stdio; command withheld`, `tool approval: auto (default)`. Rules: `configured_program`, `self_described_tools`. Gap: no. | [mcp-stdio-launch] | documented in source |
| `mcp_servers.*.environment_id` | `non-local string on an enabled stdio server` | Codex [defaults an omitted ID to local][mcp-default-environment]. For a different ID, it selects the environment’s executor. An [unregistered environment][mcp-unknown-environment] prevents the launch. [Report coverage for named server environments](../contracts/claims.md#codex-mcp-server-environments-and-inline-credentials). The ID is withheld and the command keeps its usual program finding. Catalog: none. Rules: none. Gap: yes. | [mcp-environment-launcher] | documented in source |
| `mcp_servers.*.url` | `string, no command` | Codex uses HTTP for any string `url` without `command` ([field][mcp-url], [transport][mcp-transport]). The endpoint is not evidence of reachability or authentication. A [catalog host](../docs/report.md#mcp-servers) adds `tool ID: remote:<host>`. Catalog: `configured enabled`, `HTTP; endpoint withheld`, `tool approval: auto (default)`. Rules: `self_described_tools`. Gap: no. | [mcp-transport] | documented in source |
| `mcp_servers.*.env` | `nonempty stdio table` | Codex passes literal environment values to the command. Check the values locally for credentials. Catalog: none. Rules: none. Gap: yes. | [mcp-inline-fields] | documented in source |
| `mcp_servers.*.http_headers` | `nonempty HTTP table` | Codex takes literal HTTP header values from the table. Check the values locally for credentials. Catalog: none. Rules: none. Gap: yes. | [mcp-inline-fields] | documented in source |
| `mcp_servers.*.http_headers` | `bearer token with local check` | The selected table contains an Authorization value in [bearer format](https://www.rfc-editor.org/rfc/rfc6750#section-2.1). Catalog: `literal bearer credentials`, `entry 1`. Rules: `inline_bearer_token`. Gap: no. | [mcp-inline-fields] | documented in source |
| `mcp_servers.*.env_vars` | `stdio references` | Codex looks up values for the referenced variables. Catalog: none. Rules: none. Gap: no. | [mcp-inline-fields] | documented in source |
| `mcp_servers.*.env_http_headers` | `HTTP references` | Codex looks up header values by environment variable name. Catalog: none. Rules: none. Gap: no. | [mcp-inline-fields] | documented in source |
| `mcp_servers.*.bearer_token_env_var` | `HTTP reference` | Codex looks up the bearer token by environment variable name. Catalog: none. Rules: none. Gap: no. | [mcp-inline-fields] | documented in source |
| `mcp_servers.*.args` | `on an HTTP server` | Codex rejects the configuration when an HTTP server sets this field. See [load-error evidence](../contracts/claims.md#codex-mcp-server-settings-that-stop-codex-loading-the-file) and [report exit status](../docs/usage.md#exit-status). Catalog: `configured enabled`, `Codex rejects this HTTP configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.env` | `on an HTTP server` | Codex rejects the configuration when an HTTP server sets this field. See [load-error evidence](../contracts/claims.md#codex-mcp-server-settings-that-stop-codex-loading-the-file) and [report exit status](../docs/usage.md#exit-status). Catalog: `configured enabled`, `Codex rejects this HTTP configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.env_vars` | `on an HTTP server` | Codex rejects the configuration when an HTTP server sets this field. See [load-error evidence](../contracts/claims.md#codex-mcp-server-settings-that-stop-codex-loading-the-file) and [report exit status](../docs/usage.md#exit-status). Catalog: `configured enabled`, `Codex rejects this HTTP configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.cwd` | `on an HTTP server` | Codex rejects the configuration when an HTTP server sets this field. See [load-error evidence](../contracts/claims.md#codex-mcp-server-settings-that-stop-codex-loading-the-file) and [report exit status](../docs/usage.md#exit-status). Catalog: `configured enabled`, `Codex rejects this HTTP configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.http_headers` | `on a stdio server` | Codex rejects static HTTP headers on stdio even when the header table is empty. Catalog: `configured enabled`, `Codex rejects this stdio configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.http_headers_helper` | `nonempty command` | An HTTP header helper is a configured program; contents are withheld. Catalog: `configured enabled`, `HTTP; endpoint withheld`, `tool approval: auto (default)`. Rules: `configured_program`, `self_described_tools`. Gap: no. | [mcp] | documented |
| `mcp_servers.*.http_headers_helper` | `on a stdio server` | Codex rejects the configuration when a stdio server sets this field. Catalog: `configured enabled`, `Codex rejects this stdio configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.env_http_headers` | `on a stdio server` | Codex rejects an environment-header table on stdio, including an empty table. Catalog: `configured enabled`, `Codex rejects this stdio configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.bearer_token_env_var` | `on a stdio server` | Codex rejects a bearer-token environment variable on stdio, including an empty string. Catalog: `configured enabled`, `Codex rejects this stdio configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.oauth` | `on a stdio server` | Codex rejects an OAuth settings table on stdio, including an empty table. Catalog: `configured enabled`, `Codex rejects this stdio configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.oauth_resource` | `on a stdio server` | Codex rejects an OAuth resource on stdio, including an empty string. Catalog: `configured enabled`, `Codex rejects this stdio configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.auth` | `on a stdio server` | Codex rejects an explicit authentication mode on stdio, even when it equals the HTTP default. Catalog: `configured enabled`, `Codex rejects this stdio configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.bearer_token` | `on a stdio server` | Codex rejects a literal bearer token on both transports. Catalog: `configured enabled`, `Codex rejects this stdio configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.bearer_token` | `on an HTTP server` | Codex rejects a literal bearer token on both transports. Catalog: `configured enabled`, `Codex rejects this HTTP configuration`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [mcp-transport] | documented in source |
| `mcp_servers.*.enabled_tools` | `named allowlist` | Only listed names are allowed by this file, before the denylist; an empty list allows none ([allowlist][mcp-allowlist]); the list does not establish live availability. Catalog: `configured names: read, files/write`. Rules: none. Gap: no. | [mcp] | documented |
| `mcp_servers.*.disabled_tools` | `named denylist` | Listed names are removed after applying the allowlist. Catalog: `configured names: delete`. Rules: none. Gap: no. | [mcp] | documented |
| `mcp_servers.*.default_tools_approval_mode` | `approve` | Preapproval mode. Catalog: `configured enabled`, `HTTP; endpoint withheld`, `tool approval: approve`. Rules: `automatic_tools`. Gap: no. | [tool-approval] | documented in source |
| `mcp_servers.*.default_tools_approval_mode` | `auto` | Uses server-declared hints in the [order for the checked version](#tool-approval-by-version). Catalog: `configured enabled`, `HTTP; endpoint withheld`, `tool approval: auto`. Rules: `self_described_tools`. Gap: no. | [tool-approval] | documented in source |
| `mcp_servers.*.default_tools_approval_mode` | `prompt` | Requests approval. Catalog: `configured enabled`, `HTTP; endpoint withheld`, `tool approval: prompt`. Rules: none. Gap: no. | [tool-approval] | documented in source |
| `mcp_servers.*.default_tools_approval_mode` | `writes` | Uses the server’s read-only hint for tool approval. Catalog: `configured enabled`, `HTTP; endpoint withheld`, `tool approval: writes`. Rules: `self_described_tools`. Gap: no. | [tool-approval] | documented in source |
| `mcp_servers.*.tools.*.approval_mode` | `approve` | A named tool override replaces the server default when the tool is permitted by its filters. Catalog: `configured enabled`, `tool approval: approve`. Rules: `automatic_tools`. Gap: no. | [mcp] | documented |
| `mcp_servers.*.tools.*.enabled` | `false` | This app-style field is unsupported for MCP tools and does not disable the configured tool. Catalog: `configured enabled`, `tool approval: approve`. Rules: `automatic_tools`. Gap: yes. | [schema] | open |
| `apps._default.default_tools_approval_mode` | `approve` | An app the file does not name takes this mode ([approval][app-unnamed-approval]) while `apps._default.enabled` is not `false` ([enabled][app-enabled]), so the template carries the risk once. Catalog: `configured enabled`, `applies to apps not named in this file`, `tool approval: approve`. Rules: `automatic_tools`. Gap: no. | [app-unnamed-approval] | documented in source |
| `apps._default.destructive_enabled` | `true` | An app the file does not name takes this value when its tools have no `enabled` of their own ([order][app-tool-policy]), so the template carries the risk once. Without the field Codex also uses `true` ([default][app-default-destructive]); that gives no finding. Catalog: `configured enabled`, `applies to apps not named in this file`, `destructive tools enabled by apps._default.destructive_enabled`, `tool approval: auto (default)`. Rules: `destructive_tools`. Gap: no. | [app-tool-policy] | documented in source |
| `apps._default.enabled` | `false, named app without enabled` | Disables no named app: a named app's enablement comes from its own `enabled`, which defaults to `true` ([field][app-enabled-field]), so an app without it stays enabled, as a [recorded Codex 0.167.0 run][app-enabled-run] shows. Catalog: `configured enabled`, `destructive tools enabled by Codex default`, `tool approval: approve`. Rules: `automatic_tools`, `destructive_tools`. Gap: no. | [app-enabled] | documented in source |
| `apps.*.enabled` | `false` | An explicitly disabled app supplies no enabled tool conditions. Catalog: `disabled`, `tool approval: approve`. Rules: none. Gap: no. | [apps] | documented |
| `apps.*.default_tools_enabled` | `false` | Codex follows [the order above](#codex-configuration-meanings). This value disables the app's tools without their own `enabled`, whatever `destructive_enabled` says. Catalog: `configured enabled`, `default tools disabled or unknown`, `tool approval: approve`. Rules: none. Gap: no. | [app-tool-policy] | documented in source |
| `apps.*.default_tools_enabled` | `true` | Codex follows [the order above](#codex-configuration-meanings). This value enables the app's tools without their own `enabled`, destructive or not, whatever `destructive_enabled` says. Catalog: `configured enabled`, `destructive tools enabled by default_tools_enabled`, `tool approval: auto (default)`. Rules: `destructive_tools`, `self_described_tools`. Gap: no. | [app-tool-policy] | documented in source |
| `apps._default.default_tools_enabled` | `false` | The global default schema has no such field; the reader reports it without inventing inheritance. Catalog: `configured enabled`, `destructive tools enabled by Codex default`, `tool approval: approve`. Rules: `automatic_tools`, `destructive_tools`. Gap: yes. | [schema] | open |
| `apps.*.default_tools_approval_mode` | `approve inherited from _default` | An app inherits its default tool approval mode unless it overrides it. Catalog: `configured enabled`, `destructive tools enabled by Codex default`, `tool approval: approve`. Rules: `automatic_tools`, `destructive_tools`. Gap: no. | [apps] | documented |
| `apps.*.enabled_tools` | `on an app` | Codex's app settings have no tool allowlist; the list is a gap and the app keeps its findings. Catalog: `configured enabled`, `destructive tools enabled by Codex default`, `tool approval: approve`. Rules: `automatic_tools`, `destructive_tools`. Gap: yes. | [app-config] | open |
| `apps.*.disabled_tools` | `on an app` | Codex's app settings have no tool denylist; the list is a gap and a listed tool keeps its findings. Catalog: `configured enabled`, `tool approval: approve`. Rules: `automatic_tools`. Gap: yes. | [app-config] | open |
| `apps.*.tools.*.approval_mode` | `approve` | A named app tool override replaces its app default. Catalog: `configured enabled`, `tool approval: approve`. Rules: `automatic_tools`. Gap: no. | [apps] | documented |
| `apps.*.tools.*.enabled` | `false` | A disabled app tool supplies no preapproved-tool condition. Catalog: `disabled or enablement unknown`, `tool approval: approve`. Rules: none. Gap: no. | [apps] | documented |
| `apps.*.tools.*.enabled` | `true overrides default_tools_enabled` | A tool's own `enabled` comes first in [Codex's order](#codex-configuration-meanings), so this value enables the tool even if it is destructive. Catalog: `configured enabled`, `enabled even if destructive`, `tool approval: approve`. Rules: `automatic_tools`, `destructive_tools`. Gap: no. | [app-tool-policy] | documented in source |
| `apps.*.destructive_enabled` | `omitted` | Codex follows [the order above](#codex-configuration-meanings). An `_default` table without this field also gives `true` ([default][app-default-destructive]). Catalog: `configured enabled`, `destructive tools enabled by Codex default`, `tool approval: auto (default)`. Rules: `destructive_tools`, `self_described_tools`. Gap: no. | [app-tool-policy] | documented in source |
| `apps.*.destructive_enabled` | `true inherited from _default` | Codex follows [the order above](#codex-configuration-meanings). Catalog: `configured enabled`, `destructive tools enabled by apps._default.destructive_enabled`, `tool approval: auto (default)`. Rules: `destructive_tools`, `self_described_tools`. Gap: no. | [app-tool-policy] | documented in source |
| `apps.*.destructive_enabled` | `false inherited from _default` | Codex follows [the order above](#codex-configuration-meanings). Catalog: `configured enabled`, `destructive tools disabled by apps._default.destructive_enabled`, `tool approval: auto (default)`. Rules: `self_described_tools`. Gap: no. | [app-tool-policy] | documented in source |
| `apps.*` | `non-boolean open_world_enabled or destructive_enabled on a named App or _default` | A malformed `open_world_enabled` or `destructive_enabled` on a named App or its [default template][app-default-destructive] prevents Codex from loading the file. [Load errors and independent Apps](../contracts/claims.md#other-codex-apps-when-one-app-setting-is-invalid). Catalog: `Codex cannot load this configuration file`, `tool approval: auto (default)`. Rules: none. Gap: yes. | [app-config] | documented in source |
| `apps.*.links` | `per-account policy` | [Coverage for account-specific App policy](../contracts/claims.md#codex-app-settings-left-for-me-to-check). Catalog: `configured enabled`, `destructive tools enabled by Codex default`, `tool approval: auto (default)`. Rules: `destructive_tools`, `self_described_tools`. Gap: yes. | [apps] | open |
| `apps.*.links` | `empty table` | An enabled app with zero account entries has no per-account policy to review. Catalog: `configured enabled`, `destructive tools enabled by Codex default`, `tool approval: auto (default)`. Rules: `destructive_tools`, `self_described_tools`. Gap: no. | [app-links] | documented in source |
| `apps.*.approvals_reviewer` | `per-app reviewer` | In [0.171.0][app-reviewer-0-171], Codex checked the linked account, the app and then `apps._default` for an Apps approval prompt. In 0.172.0 it checks the matching tool’s reviewer first, using the [raw tool name before its title][app-tool-match], then follows the same order. Model and managed requirements can constrain the choice. `user` routes to the user and `auto_review` (alias `guardian_subagent`) routes to automatic review ([values][reviewer-values], [routing][reviewer-routing]). [App reviewer coverage](../contracts/claims.md#codex-app-settings-left-for-me-to-check). Linked-account reviewer settings remain unchecked. Catalog: `configured enabled`, `destructive tools enabled by Codex default`, `tool approval: auto (default)`. Rules: `destructive_tools`, `self_described_tools`. Gap: yes. | [app-reviewer] | documented in source |
| `apps.*.tools.*.approvals_reviewer` | `auto_review or guardian_subagent` | Codex 0.172.0 added the [tool reviewer setting][app-tool-reviewer-field]. In [0.171.0][app-reviewer-0-171], reviewer selection started with the linked account. Either value requests AI review when the tool needs approval. A policy can require AI review for the selected model. Otherwise, Codex accepts the configured reviewer only if it is [allowed by policy][allowed-reviewers]. [App tool reviewer coverage](../contracts/claims.md#codex-app-settings-left-for-me-to-check). Catalog: `configured enabled`, `tool approval: auto`. Rules: none. Gap: yes. | [app-reviewer] | documented in source |
| `apps.*.tools.*.approvals_reviewer` | `user` | From 0.172.0, this requests human review for the tool. The reader recognizes the setting and adds no reviewer gap. A model-specific policy can still require AI review. Catalog: `configured enabled`, `tool approval: auto`. Rules: none. Gap: no. | [app-reviewer] | documented in source |
| `openai_base_url` | `nonempty string with OpenAI` | Sets the built-in OpenAI address. The [gateway check](../contracts/claims.md#model-gateways) uses the top-level selector in this file, defaulting to OpenAI. Catalog: `configured; endpoint withheld`. Rules: `model_gateway`. Gap: no. | [openai-address] | documented in source |
| `model_provider` | `string` | Selects a provider by name in the same file for this check. The report reads no profile or launch override for this selection. Catalog: none. Rules: none. Gap: no. | [schema] | documented |
| `model_providers.*` | `definition` | The provider name is catalogued. Endpoints and credentials are withheld. See the rows below for a selected endpoint and credential commands. Catalog: `configured; endpoint and credentials withheld`. Rules: none. Gap: no. | [schema] | documented |
| `model_providers.*` | `selected with base_url` | The top-level `model_provider` names this table in the same file, and the table sets a string `base_url` that Codex uses for routing. Codex keeps its built-in routes for `openai`, `ollama` and `lmstudio`. The report withholds the address. Catalog: `configured; endpoint and credentials withheld`. Rules: `model_gateway`. Gap: no. | [provider-merge] | documented in source |
| `model_providers.*.auth` | `command-backed authentication` | Command-backed provider authentication is outside reader coverage. This row covers the provider’s `auth` command. Catalog: `configured; endpoint and credentials withheld`. Rules: none. Gap: yes. | [schema] | open |
| `model_providers.*.aws` | `credential commands` | [Coverage for AWS credential commands](../contracts/claims.md#codex-credential-commands-left-unchecked). This also applies when the file selects a different provider. Catalog: `configured; endpoint and credentials withheld`. Rules: none. Gap: yes. | [provider-auth] | documented in source |
| `model_providers.*.aws` | `outside Bedrock` | When a provider other than `amazon-bedrock` or `amazon-bedrock-runtime` sets `aws`, Codex rejects the table. [Load-error evidence](../contracts/claims.md#codex-model-provider-settings-that-stop-codex-loading-the-file). Catalog: `configured; endpoint and credentials withheld`. Rules: none. Gap: yes. | [provider-validation] | documented in source |
| `model_providers.*` | `non-boolean requires_openai_auth or supports_websockets` | Codex requires booleans for both fields. [Load-error evidence](../contracts/claims.md#codex-model-provider-settings-that-stop-codex-loading-the-file). Catalog: `configured; endpoint and credentials withheld`. Rules: none. Gap: yes. | [provider-booleans] | documented in source |
| `model_providers.*` | `unsupported Bedrock field` | For `amazon-bedrock` and `amazon-bedrock-runtime`, the [override check][bedrock-override] rejects `env_key`, `experimental_bearer_token`, `requires_openai_auth = true` and `supports_websockets = true` even without an `aws` table. [Load-error evidence](../contracts/claims.md#codex-model-provider-settings-that-stop-codex-loading-the-file). Catalog: `configured; endpoint and credentials withheld`. Rules: none. Gap: yes. | [provider-validation] | documented in source |
| `model_providers.*` | `conflicting credentials` | Bedrock rejects [`aws` with `auth` and `aws.credential_export` with `aws.profile`][aws-conflicts]. Other providers reject [`auth` with `env_key`, `experimental_bearer_token` or `requires_openai_auth = true`][auth-conflicts]. [Load-error evidence and credential gaps](../contracts/claims.md#codex-model-provider-settings-that-stop-codex-loading-the-file). Catalog: `configured; endpoint and credentials withheld`. Rules: none. Gap: yes. | [provider-validation] | documented in source |
| `model_providers.*.usage_url` | `selected custom provider` | Codex 0.180.0 [checks account usage][account-usage] separately from model requests. Stay-safe flags the key even when malformed if the same file selects this provider outside the [built-in set][builtin-providers] and its [name does not select built-in authentication][builtin-auth]. [Codex rejects usage URLs with built-in authentication][usage-validation]. [Usage evidence](../contracts/claims.md#codex-usage-requests). Catalog: `configured; endpoint and credentials withheld`. Rules: none. Gap: yes. | [usage-endpoint] | documented in source |
| `model_providers.*.gateway_oauth.openai_delivery` | `present` | For OAuth and credential export, Codex 0.180.0 [moves the OpenAI credential to a separate header][gateway-composition]. [Forwarding requires][gateway-check] `requires_openai_auth = true` and gateway delivery as Bearer in Authorization (the default, both ASCII case-insensitive). [Same-file inspection limits](../contracts/claims.md#codex-gateway-credential-forwarding). Catalog: `configured; endpoint and credentials withheld`. Rules: none. Gap: yes. | [gateway-forwarding] | documented in source |
| `model_providers.*.gateway_oauth.credential_export` | `present` | Added in Codex 0.169.0 and checked at 0.172.0. Stay-safe lists the setting under "Not checked" whenever it is present, even with a malformed value. It does not work out whether this provider is selected. Catalog: `configured; endpoint and credentials withheld`. Rules: none. Gap: yes. | [gateway-export] | documented in source |
| `otel.headers_helper` | `present` | Added in Codex 0.170.0 and checked at 0.172.0. Stay-safe lists the helper under "Not checked" whenever it is present, even with a malformed value. It does not check [whether the exporter is active][otel-helper-start] or read the rest of `[otel]`. Catalog: none. Rules: none. Gap: yes. | [otel-helper] | documented in source |
| `notify` | `command list with nonempty program` | On turn completion the configured notification program can receive [the turn’s input messages and last assistant message][notify-payload]. Removing this setting stops its handoff. [Built-in terminal notifications are separate][notify-terminal]. The program and arguments are withheld. Catalog: `notification command configured; command withheld`. Rules: `configured_program`. Gap: no. | [notify-program] | documented in source |
| `hooks.*` | `command handler with nonempty command` | Codex runs a `type = "command"` handler whose command is not empty, in each matcher group of each [event][hook-events] whose matcher is a valid pattern ([groups][hook-groups]), whatever events the [matcher][hook-matcher] selects and whatever its [options][hook-handlers] such as `timeout`; the reader does not check matcher patterns, and trust and enablement in `hooks.state` are uninspected for hooks from a user or project file. When the file is the project's own `.codex/config.toml`, selected with `--config` and identified with `--workspace`, see [Codex project hooks after a checkout](#codex-project-hooks-after-a-checkout). For the same hooks in a `hooks.json`, see [Codex hooks in a selected `hooks.json`](#codex-hooks-in-a-selected-hooksjson). Catalog: `contents withheld`. Rules: `configured_program`. Gap: yes. | [hooks] | documented in source |
| `hooks.*` | `command handler with empty command and nonempty Windows command` | On Windows, Codex runs the handler's `commandWindows` (alias `command_windows`) in place of `command` when it is set ([field][hook-command-windows], [choice][hook-windows-choice]); on other platforms it skips the empty `command`. [Report coverage for Windows-only hook commands](../contracts/claims.md#codex-hooks-what-they-start-and-what-happens-when-they-fail). Catalog: `contents withheld`. Rules: `configured_program`. Gap: yes. | [hooks] | documented in source |
| `hooks.*` | `no command handler with nonempty command` | Codex skips `prompt` and `agent` handlers ([source][hook-skipped]) and empty commands ([source][hook-empty]); an `mcp_tool` handler calls a tool on an MCP server ([source][hook-mcp-tool]). Catalog: `contents withheld`. Rules: none. Gap: yes. | [hooks] | documented in source |
| `hooks.state` | `trusts, distrusts or disables a hook` | Codex runs a hook from the user's `config.toml` only when this state enables and trusts it ([gate][hook-trust], [trust check][hook-trust-check], [state source][hook-state]); the reader does not inspect it, so a command handler keeps its risk. Catalog: `contents withheld`. Rules: `configured_program`. Gap: yes. | [hooks] | documented in source |
| `hooks.PreToolUse` | `command or MCP tool handler with onFailure unset or continue` | A synchronous `PreToolUse` command or MCP tool handler fails open: when it fails, Codex runs the tool call anyway ([default][hook-on-failure], [policy][hook-failure-policy]). See [Codex hooks that fail](#codex-hooks-that-fail). Reports of hooks that failed or were skipped while the session carried on: [openai/codex#68177](https://github.com/openai/codex/issues/68177), [#68352](https://github.com/openai/codex/issues/68352), [#68301](https://github.com/openai/codex/issues/68301) (reported, not verified). Catalog: `contents withheld`, `on failure: the tool call runs`. Rules: `configured_program`. Gap: yes. | [hook-failure-policy] | documented in source |
| `hooks.PreToolUse` | `command or MCP tool handler with onFailure block` | From Codex 0.173.0 ([openai/codex#62831](https://github.com/openai/codex/pull/62831)), a failed check stops the tool call ([policy][hook-failure-policy], [stop][hook-pre-tool-stop]). See [Codex hooks that fail](#codex-hooks-that-fail). Catalog: `contents withheld`, `on failure: the tool call stops`. Rules: `configured_program`. Gap: yes. | [hook-failure-policy] | documented in source |
| `hooks.PreToolUse` | `handlers with and without onFailure block` | Each handler follows its own `onFailure` ([field][hook-on-failure-command], [MCP field][hook-on-failure-mcp]), so the handlers without `block` let the call run when they fail. See [Codex hooks that fail](#codex-hooks-that-fail). Catalog: `contents withheld`, `on failure: the tool call runs for some hooks`. Rules: `configured_program`. Gap: yes. | [hook-failure-policy] | documented in source |
| `hooks.PreToolUse` | `onFailure other than continue or block` | Codex accepts only `continue` and `block` ([values][hook-on-failure]). Whether Codex rejects the hook or the file for another value is not checked. The report gives no failure text for this event. [Inspection gap for an unrecognized value](../contracts/claims.md#codex-hooks-what-they-start-and-what-happens-when-they-fail). See [Codex hooks that fail](#codex-hooks-that-fail). Catalog: `contents withheld`. Rules: `configured_program`. Gap: yes. | [hook-on-failure] | documented in source |
| `web_search` | `disabled` | The reader records the configured mode without inferring live network availability. Catalog: `disabled`. Rules: none. Gap: no. | [schema] | documented |
| `web_search` | `cached` | [Configured modes in the report](../contracts/claims.md#codex-cached-web-search-with-full-access). See the next row when the same file selects full access. Catalog: `cached`. Rules: none. Gap: no. | [schema] | documented |
| `web_search` | `cached with danger-full-access` | Full access [disables the sandbox][legacy-profile]. With a cached preference Codex tries live search first when the provider supports external web access and the search-mode requirements permit it. Stay-safe checks neither condition. Codex tests [default capabilities][web-search-full-test] and [a restriction on live search][web-search-restriction]. Catalog: `cached`, `Codex can switch this preference to live search with full access`. Rules: none. Gap: yes. | [web-search-turn] | documented in source |
| `web_search` | `indexed` | The reader records the configured mode without inferring live network availability. Catalog: `indexed`. Rules: none. Gap: no. | [schema] | documented |
| `web_search` | `live` | The reader records the configured mode without inferring live network availability. Catalog: `live`. Rules: none. Gap: no. | [schema] | documented |
| `web_search` | `unrecognized string` | An unrecognized mode is withheld and produces a coverage gap. Catalog: none. Rules: none. Gap: yes. | [schema] | open |
| `mcp_servers.*.default_tools_approval_mode` | `omitted` | The documented [auto default](#tool-approval-by-version) applies to an enabled server when no tool override replaces it. Catalog: `configured enabled`, `HTTP; endpoint withheld`, `tool approval: auto (default)`. Rules: `self_described_tools`. Gap: no. | [tool-approval] | documented in source |
| `apps.*.default_tools_approval_mode` | `omitted without _default mode` | The documented [auto default](#tool-approval-by-version) applies to a named enabled app when no managed, tool, linked-account or app mode replaces it. Catalog: `configured enabled`, `destructive tools enabled by Codex default`, `tool approval: auto (default)`. Rules: `destructive_tools`, `self_described_tools`. Gap: no. | [tool-approval] | documented in source |
| `apps.*.default_tools_approval_mode` | `writes inherited from _default` | The named app inherits the writes policy from its default; the hint-dependent meaning is defined in the mode rows above. Catalog: `configured enabled`, `destructive tools enabled by Codex default`, `tool approval: writes`. Rules: `destructive_tools`, `self_described_tools`. Gap: no. | [apps] | documented |
| `shell_environment_policy` | `omitted` | Catalog: `inherit: all (default)`, `ignore_default_excludes: true (default)`. Rules: `environment_inheritance`. Gap: no. | [shell-environment-input] | documented in source |
| `shell_environment_policy.inherit` | `all` | Codex still withholds its own non-inheritable launch variables ([list][shell-launch], [use][shell-launch-use]). Catalog: `inherit: all (explicit)`, `ignore_default_excludes: true (default)`. Rules: `environment_inheritance`. Gap: no. | [shell-environment] | documented in source |
| `shell_environment_policy.inherit` | `core` | Core variables on Unix include `HOME` and `PATH` ([core][shell-core]), and Codex adds `set` entries after `inherit` ([set][shell-set]). Catalog: `inherit: core (explicit)`, `ignore_default_excludes: true (default)`. Rules: none. Gap: no. | [shell-environment] | documented in source |
| `shell_environment_policy.inherit` | `none` | Catalog: `inherit: none (explicit)`, `ignore_default_excludes: true (default)`. Rules: none. Gap: no. | [shell-environment] | documented in source |
| `shell_environment_policy.ignore_default_excludes` | `true` | Catalog: `inherit: all (default)`, `ignore_default_excludes: true (explicit)`. Rules: `environment_inheritance`. Gap: no. | [shell-environment] | documented in source |
| `shell_environment_policy.ignore_default_excludes` | `false` | Catalog: `inherit: all (default)`, `ignore_default_excludes: false (explicit)`. Rules: `environment_inheritance`. Gap: no. | [shell-environment] | documented in source |
| `shell_environment_policy` | `additional fields` | The catalog records the starting policy. Additional fields can change which variables reach commands. With both supported fields omitted, the defaults apply. Catalog: `inherit: all (default)`, `ignore_default_excludes: true (default)`, `final environment not checked`. Rules: `environment_inheritance`. Gap: yes. | [shell-environment] | open |
| `features.apps` | `omitted` | Codex's apps feature is on by default ([default][apps-feature]). A non-isolated session can add the implicit `codex_apps` connection. Host-owned Apps also requires a suitable ChatGPT sign-in ([connection][apps-connection], [sign-in][apps-sign-in]). The reader checks neither session isolation nor sign-in. An app the file does not name takes `apps._default`, then Codex's defaults ([enabled][app-enabled], [order][app-tool-policy]), so this entry says whether such apps are off and where their `destructive_enabled` comes from; Codex's own default gives no finding. A missing value takes Codex's default; an invalid `apps`, `apps._default` or `enabled` makes the entry say `settings unknown`, as does an invalid `open_world_enabled` on an enabled template. An invalid `destructive_enabled` says `destructive tools unknown`. Catalog: `ChatGPT Apps`, `exists only if Codex is signed in with ChatGPT, which is not checked`, `features.apps = false turns it off`, `apps not named in this file: destructive tools enabled by Codex default`. Rules: none. Gap: no. | [apps-feature] | documented in source |
| `features.apps` | `false` | Reported apps and tools show as off and produce no findings, unless the legacy `connectors` flag can turn Apps back on ([alias][apps-alias], [application order][apps-feature-order]). Catalog: `disabled by features.apps = false`, `tool approval: auto (default)`. Rules: none. Gap: no. | [apps-connection] | documented in source |
| `rules/*.rules` | `unbalanced bracket or quote` | Codex parses every rules file in its `rules` folders into one policy. When any file fails to parse, it logs a warning and falls back to an empty policy, or to only the managed requirements' rules, on openai/codex main `4c7187e` ([fallback][rules-parse-fallback]). Rules that forbid a command or ask first, in any rules file, may then not apply: [openai/codex#67761](https://github.com/openai/codex/issues/67761) item 2 ([our reply](https://github.com/openai/codex/issues/67761#issuecomment-7753373255)) reports `codex app-server` running a forbidden `touch` beside a file with an unclosed `prefix_rule(` (0.170.0; reported, not verified). See [unclosed brackets and quotes in the report](../contracts/claims.md#codex-rules-files-with-an-unclosed-bracket-or-quote). Other parse errors are outside this check. Catalog: none. Rules: none. Gap: yes. | [rules-parse-fallback] | documented in source |

## Goal token budget

In [`goals.max_goal_token_budget`](https://github.com/openai/codex/blob/157d33b49848f1155997c27723e67b6671f7bbb8/codex-rs/config/src/config_toml.rs#L845-L850),
Codex specifies a positive integer. Stay-safe reads TOML integers from 1 through 9,223,372,036,854,775,807
for this setting. It gives the maximum token budget for a Goal and the default budget for new Goals. See [what the report can establish](../docs/report.md#full-scope).

## Project MCP declarations

The [project loader][project-layer] distinguishes Codex home and gates project configuration on folder trust.
Stay Safe lists `mcp_servers` declarations in `.codex/config.toml` from the scanned folder through the nearest Git root, or just the scanned folder outside Git.
It does not resolve custom root markers, trust, layer precedence or runtime state.

## MCP package findings

For a stdio server, Codex starts the [configured command with its arguments][mcp-stdio-launch].
Stay Safe uses the same package and pin rules as for [Claude Code package launches](claude-code.md).

Read-only status describes the server's arguments and `env` table from the
scan. Codex [looks up `env_vars` and overlays literal `env` entries][mcp-env-overlay].
Stay Safe leaves a referenced setting's value unknown unless the file supplies
a literal value. See [the report format](../docs/report.md#mcp-servers).

For Kubernetes MCP Server, the report explains when this file covers
`configuration_view`. The finding also covers the catalog images
`quay.io/containers/kubernetes_mcp_server` and `ghcr.io/containers/kubernetes-mcp-server`
([upstream releases][kubernetes-release-images]).
Codex [starts enabled servers][mcp-enabled-servers] and
[applies the allowlist and denylist to tools][mcp-allowlist]. The report names
`enabled = false`, an `enabled_tools` list that leaves the tool out, or a
`disabled_tools` list that includes it. See [the Kubernetes finding](../docs/rules.md#kubernetes_mcp_kubeconfig).

## Tool approval by version

In `auto` mode, a tool can describe itself as both read-only and destructive.
Codex changed how it handles that conflict in 0.169.0. Earlier checked versions
gave priority to the destructive hint and required approval at this step. From
0.169.0 through 0.172.0, the read-only hint takes priority and this step can
allow the call without asking. Strict auto review disables that exemption.
Permission policy and saved approvals also affect whether the user is asked.

| Checked stable releases | Hint used when both are true | Codex source |
| --- | --- | --- |
| 0.167.0–0.168.0 | Destructive (`destructiveHint`) | [0.167.0][tool-approval-0-167], [0.168.0][tool-approval-0-168] |
| 0.169.0–0.172.0 | Read-only (`readOnlyHint`) | [0.169.0][tool-approval-0-169], [0.172.0][tool-approval] |

For MCP and App tools, both `auto` and `writes` use hints supplied by the server.
When a tool omits the read-only hint or sets it to `false`, `auto` requires approval
at this step unless both the destructive and open-world hints are explicitly `false`.
The `writes` check requires approval unless the read-only hint is `true`.

The source review through 2026-11-25 covered this check and the code that uses it
at every stable release in the table ([first release][tool-approval-caller-0-167],
[last release][tool-approval-caller-0-172]). Stay-safe does not detect the
installed Codex version. Actual tool calls were outside this review.

## Ruled-out statements

A Codex report can list [what the system requirements rule out](../contracts/claims.md#what-the-codex-system-requirements-rule-out)
and rules whose conditions did not hold in one file. For statements about one file,
an item under "Not checked" leaves the statement out, because stay-safe can't
tell whether what it skipped changes the settings a rule reads. For example, a
`PermissionRequest` hook can approve a command or MCP tool call without asking
([hook decision][permission-hook-decision], [tool calls][permission-hook-tools]).
This covers the file's own gaps and, when stay-safe finds the file in the Codex
folder, gaps about that folder. A neighboring `hooks.json` also suppresses statements for
`config.toml`, even when the hooks file contains just `{}`. Gaps about
stay-safe itself, such as its revision or one of its own files, and gaps in a
separate rules file don't block statements.

- `commands_without_prompts`: "Codex asks before a command runs outside the sandbox."
  The statement appears for `approval_policy = "on-request"` with `sandbox_mode`
  `read-only` or `workspace-write`. In a restricted sandbox, `on-request` prompts for a
  command that requests a sandbox override and lets other unflagged commands run in the
  sandbox without asking ([fallback][restricted-commands]), so the statement adds that
  ordinary commands can still run inside the sandbox without asking, and that commands
  a saved approval allows still run outside it. With `danger-full-access` the rule
  matches instead.
- `unrestricted_filesystem`: "The sandbox limits what commands can write." The
  statement appears for `sandbox_mode` `read-only` or `workspace-write`
  ([sandbox], [unrestricted-policy]). Extra writable folders under `workspace-write`
  are listed under "Not checked", so they leave the file without statements.
- `automatic_tools`: "Your `<name>` MCP server's tools ask before each call." The
  statement appears for an enabled MCP server with a valid transport that sets
  `default_tools_approval_mode = "prompt"` under `approval_policy = "on-request"`,
  when no tool sets another `approval_mode`. `prompt`
  always requires approval ([mode][mcp-prompt-mode]), and only `never` turns a prompt
  into an automatic approval ([policy][full-access-tools]). Under `never`, a call that
  needs approval is refused instead of asked ([refusal][mcp-never-refuses]), so no
  statement is made. Approving a tool for the session stops later prompts for it
  ([session][mcp-session-approval]), which the statement says; approving it
  permanently writes `approval_mode = "approve"` for that tool to the file
  ([write][mcp-persist-approval]), which the rule then reports. `auto` and `writes`
  depend on server hints and get no statement.

The [project layer filter](https://github.com/openai/codex/blob/cfbdbdcc4a6308425c91e70d30fca332f1bdd530/codex-rs/config/src/loader/mod.rs#L165-L178)
drops top-level `notify`, `model_provider`, `model_providers`, `openai_base_url` and `otel` before merging project settings.
[Report coverage](../contracts/claims.md#user-settings-in-a-codex-project-file) requires an explicit project file distinct from Codex home.

## Saved approval records

The [Codex writer][saved-writer] appends records such as
`prefix_rule(pattern=["curl"], decision="allow")` to the
[default rules file][saved-runtime]. The reader lists single-line and multiline
`prefix_rule` candidates with a nonempty flat list of double-quoted pattern words
and an explicit or [default `allow` decision][saved-parser]. Named arguments can
appear in any order. The reader accepts a nonblank string `justification` and
literal `match` and `not_match` lists. An example can be a literal list of words
or a nonblank double-quoted command string with no embedded quotes or backslashes.
It uses only the pattern to identify the approval and check its risks.
It leaves Starlark context, example matches and effective policy unchecked.
Pattern alternatives, `network_rule` records and other unsupported declarations
leave an inspection gap. A `prompt` or `forbidden` decision could override a
listed approval. The [rules guide](https://developers.openai.com/codex/rules) says to restart
after edits because Codex [loads policy at startup](https://github.com/openai/codex/blob/cfbdbdcc4a6308425c91e70d30fca332f1bdd530/codex-rs/core/src/session/mod.rs#L1004-L1021).
[Restart advice](../contracts/claims.md#editing-codex-rules) leaves these decisions unchecked.
A record covers every command whose
first words equal its pattern ([matching][saved-match]), so a pattern with more words covers
fewer commands.

stay-safe checks the saved words for a few ways a command can store a credential:
`--password apricot` or `--password=apricot`, an `Authorization: Bearer example` header in one word,
and uppercase assignments such as `TOKEN=apricot` or `SERVICE_SECRET=apricot`. Assignment names must
be `TOKEN` or `SECRET`, or end in `_TOKEN` or `_SECRET`. The header name and bearer scheme ignore
case and the value follows [bearer-token syntax](https://www.rfc-editor.org/rfc/rfc6750#section-2.1).
For the command `mysql`, the password must be attached: [`-papricot` or `--password=apricot`](https://dev.mysql.com/doc/refman/8.4/en/connection-options.html#option_general_password).
A bare MySQL password option prompts, so the next word does not count. For `curl`, the two words
[`-u reader:apricot`](https://curl.se/docs/manpage.html#-u) put the password after the first colon,
even when the username is empty (`-u :apricot`).
These short options require that exact program name as the first saved word; paths, wrappers and
other programs do not give `-p` or `-u` these meanings. Option checks stop at `--`, except where it is
the value of an option listed below. After a generic separate `--password`, a word starting with a
dash is treated as another option.
A word that follows [`git grep -e`](https://github.com/git/git/blob/c44beea485f0f2feaf460e2ac87fdd5608d63cf0/Documentation/git-grep.adoc#L282-L285),
[`grep -e` or `--regexp`](https://github.com/freebsd/freebsd-src/blob/bdcbfde31e8e9b343f113a1956384bdf30d1ed62/usr.bin/grep/grep.1#L184-L195),
or [`curl -A` or `--user-agent`](https://github.com/curl/curl/blob/cfbfb65047e85e6b08af65fe9cdbcf68e9ad496a/src/tool_getparam.c#L2879-L2896)
is that option's value, even when it starts with a dash or is `--`. If that word starts with a dash and
has no `=`, stay-safe doesn't read it as a password option or as the end of options.
An empty value, a value containing a dollar sign or backtick, or a Windows-style `%NAME%` reference
does not trigger a password or assignment warning. The scanner does not evaluate any of these words.
Unrecognized forms can still hold credentials. The [fleet report](https://github.com/anthropics/claude-code/issues/113150)
documents similar command arguments saved by Claude Code.

A record's words are withheld, except an exact first-word match from this fixed
list, shown as `program: <name>`:

`git gh npm npx pnpm yarn node python python3 pip pip3 uv cargo go make docker kubectl curl wget ssh bash sh rm mv cp chmod`

The list changes only by pull request. A one-word pattern is marked broad because
it puts no limits on later arguments. This is stay-safe's inference, not a Codex score.
Unreadable files and unsupported records leave the inspection incomplete;
supported records remain listed. The [inspection contract](../contracts/claims.md#see_every_connection_and_setting-i-see-supported-settings-and-saved-approvals-from-my-files-with-defaults-identified)
and [privacy contract](../contracts/claims.md#share_without_exposing_secrets-my-report-withholds-commands-addresses-tokens-and-environment-values-names-need-checking-before-sharing)
state the user promises.
[Decision ordering][saved-decisions], [matching precedence][saved-precedence]
and [runtime sandbox handling][saved-runtime] establish the declared meaning.

## Files in the Codex home and system folder

A run with no file arguments finds the Codex home as Codex does ([home][codex-home]): `$CODEX_HOME`, or
`~/.codex` when it is unset or empty. A set `CODEX_HOME` must be an existing folder, or Codex refuses to start.
Codex also reads the files below in its home and system folders. The reader checks the parts
described below and [Codex instruction files](#codex-instructions-and-shell-network-access).
When it finds other configuration it leaves unchecked, the report gives an inspection gap.

- `hooks.json`: Codex loads hooks from `hooks.json` in each layer's config folder ([load][hooks-json],
  [folder][config-folder]): the folder holding the Codex home's `config.toml` for the User layer, and
  `/etc/codex` for the System layer. Codex adds the [User][user-layer] and [System][system-config]
  layers even when their `config.toml` files are [missing][user-layer-missing]. Codex loads the file only
  when Rust's `Path::is_file` is true ([check][hooks-json-is-file]), which follows links and is true only for
  a regular file ([Rust 1.99.1][rust-is-file], [toolchain][rust-toolchain]). Codex marks System-layer
  hooks as [managed][system-hooks-managed], so per-hook trust and enablement settings do not apply to them.
  Stay-safe checks both files
  with the [same reader as a selected hooks file](#codex-hooks-in-a-selected-hooksjson). A symlink to
  a regular file gives a gap because stay-safe opens the file without following links.
- `requirements.toml`: Codex loads the [system file below cloud requirements, legacy managed requirements
  and macOS managed preferences][requirements-precedence]. The [requirements fields][requirements-fields]
  include [`allowed_sandbox_modes`][requirement-constraints], [`allowed_approval_policies`][requirement-constraints]
  and a permission-profile table keyed by [built-in names][builtin-profile-names] or custom names.
  For [managed command networking](https://developers.openai.com/codex/enterprise/managed-configuration#configure-network-access-requirements),
  [either table name][network-alias] accepts [Boolean switches and a domain map or legacy lists][network-fields].
  Stay-safe [counts configured entries](../contracts/claims.md#codex-system-network-requirements)
  before Codex combines rules or checks which hosts match.
  A [matching host entry can replace the sandbox list][requirements-host-override].
  A [Boolean pin for `features.plugins`][requirements-feature-pins] [overrides the user's setting][requirements-feature-override]
  for [plugins, which default to on][plugins-default] ([plugin lock checks](../contracts/claims.md#codex-system-plugin-requirements)).
  Codex [filters configured MCP servers by name and identity][requirements-mcp-filter]
  using the [command and URL matchers][requirements-mcp-matcher]. See the
  [MCP allowlist checks](../contracts/claims.md#codex-system-mcp-requirements).
  Stay-safe lists [the configured limits it can read](../contracts/claims.md#codex-system-sandbox-and-approval-requirements)
  and [the parts left unchecked](../contracts/claims.md#limits-on-checking-codex-system-requirements).
  See [how Codex falls back to an allowed value][requirement-fallback] and
  [what the report rules out](../contracts/claims.md#what-the-codex-system-requirements-rule-out).
- `rules/`: Codex looks for `rules` in each layer's config folder ([folders][policy-files]) and loads every
  regular file whose extension is exactly `rules`. A missing folder gives none; any other listing error
  fails ([collect][collect-policy-files]).
  The reader checks each other regular `.rules` file in the Codex home's `rules` folder only for brackets
  and quotes that don't balance (no links, up to 1 MiB, UTF-8), naming the file only when its name can be
  shown; it does not read their rules. See the `rules/*.rules` row in the meanings table.
- `plugins/cache`: the plugin cache ([cache][plugin-cache], [store][plugin-store]). A plugin installs to
  `<marketplace>/<plugin>/<version>` ([install][plugin-install]); its active version is a folder inside
  `<marketplace>/<plugin>`, and with none no plugin loads ([active][plugin-active]).
- `$CODEX_HOME/skills` and `~/.agents/skills`: Codex loads both folders as user skills. The first is the
  deprecated location. The second uses the user's [home directory][skills-home] independently of
  `CODEX_HOME` ([roots][skills-root]). Codex keeps each [root path once][skills-dedupe]. A skill is a file named
  exactly `SKILL.md` anywhere in the search ([name][skill-name], [discovery][skill-discovery],
  [recursive][skill-recursive]). The search starts at `skills` (depth 0) and enters folders below depth 6
  ([depth][skill-depth], [walk][skill-walk], [listing][skill-listing]), so `SKILL.md` six folders down is
  found and seven down is not. It follows folder links ([links][skill-links]), skips file links
  ([file links][skill-file-links]) and hidden folders ([hidden][skill-hidden]), among them `skills/.system`,
  where Codex writes its bundled skills ([bundled][skill-system], [startup][skill-system-startup]). A `skills`
  path that is not a folder, or is missing, holds no skills ([not a folder][skill-not-folder],
  [missing][skill-missing]). A skill can name an MCP server that Codex installs and starts
  ([dependencies][skill-mcp]).
- `<name>.config.toml`: a profile file. Codex adds `${CODEX_HOME}/<name>.config.toml` as a second user layer on
  top of `config.toml` when you start it with `--profile <name>` ([profile file][profile-file],
  [layer][profile-file-layer]). Stay Safe leaves profile files unopened. See [what the report lists and rules out](../contracts/claims.md#what-a-codex-check-rules-out). The overview leaves
  out that commands in the read-only sandbox can't change files. A profile table or `profile` key in the file
  leaves that sentence out too.
- `environments.toml`: Codex reads it from the Codex home ([path][environments-path],
  [load][environments-load]), and an entry can name a `program` with `args` that Codex runs
  ([program][environments-program]). Codex reads it with `read_to_string`: a missing file or broken link is
  skipped, and any other failure is an error, so a folder by that name is an error ([read][environments-read]).
- `/etc/codex`: the System layer reads `config.toml` ([config][system-config]), `managed_config.toml`
  ([managed][system-managed]) and `requirements.toml` ([requirements][system-requirements]) there, and
  `hooks.json` and `rules/` as above.

## Codex instructions and shell network access

In a discovered-settings scan, stay-safe uses the Codex 0.172.0 [home instruction selection][home-instructions]
and [project instruction search][project-instructions]. It reports locations with generic folder labels.
Its bounded reads require regular UTF-8 files without following file symlinks. When the configuration
changes instruction discovery or declares an untrusted project, the report leaves the project
comparison unchecked. If the project files run out of the 32 KiB budget, the report compares the
files that fit before the budget ran out and names the unchecked portion.

Stay-safe checks the listed instruction files for [hidden text](../docs/rules.md#hidden_instruction_text).
The finding uses the file's location label and withholds the file contents.

The comparison uses the configured [shell sandbox][sandbox]. Instructions give the model guidance.
Shell network access is enabled by `danger-full-access` or by `workspace-write` with
`sandbox_workspace_write.network_access = true`. The comparison covers ordinary commands under
the configured sandbox and leaves web search, MCP servers, apps and runtime overrides unchecked.

### Codex program instructions without review

| Files | Finding | Basis for the advice |
| --- | --- | --- |
| Project `AGENTS.md` and `AGENTS.override.md` in the [project instruction search][project-instructions] | [Instructions to run a program while skipping review](../docs/rules.md#unreviewed_program_instruction) | [`danger-full-access` removes sandbox restrictions][unrestricted-policy]. [`--dangerously-bypass-approvals-and-sandbox` selects full access and turns off approval requests][cli-sandbox-bypass]. [A matching execution rule can require a prompt][rule-prompts]. |

## Project launch addresses

[`OPENAI_BASE_URL` is a fallback for the built-in OpenAI provider](https://github.com/openai/codex/pull/12031).
The [model gateway check](../contracts/claims.md#model-gateways) reports the assignment without resolving the active provider.

## Codex projects marked untrusted

- A file can mark a project `trust_level = "untrusted"` under `[projects."<path>"]`. A source-level report on codex-cli 0.167.0, [openai/codex#68473](https://github.com/openai/codex/issues/68473), says Codex then skips the project's `config.toml` and `AGENTS.md` but still loads its `.codex/skills` and `.agents/skills` into the developer instructions (reported, not verified).
- See [report guidance for projects marked untrusted](../contracts/claims.md#codex-projects-marked-untrusted). The project skill scan checks [literal launch instructions and script references](../contracts/claims.md#see_project_launches_with_checks_off-i-see-where-project-scripts-request-agent-launches-with-checks-off).

## Codex hooks that request workspace roots

For [#1648](https://github.com/chalkbadger/stay-safe/issues/1648), [handler discovery](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/hooks/src/engine/discovery.rs#L1014-L1025)
reads `includeWorkspaceRoots` on command and MCP tool hooks. On `PreToolUse`, `PostToolUse`, `Stop` and `SubagentStop`,
`true` requests workspace roots in the [event input](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/hooks/src/engine/mod.rs#L183-L211).
The list can be empty. The [MCP runner](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/hooks/src/engine/mcp_runner.rs#L37-L56) expands the tool's argument template
against that input. The [report](../contracts/claims.md#codex-hooks-that-request-workspace-roots) identifies the configured
request by group and hook number without inferring session paths or whether the hook runs.

## Codex hooks that fail

Checked against openai/codex at `93fa3c4db59f6e85703253ce68cd54c8fac4f958` for [#707](https://github.com/chalkbadger/stay-safe/issues/707).

- A `PreToolUse` handler of `type = "command"` or `type = "mcp_tool"` reads `onFailure` ([command][hook-on-failure-command], [MCP tool][hook-on-failure-mcp]); its values are `continue`, the default, and `block` ([values][hook-on-failure]). Codex added it in 0.173.0 ([openai/codex#62831](https://github.com/openai/codex/pull/62831)).
- The handler's run counts as failed when it can't start or errors (including a timeout), exits with a code other than 0 or 2, exits with code 2 and nothing on stderr, prints JSON Codex can't parse, or prints an answer Codex doesn't accept ([parse][hook-pre-tool-parse]). Answers Codex doesn't accept include `"permissionDecision": "ask"`, `"continue": false`, and `"permissionDecision": "deny"` with no reason ([checks][hook-pre-tool-output], [universal fields][hook-pre-tool-universal]). [openai/codex#68411](https://github.com/openai/codex/issues/68411) reports these four forms letting the call go ahead (reported, not verified).
- With `continue`, a failed run doesn't block, so the tool call goes ahead. With `block`, a failed run of a synchronous handler blocks ([policy][hook-failure-policy], [synchronous only][hook-failure-block]), and the tool call is refused ([stop][hook-pre-tool-stop]).
- A command handler with `async = true` can't block, and Codex skips one that also sets `onFailure = "block"` ([check][hook-block-async]). [How the report describes background hooks](../contracts/claims.md#codex-hooks-what-they-start-and-what-happens-when-they-fail).
- Codex skips an MCP tool handler with an empty `server` or `tool` ([check][hook-mcp-empty]), so stay-safe doesn't count it.
- A hook Codex skips, such as an untrusted project hook ([trust check][hook-trust-check]), doesn't run, so `onFailure` doesn't apply; [openai/codex#68301](https://github.com/openai/codex/issues/68301) reports reviewed hooks shown as untrusted (reported, not verified).
- Regardless of `onFailure`, [`write_stdin` emits no `PreToolUse` event][hook-stdin] and [sends input to the existing terminal process][terminal-write] under [the sandbox selected at launch][terminal-sandbox]. User report [openai/codex#69010](https://github.com/openai/codex/issues/69010).
- stay-safe reads `onFailure` only for `PreToolUse`; other events and why a hook failed are out of scope.

## Codex project hooks after a checkout

Checked against openai/codex at `3d86e43b075adeba2193ec5c22ac92f55afd82e6` for [#756](https://github.com/chalkbadger/stay-safe/issues/756).

- Codex approves a hook by a hash of its entry: the event, the matcher and the handler, including `command` as written and fields such as `timeout` and `async` ([hash][hook-hash]). For a hook outside a plugin, that hash is all Codex compares; only a plugin hook adds a hash of the plugin's files ([current hash][hook-current-hash]). The script a command runs is not part of it.
- Codex compares that hash with the `trusted_hash` saved for the hook: the same hash is trusted, a different one is modified, and none is untrusted; managed hooks need no approval ([status][hook-trust-check]). It runs trusted and managed hooks and skips untrusted and modified ones, unless hook trust is bypassed ([gate][hook-trust]).
- So a project's hooks, and any project script they run, come from the branch that's checked out. A branch that changes a hook's script but keeps its entry runs the new script under your earlier approval. A branch that changes the entry makes the hook modified, and Codex skips it until you approve it again. [openai/codex#68409](https://github.com/openai/codex/issues/68409) reports the same (reported, not verified).
- See [branch notes for project `config.toml`](../contracts/claims.md#codex-project-hooks-after-a-branch-checkout) and [branch notes for project `hooks.json`](../contracts/claims.md#codex-hooks-in-a-selected-hooksjson). JSON carries the sentence in `branch_note`.
- The report gives no step to review a branch with project hooks off: stay-safe found no documented Codex switch for that. It doesn't check whether a script changed since you approved its hook. Codex supplies [the working directory of the turn or tool environment][hook-command-cwd]. The [launch scan](../contracts/claims.md#see_project_launches_with_checks_off-i-see-where-project-scripts-request-agent-launches-with-checks-off) can follow a literal absolute script path inside an explicitly selected workspace.

## Codex hooks in a selected `hooks.json`

Checked against openai/codex at `3d86e43b075adeba2193ec5c22ac92f55afd82e6` for [#821](https://github.com/chalkbadger/stay-safe/issues/821).

- Codex loads `hooks.json` from each config layer's folder ([load][hooks-json]). For the Project layer that folder is the project's `.codex/` ([folder][config-folder]), so a project can keep its hooks in `.codex/hooks.json` instead of `[hooks]` in `.codex/config.toml`. When a layer has hooks in both, Codex loads both and warns ([both][hooks-json-both]).
- The file is a JSON object with two fields, `description` and `hooks`; Codex refuses any other field ([format][hooks-file]). `hooks` holds the same events, matcher groups and handlers as `[hooks]` in `config.toml` ([events][hook-events], [handlers][hook-handlers]), but no `state`: that table belongs to `config.toml` ([state][hooks-toml]). Codex skips a file it can't parse, with a warning ([parse][hooks-json-parse]).
- Codex approves a hook from `hooks.json` by the same hash of its entry as one from `config.toml` ([hash][hook-hash-forms]), so [Codex project hooks after a checkout](#codex-project-hooks-after-a-checkout) applies to both files.
- When stay-safe discovers a [user or system hooks file](#files-in-the-codex-home-and-system-folder) or you select a file named `hooks.json`, it reads the file as JSON and its `hooks` with the same reader as `[hooks]` in `config.toml`, so the `hooks.*` and `hooks.PreToolUse` rows of the meanings table apply.
- The optional [`description`][hooks-file] accepts text or null. See [report coverage for descriptions](../contracts/claims.md#the-description-in-a-codex-hooks-file) and [other fields in selected hook files](../contracts/claims.md#codex-hooks-in-a-selected-hooksjson). Stay Safe still lists independently recognized hooks in a file with other top-level fields, though Codex refuses that file.
- In a linked Git worktree, Codex reads project hooks, from either file, in the main checkout's matching `.codex/` ([folder][worktree-hooks-folder], [merge][worktree-hooks-merge]); stay-safe doesn't check whether the workspace is a linked worktree.

## Facts behind the advice

The report's advice rests on these:

- Codex writes each hook matcher group's handlers as `[[hooks.<Event>.hooks]]` sections
  ([group][hook-group], [written layout][hook-group-written]). Deleting only the `[[hooks.<Event>]]` lines
  leaves those sections, and Codex 0.167.0 refused to load the result.
- A `notify` list can continue over several lines. Codex 0.167.0 refused a file with only its first line
  deleted.
- A stdio MCP server runs `command` with `args` ([command][mcp-command]), so with a launcher or interpreter
  what runs is in `args`; `http_headers_helper` is a program too ([helper][mcp-headers-helper]).
- Codex 0.180.0 [checks helper requests before merging layers](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/config/src/mcp_header_helper.rs#L69-L136).
  A nonempty `http_headers_helper_env_vars` needs user or administrator configuration with a URL and
  an absolute helper path in that entry. Names must be nonempty strings without `=` or NUL.
  An empty list [clears a grant](https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/config/src/mcp_header_helper.rs#L14-L68).
  Stay-safe reports the request without resolving what the helper receives.
- `codex --help` (0.167.0) lists `-a, --ask-for-approval`, `-s, --sandbox`, `-p, --profile` and
  `-c, --config`, which override a file.
- A later layer's `sandbox_mode` replaces a permission profile, and with `default_permissions` the profile, not
  `sandbox_mode`, decides what commands can write ([profile][sandbox-profile]).
- With a sandbox, each tool's approval mode applies again, and `never` refuses a call that needs approval
  ([never][never-refuses]).

The two refusals were observed with Codex 0.167.0 when the advice was reviewed, and are recorded here as
observations, not source readings. The environment Check lists variable names with awk's `ENVIRON`:
`env | cut -d= -f1` would print each line of a multi-line value that has no `=`.

[saved-parser]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/execpolicy/src/parser.rs#L349-L382
[saved-writer]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/execpolicy/src/amend.rs
[saved-runtime]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/exec_policy.rs
[saved-match]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/execpolicy/src/rule.rs#L55-L72
[saved-precedence]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/execpolicy/src/policy.rs#L584-L595
[saved-decisions]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/execpolicy/src/decision.rs

[project-profile-keys]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L92-L105
[project-profile-filter]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L1351-L1367
[old-config-selector]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/mod.rs#L3664-L3671
[historical-inline-selector]: https://github.com/openai/codex/blob/8272f9a71ee7364d8de992418103628f8a17eb6f/codex-rs/core/src/config/mod.rs#L1432-L1448
[historical-inline-sandbox]: https://github.com/openai/codex/blob/8272f9a71ee7364d8de992418103628f8a17eb6f/codex-rs/core/src/config/mod.rs#L1158-L1172
[profile-file]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L133-L134
[profile-file-layer]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L295-L343
[config-profile-loader]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L295-L343
[unrelated-config-profile]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/tests.rs#L1030-L1064
[schema]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/config.schema.json
[windows-sandbox-legacy]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/windows_sandbox.rs#L136-L159
[filesystem-deny]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/permissions.rs#L131-L136
[builtin-workspace-roots]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/permissions.rs#L862-L867
[builtin-workspace-parent-table]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/permissions.rs#L235-L246
[deepest-entry]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/permissions.rs#L1071-L1076
[profile-network-enabled]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/permissions.rs#L534-L547
[profile-merge]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/permissions_toml.rs#L167-L200
[approval]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/protocol.rs
[approval-alias]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/protocol.rs#L1204-L1215
[approval-granular]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/protocol.rs#L1217-L1227
[home-instructions]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-home/src/instructions/mod.rs#L41-L83
[project-instructions]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/agents_md.rs#L61-L345
[cli-sandbox-bypass]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/cli/src/main.rs#L2156-L2165
[sandbox]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/protocol.rs
[mcp]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/mcp_types.rs
[tool-approval]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_tool_call.rs#L2893-L2920
[tool-approval-0-168]: https://github.com/openai/codex/blob/9480ec100c3edee9fc69172e8e80a4730444094d/codex-rs/core/src/mcp_tool_call.rs#L2744-L2775
[tool-approval-0-169]: https://github.com/openai/codex/blob/d32063f96c2dff1dc96af839b3952abb6acfeda4/codex-rs/core/src/mcp_tool_call.rs#L2757-L2784
[tool-approval-0-167]: https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/core/src/mcp_tool_call.rs#L2595-L2626
[tool-approval-caller-0-167]: https://github.com/openai/codex/blob/086ccc833bc9cf01024ad2dd6af7dbd421b6bf9a/codex-rs/core/src/mcp_tool_call.rs#L1564-L1610
[tool-approval-caller-0-172]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_tool_call.rs#L1731-L1778
[apps]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/types.rs
[provider-auth]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/model-provider-info/src/lib.rs#L241-L253
[provider-booleans]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/model-provider-info/src/lib.rs#L225-L230
[provider-validation]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/config_toml.rs#L1001-L1032
[bedrock-override]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/model-provider-info/src/lib.rs#L326-L346
[aws-conflicts]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/model-provider-info/src/lib.rs#L373-L401
[auth-conflicts]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/model-provider-info/src/lib.rs#L414-L440
[openai-address]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/config/mod.rs#L4364-L4371
[provider-merge]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/model-provider-info/src/lib.rs#L799-L855
[account-usage]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/app-server/src/request_processors/account_processor.rs#L1225-L1252
[usage-endpoint]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/model-provider/src/usage_endpoint.rs#L25-L104
[builtin-auth]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/model-provider-info/src/lib.rs#L774-L783
[usage-validation]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/model-provider-info/src/lib.rs#L365-L374
[builtin-providers]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/model-provider-info/src/lib.rs#L786-L816
[gateway-forwarding]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/model-provider-info/src/gateway_oauth.rs#L32-L151
[gateway-check]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/model-provider-info/src/gateway_oauth.rs#L259-L289
[gateway-composition]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/model-provider/src/combined_auth.rs#L77-L100
[gateway-export]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/model-provider-info/src/gateway_oauth.rs#L31-L45
[otel-helper]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/types.rs#L650-L658
[otel-helper-start]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/otel/src/provider.rs#L202-L252
[app-tool-reviewer-field]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/types.rs#L491-L506
[allowed-reviewers]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/config_requirements.rs#L2425-L2447
[app-tool-match]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/types.rs#L517-L524
[app-reviewer-0-171]: https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/core/src/connectors.rs#L523-L535
[app-reviewer]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/connectors.rs#L511-L561
[reviewer-values]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/config_types.rs#L183-L190
[reviewer-routing]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/guardian-reviewer/src/routing.rs#L59-L67
[top-level-reviewer]: https://github.com/openai/codex/blob/50c90d2e9294930c2a5ee77eb106498f1e2a096e/codex-rs/config/src/config_toml.rs#L208-L211
[top-level-reviewer-values]: https://github.com/openai/codex/blob/50c90d2e9294930c2a5ee77eb106498f1e2a096e/codex-rs/protocol/src/config_types.rs#L190-L203
[top-level-reviewer-default]: https://github.com/openai/codex/blob/3d8a2ffbf6e70466fdfbd71afc10fde34b7ad4a2/codex-rs/core/src/config/mod.rs#L4761-L4796
[config-deserialize]: https://github.com/openai/codex/blob/50c90d2e9294930c2a5ee77eb106498f1e2a096e/codex-rs/core/src/config/mod.rs#L2400-L2409
[auto-review-docs]: https://learn.chatgpt.com/docs/sandboxing/auto-review
[app-tool-policy]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/connectors/src/app_tool_policy.rs#L274-L300
[app-config]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/types.rs#L548-L590
[app-default-destructive]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/types.rs#L472-L477
[app-enabled]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/connectors/src/app_tool_policy.rs#L174-L185
[app-unnamed-approval]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/connectors/src/app_tool_policy.rs#L249-L265
[app-enabled-field]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/types.rs#L551-L554
[apps-alias]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/features/src/legacy.rs#L11-L15
[apps-feature-order]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/features/src/lib.rs#L751-L852
[apps-feature]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/features/src/lib.rs#L1783-L1788
[apps-server-precedence]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/catalog.rs#L140-L157
[apps-server-veto]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/catalog.rs#L627-L658
[apps-server-veto-copy]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/catalog.rs#L771-L778
[apps-server-approval]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_tool_call.rs#L2172-L2184
[apps-server-winner]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/catalog.rs#L565-L593
[apps-server-status]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/mcp/mod.rs#L572-L610
[apps-connection]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp.rs#L503-L525
[apps-sign-in]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/mcp/mod.rs#L404-L406
[app-links]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/types.rs#L526-L547
[app-enabled-run]: https://github.com/chalkbadger/stay-safe-archive/issues/90#issuecomment-6726050010
[app-tool-policy-tests]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/connectors/src/app_tool_policy_tests.rs#L687-L773
[roots-type]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/types.rs#L1324-L1330
[roots-layer]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L1661-L1698
[roots-home]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/utils/absolute-path/src/lib.rs#L27-L56
[roots-parents]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/utils/absolute-path/src/absolutize.rs#L22-L44
[web-search-turn]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/mod.rs#L3331-L3375
[web-search-full-test]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/config_tests.rs#L7128-L7137
[web-search-restriction]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/config_tests.rs#L7204-L7226
[legacy-read-only-filesystem]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/permissions.rs#L610-L627
[legacy-workspace-filesystem]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/permissions.rs#L849-L865
[legacy-profile]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/permission_config.rs#L80-L103
[project-metadata-protection]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/permissions.rs#L2422-L2429
[builtin-profile-filesystem]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/protocol/src/permissions.rs#L788-L811
[builtin-workspace-filesystem]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/protocol/src/permissions.rs#L1030-L1046
[builtin-workspace-parent]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/config/permissions.rs#L230-L246
[workspace-roots-alias]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/config/permissions.rs#L860-L868
[permissions-extends]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/config/src/permissions_toml.rs#L33-L102
[seatbelt-managed-unix-sockets]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/sandboxing/src/seatbelt.rs#L162-L184
[linux-proxy-unix-sockets]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/linux-sandbox/README.md
[builtin-full-access]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/permissions.rs#L94-L121
[builtin-profile-names]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/models.rs#L415-L422
[reserved-profile-names]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/permissions.rs#L123-L142
[full-access-selection]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/permissions.rs#L2096-L2102
[unrestricted-policy]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/permissions.rs#L630-L636
[project-settings-write]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/permissions_tests.rs#L774-L861
[project-layer]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L1909-L1939
[explicit-workspace]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/config_tests.rs#L3750-L3790
[writable-roots]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/mod.rs#L3918-L3939
[inherited-approval]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/mod.rs#L4126-L4144
[restricted-commands]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/exec_policy.rs#L897-L936
[rule-prompts]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/exec_policy.rs#L436-L494
[full-access-commands]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/exec_policy.rs#L897-L925
[dangerous-commands]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/shell-command/src/command_safety/is_dangerous_command.rs#L132-L160
[permission-hook-decision]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/tools/approvals.rs#L600-L626
[permission-hook-tools]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_tool_call.rs#L1882
[mcp-prompt-mode]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_tool_call.rs#L2908-L2920
[mcp-never-refuses]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_tool_call.rs#L1923-L1931
[mcp-session-approval]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_tool_call.rs#L2676-L2714
[mcp-persist-approval]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_tool_call.rs#L2830-L2848
[full-access-tools]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/mcp/mod.rs#L96-L115
[full-access-tool-call]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_tool_call.rs#L1747-L1758
[hooks]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs
[mcp-url]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/mcp_types.rs#L413
[mcp-inline-fields]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/mcp_types.rs#L395-L417
[mcp-transport]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/mcp_types.rs#L518-L572
[hook-matcher]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/matcher.rs#L32-L40
[hook-handlers]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/hooks.rs#L140-L188
[hook-skipped]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L792-L811
[hook-empty]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L674-L680
[hook-command-windows]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/hooks.rs#L150-L155
[hook-windows-choice]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L669-L680
[hook-mcp-tool]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L738-L790
[hook-trust]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L928-L934
[hook-trust-check]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L1011-L1038
[hook-hash]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L983-L1009
[hook-current-hash]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L847-L851
[hook-state]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/config_rules.rs#L15-L45
[notify-payload]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/legacy_notify.rs#L17-L42
[notify-terminal]: https://developers.openai.com/codex/config-advanced/#notifications
[notify-program]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/registry.rs#L412-L426
[configuration-reference]: https://learn.chatgpt.com/docs/config-file/config-reference
[tool-default]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/mcp_types.rs#L26-L34
[shell-environment]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/config_types.rs#L205-L272
[shell-environment-input]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/shell_environment_policy.rs#L133-L169
[kubernetes-release-images]: https://github.com/containers/kubernetes-mcp-server/blob/13e7b3f5560d2f5960bc92218f1fc411997e0c4d/.github/workflows/release-image.yml#L10-L13
[mcp-allowlist]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/tools.rs#L84-L116
[mcp-stdio-launch]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/rmcp-client/src/stdio_server_launcher.rs#L451-L475
[mcp-env-overlay]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/rmcp-client/src/utils.rs#L16-L58
[mcp-enabled-servers]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/connection_manager.rs#L520-L525
[shell-launch]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/shell_environment.rs#L18-L29
[shell-launch-use]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/shell_environment.rs#L177-L179
[shell-core]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/shell_environment.rs#L185-L188
[shell-set]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/shell_environment.rs#L160-L165
[hook-groups]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L633-L651
[hook-events]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/hooks.rs#L113-L137
[hook-group]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/hooks.rs#L140-L145
[hook-group-written]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/app-server/tests/suite/v2/hooks_list.rs#L80-L87
[mcp-default-environment]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/mcp_types.rs#L24-L25
[mcp-environment-launcher]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/rmcp_client.rs#L1521-L1537
[mcp-unknown-environment]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/codex-mcp/src/runtime.rs#L1314-L1321
[mcp-command]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/mcp_types.rs#L399-L403
[mcp-headers-helper]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/mcp_types.rs#L417
[tui-fields]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/types.rs#L918-L1010
[sandbox-profile]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/permission_config.rs#L62-L74
[never-refuses]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_tool_call.rs#L1923-L1931
[codex-home]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/utils/home-dir/src/lib.rs#L13-L62
[hooks-json]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L177-L182
[hooks-file]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/hook_config.rs#L12-L19
[hooks-toml]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/hook_config.rs#L21-L27
[hooks-json-parse]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L411-L419
[hooks-json-both]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L184-L195
[hook-hash-forms]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L983-L1009
[worktree-hooks-folder]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L1172-L1182
[worktree-hooks-merge]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L2015-L2038
[config-folder]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/state.rs#L225-L250
[user-layer-missing]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L657-L659
[user-layer]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L295-L330
[hooks-json-is-file]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L391-L398
[rust-toolchain]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/rust-toolchain.toml#L2
[policy-files]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/exec_policy.rs#L749-L773
[collect-policy-files]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/exec_policy.rs#L1238-L1288
[rules-parse-fallback]: https://github.com/openai/codex/blob/4c7187ed9a402e1fa20b8833552154d6c04d877c/codex-rs/core/src/exec_policy.rs#L732-L746
[plugin-cache]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core-plugin-common/src/installed.rs#L11
[plugin-store]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core-plugins/src/store.rs#L87-L88
[plugin-install]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core-plugins/src/store.rs#L112-L120
[plugin-active]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core-plugin-common/src/installed.rs#L47-L68
[skills-home]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/host_roots.rs#L70-L78
[skills-root]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/host_roots.rs#L151-L166
[skills-dedupe]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/host_roots.rs#L451-L454
[skill-name]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/loader/mod.rs#L21
[skill-discovery]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/loader/discovery.rs#L147-L159
[skill-recursive]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/loader/host.rs#L105-L111
[skill-depth]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/loader/mod.rs#L26
[skill-walk]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/loader/discovery.rs#L71-L74
[skill-listing]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/exec-server/src/local_file_system.rs#L872-L875
[skill-links]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/loader/host.rs#L161-L164
[skill-file-links]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/exec-server/src/local_file_system.rs#L849-L851
[skill-hidden]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/loader/host.rs#L174-L178
[skill-system]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/skills/src/lib.rs#L66-L104
[skill-system-startup]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/host_service.rs#L503
[skill-not-folder]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/exec-server/src/local_file_system.rs#L777-L779
[skill-missing]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/ext/skills/src/loader/discovery.rs#L90
[skill-mcp]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/mcp_skill_dependencies.rs#L40-L83
[environments-path]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/exec-server/src/environment_toml.rs#L234-L246
[environments-load]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/exec-server/src/environment.rs#L194-L209
[environments-program]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/exec-server/src/environment_toml.rs#L183-L198
[environments-read]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/exec-server/src/environment_toml.rs#L330-L341
[system-hooks-managed]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/hooks/src/engine/discovery.rs#L1011-L1056
[system-config]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L277-L292
[system-managed]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/layer_io.rs#L223-L233
[system-requirements]: https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/loader/mod.rs#L774-L777
[requirements-mcp-filter]: https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/core/src/config/mod.rs#L2524-L2553
[requirements-mcp-matcher]: https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/mcp_requirements.rs
[requirements-precedence]: https://github.com/openai/codex/blob/37c4a209808a03963c1d4384cd1c64c4d2bac26f/codex-rs/config/src/loader/mod.rs#L181-L193
[requirement-constraints]: https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/config_requirements.rs#L2492-L2588
[requirement-fallback]: https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/core/src/config/mod.rs#L2603-L2633
[requirements-fields]: https://github.com/openai/codex/blob/37c4a209808a03963c1d4384cd1c64c4d2bac26f/codex-rs/config/src/config_requirements.rs#L1358-L1362
[network-alias]: https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/config_requirements.rs#L1306-L1308
[network-fields]: https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/config_requirements.rs#L562-L658
[requirements-host-override]: https://github.com/openai/codex/blob/37c4a209808a03963c1d4384cd1c64c4d2bac26f/codex-rs/config/src/config_requirements.rs#L2025-L2039
[requirements-feature-pins]: https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/config_requirements.rs#L1081-L1088
[requirements-feature-override]: https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/core/src/config/managed_features.rs#L211-L226
[plugins-default]: https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/features/src/lib.rs#L2138-L2143
[rust-is-file]: https://github.com/rust-lang/rust/blob/58cf8f9c35b355199727627d07ae34a4e2846d67/library/std/src/path.rs#L3584-L3615
[hook-on-failure]: https://github.com/openai/codex/blob/93fa3c4db59f6e85703253ce68cd54c8fac4f958/codex-rs/protocol/src/hooks.rs#L231-L237
[hook-on-failure-command]: https://github.com/openai/codex/blob/93fa3c4db59f6e85703253ce68cd54c8fac4f958/codex-rs/protocol/src/hooks.rs#L164-L167
[hook-on-failure-mcp]: https://github.com/openai/codex/blob/93fa3c4db59f6e85703253ce68cd54c8fac4f958/codex-rs/protocol/src/hooks.rs#L198-L201
[hook-failure-policy]: https://github.com/openai/codex/blob/93fa3c4db59f6e85703253ce68cd54c8fac4f958/codex-rs/hooks/src/events/common.rs#L75-L90
[hook-failure-block]: https://github.com/openai/codex/blob/93fa3c4db59f6e85703253ce68cd54c8fac4f958/codex-rs/hooks/src/engine/mod.rs#L252-L279
[hook-pre-tool-parse]: https://github.com/openai/codex/blob/93fa3c4db59f6e85703253ce68cd54c8fac4f958/codex-rs/hooks/src/events/pre_tool_use.rs#L216-L322
[hook-pre-tool-output]: https://github.com/openai/codex/blob/93fa3c4db59f6e85703253ce68cd54c8fac4f958/codex-rs/hooks/src/engine/output_parser.rs#L444-L475
[hook-pre-tool-universal]: https://github.com/openai/codex/blob/93fa3c4db59f6e85703253ce68cd54c8fac4f958/codex-rs/hooks/src/engine/output_parser.rs#L372-L382
[hook-command-cwd]: https://github.com/openai/codex/blob/93fa3c4db59f6e85703253ce68cd54c8fac4f958/codex-rs/core/src/hook_runtime.rs#L242-L252
[hook-block-async]: https://github.com/openai/codex/blob/93fa3c4db59f6e85703253ce68cd54c8fac4f958/codex-rs/hooks/src/engine/discovery.rs#L694-L713
[hook-pre-tool-stop]: https://github.com/openai/codex/blob/93fa3c4db59f6e85703253ce68cd54c8fac4f958/codex-rs/core/src/hook_runtime.rs#L284-L304
[hook-mcp-empty]: https://github.com/openai/codex/blob/93fa3c4db59f6e85703253ce68cd54c8fac4f958/codex-rs/hooks/src/engine/discovery.rs#L815-L824
[hook-stdin]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/tools/handlers/unified_exec/write_stdin.rs#L150-L155
[terminal-sandbox]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/unified_exec/process_manager.rs#L549-L562
[terminal-write]: https://github.com/openai/codex/blob/cc8ab2ea5654c15673ca3095fee461c88429a0c3/codex-rs/core/src/unified_exec/process_manager.rs#L1127-L1142

### Command values and Downloads trust

The [configuration reference](https://developers.openai.com/codex/config-reference) defines
`shell_environment_policy.set` as a string map. [Environment construction](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/protocol/src/shell_environment.rs#L145-L171)
applies it after exclusions, even with core inheritance. A later `include_only` filter can remove those values.
[Project trust](https://developers.openai.com/codex/config-basic) affects whether Codex loads project layers.
The Downloads note compares the [project trust key](https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/core/src/config/mod.rs#L2573-L2591)
with the absolute Downloads path under the scanned home without inspecting that folder.
