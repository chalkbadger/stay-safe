# stay-safe claims

## [see_every_connection_and_setting] I see supported settings and saved approvals from my files, with defaults identified.
Issue: https://github.com/chalkbadger/stay-safe/issues/13
Tests: [tests/see_every_connection_and_setting/](../tests/see_every_connection_and_setting/)

- I inspect known settings and see the expected entries and findings. `test_config.py::test_known_configuration_has_exact_named_catalog_and_risks`
- I turn Apps off in one file and see why its named apps give no warnings, while another file keeps its own warnings. `test_config.py::test_named_apps_respect_the_apps_switch_in_each_file`
- I inspect several files and each keeps its own settings and identities. `test_config.py::test_files_remain_independent_and_identity_preserves_dotted_name`
- I follow the saved scanner example and see the flagged server and its default approval for the configuration I selected. `test_saved_scan_example.py::test_published_example_pairs_the_flag_with_the_selected_snapshot`
- I have no default config file and see the assessed defaults and remaining gaps. `test_defaults.py::test_both_formats_report_cited_defaults_and_retained_gaps`
- On Unix, an invalid UTF-8 `CODEX_HOME` gives me findings from the files labeled `~/.codex`. `test_home.py::test_non_unicode_override_reads_and_labels_the_default_codex_files`
- A valid UTF-8 override selects the original Unix directory even when Python uses an ASCII filesystem codec. `test_home.py::test_valid_utf8_override_keeps_its_original_filesystem_path`
- Given Windows environment strings, the home lookup selects the default for an unpaired surrogate and the named directory for a valid pair. `test_home.py::test_windows_home_lookup_accepts_paired_surrogates_and_ignores_unpaired_ones`
- With only a Claude Code home, an invalid UTF-8 `CODEX_HOME` leaves the default report on Claude Code. `test_home.py::test_non_unicode_override_does_not_select_codex_in_a_claude_only_home`
- I inspect saved approvals and see each supported record identified separately. `test_saved_rules.py::test_saved_lines_keep_line_numbers_part_counts_and_broad_labels`
- I see my saved approval and get the extra-file warning for a sibling rules file, while a sibling directory with the same name adds no warning. `test_other_rules_files.py::test_rules_named_directory_adds_no_gap_and_the_saved_approval_stays_visible`
- I see my saved approval beside a file named `.rules` and get the extra-file warning when I rename it to `team.rules`. `test_other_rules_files.py::test_only_a_rules_extension_adds_a_gap`
- Links and pipes beside my saved approval leave its report unchanged. `test_other_rules_files.py::test_symlinks_and_pipes_add_no_rules_gap_and_preserve_the_approval`
- I see that a rules entry could not be checked and can still review my saved approval. `test_other_rules_files.py::test_an_uninspectable_sibling_reports_an_incomplete_check_and_preserves_the_approval`
- I omit the workspace while allowing commands to write to extra folders and see the missing workspace under "Not checked" with the folder paths withheld. `test_unlisted_settings.py::test_active_writable_roots_give_a_gap_and_no_entry_or_risk`
- I see on the ChatGPT Apps connection whether apps my file doesn't name are off and where their `destructive_enabled` comes from. `test_chatgpt_apps.py::test_chatgpt_apps_connection_says_whether_apps_not_named_can_change_data`
- My Codex folder has skills in `skills` and an `environments.toml` file, and I see each under "Not checked" without their contents. `test_skills_and_environments.py::test_skills_and_environments_toml_each_give_their_own_gap`
- My Codex folder reaches a skill folder by a short route and by a longer link, and I still see the skills under "Not checked". `test_skills_and_environments.py::test_a_skill_in_the_skills_folder_gives_the_gap_and_exits_2`
- My Codex folder has an `environments.toml` that is a folder, and I see that under "Not checked". `test_skills_and_environments.py::test_environments_toml_that_is_not_a_file_gives_its_own_gap`
- My skills folder is reached through a link I can't open, and I see that stay-safe could not check it. `test_skills_and_environments.py::test_permission_error_on_a_linked_skills_folder_reports_failure`
- I see which named App has an invalid `open_world_enabled` boolean, and I can still review the other App's configured tools. `test_named_app_validation.py::test_invalid_open_world_flag_names_the_app_and_preserves_its_sibling`
- When I quote an App boolean, both the load error and the fix tell me to write the boolean without quotes. `test_named_app_validation.py::test_markdown_explains_how_to_correct_a_quoted_boolean`
- A malformed tool flag in a named App or its default template tells me Codex cannot load the file, and I can still review another App's configured settings. `test_named_app_validation.py::test_both_flags_reject_the_file_and_preserve_independent_app_settings`
- I see why a named App is off alongside its App flag validation error. `test_named_app_validation.py::test_invalid_flag_on_a_disabled_app_keeps_the_off_reason_and_only_the_validation_gap`
- I give a named App an invalid tool setting, and both reports name the field and drop the affected App's tool risks while preserving a valid sibling App's configured findings. `test_named_app_validation.py::test_app_tool_load_errors_name_the_field_in_both_formats`
- I set a tool flag to an integer on an App or its tool and see a boolean load error. `test_named_app_validation.py::test_app_and_tool_flags_reject_integer_zero_and_one`
- I set any supported approval mode on an App or its tool and see the selected mode in the catalog. `test_named_app_validation.py::test_app_and_tool_accept_each_codex_approval_mode`
- I give a tool with a withheld name an invalid setting and see the load error or the configured off reason on the other tools in its App. `test_named_app_validation.py::test_withheld_invalid_tool_marks_all_public_tools_unloadable_unless_apps_are_off`
- I give the default template an invalid approval mode and see the error on the template alongside a named App's explicit override. `test_named_app_validation.py::test_invalid_default_mode_is_attributed_to_its_declaration_and_an_independent_app_can_override_it`
- I see a disabled App's malformed tool setting even when the report withholds the tool's name. `test_named_app_validation.py::test_disabled_app_reports_a_malformed_setting_when_its_tool_name_is_withheld`
- I give `apps._default` an invalid value and see that the ChatGPT Apps connection says unknown for apps my file doesn't name, next to the invalid-value gap. `test_chatgpt_apps.py::test_invalid_template_leaves_apps_not_named_unknown_and_keeps_its_gap`
- I set each Claude Code permission mode and see it listed, with `auto` under "Not checked". `test_claude_settings.py::test_each_permission_mode_is_listed_and_only_bypass_runs_without_asking`
- I leave Claude Code's permission mode out or give it an invalid value and see that under "Not checked", not a guessed mode. `test_claude_settings.py::test_absent_and_invalid_modes_are_gaps_not_guesses`
- When I set plan mode only in my shared project settings, I see that mode in discovery without a missing-mode warning. `test_claude_settings.py::test_project_mode_resolves_the_missing_mode_only_during_discovery`
- When I leave the permission mode unset in my Claude settings, I see how to set it. `test_claude_settings.py::test_missing_mode_advice_offers_an_edit_when_no_mode_is_set`
- When I run discovery without a user settings file or a project override, I see why the startup mode is unknown and that I can create the user file if I want one. `test_claude_settings.py::test_absent_discovered_user_file_gets_optional_creation_advice`
- When I set a shared project mode and have a project-local settings file, I see the configured mode and a warning that the unread file could override it. `test_claude_settings.py::test_discovery_flags_the_uninspected_project_local_file_above_the_read_mode`
- I allow shell commands and web fetches in Claude Code and see each rule and the sandbox setting, without the rules' contents. `test_claude_settings.py::test_allow_rules_for_shell_commands_and_web_fetches`
- I add Claude Code ask or deny rules and settings stay-safe doesn't read, and see them under "Not checked" without their values. `test_claude_settings.py::test_ask_and_deny_rules_and_uncovered_settings_are_gaps`
- My Claude Code settings file is invalid, a symlink or missing, and I see that under "Not checked". `test_claude_settings.py::test_unreadable_files_give_a_gap_and_no_entries`
- I see which Claude Code files were read even when every field in a parsed file is invalid. `test_claude_settings.py::test_read_summary_counts_parsed_files_even_when_all_fields_are_invalid`
- I supply a malformed Claude permission or sandbox field and see the field named as a gap. `test_claude_settings.py::test_malformed_permission_lists_and_sandbox_fields_name_the_field`
- When I put a non-text value in a Claude allow list, I see its rule number and the findings for valid rules. `test_claude_settings.py::test_allow_list_reports_non_text_positions_and_keeps_valid_rules`
- When I have several malformed rules in a Claude allow list, I see their positions in order and one repair step per affected file. `test_claude_settings.py::test_malformed_allow_rules_have_ordered_positions_and_one_repair_per_file`
- When I turn on sandboxing, I see whether the file sets automatic Bash approval or leaves it to a version-dependent default. `test_claude_settings.py::test_sandbox_approval_is_version_dependent_only_when_enabled_and_unset`
- I configure only an ask rule and see that its matches were not checked. `test_claude_settings.py::test_ask_only_rules_name_the_unchecked_list_without_a_finding`
- I set a Claude Code command hook on any event in the work loop and see it listed without its command. `test_claude_programs.py::test_a_command_hook_on_any_event_is_listed_with_its_command_withheld`
- I add HTTP or MCP tool hooks and see each kind in its own entry, listed by event and position: the HTTP hook as network access with its address withheld, the MCP tool hook with its server and tool withheld. `test_claude_programs.py::test_http_and_mcp_hooks_are_labelled_by_kind_and_event`
- I set an `if` rule, an exec-form hook or a misspelled event, and see the hook listed as not running, the `args` noted, or the event named as a gap with its name withheld. `test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps`
- I see hooks from the project's Claude Code settings marked as project settings, with the mode left to my other settings. `test_claude_programs.py::test_project_settings_mark_hooks_and_take_the_mode_from_other_files`
- I set `disableAllHooks` and see my hooks listed as turned off in that file. `test_claude_programs.py::test_disable_all_hooks_turns_off_hooks_in_the_same_file`
- I supply a malformed Claude Code hook and see it named as a gap. `test_claude_programs.py::test_malformed_hooks_name_the_field`
- I run stay-safe in a project folder and see its `.claude/settings.json` read once beside my user settings. `test_claude_programs.py::test_discovery_reads_the_project_file_in_the_current_folder_once`
- When I set `apiKeyHelper`, I see the setting in the catalog. The command stays private. `test_claude_api_key_helper.py::test_api_key_helper_is_listed_with_its_command_withheld`
- When I leave `apiKeyHelper` blank or give it a value other than text, I see why stay-safe flagged it. `test_claude_api_key_helper.py::test_malformed_api_key_helper_names_the_setting`
- When I set an AWS, GCP or telemetry helper command, I see the setting in the catalog. The command stays private. `test_claude_cloud_helpers.py::test_each_helper_is_listed_with_its_command_withheld`
- When I leave a helper blank or give it a value other than text, I see which setting needs attention and how to fix it. `test_claude_cloud_helpers.py::test_invalid_helper_value_names_the_setting`
- When I set `fileSuggestion`, I see it in the catalog. The command stays private. `test_claude_file_suggestion.py::test_file_suggestion_is_listed_with_its_command_withheld`
- When I give `fileSuggestion` an invalid command, I see which setting needs attention. `test_claude_file_suggestion.py::test_malformed_file_suggestion_names_the_setting`
- When I set `processWrapper` in my user settings, I see the launcher listed with the command text withheld. When I set `processWrapper` in my project settings, I see that Claude Code ignores it. `test_claude_process_wrapper.py::test_process_wrapper_is_listed_with_its_command_withheld`
- When I give `processWrapper` a blank command or a value other than text, I see why it needs attention. `test_claude_process_wrapper.py::test_malformed_process_wrapper_names_the_setting`
- When I set `sshHostCommands` in my user settings, I see `sshHostCommands` listed with the command text withheld. When I set `sshHostCommands` in my project settings, I see that Claude Desktop ignores it. `test_claude_ssh_host_commands.py::test_ssh_host_commands_is_listed_with_its_command_withheld`
- When a connection in `sshHostCommands` is missing a required field, I see the connection number and the field to fix. `test_claude_ssh_host_commands.py::test_malformed_ssh_host_commands_names_the_setting`
- When two SSH connections share an ID or a connection has an invalid ID or display name, I see which connections to fix by number. `test_claude_ssh_host_commands.py::test_invalid_and_duplicate_connection_fields_are_reported_by_position`
- When I set `statusLine`, I see it in the catalog. The command stays private. `test_claude_status_line.py::test_status_line_is_listed_with_its_command_withheld`
- When I give `statusLine` an invalid command, I see which setting needs attention. `test_claude_status_line.py::test_malformed_status_line_names_the_setting`
- I run in a project whose `.claude` folder can't be checked and see it named as a gap. `test_claude_programs.py::test_unreadable_project_folder_is_a_named_gap`

## [explain_profile_settings] I can tell when a profile setting in my file would stop Codex from loading it and when that depends on how I start Codex.
Issue: https://github.com/chalkbadger/stay-safe/issues/21
Tests: [tests/explain_profile_settings/](../tests/explain_profile_settings/)

- I see why the old selector stops loading or when a named table conflicts with startup selection. `test_profiles.py::test_selector_and_named_tables_report_different_loading_conditions`
- I inspect a project file with the old selector and see how Codex treats project configuration. `test_profiles.py::test_project_file_explains_why_its_selector_can_be_ignored`
- I can check a separate profile file for settings that could override my main config. `test_profiles.py::test_migrated_profile_can_be_inspected_separately_from_the_main_config`
- When my file sets `profile` and a `profiles` value that isn't a table, I see both under "Not checked". `test_profiles.py::test_selector_does_not_hide_a_malformed_profiles_value`
- I inspect two files and see each profile message and finding attached to its own file. `test_profiles.py::test_each_snapshot_keeps_its_own_profile_message_and_settings`

## [understand_inspection_limits] I can tell what the report establishes and what needs further checking.
Issue: https://github.com/chalkbadger/stay-safe/issues/97
Tests: [tests/understand_inspection_limits/](../tests/understand_inspection_limits/)

- I pass a cleared file to `--rules` and the introduction names it and confirms it contains no saved approvals. `test_scope.py::test_selected_rules_file_is_named_when_it_has_no_saved_approvals`
- I follow the report's scope link and see its limits on live connections, effective permissions and other unverified behavior. `test_scope.py::test_the_full_scope_holds_every_scope_line`
- When I review an enabled named App, I see the same tool findings whether its account map is absent or empty. When the map is populated or malformed, I see an inspection gap that withholds account identifiers. `test_account_links.py::test_only_an_empty_account_map_clears_the_account_gap`
- I supply an unreadable file beside a readable one and see the failure without losing valid findings. `test_selected_config_failures.py::test_each_failure_has_a_distinct_private_safe_reason_and_action_in_both_formats`
- I get an incomplete report and an explanation of exit status 2. `test_status.py::test_reports_with_gaps_explain_exit_two_on_stderr_only`
- The report warns me about the server's configured command whether I set values in `env` or list variable names in `env_vars`. It asks me to check for credentials only when I write the values directly in `env`. `test_inline_mcp.py::test_inline_env_and_reference_control_keep_the_program_finding`
- If two files configure the same server, each reminder tells me which file, server and table to check. The report lists each table once per file, even when it contains several entries. `test_inline_mcp.py::test_each_populated_field_names_its_snapshot_and_server_once`
- The report skips the credential reminder if I disable the server, leave the table empty or refer to environment variables by name. It also skips the reminder when I use a setting Codex rejects for that connection, such as `http_headers` on a stdio server. `test_inline_mcp.py::test_only_enabled_compatible_populated_tables_get_the_credentials_advice`
- If one MCP server has an invalid tool setting, the report explains the error and asks me to check only the other server's inline environment variables for credentials. `test_inline_mcp.py::test_rejected_tool_settings_keep_their_diagnostic_without_credentials_advice`
- If `env` or `http_headers` has the wrong type, the report names the setting and tells me Codex expects a table of strings. It also warns me about the command configured for the other server. `test_inline_mcp.py::test_rejected_inline_maps_keep_the_other_servers_finding`
- I give a stdio server an HTTP header helper and see why Codex rejects the setting and how to fix it. `test_status.py::test_stdio_header_helper_names_the_rejected_setting`
- I see which server's static HTTP headers prevent Codex from loading its configuration. `test_status.py::test_static_http_headers_require_an_http_server`
- I see which HTTP authentication setting prevents a stdio MCP server from loading. `test_status.py::test_stdio_rejects_http_authentication_settings_by_presence`
- I see why Codex rejects a literal bearer token on either MCP transport. `test_status.py::test_literal_mcp_bearer_token_is_rejected_on_both_transports`
- I see which AWS credential commands were left unchecked even when the provider is selected elsewhere. `test_status.py::test_aws_credentials_name_each_unchecked_command`
- When I set a gateway credential command or a telemetry header helper, I see each one under "Not checked". `test_status.py::test_gateway_and_otel_helpers_name_unchecked_commands`
- I choose an AI reviewer for an App tool, and "Not checked" names the setting and explains that a policy can require a different reviewer. `test_status.py::test_app_tool_ai_reviewer_is_named_and_explains_policy_limits`
- I let automatic review decide an app's tool calls and see that reviewer under "Not checked", while `user` or no reviewer stays clean. `test_status.py::test_app_auto_reviewer_is_named_as_unchecked`
- I set automatic review on `apps._default` and on a named App, follow the advice and remove only the App's reviewer, and run again. The default reviewer is still under "Not checked", the run still exits 2, and the advice says the App can still inherit automatic review from `apps._default`. `test_status.py::test_removing_an_app_reviewer_can_leave_the_default_reviewer_in_place`
- When I check Claude permissions, I see that discovery checks user and project settings together and `--config` checks each file separately. `test_scope.py::test_permission_scope_distinguishes_discovery_from_explicit_files`

## [check_workspace_settings] I name my Codex workspace and see when my settings grant commands write access to its project settings directory.
Issue: https://github.com/chalkbadger/stay-safe/issues/35
Tests: [tests/check_workspace_settings/](../tests/check_workspace_settings/)

- I list the project settings directory twice and see one finding tied to its setting with the other effects of extra folders still unchecked. `test_workspace.py::test_direct_grant_warns_once_and_keeps_the_unchecked_effects_visible`
- I spell the root with my home directory or parent components and see a warning only when Codex's path names the project settings directory. `test_workspace.py::test_equivalent_home_and_parent_spellings_identify_only_direct_grants`
- I list a home-relative folder without an absolute home path and see which comparison is missing while an independent direct grant still gives its warning. `test_workspace.py::test_home_relative_root_with_unknown_home_keeps_independent_direct_grants`
- I select a symlink or file as the workspace and see the missing project comparison when my settings list active roots. `test_workspace.py::test_unusable_workspace_names_the_gap_even_with_a_differently_spelled_root`
- I select two workspaces and see a usage error that withholds both paths. `test_workspace.py::test_repeated_workspace_is_rejected_without_disclosing_either_directory`
- I list extra writable folders and see that they may reach outside the workspace while their paths stay private. `test_workspace.py::test_extra_folder_gap_explains_outside_access_and_withheld_paths`
- I remove the direct grant and the finding disappears while the other listed folders still need review. `test_workspace.py::test_removing_direct_grant_leaves_parent_sibling_lookalike_and_narrower_roots_without_a_warning`
- I select two settings files and see a finding only on the file that both selects workspace writes and lists the directory. `test_workspace.py::test_mode_and_roots_must_appear_in_the_same_selected_snapshot`
- I use empty, inactive or invalid roots or select a profile and see no warning from the legacy list, with unsupported inputs still named. `test_workspace.py::test_inactive_empty_invalid_and_profile_cases`
- I omit the workspace or supply an unresolved alias and see the missing comparison in the report. `test_workspace.py::test_missing_workspace_and_unresolved_aliases_name_the_boundary`
- I list the exact project settings path through a directory symlink and see the unresolved project path named without a write warning. `test_workspace.py::test_direct_grant_through_a_target_or_workspace_symlink_names_the_unresolved_path`
- I select a workspace whose settings directory is my Codex home and see why the project check does not apply. `test_workspace.py::test_user_codex_home_is_outside_the_project_settings_check`
- I spell the Codex home path differently and see the project warning only when it identifies a different directory. `test_workspace.py::test_different_home_spellings_use_directory_identity`
- I allow writes to a project settings directory that does not yet exist and see a finding only when I can distinguish it from my Codex home. `test_workspace.py::test_missing_settings_directory_preserves_the_existing_parent_identity`
- I check normally discovered settings with a workspace and see its finding without opening or listing project contents. `test_workspace.py::test_workspace_compares_discovered_settings_without_opening_project_contents`

## [each_risk_shows_its_cause] Each warning identifies the setting and evidence behind it.
Issue: https://github.com/chalkbadger/stay-safe/issues/13
Tests: [tests/each_risk_shows_its_cause/](../tests/each_risk_shows_its_cause/)

- When I remove the reported hook from my cloud checkout, I see its finding disappear while the other project settings and the cloud permission-mode explanation remain. `test_claude_hosted.py::test_cloud_discovery_identifies_the_project_hook_and_its_removal`
- When my shell environment policy includes fields stay-safe doesn't read, I see the starting inheritance and name-filter settings. The report tells me which part remains unchecked. Private variable names and values stay out of the report. `test_environment.py::test_extra_fields_preserve_the_starting_policy_and_leave_the_final_environment_unknown`
- I see the expected warnings tied to their settings and reported incidents. `test_report.py::test_cli_risks_have_expected_entries_incidents_and_status_in_both_formats`
- I turn the sandbox off and see that commands could change Codex's own configuration, saved approvals and instructions. `test_conditions.py::test_sandbox_off_explains_changes_to_settings_saved_approvals_and_instructions`
- I change command or sandbox settings and get warnings only when their conditions apply. `test_conditions.py::test_command_prompt_and_filesystem_rules_have_independent_positive_and_negative_cases`
- I set a hook whose only command is its Windows command and see that it can start a program. `test_hooks.py::test_windows_command_alone_reports_program`
- I combine `danger-full-access` with `on-request` or `never` and see that ordinary commands, or MCP and app tool calls, can run without asking. `test_conditions.py::test_full_access_lets_on_request_commands_and_never_tool_calls_run_without_asking`
- I lose an incident citation and see the gap while the findings remain. `test_report.py::test_cli_reports_missing_incident_citation_and_preserves_safe_data`
- I set an approval mode or `destructive_enabled = true` in `apps._default` and see its risk once, on the template, for apps my file doesn't name. `test_single_attribution.py::test_app_template_approval_applies_to_unnamed_apps_and_inherited_risks_to_enabled_named_apps`
- I set Claude Code's `bypassPermissions`, or allow every shell command or web fetch, and see each warning tied to its setting and incidents. `test_claude_risks.py::test_each_claude_code_warning_names_its_rule_setting_and_incidents`
- I see which Claude Code versions and file scopes limit the bypass setting in both JSON and Markdown. `test_claude_risks.py::test_bypass_finding_explains_file_scope_and_version_in_json_and_markdown`
- I see competing ask or deny rules beside the allowance in the overview, details and JSON. `test_claude_risks.py::test_competing_permission_rules_are_visible_on_each_affected_finding`
- When I use discovery and another Claude settings file has a competing rule, I see that file named beside the allowance it could affect. `test_claude_risks.py::test_discovered_allowance_names_competing_rules_in_the_other_file`
- When I mix valid and malformed entries in an ask or deny list, I still see that a valid rule could override an allowance. `test_claude_risks.py::test_malformed_ask_and_deny_entries_keep_valid_competitors_visible`
- A project's `.claude/settings.json` holds a hook and I see a program finding tied to that file, with the command withheld. `test_claude_program_risks.py::test_project_only_hook_is_reported_from_the_project_file_with_its_command_withheld`
- The same hook in my user settings gives the finding tied to my user file. `test_claude_program_risks.py::test_the_same_hook_in_user_settings_is_tied_to_the_user_file`
- I add a hook on `PreToolUse` and the finding says it can approve tool calls and change what they do. `test_claude_program_risks.py::test_a_hook_that_can_approve_tool_calls_says_so_in_the_finding`
- A project's HTTP hook gives a network finding with advice and its address withheld. `test_claude_program_risks.py::test_an_http_hook_is_a_network_finding_with_its_address_withheld`
- I have no Claude Code or Codex folder and a plain run shows one Claude Code report with the project's hook, no gaps and exit 0. `test_claude_program_risks.py::test_a_project_hook_is_reported_without_a_claude_home`
- With no agent folders and no project file, a plain run still falls back to Codex; with a Codex folder, both reports appear. `test_claude_program_risks.py::test_without_agent_homes_or_a_project_file_the_codex_fallback_still_runs`
- A hook whose `type` is a list or an object is a named gap, and the valid hook beside it is still reported. `test_claude_program_risks.py::test_a_handler_with_a_list_or_object_type_is_a_gap_beside_the_valid_hook`
- My user settings define a command hook and set `disableAllHooks` to `true`, and the project sets it to `false`. I see one Claude Code report with one program finding from my user file, no gaps, exit 0 and empty stderr. My user file's `disableAllHooks` is listed as overridden by the project file. `test_claude_program_risks.py::test_a_project_false_reenables_a_user_hook`
- My user settings define a command hook and the project sets `disableAllHooks` to `true`. I see the hook still listed from my user file, marked as turned off by the project file, with no active finding. One gap says `.claude/settings.local.json`, managed settings and `--settings` weren't read and could turn it back on. Exit 2, and stderr has only the incomplete-inspection line. `test_claude_program_risks.py::test_a_project_true_disables_a_user_hook_and_names_unread_overrides`
- The project sets `disableAllHooks` to `"yes"` and my user file sets `true` with a command hook. I see one Claude Code report with the user hook as an active finding from my user file. The only gap is the invalid project value, exit 2. `test_claude_program_risks.py::test_an_invalid_project_flag_is_a_gap_and_the_hooks_still_count`
- A `PreToolUse` command hook with `async` or `asyncRewake` set to `true` gives one program finding that says it runs in the background and can't block, approve or rewrite the call, with no gaps and exit 0. A synchronous one says it can approve and change tool calls. `test_claude_program_risks.py::test_a_background_pre_tool_use_command_cannot_decide`
- A prompt or agent hook on `PreToolUse` or `PermissionRequest` gives one Claude Code report with no program or network finding, no gaps and exit 0, and the catalog names its kind, event and effect. `test_claude_program_risks.py::test_prompt_and_agent_hooks_on_decision_events_state_their_effect`
- When I configure an HTTP hook on `SessionStart` or `Setup`, I see the hook listed with the note that Claude Code skips it on that event, and I see no network finding and no gap. `test_claude_hook_pairs.py::test_an_http_hook_on_session_start_keeps_its_place_without_a_network_finding`
- When I check each of the 34 events with each of the five hook types, I see a skip note, and no finding, gap or file-reading claim, for exactly the pairs the pinned table doesn't support, and the applicable program finding, network finding or MCP gap for each supported pair. `test_claude_hook_pairs.py::test_each_event_and_type_pair_is_checked_against_the_pinned_table`
- When I configure a supported HTTP hook beside an unsupported one, I still see a network finding for the supported hook only. `test_claude_hook_pairs.py::test_a_supported_http_hook_keeps_its_finding_beside_an_unsupported_one`
- When I configure a command hook on `PreSkillShellCommand`, with or without an `if` filter, I see the hook listed with its command withheld, a note that the event needs Claude Code v2.1.332 or later, and no undocumented-event gap. `test_claude_hook_pairs.py::test_a_command_hook_on_pre_skill_shell_command_is_recognized_with_its_version_and_filter`
- When I configure a prompt or agent hook on `PreSkillShellCommand` and hooks are enabled, I see that Claude Code can't run it and blocks each injected shell command it matches. `test_claude_hook_pairs.py::test_prompt_and_agent_hooks_on_pre_skill_shell_command_say_they_block_matching_commands`
- When I configure a prompt or agent hook on `PreSkillShellCommand` and set `disableAllHooks` to `true`, in the same file or in a project file that overrides my user hook, I see the hook and its version note, and I don't see that it blocks commands. `test_claude_hook_pairs.py::test_a_disabled_prompt_or_agent_skill_hook_keeps_its_version_note_and_drops_the_blocking_effect`, `test_claude_hook_pairs.py::test_a_project_setting_that_disables_a_user_skill_hook_drops_the_blocking_effect`
- Files passed with `--config` keep their own `disableAllHooks`. `test_claude_program_risks.py::test_explicit_files_keep_their_own_disable_flag`
- An HTTP hook's finding says when `allowedHttpHookUrls` is set and its match wasn't checked. `test_claude_program_risks.py::test_an_http_hook_names_the_allowlist_it_did_not_check`
- An MCP tool hook is a gap only while it can run; one that `disableAllHooks` turns off is listed as off. `test_claude_program_risks.py::test_an_mcp_tool_hook_is_a_gap_only_while_it_can_run`
- A hook whose `if` rule means it never runs gives no finding or gap, even when another file sets `disableAllHooks`. `test_claude_program_risks.py::test_hooks_that_never_run_give_no_finding_or_gap`
- With two command hooks in one file, I follow the advice to remove one and rerun stay-safe. The other hook is still reported, and the removed one is gone from the catalog and the finding. `test_claude_program_risks.py::test_removing_one_of_two_command_hooks_keeps_the_other`
- My user settings turn hooks off and the project turns them back on. Setting `disableAllHooks` to `true` again in my user file leaves the finding in place, because the project file still wins. Changing the project file removes it. `test_claude_program_risks.py::test_turning_hooks_off_in_user_settings_does_not_override_the_project`
- An exec-form hook's Check tells me to look at its `args` as well as its `command`. `test_claude_program_risks.py::test_an_exec_form_hook_points_to_its_args`
- When my project file defines an `apiKeyHelper` command, I see a finding that names the file and withholds the command. `test_claude_api_key_helper_risk.py::test_api_key_helper_finding_names_its_file_and_withholds_the_command`
- When my user and project files both define an `apiKeyHelper` command, I see both settings in the catalog and one finding for the project file. When I remove the project setting, I see the finding for my user file. When I select both files with `--config`, I see a finding for each. `test_claude_api_key_helper_risk.py::test_discovery_reports_the_project_helper_and_falls_back_to_the_user_helper`
- When my `apiKeyHelper` value is blank or has the wrong type, I see how to fix or remove the setting. `test_claude_api_key_helper_risk.py::test_malformed_helper_explains_how_to_fix_it`
- When my project configures a helper, I see which file sets it and when Claude Code can run it. The command stays private. `test_claude_cloud_helpers_risk.py::test_each_project_helper_names_its_file_and_withholds_the_command`
- When both discovered files set the same helper, I see the user setting marked as overridden and a finding for the project setting. Files selected with `--config` keep separate findings. `test_claude_cloud_helpers_risk.py::test_project_helper_overrides_user_helper_only_during_discovery`
- When both discovered files set `fileSuggestion`, I see both settings and one finding for the project file. When I remove the project setting, I see the user finding. Either finding explains workspace trust. When I select both files with `--config`, I see a finding for each. `test_claude_file_suggestion_risk.py::test_precedence_fallback_trust_and_independent_files`
- When my project sets `disableAllHooks` to `true`, I see which file set it and where a higher-priority setting could still allow my `fileSuggestion` command to run. When I change the project setting to `false`, I see the finding again. `test_claude_file_suggestion_risk.py::test_a_project_disable_all_hooks_turns_off_a_user_file_suggestion`
- When an SSH command uses an ID already listed in `sshConfigs` in the same file, I see which connection needs a unique ID. `test_claude_ssh_host_commands_risk.py::test_ssh_command_id_already_used_in_ssh_configs_names_the_connection`
- When one SSH connection specifies a command and another needs repair, I see which connection to fix and where to check availability. `test_claude_ssh_host_commands_risk.py::test_selected_file_reports_a_configured_command_beside_an_invalid_connection`
- When my user settings turn off hooks, I see which setting can block my SSH connection commands. When I turn hooks back on, I see the finding again. `test_claude_ssh_host_commands_risk.py::test_user_hook_switch_changes_the_ssh_command_finding`
- When my project sets `fileSuggestion`, I see where to review or remove its command. `test_claude_file_suggestion_risk.py::test_file_suggestion_finding_names_its_file_and_withholds_the_command`
- When I set `processWrapper` in both my user and project files, I see when the user command can run and why the project setting is ignored. `test_claude_process_wrapper_risk.py::test_process_wrapper_finding_names_its_file_and_withholds_the_command`
- When I set `sshHostCommands` in both my user and project files, I see when the user command can run and why the project setting is ignored. `test_claude_ssh_host_commands_risk.py::test_ssh_host_commands_finding_names_its_file_and_withholds_the_command`
- When both discovered files set `statusLine`, I see both settings and one finding for the project file. When I remove the project setting, I see the user finding. Either finding explains workspace trust. When I select both files with `--config`, I see a finding for each. `test_claude_status_line_risk.py::test_precedence_fallback_trust_and_independent_files`
- When my project sets `disableAllHooks` to `true`, I see which file set it and where a higher-priority setting could still allow my `statusLine` command to run. When I change the project setting to `false`, I see the finding again. `test_claude_status_line_risk.py::test_a_project_disable_all_hooks_turns_off_a_user_status_line`
- When my project sets `statusLine`, I see where to review or remove its command. `test_claude_status_line_risk.py::test_status_line_finding_names_its_file_and_withholds_the_command`

## [findings_say_what_to_do] Each finding explains what is wrong and what I can do.
Issue: https://github.com/chalkbadger/stay-safe/issues/12
Tests: [tests/findings_say_what_to_do/](../tests/findings_say_what_to_do/)

- When I choose between two recognized project startup hooks, I can follow the proposed edit for either one and restore it. `test_startup_hook_choices.py::test_removing_either_startup_hook_preserves_the_other_and_can_be_undone`
- When I scan a different or disabled startup command, I can distinguish it from the two recognized actions. `test_startup_hook_choices.py::test_other_commands_and_disabled_hooks_do_not_get_a_placeholder_or_directory_recommendation`
- I get advice for each finding, including the setting to change and stricter options where supported. `test_what_to_do.py::test_each_finding_gives_lower_friction_then_stricter_option_then_how_to_change_it`
- I see how to check whether Codex used each saved approval when stay-safe skips a line in its file. `test_plain_findings.py::test_unchecked_rules_put_the_startup_check_beside_each_saved_approval`
- I get this startup check only when the same file contains a saved approval and an unchecked line. `test_plain_findings.py::test_startup_check_needs_both_an_approval_and_unchecked_lines_in_its_file`
- I inspect different sandbox settings with `never` and the advice never suggests a weaker sandbox, and says what `on-request` adds and that ordinary commands can still run without asking. `test_what_to_do.py::test_commands_advice_never_loosens_the_configured_sandbox`
- I select a permission profile in one file and can follow the approval finding and sandbox gap advice without replacing it. `test_what_to_do.py::test_profile_in_either_file_preserves_approval_and_gap_advice`
- I see that configured approvals do not establish what Codex will allow. `test_what_to_do.py::test_shared_note_keeps_approval_outcomes_unassessed_for_each_policy`
- I use `danger-full-access` with `on-request` or `never` and the advice tells me to change the sandbox. `test_what_to_do.py::test_full_access_findings_on_the_approval_policy_say_to_change_the_sandbox`
- I follow the sandbox advice in a file with extra writable folders and see that the advice and the new report both tell me to review `writable_roots`. `test_what_to_do.py::test_following_the_sandbox_advice_with_writable_roots_leaves_them_to_review`
- I combine a `danger-full-access` file with another file that sets `read-only`, and every finding on the first file suggests `read-only`; with `on-request`, it says ordinary commands can still run without asking. `test_what_to_do.py::test_full_access_advice_matches_the_read_only_edit_when_another_file_sets_read_only`
- I get a finding from `apps._default` and its advice says it covers apps my file doesn't name. `test_what_to_do.py::test_app_template_findings_cover_apps_the_file_does_not_name`
- I get advice for each Claude Code finding, naming the setting to change and how to check it. `test_claude_advice.py::test_each_claude_code_finding_says_what_to_change_where_and_how_to_check`
- I see how to remove broad WebFetch access without adding sandbox hosts, with the versions that honor a domain wildcard. `test_claude_advice.py::test_all_domain_rule_gets_broad_advice_and_distinct_evidence`
- When I leave bypass mode in a Claude Code settings file, I see whether its sandbox settings can still let eligible Bash commands run without a prompt. `test_claude_advice.py::test_switching_mode_explains_the_sandbox_approval_left_in_each_file`
- When I discover sandbox auto-approval in another settings file, I see which setting can still let eligible Bash commands run without a prompt after I leave bypass mode. `test_claude_advice.py::test_discovery_names_the_sandbox_setting_that_survives_a_bypass_mode_edit`
- When I read the advice for leaving auto mode, I see whether eligible sandboxed Bash commands can still run without a prompt. `test_claude_advice.py::test_auto_mode_advice_identifies_bash_auto_approval_that_survives_the_edit`
- When I leave auto or bypass mode, I can tell from either JSON or Markdown which sandbox settings were checked and where an override could change the result. `test_claude_advice.py::test_auto_and_bypass_sandbox_advice_use_the_checked_files_in_json_and_markdown`
- When I leave auto or bypass mode and stay-safe cannot inspect the shared project settings, I know to check that file before choosing where to change sandbox approval. `test_claude_advice.py::test_an_uninspected_shared_file_changes_where_to_check_sandbox_approval_first`
- When I discover a project file that requests bypass, I see which versions can honor it and where to check what selects the session mode. `test_claude_advice.py::test_project_bypass_advice_checks_the_version_and_applicable_mode_source`
- I see that the auto-mode edit applies to user settings when I select a Claude Code settings file. `test_claude_advice.py::test_auto_mode_edit_is_conditional_on_user_settings`
- I run the environment Check with a variable whose value spans several lines and see only variable names. `test_what_to_do.py::test_environment_check_lists_variable_names_without_values`
- I get advice for a Claude Code hook finding, naming the setting to remove and, for a project file, how to see who changed it. `test_claude_advice.py::test_program_settings_say_how_to_remove_them_and_where_to_look`

## [runs_without_a_coding_agent] I can run stay-safe without an agent and get guidance if my Python is too old.
Issue: https://github.com/chalkbadger/stay-safe/issues/3
Tests: [tests/runs_without_a_coding_agent/](../tests/runs_without_a_coding_agent/)

- When I run the cloud quickstart, I can distinguish a missing checkout or scanner from an inspection gap in a returned report. `test_readme.py::test_cloud_quickstart_distinguishes_stopped_setup_from_scanner_status`

- When I follow the Git or ZIP quickstart from my project, I see its Claude Code hook attributed to the project settings file. `test_readme.py::test_git_and_zip_quickstarts_report_the_hook_in_my_project`
- I use an older Python and see an available supported command. `test_python_entry.py::test_too_old_python_names_the_newest_python_on_the_path_and_exits_2`
- I have no supported Python command and get setup guidance. `test_python_entry.py::test_too_old_python_without_a_recognized_command_links_setup_and_exits_2`
- I run the installed package and get the checkout's report, with saving in my working directory. `test_package.py::test_wheel_and_sdist_keep_report_resources_revision_and_safe_current_directory_save`

## [overview_lists_findings_first] I can scan the report and reach each finding's details.
Issue: https://github.com/chalkbadger/stay-safe/issues/82
Tests: [tests/overview_lists_findings_first/](../tests/overview_lists_findings_first/)

- I see the same two numbered lists in the Claude Markdown overview and saved page. `test_overview.py::test_claude_finding_groups_keep_numbered_lists_in_markdown_and_html`
- I see every finding once in the documented order, with matching details. `test_overview.py::test_every_finding_appears_once_in_policy_order_with_matching_details`
- I see how many findings concern network access, credentials, or connected tools when that group appears. `test_overview.py::test_network_credentials_and_tools_group_uses_topic_and_count`
- I follow identical titles from different files and reach the correct details. `test_overview.py::test_two_files_with_the_same_title_keep_their_labels_and_each_link_reaches_its_own_finding`
- I get no findings and still see the incomplete checks and warning against assuming safety. `test_overview.py::test_no_findings_does_not_imply_safety_or_hide_incomplete_checks`
- I read the terminal report without Markdown markers, with source links available. `test_terminal.py::test_terminal_default_is_plain_with_links_and_private_values_withheld`

## [share_without_exposing_secrets] My report withholds commands, addresses, tokens and environment values; names need checking before sharing.
Issue: https://github.com/chalkbadger/stay-safe/issues/1
Tests: [tests/share_without_exposing_secrets/](../tests/share_without_exposing_secrets/)

- When I opt in and select a config whose path and contents match the index and HEAD, I see the repository-relative path and line for an explicit setting in SARIF. `test_repo_locations.py::test_only_an_opted_in_tracked_selected_config_shows_its_relative_uri_and_setting_line`
- When I select a newly staged file or a staged edit, I see its findings with logical IDs until I commit it. An unrelated staged change keeps my committed file's verified line. `test_repo_locations.py::test_head_verification_is_per_path_and_rejects_staged_additions_and_edits`
- When only some of my findings have verified lines, I see how many lack locations. The SARIF warning identifies those findings by rule and logical entry ID. `test_repo_locations.py::test_one_of_two_findings_without_a_line_is_identified_in_the_warning`
- When my file differs from its staged contents, I see the finding with its logical ID. If none of my findings has a verified line, I see a warning without a filename. `test_repo_locations.py::test_dirty_content_warns_without_a_path_and_reverting_restores_the_line`
- When I discover a config automatically or select a file outside the checkout or outside the index, I see no physical path for it. `test_repo_locations.py::test_discovery_and_selected_files_outside_the_index_or_checkout_keep_paths_private`
- I inspect files containing private values and none appear in the report. `test_report.py::test_report_excludes_private_values`
- I see names as written, with a reminder to check them before sharing. `test_report.py::test_names_are_shown_as_written_and_the_report_says_to_check_them`
- I use names containing markup and the saved page shows text, not executable content or unintended links. `test_page.py::test_names_with_html_characters_are_shown_as_written_not_as_markup`
- I inspect Claude Code settings containing commands, domains and environment values, and none appear in the report. `test_claude_report.py::test_claude_code_report_excludes_private_values`
- The program names my report may show from a saved approval are exactly the list in the Codex meanings document. `test_rules_file.py::test_shown_program_names_are_the_list_in_the_meanings_document`
- A project's Claude Code settings hold hooks of every kind, an allowlist and an undocumented event, and none of their commands, URLs, prompts, matchers, `if` rules, `args` or event names appear in the terminal, Markdown, saved page or JSON; the JSON has no internal facts. `test_claude_report.py::test_project_program_commands_stay_withheld_in_every_format`

## [nothing_in_my_setup_changes] Running stay-safe leaves my setup unchanged; saving writes only the report.
Issue: https://github.com/chalkbadger/stay-safe/issues/1
Tests: [tests/nothing_in_my_setup_changes/](../tests/nothing_in_my_setup_changes/)

- I run the diagnostic and my inspected files remain unchanged. `test_inspected_setup.py::test_inspection_leaves_inspected_files_unchanged_and_adds_no_files`
- I save a report and only its destination is added or replaced, without following a destination symlink. `test_save.py::test_without_save_nothing_is_written_and_with_save_only_the_report_is_added_or_replaced`
- I get a save failure and still receive the report, without a false success message. `test_save.py::test_when_the_report_cannot_be_written_one_line_says_so_then_the_markdown_report_follows`
- I open the saved page and it executes no script or external resource request. `test_page.py::test_saved_page_has_no_script_and_loads_nothing_from_outside_the_file`

## [anyone_can_recheck_a_report] I can identify the code that made a report and reproduce it from the same files.
Issue: https://github.com/chalkbadger/stay-safe/issues/4
Tests: [tests/anyone_can_recheck_a_report/](../tests/anyone_can_recheck_a_report/)

- I see the source revision, with evidence links fixed to that revision. `test_revision.py::test_reports_show_expected_commit_hashes_and_evidence_in_both_formats`
- I rerun the same code on the same files and get the same report. `test_repeatable.py::test_report_is_deterministic`
- I edit source files and their fingerprints change without claiming a new commit. `test_revision.py::test_local_edits_change_hashes_but_never_claim_a_clean_checkout`
- I run without an identifiable revision and see that gap instead of unverified source links. `test_revision.py::test_unknown_revision_cli_withholds_links_and_preserves_findings`

## [find_feedback] I can report a problem, suggest an idea or challenge a finding without sharing private files.
Issue: https://github.com/chalkbadger/stay-safe/issues/53
Tests: [tests/find_feedback/](../tests/find_feedback/)

- I find feedback links in readable reports while JSON stays machine-readable. `test_feedback.py::test_reports_link_once_and_json_stays_a_document`
- I get an argument error and can find feedback without exposing private arguments. `test_feedback.py::test_argument_errors_link_once_without_echoing_private_arguments`
- I can provide the context for a problem, idea or challenge without attaching a report. `test_forms.py::test_forms_collect_context_without_requiring_a_report`
- I see how to share a warning containing a private name in the field that asks for the finding. `test_forms.py::test_finding_field_explains_how_to_share_a_warning_with_private_names`

## [follow_rule_evidence] I can follow a finding to its rule's evidence and challenges.
Issue: https://github.com/chalkbadger/stay-safe/issues/100
Tests: [tests/follow_rule_evidence/](../tests/follow_rule_evidence/)

- I find each rule's section with matching setting rows and incident references and valid local targets and GitHub search and form URLs. `test_index.py::test_index_matches_rules_incidents_and_resolvable_links`
- I follow the saved-approval finding and its rule index to the Codex approval and Claude Code credential reports. `test_index.py::test_saved_approval_links_to_both_incident_entries_in_the_report_and_index`
- I see each readable finding's rule linked at the report revision, or plain text when that revision is unknown. `test_index.py::test_readable_rule_links_follow_revision_and_unknown_stays_plain`
- I find the index's search label configured on the challenge form, with the rule ID directed to its required finding field. `test_index.py::test_index_matches_rules_incidents_and_resolvable_links`
- I read what the `network_access` and `commands_without_prompts` citations support, with links to the incidents, rule, and sources the note names. `test_index.py::test_index_matches_rules_incidents_and_resolvable_links`

## [check_every_installed_agent] I run one command and see a report for each coding agent I have installed, or choose one with `--agent`.
Issue: https://github.com/chalkbadger/stay-safe/issues/163
Tests: [tests/check_every_installed_agent/](../tests/check_every_installed_agent/)

- When I run default discovery in a project with only `.claude/settings.local.json`, I see that the file was left unread. `test_agents.py::test_default_run_names_a_project_local_only_file_without_opening_it`
- I have Codex and Claude Code folders and one run reports both. `test_agents.py::test_default_run_reports_every_installed_agent`
- I have only a Claude Code home and get only its report, even with account and extension files present. `test_agents.py::test_claude_only_home_keeps_just_its_report_even_with_account_and_extensions`
- I configure a missing or invalid Claude folder and still see my Codex findings beside the Claude gap. `test_agents.py::test_bad_configured_claude_home_keeps_codex_findings_and_reports_gap`
- I have an inaccessible Claude folder and see its gap alongside my Codex findings. `test_agents.py::test_inaccessible_claude_directory_keeps_the_other_report`
- I have neither agent folder and see the Codex default assessment. `test_agents.py::test_neither_home_keeps_codex_defaults_and_any_explicit_claude_gap`
- I select a Claude account or credential file as settings or saved rules and see it excluded before it is opened. `test_agents.py::test_selected_account_file_never_reaches_the_opener`
- I have no Claude Code folder and see the same report as `--agent codex`. `test_agents.py::test_without_a_claude_folder_the_default_run_is_the_codex_report`
- I choose `--agent claude` and see only the Claude Code report. `test_agents.py::test_agent_claude_reports_only_claude_code`
- I set `CLAUDE_CONFIG_DIR` and see the settings in that folder. `test_agents.py::test_claude_config_dir_selects_the_claude_folder`
- I choose `--agent claude` without a Claude Code folder and see that nothing was inspected. `test_agents.py::test_agent_claude_without_its_folder_says_nothing_was_inspected`
- I pass a file with both agents chosen, or a rules file for Claude Code, and am told what to choose. `test_agents.py::test_selected_files_need_exactly_one_agent_and_rules_need_codex`

## [export_private_sarif] I can share findings and inspection gaps in SARIF. Configuration names can appear in the export. Private input paths and command details are withheld.
Issue: https://github.com/chalkbadger/stay-safe/issues/204
Tests: [tests/export_private_sarif/](../tests/export_private_sarif/)

- When the inspection is complete and finds nothing, I get a SARIF 2.1.0 report with no results or warnings, and stay-safe exits 0. If my selected rules file is missing, I still get a report with no results. It warns me about the missing file, and stay-safe exits 2. `test_sarif.py::test_complete_and_gaps_only_reports_distinguish_an_empty_result_from_incomplete_inspection`
- Each finding includes its rule ID, explanation and logical entry ID. When stay-safe knows its source revision, it links to the rule at that revision. If the revision is unknown, the finding appears without a link. `test_sarif.py::test_each_risk_keeps_its_rule_explanation_and_logical_entry_and_each_gap_is_a_warning`
- Each agent's run contains only its own findings and unchecked items. `test_sarif.py::test_two_agents_keep_their_own_results_and_notifications`
- The export withholds private input paths, commands, arguments, addresses and environment and header values. `test_sarif.py::test_private_inputs_stay_withheld_throughout_the_document`
- If I run `--format sarif --save`, stay-safe tells me the options cannot be used together and exits 2. It prints no report and creates no HTML page. `test_sarif.py::test_save_rejects_sarif_before_writing_any_report`

## [track_codex_releases] I can see which new Codex releases changed the sources or configuration fields behind the report.
Issue: https://github.com/chalkbadger/stay-safe/issues/128
Tests: [tests/track_codex_releases/](../tests/track_codex_releases/)

- I compare releases and see each stable version's changed cited ranges and configuration fields. `test_drift.py::test_each_stable_release_reports_only_changed_citations_and_schema_differences`
- I change a schema field's alternatives or array structure and see that field reported as changed. `test_drift.py::test_schema_branch_and_array_structure_changes_are_reported`
- I cite a whole file or a range that is later deleted and still see its changes. `test_drift.py::test_whole_file_and_deleted_citations_remain_visible`
- I supply missing or invalid scan inputs and get an explicit failure. `test_drift.py::test_missing_refs_files_and_invalid_inputs_fail_instead_of_returning_clean_results`
- I run the checker and get a complete scan or a failing exit status without advancing the saved progress. `test_drift.py::test_cli_reports_complete_scan_or_explicit_failure_without_advancing_state`

## [read_codex_release_review] I can follow a release review to see which changes affect my report and which settings stay-safe leaves unchecked.
Issue: https://github.com/chalkbadger/stay-safe/issues/232
Tests: [tests/read_codex_release_review/](../tests/read_codex_release_review/)

- I can open each release listed in the scan record and find its pinned Codex sources. `test_review.py::test_each_indexed_release_leads_to_its_review_and_pinned_sources`
- I follow the scan record to a reviewed release and see how the report treats each group beside its source. `test_review.py::test_scan_record_links_to_field_dispositions_and_pinned_sources`
- I run each published example and see its explanation in both Markdown and JSON. `test_review.py::test_published_example_reports_match_the_cli`
- I inspect settings from the reviewed groups and get the documented gaps and exit status. `test_review.py::test_field_groups_give_the_documented_gaps_and_exit_status`
