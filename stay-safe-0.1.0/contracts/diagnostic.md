# Configuration diagnostic
Issue: https://github.com/chalkbadger/stay-safe/issues/1

## [catalog] The report names every configured connection, and each permission that can change a finding, and identifies inspection gaps.
- [tests/catalog/test_config.py](../tests/catalog/test_config.py): Known configuration fixtures produce the expected named catalog and configured risks without treating disabled operations as enabled.
- [tests/catalog/test_config.py](../tests/catalog/test_config.py): Multiple files retain distinct source identities and original configuration names.
- [tests/catalog/test_gaps.py](../tests/catalog/test_gaps.py): Both CLI formats preserve each selected file's inspection gaps under its argument-order source label.
- [tests/catalog/test_config.py](../tests/catalog/test_config.py): Absent required fields, conflicting and unsupported configuration produce inspection gaps while preserving inspectable settings.
- [tests/catalog/test_config.py](../tests/catalog/test_config.py): An MCP allowlist or denylist remains visible under its configuration identity without per-tool approval overrides.
- [tests/catalog/test_config.py](../tests/catalog/test_config.py): An MCP server whose `url` is a string and that has no `command` is listed as `HTTP; endpoint withheld`.
- [tests/catalog/test_config.py](../tests/catalog/test_config.py): The catalog says it has no entries exactly when it lists none, and a readable file with no entries is not reported as a read failure.
- [tests/catalog/test_meanings.py](../tests/catalog/test_meanings.py): Independent configuration fixtures produce the catalog observations, rule conditions and gaps published in the Codex meanings table.
- [tests/catalog/test_invalid_values.py](../tests/catalog/test_invalid_values.py): A wrong-typed or invalid value in each validated field, or a `notify` command whose first element is empty, gives a gap and no observation or finding from that value, while unrelated valid findings in the same file remain.
- [tests/catalog/test_invalid_values.py](../tests/catalog/test_invalid_values.py): A named app that its own `enabled` disables gives no gap from any of its other settings.
- [tests/catalog/test_malformed_tables.py](../tests/catalog/test_malformed_tables.py): An app, MCP server, model provider, tool or `tools` block that is not a table gives a gap and no entry or risk of its own, and the rest of the report matches the file without it.
- [tests/catalog/test_malformed_tables.py](../tests/catalog/test_malformed_tables.py): If `apps._default` is not a table, an approval mode or `destructive_enabled` a named app leaves to the template gives no finding, and the template gives a gap; settings the app sets itself are reported as usual.
- [tests/catalog/test_malformed_tables.py](../tests/catalog/test_malformed_tables.py): `enabled_tools` or `disabled_tools` on an app gives a gap, and the report's entries and risks match the file without it.
- [tests/catalog/test_unlisted_settings.py](../tests/catalog/test_unlisted_settings.py): `writable_roots`, `exclude_slash_tmp`, `exclude_tmpdir_env_var`, `open_world_enabled` or `approvals_reviewer`, set to a valid or invalid value, gives no mention of that setting and no gap from it.
- [tests/catalog/test_unlisted_settings.py](../tests/catalog/test_unlisted_settings.py): `default_permissions` gives no entry of its own.
- [tests/catalog/test_unlisted_settings.py](../tests/catalog/test_unlisted_settings.py): A granular `approval_policy`, complete, partial or with an invalid category value, gives no entry and exactly the gap `approval_policy has a known but unhandled value; its behavior is not evaluated.`
- [tests/catalog/test_symlinks.py](../tests/catalog/test_symlinks.py): Symlinked explicit and default configuration and rules inputs each give only a read gap.
- [tests/catalog/test_symlinks.py](../tests/catalog/test_symlinks.py): Regular explicit and default configuration and rules files are still read.
- [tests/catalog/test_hooks_json.py](../tests/catalog/test_hooks_json.py): In a run with no file arguments, a `hooks.json` file in the Codex home gives a gap naming that file, and the run exits `2`.
- [tests/catalog/test_hooks_json.py](../tests/catalog/test_hooks_json.py): A Codex home without a `hooks.json` file gives no such gap.

## [risk_trace] Each reported risk identifies its configured condition and the reported incidents behind its rule.
- [tests/risk_trace/test_rules.py](../tests/risk_trace/test_rules.py): Harness-neutral facts produce pinned rule IDs and incident citations.
- [tests/risk_trace/test_rules.py](../tests/risk_trace/test_rules.py): Every rule cites committed incident entries with source links, harness, event and enabling condition, and the incident catalog has a catalog-level reported-not-verified statement.
- [tests/risk_trace/test_report.py](../tests/risk_trace/test_report.py): CLI risk output associates each matched rule with the independently expected configuration entry.
- [tests/risk_trace/test_report.py](../tests/risk_trace/test_report.py): Both CLI output formats mark their incident citations as reported, not verified.
- [tests/risk_trace/test_report.py](../tests/risk_trace/test_report.py): A missing incident citation makes the CLI return status 2 with an inspection gap while preserving the configured catalog, risk attribution and remaining citation links.
- [tests/risk_trace/test_conditions.py](../tests/risk_trace/test_conditions.py): Command, tool and sandbox risks stay silent when their configured conditions do not apply.
- [tests/risk_trace/test_hooks.py](../tests/risk_trace/test_hooks.py): A hook event with a `type = "command"` handler whose command is not empty reports `configured_program`, whatever its matcher, options or `hooks.state` entry says.
- [tests/risk_trace/test_hooks.py](../tests/risk_trace/test_hooks.py): A hook event whose handlers are only `prompt`, `agent` or `mcp_tool`, or have an empty command, reports no `configured_program`.
- [tests/environment_inheritance/test_policy.py](../tests/environment_inheritance/test_policy.py): The environment finding matches only supported `inherit = "all"`, regardless of the name-filter setting.
- [tests/risk_trace/test_self_described_tools.py](../tests/risk_trace/test_self_described_tools.py): Hint-based approval risk follows source-documented defaults and overrides only for configured enabled connections and tools.
- [tests/risk_trace/test_single_attribution.py](../tests/risk_trace/test_single_attribution.py): A tool-approval risk inherited by a server's or app's tools appears once, on that server or app.
- [tests/risk_trace/test_single_attribution.py](../tests/risk_trace/test_single_attribution.py): A tool-approval risk set by a tool's own mode appears once, on that tool.
- [tests/risk_trace/test_single_attribution.py](../tests/risk_trace/test_single_attribution.py): `apps._default` settings produce tool risks only on enabled named apps that inherit them, never on the template itself.
- [tests/risk_trace/test_destructive_tools.py](../tests/risk_trace/test_destructive_tools.py): An enabled app that sets neither `default_tools_enabled` nor `destructive_enabled`, under an absent `apps._default` or an `apps._default` table without `destructive_enabled`, reports `destructive_tools` and says it comes from Codex's default.
- [tests/risk_trace/test_destructive_tools.py](../tests/risk_trace/test_destructive_tools.py): With `default_tools_enabled` unset, the `destructive_tools` risk says whether `destructive_enabled = true` comes from the app or `apps._default`.
- [tests/risk_trace/test_destructive_tools.py](../tests/risk_trace/test_destructive_tools.py): An app with `default_tools_enabled = true` reports `destructive_tools` naming that setting, whatever `destructive_enabled` says, and is not described as having destructive tools disabled.
- [tests/risk_trace/test_destructive_tools.py](../tests/risk_trace/test_destructive_tools.py): A tool with `enabled = true` under an enabled app reports `destructive_tools` on that tool, whatever the app's settings say.
- [tests/risk_trace/test_destructive_tools.py](../tests/risk_trace/test_destructive_tools.py): No `destructive_tools` is reported for a disabled app, whatever its tools set, or, when none of its tools sets `enabled = true`, for an app whose `default_tools_enabled` is `false` or whose `destructive_enabled` is `false` with `default_tools_enabled` unset.

## [shareable] The code produces a repeatable report that withholds private configuration values, shows configuration names as written for review before sharing, and does not change the inspected setup.
- [tests/shareable/test_report.py](../tests/shareable/test_report.py): Running the report twice on the same files gives the same output in both formats (Markdown and JSON).
- [tests/shareable/test_report.py](../tests/shareable/test_report.py): If no default configuration file is found, the report does not show the folder it looked in.
- [tests/shareable/test_rules_file.py](../tests/shareable/test_rules_file.py): No word of a saved approval appears in either format, except a first word on the program list in the saved-approval contract.
- [tests/shareable/test_rules_file.py](../tests/shareable/test_rules_file.py): A rules line with an invalid escape, such as `\q`, is reported as an inspection gap without its text or the raw error.
- [tests/shareable/test_read_only_source.py](../tests/shareable/test_read_only_source.py): The diagnostic's code has no way to write files, start programs, open connections or run input as code.
- [tests/shareable/test_report.py](../tests/shareable/test_report.py): Private configuration values, such as commands, addresses, tokens and environment values, appear in neither format.
- [tests/shareable/test_report.py](../tests/shareable/test_report.py): When input has a gap, the report shows neither its private text nor raw error messages.
- [tests/shareable/test_report.py](../tests/shareable/test_report.py): A configuration name such as `acme-merger` is shown as written in both formats.
- [tests/shareable/test_report.py](../tests/shareable/test_report.py): In both formats, the scope says configuration names are shown as written and should be reviewed before sharing.
- [tests/shareable/test_report.py](../tests/shareable/test_report.py): When two files are selected, the scope in both formats says they are independent snapshots and that effective permissions are not tested.
- [tests/shareable/test_report.py](../tests/shareable/test_report.py): When two files are selected, both formats list each file's settings separately.
- [tests/shareable/test_inspected_setup.py](../tests/shareable/test_inspected_setup.py): Running the report leaves each file you select unchanged, including its permissions and modification time.
- [tests/shareable/test_inspected_setup.py](../tests/shareable/test_inspected_setup.py): When the stay-safe checkout is outside the home and working directories, running the report adds no files to either.
- [tests/shareable/test_size_limit.py](../tests/shareable/test_size_limit.py): A configuration or rules input of exactly 1 MiB is assessed in full.
- [tests/shareable/test_size_limit.py](../tests/shareable/test_size_limit.py): An input one byte over 1 MiB gives only the size gap, even when it starts with valid settings.
