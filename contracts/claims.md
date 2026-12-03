# stay-safe claims

## [see_every_connection_and_setting] I see supported settings and saved approvals from my files, with defaults identified.
Issue: https://github.com/chalkbadger/stay-safe/issues/13
Tests: [tests/see_every_connection_and_setting/](../tests/see_every_connection_and_setting/)

### Codex and Claude Code: Report selection

- With only a Claude Code home, an invalid UTF-8 `CODEX_HOME` leaves the default report on Claude Code. `test_home.py::test_non_unicode_override_does_not_select_codex_in_a_claude_only_home`

### Codex: Files and defaults

- I inspect known settings and see the expected entries and findings. `test_config.py::test_known_configuration_has_exact_named_catalog_and_risks`
- I inspect several files and each keeps its own settings and identities. `test_config.py::test_files_remain_independent_and_identity_preserves_dotted_name`
- I follow the saved scanner example and see the flagged server and its default approval for the configuration I selected. `test_saved_scan_example.py::test_published_example_pairs_the_flag_with_the_selected_snapshot`
- When I have no default Codex config file, I see the report open by saying it checked the defaults. `test_defaults.py::test_absent_config_opens_with_the_defaults_even_when_saved_approvals_are_read`
- I have no default config file and see the assessed defaults and remaining gaps. `test_defaults.py::test_both_formats_report_cited_defaults_and_retained_gaps`
- When I leave approval unset in my file, I see how to keep the inherited policy and when choosing on-request could reduce prompts. `test_plain_gaps.py::test_an_omitted_approval_policy_offers_inheritance_before_the_on_request_edit`
- When I run discovery with no Codex config, I see that I can leave approval and sandbox settings unset or choose read-only before allowing workspace writes. `test_plain_gaps.py::test_absent_settings_say_there_is_no_config_file_when_none_was_found`
- On Unix, an invalid UTF-8 `CODEX_HOME` gives me findings from the files labeled `~/.codex`. `test_home.py::test_non_unicode_override_reads_and_labels_the_default_codex_files`
- A valid UTF-8 override selects the original Unix directory even when Python uses an ASCII filesystem codec. `test_home.py::test_valid_utf8_override_keeps_its_original_filesystem_path`
- Given Windows environment strings, the home lookup selects the default for an unpaired surrogate and the named directory for a valid pair. `test_home.py::test_windows_home_lookup_accepts_paired_surrogates_and_ignores_unpaired_ones`

### Codex: Apps

- I turn Apps off in one file and see why its named apps give no warnings, while another file keeps its own warnings. `test_config.py::test_named_apps_respect_the_apps_switch_in_each_file`
- I see on the ChatGPT Apps connection whether apps my file doesn't name are off and where their `destructive_enabled` comes from. `test_chatgpt_apps.py::test_chatgpt_apps_connection_says_whether_apps_not_named_can_change_data`
- When I disable the reserved Apps server, I see that setting turn off the connection and affected apps in the same file. `test_reserved_apps_server.py::test_disabled_reserved_name_turns_off_only_its_own_files_apps`
- When I set approval on the reserved server and on an app, I see the app's policy govern app calls. `test_reserved_apps_server.py::test_reserved_server_approval_comes_from_apps_instead_of_its_tool_settings`
- When I configure tool filters on the reserved Apps server, I see that Codex sessions ignore those filters. `test_reserved_apps_server.py::test_sessions_ignore_tool_filters_only_on_the_reserved_server`
- When I disable the reserved Apps server under full access, I see the tool approval warning only if another connection still supports it. `test_reserved_apps_server.py::test_disabled_reserved_name_does_not_supply_a_full_access_tool_connection`
- I set any supported approval mode on an App or its tool and see the selected mode in the catalog. `test_named_app_validation.py::test_app_and_tool_accept_each_codex_approval_mode`

### Codex: Invalid App settings

- I see which named App has an invalid `open_world_enabled` boolean, and I can still review the other App's configured tools. `test_named_app_validation.py::test_invalid_open_world_flag_names_the_app_and_preserves_its_sibling`
- When I quote an App boolean, both the load error and the fix tell me to write the boolean without quotes. `test_named_app_validation.py::test_markdown_explains_how_to_correct_a_quoted_boolean`
- A malformed tool flag in a named App or its default template tells me Codex cannot load the file, and I can still review another App's configured settings. `test_named_app_validation.py::test_both_flags_reject_the_file_and_preserve_independent_app_settings`
- I see why a named App is off alongside its App flag validation error. `test_named_app_validation.py::test_invalid_flag_on_a_disabled_app_keeps_the_off_reason_and_only_the_validation_gap`
- I give a named App an invalid tool setting, and both reports name the field and drop the affected App's tool risks while preserving a valid sibling App's configured findings. `test_named_app_validation.py::test_app_tool_load_errors_name_the_field_in_both_formats`
- I set a tool flag to an integer on an App or its tool and see a boolean load error. `test_named_app_validation.py::test_app_and_tool_flags_reject_integer_zero_and_one`
- I give a tool with a withheld name an invalid setting and see the load error or the configured off reason on the other tools in its App. `test_named_app_validation.py::test_withheld_invalid_tool_marks_all_public_tools_unloadable_unless_apps_are_off`
- I give the default template an invalid approval mode and see the error on the template alongside a named App's explicit override. `test_named_app_validation.py::test_invalid_default_mode_is_attributed_to_its_declaration_and_an_independent_app_can_override_it`
- I see a disabled App's malformed tool setting even when the report withholds the tool's name. `test_named_app_validation.py::test_disabled_app_reports_a_malformed_setting_when_its_tool_name_is_withheld`
- I give `apps._default` an invalid value and see that the ChatGPT Apps connection says unknown for apps my file doesn't name, next to the invalid-value gap. `test_chatgpt_apps.py::test_invalid_template_leaves_apps_not_named_unknown_and_keeps_its_gap`

### Codex: Saved approvals

- I inspect saved approvals and see each supported record identified separately. `test_saved_rules.py::test_saved_lines_keep_line_numbers_part_counts_and_broad_labels`
- I see my saved approval and get the extra-file warning for a sibling rules file, while a sibling directory with the same name adds no warning. `test_other_rules_files.py::test_rules_named_directory_adds_no_gap_and_the_saved_approval_stays_visible`
- I see my saved approval beside a file named `.rules` and get the extra-file warning when I rename it to `team.rules`. `test_other_rules_files.py::test_only_a_rules_extension_adds_a_gap`
- Links and pipes beside my saved approval leave its report unchanged. `test_other_rules_files.py::test_symlinks_and_pipes_add_no_rules_gap_and_preserve_the_approval`
- I see that a rules entry could not be checked and can still review my saved approval. `test_other_rules_files.py::test_an_uninspectable_sibling_reports_an_incomplete_check_and_preserves_the_approval`

### Codex: Writable folders

- I omit the workspace while allowing commands to write to extra folders and see the missing workspace under "Not checked" with the folder paths withheld. `test_unlisted_settings.py::test_active_writable_roots_give_a_gap_and_no_entry_or_risk`

### Codex: Skills and environments

- My Codex folder has skills in `skills` and an `environments.toml` file, and I see each under "Not checked" without their contents. `test_skills_and_environments.py::test_skills_and_environments_toml_each_give_their_own_gap`
- When I keep a skill under `~/.agents/skills`, I see that folder under "Not checked" even if I move my Codex home or also keep skills in `$CODEX_HOME/skills`. `test_skills_and_environments.py::test_user_skills_name_the_folder_to_review_with_either_codex_home`
- When I set `CODEX_HOME` to `~/.agents`, I see one review location for my skills. `test_skills_and_environments.py::test_one_review_location_when_codex_home_is_the_agents_folder`
- When I reach one skills folder both as my Codex skills folder and as `~/.agents/skills`, through `..`, a link or different letter case, I see one review location for my skills. `test_skills_and_environments.py::test_one_review_location_when_both_skills_paths_reach_the_same_folder`
- When I have a user skill directory the scan cannot list, I see which user skills folder it could not check. `test_skills_and_environments.py::test_unlistable_user_skills_folder_names_the_folder_it_could_not_check`
- When I keep a skill in my Codex skills folder and stay-safe can't list a folder under `~/.agents/skills`, I see both the skills gap and the folder it could not check. `test_skills_and_environments.py::test_a_found_skill_and_an_unlistable_user_skills_folder_each_give_their_gap`
- When I run stay-safe with an empty `HOME` or a home folder it cannot look up, I see that it could not check `~/.agents/skills` and how to fix that. `test_skills_and_environments.py::test_unknown_home_folder_names_the_user_skills_folder_it_could_not_check`
- When I keep a skill under `~/.agents/skills`, I see the gap only when the user skills search reaches its file. `test_skills_and_environments.py::test_user_skill_discovery_observes_the_existing_search_boundaries`
- My Codex folder reaches a skill folder by a short route and by a longer link, and I still see the skills under "Not checked". `test_skills_and_environments.py::test_a_skill_in_the_skills_folder_gives_the_gap_and_exits_2`
- My Codex folder has an `environments.toml` that is a folder, and I see that under "Not checked". `test_skills_and_environments.py::test_environments_toml_that_is_not_a_file_gives_its_own_gap`
- My skills folder is reached through a link I can't open, and I see that stay-safe could not check it. `test_skills_and_environments.py::test_permission_error_on_a_linked_skills_folder_reports_failure`

### Claude Code: Settings files

- My Claude Code settings file is invalid, a symlink or missing, and I see that under "Not checked". `test_claude_settings.py::test_unreadable_files_give_a_gap_and_no_entries`
- I see which Claude Code files were read even when every field in a parsed file is invalid. `test_claude_settings.py::test_read_summary_counts_parsed_files_even_when_all_fields_are_invalid`
- I run stay-safe in a project folder and see its `.claude/settings.json` read once beside my user settings. `test_claude_programs.py::test_discovery_reads_the_project_file_in_the_current_folder_once`
- I run in a project whose `.claude` folder can't be checked and see it named as a gap. `test_claude_programs.py::test_unreadable_project_folder_is_a_named_gap`

### Claude Code: Permission mode

- I set each Claude Code permission mode and see it listed, with `auto` under "Not checked". `test_claude_settings.py::test_each_permission_mode_is_listed_and_only_bypass_runs_without_asking`
- I leave Claude Code's permission mode out or give it an invalid value and see that under "Not checked", not a guessed mode. `test_claude_settings.py::test_absent_and_invalid_modes_are_gaps_not_guesses`
- When I set plan mode only in my shared project settings, I see that mode in discovery without a missing-mode warning. `test_claude_settings.py::test_project_mode_resolves_the_missing_mode_only_during_discovery`
- When I leave the permission mode unset in my Claude settings, I see how to set it. `test_claude_settings.py::test_missing_mode_advice_offers_an_edit_when_no_mode_is_set`
- When I run discovery without a user settings file or a project override, I see why the startup mode is unknown and that I can create the user file if I want one. `test_claude_settings.py::test_absent_discovered_user_file_gets_optional_creation_advice`
- When I set a shared project mode and have a project-local settings file, I see the configured mode and a warning that the unread file could override it. `test_claude_settings.py::test_discovery_flags_the_uninspected_project_local_file_above_the_read_mode`

### Claude Code: Permission rules and sandbox

- I allow shell commands and web fetches in Claude Code and see each rule and the sandbox setting, without the rules' contents. `test_claude_settings.py::test_allow_rules_for_shell_commands_and_web_fetches`
- I add Claude Code ask or deny rules and settings stay-safe doesn't read, and see them under "Not checked" without their values. `test_claude_settings.py::test_ask_and_deny_rules_and_uncovered_settings_are_gaps`
- I supply a malformed Claude permission or sandbox field and see the field named as a gap. `test_claude_settings.py::test_malformed_permission_lists_and_sandbox_fields_name_the_field`
- When I put a non-text value in a Claude allow list, I see its rule number and the findings for valid rules. `test_claude_settings.py::test_allow_list_reports_non_text_positions_and_keeps_valid_rules`
- When I have several malformed rules in a Claude allow list, I see their positions in order and one repair step per affected file. `test_claude_settings.py::test_malformed_allow_rules_have_ordered_positions_and_one_repair_per_file`
- When I turn on sandboxing, I see whether the file sets automatic Bash approval or leaves it to a version-dependent default. `test_claude_settings.py::test_sandbox_approval_is_version_dependent_only_when_enabled_and_unset`
- I configure only an ask rule and see that its matches were not checked. `test_claude_settings.py::test_ask_only_rules_name_the_unchecked_list_without_a_finding`

### Claude Code: Hooks

- I set a Claude Code command hook on any event in the work loop and see it listed without its command. `test_claude_programs.py::test_a_command_hook_on_any_event_is_listed_with_its_command_withheld`
- I add HTTP or MCP tool hooks and see each kind in its own entry, listed by event and position: the HTTP hook as network access with its address withheld, the MCP tool hook with its server and tool withheld. `test_claude_programs.py::test_http_and_mcp_hooks_are_labelled_by_kind_and_event`
- When I set a tool-call `if` condition on a `SessionStart` or `Stop` hook, I see that the hook cannot run because neither event has a tool call to match. `test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps`
- When I set the same `if` condition on a `PreToolUse` hook, I see that the hook can run only for a matching tool call. `test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps`
- When I give a command hook arguments in `args`, I see that it takes arguments without seeing their values. `test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps`
- When I misspell a hook event, I see that stay-safe skipped its hooks without showing the misspelled name. `test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps`
- I see hooks from the project's Claude Code settings marked as project settings, with the mode left to my other settings. `test_claude_programs.py::test_project_settings_mark_hooks_and_take_the_mode_from_other_files`
- I set `disableAllHooks` and see my hooks listed as turned off in that file. `test_claude_programs.py::test_disable_all_hooks_turns_off_hooks_in_the_same_file`
- I supply a malformed Claude Code hook and see it named as a gap. `test_claude_programs.py::test_malformed_hooks_name_the_field`

### Claude Code: Helper commands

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

### What the report covers

- I pass a cleared file to `--rules` and the introduction names it and confirms it contains no saved approvals. `test_scope.py::test_selected_rules_file_is_named_when_it_has_no_saved_approvals`
- I follow the report's scope link and see its limits on live connections, effective permissions and other unverified behavior. `test_scope.py::test_the_full_scope_holds_every_scope_line`
- When I scan a Codex config file that stay-safe cannot read, I see that it could not determine whether Codex passes environment variables to commands. `test_selected_config_failures.py::test_denied_config_read_leaves_inheritance_unknown_for_that_file`
- When I scan a Codex config file that stay-safe cannot read, I see how to run the private check in the session I want to inspect. `test_selected_config_failures.py::test_denied_config_read_leaves_inheritance_unknown_for_that_file`
- I supply an unreadable file beside a readable one and see the failure without losing valid findings. `test_selected_config_failures.py::test_each_failure_has_a_distinct_private_safe_reason_and_action_in_both_formats`
- When I select a missing Claude Code settings file, one with a JSON syntax error, or one whose top-level value is a list, I see why it was skipped and what to check. `test_selected_config_failures.py::test_skipped_claude_file_shows_its_reason_and_fix_without_exposing_private_input`
- When I move a JSON syntax error in my selected Claude Code settings file, I see the new line number without the file contents or raw error. `test_selected_config_failures.py::test_skipped_claude_file_shows_its_reason_and_fix_without_exposing_private_input`
- When I select a readable Claude Code settings file after a skipped one, I see the readable file's finding under its own label in the incomplete report. `test_selected_config_failures.py::test_skipped_claude_file_and_readable_finding_keep_their_labels_in_either_order`
- I get an incomplete report and an explanation of exit status 2. `test_status.py::test_reports_with_gaps_explain_exit_two_on_stderr_only`
- When I check Claude permissions, I see that discovery checks user and project settings together and `--config` checks each file separately. `test_scope.py::test_permission_scope_distinguishes_discovery_from_explicit_files`

### Codex: Web search

- When I configure cached web search with full access, I see why Codex can use live search and how to turn the search tool off. `test_web_search.py::test_full_access_explains_when_cached_search_can_go_live`
- When I keep cached search in a restricted sandbox or choose another search mode with full access, I see the configured preference without a live-search gap. `test_web_search.py::test_other_search_and_sandbox_modes_keep_the_configured_preference`
- When I put cached search in one file and full access in another, I see the search preference in its own file without a full-access qualification. `test_web_search.py::test_cached_search_and_full_access_in_separate_files_stay_independent`

### Codex: MCP server environment and credentials

- When I configure an enabled stdio server in a named environment, I see the program finding and an incomplete check explaining that the environment and machine are unknown. `test_mcp_environment.py::test_named_environment_marks_the_launch_location_unchecked`
- When I inspect several MCP servers, I see the launch-location gap only for the enabled stdio server whose program uses a named environment. `test_mcp_environment.py::test_only_the_enabled_named_environment_stdio_server_gets_the_location_gap`
- The report warns me about the server's configured command whether I set values in `env` or list variable names in `env_vars`. It asks me to check for credentials only when I write the values directly in `env`. `test_inline_mcp.py::test_inline_env_and_reference_control_keep_the_program_finding`
- If two files configure the same server, each reminder tells me which file, server and table to check. The report lists each table once per file, even when it contains several entries. `test_inline_mcp.py::test_each_populated_field_names_its_snapshot_and_server_once`
- The report skips the credential reminder if I disable the server, leave the table empty or refer to environment variables by name. It also skips the reminder when I use a setting Codex rejects for that connection, such as `http_headers` on a stdio server. `test_inline_mcp.py::test_only_enabled_compatible_populated_tables_get_the_credentials_advice`
- If one MCP server has an invalid tool setting, the report explains the error and asks me to check only the other server's inline environment variables for credentials. `test_inline_mcp.py::test_rejected_tool_settings_keep_their_diagnostic_without_credentials_advice`
- If `env` or `http_headers` has the wrong type, the report names the setting and tells me Codex expects a table of strings. It also warns me about the command configured for the other server. `test_inline_mcp.py::test_rejected_inline_maps_keep_the_other_servers_finding`

### Codex: MCP settings Codex rejects

- I give a stdio server an HTTP header helper and see why Codex rejects the setting and how to fix it. `test_status.py::test_stdio_header_helper_names_the_rejected_setting`
- I see which server's static HTTP headers prevent Codex from loading its configuration. `test_status.py::test_static_http_headers_require_an_http_server`
- I see which HTTP authentication setting prevents a stdio MCP server from loading. `test_status.py::test_stdio_rejects_http_authentication_settings_by_presence`
- I see why Codex rejects a literal bearer token on either MCP transport. `test_status.py::test_literal_mcp_bearer_token_is_rejected_on_both_transports`

### Codex: Apps

- When I review an enabled named App, I see the same tool findings whether its account map is absent or empty. When the map is populated or malformed, I see an inspection gap that withholds account identifiers. `test_account_links.py::test_only_an_empty_account_map_clears_the_account_gap`
- When I configure a command on the reserved Apps server, I see that sessions ignore it and that launch behavior outside sessions is unchecked. `test_apps_server_launch.py::test_reserved_command_has_a_gap_only_for_launches_outside_a_session`
- When I configure a header helper on the reserved Apps server, I see which setting to review before checking server status without an active session. `test_apps_server_launch.py::test_reserved_http_header_helper_is_named_for_review_without_disclosing_it`
- I choose an AI reviewer for an App tool, and "Not checked" names the setting and explains that a policy can require a different reviewer. `test_status.py::test_app_tool_ai_reviewer_is_named_and_explains_policy_limits`
- I let automatic review decide an app's tool calls and see that reviewer under "Not checked", while `user` or no reviewer stays clean. `test_status.py::test_app_auto_reviewer_is_named_as_unchecked`
- I set automatic review on `apps._default` and on a named App, follow the advice and remove only the App's reviewer, and run again. The default reviewer is still under "Not checked", the run still exits 2, and the advice says the App can still inherit automatic review from `apps._default`. `test_status.py::test_removing_an_app_reviewer_can_leave_the_default_reviewer_in_place`

### Codex: Credential commands

- I see which AWS credential commands were left unchecked even when the provider is selected elsewhere. `test_status.py::test_aws_credentials_name_each_unchecked_command`
- When I set a gateway credential command or a telemetry header helper, I see each one under "Not checked". `test_status.py::test_gateway_and_otel_helpers_name_unchecked_commands`

## [check_credential_names] I can choose whether to reveal the common credential names my command received.
Issue: https://github.com/chalkbadger/stay-safe/issues/58
Tests: [tests/check_credential_names/](../tests/check_credential_names/)

- When I reveal matches, I see each recognized name with its service and an action, even if its value cannot be read. `test_environment.py::test_only_names_are_compared_and_each_match_names_the_service`
- When I stop at the recipient notice, I keep the names out of the terminal and conversation. `test_environment.py::test_names_are_withheld_until_the_recipient_notice_and_exact_choice`
- When I check two commands with different variables, I see only the matches each command received. `test_environment.py::test_two_processes_report_only_the_names_each_received`
- When I check an environment with only unlisted names, I see why a zero-match result can miss credentials. `test_environment.py::test_unlisted_names_give_the_limit_of_a_zero_match`
- When I redirect the private check or combine it with report options, I see how to run it separately. `test_environment.py::test_redirected_streams_and_report_options_cannot_reveal_names`
- When I share a report after revealing names, I keep the inventory out of the printed, saved and exported reports. `test_environment.py::test_revealing_then_saving_and_exporting_keeps_the_inventory_private`

## [check_header_credentials] Before I share my Codex settings, I can check which server headers need my attention.
Issue: https://github.com/chalkbadger/stay-safe/issues/358
Tests: [tests/check_header_credentials/](../tests/check_header_credentials/)

- When I run the default check, I see how to check the server headers on my computer. `test_headers.py::test_default_warning_offers_the_local_check`
- When I check a bearer token, I see how to move it out of the file and replace it if I already shared it. `test_headers.py::test_bearer_finding_explains_moving_and_replacing_the_token`
- When I change a JSON request to an unfamiliar header or value, I see which entry to inspect before sharing. `test_headers.py::test_only_the_known_accept_value_clears_review`
- When I check an Authorization header, I see a token finding only for a complete bearer credential. `test_headers.py::test_only_authorization_with_a_complete_bearer_value_is_a_finding`
- When I spell Authorization two ways, I see which entries contain bearer tokens to remove. `test_headers.py::test_case_variant_bearers_identify_every_entry_to_remove`
- When I check two files with mixed headers, I see each result at its position or setting alongside my other findings and gaps. `test_headers.py::test_mixed_tables_keep_positions_snapshots_and_other_results`
- When I check headers, I see the usual results for disabled servers and for environment values passed to commands. `test_headers.py::test_opt_in_keeps_disabled_servers_and_stdio_outside_the_header_check`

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
- When I use empty, inactive or invalid roots or select a profile outside the selected project config, I see no direct-grant warning and can still see which settings were not checked. `test_workspace.py::test_inactive_empty_invalid_and_profile_cases`
- When I inspect a project file with legacy profile settings, I see its direct grant to the project settings directory alongside the inspection gaps. `test_workspace.py::test_project_profile_keys_preserve_the_direct_grant_finding`
- When I inspect project and user files with the same legacy selector, I see the direct-grant finding attributed only to the selected project's settings file. `test_workspace.py::test_only_the_selected_workspace_config_ignores_its_legacy_selector`
- When I inspect my user settings before and after removing an empty project settings directory, I see the same inspection gaps for my legacy selector. `test_workspace.py::test_missing_project_settings_directory_preserves_the_user_selector_gaps`
- When I inspect a file whose identity cannot be checked, I see why the scanner could not assess the direct grant beside its legacy selector. `test_workspace.py::test_unavailable_project_config_identity_names_the_unchecked_grant`
- I omit the workspace or supply an unresolved alias and see the missing comparison in the report. `test_workspace.py::test_missing_workspace_and_unresolved_aliases_name_the_boundary`
- I list the exact project settings path through a directory symlink and see the unresolved project path named without a write warning. `test_workspace.py::test_direct_grant_through_a_target_or_workspace_symlink_names_the_unresolved_path`
- I select a workspace whose settings directory is my Codex home and see why the project check does not apply. `test_workspace.py::test_user_codex_home_is_outside_the_project_settings_check`
- When I list my Codex settings folder as writable, I see which entry to remove if commands should leave my settings and saved approvals alone. `test_workspace.py::test_settings_folder_message_names_the_list_entry_and_its_edit`
- When I list my Codex settings folder twice, I see both positions together in the suggested edit. `test_workspace.py::test_repeated_settings_folder_lists_every_matching_position_together`
- When I remove just my Codex settings folder, I still see why the remaining writable folder needs review. `test_workspace.py::test_removing_only_the_settings_folder_leaves_the_other_folder_unchecked`
- I spell the Codex home path differently and see the project warning only when it identifies a different directory. `test_workspace.py::test_different_home_spellings_use_directory_identity`
- I allow writes to a project settings directory that does not yet exist and see a finding only when I can distinguish it from my Codex home. `test_workspace.py::test_missing_settings_directory_preserves_the_existing_parent_identity`
- I check normally discovered settings with a workspace and see its finding without opening or listing project contents. `test_workspace.py::test_workspace_compares_discovered_settings_without_opening_project_contents`

## [each_risk_shows_its_cause] Each warning identifies the setting and evidence behind it.
Issue: https://github.com/chalkbadger/stay-safe/issues/13
Tests: [tests/each_risk_shows_its_cause/](../tests/each_risk_shows_its_cause/)

### Codex and Claude Code: Report selection

- I have no Claude Code or Codex folder and a plain run shows one Claude Code report with the project's hook, no gaps and exit 0. `test_claude_program_risks.py::test_a_project_hook_is_reported_without_a_claude_home`
- With no agent folders and no project file, a plain run still falls back to Codex; with a Codex folder, both reports appear. `test_claude_program_risks.py::test_without_agent_homes_or_a_project_file_the_codex_fallback_still_runs`

### Codex: Rules and incidents

- I see the expected warnings tied to their settings and reported incidents. `test_report.py::test_cli_risks_have_expected_entries_incidents_and_status_in_both_formats`
- I lose an incident citation and see the gap while the findings remain. `test_report.py::test_cli_reports_missing_incident_citation_and_preserves_safe_data`

### Codex: Sandbox and approval

- I turn the sandbox off and see that commands could change Codex's own configuration, saved approvals and instructions. `test_conditions.py::test_sandbox_off_explains_changes_to_settings_saved_approvals_and_instructions`
- I change command or sandbox settings and get warnings only when their conditions apply. `test_conditions.py::test_command_prompt_and_filesystem_rules_have_independent_positive_and_negative_cases`
- I combine `danger-full-access` with `on-request` or `never` and see that ordinary commands, or MCP and app tool calls, can run without asking. `test_conditions.py::test_full_access_lets_on_request_commands_and_never_tool_calls_run_without_asking`

### Codex: Environment

- When I read a command environment warning, I see whether Codex used its default or my file requested inheritance. `test_environment.py::test_each_file_names_the_source_of_inheritance_in_the_overview_and_finding`
- When I read the token example, I see which private code a command receiving `GITHUB_TOKEN` can read. `test_environment.py::test_each_file_names_the_source_of_inheritance_in_the_overview_and_finding`
- When my shell environment policy includes fields stay-safe doesn't read, I see the starting inheritance and name-filter settings. The report tells me which part remains unchecked. Private variable names and values stay out of the report. `test_environment.py::test_extra_fields_preserve_the_starting_policy_and_leave_the_final_environment_unknown`

### Codex: Hooks

- I set a hook whose only command is its Windows command and see that it can start a program. `test_hooks.py::test_windows_command_alone_reports_program`

### Codex: Apps

- I set an approval mode or `destructive_enabled = true` in `apps._default` and see its risk once, on the template, for apps my file doesn't name. `test_single_attribution.py::test_app_template_approval_applies_to_unnamed_apps_and_inherited_risks_to_enabled_named_apps`

### Claude Code: Permissions

- I set Claude Code's `bypassPermissions`, or allow every shell command or web fetch, and see each warning tied to its setting and incidents. `test_claude_risks.py::test_each_claude_code_warning_names_its_rule_setting_and_incidents`
- I see which Claude Code versions and file scopes limit the bypass setting in both JSON and Markdown. `test_claude_risks.py::test_bypass_finding_explains_file_scope_and_version_in_json_and_markdown`
- I see competing ask or deny rules beside the allowance in the overview, details and JSON. `test_claude_risks.py::test_competing_permission_rules_are_visible_on_each_affected_finding`
- When I use discovery and another Claude settings file has a competing rule, I see that file named beside the allowance it could affect. `test_claude_risks.py::test_discovered_allowance_names_competing_rules_in_the_other_file`
- When I mix valid and malformed entries in an ask or deny list, I still see that a valid rule could override an allowance. `test_claude_risks.py::test_malformed_ask_and_deny_entries_keep_valid_competitors_visible`

### Claude Code: Hooks

- When I remove the reported hook from my cloud checkout, I see its finding disappear while the other project settings and the cloud permission-mode explanation remain. `test_claude_hosted.py::test_cloud_discovery_identifies_the_project_hook_and_its_removal`
- A project's `.claude/settings.json` holds a hook and I see a program finding tied to that file, with the command withheld. `test_claude_program_risks.py::test_project_only_hook_is_reported_from_the_project_file_with_its_command_withheld`
- The same hook in my user settings gives the finding tied to my user file. `test_claude_program_risks.py::test_the_same_hook_in_user_settings_is_tied_to_the_user_file`
- I add a hook on `PreToolUse` and the finding says it can approve tool calls and change what they do. `test_claude_program_risks.py::test_a_hook_that_can_approve_tool_calls_says_so_in_the_finding`
- A project's HTTP hook gives a network finding with advice and its address withheld. `test_claude_program_risks.py::test_an_http_hook_is_a_network_finding_with_its_address_withheld`
- A hook whose `type` is a list or an object is a named gap, and the valid hook beside it is still reported. `test_claude_program_risks.py::test_a_handler_with_a_list_or_object_type_is_a_gap_beside_the_valid_hook`
- A `PreToolUse` command hook with `async` or `asyncRewake` set to `true` gives one program finding that says it runs in the background and can't block, approve or rewrite the call, with no gaps and exit 0. A synchronous one says it can approve and change tool calls. `test_claude_program_risks.py::test_a_background_pre_tool_use_command_cannot_decide`
- A prompt or agent hook on `PreToolUse` or `PermissionRequest` gives one Claude Code report with no program or network finding, no gaps and exit 0, and the catalog names its kind, event and effect. `test_claude_program_risks.py::test_prompt_and_agent_hooks_on_decision_events_state_their_effect`
- An HTTP hook's finding says when `allowedHttpHookUrls` is set and its match wasn't checked. `test_claude_program_risks.py::test_an_http_hook_names_the_allowlist_it_did_not_check`
- When I have hook 1 in two groups and only the second can decide the call, I see the second group named in the removal instruction. `test_claude_program_risks.py::test_repeated_hook_numbers_name_the_group_that_can_decide`
- When I open a finding for startup hooks and hooks that can decide a tool call, I see each hook's trigger and effect beside its edit location. `test_claude_program_risks.py::test_each_command_hook_has_its_trigger_effect_and_edit_location`
- With two command hooks in one file, I follow the advice to remove one and rerun stay-safe. The other hook is still reported, and the removed one is gone from the catalog and the finding. `test_claude_program_risks.py::test_removing_one_of_two_command_hooks_keeps_the_other`
- An exec-form hook's Check tells me to look at its `args` as well as its `command`. `test_claude_program_risks.py::test_an_exec_form_hook_points_to_its_args`

### Claude Code: Hook events and conditions

- When I configure an HTTP hook on `SessionStart` or `Setup`, I see the hook listed with the note that Claude Code skips it on that event, and I see no network finding and no gap. `test_claude_hook_pairs.py::test_an_http_hook_on_session_start_keeps_its_place_without_a_network_finding`
- When I check each of the 34 events with each of the five hook types, I see a skip note, and no finding, gap or file-reading claim, for exactly the pairs the pinned table doesn't support, and the applicable program finding, network finding or MCP gap for each supported pair. `test_claude_hook_pairs.py::test_each_event_and_type_pair_is_checked_against_the_pinned_table`
- When I configure a supported HTTP hook beside an unsupported one, I still see a network finding for the supported hook only. `test_claude_hook_pairs.py::test_a_supported_http_hook_keeps_its_finding_beside_an_unsupported_one`
- When I configure a command hook on `PreSkillShellCommand`, with or without an `if` filter, I see the hook listed with its command withheld, a note that the event needs Claude Code v2.1.332 or later, and no undocumented-event gap. `test_claude_hook_pairs.py::test_a_command_hook_on_pre_skill_shell_command_is_recognized_with_its_version_and_filter`
- When I configure a prompt or agent hook on `PreSkillShellCommand` and hooks are enabled, I see that Claude Code can't run it and blocks each injected shell command it matches. `test_claude_hook_pairs.py::test_prompt_and_agent_hooks_on_pre_skill_shell_command_say_they_block_matching_commands`
- When I configure a prompt or agent hook on `PreSkillShellCommand` and set `disableAllHooks` to `true`, in the same file or in a project file that overrides my user hook, I see the hook and its version note, and I don't see that it blocks commands. `test_claude_hook_pairs.py::test_a_disabled_prompt_or_agent_skill_hook_keeps_its_version_note_and_drops_the_blocking_effect`, `test_claude_hook_pairs.py::test_a_project_setting_that_disables_a_user_skill_hook_drops_the_blocking_effect`
- A hook whose `if` rule means it never runs gives no finding or gap, even when another file sets `disableAllHooks`. `test_claude_program_risks.py::test_hooks_that_never_run_give_no_finding_or_gap`

### Claude Code: Turning hooks on or off

- My user settings define a command hook and set `disableAllHooks` to `true`, and the project sets it to `false`. I see one Claude Code report with one program finding from my user file, no gaps, exit 0 and empty stderr. My user file's `disableAllHooks` is listed as overridden by the project file. `test_claude_program_risks.py::test_a_project_false_reenables_a_user_hook`
- My user settings define a command hook and the project sets `disableAllHooks` to `true`. I see the hook still listed from my user file, marked as turned off by the project file, with no active finding. One gap says `.claude/settings.local.json`, managed settings and `--settings` weren't read and could turn it back on. Exit 2, and stderr has only the incomplete-inspection line. `test_claude_program_risks.py::test_a_project_true_disables_a_user_hook_and_names_unread_overrides`
- The project sets `disableAllHooks` to `"yes"` and my user file sets `true` with a command hook. I see one Claude Code report with the user hook as an active finding from my user file. The only gap is the invalid project value, exit 2. `test_claude_program_risks.py::test_an_invalid_project_flag_is_a_gap_and_the_hooks_still_count`
- Files passed with `--config` keep their own `disableAllHooks`. `test_claude_program_risks.py::test_explicit_files_keep_their_own_disable_flag`
- An MCP tool hook is a gap only while it can run; one that `disableAllHooks` turns off is listed as off. `test_claude_program_risks.py::test_an_mcp_tool_hook_is_a_gap_only_while_it_can_run`
- My user settings turn hooks off and the project turns them back on. Setting `disableAllHooks` to `true` again in my user file leaves the finding in place, because the project file still wins. Changing the project file removes it. `test_claude_program_risks.py::test_turning_hooks_off_in_user_settings_does_not_override_the_project`

### Claude Code: Helper commands

- When I configure `apiKeyHelper` in the project file, I see why I might remove it from that file without seeing the command itself. `test_claude_api_key_helper_risk.py::test_api_key_helper_finding_names_its_file_and_withholds_the_command`
- When my user and project files both define an `apiKeyHelper` command, I see both settings in the catalog and one finding for the project file. When I remove the project setting, I see the finding for my user file. When I select both files with `--config`, I see a finding for each. `test_claude_api_key_helper_risk.py::test_discovery_reports_the_project_helper_and_falls_back_to_the_user_helper`
- When my `apiKeyHelper` value is blank or has the wrong type, I see how to fix or remove the setting. `test_claude_api_key_helper_risk.py::test_malformed_helper_explains_how_to_fix_it`
- When my project configures a helper, I see which file sets it and when Claude Code can run it. The command stays private. `test_claude_cloud_helpers_risk.py::test_each_project_helper_names_its_file_and_withholds_the_command`
- When both discovered files set the same helper, I see the user setting marked as overridden and a finding for the project setting. Files selected with `--config` keep separate findings. `test_claude_cloud_helpers_risk.py::test_project_helper_overrides_user_helper_only_during_discovery`
- When both discovered files set `fileSuggestion`, I see both settings and one finding for the project file. When I remove the project setting, I see the user finding. Either finding explains workspace trust. When I select both files with `--config`, I see a finding for each. `test_claude_file_suggestion_risk.py::test_precedence_fallback_trust_and_independent_files`
- When my project sets `disableAllHooks` to `true`, I see which file set it and where a higher-priority setting could still allow my `fileSuggestion` command to run. When I change the project setting to `false`, I see the finding again. `test_claude_file_suggestion_risk.py::test_a_project_disable_all_hooks_turns_off_a_user_file_suggestion`
- When an SSH command uses an ID already listed in `sshConfigs` in the same file, I see which connection needs a unique ID. `test_claude_ssh_host_commands_risk.py::test_ssh_command_id_already_used_in_ssh_configs_names_the_connection`
- When one SSH connection specifies a command and another needs repair, I see which connection to fix and where to check availability. `test_claude_ssh_host_commands_risk.py::test_selected_file_reports_a_configured_command_beside_an_invalid_connection`
- When my user settings turn off hooks, I see which setting can block my SSH connection commands. When I turn hooks back on, I see the finding again. `test_claude_ssh_host_commands_risk.py::test_user_hook_switch_changes_the_ssh_command_finding`
- When I configure `fileSuggestion` in my project, I see why I might remove the setting and which file to edit. `test_claude_file_suggestion_risk.py::test_file_suggestion_finding_names_its_file_and_withholds_the_command`
- When I set `processWrapper` in both my user and project files, I see when the user command can run and why the project setting is ignored. `test_claude_process_wrapper_risk.py::test_process_wrapper_finding_names_its_file_and_withholds_the_command`
- When I set `sshHostCommands` in both my user and project files, I see when the user command can run and why the project setting is ignored. `test_claude_ssh_host_commands_risk.py::test_ssh_host_commands_finding_names_its_file_and_withholds_the_command`
- When both discovered files set `statusLine`, I see both settings and one finding for the project file. When I remove the project setting, I see the user finding. Either finding explains workspace trust. When I select both files with `--config`, I see a finding for each. `test_claude_status_line_risk.py::test_precedence_fallback_trust_and_independent_files`
- When my project sets `disableAllHooks` to `true`, I see which file set it and where a higher-priority setting could still allow my `statusLine` command to run. When I change the project setting to `false`, I see the finding again. `test_claude_status_line_risk.py::test_a_project_disable_all_hooks_turns_off_a_user_status_line`
- When I configure `statusLine` in my project, I see why I might remove the setting and which file to edit. `test_claude_status_line_risk.py::test_status_line_finding_names_its_file_and_withholds_the_command`

## [invalid_hook_settings_say_what_to_fix] When a hook setting is invalid, I see which field to fix and no claim about what that hook can do.
Issue: https://github.com/chalkbadger/stay-safe/issues/263
Tests: [tests/invalid_hook_settings_say_what_to_fix/](../tests/invalid_hook_settings_say_what_to_fix/)

- When I give `timeout`, `async`, `asyncRewake` or `onFailure` an invalid value, I see one gap naming the field, the event, the group and each hook position, and the hook's program or network finding stays. `test_claude_hook_fields.py::test_each_malformed_field_gives_one_gap_naming_the_field_event_group_and_hook`, `test_claude_hook_fields.py::test_each_documented_hook_type_gives_a_gap_for_a_malformed_failure_setting`, `test_claude_hook_fields.py::test_a_malformed_failure_setting_on_an_mcp_tool_hook_is_named`, `test_claude_hook_fields.py::test_markdown_tells_the_reader_which_hooks_to_repair`, `test_claude_hook_fields.py::test_a_timeout_of_zero_or_less_says_to_set_a_number_above_zero`
- When I set a group's `matcher` to something other than text, I see one gap naming the group, each of its hooks marked invalid, and a repair that fits the event or says the event has no matcher. `test_claude_hook_fields.py::test_a_malformed_matcher_marks_each_child_invalid_and_drops_its_approval_claim`, `test_claude_hook_fields.py::test_a_malformed_matcher_repair_fits_the_event`, `test_claude_hook_fields.py::test_every_event_gets_the_matcher_advice_the_pinned_table_gives_it`, `test_claude_hook_fields.py::test_an_event_without_matcher_support_says_claude_code_documents_none`
- When I give a hook an invalid field, I see no claim that it can approve tool calls, and a valid hook beside it keeps its claim. `test_claude_hook_fields.py::test_every_malformed_field_drops_the_approval_claim_on_command_and_http_hooks`, `test_claude_hook_fields.py::test_a_malformed_async_hook_keeps_its_finding_and_drops_the_decision_claim`, `test_claude_hook_fields.py::test_two_malformed_hooks_share_one_gap_and_the_valid_sibling_keeps_its_claim`
- When I give an invalid field to a hook type our Claude Code run covered, I see that Claude Code skipped such a hook in our test; for other hook types, I see that stay-safe can't tell whether it runs. `test_claude_hook_fields.py::test_an_untested_hook_type_gets_no_claim_about_the_live_run`
- When I turn that hook off with `disableAllHooks`, I still see the gap and no note about running. `test_claude_hook_fields.py::test_a_disabled_hook_with_a_malformed_async_keeps_its_gap_and_drops_the_skip_note`
- When I set a valid value, or a field the hook type doesn't document, I see no gap. `test_claude_hook_fields.py::test_valid_field_values_give_no_gap`, `test_claude_hook_fields.py::test_fields_a_hook_type_does_not_document_are_not_checked_on_it`
- When I configure several hooks, or a hook with an invalid field, I see one entry per hook with its edit and where to make it. `test_claude_hook_fields.py::test_the_two_hook_sample_gives_each_hook_its_own_entry`
- When I give a hook an invalid optional field, I see which entry to repair and whether a matching hook was skipped in our test. `test_skipped_hook_fields.py::test_each_invalid_field_names_its_hook_and_limits_skip_evidence_to_observed_types`
- When I repair a field, I see the same independent findings and gaps as when I omit it. `test_skipped_hook_fields.py::test_repair_clears_only_the_field_gap_and_other_hook_types_ignore_the_field`
- When I give an HTTP hook a header value or a variable name of the wrong type, I see which field to repair. `test_skipped_hook_fields.py::test_container_fields_check_members_and_allow_empty_containers`
- When I remove the hook named in the decision warning, I see only the invalid sibling left to repair in that finding. `test_skipped_hook_fields.py::test_removing_only_the_decision_hook_leaves_the_invalid_shell_to_fix`
- When I configure an invalid hook beside a valid one, I see which hook to repair and what the valid hook can do. `test_skipped_hook_fields.py::test_invalid_hook_is_configured_only_and_valid_sibling_keeps_its_effect_and_edit`
- When I configure an invalid network or MCP tool hook, I see its configured destination remains subject to review. `test_skipped_hook_fields.py::test_http_finding_and_mcp_gap_do_not_say_the_invalid_hook_sends_or_calls`
- When I disable a hook with an invalid field, I see its repair without a claim about running it. `test_skipped_hook_fields.py::test_disabled_hook_keeps_its_repair_without_a_runtime_note`
- When I configure two invalid fields on one hook, I see which field has a recorded skip and which has an unknown outcome. `test_skipped_hook_fields.py::test_one_hook_keeps_observed_and_unobserved_field_outcomes_separate`
- When I export a field warning to SARIF, I see whether the affected hook was skipped in our test. `test_skipped_hook_fields.py::test_sarif_gap_distinguishes_a_recorded_prompt_skip_from_an_unverified_agent`

## [hooks_that_keep_work_going] I can see which hooks can keep Claude, a subagent or a teammate working, and how to remove each one.
Issue: https://github.com/chalkbadger/stay-safe/issues/292
Tests: [tests/hooks_that_keep_work_going/](../tests/hooks_that_keep_work_going/)

- When I configure a command or HTTP hook on `Stop`, `SubagentStop`, `TeammateIdle`, `TaskCompleted` or `TaskCreated`, I see what it can do on that event, and a `Notification` hook gets no such sentence. `test_claude_hook_effects.py::test_each_event_gets_the_effect_the_pinned_table_gives_it_and_no_other`, `test_claude_hook_effects.py::test_a_stop_command_hook_says_it_can_block_stopping_and_a_notification_one_does_not`
- When I put several command hooks in one `Stop` group, I see the sentence only on the hooks Claude Code waits for, not on `async` or `asyncRewake` hooks. `test_claude_hook_effects.py::test_each_decision_belongs_to_its_own_stop_handler`
- When I configure a prompt or agent hook, I see the sentence on `Stop` and `SubagentStop`, and on `TeammateIdle` for an agent hook or a prompt hook with `continueOnBlock` set to `true`. `test_claude_hook_effects.py::test_prompt_and_agent_hooks_get_the_effect_the_docs_give_their_event`
- When I turn hooks off with `disableAllHooks`, I see no such sentence. `test_claude_hook_effects.py::test_a_disabled_stop_hook_does_not_say_it_can_block_stopping`, `test_claude_hook_effects.py::test_a_disabled_prompt_hook_on_stop_does_not_say_it_can_block_stopping`, `test_claude_hook_effects.py::test_a_disabled_teammate_hook_gets_no_entry`
- When I give such a hook an invalid field, I see no such sentence. `test_claude_hook_effects.py::test_a_hook_with_an_invalid_field_makes_no_effect_claim`
- When I configure a `Stop` command hook, I see an entry saying it can keep Claude working and where to delete it. `test_claude_hook_effects.py::test_a_stop_command_hook_gets_its_own_entry_with_the_edit`
- When I configure a prompt or agent hook that can keep a teammate working, I see an entry under its setup line saying so and where to delete it. `test_claude_hook_effects.py::test_the_teammate_sample_shows_each_hook_that_keeps_the_teammate_working`

## [findings_say_what_to_do] Each finding explains what is wrong and what I can do.
Issue: https://github.com/chalkbadger/stay-safe/issues/12
Tests: [tests/findings_say_what_to_do/](../tests/findings_say_what_to_do/)

### Codex: Sandbox and approval

- When I select a server approval mode, I see when its tools can run without asking and where to request approval by default. `test_connected_tool_approval.py::test_server_modes_explain_their_distinct_approval_conditions_and_edit`
- When I change my server to request approval, I see which tool still has its own automatic approval. `test_connected_tool_approval.py::test_requesting_approval_for_the_server_keeps_only_the_tool_override_until_edited`
- When I configure Codex to skip a requested tool prompt, I see the two settings responsible in my report and exports. `test_connected_tool_approval.py::test_global_prompt_exception_names_both_settings_and_clears_when_either_changes`
- I get advice for each finding, including the setting to change and stricter options where supported. `test_what_to_do.py::test_each_finding_gives_lower_friction_then_stricter_option_then_how_to_change_it`
- When I inspect `never` with a supported sandbox mode or no mode, I see an edit that preserves or tightens the sandbox and learn that `on-request` can ask before running some commands Codex would block while ordinary commands can still run without asking. `test_what_to_do.py::test_commands_advice_never_loosens_the_configured_sandbox`
- When I turn prompts off without setting a sandbox mode, I see read-only first in the missing sandbox advice. `test_what_to_do.py::test_missing_sandbox_gap_leads_with_read_only_when_prompts_are_off`
- I select a permission profile in one file and can follow the approval finding and sandbox gap advice without replacing it. `test_what_to_do.py::test_profile_in_either_file_preserves_approval_and_gap_advice`
- I see that configured approvals do not establish what Codex will allow. `test_what_to_do.py::test_shared_note_keeps_approval_outcomes_unassessed_for_each_policy`
- When I use `danger-full-access` with `on-request`, I see which sandbox setting restricts commands. `test_what_to_do.py::test_full_access_command_finding_with_on_request_recommends_a_sandbox`
- When I see the full-access tool warning, I can copy the edit that lets Codex ask for approval. `test_what_to_do.py::test_full_access_tool_finding_offers_a_copyable_approval_edit_and_a_separate_sandbox_option`
- I follow the sandbox advice in a file with extra writable folders and see that the advice and the new report both tell me to review `writable_roots`. `test_what_to_do.py::test_following_the_sandbox_advice_with_writable_roots_leaves_them_to_review`
- I combine a `danger-full-access` file with another file that sets `read-only`, and every finding on the first file suggests `read-only`; with `on-request`, it says ordinary commands can still run without asking. `test_what_to_do.py::test_full_access_advice_matches_the_read_only_edit_when_another_file_sets_read_only`

### Codex: Saved approvals

- I see how to check whether Codex used each saved approval when stay-safe skips a line in its file. `test_plain_findings.py::test_unchecked_rules_put_the_startup_check_beside_each_saved_approval`
- I get this startup check only when the same file contains a saved approval and an unchecked line. `test_plain_findings.py::test_startup_check_needs_both_an_approval_and_unchecked_lines_in_its_file`

### Codex: Apps

- When I leave a named app to inherit its approval mode, I see which template supplied it. `test_connected_tool_approval.py::test_inherited_app_approval_names_the_template_until_the_app_sets_its_own_mode`
- I get a finding from `apps._default` and its advice says it covers apps my file doesn't name. `test_what_to_do.py::test_app_template_findings_cover_apps_the_file_does_not_name`

### Codex: Environment

- When I run the manual command in the local usage guide, I see variable names even when their values span several lines. `test_what_to_do.py::test_environment_check_lists_variable_names_without_values`
- When I read the environment warning, I see how to check a command in the Codex session I want to inspect. `test_what_to_do.py::test_environment_warning_offers_the_private_check_in_the_selected_session`

### Claude Code: Permissions

- I get advice for each Claude Code finding, naming the setting to change and how to check it. `test_claude_advice.py::test_each_claude_code_finding_says_what_to_change_where_and_how_to_check`
- I see how to remove broad WebFetch access without adding sandbox hosts, with the versions that honor a domain wildcard. `test_claude_advice.py::test_all_domain_rule_gets_broad_advice_and_distinct_evidence`
- I see that the auto-mode edit applies to user settings when I select a Claude Code settings file. `test_claude_advice.py::test_auto_mode_edit_is_conditional_on_user_settings`

### Claude Code: Switching out of auto or bypass mode

- When I leave bypass mode in a Claude Code settings file, I see whether its sandbox settings can still let eligible Bash commands run without a prompt. `test_claude_advice.py::test_switching_mode_explains_the_sandbox_approval_left_in_each_file`
- When I discover sandbox auto-approval in another settings file, I see which setting can still let eligible Bash commands run without a prompt after I leave bypass mode. `test_claude_advice.py::test_discovery_names_the_sandbox_setting_that_survives_a_bypass_mode_edit`
- When I read the advice for leaving auto mode, I see whether eligible sandboxed Bash commands can still run without a prompt. `test_claude_advice.py::test_auto_mode_advice_identifies_bash_auto_approval_that_survives_the_edit`
- When I leave auto or bypass mode, I can tell from either JSON or Markdown which sandbox settings were checked and where an override could change the result. `test_claude_advice.py::test_auto_and_bypass_sandbox_advice_use_the_checked_files_in_json_and_markdown`
- When I leave auto or bypass mode and stay-safe cannot inspect the shared project settings, I know to check that file before choosing where to change sandbox approval. `test_claude_advice.py::test_an_uninspected_shared_file_changes_where_to_check_sandbox_approval_first`
- When I discover a project file that requests bypass, I see which versions can honor it and where to check what selects the session mode. `test_claude_advice.py::test_project_bypass_advice_checks_the_version_and_applicable_mode_source`

### Claude Code: Hooks

- I get advice for a Claude Code hook finding, naming the setting to remove and, for a project file, how to see who changed it. `test_claude_advice.py::test_program_settings_say_how_to_remove_them_and_where_to_look`

### Claude Code: Helper commands

- When I open a credential helper, file suggestion or status line finding, I see the setting to remove from my user settings or the file I selected. `test_claude_advice.py::test_command_edits_name_the_user_file_or_selected_snapshot`

## [runs_without_a_coding_agent] I can run stay-safe without an agent and get guidance if my Python is too old.
Issue: https://github.com/chalkbadger/stay-safe/issues/3
Tests: [tests/runs_without_a_coding_agent/](../tests/runs_without_a_coding_agent/)

- When I run the cloud quickstart, I can distinguish a missing checkout or scanner from an inspection gap in a returned report. `test_readme.py::test_cloud_quickstart_distinguishes_stopped_setup_from_scanner_status`

- When I run the Git or ZIP preview from my project with Apple's Python 3.9, I see its Claude Code hook and the scan adds no files to my home folder. `test_readme.py::test_git_and_zip_quickstarts_report_the_hook_in_my_project`
- When I scan a valid or malformed Codex file on Python 3.9 or 3.10, I get the same JSON report and exit status as on Python 3.11. `test_python_compatibility.py::test_supported_python_reports_valid_and_malformed_codex_files`
- I use an older Python and see an available supported command. `test_python_entry.py::test_too_old_python_names_the_newest_python_on_the_path_and_exits_2`
- I have no supported Python command and get setup guidance. `test_python_entry.py::test_too_old_python_without_a_recognized_command_links_setup_and_exits_2`
- I run the installed package and get the checkout's report, with saving in my working directory. `test_package.py::test_wheel_and_sdist_keep_report_resources_revision_and_safe_current_directory_save`

## [overview_lists_findings_first] I can scan the report and reach each finding's details.
Issue: https://github.com/chalkbadger/stay-safe/issues/82
Tests: [tests/overview_lists_findings_first/](../tests/overview_lists_findings_first/)

- I see the same two numbered lists in the Claude Markdown overview and saved page. `test_overview.py::test_claude_finding_groups_keep_numbered_lists_in_markdown_and_html`
- When I scan two startup hooks alongside two hooks that can decide a tool call, I see the two decision hooks counted in both the terminal and the saved page. `test_terminal.py::test_command_hook_overviews_count_only_hooks_that_can_decide`
- When I scan local Claude Code findings for a credential helper, file suggestions or a status line, I see where each command comes from and when it can run. `test_overview.py::test_claude_command_titles_name_the_source_and_trigger`
- When I fix two quoted server switches one at a time, I see only the edits still needed until both servers are listed as off. `test_report_layout.py::test_fixing_server_switches_one_at_a_time_removes_only_the_completed_edits`
- When I quote `true` for a server switch, I see how to turn that server on. `test_report_layout.py::test_quoted_true_shows_the_unquoted_edit_to_turn_the_server_on`
- When I enter a server switch value with no clear on or off choice, I see both valid edits. `test_report_layout.py::test_an_unrecognized_switch_value_offers_both_unquoted_choices`
- When I mistype a switch under a server name the report withholds, I see which server table to edit. `test_report_layout.py::test_server_switch_edits_for_private_names_identify_the_table_without_revealing_the_name`
- When I give a command server `http_headers`, I see the edit under config problems before the findings. `test_report_layout.py::test_rejected_server_header_opens_with_the_edit_and_counts_once`
- When I remove just the rejected header setting, I see the server's program finding alongside the check for writable folders. `test_report_layout.py::test_fixing_only_the_header_keeps_the_folder_question_and_reveals_the_program`
- When I select two files that omit `sandbox_mode`, I see the repair-first instruction only for the file with the rejected header. `test_report_layout.py::test_only_the_file_with_the_rejected_header_gets_the_repair_first_instruction`
- When I read the Codex overview, I see where my settings let commands change files without asking me. `test_overview.py::test_command_overview_explains_what_each_configured_sandbox_allows`
- I see every finding once in the documented order, with matching details. `test_overview.py::test_every_finding_appears_once_in_policy_order_with_matching_details`
- I see how many findings concern network access, credentials, or connected tools when that group appears. `test_overview.py::test_network_credentials_and_tools_group_uses_topic_and_count`
- I follow identical titles from different files and reach the correct details. `test_overview.py::test_two_files_with_the_same_title_keep_their_labels_and_each_link_reaches_its_own_finding`
- I get no findings and still see the incomplete checks and warning against assuming safety. `test_overview.py::test_no_findings_does_not_imply_safety_or_hide_incomplete_checks`
- I read the terminal report without Markdown markers, with source links available. `test_terminal.py::test_terminal_default_is_plain_with_links_and_private_values_withheld`

## [share_without_exposing_secrets] My report withholds commands, addresses, tokens and environment values; names need checking before sharing.
Issue: https://github.com/chalkbadger/stay-safe/issues/1
Tests: [tests/share_without_exposing_secrets/](../tests/share_without_exposing_secrets/)

- When I check headers locally, I can share any report format without exposing private header names or values. `test_header_privacy.py::test_checked_header_values_and_private_names_stay_out_of_every_cli_output`

- When I share a report for a server in a named environment, I see the server name while the environment ID and command stay private in every report format. `test_report.py::test_named_environment_and_command_are_withheld_in_all_report_formats`
- When I share a report about a command or URL on the reserved Apps server, I see neither private value in any format. `test_apps_server_transport.py::test_reserved_server_transport_values_are_withheld_in_each_format`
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

- When I follow the example command in the Claude Code report, I see the credential-helper finding from my selected settings file. `test_select_claude_settings.py::test_report_command_finds_the_selected_files_credential_helper`
- When I open command help, I see how to select Claude Code settings and what repeating the file option does. `test_select_claude_settings.py::test_help_explains_agent_selection_and_independent_files`
- When I run default discovery in a project with only `.claude/settings.local.json`, I see that the file was left unread. `test_agents.py::test_default_run_names_a_project_local_only_file_without_opening_it`
- When I start in a Git subfolder with local settings at the root and in my starting folder, I see both unread locations. `test_local_settings.py::test_subfolder_discovery_names_both_root_and_starting_copies`
- When I scan a linked worktree, I see the unread main-checkout location in each report format without exposing private paths or opening the settings file. `test_local_settings.py::test_worktree_discovery_reports_the_unread_main_checkout_file_privately`
- When I scan a repository whose metadata cannot locate the local settings file, I see the uncertainty alongside any copy in my starting folder. `test_local_settings.py::test_uncertain_location_keeps_the_starting_copy_visible`
- When I run discovery with no agent settings and an unreadable Git location, I still see the default Codex report. `test_local_settings.py::test_an_unresolved_git_marker_alone_keeps_the_default_codex_report`
- When I start outside Git or in a repository rooted at my home, I see no warning for a local file found only in a parent folder. `test_local_settings.py::test_outside_git_and_home_root_ignore_a_parent_copy`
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
