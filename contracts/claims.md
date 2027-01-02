# stay-safe claims

## Contents

### Run a scan

- [Run without an agent and find a compatible Python](#runs_without_a_coding_agent-i-can-run-stay-safe-without-an-agent-and-get-guidance-if-my-python-is-too-old)
- [Scan Codex and Claude Code together or choose one with `--agent`](#check_every_installed_agent-i-can-check-my-codex-and-claude-code-settings-in-one-run-or-choose-one-agent-with---agent)
- [Read local Claude Code activity](#read_claude_activity-i-can-see-recorded-claude-code-agents-and-their-starters-for-my-project-and-dates)
- [Find and cancel old logins](#find_old_logins-i-can-find-files-that-may-hold-a-login-and-see-where-to-cancel-it)
- [Compare a project's model destination with your saved review](#compare_reviewed_model_destination-i-can-save-a-private-review-of-a-projects-model-destination-and-later-see-whether-it-was-added-changed-removed-or-stayed-the-same)
- [Scan without changing your settings](#nothing_in_my_setup_changes-i-can-scan-without-changing-my-settings)
- [Confirm and undo Claude Code changes](#confirm_claude_changes-i-can-confirm-and-undo-claude-code-shell-rules-in-my-terminal)
- [Check the repository you meant to open](#check_the_repository_i_expected-when-i-name-the-github-repository-i-meant-to-open-i-see-whether-this-checkouts-configured-origin-matches-it)

### Read the report

- [Jump from the overview to a finding](#overview_lists_findings_first-i-can-scan-the-report-and-reach-each-findings-details)
- [Find which settings to change in a Claude Code report](#group_claude_report_changes-i-can-see-which-settings-to-change-to-address-claude-code-findings)
- [Identify configured settings, saved approvals and defaults](#see_every_connection_and_setting-i-see-supported-settings-and-saved-approvals-from-my-files-with-defaults-identified)
- [Find the setting that triggered a warning](#each_risk_shows_its_cause-each-warning-identifies-the-setting-and-evidence-behind-it)
- [Read the same finding wording in Markdown, JSON and SARIF](#same_finding_words_in_each_format-i-read-the-same-finding-words-in-markdown-json-and-sarif)
- [Find the suggested fix for a finding](#findings_say_what_to_do-each-finding-explains-what-is-wrong-and-what-i-can-do)
- [See what still needs checking](#understand_inspection_limits-i-can-tell-what-the-report-establishes-and-what-needs-further-checking)
- [Follow a rule to its evidence and challenges](#follow_rule_evidence-i-can-follow-a-finding-to-its-rules-evidence-and-challenges)

### Check specific settings

- [Find where commands can reach your credentials](#see_where_commands_reach_credentials-i-see-where-commands-can-reach-my-credentials-without-the-report-showing-them)
- [See whether a file you select could be read and sent out](#see_if_a_selected_file_could_leave-i-can-select-one-project-file-and-see-whether-each-agent-could-read-it-and-send-it-out-by-command-or-message)
- [See whether code you run could read your other projects](#see_if_code_could_read_other_projects-i-can-select-folders-beside-my-project-and-see-whether-code-run-in-it-could-read-them)
- [See what Claude Code can do without asking](#see_what_claude_code_does_without_asking-i-see-what-claude-code-can-do-without-asking-me-including-in-auto-mode)
- [See how messages from other Claude Code sessions reach me](#see_how_other_sessions_reach_claude-i-see-what-claude-code-does-with-messages-from-my-other-sessions)
- [Find Claude Code instruction files above my project](#see_instructions_above_my_claude_project-i-see-which-instruction-files-above-my-project-can-reach-claude-code-sessions-started-in-it)
- [Find Claude Code instruction imports outside my working folder](#see_external_claude_instruction_imports-i-see-which-claude-code-instruction-files-import-from-outside-my-working-folder)
- [Find hidden text in instruction files](#see_hidden_claude_instruction_text-i-see-which-instruction-files-and-imports-contain-hidden-text)
- [Find project instructions to run a program while skipping review](#see_project_instructions_to_run_without_review-i-see-where-a-project-instruction-asks-an-agent-to-run-a-program-while-skipping-review)
- [Find model responses passed to a shell](#see_model_shell_calls-i-see-where-project-scripts-pass-model-responses-to-a-shell)
- [Find project scripts that request agent launches with checks off](#see_project_launches_with_checks_off-i-see-where-project-scripts-request-agent-launches-with-checks-off)
- [Find where your sandbox ends](#see_what_the_sandbox_stops-i-see-where-my-sandbox-ends)
- [Block a warned MCP server in Claude Code](#block_warned_servers-i-can-confirm-a-block-for-a-claude-code-server-that-matches-an-open-warning)
- [Confirm tested Bash worktree removals](#receive_claude_code_worktree_warning-i-can-confirm-tested-bash-worktree-removals-with-the-plugin-active)
- [See when a Codex patch targets an extra writable folder](#receive_codex_writable_root_warning-with-the-codex-plugin-active-i-see-a-warning-when-a-patch-targets-an-extra-writable-folder-outside-my-project)
- [See what your hooks can do](#see_what_my_hooks_can_do-i-see-what-my-hooks-can-do)
- [See what plugins and MCP servers add](#see_what_plugins_and_mcp_servers_add-i-see-what-my-plugins-and-mcp-servers-add)
- [Ship a sourced read-only catalog](#maintain_mcp_read_only_catalog-i-can-ship-a-sourced-catalog-of-mcp-read-only-settings-and-warnings)
- [Ship current chalkbadger data](#ship_current_chalkbadger_data-i-can-prepare-a-release-with-the-current-published-chalkbadger-data)
- [See when Codex won't load your settings](#see_when_codex_skips_my_settings-i-see-when-codex-wont-load-my-settings)
- [See when Claude Code skips settings in a parent folder](#see_when_claude_code_skips_my_settings-i-see-when-claude-code-skips-settings-in-a-parent-folder)

### Share and verify a report

- [See what stays private and which names to review before sharing](#share_without_exposing_secrets-my-report-withholds-commands-addresses-tokens-and-environment-values-names-need-checking-before-sharing)
- [Export findings and inspection gaps to SARIF](#export_private_sarif-i-can-share-findings-and-inspection-gaps-in-sarif-configuration-names-can-appear-in-the-export-private-input-paths-and-command-details-are-withheld)
- [Reproduce a report from the same code and files](#anyone_can_recheck_a_report-i-can-identify-the-code-that-made-a-report-and-reproduce-it-from-the-same-files)
- [Report a problem, suggest an idea or challenge a finding](#find_feedback-i-can-report-a-problem-suggest-an-idea-or-challenge-a-finding-without-sharing-private-files)

### For maintainers: follow agent releases

- [Find Codex releases that changed the settings or sources behind the report](#track_codex_releases-i-can-see-which-new-codex-releases-changed-the-sources-or-configuration-fields-behind-the-report)
- [See how a Codex release affects your report and what remains unchecked](#read_codex_release_review-i-can-follow-a-release-review-to-see-which-changes-affect-my-report-and-which-settings-stay-safe-leaves-unchecked)
- [Run the open cases and their controls](#check_open_cases-i-can-check-which-open-codex-reporting-bugs-still-reproduce)

### For maintainers: contribute incidents

- [Add independent incident reports](#independent_incidents-i-can-add-an-incident-and-cite-it-without-renumbering-when-another-incident-merges-first)

## [runs_without_a_coding_agent] I can run stay-safe without an agent and get guidance if my Python is too old.
Issue: https://github.com/chalkbadger/stay-safe/issues/3
Tests: [tests/runs_without_a_coding_agent/](../tests/runs_without_a_coding_agent/)

### Quickstarts from the README and usage guide
Tests: [test_readme.py](../tests/runs_without_a_coding_agent/test_readme.py)

- Running the Git or ZIP quickstart in my project reports my project's `SessionStart` hook. <!-- test_readme.py::test_git_and_zip_quickstarts_report_the_hook_in_my_project -->
- The Git or ZIP quickstart adds no files to my home folder. <!-- test_readme.py::test_git_and_zip_quickstarts_report_the_hook_in_my_project -->
- The Claude Code Cloud quickstart says "No scan ran" without the checkout or scanner. <!-- test_readme.py::test_cloud_quickstart_distinguishes_stopped_setup_from_scanner_status -->
- The Claude Code Cloud quickstart reports "It isn't a list" for a numeric `permissions.allow`. <!-- test_readme.py::test_cloud_quickstart_distinguishes_stopped_setup_from_scanner_status -->

### Installing and running the stay-safe package
Tests: [test_package.py](../tests/runs_without_a_coding_agent/test_package.py)

- The user settings edit keeps my installed or module command and agent selection when I rescan. <!-- test_package.py::test_usage_guide_virtual_environment_commands_run_the_installed_scanner -->
- The usage guide's virtual-environment commands report my project's `SessionStart` hook. <!-- test_package.py::test_usage_guide_virtual_environment_commands_run_the_installed_scanner -->
- The full-path command after a pip `--user` install ignores my project's own `stay_safe` folder. <!-- test_package.py::test_usage_guide_full_path_command_runs_the_user_install_not_project_code -->
- The installed package prints the same report as the checkout for my Codex settings. <!-- test_package.py::test_wheel_and_sdist_keep_report_resources_revision_and_safe_current_directory_save -->
- `--save` with the installed package writes `stay-safe-report.html` in the folder where I ran it. <!-- test_package.py::test_wheel_and_sdist_keep_report_resources_revision_and_safe_current_directory_save -->
- The wheel includes the same chalkbadger data bytes as the checkout. <!-- test_package.py::test_wheel_keeps_the_bundled_matching_data_byte_for_byte -->
- Installing with pip for Python 3.8 prints the two error lines the usage guide quotes. <!-- test_package.py::test_pip_prints_the_quoted_error_for_a_python_older_than_the_package_supports -->

### Supported and unsupported Python versions
Tests: [test_python_compatibility.py](../tests/runs_without_a_coding_agent/test_python_compatibility.py), [test_python_entry.py](../tests/runs_without_a_coding_agent/test_python_entry.py)

- Python 3.9 and 3.10 report valid and malformed Codex files exactly as Python 3.11 does. <!-- test_python_compatibility.py::test_supported_python_reports_valid_and_malformed_codex_files -->
- An unsupported Python tells me to rerun with the newest Python on my path, `python3.12`. <!-- test_python_entry.py::test_too_old_python_names_the_newest_python_on_the_path_and_exits_1 -->
- With no supported Python command to recommend, an unsupported Python links to setup instructions. <!-- test_python_entry.py::test_too_old_python_without_a_recognized_command_links_setup_and_exits_1 -->
- An unsupported Python stops with exit status 1. <!-- test_python_entry.py::test_too_old_python_without_a_recognized_command_links_setup_and_exits_1 -->

## [check_every_installed_agent] I can check my Codex and Claude Code settings in one run or choose one agent with `--agent`.
Issue: https://github.com/chalkbadger/stay-safe/issues/163
Tests: [tests/check_every_installed_agent/](../tests/check_every_installed_agent/)

### Which agents a plain run checks
Tests: [test_agents.py](../tests/check_every_installed_agent/test_agents.py), [test_project_agent_selection.py](../tests/check_every_installed_agent/test_project_agent_selection.py), [test_mcp_json.py](../tests/check_every_installed_agent/test_mcp_json.py), [test_native_readers.py](../tests/check_every_installed_agent/test_native_readers.py)

- A plain run reports on both agents when each has settings, in my home folder or my project. With settings for one, outside a Claude Code session, I get that report. <!-- test_agents.py::test_default_run_reports_every_installed_agent, test_project_agent_selection.py::test_without_agent_homes_or_a_project_file_the_codex_fallback_still_runs, test_agents.py::test_claude_only_home_keeps_just_its_report_even_with_account_and_extensions, test_agents.py::test_without_a_claude_folder_the_default_run_is_the_codex_report, test_project_agent_selection.py::test_a_project_hook_is_reported_without_a_claude_home, test_mcp_json.py::test_default_run_lists_the_server_of_an_mcp_json_only_project, test_native_readers.py::test_fixture_home_reports_both_agents_in_markdown_and_json -->
- With no agent settings, outside a Claude Code session, I get the default Codex report. <!-- test_project_agent_selection.py::test_without_agent_homes_or_a_project_file_the_codex_fallback_still_runs, test_agents.py::test_neither_home_keeps_codex_defaults_and_any_explicit_claude_gap -->
- When my project's one settings file is `.claude/settings.local.json`, I get a Claude Code report that says it was not inspected. <!-- test_agents.py::test_default_run_names_a_project_local_only_file_without_opening_it -->
- Adding `--workspace` keeps the Codex report, which says when no Codex configuration file was found. <!-- test_project_agent_selection.py::test_workspace_keeps_the_codex_report_beside_claude_code_settings -->

### Choosing one agent or file on the command line
Tests: [test_agents.py](../tests/check_every_installed_agent/test_agents.py), [test_select_claude_settings.py](../tests/check_every_installed_agent/test_select_claude_settings.py), [test_native_readers.py](../tests/check_every_installed_agent/test_native_readers.py)

- `--agent claude` gives the Claude Code report alone, reading the folder `CLAUDE_CONFIG_DIR` names when I set it. <!-- test_agents.py::test_agent_claude_reports_only_claude_code, test_agents.py::test_claude_config_dir_selects_the_claude_folder -->
- Without a Claude Code folder, that report says the folder was not found, and still lists servers from `~/.claude.json` or `.mcp.json`. <!-- test_agents.py::test_agent_claude_without_its_folder_says_the_folder_was_not_found, test_agents.py::test_without_a_claude_folder_the_gap_names_the_folder_and_servers_are_listed -->
- The help says `--config` reads Codex settings unless I add `--agent claude`, and checks each file I select independently. <!-- test_select_claude_settings.py::test_help_explains_agent_selection_and_independent_files -->
- Selecting both agents with `--config`, or adding `--rules` to `--agent claude`, stops with a message that says what to change. <!-- test_agents.py::test_selected_files_need_exactly_one_agent_and_rules_need_codex -->
- `.claude.json` and `.credentials.json` stay unopened when I pass them to `--config` or `--rules`. <!-- test_agents.py::test_selected_account_file_never_reaches_the_opener -->
- A settings file I select stays unread and is listed under Not checked when it is a link, or on Windows sits behind a folder junction. <!-- test_native_readers.py::test_linked_settings_are_reported_as_unread_in_both_formats -->
- The report's suggested command for checking a settings file finds a configured `apiKeyHelper`. <!-- test_select_claude_settings.py::test_report_command_finds_the_selected_files_credential_helper -->

### When a home folder is missing or unusual
Tests: [test_agents.py](../tests/check_every_installed_agent/test_agents.py), [test_account_home.py](../tests/check_every_installed_agent/test_account_home.py), [test_codex_home_selection.py](../tests/check_every_installed_agent/test_codex_home_selection.py)

- When the Claude Code folder is missing, isn't a folder or can't be checked, I still get my Codex findings. <!-- test_agents.py::test_bad_configured_claude_home_keeps_codex_findings_and_reports_gap, test_agents.py::test_inaccessible_claude_directory_keeps_the_other_report -->
- With `HOME` unset, stay-safe finds my Claude Code settings in my account's home folder. An empty `HOME` gives no findings from there. <!-- test_account_home.py::test_an_unset_home_finds_the_claude_settings_in_the_account_home, test_account_home.py::test_an_empty_home_does_not_use_the_account_home -->
- When `CODEX_HOME` has an invalid name, Codex settings come from `~/.codex`. A valid name with accents still works. <!-- test_codex_home_selection.py::test_non_unicode_override_reads_and_labels_the_default_codex_files, test_codex_home_selection.py::test_existing_non_unicode_folder_reads_and_labels_the_default_codex_files, test_codex_home_selection.py::test_valid_utf8_override_keeps_its_original_filesystem_path, test_codex_home_selection.py::test_windows_home_lookup_accepts_paired_surrogates_and_ignores_unpaired_ones -->
- With Claude Code settings alone, an invalid `CODEX_HOME` name still gives the Claude Code report. <!-- test_codex_home_selection.py::test_non_unicode_override_does_not_select_codex_in_a_claude_only_home -->

### Claude Code private approvals
Tests: [test_local_settings.py](../tests/check_every_installed_agent/test_local_settings.py), [test_private.py](../tests/check_every_installed_agent/test_private.py)

- With `--include-private`, my private and user approvals show the same path to other people as shared and user approvals. <!-- test_private.py::test_discovery_combines_private_approvals_in_either_direction_but_selections_stay_separate -->
- With `--include-private`, I see the same model address, mode, hook, MCP approval and sandbox findings when I move the setting from shared to private settings. <!-- test_private.py::test_private_and_shared_settings_report_the_same_supported_findings -->
- A malformed private permission list leaves a gap alongside my model address warning. <!-- test_private.py::test_invalid_permission_list_does_not_hide_a_private_address_warning -->
- The warning about waiting for workspace trust appears on my shared allow rule and stays off the same rule in my private file. <!-- test_private.py::test_private_allow_rule_does_not_claim_the_shared_workspace_trust_hold -->
- From a Git subfolder on Linux or macOS, I see the repository root named separately from the private file path. <!-- test_local_settings.py::test_private_file_location_keeps_the_checkout_outside_the_path -->
- With `--include-private`, a copied worktree marker leaves the private settings location unchecked. <!-- test_local_settings.py::test_private_scan_rejects_redirect_to_another_worktrees_main_checkout -->
- An abbreviated flag won't opt me into reading private approvals. <!-- test_private.py::test_abbreviated_private_flag_cannot_opt_in -->
- With no private copy, the flag leaves my full report unchanged. <!-- test_private.py::test_absent_private_copy_changes_no_full_report -->
- When a private copy can't be checked, I see its gap even if another copy was read. <!-- test_private.py::test_private_open_failure_is_a_gap, test_private.py::test_bad_private_copies_keep_a_gap_and_withhold_details, test_local_settings.py::test_include_private_keeps_each_root_and_starting_gap_separate -->

- On macOS and Linux, from a Git subfolder a plain scan shows that local settings there and at the repository root were not read, and where the copies are. <!-- test_local_settings.py::test_subfolder_discovery_names_both_root_and_starting_copies -->
- On macOS and Linux, from a linked worktree I see the same for the main checkout, with my folder names withheld. <!-- test_local_settings.py::test_worktree_discovery_reports_the_unread_main_checkout_file_privately -->
- The report links once to manual Git checks for these files. <!-- test_local_settings.py::test_subfolder_discovery_names_both_root_and_starting_copies, test_local_settings.py::test_worktree_discovery_reports_the_unread_main_checkout_file_privately -->
- With empty user settings and a repository-root copy that is unread or can't be located, the report holds back its advice on turning on the sandbox and choosing a permission mode. <!-- test_local_settings.py::test_unread_root_or_unknown_location_withholds_sandbox_and_mode_messages -->
- With a broken `.git` file, I see that the file's location couldn't be checked, and my starting folder's copy is still listed. <!-- test_local_settings.py::test_uncertain_location_keeps_the_starting_copy_visible -->
- A broken `.git` file alone still gives the default Codex report. <!-- test_local_settings.py::test_an_unresolved_git_marker_alone_keeps_the_default_codex_report -->
- From a subfolder, a copy in a parent folder outside Git, or in a home folder that is the Git root, gives no warning. <!-- test_local_settings.py::test_outside_git_and_home_root_ignore_a_parent_copy -->

## [read_claude_activity] I can see recorded Claude Code agents and their starters for my project and dates.
Issue: https://github.com/chalkbadger/stay-safe/issues/1760
Tests: [tests/read_claude_activity/](../tests/read_claude_activity/)

### What I see
Tests: [test_activity.py](../tests/read_claude_activity/test_activity.py)

- For a project and dates I choose, I see each main session and its helpers, with a first line that counts sessions by starter and totals the helpers. <!-- test_activity.py::test_starters_and_scope, test_activity.py::test_order_and_grouping, test_activity.py::test_valid_history_outside_window -->
- When a session's first prompt records how it started, I see `you`, `you, in the desktop app`, or `a program` for `claude -p` or the SDK. <!-- test_activity.py::test_recorded_parent_after_selection, test_activity.py::test_first_prompt_metadata, test_activity.py::test_older_prompt_labels, test_activity.py::test_typed_version_boundary, test_activity.py::test_program_version_boundary -->
- A session another session started names that parent, or says the parent is outside my selection. <!-- test_activity.py::test_recorded_parent_after_selection, test_activity.py::test_order_and_grouping -->
- Helpers from another agent or a script are labeled when their records show it. If all came from another agent, I see only a count. <!-- test_activity.py::test_starters_and_scope, test_activity.py::test_parent_agent_without_tool_id -->
- A session still counts after it moves into a subfolder, and a helper in a worktree counts with its main session. <!-- test_activity.py::test_scope_follows_main, test_activity.py::test_helper_scope -->
- Another project's session and helper stay out, even when both projects share a storage folder. <!-- test_activity.py::test_collision -->

### What the records can't show
Tests: [test_activity.py](../tests/read_claude_activity/test_activity.py)

- I see that a missing record doesn't mean nothing ran, and that an agent running as me can change these records. <!-- test_activity.py::test_starters_and_scope -->
- When the first prompt's details or a parent marker leave the starter unclear, I see `starter not recorded`, even if a later prompt is clear. <!-- test_activity.py::test_starters_and_scope, test_activity.py::test_first_prompt_metadata, test_activity.py::test_broken_records_clear_starter, test_activity.py::test_older_prompt_labels, test_activity.py::test_launch_id, test_activity.py::test_conflicting_sources, test_activity.py::test_missing_parent_uuid -->
- A broken or conflicting parent marker names no parent and is listed under Not checked. The same goes for sessions that name each other as parent. <!-- test_activity.py::test_rejects_unreliable_parent, test_activity.py::test_cyclic_links -->
- A clear first prompt keeps its starter after compaction, `/clear`, unfamiliar records or later damage. <!-- test_activity.py::test_other_row_types_preserve_starters, test_activity.py::test_continuations, test_activity.py::test_later_damage -->
- With a launch link of unknown origin, I still see who typed the first prompt, and the link is listed under Not checked. <!-- test_activity.py::test_launch_id, test_activity.py::test_launch_and_unsupported_links -->

### What goes under Not checked
Tests: [test_activity.py](../tests/read_claude_activity/test_activity.py)

- Missing, damaged or unsupported history is listed under Not checked, with counts by problem. Sessions and helpers it can read still appear. <!-- test_activity.py::test_incomplete, test_activity.py::test_damaged_lines_keep_neighbor_and_flag_gaps, test_activity.py::test_preserves_helper, test_activity.py::test_only_selected_regular_files, test_activity.py::test_artifact_limits, test_activity.py::test_gap_counts, test_activity.py::test_later_damage, test_activity.py::test_session_artifacts, test_activity.py::test_bad_identity -->
- Links to other files, including hard links, stay unread and are listed as not checked. <!-- test_activity.py::test_only_selected_regular_files, test_activity.py::test_hard_linked_transcript -->
- After an oversized line, the rest of that file is left out and I see that it stopped there. <!-- test_activity.py::test_oversized_line -->

### Privacy
Tests: [test_activity.py](../tests/read_claude_activity/test_activity.py)

- My message text, including a login inside it, stays out of the output and errors. <!-- test_activity.py::test_starters_and_scope -->
- Conversation titles, model logs and tool results stay unopened. <!-- test_activity.py::test_title_prefix_and_model_logs, test_activity.py::test_session_artifacts -->
- The command writes no files and opens no network connection. <!-- test_activity.py::test_only_selected_regular_files -->
- My usual scan leaves conversations unread. <!-- test_activity.py::test_plain_scan -->

### Running it
Tests: [test_activity.py](../tests/read_claude_activity/test_activity.py)

- Missing arguments or invalid dates show me how to run the command. <!-- test_activity.py::test_arguments -->

## [find_old_logins] I can find files that may hold a login and see where to cancel it.
Issue: https://github.com/chalkbadger/stay-safe/issues/1831
Tests: [tests/find_old_logins/](../tests/find_old_logins/)

### Running the checklist
Tests: [test_logins.py](../tests/find_old_logins/test_logins.py)

- When I run `stay-safe logins`, I see each familiar file once with the UTC month the file changed. <!-- test_logins.py::test_file_months_without_opening_files_or_contacting_accounts, test_logins.py::test_utc_month_ends_and_unrepresentable_timestamp -->
- My files stay unopened and their contents stay private while the checklist runs offline without starting account tools. <!-- test_logins.py::test_file_months_without_opening_files_or_contacting_accounts -->
- I see locations I cannot check and system credential stores under Not checked. <!-- test_logins.py::test_denied_and_non_file_locations, test_logins.py::test_empty_home_still_points_to_account_controls, test_logins.py::test_utc_month_ends_and_unrepresentable_timestamp, test_logins.py::test_linked_parent_stops_before_key_metadata -->
- Even when no familiar files turn up, I see where to review GitHub and npm access and how to sign out of GitHub CLI. <!-- test_logins.py::test_empty_home_still_points_to_account_controls -->
- I see which logins to review first and why deleting a file leaves copies usable. <!-- test_logins.py::test_priorities_and_revocation_with_files_present -->
- If I add scan options or a path, I see how to run the checklist on its own. <!-- test_logins.py::test_rejects_scan_options_and_paths -->

## [compare_reviewed_model_destination] I can save a private review of a project's model destination and later see whether it was added, changed, removed or stayed the same.
Issue: https://github.com/chalkbadger/stay-safe/issues/1911
Tests: [tests/compare_reviewed_model_destination/](../tests/compare_reviewed_model_destination/)

### Comparing with my saved review
Tests: [test_transitions.py](../tests/compare_reviewed_model_destination/test_transitions.py), [test_origin.py](../tests/compare_reviewed_model_destination/test_origin.py)

- After `stay-safe destination save`, `stay-safe destination` tells me the project now sets a model address, that its destination changed, that it is the same or that it no longer sets one. A difference exits 3 and stays reported on every comparison until I save again; comparing writes no review. <!-- test_transitions.py::test_saved_review_reports_added_changed_same_and_removed_without_accepting_the_current_destination -->
- Only the scheme, host and effective port of `ANTHROPIC_BASE_URL` in `.claude/settings.json` count. A different host case or an explicit default port is the same destination; a different scheme, host or port is a change. <!-- test_origin.py::test_scheme_host_and_effective_port_decide_the_result_and_host_case_or_default_port_alone_do_not -->
- When only the path or query differs, I see that the destination is the same and that only the scheme, host and port were compared, never that the route or address is unchanged. <!-- test_origin.py::test_a_path_or_query_difference_is_the_same_destination_and_the_wording_stays_with_the_destination -->
- Without a saved review for this folder, when the settings file is unreadable, when it is missing though it existed at my saved review, or when the value isn't one http or https address whose host is a DNS name, IPv4 address or bracketed IPv6 address, I see why comparison is unavailable and the command exits 2. <!-- test_origin.py::test_comparison_is_unavailable_without_a_review_or_a_readable_single_supported_address, test_origin.py::test_another_checkout_with_the_same_settings_has_no_saved_review, test_origin.py::test_brackets_require_an_ipv6_host_and_do_not_change_a_path_comparison -->
- When `.claude` is a link to another folder, comparison is unavailable, saving keeps my earlier review and the gateway warning still shows. <!-- test_origin.py::test_a_linked_settings_folder_leaves_comparison_unavailable_and_keeps_the_review -->
- When the same file sets another Claude Code gateway name, comparison is unavailable instead of the same. <!-- test_origin.py::test_another_gateway_name_in_the_same_file_leaves_comparison_unavailable -->
- Whenever the project sets a model address, including when it is the same or comparison is unavailable, I see the scan's gateway warning naming `.claude/settings.json: ANTHROPIC_BASE_URL`, then how to replace and delete the saved review. The file is read as the ordinary scan reads it, so a repeated key doesn't hide the warning. <!-- test_transitions.py::test_saved_review_reports_added_changed_same_and_removed_without_accepting_the_current_destination, test_origin.py::test_comparison_is_unavailable_without_a_review_or_a_readable_single_supported_address, test_origin.py::test_duplicate_keys_are_read_as_the_ordinary_scan_reads_them_and_keep_the_gateway_warning -->
- Saving refuses an address it couldn't compare and keeps my earlier review. <!-- test_origin.py::test_save_refuses_an_address_it_could_not_compare_and_keeps_the_earlier_review -->

### Where the review is kept
Tests: [test_storage.py](../tests/compare_reviewed_model_destination/test_storage.py)

- The review is one file in `~/.stay-safe-destinations`, saved as 0600 in a folder created as 0700, and the project gets no new files. <!-- test_storage.py::test_saved_review_is_one_private_file_in_a_private_folder_in_my_home -->
- A symlinked review folder or file, a multiply linked review file, or a review folder or file my group or others can open makes save and delete refuse and comparison unavailable, with every file left as it was. <!-- test_storage.py::test_symlinked_folder_or_file_multiple_links_and_shared_folders_are_refused -->
- From a folder that contains my home folder or lies inside the review folder, save and delete refuse and comparison is unavailable. <!-- test_storage.py::test_a_folder_that_contains_my_home_or_lies_inside_the_store_is_refused -->
- Saving again swaps in a new review file in one step and leaves no partial copy, even when writing the new file fails. <!-- test_storage.py::test_replacing_a_review_swaps_in_a_new_file_and_leaves_no_partial_copy, test_storage.py::test_a_failed_staging_write_leaves_only_the_earlier_review -->
- When a save or delete took effect but the folder couldn't be synced afterwards, I'm told it was saved or deleted. <!-- test_storage.py::test_a_failed_folder_sync_after_the_change_reports_what_happened -->
- Delete removes only this folder's review. <!-- test_storage.py::test_delete_removes_only_this_checkouts_review -->
- With other arguments, or on a system other than Linux or macOS, I see how to run the command and nothing is written. <!-- test_storage.py::test_other_platforms_and_extra_arguments_are_refused_without_writing -->

### Privacy
Tests: [test_privacy.py](../tests/compare_reviewed_model_destination/test_privacy.py), [test_storage.py](../tests/compare_reviewed_model_destination/test_storage.py)

- The address's host, user information, port, path and query, my folder's path and the review's file name stay out of every message; the saved review holds no address and the command makes no network requests. <!-- test_privacy.py::test_address_parts_checkout_path_and_store_identifiers_stay_out_of_every_result -->
- When my home setting can't be resolved, I see the fixed refusals instead of an error naming a path. <!-- test_storage.py::test_a_home_setting_that_cannot_be_resolved_gets_the_fixed_refusals -->

## [nothing_in_my_setup_changes] I can scan without changing my settings.
Issue: https://github.com/chalkbadger/stay-safe/issues/1
Tests: [tests/nothing_in_my_setup_changes/](../tests/nothing_in_my_setup_changes/)

### What the Claude Code and Codex plugins do at startup
Tests: [test_codex_plugin_data_access.py](../tests/nothing_in_my_setup_changes/test_codex_plugin_data_access.py), [test_claude_plugin_data_access.py](../tests/nothing_in_my_setup_changes/test_claude_plugin_data_access.py)

- At startup, each plugin makes one request for the public data file, sends none of my settings and leaves my files unchanged. <!-- test_codex_plugin_data_access.py::test_startup_fetches_only_the_public_file_and_leaves_setup_unchanged, test_claude_plugin_data_access.py::test_startup_fetches_public_data_without_writing_to_the_project_or_home -->

### What a scan leaves untouched
Tests: [test_read_only_source.py](../tests/nothing_in_my_setup_changes/test_read_only_source.py), [test_inspected_setup.py](../tests/nothing_in_my_setup_changes/test_inspected_setup.py), [test_unread_claude_settings.py](../tests/nothing_in_my_setup_changes/test_unread_claude_settings.py), [test_save.py](../tests/nothing_in_my_setup_changes/test_save.py), [test_destination_store.py](../tests/nothing_in_my_setup_changes/test_destination_store.py)

- The scan command fails its source check if it uses the private file creation calls reserved for settings edits. <!-- test_read_only_source.py::test_only_the_settings_writer_can_create_exclusive_private_files -->
- Scanning my settings, rules files or repository leaves them unchanged. <!-- test_inspected_setup.py::test_inspection_leaves_inspected_files_unchanged_and_adds_no_files, test_unread_claude_settings.py::test_ordinary_reports_leave_settings_unopened_and_the_repository_unchanged -->
- Running `python3 -B -m stay_safe` without `--save` writes nothing and leaves an earlier saved report as it was. <!-- test_save.py::test_without_save_nothing_is_written_and_with_save_only_the_report_is_added_or_replaced, test_save.py::test_plain_scan_preserves_an_existing_saved_report -->
- An ordinary scan creates no saved destination review and leaves an existing one unchanged. <!-- test_destination_store.py::test_an_ordinary_scan_creates_no_saved_review_and_leaves_an_existing_one_unchanged -->
- An ordinary scan of my repository leaves my private local Claude Code settings and Git ignore files unopened. <!-- test_unread_claude_settings.py::test_ordinary_reports_leave_settings_unopened_and_the_repository_unchanged -->
- The Git commands in Usage check my local settings copy without starting the filesystem monitor set in my Git configuration. <!-- test_unread_claude_settings.py::test_usage_status_checks_run_with_the_configured_filesystem_monitor_disabled -->

### Saving the report with `--save`
Tests: [test_save.py](../tests/nothing_in_my_setup_changes/test_save.py), [test_page.py](../tests/nothing_in_my_setup_changes/test_page.py)

- With `--save`, stay-safe adds or replaces just `stay-safe-report.html` in the checkout folder. If that name is a symbolic link, the linked file stays unchanged. <!-- test_save.py::test_without_save_nothing_is_written_and_with_save_only_the_report_is_added_or_replaced -->
- If the report can't be saved, I see "Could not save" and the full report. <!-- test_save.py::test_when_the_report_cannot_be_written_one_line_says_so_then_the_markdown_report_follows -->
- The saved report has no scripts and loads nothing from outside the file. <!-- test_page.py::test_saved_page_has_no_script_and_loads_nothing_from_outside_the_file -->

### Programs a run starts
Tests: [test_unread_claude_settings.py](../tests/nothing_in_my_setup_changes/test_unread_claude_settings.py), [test_starts_no_program.py](../tests/nothing_in_my_setup_changes/test_starts_no_program.py), [test_claude_version_offline.py](../tests/nothing_in_my_setup_changes/test_claude_version_offline.py), [test_chalkbadger_data_access.py](../tests/nothing_in_my_setup_changes/test_chalkbadger_data_access.py)

- Scanning starts no program, even when my settings configure hooks, `notify`, a status line or MCP servers. <!-- test_unread_claude_settings.py::test_ordinary_reports_leave_settings_unopened_and_the_repository_unchanged, test_starts_no_program.py::test_codex_and_claude_code_scans_rules_save_and_check_env_start_no_program, test_starts_no_program.py::test_scanning_an_unpinned_lookalike_package_starts_no_program_or_network_lookup, test_starts_no_program.py::test_catalog_read_only_check_starts_no_program_and_makes_no_network_lookup, test_starts_no_program.py::test_default_scan_reports_the_bundled_git_advisory_without_a_network_lookup, test_claude_version_offline.py::test_scanning_the_native_launcher_reports_the_advisory_without_running_programs_or_network, test_starts_no_program.py::test_default_scan_reports_git_docker_guidance_without_running_a_program_or_using_network, test_starts_no_program.py::test_selected_advisory_starts_no_program_and_uses_no_network, test_starts_no_program.py::test_selected_files_workspace_header_check_json_and_sarif_start_no_program -->
- Checking environment names with `--check-env` starts no program. <!-- test_starts_no_program.py::test_codex_and_claude_code_scans_rules_save_and_check_env_start_no_program -->
- An ordinary scan stays off the network, including when it reports a known advisory or reads a data file I select. <!-- test_chalkbadger_data_access.py::test_bundled_and_selected_data_produce_the_same_matches_without_network, test_chalkbadger_data_access.py::test_signed_download_is_bounded_and_offline_modes_make_no_request_or_write, test_starts_no_program.py::test_scanning_an_unpinned_lookalike_package_starts_no_program_or_network_lookup, test_starts_no_program.py::test_catalog_read_only_check_starts_no_program_and_makes_no_network_lookup, test_starts_no_program.py::test_default_scan_reports_the_bundled_git_advisory_without_a_network_lookup, test_claude_version_offline.py::test_scanning_the_native_launcher_reports_the_advisory_without_running_programs_or_network, test_starts_no_program.py::test_default_scan_reports_git_docker_guidance_without_running_a_program_or_using_network, test_starts_no_program.py::test_selected_advisory_starts_no_program_and_uses_no_network -->
- Without `--save`, a Claude Code scan with `--fetch-data` makes one request to chalkbadger.com, sends none of my setup and writes nothing. <!-- test_chalkbadger_data_access.py::test_opt_in_makes_one_fixed_get_without_setup_data_or_writes, test_chalkbadger_data_access.py::test_signed_download_is_bounded_and_offline_modes_make_no_request_or_write -->
- A Windows network share I select for local advisories is refused before it is read. <!-- test_starts_no_program.py::test_selected_advisory_rejects_windows_shares_before_reading, test_starts_no_program.py::test_extended_windows_shares_and_non_drive_paths_stop_before_reading -->

## [confirm_claude_changes] I can confirm and undo Claude Code shell rules in my terminal.
Issue: https://github.com/chalkbadger/stay-safe/issues/1839
Tests: [tests/confirm_claude_changes/](../tests/confirm_claude_changes/)

### Saving and recovering settings
Tests: [test_interruptions.py](../tests/confirm_claude_changes/test_interruptions.py), [test_groups.py](../tests/confirm_claude_changes/test_groups.py), [test_recovery.py](../tests/confirm_claude_changes/test_recovery.py), [test_ownership.py](../tests/confirm_claude_changes/test_ownership.py)

- If a later run stops while saving its recovery record, I can still undo my earlier change. <!-- test_interruptions.py::test_short_or_interrupted_recovery_write_does_not_block_earlier_undo, test_interruptions.py::test_stopping_on_either_side_of_publication_keeps_earlier_undo -->
- When the recovery record for a completed change is corrupt, undo leaves my settings alone. <!-- test_interruptions.py::test_unverified_installed_record_prevents_undo_of_either_run -->
- If I interrupt just after installation, I see whether the rules were saved or removed. <!-- test_interruptions.py::test_interrupt_after_install_reports_the_completed_fix_and_undo -->
- An interruption before installation leaves my settings and earlier backup intact. <!-- test_groups.py::test_existing_backup_and_interruption_before_write_keep_both_files -->
- A read-only file or malformed settings stop both the edit and undo. <!-- test_groups.py::test_read_only_and_non_object_permissions_stop_both_paths -->
- Before my first change, I get a separate private, verified backup of my settings or a record that the file was absent. <!-- test_recovery.py::test_private_original_or_absence_is_read_back_before_install -->
- If a backup write stops partway, the restore path stays absent or keeps my earlier backup. <!-- test_recovery.py::test_partial_backup_write_never_publishes_a_truncated_restore_file -->
- If backup verification fails, my settings stay unchanged. <!-- test_recovery.py::test_failed_backup_readback_and_full_disk_stop_before_install -->
- I can undo the added rules while keeping later edits and my original backup. <!-- test_recovery.py::test_undo_keeps_later_edits_and_unrelated_number_spelling -->
- When an added rule is missing or duplicated, I see why undo left it alone. <!-- test_recovery.py::test_missing_and_duplicate_additions_are_left_alone -->
- When my editor saves by replacing the file, undo still keeps my later edits. <!-- test_ownership.py::test_undo_accepts_rename_save_and_keeps_later_edits -->
- Repeating undo takes back successive runs in reverse order and tells me when none remain. <!-- test_groups.py::test_mixed_groups_and_rerun_keep_the_first_backup_and_existing_ask -->
- Undo ignores records for other settings files and refuses an altered record. <!-- test_ownership.py::test_undo_skips_other_targets_and_rejects_changed_backup_plan -->
- I keep my indentation and any empty ask list I had before the change. <!-- test_recovery.py::test_add_and_undo_preserve_layout_and_preexisting_empty_ask -->
- When an edit stops, I see which file needs attention and why. <!-- test_recovery.py::test_refusals_name_the_problem_target_and_manual_path -->
- If I edit my settings during the last question, the command confirms that none of my choices were saved. <!-- test_recovery.py::test_changed_last_answer_invalidates_the_whole_batch -->
- I can retry an undo that failed before replacing my settings. <!-- test_ownership.py::test_failed_undo_can_be_retried -->
- Saving and undoing leave unsafe files and edits made while I answer unchanged. <!-- test_recovery.py::test_both_paths_reject_unsafe_files_and_changes_during_confirmation -->
- I can use a custom Claude Code folder, but a linked parent stops the edit. <!-- test_recovery.py::test_custom_target_and_linked_ancestor_are_distinguished -->
- When a write runs out of space or races another save, I keep the existing file or the concurrent edit. <!-- test_recovery.py::test_full_disk_and_concurrent_replacement_keep_the_other_writers_bytes -->
- I can recover a completed change even when the command stops immediately after installing it. <!-- test_recovery.py::test_interruption_after_exchange_recovers_the_complete_change -->

### Choosing changes and checking what remains
Tests: [test_groups.py](../tests/confirm_claude_changes/test_groups.py), [test_terminal.py](../tests/confirm_claude_changes/test_terminal.py), [test_entry_points.py](../tests/confirm_claude_changes/test_entry_points.py), [test_auto.py](../tests/confirm_claude_changes/test_auto.py)

- I see one question per risk with its matching rules and destination. <!-- test_groups.py::test_sample_names_three_groups_and_the_newly_visible_web_approval -->
- After I apply a prompt change, the rescan warns me about a stored login left out of the new ask rules. <!-- test_groups.py::test_fix_leaves_login_for_manual_removal_and_only_adds_safe_ask -->
- My yes adds the displayed group while keeping earlier prompts and my first backup. <!-- test_groups.py::test_mixed_groups_and_rerun_keep_the_first_backup_and_existing_ask -->
- After a fix, I still see my private edit mode and the file containing a rule the scan could not check. <!-- test_terminal.py::test_fix_rescan_keeps_private_mode_and_names_the_remaining_file_gap -->
- My fix includes private approvals in its counts and names an unread private file after the rescan. <!-- test_terminal.py::test_private_counts_and_unread_copy_at_rescan -->
- The rescan counts the original risks still present and names the actions that remain. <!-- test_groups.py::test_one_declined_group_can_split_into_two_remaining_action_names, test_groups.py::test_sample_names_three_groups_and_the_newly_visible_web_approval -->
- After I skip a change, the rescan still shows project scripts and approvals of unknown risk. <!-- test_groups.py::test_rescan_keeps_unrated_approvals_and_project_scripts -->
- I see the remaining web approval separately from the risks I chose to change. <!-- test_groups.py::test_sample_names_three_groups_and_the_newly_visible_web_approval -->
- In a private Linux or macOS terminal, the installed command and Python module require a fresh typed yes for each change. <!-- test_entry_points.py::test_wheel_command_and_module_require_a_fresh_yes_at_the_terminal -->
- With redirected input or output or inside Claude Code, I get no edit or backup. <!-- test_terminal.py::test_non_terminal_and_agent_sessions_refuse_fix_and_undo, test_terminal.py::test_each_redirect_and_unsupported_options_refuse_without_a_backup -->
- I see numbered questions beyond the short report and only my confirmed rules go into user settings. <!-- test_terminal.py::test_all_questions_and_mixed_answers_include_hidden_and_local_rules -->
- When I decline everything or end input before approving, my files stay untouched. <!-- test_terminal.py::test_declines_eof_and_existing_coverage_create_nothing -->
- When the scanner resolves auto mode by default, I get the same direct asks as for explicit auto mode. <!-- test_auto.py::test_explicit_and_resolved_auto_offer_the_same_six_direct_asks -->
- I get no mode-based question for an unknown mode or a command already covered by an ask or deny rule. <!-- test_auto.py::test_unknown_mode_and_covered_auto_asks_are_not_inferred -->
- When policy excludes user rules or the source is unreadable, I see the manual path. <!-- test_terminal.py::test_managed_only_and_unresolved_sources_keep_manual_guidance -->
- When the fix leaves no findings, my next short report omits the extra count. <!-- test_terminal.py::test_quiet_short_report_after_fix_omits_zero_other_findings -->
- After my answers, one rescan shows the remaining risks and inspection gaps. <!-- test_terminal.py::test_user_and_project_rescan_show_remaining_delete_and_gap, test_terminal.py::test_all_questions_and_mixed_answers_include_hidden_and_local_rules -->
- After I save exact wrapper and deletion prompts, the action lines clear while the remaining inspection gap still gives exit 2. <!-- test_terminal.py::test_exact_wrapper_and_delete_save_clear_actions_but_keep_the_scanner_gap -->

## [check_the_repository_i_expected] When I name the GitHub repository I meant to open, I see whether this checkout's configured origin matches it.
Issue: https://github.com/chalkbadger/stay-safe/issues/1913
Tests: [tests/check_the_repository_i_expected/](../tests/check_the_repository_i_expected/)

### Match and mismatch
Tests: [test_result.py](../tests/check_the_repository_i_expected/test_result.py), [test_git_files.py](../tests/check_the_repository_i_expected/test_git_files.py)

- With `--expect-repo north/demo`, the `north` copy shows "Expected repository: the configured origin matches." and the `northh` copy shows "Expected repository: the configured origin differs." and exits 3. <!-- test_result.py::test_the_north_copy_matches_and_the_northh_copy_differs_and_exits_3 -->
- A different letter case, or a trailing `.git` or `/` on the origin, still matches. <!-- test_result.py::test_owner_and_name_case_and_a_trailing_git_or_slash_on_origin_still_match -->
- Section and key case, old-style sections, quoted values, comments, other remotes, a byte order mark and continuation lines are read as Git reads them, and a differently cased `Origin` remote isn't `origin`. <!-- test_git_files.py::test_git_config_syntax_variants_read_the_origin_url_as_git_does -->
- From a submodule, or a linked worktree whose main checkout keeps its Git folder in `.git`, I see the result for the configuration its `.git` file points to. <!-- test_git_files.py::test_a_linked_worktree_and_a_submodule_read_the_config_their_git_file_points_to -->
- With a `git` program on my path and Git hooks in the checkout, comparing runs neither. <!-- test_result.py::test_comparing_runs_no_git_command_or_hook -->

### Startup and resume hooks
Tests: [test_result.py](../tests/check_the_repository_i_expected/test_result.py)

- With a match, a difference or no comparison, in the default, `dontAsk` or `plan` mode, the startup hook's finding in Markdown and its line on the short screen are the same as without `--expect-repo`. <!-- test_result.py::test_the_startup_warning_stays_byte_identical_with_match_mismatch_and_unknown_in_each_mode -->
- When I change the hook's matcher to `resume` or remove the hook, the repository result stays the same. <!-- test_result.py::test_a_resume_matcher_or_a_removed_hook_keeps_the_repository_result -->

### Not compared
Tests: [test_unknown.py](../tests/check_the_repository_i_expected/test_unknown.py), [test_git_files.py](../tests/check_the_repository_i_expected/test_git_files.py)

- Without a checkout or an origin URL, I see "Expected repository: not compared.", the reason under Not checked, and exit status 2. <!-- test_unknown.py::test_without_a_checkout_or_an_origin_url_the_result_is_not_compared -->
- When origin has a different push address, I see "Expected repository: not compared. Git pushes to a different address." and exit status 2. <!-- test_unknown.py::test_different_origin_push_address_prevents_a_match -->
- Two origin URLs aren't compared, even when one matches. <!-- test_unknown.py::test_two_origin_urls_are_not_compared_even_when_one_matches -->
- An SSH, `http`, `www.github.com`, port, user, query, fragment, percent-encoded, shorter or longer origin isn't compared, nor is one whose scheme or host needs non-ASCII case folding to match, such as `U+0131` in place of the `i` in `github.com`. <!-- test_unknown.py::test_an_origin_that_is_not_a_plain_github_https_address_is_not_compared -->
- When the origin address is unsupported, the first screen tells me the check requires a plain `https://github.com` address. <!-- test_unknown.py::test_an_origin_that_is_not_a_plain_github_https_address_is_not_compared -->
- An include in the checkout's, my user or the system Git configuration isn't followed. <!-- test_unknown.py::test_an_include_in_any_git_configuration_file_is_not_followed -->
- An `insteadOf` or `pushInsteadOf` rewrite in the checkout's `config`, `~/.gitconfig`, `~/.config/git/config`, `$XDG_CONFIG_HOME/git/config` or the system file isn't interpreted. <!-- test_unknown.py::test_a_url_rewrite_in_any_git_configuration_file_is_not_interpreted -->
- A Git configuration file that is a folder or has invalid syntax or text, such as `filemode # manual note`, isn't compared; `filemode = true # manual note` still matches. <!-- test_unknown.py::test_an_unreadable_or_unparseable_git_configuration_file_is_not_compared -->
- A `config.worktree` file in the checkout or in a linked worktree's Git folder isn't compared. <!-- test_unknown.py::test_a_worktree_configuration_file_is_not_compared, test_git_files.py::test_a_linked_worktree_and_a_submodule_read_the_config_their_git_file_points_to -->
- `GIT_DIR`, `GIT_COMMON_DIR` or a `GIT_CONFIG` variable such as `GIT_CONFIG_GLOBAL` in the environment isn't compared, even when empty. <!-- test_unknown.py::test_git_configuration_environment_variables_are_not_compared -->
- An origin `url` or `pushurl` in my user or the system Git configuration isn't compared. <!-- test_unknown.py::test_an_origin_in_user_or_system_git_configuration_is_not_compared -->
- On the short screen, no comparison counts under "Not checked", and JSON lists its reason in `inspection_gaps`. <!-- test_unknown.py::test_not_compared_counts_as_a_gap_on_the_short_screen_and_in_json -->

### Every format
Tests: [test_formats.py](../tests/check_the_repository_i_expected/test_formats.py)

- The short screen with both agents shows the result once, beside Claude's startup hook action, within 24 lines of 80 characters. <!-- test_formats.py::test_the_short_screen_with_both_agents_shows_the_result_once_within_24_by_80 -->
- A short screen with three actions, more like these and a gateway warning still fits 24 lines of 80 characters with the result once. <!-- test_formats.py::test_a_crowded_short_screen_fits_24_by_80_with_three_actions_overflow_and_the_result -->
- When Claude Code may skip `.claude/settings.json`, its warning still leads the short screen and the result follows it. <!-- test_formats.py::test_a_settings_file_claude_code_may_skip_still_leads_the_short_screen -->
- Markdown, JSON and SARIF show the result once for one or both agents, without either name, the origin URL or my folder's path. <!-- test_formats.py::test_markdown_json_and_sarif_show_the_result_once_for_one_or_both_agents -->
- The page `--save` writes and the full report in a terminal show the result once, without either name or my folder's path. <!-- test_formats.py::test_the_saved_html_page_shows_the_result_once, test_formats.py::test_the_full_terminal_report_shows_the_result_once -->

### The option
Tests: [test_options.py](../tests/check_the_repository_i_expected/test_options.py)

- `--config`, `--rules`, `--workspace` and `--startup-summary` refuse `--expect-repo` with a message and exit status 1, including a `--workspace` in another checkout. <!-- test_options.py::test_files_rules_and_the_startup_summary_refuse_the_option, test_options.py::test_a_workspace_in_another_checkout_refuses_the_option -->
- A URL, a `.git` suffix, a missing or extra part, or characters GitHub names don't use is a usage error that doesn't repeat what I typed, and so is naming two repositories. <!-- test_options.py::test_a_value_that_is_not_owner_and_repository_is_a_usage_error_that_does_not_repeat_it -->
- `--expect-repo=OWNER/REPO` and a unique prefix such as `--expect` give the same result. <!-- test_options.py::test_an_equals_sign_or_a_unique_prefix_reaches_the_same_option -->
- The rescan command on the short screen keeps `--expect-repo OWNER/REPO` as a placeholder. <!-- test_options.py::test_the_rescan_commands_keep_the_option_with_a_placeholder -->

## [overview_lists_findings_first] I can scan the report and reach each finding's details.
Issue: https://github.com/chalkbadger/stay-safe/issues/82
Tests: [tests/overview_lists_findings_first/](../tests/overview_lists_findings_first/)

### Shared by these checks
Tests: [test_terminal.py](../tests/overview_lists_findings_first/test_terminal.py), [test_sharing_path.py](../tests/overview_lists_findings_first/test_sharing_path.py), [test_web_approvals.py](../tests/overview_lists_findings_first/test_web_approvals.py), [test_saved_approvals.py](../tests/overview_lists_findings_first/test_saved_approvals.py), [test_claude_opening.py](../tests/overview_lists_findings_first/test_claude_opening.py)

- Private rule arguments and program names stay-safe doesn't recognize are withheld from the report. <!-- test_terminal.py::test_terminal_default_is_plain_with_links_and_private_values_withheld, test_sharing_path.py::test_overlapping_paths_lead_once_and_withhold_arguments_in_each_format, test_sharing_path.py::test_api_prefix_supplies_both_steps_once_and_keeps_arguments_private, test_web_approvals.py::test_local_curl_wildcards_explain_other_addresses_without_disclosing_arguments, test_saved_approvals.py::test_many_rules_add_counts_but_only_known_broad_program_names_to_the_opening, test_claude_opening.py::test_grouped_bash_details_keep_programs_and_withheld_rule_numbers -->
- Files I select are checked separately, each with its own rules. <!-- test_sharing_path.py::test_api_prefix_supplies_both_steps_once_and_keeps_arguments_private, test_web_approvals.py::test_wildcard_scope_and_sandbox_leave_only_open_prefixes, test_web_approvals.py::test_discovery_respects_scope_and_managed_rules_but_selections_are_independent -->
- When my project-local approvals are unread, the combined report says so before the finding count. <!-- test_web_approvals.py::test_unread_local_notice_precedes_count_and_explicit_local_scan_leads_with_web_finding, test_saved_approvals.py::test_combined_discovery_warns_before_the_group_count_and_keeps_project_rules_separate -->

### Sources and next steps on the first screen
Tests: [test_first_screen.py](../tests/overview_lists_findings_first/test_first_screen.py)

- I can tell whether an approval comes from the project, my own settings or a file I selected. <!-- test_first_screen.py::test_approval_source_follows_the_rule_and_selected_location -->
- When a sharing warning groups rules, I see which settings supply the approvals that remain open. <!-- test_first_screen.py::test_grouped_reasons_keep_their_own_sources_and_surviving_routes -->
- The project gets credit for its web requests and bypass setting. <!-- test_first_screen.py::test_project_web_hooks_and_modes_do_not_credit_the_user -->
- I see "Run a program" when the project sets a command hook. <!-- test_first_screen.py::test_project_command_events_show_the_source_without_the_command -->
- When checks are incomplete and there is no numbered action, I can still identify the first finding. <!-- test_first_screen.py::test_first_finding_is_named_alongside_incomplete_checks -->
- When a complete search finds no `.env` and the sandbox advice is the sole finding, I see its count on the first screen and the advice in the full report. <!-- test_first_screen.py::test_sandbox_omits_the_env_row_only_after_a_complete_empty_search -->
- The bypass warning names the settings file and the value to restore. <!-- test_first_screen.py::test_bypass_edit_names_the_setting_and_its_source_and_clears_the_warning -->
- With just inspection gaps, I see the unchecked count and the first affected settings file when known. <!-- test_first_screen.py::test_gap_alone_names_the_unchecked_setting -->
- A domain-specific web approval says it covers approved sites only. <!-- test_first_screen.py::test_domain_rule_is_limited_unless_a_broad_grant_is_open -->
- The first finding tells me when a skill's guard hook may not run. <!-- test_first_screen.py::test_forked_skill_names_the_guard_that_may_be_skipped -->
- A GitHub token approval appears as a login read instead of an unrated command. <!-- test_first_screen.py::test_github_login_replaces_unrated_and_respects_covering_rules -->
- The crowded first screen keeps the skill and MCP warnings beside the three actions. <!-- test_first_screen.py::test_configured_risks_keep_the_skill_and_mcp_warnings_and_three_actions_at_24_by_80 -->
- Recognized Claude preferences alone no longer cause exit 2. <!-- test_first_screen.py::test_recognized_preferences_alone_exit_zero_and_another_gap_still_exits_two -->
- I see one warning when an approved command may run as a skill loads. <!-- test_first_screen.py::test_approved_inline_skill_command_gets_one_private_row_even_on_a_mixed_screen, test_first_screen.py::test_skill_warning_keeps_the_steps_on_a_full_screen, test_first_screen.py::test_approved_skill_and_mcp_label_keep_the_crowded_two_agent_screen -->
- For approvals of unknown risk, I see that they run without asking. <!-- test_first_screen.py::test_broad_unrated_approvals_say_they_run_without_asking -->
- I see when the scan found no Claude Code or Codex setup. <!-- test_first_screen.py::test_missing_setup_is_distinct_from_an_empty_codex_file -->

### The default screen and the full report
Tests: [test_server_warning.py](../tests/overview_lists_findings_first/test_server_warning.py), [test_project_startup.py](../tests/overview_lists_findings_first/test_project_startup.py), [test_short.py](../tests/overview_lists_findings_first/test_short.py), [test_app_approvals.py](../tests/overview_lists_findings_first/test_app_approvals.py), [test_terminal_tokens.py](../tests/overview_lists_findings_first/test_terminal_tokens.py), [test_search_posting.py](../tests/overview_lists_findings_first/test_search_posting.py), [test_posting_tools.py](../tests/overview_lists_findings_first/test_posting_tools.py)

- When one Codex file selects live search and explicitly approves `apps.github.tools.create_issue`, I see how web results could influence posts through my account without another action or finding. <!-- test_search_posting.py::test_discovery_and_selection_show_one_consequence_outside_the_count, test_search_posting.py::test_formats_keep_the_same_findings_and_show_the_edit_once, test_search_posting.py::test_only_matching_live_and_explicit_approval_in_one_file_combine -->
- With live search, I see prompt edits for the GitHub issue and comment tools still explicitly approved in the same Codex file. <!-- test_posting_tools.py::test_formats_name_only_the_approved_tools_after_applying_each_edit, test_posting_tools.py::test_only_active_named_explicit_comment_approval_pairs_with_live_search -->
- I can tell which file each posting edit belongs to even when another file could not be read. <!-- test_posting_tools.py::test_snapshot_labels_keep_edits_separate_and_an_unread_file_leaves_a_gap -->
- I see one warning about web pages steering GitHub posts beside three actions and the overflow count, with both posting edits in `--full`. <!-- test_posting_tools.py::test_combined_discovery_keeps_three_actions_overflow_and_moves_both_edits_to_full -->
- After I change issue creation to prompt, I still see live search and the configured reviewer. <!-- test_search_posting.py::test_prompt_rescan_leaves_search_and_reviewer_visible -->
- I see Claude's sharing warning and publishing approval alongside the Codex warning on a crowded screen. <!-- test_search_posting.py::test_combined_screen_preserves_sharing_publishing_and_overflow -->
- The combined screen shows the Claude approvals in `dontAsk`, leaves them undetermined in `plan` and still shows the configured Codex issue approval or prompt. <!-- test_search_posting.py::test_combined_screen_keeps_dontask_and_plan_separate_from_codex -->

- When space permits, I see that MCP labels may let Codex use tools without asking and a pointer to `--full`. Otherwise, overflow counts those findings. <!-- test_terminal_tokens.py::test_mcp_labels_point_to_full_until_the_last_auto_setting_clears, test_terminal_tokens.py::test_shared_mcp_row_keeps_the_two_agent_actions_and_remaining_counts, test_short.py::test_mcp_labels_stay_counted_when_notify_fills_the_screen, test_short.py::test_mcp_labels_keep_helper_advice_and_skill_edits_beside_the_counts, test_terminal_tokens.py::test_mcp_labels_as_the_only_finding_keep_the_incomplete_notice -->
- When the scan flags Codex's environment inheritance, I see how to limit it on the first screen if the action fits. Otherwise, the overflow counts the action and the full report names the finding. <!-- test_terminal_tokens.py::test_terminal_names_tokens_until_i_restrict_inheritance, test_terminal_tokens.py::test_combined_screen_counts_tokens_after_existing_actions, test_terminal_tokens.py::test_selected_project_needs_explicit_all_and_invalid_policy_keeps_gap -->
- Two selected Codex files with the same inheritance risk share a single action and keep separate sources in the details. <!-- test_terminal_tokens.py::test_filtered_and_default_snapshots_share_one_action_but_keep_both_sources -->

- I see a project `SessionStart` hook beside three actions and their overflow, with its command and arguments withheld. <!-- test_project_startup.py::test_project_hook_beside_three_auto_actions_and_overflow -->
- My Claude Code startup summary names the configured program finding without the checkout review pointer. <!-- test_project_startup.py::test_startup_summary_keeps_the_finding_without_the_checkout_pointer -->
- I see the hooks-off pointer for project commands that match startup, while a known worm keeps its numbered warning. <!-- test_project_startup.py::test_only_project_commands_matching_startup_get_the_line, test_project_startup.py::test_known_worm_keeps_its_numbered_action -->
- When I include my local settings with hooks off, the warning clears unless those settings may not load. <!-- test_project_startup.py::test_including_the_local_switch_clears_the_warning_unless_it_may_not_load -->
- I can follow the pointer to the hooks-off instructions and identify the checked-out branch's hook in exported findings. <!-- test_project_startup.py::test_full_reports_keep_the_project_hook_and_branch_guidance -->
- I can see who answers Codex sandbox requests alongside three actions and the overflow count on the combined screen. <!-- test_short.py::test_codex_reviewer_stays_visible_beside_three_actions_and_overflow -->
- With the tested uvx cache layout, the private rerun uses uvx and the plain footer without a private file stays the same. <!-- test_short.py::test_uvx_inference_is_limited_to_the_private_rerun -->
- My private rerun with a file placeholder fits the screen alongside a model address warning. <!-- test_short.py::test_private_placeholder_screen_fits_and_retains_the_edit -->
- When a private file cannot be read, my short report names that gap once. <!-- test_short.py::test_private_gap_appears_once_when_the_file_cannot_be_read -->
- I see a private worm warning and what to do alongside the gap for an invalid setting in the same file. <!-- test_short.py::test_private_worm_and_invalid_sibling_keep_warning_gap_and_next_step -->
- I see how to include my private approvals with the same scan options before the risky actions. <!-- test_short.py::test_rerun_includes_private_and_retains_scan_options, test_short.py::test_project_warning_leads_once_and_keeps_gaps_and_actions -->

- When the scan reports that commands can read saved login files based on settings it expects to load, I see one command to find and cancel old logins after the full report command, including when offered a fix. <!-- test_short.py::test_file_reads_end_the_redirected_scan_with_one_logins_command, test_short.py::test_logins_follows_fix_and_full_with_the_same_launcher, test_short.py::test_combined_scan_offers_logins_once_and_startup_leaves_it_out -->
- When the scan finds no such access or reports it only through settings that may not load, I see no checklist command. <!-- test_short.py::test_no_logins_command_for_inactive_settings_keychain_environment_or_gaps -->
- At startup I see the warning without the checklist command. <!-- test_short.py::test_combined_scan_offers_logins_once_and_startup_leaves_it_out -->
- I see a broad WebFetch approval alongside a code runner when the matching rule is open. <!-- test_short.py::test_web_fetch_keeps_its_action_beside_a_runner -->
- With broad Git approval and automatic startup, I see one publishing action. <!-- test_short.py::test_broad_git_and_implicit_auto_count_publishing_once -->
- I see a GitHub merge separately from package installation or running code, with a matching prompt or denial outside the numbered actions. <!-- test_short.py::test_merge_stays_distinct_from_installs_and_runners_until_ask_or_deny -->
- When web access, package installation and a GitHub merge share one warning, I see three actions. <!-- test_short.py::test_web_fetch_install_and_merge_share_one_consequence -->
- For a new user settings file, I see the fix command when offered and manual steps otherwise. <!-- test_short.py::test_first_user_file_has_contents_rescan_and_undo_without_writing, test_short.py::test_terminal_offers_fix_instead_of_first_file_contents -->
- Before the numbered actions, I see the open warning for an affected MCP server and where to find its advice. <!-- test_server_warning.py::test_open_warning_before_three_actions_and_overflow, test_server_warning.py::test_mysql_warning_points_to_access_advice_without_telling_me_to_stop -->
- When a file Claude Code may skip is the only thing disabling a project server, I still see its open warning and the uncertainty. <!-- test_server_warning.py::test_possibly_skipped_disable_cannot_hide_a_warning -->
- In the full report, the published warning and advice lead the matching server finding, even after a fix is available. <!-- test_server_warning.py::test_affected_advice_leads_each_server_finding, test_server_warning.py::test_same_name_in_two_snapshots_keeps_separate_advice, test_server_warning.py::test_unknown_and_unaffected_keep_generic_finding -->
- On an otherwise quiet screen, I see the first finding and a pointer to `--full`. <!-- test_server_warning.py::test_quiet_screen_names_first_finding_without_rating_it -->
- I see the other findings count in a quiet short report when it is positive. <!-- test_short.py::test_quiet_modes_omit_zero_and_keep_positive_counts_and_gaps -->
- Empty, absent and unrelated user settings distinguish automatic startup from an uncertain mode. <!-- test_short.py::test_implicit_auto_and_uncertain_mode_for_empty_missing_and_unrelated_files -->
- I see one warning when Claude can run project scripts it may be able to change. <!-- test_short.py::test_project_script_approvals_share_one_private_warning -->
- I see a warning instead of an all-clear for approvals of unknown risk. I see one total for exact commands and broader rules. <!-- test_short.py::test_unrated_approvals_alone_mixed_covered_and_read_only, test_short.py::test_mixed_approvals_keep_unverified_forms_counted, test_short.py::test_unknown_risk_counts_fixed_commands_and_broader_rules_together -->
- For the env Python and recursive removal approvals the suggested prompts match the approved rules and I can restore the original. <!-- test_short.py::test_exact_approval_edits_rescan_and_restore_the_first_user_copy -->
- I can distinguish file-sharing approvals in settings from those that apply while a skill is in use. <!-- test_short.py::test_file_sending_distinguishes_skill_use_from_settings -->
- A project grant from settings that may not load stays out of the file-sharing action beside a runner. <!-- test_short.py::test_file_sending_excludes_unreliable_project_grant_grouped_with_runner -->
- The file-sharing action names the curl and GitHub CLI approvals still open after I restrict one. <!-- test_short.py::test_file_sending_names_the_remaining_approvals, test_short.py::test_file_sending_rescan_keeps_only_the_sandbox_exception -->
- The combined screen names file-sharing approvals even below the first three actions. <!-- test_short.py::test_file_sending_keeps_runner_and_names_overflow_on_combined_screen -->
- I can distinguish the selected files behind separate approvals and see when a file was unreadable. <!-- test_short.py::test_separate_file_sending_approvals_and_unread_snapshot -->
- The action lines identify the approval or mode, including a broad Git approval with a narrower push prompt. <!-- test_short.py::test_action_causes_and_narrow_git_prompt -->
- When only my direct push could reach others, I see whether it asks first or a deny rule blocks it alongside the remaining publishing risk. <!-- test_short.py::test_push_prompt_and_deny_keep_one_consequence_and_package_action -->
- I see the full report's sharing assessment on the default screen without combining approvals from separate files I selected. <!-- test_short.py::test_distinct_push_limits_stay_with_the_selected_files, test_short.py::test_short_sharing_matches_full_for_approvals_prompts_and_separate_files -->
- When the project settings are unreadable, I see the sharing gap beside the warning that a broad code runner could reach others through my account. <!-- test_short.py::test_unread_project_keeps_sharing_gap_with_and_without_known_reach -->
- I see the risk to others once beside my actions on the Claude Code and combined screens. <!-- test_short.py::test_runner_reach_once_beside_default_and_combined_actions_and_repairs -->
- Runner approvals follow the full sharing warning, including blocked controls. <!-- test_short.py::test_runner_prefixes_and_controls_follow_the_full_approval_warning, test_short.py::test_saved_approval_actions_fit_both_screens_and_withhold_arguments -->
- Claude Code approvals and modes show their actions. An unread user file leads with the inspection gap. <!-- test_short.py::test_approval_modes_mcp_and_unread_user_settings_never_get_a_false_clear -->
- With a recognized GitHub server, I can distinguish Claude Code approvals to read a file, post a comment or merge a pull request. <!-- test_short.py::test_github_mcp_actions_require_a_recognized_public_server_and_tool -->
- I see what limits a GitHub approval outside the numbered actions, including when a hook could grant a request. <!-- test_short.py::test_github_ask_deny_and_server_limits_stay_out_of_the_action_count -->
- I enable a Codex app tool and see it count once as an action without asking when approved, and zero times when it needs a prompt. <!-- test_app_approvals.py::test_enabled_tool_needs_approval_to_join_the_numbered_actions -->
- I can tell whether Codex is set to prompt or approve opening a GitHub issue and when the app is off. <!-- test_short.py::test_github_issue_prompt_and_disabled_policy_are_separate_from_approval -->
- For an opaque Codex connector I see the configured `github.create_issue` policy apart from ranked actions, with service identity unchecked. <!-- test_short.py::test_connector_issue_policy_matches_full_and_stays_outside_ranked_actions -->
- In a selected file I can see when that policy is disabled, uncertain or subject to AI review. Similar names stay out of the label. <!-- test_short.py::test_connector_issue_limits_and_exact_name_in_selected_file -->
- When opening a GitHub issue calls for a prompt, I see when AI review is possible. <!-- test_short.py::test_github_prompt_identifies_possible_ai_review -->
- A blocked GitHub action stays in my finding count and out of my numbered actions, with the inspection gap still visible. <!-- test_short.py::test_github_qualified_findings_keep_the_gap_and_other_action_counts -->
- An approved GitHub action keeps the usual heading, and posting a comment ranks above reading a file. <!-- test_short.py::test_github_actions_keep_the_usual_heading_and_put_reading_last -->
- With both agents, I see the project and worm warnings first and the GitHub prompt apart from the three ranked actions in 24 rows of 80 columns. <!-- test_short.py::test_mixed_github_actions_keep_priority_limit_and_screen_size -->
- The combined heading includes actions beyond the three shown and distinguishes sandboxed Codex commands. <!-- test_short.py::test_codex_mode_and_approval_pair_and_combined_heading -->
- Project bypass follows the native launcher version. <!-- test_short.py::test_project_bypass_follows_the_launcher_version -->
- Startup flags stay separate and an unrecognized file gets no paste block. <!-- test_short.py::test_startup_flags_and_unsupported_targets_stay_separate -->
- The standard fixtures show the action and inspection gap counts. <!-- test_short.py::test_standard_fixtures_count_risky_actions_and_inspection_gaps -->
- A gateway warning leaves the manual approval edit available for my user settings and files I select. <!-- test_short.py::test_gateway_keeps_manual_approval_edit_for_user_and_selected_file -->
- On a crowded screen I see a gateway setting before the continuation and keep the full set of approval prompts. <!-- test_short.py::test_busy_gateway_screen_names_a_setting_before_overflow_and_keeps_the_whole_edit -->
- When the manual edit would push the short report past 24 rows, I see where to find the steps in the full report. <!-- test_short.py::test_crowded_gateway_keeps_warnings_and_moves_only_overflowing_edits_to_full -->
- With the counts together, the combined screen fits the same startup warning and edit I see for Claude alone. <!-- test_project_startup.py::test_combined_screen_fits_the_edit_shown_inline_for_claude -->
- I see one warning first about who could control my agent, with the project settings to remove if I don't recognize them. <!-- test_short.py::test_project_warning_leads_once_and_keeps_gaps_and_actions -->
- I see each reported Codex sandbox-off finding once, in a visible action or a separate warning. <!-- test_short.py::test_each_reported_sandbox_off_is_visible_once_across_approval_policies, test_short.py::test_visible_sandbox_rows_cover_only_their_own_snapshots, test_short.py::test_sandbox_hidden_beyond_three_actions_stays_on_screen -->
- When my Codex settings turn off the sandbox and omit the approval policy, I see that the scan cannot tell whether Codex asks first. <!-- test_short.py::test_sandbox_off_without_policy_is_named_once_outside_unprompted_actions, test_short.py::test_combined_actions_and_startup_keep_the_configured_sandbox_warning -->
- I see no all-clear alongside a sandbox-off or model address warning. <!-- test_short.py::test_address_warning_never_sits_beside_the_all_clear, test_short.py::test_sandbox_off_without_policy_is_named_once_outside_unprompted_actions -->
- For files I select, I see the address settings in the warning and only the remaining findings in the count. <!-- test_short.py::test_selected_files_name_each_address_once_and_count_only_other_findings -->
- When a long script list continues in the full report, I still see the sandbox warning on the first screen. <!-- test_short.py::test_many_fallback_scripts_fit_and_keep_the_sandbox_warning -->
- For a project launch, the short report lists the location and model address variable separately from actions without approval. <!-- test_short.py::test_project_launch_routes_name_the_location_and_setting_without_changing_actions -->
- The short report separates a configured Claude project proxy with certificate changes or a Codex OpenAI address override from actions without approval. <!-- test_short.py::test_configured_model_routes_are_separate_from_unprompted_actions_and_withhold_values, test_short.py::test_short_warning_includes_selected_addresses_and_excludes_inactive_overrides -->
- The warning names the affected agent, including when both reports see the same Gemini hook. <!-- test_short.py::test_worm_next_step_names_the_affected_agent -->
- When a Claude startup hook matches a known worm command, the first numbered action tells me to keep Claude closed here. <!-- test_short.py::test_worm_command_leads_claude_and_combined_actions_across_modes, test_short.py::test_worm_stays_first_when_an_unrelated_setting_is_invalid -->
- After the project warnings, I see the worm counted once among the actions. <!-- test_short.py::test_crowded_screen_counts_the_worm_once_after_project_warnings -->
- With an unrelated startup command, I still see bypass mode first. <!-- test_short.py::test_other_startup_command_keeps_bypass_first -->
- In a POSIX shell, pasting both backup lines creates an owner-only copy when no backup exists. <!-- test_short.py::test_exact_approval_edits_rescan_and_restore_the_first_user_copy -->
- The short report puts running code, sharing it and deleting files first, with the matching prompts for my user settings. <!-- test_short.py::test_agreed_screen_expands_combined_approvals_and_keeps_one_backup -->
- I see the remaining actions, other findings and skipped checks in one summary. <!-- test_short.py::test_agreed_screen_expands_combined_approvals_and_keeps_one_backup -->
- Empty Claude settings give no automatic action, while unrestricted Codex with approvals off can run commands anywhere. <!-- test_short.py::test_empty_settings_and_full_access_have_distinct_outcomes -->
- I see Chrome startup alongside shell and push warnings on the short screen. <!-- test_short.py::test_chrome_default_fits_beside_shell_and_push_warnings, test_short.py::test_chrome_gets_its_own_row_and_keeps_the_edit -->
- The typical Claude Code, Codex and combined scans fit 24 lines of 80 columns. <!-- test_short.py::test_typical_screens_count_the_json_findings_and_link_to_full_markdown -->
- I see up to three findings and a count of the rest, with `--full` for the detailed Markdown when redirected. <!-- test_short.py::test_typical_screens_count_the_json_findings_and_link_to_full_markdown -->
- I see which saved commands could delete files, publish code or send files out. <!-- test_short.py::test_saved_deletion_publication_and_transfer_rows_follow_covered_commands, test_short.py::test_rsync_delete_with_fixed_options_and_open_operands -->
- For a file I select, I see a credential warning without attributing a home-shaped path to me. <!-- test_short.py::test_selected_home_and_runner_paths_do_not_identify_the_reader, test_short.py::test_known_home_does_not_claim_another_users_home -->
- Broad Python and rm approvals show what they allow without revealing my selected path. <!-- test_short.py::test_broad_approvals_show_actions_and_keep_the_selected_path_private -->
- Explicit Markdown, JSON and SARIF retain their output and finding status with `--full`. <!-- test_short.py::test_broad_approvals_show_actions_and_keep_the_selected_path_private -->
- An unread selected file shows as not checked even with zero findings. <!-- test_short.py::test_unread_snapshot_keeps_gap_and_private_selection -->
- Each successive edit block identifies its selected file and tells me how to restore its first backup. <!-- test_short.py::test_each_selected_block_names_its_file_and_preserves_the_first_backup -->
- The local prompt and both plugin check skills offer the full report on request. <!-- test_short.py::test_local_prompt_and_both_plugin_skills_offer_full_only_on_request -->

### GitHub file deletion
Tests: [test_github_delete.py](../tests/overview_lists_findings_first/test_github_delete.py), [test_short.py](../tests/overview_lists_findings_first/test_short.py)

- I can restrict local and GitHub file deletion independently and still see which is approved. <!-- test_github_delete.py::test_local_and_repository_deletion_close_independently -->
- When I move GitHub deletion to ask or deny, my local approvals and a separately supported push warning remain visible. <!-- test_github_delete.py::test_moving_one_rule_keeps_other_approvals_and_independent_sharing -->
- I see which GitHub deletion route asks or blocks while a separate approval still counts once. <!-- test_github_delete.py::test_deletion_controls_identify_the_restricted_route -->
- I see uncertainty when a deletion control depends on settings that may fail to load. <!-- test_short.py::test_github_deletion_does_not_rely_on_unchecked_settings -->
- I see the configured GitHub deletion control in the details without private command arguments. <!-- test_github_delete.py::test_configured_control_reaches_details_without_private_arguments -->
- For GitHub file deletion, I see the matching rule decide in `dontAsk` and the decision stay open in `plan`. <!-- test_github_delete.py::test_dontask_resolves_deletion_rules_while_plan_stays_open -->
- I can distinguish approved GitHub deletion from read and merge approvals and see when a rule requires a prompt. <!-- test_github_delete.py::test_only_recognized_exact_writable_deletion_is_ranked -->
- I can locate a moved GitHub deletion rule in shared or included private project settings. <!-- test_short.py::test_moved_project_deletion_keeps_its_identity_and_rule_position -->
- With both agents I can place GitHub deletion among three ranked actions and see the overflow in 24 rows of 80 columns. <!-- test_short.py::test_github_deletion_keeps_agent_scope_overflow_and_gaps -->

### How the full report opens
Tests: [test_combined_summary.py](../tests/overview_lists_findings_first/test_combined_summary.py), [test_overview.py](../tests/overview_lists_findings_first/test_overview.py), [test_claude_snapshot_labels.py](../tests/overview_lists_findings_first/test_claude_snapshot_labels.py), [test_terminal.py](../tests/overview_lists_findings_first/test_terminal.py), [test_claude_opening.py](../tests/overview_lists_findings_first/test_claude_opening.py)

- With both agents scanned, I see each one's finding count first, with its leading risk if it has one, linked to its full report. <!-- test_combined_summary.py::test_mixed_project_opens_with_counts_and_top_risks_linked_to_complete_reports, test_combined_summary.py::test_saved_page_links_land_on_the_two_report_headings -->
- When Claude Code settings are unavailable, the opening marks Claude Code as not assessed. <!-- test_combined_summary.py::test_unassessed_claude_links_to_its_gap_beside_the_codex_credential_warning -->
- With no findings, the report says that doesn't mean my setup is safe. <!-- test_overview.py::test_no_findings_does_not_imply_safety_or_hide_incomplete_checks, test_overview.py::test_claude_settings_with_no_findings_keep_the_count_and_reminder -->
- Each finding in the opening links to its details. When files share a finding title, I see which file each one comes from. <!-- test_overview.py::test_every_finding_appears_once_in_policy_order_with_matching_details, test_overview.py::test_two_files_with_the_same_title_keep_their_labels_and_each_link_reaches_its_own_finding, test_overview.py::test_saved_overview_links_reach_each_agents_own_finding_details, test_claude_snapshot_labels.py::test_repeated_titles_label_each_link_to_its_own_snapshot, test_overview.py::test_claude_finding_groups_keep_numbered_lists_in_markdown_and_html, test_terminal.py::test_claude_size_fixtures_open_with_abilities_and_changes_and_show_titles_once, test_claude_opening.py::test_auto_markdown_moves_the_conditions_and_links_each_title_once, test_claude_opening.py::test_saved_page_has_both_sections_and_working_links, test_claude_snapshot_labels.py::test_this_file_titles_name_their_snapshots_even_when_distinct, test_claude_snapshot_labels.py::test_discovery_uses_the_project_path_and_leaves_out_the_setup_pointer, test_claude_snapshot_labels.py::test_mcp_labels_precede_the_state_note -->
- The Codex opening names the files read and counts project launches and system policy access warnings as findings. <!-- test_overview.py::test_codex_opening_counts_launches_as_findings_and_limits_the_file_list, test_overview.py::test_system_policy_access_overview_counts_findings_and_names_access_check -->
- I see how many Codex findings are about network access, credentials or connected tools. <!-- test_overview.py::test_network_credentials_and_tools_group_uses_topic_and_count -->

### Who decides each action
Tests: [test_who_decides.py](../tests/overview_lists_findings_first/test_who_decides.py), [test_shared_answers.py](../tests/overview_lists_findings_first/test_shared_answers.py)

- Each Claude Code approval or mode action keeps its cause, and I see who decides: an approval or bypass mode is already approved and auto mode leaves it to another AI. <!-- test_who_decides.py::test_each_claude_action_shows_who_decides_beside_its_cause -->
- An approval wholly covered by a deny is blocked and one wholly covered by an ask is my decision; a partial overlap keeps the approval's answer, in the full report and exports, and it leaves the numbered actions. <!-- test_who_decides.py::test_a_covering_deny_blocks_and_an_ask_leaves_the_prompt_to_me_outside_the_count, test_who_decides.py::test_only_a_deny_or_ask_covering_the_whole_approval_changes_its_answer -->
- A hook that can answer before a tool call leaves who decides open and names the hook to check. A hook after the call or in the background changes nothing, and a deny still blocks. <!-- test_who_decides.py::test_hooks_before_a_tool_call_leave_the_answer_open_and_observers_change_nothing, test_who_decides.py::test_hooks_matched_to_agent_or_mcp_tools_leave_those_actions_open, test_who_decides.py::test_unread_enabled_plugin_hooks_leave_the_answer_open_unless_a_deny_covers_it -->
- When I close one approval with an ask, the other keeps its row and answer. After the suggested ask edit, the closed action leaves the numbered actions and no export calls it approved. <!-- test_who_decides.py::test_closing_one_route_at_a_time_leaves_the_other_answer_visible, test_who_decides.py::test_the_suggested_ask_edit_rescans_to_my_prompt_unless_a_hook_still_answers -->
- Files I select keep their own answers. <!-- test_who_decides.py::test_selected_claude_files_keep_their_own_answers, test_who_decides.py::test_selected_codex_files_keep_their_own_app_answers -->
- I see the same hook answer once per selected file, alongside a separate approval. <!-- test_shared_answers.py::test_the_same_hook_answer_appears_once_per_selected_snapshot -->
- When skipped local settings alone leave the answer open, I see why beside the file notice, while a hook or a file that may not load keeps an answer with the finding. <!-- test_shared_answers.py::test_skipped_local_settings_share_one_note_but_a_hook_still_gets_its_answer, test_shared_answers.py::test_a_file_that_may_not_load_keeps_the_open_answer_with_the_finding -->
- For a Codex app tool, `approve` is already approved, and a prompt goes to the reviewer set on the tool, the app, `apps._default` or the top level. A linked account, a managed requirement or a tool without an approval setting leaves it open. <!-- test_who_decides.py::test_codex_app_prompts_go_to_the_tool_then_app_then_default_then_top_level_reviewer, test_who_decides.py::test_enabled_app_tools_need_an_approval_setting_to_count_as_already_approved -->
- I read the answers in plain text, Markdown, HTML, JSON and SARIF. <!-- test_who_decides.py::test_app_and_claude_answers_reach_every_export -->
- When a settings file that could change the answer was skipped or may not load, including enabled plugin hooks, a skipped local file and an unreadable managed file, or a managed hook can answer first, the answer stays open and names that file. <!-- test_who_decides.py::test_a_skipped_local_settings_file_leaves_the_answer_open, test_who_decides.py::test_an_enabled_plugin_that_is_not_installed_leaves_the_answer_open, test_who_decides.py::test_a_managed_hook_before_a_tool_call_leaves_the_answer_open_like_a_user_hook, test_who_decides.py::test_an_unreadable_managed_settings_file_leaves_the_answer_open_unless_a_deny_covers_it -->
- With `autoMode.classifyAllShell` in auto mode, saved shell approvals are decided by another AI. <!-- test_who_decides.py::test_classify_all_shell_in_auto_mode_hands_saved_shell_approvals_to_the_classifier -->
- In auto mode, messages from another session stay listed: already approved through my allow rules, or decided by another AI once `autoMode.classifyAllShell` is on. <!-- test_who_decides.py::test_messages_from_other_sessions_keep_their_route_and_follow_the_classifier -->
- With both agents, the answers stay beside three actions and the overflow in 24 rows of 80 columns. <!-- test_who_decides.py::test_combined_screen_keeps_answers_beside_three_actions_and_overflow_in_24_by_80 -->

### This session
Tests: [test_combined_summary.py](../tests/overview_lists_findings_first/test_combined_summary.py), [test_session.py](../tests/overview_lists_findings_first/test_session.py)

- Start-up flags are counted apart from the findings, with how to restart without them. They disappear when I rescan without flags. <!-- test_combined_summary.py::test_terminal_separates_startup_flags_from_numbered_findings_and_clears_on_rescan, test_session.py::test_session_counts_flags_once_and_file_links_start_at_one -->
- Bypass mode reported before the scan counts as a finding, with or without a start-up flag. <!-- test_session.py::test_live_bypass_stays_numbered_with_or_without_a_launch_flag -->
- A launcher advisory also counts as a finding. <!-- test_session.py::test_launcher_advisory_stays_in_the_numbered_count -->

### What Claude can do without asking
Tests: [test_terminal.py](../tests/overview_lists_findings_first/test_terminal.py), [test_claude_opening.py](../tests/overview_lists_findings_first/test_claude_opening.py), [test_overview.py](../tests/overview_lists_findings_first/test_overview.py)

- The Claude Code report opens with what Claude can do without asking me, then what to change. <!-- test_terminal.py::test_claude_size_fixtures_open_with_abilities_and_changes_and_show_titles_once, test_claude_opening.py::test_saved_page_has_both_sections_and_working_links -->
- When my settings select auto or bypass mode, I see whether a classifier approves Bash commands or they run without asking, and which findings depend on the mode. <!-- test_claude_opening.py::test_auto_markdown_moves_the_conditions_and_links_each_title_once, test_terminal.py::test_claude_size_fixtures_open_with_abilities_and_changes_and_show_titles_once, test_claude_opening.py::test_bypass_mode_uses_the_linked_title_and_keeps_the_bash_consequence_in_details, test_claude_opening.py::test_short_shell_consequences_show_which_lines_depend_on_auto_mode, test_claude_opening.py::test_sandboxed_auto_without_the_read_warning_still_scopes_auto_mode, test_claude_opening.py::test_two_selected_files_name_the_file_that_selects_auto_and_leaves_the_sandbox_off, test_claude_opening.py::test_explicit_and_built_in_auto_conditions_name_their_own_findings, test_claude_opening.py::test_bypass_and_auto_conditions_name_their_own_findings, test_claude_opening.py::test_two_bypass_files_list_only_their_own_mode_findings -->
- Outside cloud scans, a helper command's title says what it's for and whose settings it comes from. <!-- test_overview.py::test_claude_command_titles_name_the_source_and_trigger -->
- In a cloud scan, I see that the cloud runtime's use of those commands was not checked. <!-- test_overview.py::test_claude_command_titles_name_the_source_and_trigger -->
- The hook count covers hooks that can block, change or approve a tool call, leaving out session-start hooks. <!-- test_terminal.py::test_command_hook_overviews_count_only_hooks_that_can_decide -->

### Sharing paths in the opening
Tests: [test_short.py](../tests/overview_lists_findings_first/test_short.py), [test_sharing_path.py](../tests/overview_lists_findings_first/test_sharing_path.py), [test_skill_sharing.py](../tests/overview_lists_findings_first/test_skill_sharing.py)

- The account warning identifies the skill approvals and the turn they cover. <!-- test_skill_sharing.py::test_one_skill_leads_once_with_turn_and_shareable_rules -->
- One skill can complete a path with my settings. A matching ask or deny closes that grant, and I still see the warning if another path remains. <!-- test_skill_sharing.py::test_only_settings_can_supply_a_missing_step_and_blocks_win -->
- I can locate the skill without seeing private arguments or a token-like folder name. <!-- test_skill_sharing.py::test_custom_home_and_private_arguments -->
- I see the settings rule behind the warning, where the edit is approved and which skill field to narrow. <!-- test_skill_sharing.py::test_mixed_path_includes_the_edit_location_and_directs_me_to_the_skill -->
- Unrelated skill approvals and body text leave the report unchanged. <!-- test_skill_sharing.py::test_unrelated_grants_and_body_text_leave_the_report_unchanged -->
- A skill approval shows the same action as a saved approval and tells me the skill grants it while in use. <!-- test_skill_sharing.py::test_skill_approvals_keep_the_saved_actions_without_a_false_clear -->
- I can see when skill approvals clear and what to edit in the skill file. <!-- test_skill_sharing.py::test_skill_edit_and_duration_follow_the_grant_once -->
- I see the skill edit while a reported action remains open. <!-- test_skill_sharing.py::test_skill_edit_tracks_remaining_actions -->
- Removing a skill approval leaves my independent saved approval visible. <!-- test_skill_sharing.py::test_skill_edit_leaves_independent_saved_approval -->
- A settings file that may not load cannot clear my skill warning. <!-- test_skill_sharing.py::test_unreliable_rules_cannot_close_skill_approvals -->
- I can find the skill edit on the first screen even with more than three actions. <!-- test_short.py::test_release_skill_edit_fits_beside_three_actions_and_overflow -->
- I can locate approvals outside the sharing warning without exposing a private skill name or command argument. <!-- test_skill_sharing.py::test_actions_outside_the_sharing_finding_locate_only_shareable_rules -->
- When a skill approves a push, I still see what my settings approve and can locate the push rule in a sharing warning. <!-- test_skill_sharing.py::test_push_skill_keeps_settings_actions_and_adds_evidence_to_existing_path -->
- The short report shows the skill actions or an incomplete check instead of an all-clear. <!-- test_short.py::test_skill_warning_or_unchecked_grant_prevents_an_all_clear -->
- I see first when my approvals together could let outside text run code and reach other people through my account. <!-- test_sharing_path.py::test_overlapping_paths_lead_once_and_withhold_arguments_in_each_format -->
- When outside text or a package could lead to code running, I see `could hurt you` if the scan finds no sharing approval and the sharing check is clear of gaps and bypass uncertainty. <!-- test_sharing_path.py::test_impact_leads_single_and_combined_reports_only_for_recognized_paths -->
- When my settings can request bypass, I see that sharing is uncertain or see the account warning for a recognized sharing path. <!-- test_sharing_path.py::test_bypass_request_keeps_sharing_uncertain_in_its_snapshot -->
- One `gh api` wildcard can supply both the file access and the GitHub write. <!-- test_sharing_path.py::test_api_prefix_supplies_both_steps_once_and_keeps_arguments_private -->
- The warning covers approvals outside auto mode, and says stay-safe can't see GitHub protections such as required reviews. <!-- test_sharing_path.py::test_overlapping_paths_lead_once_and_withhold_arguments_in_each_format -->
- A normal scan combines the approvals in my user and project settings. <!-- test_sharing_path.py::test_api_prefix_supplies_both_steps_once_and_keeps_arguments_private -->
- I see where each approval in the path is set, and that after I remove one, my other rules can still allow matching commands. <!-- test_sharing_path.py::test_mixed_web_rules_pair_each_safe_label_with_its_slot_and_share_removal_advice -->
- I see when a hook may approve an asked push. <!-- test_sharing_path.py::test_push_ask_qualifies_only_a_hook_that_can_approve_bash -->
- I see what my snapshot asks or denies for `git push` as written even when another route still puts others at risk. <!-- test_sharing_path.py::test_push_limits_follow_the_snapshot_and_leave_other_routes_open -->
- After I add the proposed push prompt to my curl, Python and push approvals, the account warning gives way to a push prompt and publishing stays one approval away. <!-- test_sharing_path.py::test_wildcard_reader_keeps_the_push_prompt_scoped -->
- With a `gh api` approval, I still see a possible GitHub write after adding the push prompt, until I move that approval to ask. <!-- test_sharing_path.py::test_mixed_web_rules_pair_each_safe_label_with_its_slot_and_share_removal_advice -->
- When managed policy supplies the path, I'm sent to my administrator. <!-- test_sharing_path.py::test_managed_api_wildcard_and_script_respect_policy -->

### Claude Code web approvals
Tests: [test_web_approvals.py](../tests/overview_lists_findings_first/test_web_approvals.py)

- I see first when a broad approval could let a web page or GitHub text get Claude to share my project's files or information. <!-- test_web_approvals.py::test_broad_approvals_lead_in_each_format_and_name_the_rule, test_web_approvals.py::test_first_repair_merges_shared_sandbox_step_and_names_remaining_edits -->
- Blanket Bash approvals cover every Bash command outside auto mode. <!-- test_web_approvals.py::test_broad_approvals_lead_in_each_format_and_name_the_rule, test_web_approvals.py::test_first_finding_keeps_the_approval_edit_check_and_blanket_scope -->
- With `autoMode.classifyAllShell` on, a broad curl approval still warns for use outside auto mode. <!-- test_web_approvals.py::test_shell_classifier_qualification_and_mixed_blocked_rules -->
- A trailing wildcard on curl, wget or `gh api` leaves more arguments open. A curl one starting at a local address can reach other addresses. <!-- test_web_approvals.py::test_trailing_wildcards_lead_and_offer_scoped_choices, test_web_approvals.py::test_local_curl_wildcards_explain_other_addresses_without_disclosing_arguments -->
- I can find both approval locations in the full report for curl and the GitHub CLI. <!-- test_web_approvals.py::test_file_sending_keeps_both_full_report_controls -->
- A broad `gh api` approval can also complete the sharing path. <!-- test_web_approvals.py::test_existing_broad_rules_keep_their_advice_and_api_sharing -->
- I see which approval to remove. For a trailing wildcard such as `Bash(curl*)`, I see scoped choices for reading a site, downloading files or approving one command. <!-- test_web_approvals.py::test_trailing_wildcards_lead_and_offer_scoped_choices, test_web_approvals.py::test_first_finding_keeps_the_approval_edit_check_and_blanket_scope -->
- A fixed address gives no web warning. An ask or deny rule that covers the whole approval clears it in a normal scan, including one in project or managed settings. <!-- test_web_approvals.py::test_wildcard_scope_and_sandbox_leave_only_open_prefixes, test_web_approvals.py::test_bounded_and_overridden_rules_stay_out, test_web_approvals.py::test_discovery_respects_scope_and_managed_rules_but_selections_are_independent -->
- In my user or managed settings, requiring a working sandbox with a strict list of named sites, and no retries or exclusions, clears the curl and wget warning. <!-- test_web_approvals.py::test_shell_repair_closes_only_restricted_commands_and_names_remaining_approvals, test_web_approvals.py::test_strict_named_sites_close_open_web_access_but_github_and_fetch_can_remain, test_web_approvals.py::test_applying_first_step_in_user_settings_clears_the_web_warning -->
- That sandbox clears the warning in a local scan. Hosted and cloud scans keep it. <!-- test_web_approvals.py::test_only_local_scan_trusts_the_required_shell_sandbox -->
- Excluding a matching command from the sandbox brings the warning back, except for a project exclusion when managed policy requires the strict sandbox. <!-- test_web_approvals.py::test_wildcard_scope_and_sandbox_leave_only_open_prefixes, test_web_approvals.py::test_managed_and_user_network_limits_filter_project_exceptions_and_hosts -->
- Allowing GitHub's site keeps the GitHub CLI warning, and a `WebFetch` approval still works outside these limits. <!-- test_web_approvals.py::test_shell_repair_closes_only_restricted_commands_and_names_remaining_approvals, test_web_approvals.py::test_strict_named_sites_close_open_web_access_but_github_and_fetch_can_remain -->
- `WebFetch(domain:*)` opens the sandbox's network to shell commands, even when I deny `WebFetch`. <!-- test_web_approvals.py::test_domain_wildcard_also_opens_shell_access_and_hooks_may_intervene, test_web_approvals.py::test_shell_uses_domain_grants_even_with_fetch_blocked_and_checks_proxy_and_denied_hosts -->
- With a custom network proxy, the warning stays and I'm told to restrict hosts at the proxy. <!-- test_web_approvals.py::test_shell_uses_domain_grants_even_with_fetch_blocked_and_checks_proxy_and_denied_hosts -->
- With the sandbox required but no strict site list, the warning appears in auto and bypass modes, and in plan mode unless bypass is disabled. <!-- test_web_approvals.py::test_new_host_decisions_depend_on_mode_unless_commands_can_run_outside -->
- With a command hook, I see that it might stop the command and that stay-safe can't tell. <!-- test_web_approvals.py::test_domain_wildcard_also_opens_shell_access_and_hooks_may_intervene -->
- With sandboxing off, the curl warning makes no statement that sandbox limits apply. <!-- test_web_approvals.py::test_disabled_sandbox_does_not_claim_limits_apply -->
- With a curl, wget or `gh api` approval, the first step covers the sandbox and names what's left to change for GitHub and `WebFetch`. <!-- test_web_approvals.py::test_first_repair_merges_shared_sandbox_step_and_names_remaining_edits, test_web_approvals.py::test_applying_first_step_in_user_settings_clears_the_web_warning -->

### Claude Code saved approvals
Tests: [test_saved_approvals.py](../tests/overview_lists_findings_first/test_saved_approvals.py), [test_short.py](../tests/overview_lists_findings_first/test_short.py)

- For each file, I see how many approvals without their own finding cover a whole program, are narrower or are unclear. <!-- test_saved_approvals.py::test_each_file_links_to_one_group_with_all_rule_positions_and_separate_credentials, test_saved_approvals.py::test_many_rules_add_counts_but_only_known_broad_program_names_to_the_opening, test_saved_approvals.py::test_unclassified_patterns_do_not_count_as_narrower_commands -->
- I see each Bash approval's position and edit, and that a rule can cover more than the command I remember or that I should check its scope. <!-- test_saved_approvals.py::test_one_shortcut_after_a_bash_web_finding_keeps_its_short_scope, test_saved_approvals.py::test_many_bash_approvals_share_scope_and_advice_but_keep_their_edits, test_saved_approvals.py::test_each_file_links_to_one_group_with_all_rule_positions_and_separate_credentials -->
- I see ordinary npm settings, a script path and a mirror host counted as unrated approvals without a login warning. <!-- test_short.py::test_ordinary_npm_settings_paths_and_hosts_keep_their_approval_without_revocation -->
- I see affected rule counts by settings file on the short screen and a credential warning in the combined summary. <!-- test_short.py::test_saved_logins_count_by_file_with_tracking_and_unread_settings -->
- An approval that may contain a credential gets its own finding. <!-- test_saved_approvals.py::test_each_file_links_to_one_group_with_all_rule_positions_and_separate_credentials -->
- JSON and SARIF keep one entry per approval. <!-- test_saved_approvals.py::test_exports_keep_the_entry_for_each_approval_after_rendering_a_group -->

### What to change
Tests: [test_fix_first.py](../tests/overview_lists_findings_first/test_fix_first.py), [test_claude_opening.py](../tests/overview_lists_findings_first/test_claude_opening.py), [test_combined_summary.py](../tests/overview_lists_findings_first/test_combined_summary.py)

- Codex changes follow finding order, with findings that share a change listed together. With no findings, the list is left out. <!-- test_fix_first.py::test_no_findings_leave_out_fix_first, test_fix_first.py::test_markdown_lists_every_fix_when_there_are_one_to_three_findings, test_fix_first.py::test_codex_markdown_and_saved_page_link_all_fixes_before_the_full_list, test_claude_opening.py::test_no_findings_omit_both_sections -->
- With full access and on-request approval, one sandbox change covers both findings. After I apply it and rescan, both clear. <!-- test_fix_first.py::test_numbered_fixes_keep_configuration_labels, test_fix_first.py::test_shared_sandbox_change_links_to_both_findings_and_clears_them -->
- With full access and approvals set to `never`, I see separate changes for commands and tool requests. <!-- test_fix_first.py::test_full_access_distinguishes_command_and_tool_approval_changes -->
- With workspace-write, changes name their action, such as restricting credential reads or reviewing a server's startup. <!-- test_fix_first.py::test_workspace_and_server_changes_name_the_action_for_each_finding -->
- The rule index explains the rules ranked in the Codex summary. <!-- test_fix_first.py::test_every_ranked_rule_has_a_rule_index_entry -->
- In a combined report, the Claude Code section links to the shared repair for project launches. <!-- test_combined_summary.py::test_combined_launch_guidance_links_to_the_shared_repairs_and_evidence -->

### When the Bash sandbox is off, on or uncertain
Tests: [test_claude_sandbox_summary.py](../tests/overview_lists_findings_first/test_claude_sandbox_summary.py), [test_claude_snapshot_labels.py](../tests/overview_lists_findings_first/test_claude_snapshot_labels.py), [test_managed_sandbox_scope.py](../tests/overview_lists_findings_first/test_managed_sandbox_scope.py)

- I see when the Bash sandbox is off. When a setting turns it off, I see which file to change. <!-- test_claude_sandbox_summary.py::test_opening_gives_the_sandbox_step_or_the_sandbox_off_paragraph, test_claude_sandbox_summary.py::test_explicit_sandbox_off_keeps_the_short_sentence_with_a_sandbox_step, test_claude_sandbox_summary.py::test_discovery_gives_one_sandbox_edit_in_the_opening, test_claude_sandbox_summary.py::test_discovery_gives_the_project_sandbox_edit_once_when_it_overrides_the_user_setting, test_claude_sandbox_summary.py::test_discovery_names_both_files_that_turn_the_sandbox_off, test_claude_sandbox_summary.py::test_project_sandbox_reports_off_without_user_settings -->
- In auto or bypass mode, when a file turns the sandbox on with default retries, I see which file, and that Claude can retry commands outside it. <!-- test_claude_sandbox_summary.py::test_discovery_names_the_project_sandbox_and_user_mode, test_claude_sandbox_summary.py::test_discovery_qualifies_the_project_sandbox_when_its_file_may_not_load, test_claude_sandbox_summary.py::test_discovery_names_the_user_sandbox_when_enabled_there -->
- When that file may fail to load, the sandbox is described as on only if it loads. <!-- test_claude_sandbox_summary.py::test_discovery_qualifies_the_project_sandbox_when_its_file_may_not_load -->
- When my project turns the sandbox on or its settings can't be read, the opening doesn't say the sandbox is off. <!-- test_claude_sandbox_summary.py::test_an_override_unknown_or_project_only_omission_does_not_report_sandbox_off -->
- With several selected files, the sandbox-off message names the file it applies to. <!-- test_claude_sandbox_summary.py::test_selected_files_keep_the_sandbox_paragraph_for_the_file_without_an_edit, test_claude_sandbox_summary.py::test_selected_files_identify_only_the_snapshot_with_sandbox_explicitly_off -->
- When the sandbox sentences leave out a default-mode file I selected, I'm pointed to its setup. <!-- test_claude_snapshot_labels.py::test_discovery_uses_the_project_path_and_leaves_out_the_setup_pointer, test_claude_snapshot_labels.py::test_sandbox_sentence_points_to_setup_when_it_leaves_out_a_selected_file, test_claude_snapshot_labels.py::test_sandbox_sentences_cover_both_selected_files_without_a_setup_pointer, test_claude_snapshot_labels.py::test_sandbox_sentences_keep_the_setup_pointer_for_an_unmentioned_third_file -->
- On native Windows, I see that the sandbox needs WSL2. <!-- test_claude_sandbox_summary.py::test_on_native_windows_without_the_reads_finding_the_opening_says_the_sandbox_needs_wsl2_once, test_claude_sandbox_summary.py::test_on_native_windows_with_the_reads_finding_the_opening_leaves_out_the_windows_note, test_claude_sandbox_summary.py::test_on_macos_and_linux_the_opening_leaves_out_the_windows_note -->
- When managed policy overrides my sandbox switch, the opening names the policy file and setup shows mine as this file's setting. <!-- test_managed_sandbox_scope.py::test_user_switch_is_file_scoped_beside_the_managed_sandbox_summary_in_both_directions -->

## [group_claude_report_changes] I can see which settings to change to address Claude Code findings.
Issue: https://github.com/chalkbadger/stay-safe/issues/1249
Tests: [tests/group_claude_report_changes/](../tests/group_claude_report_changes/)

### Saved Bash approvals
Tests: [test_matching_ask.py](../tests/group_claude_report_changes/test_matching_ask.py)

- When a recognized ask matches my approval exactly, I no longer see that warning or its unchecked ask. <!-- test_matching_ask.py::test_equal_prefixes_clear_only_their_warning_and_gap -->
- My user and project files can supply the two rules together, while selected files stand alone. <!-- test_matching_ask.py::test_discovered_files_share_asks_but_selected_and_private_files_do_not -->
- I still see the warning when a launch or policy can leave out the ask. <!-- test_matching_ask.py::test_launch_and_policy_exclusions_keep_the_approval -->
- I still see the warning when my settings can skip the prompt. <!-- test_matching_ask.py::test_no_prompt_settings_hooks_and_mods_keep_the_approval, test_matching_ask.py::test_sandbox_auto_approval_only_prevents_whole_tool_coverage -->
- I still see my approval when the scanner cannot rule out a Bash permission request hook. <!-- test_matching_ask.py::test_permission_request_needs_a_known_non_bash_matcher, test_matching_ask.py::test_unknown_handler_or_unread_source_keeps_the_warning_until_checked -->
- After I confirm a project Python prompt, I see the deciding rule checked and an unrelated rule still unchecked. <!-- test_matching_ask.py::test_project_python_fix_clears_only_the_used_rule_gap -->
- After I confirm the sample changes, the reports agree on what remains and undo restores the warnings. <!-- test_matching_ask.py::test_sample_fix_and_undo_agree_across_reports -->

### Reviewing shell prompts in a terminal
Tests: [test_fix_command.py](../tests/group_claude_report_changes/test_fix_command.py), [test_manual_backup.py](../tests/group_claude_report_changes/test_manual_backup.py)

- The manual backup command succeeds when I already have a regular backup. <!-- test_manual_backup.py::test_existing_copy_succeeds_without_relying_on_cp_skip_status -->
- If the manual copy fails, I see an error. <!-- test_manual_backup.py::test_failed_copy_exposes_the_error -->
- When a supported change is available, my short terminal report replaces the paste block with the command for my installation. <!-- test_fix_command.py::test_short_terminal_replaces_only_eligible_block_with_matching_command, test_fix_command.py::test_terminal_ends_with_the_two_aligned_commands -->
- An unsafe or ambiguous destination gets no fix command. <!-- test_fix_command.py::test_unsafe_target_gets_no_command -->

### Prompts before Claude pushes or publishes
Tests: [test_sharing_changes.py](../tests/group_claude_report_changes/test_sharing_changes.py), [test_paste.py](../tests/group_claude_report_changes/test_paste.py), [test_grouped_changes.py](../tests/group_claude_report_changes/test_grouped_changes.py)

- In auto mode, I see that Claude may publish without asking me, and the push and publish prompts to add. <!-- test_sharing_changes.py::test_auto_without_publish_grant_prompts_for_option_forms_and_explains_costs, test_sharing_changes.py::test_auto_mode_explains_what_matching_publish_asks_change -->
- The prompts cover commands with options first, such as `git -C . push`. They can also catch other Git commands with a `push` argument. <!-- test_sharing_changes.py::test_auto_without_publish_grant_prompts_for_option_forms_and_explains_costs, test_sharing_changes.py::test_overlapping_implicit_auto_and_sharing_show_option_cost_once -->
- Prompts my ask or deny rules already cover are left out. A rule that covers only option forms leaves the plain ones in. <!-- test_sharing_changes.py::test_publish_prompts_remain_after_git_and_github_are_covered, test_sharing_changes.py::test_middle_wildcards_and_option_prefixes_cover_only_option_forms, test_sharing_changes.py::test_existing_rules_cover_only_matching_prompts, test_sharing_changes.py::test_mixed_readers_share_one_change_and_name_the_remaining_command -->
- After I add the prompts, I still see that an approved script or package install could push. <!-- test_sharing_changes.py::test_publish_prompts_remain_after_git_and_github_are_covered, test_sharing_changes.py::test_merged_block_leaves_only_script_or_package_access, test_sharing_changes.py::test_blanket_bash_rescan_keeps_web_and_script_risk_after_direct_asks -->
- When I select a file with bypass mode on, I'm offered prompts that work in interactive sessions, and I see that scripts could still push. <!-- test_sharing_changes.py::test_script_warning_stays_with_selected_bypass_after_direct_asks, test_sharing_changes.py::test_bypass_offers_matching_interactive_prompts_and_rescans -->
- For a GitHub MCP server, I see how to ask before a write tool. Adding the suggested prompts clears the direct sharing warning. <!-- test_sharing_changes.py::test_github_mcp_block_prompts_for_remaining_writes, test_sharing_changes.py::test_only_configured_github_server_supplies_a_write_tool_template -->
- I see which findings the prompts clear and which saved approvals I still need to remove. <!-- test_paste.py::test_direct_asks_leave_saved_approvals_to_remove -->
- I see that Bash rules match a command as written, with examples they miss, such as a Git alias or a script. <!-- test_grouped_changes.py::test_markdown_states_the_bash_rule_limit_once_and_keeps_each_findings_examples, test_grouped_changes.py::test_bash_note_stays_in_the_first_finding_when_no_change_adds_bash_rules -->

### What the changes can interrupt
Tests: [test_paste.py](../tests/group_claude_report_changes/test_paste.py), [test_sharing_changes.py](../tests/group_claude_report_changes/test_sharing_changes.py)

- Before I require the sandbox, I see that Claude Code won't start without it and what it needs. <!-- test_paste.py::test_startup_and_merge_instructions_before_paste -->
- I see what the sandbox can interrupt, such as tools, connections and Git staging, and how to set a writable npm cache before and after enabling it in an npm project. <!-- test_paste.py::test_npm_cache_with_block_and_after_applying_it, test_paste.py::test_npm_cache_uses_one_loadable_snapshot, test_paste.py::test_npm_cache_follows_loadable_project_override, test_sharing_changes.py::test_enabling_sandbox_names_cache_and_staging_costs, test_paste.py::test_discovered_asks_and_costs -->
- npm and GitHub logins stay readable in the sandbox unless I block them. <!-- test_sharing_changes.py::test_sandbox_advice_names_readable_logins_once_for_install_and_curl, test_sharing_changes.py::test_mixed_readers_share_one_change_and_name_the_remaining_command -->
- A registry I allow for installs can also be reached for publishing. <!-- test_sharing_changes.py::test_auto_without_publish_grant_prompts_for_option_forms_and_explains_costs -->
- With a custom configuration directory in auto or bypass mode, I see that the `Edit` rule asks before every file edit. <!-- test_paste.py::test_bare_edit_cost_precedes_the_custom_directory_paste_block -->
- When the block turns off bypass mode, I see that this can prompt for commands and edits. <!-- test_paste.py::test_whole_paste_replaces_bypass_only_in_target -->
- I see that blocking `.env` reads can affect test and dev commands. <!-- test_paste.py::test_project_rule_and_exception -->

### Which file each change goes in
Tests: [test_paste.py](../tests/group_claude_report_changes/test_paste.py), [test_grouped_changes.py](../tests/group_claude_report_changes/test_grouped_changes.py)

- When my project turns the sandbox off, the sandbox step names the project file, and changes for my user settings stay separate. <!-- test_paste.py::test_mixed_project_keeps_user_asks_manual, test_grouped_changes.py::test_discovery_sandbox_step_names_the_file_that_sets_enabled -->
- When I select several files, each one keeps its own changes. <!-- test_paste.py::test_already_on_home_rule_stays_with_its_snapshot, test_paste.py::test_selected_snapshots_and_conflicts, test_grouped_changes.py::test_json_keeps_independent_snapshots_and_deduplicates_user_rules, test_grouped_changes.py::test_sandbox_change_covers_the_process_finding_for_its_own_file -->
- When bypass mode is on in the block's file, the block switches it to default mode. <!-- test_paste.py::test_whole_paste_replaces_bypass_only_in_target, test_grouped_changes.py::test_discovered_bypass_step_links_the_mode_findings_and_preserves_the_edit_step -->
- For bypass in my user settings, that change comes first. <!-- test_grouped_changes.py::test_bypass_change_comes_first_for_a_known_settings_file -->
- With managed-only permission rules, I'm sent to my administrator and the block leaves my permission rules out. <!-- test_paste.py::test_custom_directory_and_managed_rules -->
- In auto mode, when managed policy turns the sandbox off, I see which `kill`, `pkill` and `killall` rules are missing. If policy allows managed rules only, I'm sent to my administrator. <!-- test_paste.py::test_managed_kill_ask_leaves_only_the_process_denies, test_paste.py::test_only_plain_kill_remains_in_process_edits_and_paste, test_paste.py::test_managed_sandbox_off_keeps_process_ask_and_denies_separate -->
- Each step links to the findings it covers. The rest are linked after the steps. <!-- test_grouped_changes.py::test_markdown_groups_fixes_in_finding_order_and_links_the_rest, test_grouped_changes.py::test_auto_findings_point_to_their_steps_in_selected_and_discovered_reports, test_grouped_changes.py::test_saved_finding_links_to_the_numbered_step_after_the_bypass_step, test_grouped_changes.py::test_discovered_bypass_step_links_the_mode_findings_and_preserves_the_edit_step, test_grouped_changes.py::test_auto_mode_keeps_the_plugin_hook_with_a_monitor_gap_on_the_closing_line -->
- The finding for stopping programs keeps its own instructions for the deny rules. <!-- test_grouped_changes.py::test_auto_findings_point_to_their_steps_in_selected_and_discovered_reports -->
- Project launches link to their own fix, or to a shared one when several agents are launched. <!-- test_grouped_changes.py::test_what_to_change_links_the_codex_alias_and_shared_launch_advice, test_grouped_changes.py::test_what_to_change_points_mixed_launches_to_their_shared_fix, test_grouped_changes.py::test_what_to_change_points_one_gemini_launch_to_its_own_fix -->
- The same block appears in Markdown, the terminal, the saved page and JSON. <!-- test_paste.py::test_discovered_asks_and_costs, test_paste.py::test_formats_agree -->
- When my settings are missing, I see a command for checking a file I choose. <!-- test_paste.py::test_missing_settings_command_in_terminal_and_html -->

### Hooks that can miss or allow a command
Tests: [test_grouped_changes.py](../tests/group_claude_report_changes/test_grouped_changes.py)

- In auto or bypass mode, when a Bash hook matcher in my settings leaves out Monitor, I see how to include it or deny Monitor. <!-- test_grouped_changes.py::test_saved_page_links_the_bash_hook_matcher_edit_only_when_monitor_is_missing, test_grouped_changes.py::test_auto_mode_monitor_edit_covers_each_bash_matcher_group -->
- In bypass mode, a Bash hook that continues on failure gets a step to block instead, even when I deny Monitor. <!-- test_grouped_changes.py::test_what_to_change_names_the_failing_hook_and_links_its_finding_in_bypass_mode -->
- That step is left out when the hook already blocks on failure, is async or ends in `|| true`, or I use default mode. <!-- test_grouped_changes.py::test_what_to_change_names_the_failing_hook_and_links_its_finding_in_bypass_mode -->

### Secret files
Tests: [test_paste.py](../tests/group_claude_report_changes/test_paste.py)

- A broad `Read` deny still needs the SSH and AWS denies to block sandboxed commands. After I add them, a rescan confirms the block. <!-- test_paste.py::test_broad_read_rules_keep_missing_sandbox_denies_in_the_block -->
- With the sandbox already on, adding the home `.env` block is confirmed on rescan. <!-- test_paste.py::test_merge_auto_with_sandbox_already_on_and_rescan -->
- The block leaves out secret rules that my settings already cover or that my exceptions would defeat. <!-- test_paste.py::test_sandbox_on_coverage_before_enabling -->
- Adding the project `.env` deny clears the finding for an instruction my sandbox only partly enforced. <!-- test_paste.py::test_project_instruction_uses_its_grouped_deny_before_unrelated_read_advice -->

### Merging, rescanning and undoing
Tests: [test_paste.py](../tests/group_claude_report_changes/test_paste.py)

- Before the first step, I can match a selected settings label to its position on the command line. <!-- test_paste.py::test_selection_order_precedes_the_first_step_without_paths -->
- When I select several files, I see which ones to copy and restore for the suggested edits. <!-- test_paste.py::test_recovery_names_only_selected_files_with_edits_in_argument_order -->
- I see how to back up and undo a saved approval edit even without a block. <!-- test_paste.py::test_approval_only_has_backup_and_undo_without_paste -->
- Before I paste, I see which saved approvals need manual attention. <!-- test_paste.py::test_paste_points_to_manual_approval_and_separate_user_recovery -->
- I can check and undo a separate user edit even when I create the file. <!-- test_paste.py::test_paste_points_to_manual_approval_and_separate_user_recovery, test_paste.py::test_private_rescan_keeps_user_edit_separate_and_approval_until_removed, test_paste.py::test_web_approval_alone_gets_user_recovery_without_selected_scope_in_discovery -->
- The saved approval stays flagged after the merge until I remove it separately. <!-- test_paste.py::test_private_rescan_keeps_user_edit_separate_and_approval_until_removed -->
- I see how to merge the block while keeping the rest of my settings. <!-- test_paste.py::test_startup_and_merge_instructions_before_paste -->
- After I merge the auto-mode block and rescan, the push and deletion findings clear and no new block is offered. <!-- test_paste.py::test_merge_auto_and_rescan -->
- For `~/.claude/settings.json`, I get one command to back it up and one to restore it. A second backup asks before replacing the first. <!-- test_paste.py::test_plain_copy_backs_up_and_restores_user_settings -->
- For project settings, a custom configuration directory or a file I select, I see which file to copy instead of a command. <!-- test_paste.py::test_project_settings_name_the_file_to_copy_without_a_command, test_paste.py::test_backup_and_undo_name_their_file_in_readable_formats, test_paste.py::test_custom_directory_and_managed_rules -->
- Restoring my original settings brings back the warnings the block cleared. <!-- test_paste.py::test_backup_merge_rescan_and_undo_selected_settings -->
- Changing my user settings leaves a scan of a selected file unchanged. <!-- test_paste.py::test_separate_user_edit_leaves_the_selected_scan_unchanged -->

## [see_every_connection_and_setting] I see supported settings and saved approvals from my files, with defaults identified.
Issue: https://github.com/chalkbadger/stay-safe/issues/13
Tests: [tests/see_every_connection_and_setting/](../tests/see_every_connection_and_setting/)

### Shared by these checks
Tests: [test_config.py](../tests/see_every_connection_and_setting/test_config.py), [test_mcp_network_scope.py](../tests/see_every_connection_and_setting/test_mcp_network_scope.py), [test_codex_requirements.py](../tests/see_every_connection_and_setting/test_codex_requirements.py), [test_claude_settings.py](../tests/see_every_connection_and_setting/test_claude_settings.py), [test_claude_helper_commands.py](../tests/see_every_connection_and_setting/test_claude_helper_commands.py), [test_claude_cloud_helpers.py](../tests/see_every_connection_and_setting/test_claude_cloud_helpers.py), [test_claude_managed_sandbox.py](../tests/see_every_connection_and_setting/test_claude_managed_sandbox.py), [test_claude_programs.py](../tests/see_every_connection_and_setting/test_claude_programs.py), [test_claude_managed_permissions.py](../tests/see_every_connection_and_setting/test_claude_managed_permissions.py), [test_claude_auto_memory.py](../tests/see_every_connection_and_setting/test_claude_auto_memory.py), [test_system_folder.py](../tests/see_every_connection_and_setting/test_system_folder.py), [test_claude_managed_settings.py](../tests/see_every_connection_and_setting/test_claude_managed_settings.py), [test_claude_startup_config.py](../tests/see_every_connection_and_setting/test_claude_startup_config.py)

- Private commands, web addresses, paths and rule arguments are withheld from the report. <!-- test_config.py::test_known_configuration_has_exact_named_catalog_and_risks, test_mcp_network_scope.py::test_server_commands_hosts_and_urls_stay_out_of_report_formats, test_codex_requirements.py::test_mcp_allowlist_shows_names_and_source_with_identities_withheld, test_claude_settings.py::test_allow_rules_for_shell_commands_and_web_fetches, test_claude_helper_commands.py::test_commands_are_withheld_or_ignored_by_scope, test_claude_cloud_helpers.py::test_each_helper_is_listed_with_its_command_withheld, test_claude_managed_sandbox.py::test_managed_sandbox_recipe_supersedes_user_values_in_both_reports -->
- A setting or file stay-safe can't read is listed under Not checked. <!-- test_claude_settings.py::test_unreadable_files_give_a_gap_and_no_entries, test_claude_programs.py::test_unreadable_project_folder_is_a_named_gap, test_claude_settings.py::test_absent_modes_are_not_guessed_and_invalid_modes_are_withheld, test_claude_settings.py::test_an_unrecognized_mcp_ask_rule_is_listed_by_number_under_not_checked, test_claude_settings.py::test_malformed_permission_lists_and_sandbox_fields_name_the_field, test_claude_settings.py::test_non_list_deny_read_is_named_under_not_checked_without_its_value, test_claude_settings.py::test_non_list_allow_read_exits_2_and_reports_the_field_without_its_value, test_claude_settings.py::test_sandbox_filesystem_non_lists_get_one_gap_per_field, test_claude_settings.py::test_allow_list_reports_non_text_positions_and_keeps_valid_rules, test_claude_settings.py::test_malformed_allow_rules_have_ordered_positions_and_one_repair_per_file, test_claude_managed_permissions.py::test_quoted_permission_locks_are_read_and_invalid_values_leave_a_gap, test_claude_managed_permissions.py::test_unreadable_managed_lists_and_entries_leave_gaps_without_values, test_claude_auto_memory.py::test_unrecognized_values_leave_a_gap_without_showing_private_values -->
- Files I select are checked on their own, without system policy, global startup settings or the memory switch in my shell. <!-- test_config.py::test_files_remain_independent_and_identity_preserves_dotted_name, test_system_folder.py::test_runs_with_file_arguments_keep_their_selected_scope, test_codex_requirements.py::test_selected_snapshots_and_claude_only_leave_the_system_file_unopened, test_claude_managed_settings.py::test_selected_snapshots_and_codex_leave_the_system_file_unopened, test_claude_managed_settings.py::test_selected_snapshots_and_codex_leave_all_local_policy_unopened, test_claude_startup_config.py::test_selected_files_show_independent_remote_control_values, test_claude_startup_config.py::test_selected_settings_do_not_load_global_startup_values, test_claude_auto_memory.py::test_scanner_environment_shows_memory_only_in_discovery, test_claude_auto_memory.py::test_selected_settings_keep_the_files_switch_and_ignore_the_scanners_environment -->
- A Codex scan leaves Claude Code's system policy unopened, and a Claude Code scan leaves the Codex requirements file unopened. <!-- test_codex_requirements.py::test_selected_snapshots_and_claude_only_leave_the_system_file_unopened, test_claude_managed_settings.py::test_selected_snapshots_and_codex_leave_the_system_file_unopened, test_claude_managed_settings.py::test_selected_snapshots_and_codex_leave_all_local_policy_unopened -->

### Claude Code workspace trust marks
Tests: [test_claude_project_trust.py](../tests/see_every_connection_and_setting/test_claude_project_trust.py)

- I see whether this project has a trust mark. Inside a Git repository, the mark on the repository root counts. <!-- test_claude_project_trust.py::test_the_report_shows_the_mark_for_the_repository_root_or_the_folder_outside_git -->
- I see how many folders are marked as trusted, including when `CLAUDE_CONFIG_DIR` moves the account file. <!-- test_claude_project_trust.py::test_the_report_shows_the_mark_for_the_repository_root_or_the_folder_outside_git, test_claude_project_trust.py::test_the_custom_account_file_counts_only_absolute_project_keys_and_shows_zero -->
- I see how many marked folders are missing, and that they may have been deleted or marked before a clone. <!-- test_claude_project_trust.py::test_the_discovery_report_counts_confirmed_missing_marks_and_explains_them -->

### Codex settings listed from each config file
Tests: [test_config.py](../tests/see_every_connection_and_setting/test_config.py), [test_saved_scan_example.py](../tests/see_every_connection_and_setting/test_saved_scan_example.py), [test_notify_screen.py](../tests/see_every_connection_and_setting/test_notify_screen.py)

- I see `notify` with a finding that it can start a program. <!-- test_config.py::test_known_configuration_has_exact_named_catalog_and_risks -->
- On the first screen I see when a local `notify` program can receive my messages for the turn and Codex's final reply. <!-- test_notify_screen.py::test_removing_one_recipient_leaves_the_other_on_rescan, test_notify_screen.py::test_an_unchecked_snapshot_keeps_the_known_handoff_and_gap, test_notify_screen.py::test_built_in_alerts_and_ignored_project_notify_do_not_add_a_recipient, test_notify_screen.py::test_combined_screen_keeps_both_recipients_and_ranked_overflow, test_notify_screen.py::test_full_formats_keep_the_notification_and_same_program_server_distinct_and_private -->
- With two config files, each approval policy and MCP server is listed under its own file. <!-- test_config.py::test_files_remain_independent_and_identity_preserves_dotted_name -->
- The saved-scan example shows a server's tool-description flag beside its approval policy. <!-- test_saved_scan_example.py::test_published_example_pairs_the_flag_with_the_selected_snapshot -->

### Codex network access for commands
Tests: [test_mcp_network_scope.py](../tests/see_every_connection_and_setting/test_mcp_network_scope.py)

- With workspace-write network access off, I see that the limit covers commands only, with the MCP servers that may still connect. <!-- test_mcp_network_scope.py::test_network_off_names_stdio_http_and_unknown_servers_in_its_snapshot -->
- That note is left out when my servers are disabled, network access is on, or the mode is read-only. <!-- test_mcp_network_scope.py::test_network_off_names_stdio_http_and_unknown_servers_in_its_snapshot, test_mcp_network_scope.py::test_network_line_with_no_applicable_servers_or_network_limit_stays_unchanged -->

### Codex inheritance left unset in a project file
Tests: [test_codex_project_inheritance.py](../tests/see_every_connection_and_setting/test_codex_project_inheritance.py)

- When I select my project's `.codex/config.toml` with `--workspace` and without `inherit`, I see it as unset and its effective value as unknown. <!-- test_codex_project_inheritance.py::test_selected_project_setup_shows_unset_inheritance_and_supported_policy_fields -->

### Hooks in the Codex home
Tests: [test_hooks_json.py](../tests/see_every_connection_and_setting/test_hooks_json.py)

- Hooks in `config.toml` and `hooks.json` are listed separately, and `hooks.json` is read even without a `config.toml`. <!-- test_hooks_json.py::test_the_same_event_in_both_files_has_two_distinct_sources, test_hooks_json.py::test_home_hooks_give_a_policy_gap_or_a_read_error_even_without_config_toml -->
- When I have hooks, their execution policy is listed under Not checked. A missing `hooks.json` adds no such entry. <!-- test_hooks_json.py::test_the_same_event_in_both_files_has_two_distinct_sources, test_hooks_json.py::test_home_hooks_give_a_policy_gap_or_a_read_error_even_without_config_toml, test_hooks_json.py::test_codex_home_without_a_hooks_json_file_gives_no_such_gap -->

### System hooks in a normal Codex scan
Tests: [test_system_folder.py](../tests/see_every_connection_and_setting/test_system_folder.py)

- Hooks in my Codex home and in `/etc/codex/hooks.json` get separate findings, each naming its file. <!-- test_system_folder.py::test_system_and_home_hooks_have_distinct_sources_when_both_config_files_are_missing -->
- With a system hooks file and no config file, I still see the command environment and ChatGPT Apps defaults. <!-- test_system_folder.py::test_defaults_are_still_identified_with_a_system_hooks_file_and_no_home_config -->

### Codex system sandbox and approval requirements
Tests: [test_codex_requirements.py](../tests/see_every_connection_and_setting/test_codex_requirements.py)

- I see which sandbox modes and approval policies my system file allows. <!-- test_codex_requirements.py::test_system_file_shows_configured_choices_and_source_in_both_reports -->
- I also see the approval policy, reviewer and sandbox mode set in the older `managed_config.toml`. <!-- test_codex_requirements.py::test_legacy_requirements_show_each_configured_value_and_source_beside_system_lists -->
- Where the system file sets no sandbox or approval limit, I see that I can change the setting and where an administrator can limit it. <!-- test_codex_requirements.py::test_sandbox_and_approval_show_where_admins_can_set_missing_limits -->
- On Windows, the Unix system requirements file stays unopened. <!-- test_codex_requirements.py::test_windows_leaves_system_requirements_unopened -->

### Codex system network requirements
Tests: [test_network_requirements.py](../tests/see_every_connection_and_setting/test_network_requirements.py)

- I see the system file's network switches and how many domains it allows and denies for supported command traffic. <!-- test_network_requirements.py::test_configured_switches_and_domain_counts_for_supported_command_traffic -->

### Codex system plugin requirements
Tests: [test_codex_requirements.py](../tests/see_every_connection_and_setting/test_codex_requirements.py)

- When the system file locks plugins on or off, I see the lock and whether it overrides my setting. <!-- test_codex_requirements.py::test_plugins_pin_shows_the_lock_and_any_override_in_both_reports -->
- Without that lock, my plugins setting is listed as not checked. <!-- test_codex_requirements.py::test_without_a_plugins_pin_the_user_setting_stays_outside_coverage -->

### Codex system MCP requirements
Tests: [test_codex_requirements.py](../tests/see_every_connection_and_setting/test_codex_requirements.py)

- I see which MCP servers the system file allows. An empty list allows none and shows my server as off. <!-- test_codex_requirements.py::test_mcp_allowlist_shows_names_and_source_with_identities_withheld, test_codex_requirements.py::test_empty_mcp_allowlist_shows_no_servers_allowed_and_keeps_codex_apps -->
- A server that's missing from the list, or whose command or URL doesn't match, shows as off with its warnings removed. <!-- test_codex_requirements.py::test_mcp_requirements_filter_by_name_and_identity_in_both_reports -->
- A matching server keeps its warnings, and so do my servers when the system file has no list. <!-- test_codex_requirements.py::test_mcp_requirements_filter_by_name_and_identity_in_both_reports, test_codex_requirements.py::test_empty_mcp_allowlist_shows_no_servers_allowed_and_keeps_codex_apps -->

### Codex with no config file or approval left unset
Tests: [test_defaults.py](../tests/see_every_connection_and_setting/test_defaults.py), [test_plain_gaps.py](../tests/see_every_connection_and_setting/test_plain_gaps.py)

- Without a config file, I see that the command environment and ChatGPT Apps defaults were checked, and approval and sandbox settings weren't. <!-- test_defaults.py::test_absent_config_opens_with_the_defaults_even_when_saved_approvals_are_read, test_defaults.py::test_both_formats_report_cited_defaults_and_retained_gaps -->
- The advice for a missing approval policy starts with leaving it unset, because `on-request` can skip prompts in a project marked untrusted. <!-- test_plain_gaps.py::test_absent_settings_say_there_is_no_config_file_when_none_was_found, test_plain_gaps.py::test_an_omitted_approval_policy_offers_inheritance_before_the_on_request_edit -->

### Who answers Codex approval requests
Tests: [test_approvals_reviewer.py](../tests/see_every_connection_and_setting/test_approvals_reviewer.py)

- When I inspect several files, I see each file's sandbox answer separately from what I need to check in this session. <!-- test_approvals_reviewer.py::test_sandbox_answers_stay_with_their_files_and_leave_session_overrides_open -->
- With `on-request`, I see whether Codex asks me or an AI reviewer answers requests. <!-- test_approvals_reviewer.py::test_an_ai_reviewer_answers_requests_instead_of_me, test_approvals_reviewer.py::test_a_recognized_reviewer_is_not_listed_as_an_unread_setting, test_approvals_reviewer.py::test_the_user_reviewer_says_codex_asks_me -->
- With `on-request` and no reviewer set, I see that the CLI defaults to AI review in eligible workspace-write sessions from Codex 0.180.0. <!-- test_approvals_reviewer.py::test_without_the_setting_the_report_explains_the_cli_default -->
- With approval set to `never`, I see that Codex sends no approval requests, even with a reviewer set. <!-- test_approvals_reviewer.py::test_with_approval_never_the_report_does_not_say_the_reviewer_answers -->
- An invalid reviewer is named under Problems in your config file. <!-- test_approvals_reviewer.py::test_another_reviewer_value_is_a_config_problem -->

### Codex ChatGPT Apps: which apps are on and which approval applies
Tests: [test_config.py](../tests/see_every_connection_and_setting/test_config.py), [test_reserved_apps_server.py](../tests/see_every_connection_and_setting/test_reserved_apps_server.py), [test_chatgpt_apps.py](../tests/see_every_connection_and_setting/test_chatgpt_apps.py), [test_named_app_validation.py](../tests/see_every_connection_and_setting/test_named_app_validation.py)

- Turning apps off with `features.apps` or `mcp_servers.codex_apps` shows them as off in that file only. <!-- test_config.py::test_named_apps_respect_the_apps_switch_in_each_file, test_reserved_apps_server.py::test_disabled_reserved_name_turns_off_only_its_own_files_apps -->
- App warnings stay when `features.connectors = true` is set beside `features.apps = false`. <!-- test_config.py::test_named_apps_respect_the_apps_switch_in_each_file -->
- For apps I haven't named, I see whether destructive tools are on and whether `apps._default` or Codex's default decides. <!-- test_chatgpt_apps.py::test_chatgpt_apps_connection_says_whether_apps_not_named_can_change_data -->
- I see each named app's approval setting. It applies over one set on `mcp_servers.codex_apps`. <!-- test_reserved_apps_server.py::test_reserved_server_approval_comes_from_apps_instead_of_its_tool_settings, test_named_app_validation.py::test_app_and_tool_accept_each_codex_approval_mode -->
- I see that Codex sessions ignore tool filters on `mcp_servers.codex_apps`. <!-- test_reserved_apps_server.py::test_sessions_ignore_tool_filters_only_on_the_reserved_server -->
- With full access and approval `never`, turning `codex_apps` off clears the tool approval warning. Another MCP server brings it back. <!-- test_reserved_apps_server.py::test_disabled_reserved_name_does_not_supply_a_full_access_tool_connection -->

### Saved Codex approvals and other files in the rules folder
Tests: [test_saved_rules.py](../tests/see_every_connection_and_setting/test_saved_rules.py), [test_other_rules_files.py](../tests/see_every_connection_and_setting/test_other_rules_files.py)

- I see each saved approval by line number, including one that leaves out its decision. <!-- test_saved_rules.py::test_saved_lines_keep_line_numbers_part_counts_and_broad_labels, test_saved_rules.py::test_literal_approvals_keep_their_starting_line_and_words, test_saved_rules.py::test_default_and_explicit_allow_give_the_same_approval_in_every_format -->
- I see that stay-safe leaves unchecked whether another rule overrides a saved approval. <!-- test_saved_rules.py::test_saved_lines_keep_line_numbers_part_counts_and_broad_labels, test_saved_rules.py::test_scope_calls_listed_entries_candidates_with_unchecked_context_and_effect -->
- When part of a rules file can't be read, I see a gap and the approvals that could be read. <!-- test_saved_rules.py::test_unsupported_lines_preserve_supported_records, test_saved_rules.py::test_broken_input_keeps_other_approvals_without_echoing_it -->
- Another `.rules` file, or an entry whose type can't be checked, adds a Not checked item beside my approvals. <!-- test_other_rules_files.py::test_only_a_rules_extension_adds_a_gap, test_other_rules_files.py::test_an_uninspectable_sibling_reports_an_incomplete_check_and_preserves_the_approval -->
- Folders, symbolic links and pipes in the rules folder add no warning. <!-- test_other_rules_files.py::test_rules_named_directory_adds_no_gap_and_the_saved_approval_stays_visible, test_other_rules_files.py::test_symlinks_and_pipes_add_no_rules_gap_and_preserve_the_approval -->

### Which Claude Code settings files were read and when they load
Tests: [test_claude_settings.py](../tests/see_every_connection_and_setting/test_claude_settings.py), [test_claude_programs.py](../tests/see_every_connection_and_setting/test_claude_programs.py), [test_claude_project_settings_note.py](../tests/see_every_connection_and_setting/test_claude_project_settings_note.py)

- I see which settings files were read, including one with invalid settings. <!-- test_claude_settings.py::test_read_summary_counts_parsed_files_even_when_all_fields_are_invalid, test_claude_programs.py::test_discovery_reads_the_project_file_in_the_current_folder_once -->
- When my project has hooks or permission rules, I see that they load when Claude Code starts there, and where to put guards for other projects. <!-- test_claude_project_settings_note.py::test_discovered_project_hooks_and_rules_get_one_setup_note_in_each_format -->
- That note is left out for a file I select, a project without hooks or rules, or a cloud scan. <!-- test_claude_project_settings_note.py::test_notes_are_absent_for_user_settings_empty_project_guards_and_selected_snapshots, test_claude_project_settings_note.py::test_cloud_scan_keeps_the_project_hook_finding_and_omits_the_local_setup_note -->

### The Claude Code permission mode in my settings
Tests: [test_claude_settings.py](../tests/see_every_connection_and_setting/test_claude_settings.py)

- I see the permission mode I set. For `auto`, the classifier's decisions are listed as not assessed. <!-- test_claude_settings.py::test_each_permission_mode_is_listed_and_only_bypass_runs_without_asking -->
- When my project sets a mode such as `plan` over my user bypass, I see that bypass can still apply in VS Code or other projects. <!-- test_claude_settings.py::test_project_plan_scopes_user_bypass_until_the_project_mode_is_removed, test_claude_settings.py::test_project_startup_scopes_user_bypass_in_the_summary_findings_and_edit, test_claude_settings.py::test_project_manual_names_the_terminal_source_and_limits_user_bypass -->
- With `plan`, I see that file edits wait until I approve the plan, and shell commands can still change files. <!-- test_claude_settings.py::test_plan_mode_setup_distinguishes_file_edits_from_shell_commands -->
- When my project requests `auto` over my own `plan`, `default` or `manual`, I see which project key to remove. <!-- test_claude_settings.py::test_project_auto_gap_points_to_the_project_key_even_without_a_read_finding -->
- With project `auto` and my sandbox on, the caution about sandboxed Bash approvals stays when `sandbox.autoAllowBashIfSandboxed` is unset, invalid or `true`. <!-- test_claude_settings.py::test_project_auto_edit_preserves_sandbox_approval_guidance -->
- When my user and project files leave out the mode, I see which sessions can start in auto mode and how to choose a mode. <!-- test_claude_settings.py::test_missing_mode_advice_offers_an_edit_when_no_mode_is_set, test_claude_settings.py::test_unread_local_settings_leave_startup_uncertain_and_withhold_mode_edit_advice -->
- When a file I select leaves out the mode, I see that the scan can't establish my starting mode. <!-- test_claude_settings.py::test_missing_mode_advice_offers_an_edit_when_no_mode_is_set -->
- In a normal scan, a mode set in my project file is shown with its source, without advice to set it again. <!-- test_claude_settings.py::test_project_mode_resolves_the_missing_mode_only_during_discovery -->
- An unread `.claude/settings.local.json` is reported as able to override the mode, and advice to set one is withheld. <!-- test_claude_settings.py::test_unread_local_settings_leave_startup_uncertain_and_withhold_mode_edit_advice, test_claude_settings.py::test_discovery_flags_the_uninspected_project_local_file_above_the_read_mode -->
- Without a user settings file, a project mode or an unread local settings file, I see that I can create a user settings file. <!-- test_claude_settings.py::test_absent_discovered_user_file_gets_optional_creation_advice -->

### Claude Code allow, ask and deny rules and the sandbox switch
Tests: [test_claude_settings.py](../tests/see_every_connection_and_setting/test_claude_settings.py)

- I see each Bash or WebFetch allow rule by number, with a program or Git command named only when the pattern can match it. <!-- test_claude_settings.py::test_numbered_bash_setup_distinguishes_git_prefixes_from_narrower_patterns, test_claude_settings.py::test_allow_rules_for_shell_commands_and_web_fetches, test_claude_settings.py::test_a_bash_rule_names_its_program_only_when_the_rule_can_match_that_program -->
- In a normal scan, when my project turns the sandbox off, I see that its switch takes precedence over my user setting, as long as the project file can load. <!-- test_claude_settings.py::test_discovery_marks_the_project_sandbox_switch_over_the_user_switch, test_claude_settings.py::test_allow_rules_for_shell_commands_and_web_fetches -->
- Ask and deny rules stay-safe doesn't recognize are listed by number under Not checked. Recognized ones, such as `Bash(rm *)`, are left out. <!-- test_claude_settings.py::test_unrecognized_ask_and_deny_rules_and_uncovered_settings_are_gaps, test_claude_settings.py::test_an_unrecognized_mcp_ask_rule_is_listed_by_number_under_not_checked, test_claude_settings.py::test_unrecognized_ask_rules_are_named_by_number_without_a_finding, test_claude_settings.py::test_only_unrecognized_git_ask_rules_get_a_gap_and_unrelated_rules_get_no_spelling_caveat, test_claude_settings.py::test_recognized_ask_rules_allow_a_clean_exit_in_both_scan_modes, test_claude_settings.py::test_only_unrecognized_ask_and_deny_rules_get_gaps_by_number -->
- `Read`, `Edit` and `Write` allow rules outside the credential locations stay-safe checks are listed as not checked. <!-- test_claude_settings.py::test_file_tool_allowances_are_named_under_not_checked -->
- With an ask or deny rule for a command such as `git reset --hard` or `git clean`, I see that another spelling, a script or a Git alias can get past it. <!-- test_claude_settings.py::test_destructive_git_rules_get_a_command_spelling_caveat_in_three_formats -->
- A malformed rule or path list leaves the findings from my valid settings in place. <!-- test_claude_settings.py::test_malformed_deny_write_keeps_the_broad_allow_write_result, test_claude_settings.py::test_allow_list_reports_non_text_positions_and_keeps_valid_rules, test_claude_settings.py::test_malformed_allow_rules_have_ordered_positions_and_one_repair_per_file -->

### Claude Code helper commands listed with the command withheld
Tests: [test_claude_helper_commands.py](../tests/see_every_connection_and_setting/test_claude_helper_commands.py), [test_claude_cloud_helpers.py](../tests/see_every_connection_and_setting/test_claude_cloud_helpers.py)

- I see which helper commands are configured, such as `apiKeyHelper`, `statusLine` and cloud sign-in helpers. <!-- test_claude_helper_commands.py::test_commands_are_withheld_or_ignored_by_scope, test_claude_cloud_helpers.py::test_each_helper_is_listed_with_its_command_withheld -->
- I see that Claude Code ignores `processWrapper` in project settings, and Claude Desktop ignores `sshHostCommands` there. <!-- test_claude_helper_commands.py::test_commands_are_withheld_or_ignored_by_scope -->
- An invalid helper or SSH connection is named with what's wrong. <!-- test_claude_helper_commands.py::test_malformed_commands_name_the_setting_and_reason, test_claude_cloud_helpers.py::test_invalid_helper_value_names_the_setting, test_claude_helper_commands.py::test_malformed_ssh_host_commands_names_the_setting, test_claude_helper_commands.py::test_invalid_and_duplicate_connection_fields_are_reported_by_position -->

### Claude Code managed policy
Tests: [test_claude_managed_settings.py](../tests/see_every_connection_and_setting/test_claude_managed_settings.py), [test_claude_windows_managed_settings.py](../tests/see_every_connection_and_setting/test_claude_windows_managed_settings.py), [test_claude_managed_permissions.py](../tests/see_every_connection_and_setting/test_claude_managed_permissions.py)

- I see the local managed policy sources in order, including on Windows, and which ones Claude Code would choose. <!-- test_claude_managed_settings.py::test_local_policy_reports_ranked_documents_and_selected_sources_in_both_formats, test_claude_windows_managed_settings.py::test_windows_policy_shows_documents_and_selected_sources -->
- When managed policy allows only its own hooks or permission rules, mine stay listed, marked as blocked if that policy applies. <!-- test_claude_managed_settings.py::test_system_boolean_and_user_hook_appear_in_both_reports, test_claude_managed_settings.py::test_managed_lock_marks_user_and_project_hooks_and_their_findings, test_claude_managed_permissions.py::test_permission_lock_marks_the_catalog_and_findings_from_chosen_sources, test_claude_managed_permissions.py::test_quoted_permission_locks_are_read_and_invalid_values_leave_a_gap -->
- My hooks and rules carry no block mark when that switch is absent, off or in a skipped source. <!-- test_claude_managed_settings.py::test_missing_system_file_or_absent_key_supplies_no_switch, test_claude_managed_settings.py::test_hook_lock_uses_last_drop_in_and_only_the_contributing_sources, test_claude_managed_permissions.py::test_permission_lock_marks_the_catalog_and_findings_from_chosen_sources, test_claude_managed_permissions.py::test_quoted_permission_locks_are_read_and_invalid_values_leave_a_gap -->
- I see ask and deny rules by number and tool from the managed sources Claude Code would choose. <!-- test_claude_managed_permissions.py::test_managed_ask_and_deny_list_the_chosen_sources_rules_by_number_and_tool -->

### Claude Code managed sandbox and bypass settings
Tests: [test_claude_managed_sandbox.py](../tests/see_every_connection_and_setting/test_claude_managed_sandbox.py)

- I see the managed sandbox and bypass settings with the file that sets them. <!-- test_claude_managed_sandbox.py::test_managed_switch_takes_precedence_over_conflicting_user_and_project_values, test_claude_managed_sandbox.py::test_managed_sandbox_recipe_supersedes_user_values_in_both_reports -->
- Managed policy that requires the sandbox and forbids retries outside it clears the unsandboxed-read warning, even if my file turns the sandbox off. <!-- test_claude_managed_sandbox.py::test_managed_sandbox_recipe_supersedes_user_values_in_both_reports -->
- When managed policy turns the sandbox off or allows those retries, I'm sent to my administrator until the policy changes. <!-- test_claude_managed_sandbox.py::test_managed_retry_advice_targets_the_policy_and_clears_after_the_edit, test_claude_managed_sandbox.py::test_managed_sandbox_off_advice_targets_the_policy_and_clears_after_the_edit -->
- When managed policy sets the mode, the report leaves out the note that my project's Plan mode applies. <!-- test_claude_managed_sandbox.py::test_a_managed_mode_prevents_the_project_plan_conclusion -->
- With several managed sources, I see which one supplied each sandbox setting. <!-- test_claude_managed_sandbox.py::test_competing_managed_sources_preserve_siblings_and_name_the_winning_documents -->
- When an unread source could change which one applies, the choice between them stays uncertain. <!-- test_claude_managed_sandbox.py::test_unread_contributing_policy_keeps_selection_uncertain -->

### Claude Code startup connections
Tests: [test_claude_startup_config.py](../tests/see_every_connection_and_setting/test_claude_startup_config.py)

- I see the startup settings in my global config, with a warning for each one set to true that other scanned settings leave in effect. <!-- test_claude_startup_config.py::test_global_startup_values_are_listed_and_only_true_warns -->
- Chrome and IDE settings in my user or project files give no startup warning. <!-- test_claude_startup_config.py::test_chrome_and_ide_are_global_only -->
- My user request to start Remote Control gives a warning, unless a scanned file turns Remote Control off. <!-- test_claude_startup_config.py::test_remote_control_fallback_respects_scanned_settings_and_keeps_other_findings, test_claude_startup_config.py::test_user_auto_connect_warning_is_conditional_and_honors_opt_outs, test_claude_startup_config.py::test_disable_remote_control_is_listed_per_file_and_true_supersedes_the_fallback -->
- When my project has unread local settings, that warning says they can turn it off. <!-- test_claude_startup_config.py::test_user_auto_connect_warning_is_conditional_and_honors_opt_outs -->
- The older global Remote Control setting warns while the scanned settings leave it in effect. <!-- test_claude_startup_config.py::test_remote_control_fallback_respects_scanned_settings_and_keeps_other_findings, test_claude_startup_config.py::test_disable_remote_control_is_listed_per_file_and_true_supersedes_the_fallback, test_claude_startup_config.py::test_managed_remote_control_values_keep_the_policy_source -->
- I see that terminal sessions ignore a project request to start Remote Control. <!-- test_claude_startup_config.py::test_project_true_is_marked_ignored_only_in_known_project_scope -->
- A managed request gives one warning naming its file, and my project can opt out. <!-- test_claude_startup_config.py::test_one_managed_warning_respects_project_and_policy_choices, test_claude_startup_config.py::test_managed_remote_control_values_keep_the_policy_source -->

### Claude Code auto memory settings
Tests: [test_claude_auto_memory.py](../tests/see_every_connection_and_setting/test_claude_auto_memory.py)

- When a memory setting is present, I see that auto memory is on by default in local sessions. Without one, that note is absent. <!-- test_claude_auto_memory.py::test_local_setup_omits_memory_paragraph_without_a_memory_setting, test_claude_auto_memory.py::test_setup_explains_unprompted_memory_edits_even_when_configured_off, test_claude_auto_memory.py::test_scanner_environment_shows_memory_only_in_discovery, test_claude_auto_memory.py::test_each_unrecognized_memory_setting_still_shows_the_default -->
- The note says Claude edits its memory files without asking, and to control commands with ask or deny rules instead of memory. <!-- test_claude_auto_memory.py::test_setup_explains_unprompted_memory_edits_even_when_configured_off -->
- I see each memory switch with its value and where it was set. <!-- test_claude_auto_memory.py::test_setup_keeps_the_configured_boolean_and_environment_values_with_their_sources, test_claude_auto_memory.py::test_selected_settings_keep_the_files_switch_and_ignore_the_scanners_environment -->
- I see the general location of my memory directory and which file sets it, with the project's directory over mine. <!-- test_claude_auto_memory.py::test_user_settings_name_a_directory_without_a_finding, test_claude_auto_memory.py::test_setup_names_the_highest_directory_from_the_files_read, test_claude_auto_memory.py::test_setup_places_a_memory_directory_reached_through_a_symlink_in_this_project -->
- Following the private discovery hint in JSON shows my configured auto memory switch. <!-- test_claude_auto_memory.py::test_local_file_hint_appears_when_discovery_leaves_that_file_unchecked -->

## [each_risk_shows_its_cause] Each warning identifies the setting and evidence behind it.
Issue: https://github.com/chalkbadger/stay-safe/issues/13
Tests: [tests/each_risk_shows_its_cause/](../tests/each_risk_shows_its_cause/)

### Commands in Claude Code skills
Tests: [test_skill_commands.py](../tests/each_risk_shows_its_cause/test_skill_commands.py)

- The note about how project skills are checked appears when the scan meets one, including one it can't read or follow. <!-- test_skill_commands.py::test_project_skill_scope_appears_only_when_discovery_meets_a_project_skill -->
- With a plain project skill, I can tell what discovery checks and that selecting a settings file leaves project skills out. <!-- test_skill_commands.py::test_plain_project_skill_scope_in_discovery_and_selected_file -->
- When a skill holds a command that a Bash approval covers, I see the skill's line and the approval that can let it run without asking as the skill loads. <!-- test_skill_commands.py::test_quoted_command_names_the_skill_line_and_approval_once, test_skill_commands.py::test_skill_on_a_grouped_approval_stays_within_the_report_budget, test_skill_commands.py::test_skill_warning_keeps_the_budget_with_other_approval_advice, test_skill_commands.py::test_two_commands_on_one_line_count_once_per_skill, test_skill_commands.py::test_examples_and_bash_patterns_in_a_personal_skill, test_skill_commands.py::test_redirect_compares_the_command_for_allow_ask_and_deny, test_skill_commands.py::test_skill_shell_checks_bash_fallback_except_explicit_powershell, test_skill_commands.py::test_skill_keeps_the_approval_explanation_and_edit -->
- When a skill approves shell commands itself and runs one on load, I see the skill's line and that it may run each time the skill loads. <!-- test_skill_commands.py::test_a_skill_that_approves_its_own_load_command_warns_with_its_line, test_skill_commands.py::test_rules_and_switches_that_stop_a_load_command_clear_the_skills_own_warning -->
- Commands in a fenced block opened with `!` count like inline ones. <!-- test_skill_commands.py::test_commands_in_a_fenced_load_block_count_like_inline_ones -->
- A Bash ask or deny rule that covers the command clears the warning, unless the skill selects PowerShell. So does managed policy that ignores my approval, or turning off skill shell commands unless a higher-priority file turns them back on. <!-- test_skill_commands.py::test_a_skill_that_approves_its_own_load_command_warns_with_its_line, test_skill_commands.py::test_skill_shell_switch_follows_settings_precedence, test_skill_commands.py::test_competing_rules_and_selected_settings, test_skill_commands.py::test_managed_rules_and_unchecked_local_settings, test_skill_commands.py::test_redirect_compares_the_command_for_allow_ask_and_deny -->
- In Auto from my user or managed settings, a wildcard interpreter approval gives no skill warning, and a narrower matching one still does. Auto in project settings leaves the warning. <!-- test_skill_commands.py::test_auto_skill_skips_blanket_but_keeps_unconfirmed_drop, test_skill_commands.py::test_auto_skill_skips_dropped_match_and_keeps_narrow_match, test_skill_commands.py::test_skill_uses_user_and_managed_auto_but_not_project_auto -->
- When the skill approves no shell command itself, a command my settings don't approve gives no warning, and neither does a skill set to PowerShell. A marker attached to other text never does. <!-- test_skill_commands.py::test_quoted_command_names_the_skill_line_and_approval_once, test_skill_commands.py::test_attached_marker_stays_literal, test_skill_commands.py::test_skill_shell_checks_bash_fallback_except_explicit_powershell -->
- Scanning a settings file I select gives no skill warnings. An approval in `.claude/settings.local.json` alone gives none either. <!-- test_skill_commands.py::test_competing_rules_and_selected_settings, test_skill_commands.py::test_managed_rules_and_unchecked_local_settings -->

### Repeated incident stories
Tests: [test_incident_stories.py](../tests/each_risk_shows_its_cause/test_incident_stories.py)

- Findings that share an incident story link to the first one that tells it, even across agents, and keep their own incident citations. <!-- test_incident_stories.py::test_servers_and_hook_share_the_first_story_and_keep_their_own_incidents, test_incident_stories.py::test_selected_codex_files_link_to_the_first_matching_story, test_incident_stories.py::test_claude_hook_points_to_the_codex_story_in_a_combined_report -->

### Chalkbadger warnings beside findings
Tests: [test_finding_warnings.py](../tests/each_risk_shows_its_cause/test_finding_warnings.py)

- When chalkbadger data has a warning for a finding's rule, I see it linked beside the finding. The finding's existing citations stay. <!-- test_finding_warnings.py::test_claude_hook_keeps_its_existing_citations_and_links_the_matching_warning, test_finding_warnings.py::test_codex_saved_approval_keeps_its_existing_citations_and_links_the_matching_warning, test_finding_warnings.py::test_bundled_data_links_the_warning_in_a_settings_only_scan, test_finding_warnings.py::test_settings_only_scan_links_the_saved_approval_warnings_in_the_shipped_file -->
- Data that warns about a different rule leaves my report the same. <!-- test_finding_warnings.py::test_unmatched_rule_leaves_reports_unchanged_from_version_one_without_the_field -->
- When data I select holds a warning link to another site, I see that the data is invalid and still get my finding. <!-- test_finding_warnings.py::test_selected_data_rejects_warning_links_outside_the_fixed_site -->

### Codex warnings and the settings behind them
Tests: [test_report.py](../tests/each_risk_shows_its_cause/test_report.py), [test_json_fields.py](../tests/each_risk_shows_its_cause/test_json_fields.py), [test_single_attribution.py](../tests/each_risk_shows_its_cause/test_single_attribution.py)

- Codex warnings name the setting behind them and the reported incidents. A finding stays even when an incident it cites is missing from the list. <!-- test_report.py::test_cli_risks_have_expected_entries_incidents_and_status_in_both_formats, test_report.py::test_cli_reports_missing_incident_citation_and_preserves_safe_data -->
- When a saved Codex approval includes a password, such as after `db --password`, its finding warns that it may contain a credential. <!-- test_json_fields.py::test_each_optional_codex_field_appears_in_json_on_the_finding_it_is_for -->
- Separate `apps._default` warnings cover automatic approval and tools that can change or delete data. <!-- test_single_attribution.py::test_app_template_approval_applies_to_unnamed_apps_and_inherited_risks_to_enabled_named_apps -->
- When Codex runs commands without asking, the explanation makes no promise that the sandbox still applies. <!-- test_report.py::test_the_commands_without_prompts_explanation_makes_no_claim_about_the_sandbox -->

### Claude Code permission warnings and the rules that compete with them
Tests: [test_claude_risks.py](../tests/each_risk_shows_its_cause/test_claude_risks.py)

- For a Bash approval that covers Git, I can tell whether it covers `git` generally, pushes or something narrower. <!-- test_claude_risks.py::test_git_allow_warnings_distinguish_prefixes_and_clear_on_rescan -->
- Bypass mode and Bash or WebFetch approvals get warnings that name the setting and reported incidents. <!-- test_claude_risks.py::test_each_claude_code_warning_names_its_rule_setting_and_incidents -->
- The bypass warning says that from 2.1.257, project and local settings can't turn it on. <!-- test_claude_risks.py::test_bypass_finding_explains_file_scope_and_version_in_json_and_markdown -->
- When ask or deny rules could limit an approval, its warning says so. In a normal scan, that includes rules in my other settings file. <!-- test_claude_risks.py::test_competing_permission_rules_are_visible_on_each_affected_finding, test_claude_risks.py::test_a_recognized_ask_rule_keeps_its_note_without_an_unchecked_match, test_claude_risks.py::test_a_checked_mcp_ask_rule_keeps_the_bash_note_without_an_unchecked_match, test_claude_risks.py::test_discovered_allowance_names_competing_rules_in_the_other_file, test_claude_risks.py::test_discovered_allowance_names_a_recognized_project_deny_without_an_unchecked_match, test_claude_risks.py::test_discovered_allowance_marks_an_unsupported_project_deny_as_unchecked, test_claude_risks.py::test_malformed_ask_and_deny_entries_keep_valid_competitors_visible -->
- When stay-safe didn't check whether those rules match, the warning says that, and the rules are listed under Not checked. <!-- test_claude_risks.py::test_competing_permission_rules_are_visible_on_each_affected_finding, test_claude_risks.py::test_discovered_allowance_names_competing_rules_in_the_other_file, test_claude_risks.py::test_discovered_allowance_marks_an_unsupported_project_deny_as_unchecked -->
- Managed rules about stopping processes leave my npm approval's warning unchanged. <!-- test_claude_risks.py::test_unrelated_managed_process_rules_do_not_qualify_an_npm_allowance -->

### Claude Code helper commands
Tests: [test_claude_helper_commands_risk.py](../tests/each_risk_shows_its_cause/test_claude_helper_commands_risk.py), [test_claude_cloud_helpers_risk.py](../tests/each_risk_shows_its_cause/test_claude_cloud_helpers_risk.py)

- When my project sets `apiKeyHelper` or an AWS, Google Cloud or telemetry helper, I see when Claude Code can run it, that `claude -p` needs no trust prompt, and where to remove it. <!-- test_claude_helper_commands_risk.py::test_helper_finding_names_its_file_and_withholds_the_command, test_claude_cloud_helpers_risk.py::test_each_project_helper_names_its_file_and_withholds_the_command -->
- Project `fileSuggestion` and `statusLine` commands can run once I trust the folder or a parent folder. The warning says so and names the file to edit. <!-- test_claude_helper_commands_risk.py::test_helper_finding_names_its_file_and_withholds_the_command -->
- In a normal scan, when both files set the same one of these commands, the project's gets the finding and mine is marked as overridden. <!-- test_claude_helper_commands_risk.py::test_discovery_reports_the_project_helper_and_falls_back_to_the_user_helper, test_claude_cloud_helpers_risk.py::test_project_helper_overrides_user_helper_only_during_discovery, test_claude_helper_commands_risk.py::test_precedence_fallback_trust_and_independent_files -->
- With `disableAllHooks` on in my project, I see that higher-priority settings could still let `fileSuggestion` or `statusLine` run. <!-- test_claude_helper_commands_risk.py::test_project_hook_switch_and_higher_priority_settings -->
- A blank or wrong-type `apiKeyHelper` is listed under Not checked, with how to fix it. <!-- test_claude_helper_commands_risk.py::test_malformed_helper_explains_how_to_fix_it -->
- The `processWrapper` and `sshHostCommands` warnings say when each can run, and that Claude ignores them in project settings. <!-- test_claude_helper_commands_risk.py::test_helper_finding_names_its_file_and_withholds_the_command, test_claude_helper_commands_risk.py::test_selected_file_names_scope_and_project_values_cannot_enable_a_wrapper -->
- An SSH connection with missing fields or a reused ID is shown by its position, such as connection 2, so I can fix it. <!-- test_claude_helper_commands_risk.py::test_ssh_command_id_already_used_in_ssh_configs_names_the_connection, test_claude_helper_commands_risk.py::test_selected_file_reports_a_configured_command_beside_an_invalid_connection -->
- With hooks off in my user settings, `sshHostCommands` gives a note about `disableAllHooks` instead of a finding. <!-- test_claude_helper_commands_risk.py::test_user_hook_switch_changes_the_ssh_command_finding -->

### Model gateways
Tests: [test_launch_gateway.py](../tests/each_risk_shows_its_cause/test_launch_gateway.py), [test_claude_model_gateway.py](../tests/each_risk_shows_its_cause/test_claude_model_gateway.py), [test_codex_model_gateway.py](../tests/each_risk_shows_its_cause/test_codex_model_gateway.py), [test_gateway_report_with_destination_review.py](../tests/each_risk_shows_its_cause/test_gateway_report_with_destination_review.py)

- In root package scripts and Makefile recipes, a matching nonempty literal model address on a direct Claude Code or Codex launch gives a warning with the location and variable name. The command and address stay private. <!-- test_launch_gateway.py::test_only_matching_literal_launch_assignments_warn_without_disclosing_the_command -->
- When my Claude Code or Codex settings specify a model gateway, I see the setting and that the gateway can rewrite commands the agent runs. <!-- test_claude_model_gateway.py::test_each_gateway_override_names_the_setting_and_explains_its_risk, test_codex_model_gateway.py::test_only_the_selected_gateway_gets_a_warning_naming_its_setting_and_incident -->
- A proxy paired with added certificate authorities or disabled certificate checks in shared Claude Code project settings gets a gateway warning. <!-- test_claude_model_gateway.py::test_project_proxy_with_added_ca_or_disabled_checks_names_both_settings -->
- Without a qualifying project proxy, Claude Code model addresses keep separate warnings. <!-- test_claude_model_gateway.py::test_addresses_keep_individual_findings_without_a_qualifying_project_proxy -->
- A project proxy and model addresses in the same file share one explanation with the setting names and no values. <!-- test_claude_model_gateway.py::test_discovery_shares_one_gateway_explanation_and_withholds_values_in_mixed_project -->
- Incomplete proxy settings and pairs in user, managed or unscoped files stay under Not checked. <!-- test_claude_model_gateway.py::test_incomplete_pairs_and_other_scopes_keep_the_environment_gap -->
- Codex's built-in OpenAI provider gets the warning for a nonempty `openai_base_url`, including when the file omits the provider. <!-- test_codex_model_gateway.py::test_openai_override_warns_for_default_and_explicit_openai_without_sharing_the_address -->
- An empty OpenAI override or one for a different selected provider gives no warning or gap for that key. <!-- test_codex_model_gateway.py::test_empty_or_inactive_openai_override_is_recognized_without_a_warning -->
- In a Codex project file, the report lists `openai_base_url` among ignored settings. <!-- test_codex_model_gateway.py::test_project_ignores_openai_override_with_the_provider_selector -->
- For a Codex provider table, the warning needs a provider selected at the top level with its own address in the same file. <!-- test_codex_model_gateway.py::test_only_the_selected_gateway_gets_a_warning_naming_its_setting_and_incident, test_codex_model_gateway.py::test_provider_definitions_warn_only_for_an_explicit_local_selection_with_a_base_url, test_codex_model_gateway.py::test_string_selector_leaves_not_checked_even_without_a_custom_address -->
- A provider-table address that Codex ignores for a built-in provider gives no warning. <!-- test_codex_model_gateway.py::test_built_in_providers_that_ignore_base_url_get_no_gateway_warning -->
- A Codex provider name or address of the wrong type is listed under Not checked. <!-- test_codex_model_gateway.py::test_non_string_selector_or_selected_base_url_is_not_checked_and_exits_two, test_codex_model_gateway.py::test_invalid_openai_override_has_a_specific_gap -->
- Foundry and Bedrock Mantle endpoints give no gateway warning. Not checked mentions other names in `env`. <!-- test_claude_model_gateway.py::test_other_endpoint_names_stay_in_not_checked_next_to_a_gateway -->
- With a saved destination review, my short report, alone or with Codex, and my full, JSON, SARIF and saved page reports match those without one byte for byte and keep the gateway warning. <!-- test_gateway_report_with_destination_review.py::test_ordinary_reports_are_identical_with_and_without_a_saved_destination_review -->

### Claude Code startup connection warnings
Tests: [test_claude_startup_config.py](../tests/each_risk_shows_its_cause/test_claude_startup_config.py)

- Each startup setting I turn on gets a warning that names my global config, the key and the connection it can start: my signed-in browser, a running IDE or other devices. <!-- test_claude_startup_config.py::test_startup_findings_name_the_global_config_and_reach -->

### Claude Code system policy file warning
Tests: [test_claude_managed_settings_mode.py](../tests/each_risk_shows_its_cause/test_claude_managed_settings_mode.py), [test_claude_managed_policy_access.py](../tests/each_risk_shows_its_cause/test_claude_managed_policy_access.py)

- When the owner or mode could let ordinary users change my system policy file or folder, I see its path and which one is the cause. ACLs aren't checked. <!-- test_claude_managed_settings_mode.py::test_other_write_warns_on_readable_policy_without_hiding_the_switch, test_claude_managed_settings_mode.py::test_an_invalid_switch_keeps_its_gap_and_the_mode_finding, test_claude_managed_policy_access.py::test_policy_file_and_folder_warnings_name_the_path_and_untrusted_owner_or_mode, test_claude_managed_policy_access.py::test_sticky_ancestors_protect_root_owned_children_but_empty_system_folders_can_accept_policy -->
- Group write access for GID 0, or for `admin` on macOS, gives no warning. <!-- test_claude_managed_policy_access.py::test_group_write_by_root_group_or_macos_admin_group_is_allowed -->
- A policy file that isn't a JSON object is listed under Not checked, without a mode warning. <!-- test_claude_managed_settings_mode.py::test_an_unusable_policy_object_gets_a_gap_without_a_mode_finding -->

### Codex system policy access warning
Tests: [test_codex_system_policy_access.py](../tests/each_risk_shows_its_cause/test_codex_system_policy_access.py)

- When the owner or mode could let ordinary users change my Codex requirements file, its folder or the legacy policy file, I see the path, the cause and what to ask my administrator. <!-- test_codex_system_policy_access.py::test_requirements_file_and_folder_warnings_name_the_path_and_cause, test_codex_system_policy_access.py::test_legacy_policy_warning_names_unsafe_owner_or_mode_and_administrator_fix, test_codex_system_policy_access.py::test_both_agent_scan_counts_legacy_access_once_beside_requirements_and_folder -->
- A legacy policy file with invalid TOML gets no access warning. <!-- test_codex_system_policy_access.py::test_legacy_policy_warning_names_unsafe_owner_or_mode_and_administrator_fix -->

### Claude Code managed policy warnings on Windows
Tests: [test_claude_windows_managed_settings.py](../tests/each_risk_shows_its_cause/test_claude_windows_managed_settings.py)

- On Windows, when local policy comes from my user registry, I see that any program running as me could have written it. <!-- test_claude_windows_managed_settings.py::test_hkcu_warns_only_when_it_supplies_local_policy -->
- An old ProgramData policy file gets a warning that versions before 2.1.75 loaded it and later ones ignore it. <!-- test_claude_windows_managed_settings.py::test_legacy_file_warns_by_presence_and_stays_unread -->

## [same_finding_words_in_each_format] I read the same finding words in Markdown, JSON and SARIF.
Issue: https://github.com/chalkbadger/stay-safe/issues/1345
Tests: [tests/same_finding_words_in_each_format/](../tests/same_finding_words_in_each_format/)

### Findings in each format
Tests: [test_formats.py](../tests/same_finding_words_in_each_format/test_formats.py), [test_keychain.py](../tests/same_finding_words_in_each_format/test_keychain.py)

- The finding's title and opening are the same in Markdown, JSON and SARIF, for Claude Code and Codex. Markdown can group launches under a shared title. <!-- test_formats.py::test_auto_mode_cleanup_has_the_same_title_and_opening_in_each_format, test_formats.py::test_codex_inherited_environment_has_the_same_title_and_opening_in_each_format, test_formats.py::test_two_pretool_hooks_keep_their_title_opening_and_positions_in_exports, test_formats.py::test_all_fixture_opening_sentences_appear_in_json_and_sarif, test_formats.py::test_auto_and_bypass_snapshot_labels_stay_outside_exported_titles -->
- Markdown shows the details of each exported finding, with some shared conditions and edits stated once for several findings. <!-- test_formats.py::test_each_runner_export_keeps_the_consequence_shared_in_markdown, test_formats.py::test_all_exported_fixture_finding_sentences_appear_in_markdown -->
- In Markdown, JSON and SARIF, a command hook finding gives the same warnings and shows where to edit the hook. <!-- test_formats.py::test_two_pretool_hooks_keep_their_title_opening_and_positions_in_exports, test_formats.py::test_single_pretool_hook_finding_uses_the_same_words_in_exports, test_formats.py::test_two_pretool_hooks_and_startup_hook_finding_use_the_same_words_in_exports -->
- In Markdown, JSON and SARIF, I see that when Claude Code waits for a `SessionStart` command hook and it succeeds, its plain-text output could tell Claude to install or run something. <!-- test_formats.py::test_mixed_hooks_report_the_startup_output_warning_once, test_formats.py::test_two_pretool_hooks_and_startup_hook_finding_use_the_same_words_in_exports -->
- When a saved approval lets a command read Keychain, the terminal, Markdown, JSON and SARIF say Claude Code may skip its prompt and explain the macOS controls. <!-- test_keychain.py::test_keychain_conditions_incident_and_fix_stay_with_the_approval -->
- When saved approvals share a finding, I see their linked warnings and incidents before the edits. <!-- test_formats.py::test_each_group_shows_each_exported_warning_and_incident_once_before_approval_rows, test_formats.py::test_one_group_keeps_distinct_warnings_from_different_approvals -->
- Push, delete and plugin findings link to one shared `permissions.ask` edit that covers them. <!-- test_formats.py::test_all_exported_fixture_finding_sentences_appear_in_markdown -->

### Finding totals
Tests: [test_launch_counts.py](../tests/same_finding_words_in_each_format/test_launch_counts.py), [test_mcp_counts.py](../tests/same_finding_words_in_each_format/test_mcp_counts.py)

- The combined summary and each agent's Markdown report give the same finding total, including repeat launch locations and MCP server warnings. <!-- test_launch_counts.py::test_both_openings_count_each_launch_location_across_formats, test_mcp_counts.py::test_both_openings_count_nested_server_warnings_across_formats -->

## [findings_say_what_to_do] Each finding explains what is wrong and what I can do.
Issue: https://github.com/chalkbadger/stay-safe/issues/12
Tests: [tests/findings_say_what_to_do/](../tests/findings_say_what_to_do/)

### Blocking an affected Claude Code MCP server
Tests: [test_block_template.py](../tests/findings_say_what_to_do/test_block_template.py)

- Beside the open Zotero warning, I see a `deniedMcpServers` template to fill in. My private argument stays out, and the scan leaves my settings unchanged. <!-- test_block_template.py::test_open_warning_gives_a_private_fill_in_template -->

### Managed settings
Tests: [test_managed_checks.py](../tests/findings_say_what_to_do/test_managed_checks.py)

- After reading managed policy, the report says which policy fields and other settings sources it left unchecked. <!-- test_managed_checks.py::test_peer_and_network_checks_name_the_unchecked_fields_after_reading_policy, test_managed_checks.py::test_auto_mode_limits_override_check_to_unchecked_sources_after_reading_a_drop_in -->
- In Auto mode, when a policy file sets Bash auto-approval, I see which file to check, because its value is unchecked. <!-- test_managed_checks.py::test_auto_mode_names_the_unchecked_bash_override_in_the_read_file_or_drop_in -->

### Claude Code allow rule advice when workspace trust applies
Tests: [test_workspace_trust.py](../tests/findings_say_what_to_do/test_workspace_trust.py)

- When my user settings deny Bash, a project approval's finding says it is blocked and still tells me how to remove it. It also says my trust mark meets the trust requirement. <!-- test_workspace_trust.py::test_trust_note_keeps_a_user_deny_and_the_allow_rule_edit_advice -->

### Codex findings
Tests: [test_what_to_do.py](../tests/findings_say_what_to_do/test_what_to_do.py), [test_codex_requirement_advice.py](../tests/findings_say_what_to_do/test_codex_requirement_advice.py), [test_model_gateway_advice.py](../tests/findings_say_what_to_do/test_model_gateway_advice.py), [test_connected_tool_approval.py](../tests/findings_say_what_to_do/test_connected_tool_approval.py)

- Codex findings tell me what to do and which setting to change, in the file that has the problem. <!-- test_what_to_do.py::test_each_finding_gives_lower_friction_then_stricter_option_then_how_to_change_it, test_what_to_do.py::test_command_and_sandbox_edits_use_their_own_snapshot -->
- One note says the report doesn't test which calls Codex allows. <!-- test_what_to_do.py::test_shared_note_keeps_approval_outcomes_unassessed_for_each_policy -->
- When Codex skips approval or has full access, I see the list an administrator can set to block that for everyone on this computer. <!-- test_codex_requirement_advice.py::test_remaining_findings_name_the_admin_keys_and_cite_the_incident -->
- Gateway advice is to use the `read-only` sandbox and `on-request` approvals. <!-- test_model_gateway_advice.py::test_codex_gateway_advice_says_how_to_limit_writes_and_ask_for_approval -->
- An app that inherits its approval mode gets advice naming `[apps._default]`. Findings on that section say they cover apps my file doesn't name. <!-- test_connected_tool_approval.py::test_inherited_app_approval_names_the_template_until_the_app_sets_its_own_mode, test_what_to_do.py::test_app_template_findings_cover_apps_the_file_does_not_name -->

### Leaving full access in Codex
Tests: [test_codex_cached_profile_advice.py](../tests/findings_say_what_to_do/test_codex_cached_profile_advice.py), [test_codex_shared_profile_advice.py](../tests/findings_say_what_to_do/test_codex_shared_profile_advice.py)

- In Markdown, the changes for my full-access file point to one permission profile I can copy. <!-- test_codex_cached_profile_advice.py::test_each_cached_search_step_reuses_its_files_profile_and_the_edit_clears_the_gap, test_codex_shared_profile_advice.py::test_each_files_recommendations_share_one_applicable_profile -->
- Applying that profile with the approval advice clears the full-access warnings. <!-- test_codex_shared_profile_advice.py::test_each_files_recommendations_share_one_applicable_profile -->
- With cached search, the same profile clears the live-search item. That item gives the whole recipe when the file has no shared one. <!-- test_codex_cached_profile_advice.py::test_each_cached_search_step_reuses_its_files_profile_and_the_edit_clears_the_gap, test_codex_cached_profile_advice.py::test_cached_search_step_keeps_a_complete_recipe_without_one_for_its_file -->

### Advice on saved Codex approvals
Tests: [test_keep_or_change.py](../tests/findings_say_what_to_do/test_keep_or_change.py), [test_plain_findings.py](../tests/findings_say_what_to_do/test_plain_findings.py)

- When two saved approvals overlap, removing one leaves the other's finding, which says another rule can still allow the command. <!-- test_keep_or_change.py::test_removing_one_of_two_overlapping_saved_approvals_leaves_the_other_finding -->
- When a rules file has lines stay-safe can't check, each approval in it tells me to look for a rules error. With one, Codex uses none of my saved approvals. <!-- test_plain_findings.py::test_unchecked_rules_put_the_startup_check_beside_each_saved_approval, test_plain_findings.py::test_startup_check_needs_both_an_approval_and_unchecked_lines_in_its_file -->

### Claude Code permission findings
Tests: [test_claude_advice.py](../tests/findings_say_what_to_do/test_claude_advice.py), [test_keep_or_change.py](../tests/findings_say_what_to_do/test_keep_or_change.py), [test_model_gateway_advice.py](../tests/findings_say_what_to_do/test_model_gateway_advice.py), [test_claude_trust_advice.py](../tests/findings_say_what_to_do/test_claude_trust_advice.py)

- Findings for bypass mode, an off sandbox, and `Bash` and `WebFetch` approvals tell me what to change, where, and how to check it. <!-- test_claude_advice.py::test_bypass_off_sandbox_and_bash_webfetch_allow_rules_show_changes_locations_and_checks, test_claude_advice.py::test_all_domain_rule_gets_broad_advice_and_distinct_evidence -->
- Bash and WebFetch findings say my other rules can still allow the same action. <!-- test_keep_or_change.py::test_claude_allow_edits_withdraw_only_the_chosen_bash_or_fetch_allowance -->
- For a rule like `Bash(git:* push)`, I see that Claude Code reads `:*` as text and how to write the wildcard. <!-- test_claude_advice.py::test_a_bash_rule_with_a_colon_wildcard_before_the_end_says_claude_code_reads_it_as_text -->
- The credential-read advice says that on Windows, the sandbox applies in WSL2 only. <!-- test_claude_advice.py::test_credential_read_advice_limits_windows_to_wsl2_on_every_scanning_os -->
- I'm told to remove the project proxy settings unless I trust the proxy. <!-- test_model_gateway_advice.py::test_remove_project_proxy_settings_unless_trusted -->
- I see one Claude Code session check for address or proxy settings, even with several findings, and none for a script alone. <!-- test_model_gateway_advice.py::test_claude_status_check_once_for_settings_and_absent_for_script_alone -->
- With a gateway set and the sandbox off, the advice is to turn the sandbox on, because it limits what commands can access. <!-- test_model_gateway_advice.py::test_claude_gateway_advice_accounts_for_the_bash_sandbox_being_off -->
- A trust mark on a broad location, such as my home folder, gets a finding that names it and where to review it. <!-- test_claude_trust_advice.py::test_broad_recorded_marks_name_the_location_and_where_to_review_it -->

### Bypass advice when Bash sandboxing is enabled
Tests: [test_claude_bypass_sandbox_default.py](../tests/findings_say_what_to_do/test_claude_bypass_sandbox_default.py)

- When stay-safe knows my native launcher's version and I leave Bash auto-approval unset, I see its default: 2.1.323 approves eligible commands automatically, and 2.1.324 uses regular permission checks. <!-- test_claude_bypass_sandbox_default.py::test_bypass_report_states_the_known_sandbox_default_once_and_keeps_override_checks -->
- When the default can't be established, the finding explains what happens before 2.1.324 and from then on. <!-- test_claude_bypass_sandbox_default.py::test_bypass_keeps_the_two_release_explanation_when_the_default_is_unresolved -->
- With Bash auto-approval unset, the finding also says where to check for overrides before I switch modes. <!-- test_claude_bypass_sandbox_default.py::test_bypass_report_states_the_known_sandbox_default_once_and_keeps_override_checks, test_claude_bypass_sandbox_default.py::test_bypass_keeps_the_two_release_explanation_when_the_default_is_unresolved -->
- If I set Bash auto-approval to `true`, I see that sandboxed commands can still skip prompts after the switch, and how to stop that. <!-- test_claude_bypass_sandbox_default.py::test_bypass_keeps_advice_for_explicit_sandbox_approval_with_a_known_launcher -->
- A rule that denies all Bash keeps it blocked after the switch, if the settings checked apply. <!-- test_claude_bypass_sandbox_default.py::test_bypass_keeps_the_whole_bash_deny_advice_with_a_known_launcher -->

### Approvals that can run scripts
Tests: [test_npm_allowance.py](../tests/findings_say_what_to_do/test_npm_allowance.py), [test_script_allowance.py](../tests/findings_say_what_to_do/test_script_allowance.py), [test_npm_wait.py](../tests/findings_say_what_to_do/test_npm_wait.py)

- When Claude Code can install arbitrary npm packages without asking, I see how to set and check a one-week wait once, after the approval fix. <!-- test_npm_wait.py::test_broad_installs_show_one_week_wait_after_approval_repair, test_npm_wait.py::test_no_wait_without_unblocked_arbitrary_npm_arguments, test_npm_wait.py::test_project_and_selected_approvals_respect_each_snapshots_blocks, test_npm_wait.py::test_resolved_managed_install_shows_wait_and_administrator_repair -->
- I get the advice without Stay Safe opening my `.npmrc` or showing its login. <!-- test_npm_wait.py::test_project_install_advice_leaves_npm_login_unread_and_unreported -->
- An npm approval in my user settings warns that when it covers a project script, the project chooses the code that runs. I see how to remove it. <!-- test_npm_allowance.py::test_discovered_npm_user_allowance_explains_project_scripts_without_showing_arguments -->
- That project-code warning is left out for project rules, files I select, and approvals a deny rule blocks. <!-- test_npm_allowance.py::test_npm_script_risk_is_absent_outside_discovered_unblocked_user_npm_rules -->
- Approvals for script runners such as `npm test`, `make`, `python` or `bash` warn that the command can start other programs, even agents without permission prompts. <!-- test_script_allowance.py::test_literal_runner_rules_explain_what_the_allowed_command_can_start, test_script_allowance.py::test_grouped_interpreters_keep_the_script_warning_and_each_location -->
- That warning goes away when I remove those approvals or deny Bash. <!-- test_script_allowance.py::test_project_runner_consequence_follows_remaining_unblocked_approvals, test_script_allowance.py::test_npm_install_consequence_and_rule_repair_without_a_launch -->

### Claude Code upgrades for hook edits
Tests: [test_claude_upgrade.py](../tests/findings_say_what_to_do/test_claude_upgrade.py)

- When a hook change needs a newer Claude Code, I see the version to install. If a release advisory applies too, that one version covers both. <!-- test_claude_upgrade.py::test_upgrade_covers_the_hook_edit_and_the_advisory_when_both_apply, test_claude_upgrade.py::test_hook_edit_gets_an_upgrade_target_until_the_launcher_supports_it -->
- Without a hook change to make, the advisory gives its own fixed version. <!-- test_claude_upgrade.py::test_advisory_keeps_its_own_minimum_without_a_hook_change_to_make -->

### Helper commands and startup connections
Tests: [test_claude_advice.py](../tests/findings_say_what_to_do/test_claude_advice.py), [test_keep_or_change.py](../tests/findings_say_what_to_do/test_keep_or_change.py), [test_claude_startup_config.py](../tests/findings_say_what_to_do/test_claude_startup_config.py)

- Advice for `apiKeyHelper`, `fileSuggestion` or `statusLine` names the file to remove it from. <!-- test_claude_advice.py::test_command_edits_name_the_user_file_or_selected_snapshot -->
- Removing one of two `sshHostCommands` connections leaves the other's command as a finding. <!-- test_keep_or_change.py::test_removing_one_ssh_connection_keeps_the_other_connection_command -->
- I see what to change in my global config to turn off each startup connection, and how to skip Chrome for one session. <!-- test_claude_startup_config.py::test_startup_findings_explain_how_to_turn_off_each_default -->

### System policy for Claude Code
Tests: [test_claude_managed_settings_mode.py](../tests/findings_say_what_to_do/test_claude_managed_settings_mode.py), [test_claude_managed_policy_access.py](../tests/findings_say_what_to_do/test_claude_managed_policy_access.py), [test_claude_windows_managed_settings.py](../tests/findings_say_what_to_do/test_claude_windows_managed_settings.py)

- When ordinary users could change my policy file or folder, I'm told to ask my administrator to restrict who can write to it. <!-- test_claude_managed_settings_mode.py::test_a_mode_finding_asks_an_administrator_to_review_and_secure_the_file, test_claude_managed_policy_access.py::test_owner_mode_and_link_findings_give_the_administrator_the_matching_fix -->
- The finding says that ACLs and other access controls decide whether a change was possible. <!-- test_claude_managed_settings_mode.py::test_a_mode_finding_asks_an_administrator_to_review_and_secure_the_file -->
- When a policy file is a link out of the system folder, the advice is to replace it with a file inside. <!-- test_claude_managed_policy_access.py::test_owner_mode_and_link_findings_give_the_administrator_the_matching_fix -->
- On Windows, I see what to ask my administrator to do, and that a policy's presence alone doesn't show who chose it. <!-- test_claude_windows_managed_settings.py::test_windows_policy_findings_give_administrator_advice -->

## [understand_inspection_limits] I can tell what the report establishes and what needs further checking.
Issue: https://github.com/chalkbadger/stay-safe/issues/97
Tests: [tests/understand_inspection_limits/](../tests/understand_inspection_limits/)

### Configured settings and unchecked behavior
Tests: [test_configured_limits.py](../tests/understand_inspection_limits/test_configured_limits.py)

- I see how to withdraw the scheduling approval and Downloads trust and where to keep logins out. <!-- test_configured_limits.py::test_configured_gaps_explain_the_edit_without_promising_a_prompt -->
- The unchecked approval names CronCreate as a tool to schedule prompts. <!-- test_configured_limits.py::test_only_bare_croncreate_names_scheduling_under_unchecked_approvals -->
- Attribution clears review only with supported text fields and an explicit choice to omit session links. <!-- test_configured_limits.py::test_only_documented_preferences_clear_the_gap_and_session_links_stay_unchecked -->
- I see when the trusted projects include my Downloads folder. <!-- test_configured_limits.py::test_only_trust_for_this_homes_downloads_is_named_and_project_settings_stay_unchecked -->

### Skill approvals
Tests: [test_skill_grants.py](../tests/understand_inspection_limits/test_skill_grants.py)

- I see when a skill or its approvals could not be checked. <!-- test_skill_grants.py::test_unknown_grant_or_unreadable_skill_prevents_a_clean_scan -->
- A rule that goes unchecked in settings also shows a gap in a skill. <!-- test_skill_grants.py::test_settings_and_skill_grants_agree_on_unchecked_rules -->
- I see a gap for skill file approvals outside the coverage of the settings check without seeing the private path. <!-- test_skill_grants.py::test_file_grants_outside_settings_coverage_show_a_private_gap -->

### Shared by these checks
Tests: [test_claude_rule_scope.py](../tests/understand_inspection_limits/test_claude_rule_scope.py), [test_source_inventory.py](../tests/understand_inspection_limits/test_source_inventory.py), [test_claude_startup_config.py](../tests/understand_inspection_limits/test_claude_startup_config.py), [test_claude_permission_placement.py](../tests/understand_inspection_limits/test_claude_permission_placement.py), [test_claude_sandbox_gaps.py](../tests/understand_inspection_limits/test_claude_sandbox_gaps.py), [test_selected_config_failures.py](../tests/understand_inspection_limits/test_selected_config_failures.py), [test_codex_goal_budget.py](../tests/understand_inspection_limits/test_codex_goal_budget.py), [test_codex_requirements.py](../tests/understand_inspection_limits/test_codex_requirements.py), [test_ruled_out.py](../tests/understand_inspection_limits/test_ruled_out.py), [test_untrusted_project_skills.py](../tests/understand_inspection_limits/test_untrusted_project_skills.py), [test_account_links.py](../tests/understand_inspection_limits/test_account_links.py), [test_apps_server_launch.py](../tests/understand_inspection_limits/test_apps_server_launch.py), [test_mcp_filter_gaps.py](../tests/understand_inspection_limits/test_mcp_filter_gaps.py), [test_codex_usage.py](../tests/understand_inspection_limits/test_codex_usage.py), [test_codex_forwarding.py](../tests/understand_inspection_limits/test_codex_forwarding.py), [test_counts.py](../tests/understand_inspection_limits/test_counts.py), [test_codex_project_mcp.py](../tests/understand_inspection_limits/test_codex_project_mcp.py), [test_launcher_guard.py](../tests/understand_inspection_limits/test_launcher_guard.py), [test_claude_managed_settings.py](../tests/understand_inspection_limits/test_claude_managed_settings.py), [test_claude_windows_managed_settings.py](../tests/understand_inspection_limits/test_claude_windows_managed_settings.py), [test_claude_trust_gaps.py](../tests/understand_inspection_limits/test_claude_trust_gaps.py), [test_home_hooks.py](../tests/understand_inspection_limits/test_home_hooks.py), [test_system_hooks.py](../tests/understand_inspection_limits/test_system_hooks.py), [test_claude_managed_policy_access.py](../tests/understand_inspection_limits/test_claude_managed_policy_access.py), [test_project_reads.py](../tests/understand_inspection_limits/test_project_reads.py), [test_web_search.py](../tests/understand_inspection_limits/test_web_search.py)

- Private values and paths from my files stay out of the report, and so do names that look like tokens. I check the other names before sharing. <!-- test_claude_rule_scope.py::test_drive_letter_hint_keeps_unchecked_matches_private, test_source_inventory.py::test_selected_snapshots_keep_private_names_and_contents_out_of_source_entries, test_claude_startup_config.py::test_non_boolean_startup_values_give_named_gaps_without_findings, test_claude_startup_config.py::test_invalid_remote_control_settings_are_named_gaps, test_claude_permission_placement.py::test_misplaced_rules_get_a_setup_note_with_a_fixed_example_in_both_reports, test_claude_sandbox_gaps.py::test_malformed_filesystem_and_malformed_write_list_name_the_field_to_fix, test_claude_sandbox_gaps.py::test_non_list_credential_files_name_the_field_to_fix, test_selected_config_failures.py::test_skipped_claude_file_shows_its_reason_and_fix_without_exposing_private_input, test_codex_goal_budget.py::test_both_reports_withhold_invalid_goal_budget_values, test_codex_requirements.py::test_legacy_scan_withholds_unsupported_fields_and_keeps_supported_siblings, test_ruled_out.py::test_a_profile_file_beside_the_config_is_named_and_blocks_its_statements, test_untrusted_project_skills.py::test_an_untrusted_project_gives_one_item_saying_its_skills_still_load_and_read_only_limits_them, test_account_links.py::test_only_an_empty_account_map_clears_the_account_gap, test_apps_server_launch.py::test_reserved_http_header_helper_is_named_for_review_without_disclosing_it, test_mcp_filter_gaps.py::test_private_server_uses_table_number_and_filter_gap_clears_on_rescan, test_codex_usage.py::test_usage_review_and_request_limits_are_private_in_each_format_even_for_wrong_types, test_codex_forwarding.py::test_forwarding_is_a_private_gap_in_each_view_with_or_without_a_delivery_conflict, test_counts.py::test_counting_an_unknown_setting_withholds_its_name_and_value -->
- When a server or provider name is withheld, its position in the file shows me which one it is. <!-- test_mcp_filter_gaps.py::test_private_server_uses_table_number_and_filter_gap_clears_on_rescan, test_codex_usage.py::test_selected_snapshots_keep_private_positions_and_do_not_share_selection, test_codex_forwarding.py::test_private_provider_uses_a_position_and_gateway_delivery_alone_keeps_only_the_endpoint -->
- Except for launcher startup checks, a file or value stay-safe can't read is listed under Not checked, and the scan exits 2. <!-- test_codex_project_mcp.py::test_unread_project_config_has_a_relative_gap_and_missing_files_are_silent, test_launcher_guard.py::test_setup_reports_unchecked_candidates_and_keeps_verified_markers, test_claude_managed_settings.py::test_unusable_system_file_and_invalid_value_are_inspection_gaps, test_claude_managed_settings.py::test_unusable_ranked_documents_give_gaps_and_qualify_source_selection, test_claude_windows_managed_settings.py::test_missing_and_unreadable_registry_values_have_different_status, test_claude_windows_managed_settings.py::test_unreadable_program_files_policy_leaves_hkcu_unselected, test_claude_startup_config.py::test_non_boolean_startup_values_give_named_gaps_without_findings, test_claude_startup_config.py::test_invalid_remote_control_settings_are_named_gaps, test_claude_sandbox_gaps.py::test_malformed_filesystem_and_malformed_write_list_name_the_field_to_fix, test_claude_sandbox_gaps.py::test_non_list_credential_files_name_the_field_to_fix, test_claude_trust_gaps.py::test_invalid_trust_values_leave_the_report_incomplete_without_counting_as_marks, test_selected_config_failures.py::test_skipped_claude_file_shows_its_reason_and_fix_without_exposing_private_input, test_home_hooks.py::test_an_invalid_oversized_or_linked_file_gives_a_gap_and_no_hook, test_home_hooks.py::test_selected_and_discovered_descriptions_require_text_or_null, test_system_hooks.py::test_an_invalid_oversized_or_linked_system_file_gives_a_specific_gap, test_system_hooks.py::test_a_system_hooks_file_denied_at_open_gets_a_file_specific_read_gap, test_codex_requirements.py::test_unusable_file_or_invalid_shape_gives_a_file_gap_and_withholds_all_choices, test_codex_requirements.py::test_invalid_features_or_plugins_gives_a_file_gap_and_withholds_choices, test_codex_requirements.py::test_invalid_mcp_allowlist_gives_a_file_gap_and_withholds_choices, test_codex_requirements.py::test_unsafe_legacy_inputs_leave_a_gap_without_values, test_codex_requirements.py::test_legacy_fifo_reports_a_gap_without_waiting_for_a_writer, test_codex_requirements.py::test_fifo_returns_a_file_gap_without_waiting_for_a_writer -->
- Outside launcher startup checks, I see when stay-safe skipped a file because it was a symbolic link. <!-- test_launcher_guard.py::test_setup_reports_unchecked_candidates_and_keeps_verified_markers, test_claude_managed_settings.py::test_system_settings_links_do_not_supply_policy, test_claude_managed_policy_access.py::test_file_links_keep_the_gap_and_warn_only_when_the_text_does_not_stay_inside, test_claude_windows_managed_settings.py::test_unreadable_program_files_policy_leaves_hkcu_unselected, test_home_hooks.py::test_an_invalid_oversized_or_linked_file_gives_a_gap_and_no_hook, test_system_hooks.py::test_an_invalid_oversized_or_linked_system_file_gives_a_specific_gap, test_codex_requirements.py::test_unusable_file_or_invalid_shape_gives_a_file_gap_and_withholds_all_choices, test_codex_requirements.py::test_unsafe_legacy_inputs_leave_a_gap_without_values, test_counts.py::test_home_hooks_counts_include_empty_objects_and_exclude_failed_reads -->
- Files I select with `--config` are read as separate snapshots, and each result names its own file. <!-- test_project_reads.py::test_repeated_selected_snapshots_keep_their_own_count, test_selected_config_failures.py::test_skipped_claude_file_and_readable_finding_keep_their_labels_in_either_order, test_ruled_out.py::test_an_omitted_reviewer_drops_both_asking_lines_in_its_own_snapshot, test_ruled_out.py::test_two_selected_files_are_called_separate_snapshots_when_one_cannot_be_read, test_web_search.py::test_cached_search_and_full_access_in_separate_files_stay_independent, test_mcp_filter_gaps.py::test_grouped_filter_gaps_keep_servers_under_their_own_file, test_codex_usage.py::test_selected_snapshots_keep_private_positions_and_do_not_share_selection, test_codex_forwarding.py::test_selected_project_and_profile_keep_dotted_and_subtable_routes_separate, test_counts.py::test_each_selected_file_gets_its_own_counts, test_counts.py::test_a_finding_counts_its_setting_as_interpreted_in_its_own_file_and_keeps_the_gap -->

### Claude Code path spelling and Desktop scope
Tests: [test_claude_rule_scope.py](../tests/understand_inspection_limits/test_claude_rule_scope.py)

- I see one review step for Claude Code rules stay-safe couldn't check, with each reason and file. <!-- test_claude_rule_scope.py::test_unchecked_rules_share_manual_review_with_each_reason_and_file -->
- For a rule with a Windows drive path, I see how to write the drive letter, and that its matching is unchecked. <!-- test_claude_rule_scope.py::test_drive_letter_hint_keeps_unchecked_matches_private -->
- With a deny rule or the sandbox on, I see that stay-safe didn't check whether the Desktop Code tab enforces them. <!-- test_claude_rule_scope.py::test_desktop_enforcement_is_unchecked_once_for_denies_or_sandbox -->

### Codex read denies and Work mode
Tests: [test_work_mode.py](../tests/understand_inspection_limits/test_work_mode.py)

- When the profile I selected denies reads, I see an unverified report that ChatGPT Work mode on macOS ignored read denies. Unused denies add no note. <!-- test_work_mode.py::test_selected_read_denies_get_one_unverified_work_mode_note_in_the_profile_limit, test_work_mode.py::test_unused_overridden_unresolved_and_malformed_denies_get_no_work_mode_note -->

### Editing Codex rules
Tests: [test_rules_restart.py](../tests/understand_inspection_limits/test_rules_restart.py)

- When my rules ask first or forbid a command, I'm reminded to restart Codex after editing the file. Saved approvals alone give no reminder. <!-- test_rules_restart.py::test_literal_prompt_and_forbidden_rules_get_one_restart_note_without_an_approval, test_rules_restart.py::test_comments_allow_rules_and_unsupported_patterns_get_no_restart_note -->

### Codex project settings
Tests: [test_project_reads.py](../tests/understand_inspection_limits/test_project_reads.py), [test_codex_project_mcp.py](../tests/understand_inspection_limits/test_codex_project_mcp.py)

- The report names the Codex project files it read and says it checked them just for MCP declarations. <!-- test_project_reads.py::test_codex_and_combined_openings_count_project_and_user_files, test_project_reads.py::test_project_only_read_distinguishes_missing_user_settings, test_project_reads.py::test_workspace_counts_parsed_files_without_servers_and_excludes_refused_files -->
- When I haven't set an approval policy in my user settings, I see that, even if a project file sets one. <!-- test_project_reads.py::test_project_approval_policy_does_not_supply_a_missing_user_setting -->
- An unread project or user config is listed with its location, and a missing project config adds nothing. <!-- test_project_reads.py::test_workspace_counts_parsed_files_without_servers_and_excludes_refused_files, test_project_reads.py::test_unreadable_user_config_keeps_the_project_count_and_user_gap, test_codex_project_mcp.py::test_unread_project_config_has_a_relative_gap_and_missing_files_are_silent -->

### JSON source inventory
Tests: [test_source_inventory.py](../tests/understand_inspection_limits/test_source_inventory.py)

- The JSON report lists what stay-safe read and skipped, with a reason for each skip, such as my private project settings. <!-- test_source_inventory.py::test_combined_discovery_separates_private_project_settings_from_shared_settings_and_codex, test_source_inventory.py::test_invalid_project_mcp_is_skipped_while_parent_mcp_stays_out_of_inventory, test_source_inventory.py::test_marked_session_lists_the_process_only_when_its_launch_options_were_read, test_source_inventory.py::test_selected_rules_keep_reads_and_unreadable_inputs_under_numbered_labels, test_source_inventory.py::test_legacy_config_has_no_row_until_present_then_shows_skip_or_read_on_rescan, test_source_inventory.py::test_bad_settings_and_missing_selected_rules_are_distinct_from_a_read_with_field_gaps, test_source_inventory.py::test_discovery_names_the_skipped_profile_and_records_sibling_rules_and_override_selection, test_source_inventory.py::test_managed_inventory_omits_missing_settings_but_shows_drop_in_read_and_metadata_only_mcp -->
- That list leaves out files in parent folders and missing files I select. The gaps name the ones that can't be read. <!-- test_source_inventory.py::test_selected_snapshots_keep_private_names_and_contents_out_of_source_entries, test_source_inventory.py::test_parent_reads_and_gaps_stay_out_of_inventory_but_keep_their_report_roles, test_source_inventory.py::test_codex_parent_instructions_keep_read_gaps_without_inventory_rows, test_source_inventory.py::test_bad_settings_and_missing_selected_rules_are_distinct_from_a_read_with_field_gaps -->

### Local launcher guard setup
Tests: [test_launcher_guard.py](../tests/understand_inspection_limits/test_launcher_guard.py)

- With `agent-launch-guard` in its default place, Setup names what it found and says launch handling was not checked. <!-- test_launcher_guard.py::test_setup_names_the_markers_found_and_the_launch_check_limit, test_launcher_guard.py::test_platform_selection_checks_the_two_additional_startup_files_on_macos -->
- stay-safe finds the guard without opening its executable, starting a program or using the network. <!-- test_launcher_guard.py::test_reporting_a_guard_file_does_not_open_it_or_start_anything -->
- An edited startup block, or one in an unsupported startup file, isn't reported as the guard. <!-- test_launcher_guard.py::test_setup_omits_lookalikes_and_markers_outside_the_default_layout -->
- A linked startup file alone adds nothing under Not checked, so an otherwise complete scan exits 0. <!-- test_launcher_guard.py::test_linked_startup_needs_a_guard_marker_for_a_gap -->
- When stay-safe finds a guard marker or can't check the default guard file, I see unchecked startup files under Not checked and the scan exits 2. <!-- test_launcher_guard.py::test_linked_startup_needs_a_guard_marker_for_a_gap, test_launcher_guard.py::test_setup_reports_unchecked_candidates_and_keeps_verified_markers -->
- Cloud scans and scans of files I select leave out my local guard. <!-- test_launcher_guard.py::test_hosted_scan_omits_local_guard_markers, test_launcher_guard.py::test_selected_configuration_snapshots_omit_local_guard_markers -->

### Unread Claude Code local settings
Tests: [test_unread_claude_settings.py](../tests/understand_inspection_limits/test_unread_claude_settings.py)

- When my starting folder has private local settings, I see up front that their saved approvals weren't checked, with a command to check them. <!-- test_unread_claude_settings.py::test_unchecked_approvals_and_command_precede_the_count, test_unread_claude_settings.py::test_powershell_launches_the_quoted_interpreter_and_source_directory, test_unread_claude_settings.py::test_the_unread_copy_report_is_the_same_whether_eligible_ignored_or_tracked -->
- Running that command from my project shows my saved approval. On macOS and Linux, the command leaves out the path to my home folder. <!-- test_unread_claude_settings.py::test_copying_the_command_checks_private_approvals_in_discovery, test_unread_claude_settings.py::test_a_linked_home_folder_stays_out_of_the_command -->
- The notice is the same whether Git tracks or ignores the file, and it links to Git checks I can run. <!-- test_unread_claude_settings.py::test_the_unread_copy_report_is_the_same_whether_eligible_ignored_or_tracked -->

### What Claude Code findings depend on
Tests: [test_auto_script_gap.py](../tests/understand_inspection_limits/test_auto_script_gap.py), [test_claude_shared_conditions.py](../tests/understand_inspection_limits/test_claude_shared_conditions.py)

- In auto mode, including the built-in default, I see that stay-safe doesn't check what a script goes on to run. <!-- test_auto_script_gap.py::test_auto_script_limit_appears_under_not_checked -->
- When several findings depend on one condition, the Markdown report states it once. <!-- test_claude_shared_conditions.py::test_each_shared_condition_appears_once_when_findings_depend_on_it -->

### Claude Code workspace trust
Tests: [test_workspace_trust.py](../tests/understand_inspection_limits/test_workspace_trust.py), [test_claude_trust_gaps.py](../tests/understand_inspection_limits/test_claude_trust_gaps.py)

- When stay-safe can't tell whether I trusted the folder, the project allow finding says so and explains when Claude Code skips the rule. <!-- test_workspace_trust.py::test_missing_or_invalid_trust_stays_unknown_in_the_project_allow_finding -->
- Changing the folder's trust mark leaves my user findings and project hook findings as they were. <!-- test_workspace_trust.py::test_changing_the_mark_does_not_change_other_findings_or_selected_snapshots -->
- An invalid trust value leaves the check incomplete and isn't counted as trusted. <!-- test_claude_trust_gaps.py::test_invalid_trust_values_leave_the_report_incomplete_without_counting_as_marks -->
- When stay-safe can't work out this project's trust mark, it gives no result for it. A gap explains any setting or file it couldn't read. <!-- test_claude_trust_gaps.py::test_an_unresolved_project_key_keeps_the_git_gap_and_reports_only_the_total, test_claude_trust_gaps.py::test_a_malformed_projects_map_explains_why_the_mark_and_total_are_unavailable, test_claude_trust_gaps.py::test_a_malformed_current_entry_explains_the_missing_mark_and_keeps_the_total, test_claude_trust_gaps.py::test_a_missing_or_unreadable_account_file_gives_no_trust_result -->
- A trusted path stay-safe can't check is counted as unchecked instead of missing. <!-- test_claude_trust_gaps.py::test_invalid_paths_and_failed_metadata_checks_are_not_confirmed_missing -->
- With more trusted paths than stay-safe looks up, I see that limit and still get the warning about my home folder. <!-- test_claude_trust_gaps.py::test_the_lookup_budget_keeps_confirmed_absences_and_broad_marks_after_the_limit -->

### Claude Code settings that may be skipped
Tests: [test_claude_load_restrictions.py](../tests/understand_inspection_limits/test_claude_load_restrictions.py), [test_project_setting_types.py](../tests/understand_inspection_limits/test_project_setting_types.py)

- When a top-level setting in the pinned schema or a checked nested permission or sandbox field has the wrong basic type in my project, I see the file Claude Code may skip and the field to fix. <!-- test_claude_load_restrictions.py::test_project_container_errors_name_the_field_until_repaired, test_project_setting_types.py::test_schema_fields_name_the_correction_only_for_wrong_basic_types, test_project_setting_types.py::test_remote_setting_correction_uses_the_single_boolean_gap -->
- I see the same correction in full reports and before the combined actions. <!-- test_claude_load_restrictions.py::test_project_container_warning_in_full_reports_and_before_combined_actions, test_project_setting_types.py::test_model_correction_in_the_opening_and_exports_until_repaired -->
- With `--include-private`, I see the warning for a project-local file with the wrong type for `hooks`. <!-- test_claude_load_restrictions.py::test_project_local_container_warning_requires_private_inclusion -->
- A malformed rule or unknown hook event does not trigger a warning about the whole file. <!-- test_claude_load_restrictions.py::test_individual_errors_and_nonproject_containers_do_not_warn_about_file_loading -->
- When I repair the project file with the deciding rule, the saved command's answer changes from uncertain to `Blocked.` or `Already approved.` <!-- test_claude_load_restrictions.py::test_project_container_error_leaves_a_deny_uncertain, test_project_setting_types.py::test_dontask_keeps_loaded_rules_and_reopens_answers_that_depend_on_the_project -->
- When several files need attention, I see which correction goes with which file. <!-- test_claude_load_restrictions.py::test_multiple_corrections_identify_their_files_in_the_combined_screen_and_exports, test_claude_load_restrictions.py::test_combined_project_container_corrections_fit_with_three_actions_and_overflow, test_project_setting_types.py::test_combined_corrections_preserve_the_headline_risk_rows_and_overflow -->
- The opening tells me which file and setting to fix before rescanning. <!-- test_claude_load_restrictions.py::test_the_opening_names_the_file_and_setting_until_repaired -->
- I see the project warning once in each export and before the three actions on the combined screen. <!-- test_claude_load_restrictions.py::test_project_warning_once_in_each_export_and_before_three_combined_actions -->
- When project settings may be skipped or cannot be read, I see why to check who wrote them. <!-- test_claude_load_restrictions.py::test_unreadable_malformed_and_private_project_files_prompt_an_author_check -->
- I see `Blocked.` for a saved command only when a file that loads denies it. <!-- test_claude_load_restrictions.py::test_only_a_loaded_deny_establishes_that_the_command_is_blocked -->
- A GitHub deny in a file that may be skipped leaves the answer open. <!-- test_claude_load_restrictions.py::test_a_skippable_github_deny_leaves_the_answer_open -->
- I see separate answers for selected files under their numbered labels. <!-- test_claude_load_restrictions.py::test_selected_snapshots_keep_separate_answers_and_private_labels, test_project_setting_types.py::test_user_managed_and_selected_files_keep_their_own_answers -->

### Claude Code settings with an invalid cleanup period
Tests: [test_claude_cleanup_period.py](../tests/understand_inspection_limits/test_claude_cleanup_period.py)

- When `cleanupPeriodDays` isn't a number, I see that Claude Code can skip that file, including its hooks and permission rules. <!-- test_claude_cleanup_period.py::test_cleanup_period_qualifies_the_hook_in_its_own_file -->
- Hook findings from that file stay, with a note that Claude Code may not load it. <!-- test_claude_cleanup_period.py::test_cleanup_period_qualifies_the_hook_in_its_own_file, test_claude_cleanup_period.py::test_cleanup_period_qualifies_the_http_hook_in_its_own_file -->
- Findings from another file, from the default sandbox state or beside a malformed permission rule carry no such note. <!-- test_claude_cleanup_period.py::test_cleanup_period_leaves_default_based_findings_unqualified, test_claude_cleanup_period.py::test_cleanup_period_qualifies_the_hook_in_its_own_file, test_claude_cleanup_period.py::test_malformed_permission_entry_leaves_the_hook_unqualified -->

### Claude Code settings with a null sandbox proxy port
Tests: [test_claude_null_proxy_ports.py](../tests/understand_inspection_limits/test_claude_null_proxy_ports.py), [test_claude_settings_load_dependencies.py](../tests/understand_inspection_limits/test_claude_settings_load_dependencies.py)

- When a sandbox proxy port is `null`, I see that Claude Code may not load the file, and which keys to remove. Numeric ports add no warning. <!-- test_claude_null_proxy_ports.py::test_the_strict_examples_bypass_restriction_is_qualified_until_i_remove_the_keys_listed, test_claude_null_proxy_ports.py::test_either_null_port_triggers_the_warning_and_numeric_ports_keep_the_report, test_claude_null_proxy_ports.py::test_discovery_warns_about_user_settings_and_keeps_project_settings, test_claude_settings_load_dependencies.py::test_combined_report_qualifies_findings_by_their_settings_dependencies_until_repaired, test_claude_null_proxy_ports.py::test_the_proxy_port_gap_links_the_single_file_load_warning -->
- A bypass restriction, sandbox or MCP approval in that file is shown as configured, with a note that it may not load. <!-- test_claude_null_proxy_ports.py::test_the_strict_examples_bypass_restriction_is_qualified_until_i_remove_the_keys_listed, test_claude_settings_load_dependencies.py::test_combined_report_qualifies_findings_by_their_settings_dependencies_until_repaired, test_claude_settings_load_dependencies.py::test_project_mcp_approval_is_qualified_when_the_approving_file_may_not_load -->
- Findings that depend on that file carry the note until I remove the keys. <!-- test_claude_null_proxy_ports.py::test_the_strict_examples_bypass_restriction_is_qualified_until_i_remove_the_keys_listed, test_claude_null_proxy_ports.py::test_the_file_load_warning_keeps_and_qualifies_the_inert_hook_finding, test_claude_settings_load_dependencies.py::test_combined_report_qualifies_findings_by_their_settings_dependencies_until_repaired -->
- Findings and settings that rest on another file or on Claude Code's defaults carry no such note. <!-- test_claude_null_proxy_ports.py::test_discovery_warns_about_user_settings_and_keeps_project_settings, test_claude_null_proxy_ports.py::test_the_file_load_warning_keeps_and_qualifies_the_inert_hook_finding, test_claude_settings_load_dependencies.py::test_combined_report_qualifies_findings_by_their_settings_dependencies_until_repaired, test_claude_settings_load_dependencies.py::test_default_only_sandbox_warning_stays_unqualified -->
- When the setting that turns hooks off may not load, the hook finding stays. When that file has no load warning, the finding clears. <!-- test_claude_settings_load_dependencies.py::test_hook_finding_stays_visible_when_the_disabling_switch_may_not_load -->

### What a report says it covers
Tests: [test_signed_in_access.py](../tests/understand_inspection_limits/test_signed_in_access.py), [test_scope.py](../tests/understand_inspection_limits/test_scope.py), [test_spend_limits.py](../tests/understand_inspection_limits/test_spend_limits.py)

- I see unchecked accounts and browser use beside the Claude Code sharing fix, including how to skip configured Chrome startup for one session. <!-- test_signed_in_access.py::test_one_account_note_and_chrome_fix_travel_with_the_warning, test_signed_in_access.py::test_session_and_account_access_remain_unchecked_even_with_bad_or_unread_files -->
- When the checked settings leave terminal connector fetches open, I see how to stop them. <!-- test_signed_in_access.py::test_terminal_remedy_respects_read_layers_and_independent_snapshots, test_signed_in_access.py::test_unread_local_override_keeps_terminal_remedy_and_gap, test_signed_in_access.py::test_scope_keeps_only_remote_control_with_terminal_connectors_off -->
- Without a sharing warning, Claude Code reports keep the connector limit in scope. <!-- test_scope.py::test_account_connector_limit_appears_once_in_claude_reports_only -->
- The Claude Code report says whether it checked my user and project settings together or read the files I selected separately. The JSON report describes both. <!-- test_scope.py::test_permission_scope_distinguishes_discovery_from_explicit_files -->
- A discovery scan names the instruction files it read, and a selected-file scan leaves that out. <!-- test_scope.py::test_instruction_file_scope_appears_in_claude_discovery_only -->
- Each instruction file stay-safe can't read is listed for me to read myself. <!-- test_scope.py::test_unread_instruction_files_share_one_list_with_the_read_files -->
- The report links to its full scope. When its revision is unknown, the Claude Code report names the guide to open. <!-- test_scope.py::test_the_full_scope_holds_every_scope_line, test_scope.py::test_claude_selected_fixture_scope_is_short_and_links_to_the_full_scope, test_scope.py::test_claude_scope_points_to_the_guide_when_the_revision_is_unknown, test_scope.py::test_the_full_scope_holds_every_claude_code_scope_line -->
- The Claude Code JSON report and full scope guide say that its settings can't limit spending and that stay-safe can't see whether I have a limit. <!-- test_spend_limits.py::test_every_claude_code_report_says_its_settings_cannot_limit_spending, test_spend_limits.py::test_the_report_does_not_say_whether_a_limit_is_set -->
- An empty rules file I select is named as having no saved approvals. <!-- test_scope.py::test_selected_rules_file_is_named_when_it_has_no_saved_approvals -->

### Claude Code native launcher version
Tests: [test_claude_launcher.py](../tests/understand_inspection_limits/test_claude_launcher.py), [test_claude_rule_scope.py](../tests/understand_inspection_limits/test_claude_rule_scope.py)

- When I switch my native launcher to the first fixed release, the release warning clears, even with the old one still on disk. <!-- test_claude_launcher.py::test_switching_the_launcher_to_the_first_fixed_release_clears_the_warning -->
- When stay-safe can't tell the launcher's version, it names the advisory it skipped. That note alone leaves the exit status at 0. <!-- test_claude_launcher.py::test_discovery_reports_one_coverage_note_when_the_native_launcher_version_is_unknown -->
- With an unknown version, I'm asked once to check it, and I see which mode or sandbox answers depend on it. <!-- test_claude_launcher.py::test_one_version_request_names_the_unresolved_mode_and_sandbox_checks, test_claude_rule_scope.py::test_unchecked_rules_share_manual_review_with_each_reason_and_file -->
- With a known version, I see whether sandboxed Bash commands are approved automatically by default. <!-- test_claude_launcher.py::test_known_native_release_resolves_only_the_unset_sandbox_approval_gap, test_claude_launcher.py::test_known_release_keeps_sandbox_approval_and_peer_advice_free_of_version_requests -->
- Files I select are checked without looking at my launcher. <!-- test_claude_launcher.py::test_selected_settings_snapshot_omits_the_launcher_check, test_claude_launcher.py::test_known_native_release_resolves_only_the_unset_sandbox_approval_gap -->
- With unreadable project settings, I see my release's default mode as a possibility and that my starting mode is unknown. <!-- test_claude_launcher.py::test_unread_project_keeps_the_release_default_conditional_and_the_starting_mode_unresolved -->

### Startup notices in Claude Code and Codex
Tests: [test_claude_plugin_startup.py](../tests/understand_inspection_limits/test_claude_plugin_startup.py), [test_codex_plugin_startup.py](../tests/understand_inspection_limits/test_codex_plugin_startup.py)

- When script locations would make the startup message too long, I still see the warning and where to find the rest. <!-- test_claude_plugin_startup.py::test_startup_keeps_the_warning_when_script_rows_fit_but_their_characters_do_not -->
- At Claude Code startup, a known worm warning comes first and tells me to check the full report before starting Claude here. <!-- test_claude_plugin_startup.py::test_startup_lists_the_worm_first_even_with_other_approvals -->
- I see the gateway warning alongside actions at startup. <!-- test_claude_plugin_startup.py::test_startup_keeps_gateway_warning_with_actions, test_codex_plugin_startup.py::test_startup_keeps_gateway_warning_with_actions -->
- Both plugin startup notices show the short findings and point to the terminal for the full report. <!-- test_claude_plugin_startup.py::test_startup_shows_the_short_screen_and_routes_edits_to_the_terminal, test_codex_plugin_startup.py::test_startup_shows_the_short_screen_and_routes_edits_to_the_terminal -->
- The startup notice points to a finding the CLI also reports and keeps its details private. <!-- test_claude_plugin_startup.py::test_startup_summarizes_the_same_saved_approval_as_the_cli, test_codex_plugin_startup.py::test_startup_summarizes_the_same_first_finding_as_the_cli -->
- When the local scan returns a finding but couldn't read everything, the notice still shows that finding, followed by `Local scan incomplete.` <!-- test_claude_plugin_startup.py::test_startup_keeps_the_saved_approval_when_the_local_scan_is_incomplete, test_codex_plugin_startup.py::test_startup_keeps_the_first_finding_when_the_local_scan_is_incomplete -->
- When an MCP server version I pinned matches a public warning, the notice shows that warning first, with the data's date. <!-- test_claude_plugin_startup.py::test_startup_shows_the_affected_public_warning_before_an_inspection_gap, test_claude_plugin_startup.py::test_startup_ends_the_public_warning_title_before_the_next_sentence, test_codex_plugin_startup.py::test_startup_puts_the_affected_warning_before_ordinary_findings_and_shows_the_data_date -->
- A pinned version outside the affected releases gets no public warning, and neither does an unpinned Codex server. <!-- test_claude_plugin_startup.py::test_startup_leaves_an_unaffected_pin_without_a_public_warning, test_codex_plugin_startup.py::test_startup_does_not_alert_for_a_fixed_or_unpinned_server -->
- When the public data is missing or unusable, I see "Public data check incomplete". <!-- test_claude_plugin_startup.py::test_startup_says_when_public_data_is_missing_or_unusable, test_codex_plugin_startup.py::test_startup_keeps_local_and_public_gaps_visible_and_omits_rejected_warnings -->
- When the scanner is missing, fails, times out or gives unusable output, startup continues and the notice says what went wrong or how to fix it. <!-- test_claude_plugin_startup.py::test_startup_shows_recovery_when_scanner_output_is_unusable, test_codex_plugin_startup.py::test_startup_shows_recovery_when_scanner_output_is_unusable, test_claude_plugin_startup.py::test_startup_shows_the_update_command_when_the_scanner_rejects_the_option, test_codex_plugin_startup.py::test_startup_shows_the_update_command_when_the_scanner_rejects_the_option, test_claude_plugin_startup.py::test_startup_continues_when_the_scanner_is_unavailable_or_times_out, test_codex_plugin_startup.py::test_startup_continues_when_the_scanner_is_missing_times_out_or_fails -->

### Claude Code managed policy
Tests: [test_claude_managed_settings.py](../tests/understand_inspection_limits/test_claude_managed_settings.py), [test_claude_windows_managed_settings.py](../tests/understand_inspection_limits/test_claude_windows_managed_settings.py), [test_claude_managed_policy_access.py](../tests/understand_inspection_limits/test_claude_managed_policy_access.py), [test_managed_bypass_step.py](../tests/understand_inspection_limits/test_managed_bypass_step.py)

- The JSON report and full scope guide explain that these files alone can't show which policy Claude Code applies. <!-- test_claude_managed_settings.py::test_missing_system_file_has_only_scope_limits, test_claude_windows_managed_settings.py::test_missing_and_unreadable_registry_values_have_different_status -->
- A missing policy file or Windows registry value adds no gap. <!-- test_claude_managed_settings.py::test_missing_system_file_has_only_scope_limits, test_claude_managed_settings.py::test_missing_ranked_sources_have_no_gap_and_scope_names_policy_limits, test_claude_windows_managed_settings.py::test_missing_and_unreadable_registry_values_have_different_status -->
- When an unread source could change the choice of policy, I see that stay-safe can't tell which source Claude Code uses. <!-- test_claude_managed_settings.py::test_unusable_ranked_documents_give_gaps_and_qualify_source_selection, test_claude_windows_managed_settings.py::test_missing_and_unreadable_registry_values_have_different_status, test_claude_windows_managed_settings.py::test_unreadable_program_files_policy_leaves_hkcu_unselected -->
- A policy file that links outside the system folder, or somewhere unclear, also gets an access warning. <!-- test_claude_managed_policy_access.py::test_file_links_keep_the_gap_and_warn_only_when_the_text_does_not_stay_inside -->
- When stay-safe can't tell who owns the policy files on Linux, I see that gap and still get the warning about a folder others can change. <!-- test_claude_managed_policy_access.py::test_linux_overflow_ids_leave_one_ownership_gap_and_keep_the_other_write_warning -->
- When the chosen policy uses a helper, I see that its output can change the policy and that stay-safe doesn't run it. <!-- test_claude_managed_settings.py::test_missing_ranked_sources_have_no_gap_and_scope_names_policy_limits -->
- When managed policy could affect background bypass, I'm told to check the bypass settings with my administrator. <!-- test_managed_bypass_step.py::test_read_and_unavailable_policy_leave_one_administrator_step_and_the_exported_gap -->

### Claude Code startup connection limits
Tests: [test_claude_startup_config.py](../tests/understand_inspection_limits/test_claude_startup_config.py)

- When my user settings turn on Remote Control at startup, I see that choice instead of the older copy. <!-- test_claude_startup_config.py::test_user_remote_control_true_is_listed_and_hides_the_superseded_copy -->
- When my files leave Remote Control open, I see its auto-connect default listed among what the report can't see. <!-- test_claude_startup_config.py::test_unknown_remote_control_default_shares_the_connector_limit -->
- Unread local settings can turn off the reported Remote Control fallback, and the finding says so. <!-- test_claude_startup_config.py::test_unread_local_true_and_false_leave_the_remote_control_fallback_conditional, test_claude_startup_config.py::test_unread_local_settings_qualify_the_fallback_when_global_config_is_the_only_source -->

### Claude Code permission rules under another key
Tests: [test_claude_permission_placement.py](../tests/understand_inspection_limits/test_claude_permission_placement.py)

- Permission rules under the wrong key, such as `permissions.read`, have no effect. I see where to put them, and moving a rule clears the note. <!-- test_claude_permission_placement.py::test_misplaced_rules_get_a_setup_note_with_a_fixed_example_in_both_reports, test_claude_permission_placement.py::test_moving_the_deny_rule_to_permissions_deny_clears_the_note -->
- Misplaced rules alone leave the exit status at 0, while another unchecked permission key is still listed under Not checked. <!-- test_claude_permission_placement.py::test_misplaced_rules_get_a_setup_note_with_a_fixed_example_in_both_reports, test_claude_permission_placement.py::test_other_unknown_permissions_keep_the_gap_with_or_without_a_placement_note, test_claude_permission_placement.py::test_documented_permission_keys_with_rule_objects_keep_the_gap -->

### Claude Code sandbox inspection limits
Tests: [test_claude_sandbox_gaps.py](../tests/understand_inspection_limits/test_claude_sandbox_gaps.py)

- With commands excluded from the sandbox, I see a warning and that stay-safe didn't check which commands match. Emptying the list clears both. <!-- test_claude_sandbox_gaps.py::test_configured_exclusions_warn_and_leave_command_matching_unchecked -->
- Settings it doesn't cover, such as `sandbox.credentials.envVars`, stay under Not checked. A valid `sandbox.filesystem.denyRead` list adds no gap. <!-- test_claude_sandbox_gaps.py::test_configured_exclusions_warn_and_leave_command_matching_unchecked, test_claude_sandbox_gaps.py::test_credential_env_vars_still_leave_an_inspection_gap, test_claude_sandbox_gaps.py::test_selected_deny_read_is_covered_and_other_filesystem_fields_still_leave_a_gap -->
- Some sandbox settings of the wrong type, such as a `sandbox.filesystem.allowWrite` that isn't a list, are named with what they need. <!-- test_claude_sandbox_gaps.py::test_malformed_filesystem_and_malformed_write_list_name_the_field_to_fix, test_claude_sandbox_gaps.py::test_non_list_credential_files_name_the_field_to_fix, test_claude_sandbox_gaps.py::test_selected_deny_read_is_covered_and_other_filesystem_fields_still_leave_a_gap -->

### Exit status and the closing line
Tests: [test_status.py](../tests/understand_inspection_limits/test_status.py)

- By default, findings alone exit 0. A config problem or a setting or file left unchecked exits 2 with a last line that counts it. <!-- test_status.py::test_fail_on_findings_counts_codex_when_claude_code_is_clean, test_status.py::test_complete_reports_get_no_closing_line, test_status.py::test_reports_with_gaps_exit_2_and_say_how_many_things_were_not_checked, test_status.py::test_one_closing_line_counts_the_unchecked_things_of_every_report_in_the_run, test_status.py::test_claude_code_closing_line_names_the_claude_code_not_checked_heading -->
- With `--fail-on-findings`, a finding in either agent's report exits 3, even with something unchecked. Without findings, the usual status applies. <!-- test_status.py::test_fail_on_findings_counts_codex_when_claude_code_is_clean, test_status.py::test_fail_on_findings_clears_after_removing_the_command, test_status.py::test_fail_on_findings_keeps_the_gap_counts_and_report -->
- A bypass start-up flag alone isn't counted as a finding. Bypass mode reported by Claude Code is. <!-- test_status.py::test_fail_on_findings_ignores_startup_flags_but_counts_live_bypass -->
- An invalid argument prints no report and exits 1. <!-- test_status.py::test_invalid_arguments_print_no_report_and_exit_1 -->
- `--help` lists the report formats I can choose. <!-- test_status.py::test_help_omits_the_retired_sarif_location_option -->

### A Claude Code settings file without a permission mode
Tests: [test_selected_config_failures.py](../tests/understand_inspection_limits/test_selected_config_failures.py)

- When stay-safe finds no Claude Code settings, the report opens by saying Claude Code was not assessed, and I see what to do. <!-- test_selected_config_failures.py::test_missing_claude_settings_lead_with_not_assessed_and_keep_the_gap -->
- A selected settings file that leaves out the permission mode adds no gap by itself. Another file or setting that can't be checked does. <!-- test_selected_config_failures.py::test_claude_mode_omission_only_exits_two_when_a_check_fails -->

### Selected files stay-safe can't read
Tests: [test_selected_config_failures.py](../tests/understand_inspection_limits/test_selected_config_failures.py)

- When stay-safe isn't allowed to open my Codex config, it says it can't tell whether Codex passes variables to commands, and points to `--check-env`. <!-- test_selected_config_failures.py::test_denied_config_read_leaves_inheritance_unknown_for_that_file -->
- I still get the findings from readable files beside an unreadable one. <!-- test_selected_config_failures.py::test_each_failure_has_a_distinct_private_safe_reason_and_action_in_both_formats, test_selected_config_failures.py::test_skipped_claude_file_and_readable_finding_keep_their_labels_in_either_order -->
- For a skipped file, I see the reason and what to fix. <!-- test_selected_config_failures.py::test_selected_hooks_with_non_json_numbers_are_excluded_from_counts_and_findings, test_selected_config_failures.py::test_skipped_claude_file_shows_its_reason_and_fix_without_exposing_private_input -->
- A selected hooks file with invalid JSON gets no counts, and its programs aren't shown. A valid one shows its program. <!-- test_selected_config_failures.py::test_selected_hooks_with_non_json_numbers_are_excluded_from_counts_and_findings, test_selected_config_failures.py::test_selected_hook_with_numeric_timeout_still_shows_the_program -->

### Codex Goal token budget
Tests: [test_codex_goal_budget.py](../tests/understand_inspection_limits/test_codex_goal_budget.py)

- The report shows my Goal token budget as configured, unset, invalid or unavailable, and says account spend limits aren't checked. <!-- test_codex_goal_budget.py::test_both_reports_show_the_configured_goal_token_budget_without_adding_a_finding, test_codex_goal_budget.py::test_both_reports_say_unset_for_readable_settings_without_a_goal_token_budget, test_codex_goal_budget.py::test_both_reports_withhold_invalid_goal_budget_values, test_codex_goal_budget.py::test_both_reports_distinguish_unavailable_files_from_readable_snapshots, test_codex_goal_budget.py::test_discovery_only_reports_unset_after_reading_codex_settings -->
- Making the edit shown for an invalid budget clears the gap. <!-- test_codex_goal_budget.py::test_the_goal_budget_edit_in_the_report_clears_the_gap -->

### Limits on checking hooks in the Codex home
Tests: [test_home_hooks.py](../tests/understand_inspection_limits/test_home_hooks.py)

- A command hook in `hooks.json` is treated as able to run, and I see that its trust and on or off state weren't checked. <!-- test_home_hooks.py::test_a_command_leaves_hook_execution_policy_unchecked -->
- When that file is invalid, too large or a link, I see no hook from it. <!-- test_home_hooks.py::test_an_invalid_oversized_or_linked_file_gives_a_gap_and_no_hook -->

### The description in a Codex hooks file
Tests: [test_home_hooks.py](../tests/understand_inspection_limits/test_home_hooks.py)

- A description that is neither text nor null is listed under Not checked, and the file's command hooks are still reported. <!-- test_home_hooks.py::test_selected_and_discovered_descriptions_require_text_or_null, test_home_hooks.py::test_a_bad_description_keeps_the_command_hook_finding_in_both_scan_modes -->
- A description containing quoted text such as `"NaN"` adds no gap. <!-- test_home_hooks.py::test_quoted_number_names_and_a_numeric_timeout_remain_valid -->

### Limits on checking Codex system hooks
Tests: [test_system_hooks.py](../tests/understand_inspection_limits/test_system_hooks.py)

- A system command hook gets a program finding, with no per-hook trust gap. My own hook beside it still gets one. <!-- test_system_hooks.py::test_a_system_command_gets_a_program_finding_without_a_per_hook_trust_gap, test_system_hooks.py::test_a_home_command_beside_a_system_hook_keeps_its_trust_gap -->
- When stay-safe can't check the system folder, I see that beside the gap for its hooks file. <!-- test_system_hooks.py::test_a_system_folder_that_cannot_be_searched_gets_the_hooks_read_gap, test_system_hooks.py::test_other_system_configuration_still_gives_the_folder_gap_beside_invalid_hooks -->

### Limits on checking Codex system requirements
Tests: [test_codex_requirements.py](../tests/understand_inspection_limits/test_codex_requirements.py), [test_codex_gap_guidance.py](../tests/understand_inspection_limits/test_codex_gap_guidance.py), [test_network_requirements.py](../tests/understand_inspection_limits/test_network_requirements.py)

- I see that cloud requirements and other higher policies weren't checked and can change the limits shown. <!-- test_codex_requirements.py::test_higher_requirements_are_unchecked_without_an_inspection_error -->
- For a file I select, I see that managed policies are outside the scan. <!-- test_codex_requirements.py::test_snapshot_leaves_legacy_requirements_unopened, test_codex_requirements.py::test_selected_snapshot_still_says_managed_policies_are_unchecked -->
- When the requirements file, or its sandbox, approval, plugin or MCP entries, can't be read as documented, the report leaves out its limits. <!-- test_codex_requirements.py::test_unusable_file_or_invalid_shape_gives_a_file_gap_and_withholds_all_choices, test_codex_requirements.py::test_invalid_features_or_plugins_gives_a_file_gap_and_withholds_choices, test_codex_requirements.py::test_invalid_mcp_allowlist_gives_a_file_gap_and_withholds_choices -->
- When stay-safe can't check the file's ownership or permissions, it makes no Ruled out statements. <!-- test_codex_requirements.py::test_unchecked_requirements_access_blocks_ruled_out_statements -->
- When the MCP allowlist uses a regex for my server, I see that it went unchecked and what to ask my administrator. <!-- test_codex_requirements.py::test_mcp_regex_leaves_configured_servers_as_they_were_and_names_the_gap, test_codex_gap_guidance.py::test_regex_matcher_gap_names_the_server_and_gives_a_next_step -->
- Other settings in the requirements file or system folder are listed as unchecked, beside the limits stay-safe can read. <!-- test_codex_requirements.py::test_legacy_scan_withholds_unsupported_fields_and_keeps_supported_siblings, test_codex_requirements.py::test_unread_settings_keep_one_file_gap_without_printing_names_or_values, test_codex_requirements.py::test_requirements_stop_triggering_the_system_folder_gap_but_other_config_keeps_it -->
- Host entries can replace the sandbox list, so the report leaves out that file's sandbox limits. <!-- test_codex_requirements.py::test_host_overrides_leave_sandbox_values_out_and_keep_approval -->
- With the older `managed_config.toml` present, a server missing from the allowlist shows as off, and a listed one stays as configured. <!-- test_codex_requirements.py::test_legacy_system_file_skips_mcp_identity_matching_but_checks_names -->
- A network entry stay-safe can't read is a gap beside the limits it can read. Replacing it with a supported switch clears the gap. <!-- test_network_requirements.py::test_unchecked_network_entries_keep_approval_choices_until_rescan_clears_gap, test_network_requirements.py::test_unsupported_network_entry_keeps_supported_switch_and_other_file_gap, test_network_requirements.py::test_unknown_boolean_keeps_network_gap_and_stays_out_of_switches -->

### What the Codex system requirements rule out
Tests: [test_codex_requirement_blocks.py](../tests/understand_inspection_limits/test_codex_requirement_blocks.py)

- When the system lists block my `never` policy or full-access sandbox, that setting moves to Ruled out. An unrelated gap doesn't change this. <!-- test_codex_requirement_blocks.py::test_a_system_approval_list_blocks_never, test_codex_requirement_blocks.py::test_a_system_sandbox_list_blocks_full_access_and_its_approval_notes, test_codex_requirement_blocks.py::test_system_lists_still_block_configured_values_with_other_gaps -->
- Ruled out names the list that blocks it and says that a higher policy could replace that list. <!-- test_codex_requirement_blocks.py::test_a_system_approval_list_blocks_never, test_codex_requirement_blocks.py::test_a_system_sandbox_list_blocks_full_access_and_its_approval_notes, test_codex_requirement_blocks.py::test_ruled_out_intro_explains_config_checks_and_system_requirements -->
- When I set both `never` and full access and the lists block just one, the warnings stay. <!-- test_codex_requirement_blocks.py::test_the_approval_list_keeps_the_commands_warning_when_full_access_stays, test_codex_requirement_blocks.py::test_the_sandbox_list_keeps_the_warnings_when_never_stays -->
- An older `managed_config.toml`, permission profiles, host entries or a list without a valid fallback keeps the full-access warning. <!-- test_codex_requirement_blocks.py::test_restrictive_legacy_values_keep_both_configured_warnings, test_codex_requirement_blocks.py::test_legacy_managed_config_keeps_both_warnings, test_codex_requirement_blocks.py::test_a_sandbox_list_with_profiles_or_host_entries_keeps_the_warning, test_codex_requirement_blocks.py::test_lists_without_a_valid_fallback_keep_the_warning -->

### What a Codex check rules out
Tests: [test_ruled_out.py](../tests/understand_inspection_limits/test_ruled_out.py), [test_system_hooks.py](../tests/understand_inspection_limits/test_system_hooks.py)

- With `on-request`, a restricted sandbox and `approvals_reviewer = "user"`, "Ruled out" says Codex asks before leaving the sandbox, except for saved approvals. <!-- test_ruled_out.py::test_on_request_with_a_restricted_sandbox_rules_out_commands_without_prompts, test_ruled_out.py::test_markdown_plain_and_json_give_the_same_statements_without_withheld_values -->
- Setting `never` or `danger-full-access` gives a finding about commands running without prompts instead. <!-- test_ruled_out.py::test_on_request_with_a_restricted_sandbox_rules_out_commands_without_prompts -->
- With a `read-only` or `workspace-write` sandbox, it says the sandbox limits writes. With `danger-full-access`, I get a finding instead. <!-- test_ruled_out.py::test_a_restricted_sandbox_rules_out_unrestricted_filesystem -->
- With the user reviewer, it says an MCP server set to `prompt` asks before each call. <!-- test_ruled_out.py::test_a_prompting_mcp_server_rules_out_automatic_tools, test_ruled_out.py::test_credential_read_warning_keeps_the_relay_approval_ruled_out -->
- Setting that server or one of its tools to `approve` gives a finding. <!-- test_ruled_out.py::test_a_prompting_mcp_server_rules_out_automatic_tools -->
- With `auto`, the server off or a `never` policy, nothing says its tools ask. <!-- test_ruled_out.py::test_a_prompting_mcp_server_rules_out_automatic_tools -->
- With `workspace-write`, an AI reviewer or no reviewer set removes the lines saying that Codex asks. With `read-only` and no reviewer set, they stay. <!-- test_ruled_out.py::test_an_ai_reviewer_leaves_out_the_lines_that_codex_asks, test_ruled_out.py::test_an_omitted_reviewer_drops_both_asking_lines_in_its_own_snapshot, test_ruled_out.py::test_read_only_with_an_omitted_reviewer_keeps_the_asking_lines -->
- An invalid or unchecked setting in a file removes the statements that rest on that file alone. <!-- test_ruled_out.py::test_any_gap_in_a_file_blocks_every_statement_for_it -->
- A `hooks.json` in my Codex or system folder also removes them, even when it holds just `{}`. <!-- test_ruled_out.py::test_a_hooks_json_found_beside_the_config_blocks_its_statements, test_system_hooks.py::test_empty_system_hooks_add_no_gap_and_suppress_ruled_out_statements -->
- A profile file in my Codex folder is listed as unread and removes them too. <!-- test_ruled_out.py::test_a_profile_file_beside_the_config_is_named_and_blocks_its_statements -->
- An unrelated file, or a gap about stay-safe itself, leaves them in place. <!-- test_ruled_out.py::test_a_profile_file_beside_the_config_is_named_and_blocks_its_statements, test_ruled_out.py::test_gaps_about_stay_safe_itself_leave_the_statements -->
- A report with no findings still says "That doesn't mean your setup is safe." <!-- test_ruled_out.py::test_a_clean_report_keeps_its_caution_and_scope -->

### Codex skills and `environments.toml` left for me to review
Tests: [test_skills_and_environments.py](../tests/understand_inspection_limits/test_skills_and_environments.py)

- Skills in my Codex folder or `~/.agents/skills`, and `environments.toml`, are listed for me to review because stay-safe doesn't inspect them. <!-- test_skills_and_environments.py::test_skills_and_environments_toml_each_give_their_own_gap, test_skills_and_environments.py::test_a_skill_in_the_skills_folder_gives_the_gap_and_exits_2, test_skills_and_environments.py::test_user_skills_name_the_folder_to_review_with_either_codex_home, test_skills_and_environments.py::test_one_review_location_when_codex_home_is_the_agents_folder, test_skills_and_environments.py::test_one_review_location_when_both_skills_paths_reach_the_same_folder -->
- When stay-safe can't open a skills folder or work out my home folder, the report says so. <!-- test_skills_and_environments.py::test_unlistable_user_skills_folder_names_the_folder_it_could_not_check, test_skills_and_environments.py::test_a_found_skill_and_an_unlistable_user_skills_folder_each_give_their_gap, test_skills_and_environments.py::test_unknown_home_folder_names_the_user_skills_folder_it_could_not_check, test_skills_and_environments.py::test_permission_error_on_a_linked_skills_folder_reports_failure -->
- A skill in a hidden folder gives no warning unless a searched folder links to that hidden folder. <!-- test_skills_and_environments.py::test_user_skill_discovery_observes_the_existing_search_boundaries -->
- An `environments.toml` that is a folder is reported as not a regular file. <!-- test_skills_and_environments.py::test_environments_toml_that_is_not_a_file_gives_its_own_gap -->

### Codex projects marked untrusted
Tests: [test_untrusted_project_skills.py](../tests/understand_inspection_limits/test_untrusted_project_skills.py)

- When I mark a project untrusted, I see an unverified report that Codex still loads its skills, and that a read-only sandbox limits them. <!-- test_untrusted_project_skills.py::test_an_untrusted_project_gives_one_item_saying_its_skills_still_load_and_read_only_limits_them -->
- With `sandbox_mode = "read-only"`, the warning stays and says my file already asks for that sandbox. <!-- test_untrusted_project_skills.py::test_read_only_keeps_the_untrusted_skills_warning_without_repeating_the_sandbox_advice -->
- When `default_permissions` conflicts with `sandbox_mode`, the advice is to use `--sandbox read-only`. <!-- test_untrusted_project_skills.py::test_conflicting_sandbox_settings_keep_the_command_line_option_for_that_file, test_untrusted_project_skills.py::test_writable_sandbox_conflicts_change_the_skills_advice_for_that_file -->
- Marking the project trusted removes this item. <!-- test_untrusted_project_skills.py::test_a_trusted_project_gives_no_untrusted_skills_item -->

### Codex cached web search with full access
Tests: [test_web_search.py](../tests/understand_inspection_limits/test_web_search.py)

- With `web_search = "cached"` and full access, I see that Codex can switch to live search. <!-- test_web_search.py::test_full_access_explains_when_cached_search_can_go_live -->
- A restricted sandbox or another search mode gives no such note, and neither does full access in a separate file. <!-- test_web_search.py::test_other_search_and_sandbox_modes_keep_the_configured_preference, test_web_search.py::test_cached_search_and_full_access_in_separate_files_stay_independent -->

### Codex App settings left for me to check
Tests: [test_account_links.py](../tests/understand_inspection_limits/test_account_links.py), [test_apps_server_launch.py](../tests/understand_inspection_limits/test_apps_server_launch.py), [test_status.py](../tests/understand_inspection_limits/test_status.py)

- Per-account App settings are listed as unchecked. <!-- test_account_links.py::test_only_an_empty_account_map_clears_the_account_gap -->
- A `command` or header helper on the reserved `codex_apps` server is listed for me to check. The command gives no program finding. <!-- test_apps_server_launch.py::test_reserved_command_has_a_gap_only_for_launches_outside_a_session, test_apps_server_launch.py::test_reserved_http_header_helper_is_named_for_review_without_disclosing_it -->
- An App or App tool set to AI review is listed under Not checked. For a tool, I see that policy can require human review. <!-- test_status.py::test_app_tool_ai_reviewer_is_named_and_explains_policy_limits, test_status.py::test_app_auto_reviewer_is_named_as_unchecked -->
- Removing an App's own reviewer can still leave the one set in `apps._default`. <!-- test_status.py::test_removing_an_app_reviewer_can_leave_the_default_reviewer_in_place -->

### Guidance for Codex inspection gaps
Tests: [test_mcp_filter_gaps.py](../tests/understand_inspection_limits/test_mcp_filter_gaps.py), [test_codex_gap_guidance.py](../tests/understand_inspection_limits/test_codex_gap_guidance.py)

- An invalid MCP tool list is named by server, because its tool availability is unknown. Fixing the list clears it. <!-- test_mcp_filter_gaps.py::test_each_bad_filter_pair_names_its_server_once_with_one_shared_repair, test_mcp_filter_gaps.py::test_grouped_filter_gaps_keep_servers_under_their_own_file, test_mcp_filter_gaps.py::test_private_server_uses_table_number_and_filter_gap_clears_on_rescan, test_mcp_filter_gaps.py::test_fixing_the_named_server_clears_the_gap_on_rescan -->
- Each gap from the Codex settings reader comes with a specific action. <!-- test_codex_gap_guidance.py::test_codex_reader_gaps_get_guidance -->

### Codex usage requests
Tests: [test_codex_usage.py](../tests/understand_inspection_limits/test_codex_usage.py)

- When my selected custom provider sets `usage_url`, I'm told to check the address. I see that the requests and their credentials weren't confirmed. <!-- test_codex_usage.py::test_usage_review_and_request_limits_are_private_in_each_format_even_for_wrong_types, test_codex_usage.py::test_combined_discovery_counts_home_usage_only_under_codex -->
- Providers I haven't selected, and those with a built-in ID or sign-in name, get no usage gap. <!-- test_codex_usage.py::test_only_local_custom_selection_counts_and_usage_alone_adds_no_model_finding, test_codex_usage.py::test_builtin_auth_names_exclude_only_usage_for_a_custom_id -->
- The model gateway finding is separate, and a usage address alone doesn't trigger it. <!-- test_codex_usage.py::test_builtin_auth_names_exclude_only_usage_for_a_custom_id, test_codex_usage.py::test_only_local_custom_selection_counts_and_usage_alone_adds_no_model_finding -->

### Codex gateway credential forwarding
Tests: [test_codex_forwarding.py](../tests/understand_inspection_limits/test_codex_forwarding.py)

- When a provider asks for my OpenAI credential in a separate header, I see that request under Not checked. <!-- test_codex_forwarding.py::test_forwarding_is_a_private_gap_in_each_view_with_or_without_a_delivery_conflict, test_codex_forwarding.py::test_discovery_puts_one_route_in_the_combined_codex_gaps -->
- When my file conflicts with that forwarding, I see the authorization settings the provider needs. <!-- test_codex_forwarding.py::test_same_file_prerequisites_for_oauth_and_export_even_on_unselected_providers -->
- A gateway that uses its own header without forwarding gets the endpoint finding and no forwarding gap. <!-- test_codex_forwarding.py::test_private_provider_uses_a_position_and_gateway_delivery_alone_keeps_only_the_endpoint -->

### How much of a Codex file the report interpreted
Tests: [test_counts.py](../tests/understand_inspection_limits/test_counts.py)

- For each file, I see how many top-level settings stay-safe interpreted, left unchecked or didn't recognize. <!-- test_counts.py::test_counts_add_up_to_the_top_level_settings_in_the_file, test_counts.py::test_one_more_supported_setting_raises_only_the_interpreted_count, test_counts.py::test_one_unknown_table_raises_only_the_not_recognized_count, test_counts.py::test_each_selected_file_gets_its_own_counts, test_counts.py::test_markdown_plain_and_json_show_the_same_counts -->
- A setting named under Not checked counts as unchecked, unless a finding also names it. The gap stays either way. <!-- test_counts.py::test_each_setting_a_not_checked_item_names_counts_as_not_checked, test_counts.py::test_a_finding_counts_its_setting_as_interpreted_in_its_own_file_and_keeps_the_gap, test_counts.py::test_an_environment_inheritance_finding_counts_its_partially_checked_policy_as_interpreted, test_counts.py::test_windows_counts_as_not_checked_only_when_the_windows_read_limit_item_names_it -->
- A server table Codex can't load can still count as interpreted. <!-- test_counts.py::test_a_table_codex_cannot_load_counts_as_interpreted_when_no_not_checked_item_names_it -->
- An empty config file shows zero counts, and the report doesn't claim to cover the whole file. <!-- test_counts.py::test_an_empty_file_reports_zero_counts_without_claiming_full_coverage -->
- A hooks file with `{}` or just a description is counted as read and adds no gap. <!-- test_counts.py::test_home_hooks_counts_include_empty_objects_and_exclude_failed_reads, test_counts.py::test_selected_hooks_without_programs_show_one_file_read_with_matching_counts -->

## [follow_rule_evidence] I can follow a finding to its rule's evidence and challenges.
Issue: https://github.com/chalkbadger/stay-safe/issues/100
Tests: [tests/follow_rule_evidence/](../tests/follow_rule_evidence/)

### Rule links in each finding
Tests: [test_index.py](../tests/follow_rule_evidence/test_index.py)

- In Markdown, HTML and plain text, Codex findings link their rule at the report's revision, or show it unlinked when the revision is unknown. <!-- test_index.py::test_readable_rule_links_follow_revision_and_unknown_stays_plain -->
- The saved-approval finding and its rule index entry both link incidents I26 and I30. <!-- test_index.py::test_saved_approval_links_to_both_incident_entries_in_the_report_and_index -->

### The rule index in `docs/rules.md`
Tests: [test_index.py](../tests/follow_rule_evidence/test_index.py)

- Each rule's section lists exactly its rule-level incidents in the rule's order. <!-- test_index.py::test_index_lists_each_rules_incidents_in_rule_order_and_links_their_own_entries -->
- After a semicolon, I see each incident the rule cites only in some cases, in order and with its condition. <!-- test_index.py::test_index_lists_each_conditional_incident_after_a_semicolon_with_its_condition -->
- Each incident link in a rule's list leads to that incident's own entry. <!-- test_index.py::test_index_lists_each_rules_incidents_in_rule_order_and_links_their_own_entries -->
- The `auto_mode_pushes` incidents line says a finding that covers only `gh release create` cites no incident. <!-- test_index.py::test_rule_index_says_the_release_only_finding_cites_no_incident -->
- The index's challenge link fills the form's required finding field with the rule ID. <!-- test_index.py::test_index_matches_rules_incidents_and_resolvable_links -->
- The `network_access` and `commands_without_prompts` sections note what their citations support. <!-- test_index.py::test_index_matches_rules_incidents_and_resolvable_links -->
- A contributor adds a conditional citation that `CONDITIONAL_INCIDENTS` doesn't list, and the scan stops with an error naming the rule and incident. <!-- test_index.py::test_a_conditional_citation_outside_the_map_fails_naming_the_rule_and_incident -->
- A contributor appends an incident to a finding that neither its rule nor `CONDITIONAL_INCIDENTS` lists, and the scan stops with an error naming both. <!-- test_index.py::test_a_citation_added_to_a_finding_outside_the_map_fails_naming_the_rule_and_incident -->

### The order of findings in `docs/report.md`
Tests: [test_report_order.py](../tests/follow_rule_evidence/test_report_order.py)

- I see each rule once under its group and heading, in report order. <!-- test_report_order.py::test_order_table_lists_every_rule_in_report_order_and_links_the_index -->
- The table has group, heading and rule columns and points to the rule index for incidents. <!-- test_report_order.py::test_order_table_lists_every_rule_in_report_order_and_links_the_index -->


## [see_where_commands_reach_credentials] I see where commands can reach my credentials, without the report showing them.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_where_commands_reach_credentials/](../tests/see_where_commands_reach_credentials/)

### Shared by these checks
Tests: [test_saved_credentials.py](../tests/see_where_commands_reach_credentials/test_saved_credentials.py), [test_file_allows.py](../tests/see_where_commands_reach_credentials/test_file_allows.py), [test_env_credentials.py](../tests/see_where_commands_reach_credentials/test_env_credentials.py), [test_approvals.py](../tests/see_where_commands_reach_credentials/test_approvals.py), [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py), [test_keep_or_change.py](../tests/see_where_commands_reach_credentials/test_keep_or_change.py), [test_keychain.py](../tests/see_where_commands_reach_credentials/test_keychain.py), [test_codex_project_inheritance.py](../tests/see_where_commands_reach_credentials/test_codex_project_inheritance.py), [test_headers.py](../tests/see_where_commands_reach_credentials/test_headers.py), [test_codex_profile_short_screen.py](../tests/see_where_commands_reach_credentials/test_codex_profile_short_screen.py)

- Credential values, saved commands and private file paths stay out of the report. <!-- test_saved_credentials.py::test_reports_identify_the_matching_line_without_disclosing_its_command_or_value, test_file_allows.py::test_numbered_grants_share_one_fix_and_withhold_paths, test_env_credentials.py::test_credential_names_in_env_warn_in_all_five_formats_without_their_values, test_env_credentials.py::test_anthropic_auth_token_warns_in_all_formats_without_its_value, test_env_credentials.py::test_env_storage_warning_and_advice_in_shareable_reports, test_approvals.py::test_every_format_keeps_a_colon_wildcard_value_out_and_never_asks_an_agent_to_show_the_rule, test_approvals.py::test_each_output_locates_the_rule_and_keeps_its_private_contents_out, test_claude_unsandboxed_reads.py::test_no_output_format_shows_configured_rule_text, test_keep_or_change.py::test_header_helper_requests_host_variables_and_both_keys_are_removed_together, test_keep_or_change.py::test_helper_location_does_not_identify_its_purpose_or_publisher, test_codex_profile_short_screen.py::test_full_formats_stay_free_of_the_short_line_and_private_paths -->
- Files I select with `--config` are checked separately, and each warning names its own file or position. <!-- test_keychain.py::test_discovery_combines_rules_and_managed_policy_but_selected_files_stand_alone, test_codex_project_inheritance.py::test_other_codex_configs_keep_default_inheritance_and_each_file_keeps_its_own_result, test_headers.py::test_mixed_tables_keep_positions_snapshots_and_other_results, test_file_allows.py::test_a_user_read_deny_covers_project_edits_only_in_discovery, test_claude_unsandboxed_reads.py::test_selected_explicit_modes_keep_their_findings, test_claude_unsandboxed_reads.py::test_each_selected_file_supplies_its_own_credential_read_evidence -->

### Keychain reads
Tests: [test_keychain.py](../tests/see_where_commands_reach_credentials/test_keychain.py)

- One note identifies both approvals for the same token read. <!-- test_keychain.py::test_one_token_note_identifies_both_exact_and_overlapping_approvals -->
- I see who can change a managed GitHub token approval. <!-- test_keychain.py::test_managed_token_approval_directs_the_edit_to_the_administrator -->
- I see the GitHub token risk on the matching approval. <!-- test_keychain.py::test_github_token_approval_names_the_risk_at_the_rule_without_its_arguments, test_keychain.py::test_github_token_approval_respects_competing_rules_and_separate_snapshots -->
- When a Bash approval covers a Keychain read, I see a warning on that rule, including broad rules such as `Bash(*)`. <!-- test_keychain.py::test_direct_reads_and_wider_approvals_warn_at_their_positions -->
- An ask or deny rule that covers the read clears it, including one in my project file. One covering part of it leaves the warning. <!-- test_keychain.py::test_ask_and_deny_leave_only_uncovered_reads, test_keychain.py::test_discovery_combines_rules_and_managed_policy_but_selected_files_stand_alone -->
- For a managed approval, I'm told to ask my administrator to change it. <!-- test_keychain.py::test_managed_keychain_changes_go_to_the_administrator -->

### Credential files readable in legacy Codex sandbox modes
Tests: [test_codex_legacy_reads.py](../tests/see_where_commands_reach_credentials/test_codex_legacy_reads.py)

- In `read-only` or `workspace-write` mode, I see that commands can read credential files such as those in `~/.ssh`, with a link to read denies. <!-- test_codex_legacy_reads.py::test_explicit_legacy_modes_warn_at_the_setting_and_link_to_read_denies -->
- With no mode set, there is no such warning. A selected profile gets its own check, and the rest of it stays under Not checked. <!-- test_codex_legacy_reads.py::test_unset_and_selected_profile_modes_leave_the_legacy_warning_out -->
- `danger-full-access` gives the sandbox-off warning instead. <!-- test_codex_legacy_reads.py::test_full_access_still_warns_that_the_sandbox_is_off -->

### Credential files readable in Codex permission profiles
Tests: [test_codex_profile_reads.py](../tests/see_where_commands_reach_credentials/test_codex_profile_reads.py), [test_codex_profile_short_screen.py](../tests/see_where_commands_reach_credentials/test_codex_profile_short_screen.py)

- When my selected profile lets commands read `~/.ssh` or `~/.aws`, I see which. This includes the built-in `:workspace` and `:read-only`. <!-- test_codex_profile_reads.py::test_builtin_profiles_warn_about_both_credential_directories, test_codex_profile_reads.py::test_a_child_deny_preserves_root_reads_from_the_builtin -->
- Denying both folders clears the warning. Denying one leaves the other named, and denying a single file in `~/.ssh` clears neither. <!-- test_codex_profile_reads.py::test_denying_each_directory_takes_it_out_of_the_warning, test_codex_profile_reads.py::test_a_child_deny_preserves_root_reads_from_the_builtin, test_codex_profile_reads.py::test_partial_denies_still_leave_the_directory_readable, test_codex_profile_reads.py::test_following_the_builtin_profile_advice_clears_the_warning -->
- Denying my home folder and then allowing `~/.ssh` brings back the SSH warning. <!-- test_codex_profile_reads.py::test_home_denies_inherit_and_specific_reads_reopen_a_directory -->
- When a deny and an allow name the same folder, the deny counts. <!-- test_codex_profile_reads.py::test_scoped_and_direct_entries_at_the_same_path_honor_deny_before_write_or_read -->
- A profile limited to minimal reads and workspace access gives no warning. <!-- test_codex_profile_reads.py::test_minimal_and_workspace_only_access_gives_no_warning -->
- With a wildcard or absolute-path deny, I get no warning. Both folders are listed under Not checked instead. <!-- test_codex_profile_reads.py::test_unchecked_absolute_and_glob_denies_keep_the_gap_without_the_warning -->
- The first screen names the folders still readable, without counting them again under Also found. Each selected file that still has a readable folder gets its own labeled line, and a wildcard deny names neither folder. <!-- test_codex_profile_short_screen.py::test_each_single_deny_names_the_folder_still_readable, test_codex_profile_short_screen.py::test_partial_child_scoped_and_inherited_denies_follow_the_profile_reader, test_codex_profile_short_screen.py::test_an_unresolved_deny_keeps_the_gap_and_names_no_folder, test_codex_profile_short_screen.py::test_combined_screen_counts_the_exposure_once_beside_three_actions_and_overflow, test_codex_profile_short_screen.py::test_separately_selected_files_keep_their_own_lines -->

### Showing the credential names a command received with `--check-env`
Tests: [test_environment.py](../tests/see_where_commands_reach_credentials/test_environment.py)

- `--check-env` shows which known credential names a command received and their services, without reading values. <!-- test_environment.py::test_only_names_are_compared_and_each_match_names_the_service, test_environment.py::test_usage_guide_lists_the_known_names_and_their_services, test_environment.py::test_gemini_and_aws_key_names_are_listed_with_the_service_their_docs_name, test_environment.py::test_check_env_lists_anthropic_auth_token_without_reading_its_value, test_environment.py::test_check_env_reveals_only_safe_prefixed_credential_names_after_consent -->
- Names stay hidden until I type `Show matching names`. An empty answer, `no` or `yes` isn't enough. <!-- test_environment.py::test_check_env_reveals_only_safe_prefixed_credential_names_after_consent, test_environment.py::test_names_are_withheld_until_the_recipient_notice_and_exact_choice -->
- Each command shows just the names it received. When none match, I see that credentials under other names would go undetected. <!-- test_environment.py::test_two_processes_report_only_the_names_each_received, test_environment.py::test_unlisted_names_give_the_limit_of_a_zero_match -->
- Redirecting the check or adding a report option gives an error and shows no names. <!-- test_environment.py::test_redirected_streams_and_report_options_cannot_reveal_names -->
- A report I print, save or export later holds none of my variables. <!-- test_environment.py::test_revealing_then_saving_and_exporting_keeps_the_inventory_private -->

### Credential names Claude Code commands may inherit at startup
Tests: [test_environment.py](../tests/see_where_commands_reach_credentials/test_environment.py)

- For Claude Code, the full scope says API keys it starts with can reach its commands, and to run `--check-env` in that session. <!-- test_environment.py::test_claude_report_points_to_private_check_without_inspecting_credential_names -->
- The report itself doesn't look for credentials in my environment. <!-- test_environment.py::test_claude_report_points_to_private_check_without_inspecting_credential_names -->

### Codex environment variables passed to commands
Tests: [test_codex_environment_risks.py](../tests/see_where_commands_reach_credentials/test_codex_environment_risks.py), [test_what_to_do.py](../tests/see_where_commands_reach_credentials/test_what_to_do.py)

- I see when configured values can reach commands even with core inheritance. <!-- test_codex_environment_risks.py::test_set_can_pass_values_even_with_core_but_filters_remain_unchecked -->
- The inheritance check explains that a Codex helper can outlast my session and when to restart it. <!-- test_codex_environment_risks.py::test_daemon_restart_stays_in_the_inheritance_check -->
- I see whether Codex passes environment variables to commands by default or by my setting, and what a command could do with `GITHUB_TOKEN`. <!-- test_codex_environment_risks.py::test_each_file_names_the_source_of_inheritance_in_the_overview_and_finding -->
- I'm told to run `--check-env` in my Codex session. The usage guide also has a manual command that prints names without values. <!-- test_what_to_do.py::test_environment_warning_offers_the_private_check_in_the_selected_session, test_what_to_do.py::test_environment_check_lists_variable_names_without_values -->
- Policy fields stay-safe doesn't read are listed under Not checked, because they can change which variables reach commands. <!-- test_codex_environment_risks.py::test_extra_fields_preserve_the_starting_policy_and_leave_the_final_environment_unknown -->

### Command environment findings for selected Codex project files
Tests: [test_codex_project_inheritance.py](../tests/see_where_commands_reach_credentials/test_codex_project_inheritance.py)

- A project config I select for my workspace gets the inheritance warning when it sets `inherit = "all"`, and none when it omits `inherit`. <!-- test_codex_project_inheritance.py::test_selected_project_warns_about_its_server_and_only_explicit_all_inheritance -->
- My user config, no config, or a file whose role is unclear gets the default warning. <!-- test_codex_project_inheritance.py::test_other_codex_configs_keep_default_inheritance_and_each_file_keeps_its_own_result -->

### Codex server headers to review before sharing settings
Tests: [test_headers.py](../tests/see_where_commands_reach_credentials/test_headers.py), [test_keep_or_change.py](../tests/see_where_commands_reach_credentials/test_keep_or_change.py)

- When a server sets `http_headers`, Not checked offers `--check-header-credentials`. <!-- test_headers.py::test_default_warning_offers_the_local_check -->
- With that check, a bearer token under `Authorization` gives a finding on how to move it to `bearer_token_env_var`. <!-- test_headers.py::test_bearer_finding_explains_moving_and_replacing_the_token, test_headers.py::test_only_authorization_with_a_complete_bearer_value_is_a_finding, test_headers.py::test_case_variant_bearers_identify_every_entry_to_remove -->
- I see that moving the token doesn't revoke it or erase earlier copies. <!-- test_headers.py::test_bearer_finding_explains_moving_and_replacing_the_token, test_keep_or_change.py::test_moving_a_bearer_token_protects_future_copies_without_revoking_it -->
- Headers stay-safe can't clear are listed by file and position for me to check. <!-- test_headers.py::test_only_the_known_accept_value_clears_review, test_headers.py::test_mixed_tables_keep_positions_snapshots_and_other_results -->
- A token on a disabled server gets no finding. Inline values in a command server's `env` are listed under Not checked. <!-- test_headers.py::test_opt_in_keeps_disabled_servers_and_stdio_outside_the_header_check -->

### Saved Codex approvals that may contain credentials
Tests: [test_saved_credentials.py](../tests/see_where_commands_reach_credentials/test_saved_credentials.py)

- A saved approval with a password or token in a form stay-safe recognizes, such as after `--password`, gets a warning on its line. <!-- test_saved_credentials.py::test_only_rules_with_a_literal_credential_are_flagged_on_their_own_lines, test_saved_credentials.py::test_mysql_and_curl_password_options_require_a_literal_in_the_right_command, test_saved_credentials.py::test_credential_headline_comes_first_and_keeps_qualifications_in_each_report -->
- After I change the value to a variable, the warning clears and the approval stays listed. The report doesn't call the file secret-free. <!-- test_saved_credentials.py::test_only_rules_with_a_literal_credential_are_flagged_on_their_own_lines, test_saved_credentials.py::test_mysql_and_curl_password_options_require_a_literal_in_the_right_command, test_saved_credentials.py::test_unrecognized_values_leave_the_ordinary_saved_approval_visible -->
- Similar words, such as `--password-file`, get no warning. Neither does an `Authorization: Basic` header, which isn't recognized. <!-- test_saved_credentials.py::test_nearby_words_are_not_treated_as_literal_credentials, test_saved_credentials.py::test_an_option_name_given_as_another_options_value_is_not_a_password -->

### Saved Codex approvals that store a whole shell command
Tests: [test_saved_credentials.py](../tests/see_where_commands_reach_credentials/test_saved_credentials.py)

- When an approval is just `bash`, `sh` or `zsh`, then `-c` or `-lc`, then one command string, I see that any secret in it is in plain text, and to delete the line and rotate it. <!-- test_saved_credentials.py::test_a_saved_whole_shell_command_says_secrets_in_it_are_in_the_file_and_how_to_remove_them -->
- A shell prefix without a command, an empty command, or another shell such as `fish` gets no note. <!-- test_saved_credentials.py::test_only_a_shell_with_c_or_lc_and_one_command_string_counts_as_a_whole_shell_command, test_saved_credentials.py::test_an_empty_or_spaces_only_command_string_gets_no_whole_command_note -->

### Claude Code file rules covering credential locations
Tests: [test_file_allows.py](../tests/see_where_commands_reach_credentials/test_file_allows.py)

- When a rule lets Claude's file tools use SSH, AWS or project `.env` files, I see the tool, the location and how to fix it. <!-- test_file_allows.py::test_supported_paths_keep_only_tool_and_location_in_the_catalog, test_file_allows.py::test_numbered_grants_share_one_fix_and_withhold_paths, test_file_allows.py::test_mixed_project_keeps_one_file_fix_and_one_trust_explanation, test_file_allows.py::test_whole_home_reads_name_only_the_unblocked_credentials -->
- A managed rule that lets Claude read my whole SSH or AWS folder is reported too, and I'm told to ask my administrator. <!-- test_file_allows.py::test_managed_ssh_and_aws_reads_are_reported_and_sent_to_the_administrator -->
- Removing the rule clears the finding. So does an ask or deny rule that fully covers it, while a narrower one leaves it. <!-- test_file_allows.py::test_the_same_file_clears_after_removing_the_grants, test_file_allows.py::test_a_matching_block_removes_only_its_own_grant_from_the_catalog, test_file_allows.py::test_env_block_must_cover_the_grants_anchor_and_depth, test_file_allows.py::test_only_the_uncovered_location_survives_a_partial_block, test_file_allows.py::test_whole_home_reads_name_only_the_unblocked_credentials -->
- A Read ask rule leaves Edit and Write access to SSH in the report. <!-- test_file_allows.py::test_read_ask_leaves_edit_and_write_grants -->
- An `Edit` ask or deny rule also covers a bare `Write` allowance, at the locations the rule matches. <!-- test_file_allows.py::test_edit_rules_cover_write_but_path_specific_write_rules_do_not_match -->
- A path-specific Write allowance gives no finding and is listed under Not checked. <!-- test_file_allows.py::test_supported_paths_keep_only_tool_and_location_in_the_catalog, test_file_allows.py::test_edit_rules_cover_write_but_path_specific_write_rules_do_not_match -->
- In a normal scan, a Read deny in my user settings covers the project's Edit rules. <!-- test_file_allows.py::test_a_user_read_deny_covers_project_edits_only_in_discovery -->
- A Read deny covers Write from Claude Code 2.1.228. When the version is unknown, the finding stays and says so. <!-- test_file_allows.py::test_unknown_write_version_keeps_the_grant_and_names_the_read_deny, test_file_allows.py::test_native_release_resolves_the_read_deny_for_write -->
- For project rules, I see that they need trust in that exact folder. <!-- test_file_allows.py::test_mixed_project_keeps_one_file_fix_and_one_trust_explanation -->
- Under the current working-directory rule, I see no extra grant or inspection gap for `Read(*)`. <!-- test_file_allows.py::test_current_read_star_adds_no_grant_or_gap -->
- A file rule stay-safe can't resolve is listed by position under Not checked. <!-- test_file_allows.py::test_unresolved_file_rules_keep_their_positions -->

### Credentials in Claude Code's `env` setting
Tests: [test_env_credentials.py](../tests/see_where_commands_reach_credentials/test_env_credentials.py), [test_database_client.py](../tests/see_where_commands_reach_credentials/test_database_client.py)

- With a credential such as `ANTHROPIC_API_KEY` or `DATABASE_URL` in `env` and the scrub off, I see that each command Claude runs gets it. <!-- test_env_credentials.py::test_credential_names_in_env_warn_in_all_five_formats_without_their_values, test_env_credentials.py::test_anthropic_auth_token_warns_in_all_formats_without_its_value, test_env_credentials.py::test_gemini_and_aws_key_names_in_env_warn_and_take_env_off_not_checked, test_env_credentials.py::test_credential_names_in_another_case_warn_by_the_name_as_written, test_env_credentials.py::test_both_database_incident_sentences_say_a_user_reported_them -->
- When commands receive `DATABASE_URL` from `env` and a broad Bash rule names `psql` directly, I see who decides whether the client runs, without assuming the database accepts changes. <!-- test_database_client.py::test_the_full_report_joins_only_evidence_from_one_settings_context, test_database_client.py::test_changing_the_rule_changes_who_decides_and_keeps_credential_evidence, test_database_client.py::test_default_screen_names_the_pair_and_shareable_formats_keep_it_private, test_database_client.py::test_combined_screen_keeps_the_pair_in_three_actions_with_overflow, test_database_client.py::test_discovered_user_and_project_sources_and_unread_local_settings, test_database_client.py::test_wildcards_and_competing_rules_leave_an_independent_runner, test_database_client.py::test_scrub_leaves_storage_visible_without_claiming_inheritance, test_database_client.py::test_a_project_override_changes_which_address_commands_could_receive, test_database_client.py::test_moving_the_approval_to_ask_keeps_the_direct_decision, test_database_client.py::test_non_enabling_scrub_values_keep_the_address_available, test_database_client.py::test_unread_local_file_leaves_the_same_credential_evidence_with_or_without_psql, test_database_client.py::test_managed_client_rule_points_to_the_administrator, test_database_client.py::test_direct_client_limit_leaves_the_wider_prefix_approval_visible, test_database_client.py::test_dontask_resolves_direct_client_rules_while_plan_stays_open -->
- The first screen tells me an approved `psql` command could use the database login in my settings. <!-- test_database_client.py::test_combined_screen_keeps_the_pair_in_three_actions_with_overflow -->
- I also see that Claude can expose it by reading the settings file, even with `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` on. <!-- test_env_credentials.py::test_scrub_on_says_what_it_removes_and_leaves, test_env_credentials.py::test_scrubbed_keys_are_not_reported_as_reaching_commands, test_env_credentials.py::test_env_storage_warning_and_advice_in_shareable_reports -->
- Moving the credential out of `env` clears the warning. <!-- test_env_credentials.py::test_my_story_moving_the_key_out_clears_the_warning, test_env_credentials.py::test_env_storage_warning_and_advice_in_shareable_reports -->
- With the scrub on, I see that it removes `ANTHROPIC_API_KEY` and `AWS_SECRET_ACCESS_KEY` from commands and leaves GitHub tokens and proxy settings. <!-- test_env_credentials.py::test_scrub_on_says_what_it_removes_and_leaves, test_env_credentials.py::test_github_tokens_reach_commands_with_the_scrub_on_or_off, test_env_credentials.py::test_with_the_scrub_on_anthropic_api_key_is_removed_from_subprocesses, test_env_credentials.py::test_with_the_scrub_on_aws_secret_access_key_is_removed_from_subprocesses, test_env_credentials.py::test_scrubbed_keys_are_not_reported_as_reaching_commands -->
- For Gemini keys, `ANTHROPIC_AUTH_TOKEN` or lowercase names, I see that it removes them only when it recognizes them. <!-- test_env_credentials.py::test_scrub_removes_anthropic_auth_token_only_when_recognized, test_env_credentials.py::test_with_the_scrub_on_gemini_names_are_removed_only_when_recognized, test_env_credentials.py::test_the_scrub_classifies_names_and_its_switch_by_exact_spelling -->
- A lowercase `claude_code_subprocess_env_scrub` isn't reported as on. <!-- test_env_credentials.py::test_the_scrub_classifies_names_and_its_switch_by_exact_spelling -->
- Names stay-safe doesn't recognize give no finding. Not checked says so without naming them. <!-- test_env_credentials.py::test_only_recognized_names_give_the_finding_and_take_env_off_not_checked, test_env_credentials.py::test_unrecognized_names_give_no_finding_keep_env_not_checked_and_stay_private, test_env_credentials.py::test_gemini_and_aws_key_names_in_env_warn_and_take_env_off_not_checked, test_env_credentials.py::test_other_names_get_their_own_env_item_that_names_none_of_them, test_env_credentials.py::test_credential_names_in_another_case_warn_by_the_name_as_written -->
- When Claude Code may not load the file, the storage warning stays and says commands get the credential if the file loads. <!-- test_env_credentials.py::test_env_storage_warning_survives_when_command_inheritance_is_uncertain -->

### Possible credentials in Claude Code approvals
Tests: [test_approvals.py](../tests/see_where_commands_reach_credentials/test_approvals.py)

- I see a warning for a recognized token and "may contain" for a possible login, with placeholders left out. <!-- test_approvals.py::test_login_shapes_distinguish_known_tokens_from_guesses_and_references, test_approvals.py::test_token_and_login_in_one_approval_warn_once_and_options_need_values, test_approvals.py::test_known_login_survives_quoting_and_unsupported_shell_syntax, test_approvals.py::test_possible_login_in_headers_json_and_sshpass_requires_a_literal, test_approvals.py::test_embedded_logins_and_mysql_paths_require_literal_values, test_approvals.py::test_long_malformed_approval_finishes_and_finds_a_later_field, test_approvals.py::test_redirected_and_escaped_passwords_warn_but_a_format_slot_stays_quiet -->
- When Git tracks my selected settings file, I see that the login may already be shared. <!-- test_approvals.py::test_tracking_hint_follows_the_selected_file_without_starting_git -->
- A Bash or PowerShell approval with a password or token in a form stay-safe recognizes, such as `mysql -p` with a value, gets a warning at its position, even when an ask or deny rule also covers it. <!-- test_approvals.py::test_each_literal_warns_and_its_variable_reference_leaves_the_approval_visible, test_approvals.py::test_a_trailing_colon_wildcard_warns_like_a_space_wildcard, test_approvals.py::test_each_output_locates_the_rule_and_keeps_its_private_contents_out, test_approvals.py::test_warning_tracks_its_original_list_position_even_with_competing_rules, test_approvals.py::test_storage_warning_keeps_both_positions_across_modes_without_granting_powershell, test_approvals.py::test_private_rule_text_stays_out_of_each_output_and_errors, test_approvals.py::test_discovery_keeps_user_project_and_managed_storage_positions -->
- Replacing the value with a variable clears the warning and keeps the approval listed. <!-- test_approvals.py::test_each_literal_warns_and_its_variable_reference_leaves_the_approval_visible, test_approvals.py::test_similar_commands_without_a_stored_credential_keep_only_their_approval -->
- A normal scan leaves the project's local settings file unread. Selecting it checks its approvals. <!-- test_approvals.py::test_discovery_warns_for_files_read_and_selecting_the_local_file_checks_its_approvals -->

### Claude Code's Read tool and project `.env` files
Tests: [test_read_tool_env.py](../tests/see_where_commands_reach_credentials/test_read_tool_env.py)

- With no matching project file found in a normal scan or with selected settings, I see the general Read warning for unprotected `.env` files when the Bash sandbox is on. <!-- test_read_tool_env.py::test_bash_blocks_leave_read_open_in_each_format, test_read_tool_env.py::test_project_sandbox_switch_overrides_user_in_both_directions, test_read_tool_env.py::test_no_file_keeps_general_sandbox_warning_unless_rules_cover_the_project, test_read_tool_env.py::test_general_check_needs_root_and_nested_coverage -->
- I see which Read denies to add for a session started in my home folder. <!-- test_read_tool_env.py::test_only_missing_home_denies_are_suggested -->
- A covering Read ask or deny clears my warning unless a later exception reopens access or leaves coverage unconfirmed. <!-- test_read_tool_env.py::test_covering_asks_or_denies_clear_only_their_selected_file, test_read_tool_env.py::test_applicable_rules_across_files_and_managed_only_fix, test_read_tool_env.py::test_later_exception_reopens_env_until_a_covering_rule_follows, test_read_tool_env.py::test_exceptions_respect_order_list_source_anchor_and_blocked_parent, test_read_tool_env.py::test_documented_directory_depth_anchors_and_literal_names, test_read_tool_env.py::test_file_exceptions_reopen_but_parent_matches_leave_coverage_unconfirmed, test_read_tool_env.py::test_variant_asks_and_denies_at_root_and_in_subfolders -->
- When I select settings and stay-safe can't match a Read ask or deny mentioning `.env` or a broad rule such as `Read(~/**)`, I see that it couldn't confirm coverage. <!-- test_read_tool_env.py::test_unrecognized_env_rules_qualify_only_their_snapshot -->
- When stay-safe can't read project settings, I see which file it missed in a single `.env` warning. <!-- test_read_tool_env.py::test_unread_settings_qualify_the_finding_and_instructions_take_priority -->
- In a normal scan, I see a warning for an uncovered project `.env` or `.env.local` even with the Bash sandbox off. <!-- test_read_tool_env.py::test_uncovered_file_in_each_mode_with_and_without_sandbox, test_read_tool_env.py::test_local_in_each_mode_with_and_without_sandbox, test_read_tool_env.py::test_local_replaces_general_warning_and_needs_a_matching_rule -->
- When an instruction warning covers `.env`, I still see a separate Read warning for an open or unconfirmed `.env.local`. <!-- test_read_tool_env.py::test_instruction_leaves_variant_coverage_separate -->
- I see which common names are open and whether the open files include one in a subfolder. <!-- test_read_tool_env.py::test_named_open_files_and_subfolder_wording_exclude_covered_files -->
- I can clear the warning by adding the suggested denies for open names, without blocking the four shared names for a lone `.env.local`. <!-- test_read_tool_env.py::test_only_open_names_in_overview_finding_count_and_fix, test_read_tool_env.py::test_shared_names_alone_and_with_local -->
- With more than three distinct open variant names, I can clear the warning with one wildcard for the variants and a separate rule if `.env` is open. <!-- test_read_tool_env.py::test_more_than_three_distinct_variant_names_get_one_wildcard -->
- For uncommon variants I see a count instead of the names and a warning that the suggested wildcard also blocks `.env.example`. <!-- test_read_tool_env.py::test_private_variants_counted_without_opening_or_disclosure_in_each_format, test_read_tool_env.py::test_private_name_alone_and_beside_a_common_name -->
- When another file's coverage is unclear, I still see which file is open. <!-- test_read_tool_env.py::test_open_variant_distinguished_from_unconfirmed_coverage -->
- I see a count for unconfirmed files when a name is private or the list exceeds three files. <!-- test_read_tool_env.py::test_uncertain_private_names_and_long_lists_are_counted_in_each_format -->
- When my Read rule covers the root and nested `.env` files, I see neither a Read warning nor an unchecked rule for it. <!-- test_read_tool_env.py::test_root_and_nested_rules_and_checked_positions -->
- When a normal scan leaves coverage unconfirmed, I see whether a Read pattern or unread settings could change the result. <!-- test_read_tool_env.py::test_managed_rules_and_uncertain_patterns, test_read_tool_env.py::test_local_unread_and_instruction_priority, test_read_tool_env.py::test_absent_user_settings_leave_the_warning_definite_but_unread_settings_qualify_it, test_read_tool_env.py::test_only_relevant_unsupported_patterns_leave_coverage_unconfirmed, test_read_tool_env.py::test_managed_and_custom_user_single_slash_are_unconfirmed, test_read_tool_env.py::test_linked_home_only_qualifies_rules_that_could_cover_the_file -->
- When a normal scan warns about uncovered files, I see the `.env` count without the scan opening them, following linked folders or showing subfolder names. <!-- test_read_tool_env.py::test_names_only_no_link_traversal_or_disclosure_in_each_format, test_read_tool_env.py::test_project_count_is_finding_evidence_without_a_selected_settings_heading -->
- When the search stops at its limit or misses a folder, I see the reason in the warning or under Not checked. <!-- test_read_tool_env.py::test_partial_search_explained_once_with_or_without_finding -->

### Claude Code commands that can read or change files outside the sandbox
Tests: [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py)

- In auto mode with the sandbox off, I see that Bash commands can read `~/.ssh`, `~/.aws` and `.env` files. <!-- test_claude_unsandboxed_reads.py::test_auto_mode_with_the_sandbox_off_says_commands_can_read_credentials_and_names_the_fix, test_claude_unsandboxed_reads.py::test_selected_reports_state_shared_mode_and_sandbox_conditions_once -->
- I also see that they can delete or change files anywhere my account can. <!-- test_claude_unsandboxed_reads.py::test_commands_outside_the_sandbox_can_delete_or_change_files_anywhere_my_account_can, test_claude_unsandboxed_reads.py::test_the_rule_docs_list_the_delete_incidents_and_pin_where_the_sandbox_limits_writes -->
- When `permissions.blockWritesOutsideWorkingDirectories` is `true` and the sandbox is off, I see that it limits file tools and Bash needs the sandbox to limit writes. <!-- test_claude_unsandboxed_reads.py::test_the_file_tool_write_limit_needs_the_bash_sandbox_in_each_mode, test_claude_unsandboxed_reads.py::test_project_write_limits_override_user_settings_but_selected_files_stay_separate -->
- With the sandbox on, I get the same finding when commands can be retried outside it. <!-- test_claude_unsandboxed_reads.py::test_commands_outside_the_sandbox_can_delete_or_change_files_anywhere_my_account_can, test_claude_unsandboxed_reads.py::test_only_a_sandbox_that_is_on_with_the_retry_off_clears_the_finding -->
- Turning the sandbox on with `sandbox.allowUnsandboxedCommands` set to `false` clears it. <!-- test_claude_unsandboxed_reads.py::test_only_a_sandbox_that_is_on_with_the_retry_off_clears_the_finding -->
- I see that `Read` deny rules alone can miss a path the shell builds, such as `cat .en?`. <!-- test_claude_unsandboxed_reads.py::test_each_selected_file_supplies_its_own_credential_read_evidence, test_claude_unsandboxed_reads.py::test_auto_mode_with_the_sandbox_off_says_commands_can_read_credentials_and_names_the_fix -->
- I see that signed-in tools such as GitHub's `gh` can use my login, and to log out when done. <!-- test_claude_unsandboxed_reads.py::test_unsandboxed_bash_warns_about_signed_in_tools_and_cites_the_railway_deletion -->
- User mode `default` clears the finding unless my project sets `auto`. So does denying all of Bash. A project's `bypassPermissions` doesn't trigger it. <!-- test_claude_unsandboxed_reads.py::test_a_user_mode_a_project_bypass_or_a_whole_bash_deny_gives_no_finding -->
- When the project turns retries back on over my `false`, the finding stays. From 2.1.285, my setting wins. <!-- test_claude_unsandboxed_reads.py::test_a_project_retry_that_older_versions_let_win_keeps_the_finding_for_those_versions -->
- The fix turns on the sandbox, adds `Read` deny rules, stops retries, and stops commands running when the sandbox can't start. <!-- test_claude_unsandboxed_reads.py::test_on_macos_and_linux_only_markdown_advice_mentions_wsl2 -->
- On native Windows, I see that the sandbox needs WSL2, and that `sandbox.failIfUnavailable` set to `true` stops Claude Code from starting. <!-- test_claude_unsandboxed_reads.py::test_on_native_windows_the_finding_says_the_sandbox_needs_wsl2_in_every_format -->

### Which Claude Code permission modes get the credential-read finding
Tests: [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py)

- With no mode set, I see that terminal and VS Code sessions start in auto mode from 2.1.283, and which sessions start in `default`. <!-- test_claude_unsandboxed_reads.py::test_no_mode_set_gives_the_finding_conditioned_on_the_built_in_auto_default, test_claude_unsandboxed_reads.py::test_the_starting_mode_is_stated_once_where_the_finding_relies_on_the_built_in_auto_mode, test_claude_unsandboxed_reads.py::test_discovery_states_the_built_in_starting_mode_once_in_sarif, test_claude_unsandboxed_reads.py::test_restating_the_starting_mode_keeps_counts_and_exit_status -->
- A project's `auto` is ignored, so the finding describes the built-in auto mode. <!-- test_claude_unsandboxed_reads.py::test_a_project_auto_or_a_missing_user_file_gives_the_built_in_mode_finding -->
- When my project sets `plan`, `default`, `acceptEdits` or `dontAsk` and I set no mode, I see that VS Code sessions still start in auto. <!-- test_claude_unsandboxed_reads.py::test_another_project_mode_without_a_user_mode_names_vs_code_sessions -->
- `bypassPermissions` gets this finding beside the bypass finding. <!-- test_claude_unsandboxed_reads.py::test_bypass_mode_gets_the_finding_beside_the_bypass_finding -->

### Selected Claude Code settings files without a permission mode
Tests: [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py)

- A file I select without a mode gets the finding too, unless it already prevents it. The step turns on the sandbox or stops retries, whichever is needed. <!-- test_claude_unsandboxed_reads.py::test_a_selected_file_without_a_mode_explains_its_credential_read_risk -->
- I see that the scan can't tell my starting mode from that file, and which sessions can start in auto. <!-- test_claude_unsandboxed_reads.py::test_a_selected_file_without_a_mode_explains_its_credential_read_risk, test_claude_unsandboxed_reads.py::test_a_selected_file_without_a_mode_explains_the_starting_mode_limit_in_sarif -->

### Claude Code settings that leave the mode or sandbox uncertain
Tests: [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py)

- With an invalid mode or sandbox setting, or an unread settings file, there is no credential-read finding. In a selected file, the invalid setting is a gap. <!-- test_claude_unsandboxed_reads.py::test_selected_files_keep_their_safeguards, test_claude_unsandboxed_reads.py::test_an_uncertain_sandbox_gives_no_finding -->
- With `disableAutoMode` set to `disable`, there are no auto mode findings. Not checked explains the setting, and bypass mode keeps its finding. <!-- test_claude_unsandboxed_reads.py::test_disable_auto_mode_leaves_auto_findings_unchecked_but_keeps_the_bypass_finding -->

### Changing Codex helper programs and header tokens
Tests: [test_keep_or_change.py](../tests/see_where_commands_reach_credentials/test_keep_or_change.py)

- Removing one helper or disabling its server clears that helper's findings. A notification that starts the same program keeps its own. <!-- test_keep_or_change.py::test_disabling_the_server_leaves_a_notification_that_starts_the_same_program, test_keep_or_change.py::test_removing_the_notification_or_disabling_the_server_affects_only_that_helper -->
- When a server runs in another environment, I'm told to find which machine runs it. <!-- test_keep_or_change.py::test_a_server_in_an_unknown_environment_directs_the_check_to_its_actual_host -->
- I see that removing `http_headers_helper` keeps the server on, but it may stop authenticating. <!-- test_keep_or_change.py::test_http_header_helper_advice_distinguishes_authentication_from_disabling_tools -->
- I see when a header helper asks for extra host variables, and that both settings should be removed together. <!-- test_keep_or_change.py::test_header_helper_requests_host_variables_and_both_keys_are_removed_together -->
- I see when a helper's configured path is inside the Codex app bundle. <!-- test_keep_or_change.py::test_helper_location_does_not_identify_its_purpose_or_publisher -->

### Codex credential commands left unchecked
Tests: [test_status.py](../tests/see_where_commands_reach_credentials/test_status.py)

- Codex commands that supply AWS, gateway or telemetry credentials are listed under Not checked, with advice to check I trust them. <!-- test_status.py::test_aws_credentials_name_each_unchecked_command, test_status.py::test_gateway_and_otel_helpers_name_unchecked_commands -->

## [see_if_a_selected_file_could_leave] I can select one project file and see whether each agent could read it and send it out by command or message.
Issue: https://github.com/chalkbadger/stay-safe/issues/1908
Tests: [tests/see_if_a_selected_file_could_leave/](../tests/see_if_a_selected_file_could_leave/)

### Live search and command sending
Tests: [test_outside_input.py](../tests/see_if_a_selected_file_could_leave/test_outside_input.py)

- When live search results could influence a command send, I see how to remove that input while keeping the read and send answer. <!-- test_outside_input.py::test_live_results_could_steer_an_approved_or_requested_send_until_search_is_disabled -->
- The warning needs live search, a readable file and a possible command send in the same Codex snapshot. <!-- test_outside_input.py::test_only_explicit_live_search_changes_the_read_send_finding, test_outside_input.py::test_blocked_or_uncertain_steps_keep_their_own_gaps_without_influence, test_outside_input.py::test_live_search_stays_with_its_own_snapshot_and_selected_file, test_outside_input.py::test_claude_modes_leave_only_the_codex_influence_warning -->
- I see the conditional warning without the file name even on the combined short screen. <!-- test_outside_input.py::test_formats_keep_conditional_influence_private_and_the_combined_screen_fits -->
- The full report cites the incident that illustrates the three steps. <!-- test_outside_input.py::test_formats_keep_conditional_influence_private_and_the_combined_screen_fits -->

### Read and send steps for one selected file
Tests: [test_selected_file.py](../tests/see_if_a_selected_file_could_leave/test_selected_file.py)

- I name one project-relative file with `--records`. A path that isn't one, a link on the path, or a selection with no project root stops with a fixed message that doesn't repeat it, as do a scan input I also select and a Codex workspace that isn't the folder Claude Code runs in. <!-- test_selected_file.py::test_records_option_refuses_bad_paths_with_fixed_messages, test_selected_file.py::test_a_selected_scan_input_stays_unopened, test_selected_file.py::test_separate_project_roots_are_refused -->
- For each agent, I see whether it could read the selected file, whether command network access could send it, and who decides. When both are open, one finding says how to close either. A prompt isn't a block. <!-- test_selected_file.py::test_claude_rows_say_read_send_and_who_decides_for_this_snapshot, test_selected_file.py::test_codex_rows_say_read_send_and_who_decides_for_this_snapshot -->
- A rule or setting stay-safe can't place leaves that step not decided and listed under Not checked. <!-- test_selected_file.py::test_claude_rows_say_read_send_and_who_decides_for_this_snapshot, test_selected_file.py::test_codex_rows_say_read_send_and_who_decides_for_this_snapshot -->
- An inactive workspace-write network switch never supplies the send step. A permission profile's `network.enabled` gives the network warning unless the network proxy decides. <!-- test_selected_file.py::test_inactive_workspace_network_switch_never_supplies_the_send_step, test_selected_file.py::test_profile_network_switch_reports_network_access_unless_the_proxy_decides -->
- After I close either step and rescan, the finding is gone and that step reads blocked. <!-- test_selected_file.py::test_closing_either_step_removes_the_combined_finding_and_rescan_confirms_it -->
- Each agent and each selected config file keeps its own result. <!-- test_selected_file.py::test_agents_and_selected_config_files_keep_their_own_results -->
- The short screen tells me which file lets me decide about sending and which blocks it. <!-- test_selected_file.py::test_short_screen_distinguishes_a_prompt_from_a_block_in_separate_files -->
- On the first screen I can tell when Claude cannot read the file, when a command cannot send it and when an AI decides or the decision is open. <!-- test_selected_file.py::test_short_screen_says_when_reads_are_blocked_or_uncertain_and_who_decides_about_sending -->
- Every format and the rescan command call it "the selected file", and without `--fetch-data` the scan never opens it, starts a program or opens a socket. A discovered scan input that is the selected file is skipped and leaves the read step not decided, even when it was the agent's only config. SARIF keeps each row when a step is closed, and no format lists the selected file as a settings or config file. <!-- test_selected_file.py::test_every_format_calls_it_the_selected_file_and_never_opens_it, test_selected_file.py::test_a_selected_scan_input_stays_unopened, test_selected_file.py::test_sarif_keeps_each_row_when_a_step_is_closed_or_undecided, test_selected_file.py::test_the_selected_file_is_never_listed_as_a_settings_or_config_file, test_selected_file.py::test_a_skipped_only_codex_config_keeps_an_undecided_codex_row -->
- I see who can read and send the selected file, three actions, the overflow and a separate line for file sending approvals within 24 rows of 80 columns. <!-- test_selected_file.py::test_combined_short_screen_fits_with_three_actions_and_overflow -->

### Claude Code message text
Tests: [test_message_text.py](../tests/see_if_a_selected_file_could_leave/test_message_text.py)

- When the selected file is skipped as a scan input, JSON and SARIF keep the message permissions with the read undecided. <!-- test_message_text.py::test_skipped_input_retains_message_identity_and_send_decision_in_json_and_sarif -->

- Blocking email or GitHub comments leaves the other permission visible. Applying the suggested blocks removes the corresponding text warnings. <!-- test_message_text.py::test_blocking_one_message_permission_leaves_the_other_available, test_message_text.py::test_applying_the_suggested_deny_leaves_only_the_other_text_finding -->
- Gmail replies and forwards need an existing message. A pull request reply needs an existing comment. <!-- test_message_text.py::test_replies_and_forward_have_separate_text_routes_with_prerequisites -->
- A blocked or undecided read leaves the send permission visible without a disclosure warning. <!-- test_message_text.py::test_read_block_and_unknown_read_keep_the_send_permission_without_a_finding -->
- A prompt leaves sending possible. A narrower block or unchecked rule leaves unrelated routes intact. <!-- test_message_text.py::test_user_prompt_and_narrow_deny_override_only_the_matching_project_grant -->
- In supported modes, the configured mode decides whether an unlisted tool needs approval. A draft, read or unrelated grant does not authorize a send. <!-- test_message_text.py::test_mode_resolves_explicit_asks_and_tools_without_rules, test_message_text.py::test_draft_read_or_other_account_grants_do_not_authorize_sending -->
- In `dontAsk`, I see the approved message send separately from blocked sends. In `plan`, both steps stay undecided. <!-- test_message_text.py::test_dontask_resolves_message_rules_and_plan_leaves_the_row_undecided, test_message_text.py::test_dontask_leaves_a_hook_controlled_ask_open_but_keeps_a_deny -->
- A matching decision hook leaves the message decision uncertain without changing unrelated tools. <!-- test_message_text.py::test_matching_hook_changes_just_the_message_decision -->
- In supported modes a matching deny or ask wildcard overrides an approval. <!-- test_message_text.py::test_full_name_globs_override_matching_grants_across_servers -->
- The tool permission must match a supported server in this scan. <!-- test_message_text.py::test_only_supported_operations_on_the_matching_enabled_server_count, test_message_text.py::test_a_user_server_needs_its_own_grant_and_separate_files_cannot_supply_it, test_message_text.py::test_pending_approval_custom_toolsets_and_conflicting_server_evidence -->
- The combined screen keeps Claude's message choices beside the selected file, three actions and overflow. <!-- test_message_text.py::test_combined_screen_keeps_message_choices_three_actions_and_overflow, test_message_text.py::test_blocked_email_and_comment_fit_beside_remaining_replies_on_the_combined_screen, test_message_text.py::test_mixed_screen_with_sandbox_and_two_servers_preserves_the_full_detail -->
- When the message choices do not fit, I see where to find them and the Gmail policy in the full report. <!-- test_message_text.py::test_crowded_screen_points_to_message_decisions_and_gmail_policy_stays_in_full -->
- I see Claude's decision on the first screen and Gmail's default prompt and unchecked account access in the full report and exports. <!-- test_message_text.py::test_formats_keep_text_routes_and_provider_checks_without_opening_the_file_or_network -->

## [see_if_code_could_read_other_projects] I can select folders beside my project and see whether code run in it could read them.
Issue: https://github.com/chalkbadger/stay-safe/issues/1909
Tests: [tests/see_if_code_could_read_other_projects/](../tests/see_if_code_could_read_other_projects/)

### Command and file-tool reads of selected folders
Tests: [test_other_projects.py](../tests/see_if_code_could_read_other_projects/test_other_projects.py), [test_route_decisions.py](../tests/see_if_code_could_read_other_projects/test_route_decisions.py)

- When commands can read neighboring projects without asking, I see how to check one with `--other-project ../NAME`. <!-- test_route_decisions.py::test_plain_hint_needs_unprompted_reads, test_route_decisions.py::test_codex_snapshots_keep_ordinary_reads_separate_from_an_unresolved_profile -->
- After I restrict one folder, I see who decides for commands inside and outside the sandbox and for the Read tool, with the remaining prompts kept out of the list of unprompted reads. <!-- test_route_decisions.py::test_restricting_one_folder_leaves_other_routes_visible -->
- I can see whether the sandbox restriction worked without losing sight of the routes that still ask. <!-- test_route_decisions.py::test_plain_claude_sibling_sentences -->
- A matching Read ask still prompts me in bypass mode. <!-- test_route_decisions.py::test_matching_read_ask_precedes_bypass -->
- In auto mode I see that a blanket Bash grant leaves the decision to the classifier unless sandbox auto-approval applies. <!-- test_route_decisions.py::test_auto_drops_blanket_bash_grants_but_keeps_sandbox_approval_separate -->
- When a scoped Bash approval could apply, I see the rule to check and the general command decision stays open. <!-- test_route_decisions.py::test_dontask_scoped_approval_is_not_a_whole_command_block, test_route_decisions.py::test_scoped_bash_names_the_rule_without_claiming_a_prompt -->
- When a file Claude might skip could reopen a folder, I see the sandbox decision left open. <!-- test_route_decisions.py::test_possible_reopening_keeps_the_sandbox_decision_open -->
- In `dontAsk` I can tell which commands are already approved and which are blocked. <!-- test_route_decisions.py::test_dontask_respects_saved_approval_and_denial -->
- When Claude Code might skip a project deny, I still see the warning with the decisions left open. <!-- test_route_decisions.py::test_a_possibly_skipped_project_deny_keeps_the_warning_and_leaves_decisions_open -->
- When I select two Codex configurations, I see the command decision from each file for the folder. <!-- test_route_decisions.py::test_codex_snapshots_keep_ordinary_reads_separate_from_an_unresolved_profile -->
- I name each folder as `../NAME` with `--other-project`. A value that isn't one folder name, a repeat, a link, a missing folder or a selection with no project root stops with a fixed message that doesn't repeat it. <!-- test_other_projects.py::test_other_project_option_refuses_bad_folders_with_fixed_messages -->
- When `--config`, `--rules` or `--workspace` is at or under a selected folder, or, during discovery, my home folder, `CLAUDE_CONFIG_DIR` or `CODEX_HOME` is, the scan stops with a fixed message before opening or listing anything there. <!-- test_other_projects.py::test_scan_inputs_inside_a_selected_folder_stop_before_anything_there_is_opened -->
- A project `CLAUDE.md` import that points into a selected folder is skipped without being opened, and the skip is listed under Not checked. <!-- test_other_projects.py::test_a_project_import_into_a_selected_folder_is_skipped_without_opening_it -->
- For each folder, Claude Code gets separate answers for commands and file tools, and Codex an answer for commands. A prompt isn't a block, a write limit isn't a read block, and a lookalike folder name never counts. A narrower `allowRead` reopens a folder, a wider one leaves a narrower deny in place, and `sandbox.filesystem.disabled` counts only from user or managed settings. <!-- test_other_projects.py::test_claude_reports_command_and_file_tool_reads_for_each_selected_project, test_other_projects.py::test_codex_reports_command_reads_and_never_a_folder_block -->
- A rule or setting stay-safe can't place, a selected Codex file it can't read, or a Claude Code mode other than `default`, `manual`, `acceptEdits`, `bypassPermissions`, `dontAsk` or `auto` leaves that route not decided and listed under Not checked, keeping the other route's answer. No Codex folder is reported blocked. <!-- test_other_projects.py::test_claude_reports_command_and_file_tool_reads_for_each_selected_project, test_other_projects.py::test_codex_reports_command_reads_and_never_a_folder_block, test_other_projects.py::test_codex_snapshots_that_cannot_be_read_still_get_a_not_decided_row -->
- When a route is open, one finding per agent names the folders, the setting responsible and only the advice still needed. <!-- test_other_projects.py::test_finding_names_each_open_route_its_setting_and_only_the_advice_still_needed -->
- After I apply the advice to one folder or route and rescan, only that target changes. When an `allowRead` entry reopens a folder, the advice says to remove or narrow it. When user or managed `sandbox.filesystem.disabled` opens commands, the advice says to remove it, and to add a `denyRead` entry when none covers the folder. <!-- test_other_projects.py::test_applying_the_advice_one_project_and_route_at_a_time_changes_only_that_target, test_other_projects.py::test_command_advice_follows_the_allowance_that_reopens_the_folder_and_rescan_closes_it, test_other_projects.py::test_user_filesystem_switch_advice_restores_command_protection_on_rescan -->
- Each agent and each selected config file keeps its own answer, and other findings and gaps stay as they were. <!-- test_other_projects.py::test_agents_and_selected_config_files_keep_their_own_answers, test_other_projects.py::test_without_the_option_nothing_changes_and_with_it_other_findings_and_gaps_stay -->
- Every format and the rescan command number the folders, never name them, and the scan never opens or lists them, starts a program or opens a socket. <!-- test_other_projects.py::test_every_format_numbers_the_projects_and_never_opens_or_lists_them -->
- The combined short screen fits 24 lines by 80 columns with two folders' lines for both agents, three actions and overflow. A rescan command too long for one line continues on the next. <!-- test_other_projects.py::test_combined_short_screen_fits_with_three_actions_and_overflow -->

## [see_what_claude_code_does_without_asking] I see what Claude Code can do without asking me, including in auto mode.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_what_claude_code_does_without_asking/](../tests/see_what_claude_code_does_without_asking/)

### Saved rules in dontAsk mode
Tests: [test_dontask.py](../tests/see_what_claude_code_does_without_asking/test_dontask.py)

- I see which saved approvals still apply when a deny covers a command. <!-- test_dontask.py::test_saved_rules_keep_their_decisions_when_each_command_is_closed_separately -->
- A matching ask blocks a command that would prompt, with the decision left open for a matching hook or settings that may not load. <!-- test_dontask.py::test_dontask_ask_overrides_allow_unless_a_hook_or_unread_file_leaves_it_open, test_dontask.py::test_mcp_ask_takes_precedence_without_promising_a_prompt -->
- With four approved actions I see three and the count left over. <!-- test_dontask.py::test_dontask_keeps_the_fourth_approval_in_overflow -->
- An ask rule in one selected file leaves the approval in the other file intact. <!-- test_dontask.py::test_selected_snapshots_keep_their_own_ask_decision -->

### Shared by these checks
Tests: [test_processes.py](../tests/see_what_claude_code_does_without_asking/test_processes.py), [test_peer_messages.py](../tests/see_what_claude_code_does_without_asking/test_peer_messages.py), [test_auto_mode_setup.py](../tests/see_what_claude_code_does_without_asking/test_auto_mode_setup.py), [test_push_instructions.py](../tests/see_what_claude_code_does_without_asking/test_push_instructions.py), [test_env_instructions.py](../tests/see_what_claude_code_does_without_asking/test_env_instructions.py), [test_instruction_kinds.py](../tests/see_what_claude_code_does_without_asking/test_instruction_kinds.py), [test_background_bypass.py](../tests/see_what_claude_code_does_without_asking/test_background_bypass.py), [test_auto_continue.py](../tests/see_what_claude_code_does_without_asking/test_auto_continue.py), [test_project_reliance.py](../tests/see_what_claude_code_does_without_asking/test_project_reliance.py)

- Private rule arguments, instruction text and private values stay out of the report. Recognized rule patterns such as `Bash(python3:*)` can show. <!-- test_processes.py::test_unrelated_and_narrow_rules_stay_private_and_leave_both_edits, test_peer_messages.py::test_rule_arguments_and_unrecognized_values_stay_private, test_auto_mode_setup.py::test_entry_text_stays_private_in_every_format, test_push_instructions.py::test_report_withholds_instruction_text_and_paths, test_env_instructions.py::test_report_withholds_instruction_text_and_paths, test_instruction_kinds.py::test_report_withholds_instruction_text_and_paths_for_every_kind, test_background_bypass.py::test_managed_gap_withholds_invalid_acceptance -->
- A file or setting stay-safe can't read is listed under Not checked. <!-- test_auto_mode_setup.py::test_lists_of_the_wrong_shape_and_unread_keys_are_not_checked, test_auto_continue.py::test_a_value_other_than_true_or_false_stays_not_checked_and_shows_no_line, test_push_instructions.py::test_unreadable_files_are_named_in_not_checked, test_push_instructions.py::test_invalid_utf8_without_a_utf16_mark_keeps_the_ordinary_gap, test_push_instructions.py::test_a_linked_claude_folder_is_not_followed, test_env_instructions.py::test_unreadable_files_name_both_instructions_under_not_checked, test_instruction_kinds.py::test_unreadable_files_name_every_kind_under_not_checked -->
- Files I select with `--config` are checked separately, each with its own rules and settings. <!-- test_peer_messages.py::test_each_selected_file_counts_only_its_own_rules_and_inbound_value, test_project_reliance.py::test_files_selected_with_config_get_no_combined_statement -->

### Accept Edits
Tests: [test_accept_edits.py](../tests/see_what_claude_code_does_without_asking/test_accept_edits.py)

- With Accept Edits on, a local scan shows me how to review edits after a reply or CLI plan. <!-- test_accept_edits.py::test_only_accept_edits_warns_about_edits_after_a_reply_and_names_manual_review -->
- For a project file, I see that VS Code ignores the setting. For a managed one, I'm sent to my administrator. A cloud scan leaves out the desktop step. <!-- test_accept_edits.py::test_cloud_keeps_configured_accept_edits_without_the_desktop_fix, test_accept_edits.py::test_project_accept_edits_is_qualified_for_vs_code, test_accept_edits.py::test_managed_accept_edits_points_to_the_administrator -->

### Claude Code approvals that work together
Tests: [test_sharing_steps.py](../tests/see_what_claude_code_does_without_asking/test_sharing_steps.py), [test_interpreter_sharing.py](../tests/see_what_claude_code_does_without_asking/test_interpreter_sharing.py)

- With Chrome startup enabled, I see how auto or VS Code bypass mode could let Claude share through the browser. <!-- test_sharing_steps.py::test_chrome_route_requires_startup_and_a_prompt_skipping_mode -->
- A deny covering all Chrome tools clears the Chrome warning. A single tool deny leaves it visible. <!-- test_sharing_steps.py::test_whole_chrome_deny_removes_the_warning_and_keeps_other_paths -->
- The sharing fix points to app approval for the built-in computer-use server. <!-- test_sharing_steps.py::test_computer_use_preserves_app_approval_without_assuming_browser_logins -->
- I see when my approvals together could let outside text make Claude share through my account, including through an unrestricted package install or a recognized GitHub MCP write. <!-- test_sharing_steps.py::test_github_writes_join_the_path_once_and_respect_blocks, test_sharing_steps.py::test_matching_rules_break_only_the_covered_steps, test_sharing_steps.py::test_edit_and_install_blocks_remove_the_path, test_interpreter_sharing.py::test_a_file_approval_before_or_after_a_command_approval_gives_a_full_report -->
- Outside auto mode, a blanket Bash approval or unrestricted code runner alone can be enough, even with the sandbox on, unless an ask or deny rule covers it. <!-- test_interpreter_sharing.py::test_open_command_runners_warn_and_respect_covered_prefixes, test_interpreter_sharing.py::test_code_approval_leads_in_discovery_and_private_reports, test_interpreter_sharing.py::test_code_requires_open_arguments_and_respects_the_saved_prefix, test_interpreter_sharing.py::test_wildcard_interpreters_open_sharing_outside_auto, test_interpreter_sharing.py::test_only_unblocked_unrestricted_approvals_count_even_in_the_sandbox, test_interpreter_sharing.py::test_saved_runners_and_blanket_powershell_follow_their_own_blocks, test_interpreter_sharing.py::test_runner_hooks_and_narrow_blocks_leave_the_other_tool_alone, test_interpreter_sharing.py::test_whole_project_python_runners_require_a_virtual_environment -->
- An ask or deny rule that covers a step breaks the path, while a narrower push rule leaves broader access visible. <!-- test_sharing_steps.py::test_matching_rules_break_only_the_covered_steps, test_sharing_steps.py::test_edit_and_install_blocks_remove_the_path -->
- When auto mode drops a wildcard interpreter approval that would otherwise apply, I see which one and that it returns outside auto mode. <!-- test_interpreter_sharing.py::test_auto_keeps_code_warnings_unless_the_drop_is_documented, test_interpreter_sharing.py::test_restored_script_reminder_is_independent_of_publish_prompts, test_interpreter_sharing.py::test_auto_sharing_path_excludes_the_dropped_script_step, test_interpreter_sharing.py::test_auto_drops_and_restores_the_interpreter_in_combined_reports, test_interpreter_sharing.py::test_auto_drops_interpreters_in_grouped_and_sharing_summaries, test_interpreter_sharing.py::test_interpreter_wording_follows_discovery_and_selected_modes, test_interpreter_sharing.py::test_auto_drops_blanket_powershell_and_interpreters_but_keeps_uncertain_runners, test_interpreter_sharing.py::test_saved_runner_row_tracks_the_existing_interpreter_across_modes -->
- When file approvals sit beside a broad command approval, I see SSH access in the full report, whatever the order of the rules. <!-- test_interpreter_sharing.py::test_credential_file_approvals_stay_visible_in_any_order_beside_a_command_approval -->
- I see which interpreter rule to narrow and which publishing prompt to add for npm, pnpm, Yarn or Twine. <!-- test_interpreter_sharing.py::test_combined_reports_locate_the_interpreter_and_explain_narrowing, test_sharing_steps.py::test_each_publishing_rule_opens_and_closes_direct_sharing -->
- The advice starts with the applicable edits for package installs, unrestricted code and sharing. <!-- test_sharing_steps.py::test_sharing_advice_starts_with_only_the_applicable_edits -->
- I see which unread settings or unclear approvals to check alongside known sharing risks. <!-- test_sharing_steps.py::test_unread_and_unclear_approvals_qualify_only_the_affected_snapshot -->
- When stay-safe can't identify a possible MCP write, it asks me to check that step. <!-- test_sharing_steps.py::test_unverified_github_write_qualifies_the_missing_step -->
- A normal scan combines my user and project approvals under managed policy, while files I select are checked separately. <!-- test_interpreter_sharing.py::test_discovery_applies_policy_and_selected_files_stay_independent, test_sharing_steps.py::test_discovery_managed_policy_and_selected_snapshots, test_interpreter_sharing.py::test_saved_actions_follow_managed_policy_and_selected_snapshots -->
- A managed approval can complete a path. When only managed rules apply, the report sends me to my administrator. <!-- test_sharing_steps.py::test_managed_approvals_only_supplement_a_recognized_path -->

### Claude Code session start-up flags
Tests: [test_startup_flags.py](../tests/see_what_claude_code_does_without_asking/test_startup_flags.py)

- When my launch requests permission bypass or makes it available, I see the option and how to restart without it, even without a user settings file. <!-- test_startup_flags.py::test_session_launch_reports_flags_with_what_to_do, test_startup_flags.py::test_discovery_checks_startup_when_there_are_no_settings_in_local_or_hosted_session -->
- The section disappears when I remove the flag and rescan, and a default-mode launch gives no bypass finding. <!-- test_startup_flags.py::test_removing_the_flag_clears_the_session_section_on_rescan, test_startup_flags.py::test_manual_mode_is_visible_without_a_bypass_finding -->
- From a plain terminal, or with a settings file I select, I see that start-up flags were not checked. <!-- test_startup_flags.py::test_plain_terminal_explains_why_startup_flags_are_missing_without_a_finding, test_startup_flags.py::test_selected_settings_snapshot_leaves_startup_unchecked -->
- When the session's process or starting mode can't be identified, I see a gap and the scan exits 2. <!-- test_startup_flags.py::test_unavailable_process_makes_the_scan_incomplete, test_startup_flags.py::test_marked_terminal_without_a_claude_process_explains_the_marker, test_startup_flags.py::test_unrecognized_starting_mode_gives_an_inspection_gap -->
- I see which launch options and mode changes the report can't see, with private launch arguments withheld. <!-- test_startup_flags.py::test_session_launch_reports_flags_with_what_to_do, test_startup_flags.py::test_command_line_details_stay_out_of_markdown_json_saved_report_and_sarif -->

### Claude Code permission mode during a Bash scan on Linux (tested with Claude Code 2.1.357)
Tests: [test_live_permission_mode.py](../tests/see_what_claude_code_does_without_asking/test_live_permission_mode.py)

- With the plugin active, I see the mode Claude Code reported just before the scan and that other agents in this session can run in another mode. For bypass mode, I see how to leave it. <!-- test_live_permission_mode.py::test_bash_bypass_mode_names_the_risk_and_how_to_leave_it, test_live_permission_mode.py::test_other_hook_modes_are_named_without_a_bypass_finding -->
- Without a recent record for my command, I see the usual inspection limit. <!-- test_live_permission_mode.py::test_no_recent_record_for_this_scan_keeps_the_original_limit -->
- The plugin's mode hook sends Claude Code no permission decision or changed input. <!-- test_live_permission_mode.py::test_bash_hook_emits_no_tool_decision_or_changed_input -->

### Project permission grants and workspace trust in Claude Code
Tests: [test_workspace_trust.py](../tests/see_what_claude_code_does_without_asking/test_workspace_trust.py)

- I see whether my exact folder has the trust mark. Without it, even with a parent folder's mark, interactive sessions ask for trust and headless sessions skip the project's grants. <!-- test_workspace_trust.py::test_project_allowances_explain_exact_trust_and_which_sessions_use_them -->

### Project settings that move Claude Code auto memory
Tests: [test_claude_auto_memory_finding.py](../tests/see_what_claude_code_does_without_asking/test_claude_auto_memory_finding.py)

- When project settings move auto memory, I see which file does it and where the folder is, such as another project's memory, with the private path withheld. <!-- test_claude_auto_memory_finding.py::test_project_memory_finding_names_the_source_and_the_place_in_each_format, test_claude_auto_memory_finding.py::test_a_symlinked_claude_home_still_names_another_projects_memory_folder, test_claude_auto_memory_finding.py::test_directory_locations_use_public_place_names -->
- With a read block on, I see that Claude Code loads and saves no memory there, even if the project turns my block off. <!-- test_claude_auto_memory_finding.py::test_project_memory_block_changes_the_finding_with_a_true_boolean, test_claude_auto_memory_finding.py::test_project_false_cannot_lift_a_user_read_block -->
- A local settings file I select gets this finding when it belongs to this project, and none when it belongs to another. <!-- test_claude_auto_memory_finding.py::test_only_the_selected_local_file_in_this_project_gets_a_finding, test_claude_auto_memory_finding.py::test_selected_local_settings_reached_through_a_symlink_get_a_finding -->
- Checking a project settings file I select opens no memory, account or credential files. <!-- test_claude_auto_memory_finding.py::test_selected_memory_settings_do_not_open_the_memory_or_account_files -->

### MCP tools Claude Code can use without asking me
Tests: [test_mcp_allow_rules.py](../tests/see_what_claude_code_does_without_asking/test_mcp_allow_rules.py)

- Allowing a whole MCP server covers every tool on it. Allowing one tool names that tool and its server. <!-- test_mcp_allow_rules.py::test_whole_server_rules_say_every_tool_on_the_server, test_mcp_allow_rules.py::test_a_single_tool_rule_names_its_tool, test_mcp_allow_rules.py::test_a_server_name_containing_double_underscores_is_read_in_the_wildcard_form, test_mcp_allow_rules.py::test_the_summary_heading_says_connected_tools, test_mcp_allow_rules.py::test_my_story_narrowing_to_read_only_tools_lists_each_tool -->
- When the server is off, the warning stays and says so, matched to that server's own name. <!-- test_mcp_allow_rules.py::test_short_allowance_keeps_its_warning_and_its_own_servers_state, test_mcp_allow_rules.py::test_disabled_tool_warning_and_header_gap_carry_the_same_note_in_five_formats, test_mcp_allow_rules.py::test_switches_match_configured_names_and_allowances_match_tool_names, test_mcp_allow_rules.py::test_tool_warnings_keep_server_state_even_when_names_are_withheld -->
- When stay-safe can't tell whether the server runs, such as with an unreadable file, the warning stays. <!-- test_mcp_allow_rules.py::test_a_missing_home_or_an_unknown_matching_switch_keeps_an_uncertain_allowance_warning, test_mcp_allow_rules.py::test_an_unread_project_or_parent_file_keeps_the_allowance_warning_for_a_disabled_user_server, test_mcp_allow_rules.py::test_an_unread_account_can_supply_a_server_rejected_only_in_the_project_file, test_mcp_allow_rules.py::test_an_unread_plugin_can_supply_only_its_own_scoped_tools, test_mcp_allow_rules.py::test_tool_warnings_keep_server_state_even_when_names_are_withheld -->
- A deny or ask rule in the same file that covers an allowed tool is named beside the allowance. <!-- test_mcp_allow_rules.py::test_a_same_file_deny_or_ask_rule_is_named_beside_the_allowance, test_mcp_allow_rules.py::test_a_same_file_mcp_allowance_checks_the_ask_rule_it_reaches -->
- Deny or ask rules for another server, tool or file, and patterns such as `mcp__*`, are listed under Not checked. <!-- test_mcp_allow_rules.py::test_rules_for_another_server_tool_or_file_are_not_named, test_mcp_allow_rules.py::test_a_deny_or_ask_rule_stay_safe_cannot_read_is_named_as_unchecked, test_mcp_allow_rules.py::test_the_coverage_gap_goes_only_when_every_allow_rule_is_read -->
- With an active `PermissionRequest` hook that can match MCP tools, I see that the hook can grant a call before an ask rule applies. A deny rule still blocks. <!-- test_mcp_allow_rules.py::test_an_ask_rule_says_a_permission_request_hook_can_grant_the_call_first, test_mcp_allow_rules.py::test_restoring_the_permission_request_script_restores_the_mcp_grant_note, test_mcp_allow_rules.py::test_disabling_a_server_keeps_the_ask_rules_hook_exception_in_setup, test_mcp_allow_rules.py::test_a_permission_request_hook_counts_only_when_its_matcher_can_match_an_mcp_tool -->
- Unread local settings keep that warning, because the file could add a hook. <!-- test_mcp_allow_rules.py::test_an_ask_rule_says_a_permission_request_hook_can_grant_the_call_first -->
- Names that look private are withheld, and competing rules are then named by position. <!-- test_mcp_allow_rules.py::test_a_withheld_allowance_withholds_the_competing_rule_text_too, test_mcp_allow_rules.py::test_a_name_outside_the_shareable_rule_is_withheld -->

### Claude Code deny rules that block a whole tool
Tests: [test_claude_deny.py](../tests/see_what_claude_code_does_without_asking/test_claude_deny.py)

- When my user file, or the same file, denies Bash, I see that it stays blocked despite an allow or ask rule. <!-- test_claude_deny.py::test_a_whole_tool_bash_deny_leads_the_allowance_finding_with_the_block, test_claude_deny.py::test_removing_the_allowance_keeps_the_block_without_a_gap, test_claude_deny.py::test_a_same_file_ask_does_not_offer_approval_for_blocked_bash, test_claude_deny.py::test_a_user_bash_deny_blocks_a_project_allowance -->
- A blocked Bash rule still gets its credential warning and pattern fix. <!-- test_claude_deny.py::test_a_whole_bash_deny_keeps_the_literal_colon_explanation_and_pattern_edit, test_claude_deny.py::test_a_possible_credential_stays_named_when_bash_is_blocked -->
- Denying WebFetch blocks it, but allowing `WebFetch(domain:*)` still warns that it adds every host to the sandbox allowlist. <!-- test_claude_deny.py::test_a_deny_rule_for_another_tool_leaves_the_bash_allowance_unchanged, test_claude_deny.py::test_a_tool_wide_webfetch_deny_preserves_the_wildcard_sandbox_warning -->
- Denying WebFetch leaves my every-command Bash finding unchanged, and denying Bash leaves my `WebFetch(domain:*)` finding unchanged. <!-- test_claude_deny.py::test_a_deny_rule_for_another_tool_leaves_the_bash_allowance_unchanged, test_claude_deny.py::test_a_bash_deny_in_the_other_file_leaves_a_webfetch_allowance_unchanged -->

### Claude Code deny rules that cover only some commands or addresses
Tests: [test_claude_deny.py](../tests/see_what_claude_code_does_without_asking/test_claude_deny.py)

- A scoped Bash deny is named by position, and I still see what my broad approval allows. <!-- test_claude_deny.py::test_a_scoped_bash_deny_names_its_position_and_what_the_allowance_still_covers -->
- When the same narrow rule is allowed and denied, I'm told to check the overlap, which stay-safe leaves unchecked. <!-- test_claude_deny.py::test_scoped_deny_advice_leaves_narrow_allowance_overlap_unchecked, test_claude_deny.py::test_scoped_rules_do_not_promise_that_other_calls_are_allowed -->
- Deny rules stay-safe can't read, such as an unsupported WebFetch specifier, are listed under Not checked. <!-- test_claude_deny.py::test_empty_or_padded_bash_denies_leave_command_coverage_unchecked, test_claude_deny.py::test_only_recognized_webfetch_deny_specifiers_are_called_blocks -->

### A Claude Code Bash deny rule beside sandbox auto-approval
Tests: [test_claude_deny.py](../tests/see_what_claude_code_does_without_asking/test_claude_deny.py)

- When one file allows Bash and denies all of it, the advice says to keep the deny. The mode advice says Bash stays blocked, even when the project file denies all of it. <!-- test_claude_deny.py::test_a_whole_bash_deny_takes_precedence_over_sandbox_approval_advice, test_claude_deny.py::test_changing_permission_mode_leaves_the_same_file_whole_bash_deny_in_place, test_claude_deny.py::test_a_project_bash_deny_blocks_the_mode_advice_and_leaves_the_user_allowance -->
- A scoped deny, another tool's deny, or a deny in a separately selected file leaves the warning and mode advice in place. <!-- test_claude_deny.py::test_without_a_project_whole_bash_deny_the_sandbox_warning_stays, test_claude_deny.py::test_a_whole_bash_deny_in_one_selected_snapshot_does_not_change_another_mode_finding -->
- With an invalid `sandbox` value, I still see a Bash deny in the other file. A deny in the same file leaves the result uncertain. <!-- test_claude_deny.py::test_an_invalid_sandbox_keeps_the_other_files_bash_deny_visible, test_claude_deny.py::test_a_deny_in_the_file_with_the_invalid_sandbox_leaves_the_result_uncertain -->

### Whether Claude Code in auto mode could push or open pull requests
Tests: [test_pushes.py](../tests/see_what_claude_code_does_without_asking/test_pushes.py)

- In auto mode, including the built-in default, I see that Claude can push to my default branch, with the sandbox on or off. <!-- test_pushes.py::test_selected_auto_mode_warns_in_all_five_formats, test_pushes.py::test_discovered_auto_mode_shows_the_push_finding, test_pushes.py::test_built_in_auto_mode_warns, test_pushes.py::test_the_sandbox_does_not_hide_the_warning, test_pushes.py::test_a_file_with_no_mode_names_the_mode_and_the_sandbox_findings_keep_the_sandbox -->
- I see that a classifier can approve merges and releases without asking me. <!-- test_pushes.py::test_auto_mode_shows_the_release_decision_and_ask_rule_in_each_format, test_pushes.py::test_push_and_release_title_and_body_in_markdown, test_pushes.py::test_merge_ask_rule_keeps_the_release_decision_in_the_combined_finding -->
- Ask or deny rules that cover pushes, opening and merging pull requests, and releases, or all of Bash, clear the warning, including rules in my project file. <!-- test_pushes.py::test_a_covering_ask_or_deny_rule_clears_the_warning, test_pushes.py::test_a_trailing_star_without_a_space_covers_commands_that_start_with_its_text, test_pushes.py::test_discovery_combines_push_rules_across_files, test_pushes.py::test_covering_ask_or_deny_rules_clear_the_release_warning, test_pushes.py::test_release_rule_is_recognized_without_a_cloud_push_note -->
- With some actions covered, the advice names the ones still open. <!-- test_pushes.py::test_release_only_finding_omits_push_and_pull_request_history, test_pushes.py::test_one_covered_command_leaves_advice_for_the_other, test_pushes.py::test_a_trailing_star_without_a_space_covers_commands_that_start_with_its_text, test_pushes.py::test_github_ask_limit_names_only_uncovered_actions_once, test_pushes.py::test_push_and_pull_request_rules_leave_only_release_explanation_and_advice -->
- A narrower or rewritten rule, such as `Bash(git push --force*)`, leaves the warning. <!-- test_pushes.py::test_narrow_or_rewritten_push_rules_leave_the_warning_and_stay_private, test_pushes.py::test_a_trailing_star_after_other_text_leaves_the_warning, test_pushes.py::test_narrow_or_unrelated_rules_leave_the_release_warning -->
- Another mode or disabled auto mode gives no push warning. <!-- test_pushes.py::test_disabled_auto_and_other_modes_give_no_warning -->
- Even after ask rules clear the warning, I see the reported background exception to them. <!-- test_pushes.py::test_discovered_auto_grouped_bash_advice_qualifies_prompts, test_pushes.py::test_auto_bash_asks_have_one_background_exception_even_without_a_finding -->
- If I let Claude push feature branches, I see which rules are missing, what the rules can't limit, and a release warning until a rule covers releases. <!-- test_pushes.py::test_feature_pushes_list_only_missing_parts, test_pushes.py::test_feature_pushes_keep_release_and_web_findings_in_each_format, test_pushes.py::test_feature_pushes_combine_discovery_but_keep_selected_files_independent -->
- With push or pull request advice, or complete feature-branch rules, I get a link to a read-only GitHub branch check. The scan itself starts no process and contacts no network. <!-- test_pushes.py::test_github_branch_check_prefers_push_advice_then_setup_once_in_each_format, test_pushes.py::test_github_branch_check_reaches_the_read_only_command, test_pushes.py::test_github_branch_check_is_text_without_process_or_network_access -->
- With managed-only permission rules, the advice points to my administrator and my local rules get no credit. <!-- test_pushes.py::test_managed_push_advice_replaces_local_edits_in_opening_and_exports, test_pushes.py::test_feature_pushes_respect_mode_whole_push_and_managed_only_policy -->

### Whether Claude Code in auto mode could merge pull requests or change shared records through MCP
Tests: [test_shared_writes.py](../tests/see_what_claude_code_does_without_asking/test_shared_writes.py), [test_pushes.py](../tests/see_what_claude_code_does_without_asking/test_pushes.py)

- In auto mode, I see that the classifier can approve a merge without asking me, and the ask rule that changes that. <!-- test_shared_writes.py::test_uncovered_merge_names_the_classifier_and_the_ask_rule, test_shared_writes.py::test_merge_as_the_only_uncovered_push_or_pr_command_cites_the_deploy_incident, test_shared_writes.py::test_merge_title_qualifies_only_the_classifier_gated_action -->
- A covering ask or deny rule removes the merge advice. With the feature-branch rules complete, Setup shows the deny when I set both. <!-- test_pushes.py::test_feature_pushes_show_deny_before_ask_and_keep_creation_separate, test_shared_writes.py::test_recognized_ask_or_deny_removes_merge_advice -->
- With the feature-branch rules complete, Setup names the branches and the merge decision. <!-- test_pushes.py::test_feature_pushes_name_the_branch_and_merge_decision -->
- Copying the printed rules into `permissions.ask` clears the push finding, with or without MCP servers. <!-- test_shared_writes.py::test_printed_bash_ask_rules_clear_the_finding_with_or_without_servers -->
- In auto mode with MCP servers, I get one example of an ask rule for an exact tool. Adding it leaves the auto-mode gap and the tip in place. <!-- test_shared_writes.py::test_auto_mode_mcp_setup_names_an_exact_tool_ask_once, test_shared_writes.py::test_copying_the_mcp_ask_example_preserves_existing_gaps_and_setup_tip -->

### Where Claude Code cloud sessions apply hooks and permission rules
Tests: [test_cloud_push_rules.py](../tests/see_what_claude_code_does_without_asking/test_cloud_push_rules.py)

- When my project settings hold hooks, ask rules or deny rules, I see that project cloud threads skip them. With push or pull request rules stay-safe recognizes, I also see what limits those there. <!-- test_cloud_push_rules.py::test_discovered_project_rules_explain_cloud_thread_limits_once_in_each_report, test_cloud_push_rules.py::test_discovered_project_hooks_put_the_cloud_note_only_in_the_first_hook_finding, test_cloud_push_rules.py::test_discovered_project_worm_hook_puts_the_cloud_note_in_the_finding, test_cloud_push_rules.py::test_discovered_project_deny_puts_the_cloud_note_under_not_checked, test_cloud_push_rules.py::test_discovered_project_hooks_and_rules_put_the_cloud_note_under_not_checked, test_cloud_push_rules.py::test_recognized_project_rules_keep_the_cloud_note_in_the_first_hook_finding -->
- When `~/.claude/settings.json` holds ask or deny rules stay-safe recognizes for pushes or pull requests, I see one cloud note, and it stays after those rules clear the push finding. <!-- test_cloud_push_rules.py::test_discovered_user_rules_explain_cloud_limits_once_in_each_report, test_cloud_push_rules.py::test_recognized_user_push_rule_keeps_the_cloud_note_with_the_unrecognized_rule, test_cloud_push_rules.py::test_mcp_ask_rules_leave_cloud_limits_in_user_setup_after_the_push_finding_clears -->
- Unrelated user rules, private local settings and files I select get no cloud note of their own. <!-- test_cloud_push_rules.py::test_unrelated_user_and_unread_or_selected_rules_leave_out_their_cloud_notes -->

### Whether Claude Code in auto mode could delete files without asking
Tests: [test_deletes.py](../tests/see_what_claude_code_does_without_asking/test_deletes.py)

- In auto mode, including the built-in default, I see that Claude can delete files without asking, with the sandbox on or off, and the `Bash(rm *)` ask rule to add. <!-- test_deletes.py::test_auto_mode_warns_and_shows_the_ask_rule_in_each_format, test_deletes.py::test_discovered_auto_mode_warns_and_cites_the_incidents, test_deletes.py::test_omitted_modes_show_the_warning -->
- A covering ask or deny rule clears the warning, and a narrower one leaves it. <!-- test_deletes.py::test_covering_ask_or_deny_rules_clear_the_warning, test_deletes.py::test_narrow_and_unrelated_rules_leave_the_warning_and_stay_private -->
- Bypass, default and disabled auto mode give no delete warning. <!-- test_deletes.py::test_other_modes_and_disabled_auto_give_no_warning -->

### Whether Claude Code in auto mode could install plugins and add marketplaces
Tests: [test_plugin_installs.py](../tests/see_what_claude_code_does_without_asking/test_plugin_installs.py)

- In auto mode, I see that the classifier can approve plugin installs, and the ask rule that changes that. <!-- test_plugin_installs.py::test_auto_mode_shows_the_plugin_decision_and_ask_rule_in_each_format -->
- The warning clears when ask or deny rules cover both `claude plugin` and `claude plugins`, and stays when they cover one. <!-- test_plugin_installs.py::test_covering_ask_and_deny_rules_clear_the_plugin_finding, test_plugin_installs.py::test_a_narrow_ask_or_covering_allow_rule_leaves_the_plugin_finding -->
- Default mode gives no warning, and neither does a required sandbox with unsandboxed retries off. <!-- test_plugin_installs.py::test_default_mode_does_not_warn_about_plugin_installs, test_plugin_installs.py::test_auto_mode_plugin_finding_clears_when_unsandboxed_retries_are_off -->

### Whether Claude Code can rewrite my global instructions without asking
Tests: [test_global_instructions.py](../tests/see_what_claude_code_does_without_asking/test_global_instructions.py), [test_global_instruction_state.py](../tests/see_what_claude_code_does_without_asking/test_global_instruction_state.py)

- In auto or bypass mode, including built-in auto, I see that Claude can rewrite my global instructions and how to make it ask. <!-- test_global_instructions.py::test_modes_report_global_instructions_and_ask_advice_in_markdown_and_json, test_global_instructions.py::test_unset_mode_warns_about_built_in_auto_in_discovery_and_selected_snapshots, test_global_instructions.py::test_global_instructions_as_the_only_mode_finding_names_the_absent_mode, test_global_instructions.py::test_an_ignored_project_auto_request_keeps_the_user_mode -->
- Choosing `default`, `acceptEdits` or `plan` gives no warning, and neither does a bypass setting when bypass mode is disabled. <!-- test_global_instructions.py::test_default_accept_edits_and_plan_leave_the_warning_out, test_global_instructions.py::test_disabled_bypass_leaves_the_warning_out -->
- An ask or deny rule such as `Edit(~/.claude/CLAUDE.md)` clears it, including one in my project file. `Edit(./CLAUDE.md)` doesn't. <!-- test_global_instructions.py::test_covering_edit_ask_or_deny_rules_clear_the_warning, test_global_instructions.py::test_discovered_project_rule_clears_user_mode_but_a_separate_snapshot_does_not, test_global_instructions.py::test_recognized_global_instructions_rule_leaves_only_the_auto_mode_gap -->
- With `CLAUDE_CONFIG_DIR` set, it takes a whole `Edit` ask or deny rule to clear it. The advice to add the ask rule says it prompts before every file edit. <!-- test_global_instructions.py::test_custom_directory_snapshot_explains_the_scope_of_the_edit_ask, test_global_instructions.py::test_a_custom_config_directory_requires_a_whole_edit_rule -->
- When that rule clears it, I see whether the Edit tool asks or is blocked on global instructions, or that a hook, unread plugin hooks, a settings file that may not load or a permission mode outside those stay-safe reads leave the answer undetermined and what to check. This shows on the short screen, naming the file when I select several, and at the rule's file in the full report, with Bash and other warnings kept separate. A spelling stay-safe can't place keeps the warning and is listed under Not checked, and so does my own rule under a managed-only rules policy. <!-- test_global_instruction_state.py::test_auto_rules_show_whether_the_edit_tool_asks_or_is_blocked_on_both_screens, test_global_instruction_state.py::test_an_explicit_ask_still_says_you_decide_in_bypass_mode, test_global_instruction_state.py::test_a_hook_that_receives_edit_leaves_the_answer_unknown_with_its_check, test_global_instruction_state.py::test_each_route_closes_on_its_own_and_an_unplaced_spelling_keeps_the_warning, test_global_instruction_state.py::test_applying_the_printed_advice_to_a_copy_shows_the_state_on_rescan, test_global_instruction_state.py::test_a_discovered_project_rule_shows_the_state_but_a_separate_snapshot_keeps_the_warning, test_global_instruction_state.py::test_a_custom_config_directory_shows_the_state_for_a_whole_edit_rule_only, test_global_instruction_state.py::test_the_state_appears_once_in_each_export_and_adds_no_sarif_result, test_global_instruction_state.py::test_screens_keep_the_count_three_actions_and_overflow_at_24_by_80, test_global_instruction_state.py::test_contrasting_selected_files_name_their_file_on_the_short_screen, test_global_instruction_state.py::test_unread_plugin_hooks_leave_the_ask_state_open_and_a_deny_still_blocks, test_global_instruction_state.py::test_a_rule_in_a_file_that_may_not_load_leaves_the_state_undetermined, test_global_instruction_state.py::test_modes_outside_the_shared_list_give_no_definite_state, test_global_instruction_state.py::test_a_managed_lock_keeps_the_warning_and_gives_no_state_for_ordinary_rules -->

### Whether Claude Code in auto mode could stop other programs
Tests: [test_processes.py](../tests/see_what_claude_code_does_without_asking/test_processes.py)

- In auto mode with the sandbox off, or with retries outside it allowed, I see that Claude could stop my programs or end my desktop session. <!-- test_processes.py::test_auto_mode_warns_about_other_programs_and_shows_both_edits_and_limits, test_processes.py::test_only_auto_with_a_way_outside_the_sandbox_warns_and_disabled_auto_stays_unchecked -->
- Ask or deny rules covering `kill`, `pkill` and `killall`, or all of Bash, clear the warning. With some missing, I see which to add. <!-- test_processes.py::test_plain_kill_ask_only_for_uncovered_prefixes_in_process_advice, test_processes.py::test_ask_or_deny_leaves_only_the_other_edit, test_processes.py::test_a_trailing_star_without_a_space_covers_the_command_it_starts, test_processes.py::test_only_plain_kill_needs_review_in_all_five_formats, test_processes.py::test_all_three_commands_or_all_bash_covered_clears_only_the_process_warning_unless_bash_is_denied, test_processes.py::test_discovery_combines_rules_but_separate_snapshots_keep_their_own_advice -->
- I see that these rules can't see commands inside scripts. <!-- test_processes.py::test_auto_mode_warns_about_other_programs_and_shows_both_edits_and_limits -->

### Messages from another Claude Code session and my Bash allow rules
Tests: [test_peer_messages.py](../tests/see_what_claude_code_does_without_asking/test_peer_messages.py)

- In auto mode, with `crossSessionInbound` set to `accept` or unset, I see which narrow Bash approvals a message from another session could use. <!-- test_peer_messages.py::test_peer_warning_counts_only_eligible_rules_even_for_conditional_auto, test_peer_messages.py::test_accept_or_unset_warns_in_all_five_formats, test_peer_messages.py::test_project_allow_rules_count_and_are_named_by_file, test_peer_messages.py::test_built_in_auto_mode_warns_and_other_modes_or_disabled_auto_do_not, test_peer_messages.py::test_a_file_with_no_mode_names_the_mode -->
- `hold` or `refuse` clears the warning. With `autoMode.classifyAllShell` set to `true` in my user settings, the warning stays and says the classifier checks those commands. An unrecognized inbound value also clears it, but I see that versions before 2.1.248 still deliver messages. <!-- test_peer_messages.py::test_refuse_hold_or_unrecognized_clears_it_and_classify_all_shell_hands_it_to_the_classifier, test_peer_messages.py::test_my_story_adding_classify_all_shell_to_user_settings_hands_it_to_the_classifier, test_peer_messages.py::test_discovery_reads_inbound_from_every_file_and_classify_all_shell_only_from_user_settings -->
- With a private Bash approval, What to change tells me how to refuse messages, and the finding suggests shell classification when it is unset. <!-- test_peer_messages.py::test_private_approval_summary_stops_messages_and_the_finding_offers_classification_when_unset -->
- Blanket Bash approvals and interpreter approvals that Auto drops give no peer warning on their own. <!-- test_peer_messages.py::test_peer_warning_counts_only_eligible_rules_even_for_conditional_auto, test_peer_messages.py::test_auto_peer_warning_distinguishes_dropped_interpreters, test_peer_messages.py::test_only_broad_bash_allow_rules_or_a_bash_deny_give_no_warning -->

### Messages from another Claude Code session and my PowerShell allow rules
Tests: [test_powershell_rules.py](../tests/see_what_claude_code_does_without_asking/test_powershell_rules.py)

- Narrow PowerShell approvals count the same way and are named together with my Bash ones. <!-- test_powershell_rules.py::test_narrow_powershell_rule_warns_user_classify_all_shell_classifies_it_and_refuse_clears_it, test_powershell_rules.py::test_bash_and_powershell_rules_are_named_together -->
- Broad PowerShell approvals alone give no peer-message warning, and denying Bash leaves the PowerShell warning in place. <!-- test_powershell_rules.py::test_only_broad_powershell_rules_give_no_warning, test_powershell_rules.py::test_a_whole_bash_deny_clears_bash_rules_but_not_powershell_rules -->
- Not checked says my narrow PowerShell rules were read just for this warning, and lists those of unclear scope. <!-- test_powershell_rules.py::test_powershell_rules_of_unknown_scope_are_named_as_not_checked_and_not_warned_about, test_powershell_rules.py::test_not_checked_note_says_powershell_rules_were_read_only_for_the_peer_warning -->

### Claude Code `autoMode` lists, such as an `/auto-mode-setup` draft
Tests: [test_auto_mode_setup.py](../tests/see_what_claude_code_does_without_asking/test_auto_mode_setup.py)

- When an `autoMode` list in my user settings leaves out `"$defaults"`, I see that it replaces Claude Code's built-in list. For `soft_deny` or `hard_deny`, I see that the built-in blocks are gone. For a file I select, the report says this applies if it is my user settings or passed with `--settings`. <!-- test_auto_mode_setup.py::test_the_setup_draft_in_user_settings_shows_each_item_and_the_fix_clears_them, test_auto_mode_setup.py::test_defaults_beside_another_slot_gives_no_list_or_trust_item, test_auto_mode_setup.py::test_deny_lists_without_defaults_say_the_built_in_blocks_are_gone, test_auto_mode_setup.py::test_list_notes_state_the_effect_for_user_settings_and_qualify_it_for_a_selected_file -->
- In my user settings, `autoMode.environment` entries that start with Trusted repo or Source control are shown as trusted in every project. For a file I select, that depends on it being my user settings. <!-- test_auto_mode_setup.py::test_the_setup_draft_in_user_settings_shows_each_item_and_the_fix_clears_them, test_auto_mode_setup.py::test_slot_labels_match_only_at_the_start_of_user_level_environment_entries -->
- An `autoMode` block in my project settings is reported as having no effect. <!-- test_auto_mode_setup.py::test_auto_mode_only_in_project_settings_has_no_effect_and_nothing_else -->
- With auto mode disabled, the lists give no push warning. <!-- test_auto_mode_setup.py::test_disabled_auto_mode_stays_not_checked_and_has_no_push_warning -->

### Claude Code continuing a task after a usage limit (`autoContinueAtUsageLimit`)
Tests: [test_auto_continue.py](../tests/see_what_claude_code_does_without_asking/test_auto_continue.py)

- When my user settings turn it on, or neither file sets it, the report says Claude Code can continue a task after a usage limit resets on a claude.ai subscription. It isn't a finding. <!-- test_auto_continue.py::test_a_user_file_that_leaves_the_key_out_shows_the_line_when_the_project_does_not_set_it, test_auto_continue.py::test_a_project_read_allowance_moves_default_continuation_advice_out_of_setup, test_auto_continue.py::test_a_user_file_that_sets_true_shows_the_line_even_when_the_project_sets_the_key, test_auto_continue.py::test_the_line_is_never_counted_as_a_finding -->
- `false` in my user file removes the line, and so does a project value when my user file sets none. <!-- test_auto_continue.py::test_a_user_file_that_sets_false_shows_no_line, test_auto_continue.py::test_a_project_file_that_sets_the_key_turns_the_line_off_when_the_user_file_leaves_it_out -->
- I see how to stop automatic continuation once, beside spending advice or after findings for my saved allowance, with just the value in setup. <!-- test_auto_continue.py::test_full_report_puts_the_reset_and_opt_out_after_spending_or_allowance_findings, test_auto_continue.py::test_a_project_read_allowance_moves_default_continuation_advice_out_of_setup, test_auto_continue.py::test_no_reminder_without_advice_or_a_positive_continuation_result -->

### Push instructions in Claude Code instruction files
Tests: [test_push_instructions.py](../tests/see_what_claude_code_does_without_asking/test_push_instructions.py)

- When an instruction file such as `CLAUDE.md` or `AGENTS.md` tells Claude not to push or to ask first, and I have no rule for it, I see a finding with the ask rule to add. <!-- test_push_instructions.py::test_push_prerequisites_distinguish_permission_from_tests, test_push_instructions.py::test_finding_names_the_file_the_kind_and_the_ask_rule_in_every_format, test_push_instructions.py::test_the_command_reports_it_beside_other_findings, test_push_instructions.py::test_each_project_instruction_file_is_read, test_push_instructions.py::test_a_scan_from_home_keeps_the_existing_push_finding, test_push_instructions.py::test_recognized_wordings_name_the_kind, test_push_instructions.py::test_push_or_merge_gets_the_push_finding, test_push_instructions.py::test_no_git_push_and_no_force_pushes_get_their_respective_findings, test_push_instructions.py::test_a_push_instruction_after_an_if_clause_keeps_the_finding, test_push_instructions.py::test_a_file_with_both_instruction_kinds_is_named_as_not_to_push, test_push_instructions.py::test_an_instruction_lead_in_before_to_keeps_the_finding, test_push_instructions.py::test_an_agent_subject_or_adverb_before_the_negation_keeps_the_finding, test_push_instructions.py::test_an_opening_phrase_before_the_negation_keeps_the_finding -->
- Text that mentions pushing without forbidding it, such as "Don't worry if you can't push", gives no finding. <!-- test_push_instructions.py::test_push_or_email_notifications_gives_no_finding, test_push_instructions.py::test_no_git_push_access_is_a_description_and_gives_no_finding, test_push_instructions.py::test_a_negation_in_an_if_clause_gives_no_push_finding, test_push_instructions.py::test_other_text_gives_no_finding_and_the_scope_names_other_instructions -->
- A condition about tests or checks alone, such as "Don't push until CI is green", gives no finding. <!-- test_push_instructions.py::test_push_prerequisites_distinguish_permission_from_tests, test_push_instructions.py::test_combined_opening_counts_only_the_permission_condition -->
- An ask or deny rule covering `git push` or all of Bash clears the finding. An allow rule or a narrower rule leaves it. <!-- test_push_instructions.py::test_a_covering_ask_or_deny_rule_clears_the_finding, test_push_instructions.py::test_narrow_rules_and_allow_rules_leave_the_finding, test_push_instructions.py::test_a_trailing_star_without_a_space_clears_the_finding_and_the_push_advice -->
- For a rule stay-safe doesn't recognize, the finding says it recognized no covering rule. <!-- test_push_instructions.py::test_an_unrecognized_ask_rule_gets_the_qualified_wording -->
- An instruction file with a UTF-16 byte order mark is listed under Not checked, with a note that Claude Code may miss its instructions. Saving it as UTF-8 clears that. <!-- test_push_instructions.py::test_utf16_instruction_gap_advises_saving_as_utf8_and_clears_after_resaving, test_push_instructions.py::test_utf16_instruction_import_gap_gives_the_same_attributed_advice, test_push_instructions.py::test_two_utf16_instruction_gaps_share_one_attributed_repair_in_markdown -->

### Confirmation instructions in Claude Code instruction files
Tests: [test_confirmation_instructions.py](../tests/see_what_claude_code_does_without_asking/test_confirmation_instructions.py)

- When I tell Claude to check with me before committing or approving a pull request, I see the instruction file and the ask rule to add. <!-- test_confirmation_instructions.py::test_command_warning_names_the_instruction_and_ask_rule_in_every_format, test_confirmation_instructions.py::test_explicit_confirmation_conditions_keep_the_command_warning, test_confirmation_instructions.py::test_the_command_reports_the_new_findings_beside_the_push_finding -->
- When I tell Claude to wait for confirmation and my auto, `acceptEdits` or bypass mode skips prompts, I see which Bash or Edit ask rules are missing. A bypass request in the project file alone gives no wait finding. <!-- test_confirmation_instructions.py::test_an_instruction_to_wait_gets_a_warning_in_modes_that_skip_prompts, test_confirmation_instructions.py::test_unset_mode_warns_conditionally_for_built_in_auto, test_confirmation_instructions.py::test_a_project_mode_takes_precedence_for_terminal_sessions, test_confirmation_instructions.py::test_project_auto_uses_the_built_in_mode_and_project_bypass_does_not -->
- Covering ask or deny rules clear these findings; the wait finding needs both Bash and Edit covered. Narrower rules leave them. <!-- test_confirmation_instructions.py::test_covering_ask_or_deny_rule_clears_the_command_warning, test_confirmation_instructions.py::test_allow_and_narrow_rules_leave_the_command_warning, test_confirmation_instructions.py::test_whole_tool_rules_clear_the_wait_warning_when_bash_and_edits_are_covered -->
- With default, plan or dontAsk in my user settings and no project mode, I see no wait finding. It also stays out when unread local settings leave the built-in mode uncertain. <!-- test_confirmation_instructions.py::test_disabled_modes_or_unread_local_settings_do_not_get_a_warning, test_confirmation_instructions.py::test_the_wait_instruction_gets_no_warning_in_default_plan_or_dontask_mode -->
- Asking Claude to pass tests, clarify or explain gives no finding. <!-- test_confirmation_instructions.py::test_conditions_about_tests_do_not_count_as_requests_for_confirmation, test_confirmation_instructions.py::test_asking_for_clarification_or_explanation_gets_no_warning -->

### `.env` instructions in Claude Code instruction files
Tests: [test_env_instructions.py](../tests/see_what_claude_code_does_without_asking/test_env_instructions.py)

- When an instruction file tells Claude not to read `.env` and my settings don't fully block it, I see which block to add. <!-- test_env_instructions.py::test_finding_names_the_file_and_both_settings_to_add_in_every_format, test_env_instructions.py::test_each_project_instruction_file_is_read, test_env_instructions.py::test_recognized_wordings_give_a_finding, test_env_instructions.py::test_an_instruction_lead_in_before_to_keeps_the_finding, test_env_instructions.py::test_an_agent_subject_or_adverb_before_the_negation_keeps_the_finding, test_env_instructions.py::test_an_opening_phrase_before_the_negation_keeps_the_finding, test_env_instructions.py::test_push_and_env_instructions_get_separate_findings, test_env_instructions.py::test_the_command_reports_it_beside_other_findings -->
- A project `Read(**/.env)` deny rule clears the finding while the sandbox's file limits enforce it. So does another covering `Read` deny rule plus a sandbox block on this project's `.env` files. With one part, I see what can still read them. <!-- test_env_instructions.py::test_project_read_rule_clears_only_the_enforced_instruction_in_each_format, test_env_instructions.py::test_a_covering_read_deny_rule_without_a_sandbox_block_is_partly_enforced, test_env_instructions.py::test_a_covering_read_deny_rule_and_a_sandbox_block_clear_the_finding, test_env_instructions.py::test_a_sandbox_block_without_a_read_deny_rule_is_partly_enforced, test_env_instructions.py::test_a_sandbox_without_a_working_project_block_does_not_count -->
- Without a sandbox block, an ask rule, an allow rule or a narrower deny counts as no enforcement. <!-- test_env_instructions.py::test_narrow_ask_and_allow_read_rules_leave_it_unenforced -->
- With unread settings or an unclear `allowRead`, the finding says stay-safe couldn't confirm the block. <!-- test_env_instructions.py::test_settings_stay_safe_did_not_read_give_a_finding_that_names_them, test_env_instructions.py::test_a_malformed_allow_read_list_keeps_the_instruction_warning_with_a_covering_read_deny, test_env_instructions.py::test_a_project_deny_with_uncertain_allow_read_keeps_the_instruction_warning -->
- When an `allowRead` entry re-opens the block, the advice points to `allowRead`. <!-- test_env_instructions.py::test_an_allow_read_entry_that_reopens_the_block_gets_advice_about_allow_read -->
- An instruction that names just `.env.local`, `.env.*` or `../.env` gives no finding. <!-- test_env_instructions.py::test_other_text_gives_no_finding_and_the_scope_names_both_instructions -->

### Folder edit instructions in Claude Code instruction files
Tests: [test_edit_instructions.py](../tests/see_what_claude_code_does_without_asking/test_edit_instructions.py)

- When an instruction file tells Claude not to edit a file, I see the exact `Edit` and `denyWrite` entries to add. For a folder alone, I fill in its name. <!-- test_edit_instructions.py::test_file_alone_has_exact_deny_advice, test_edit_instructions.py::test_mixed_list_names_both_paths_in_every_format, test_edit_instructions.py::test_prose_list_items_leave_only_explicit_paths, test_edit_instructions.py::test_leading_underscores_survive_advice_and_matching, test_edit_instructions.py::test_quotes_in_other_paragraphs_leave_a_folder_instruction_visible, test_edit_instructions.py::test_finding_names_the_file_and_both_settings_to_add_in_every_format, test_edit_instructions.py::test_recognized_wordings_give_a_finding -->
- The finding clears when an `Edit` deny rule and a project `denyWrite` entry cover the folder, the sandbox and its file limits are on, and `sandbox.allowUnsandboxedCommands` is `false`. <!-- test_edit_instructions.py::test_an_edit_deny_rule_and_a_deny_write_entry_clear_the_finding -->
- With just the `Edit` deny rule or a working sandbox block, I see what can still write there, such as Bash or Claude's file tools. <!-- test_edit_instructions.py::test_an_edit_deny_rule_with_the_sandbox_off_is_partly_enforced_because_bash_can_still_write, test_edit_instructions.py::test_an_edit_deny_rule_with_the_sandbox_on_and_no_deny_write_entry_is_partly_enforced, test_edit_instructions.py::test_edit_instruction_and_file_hook_both_require_unsandboxed_retries_off, test_edit_instructions.py::test_a_deny_write_entry_without_an_edit_deny_rule_is_partly_enforced, test_edit_instructions.py::test_a_deny_write_entry_with_default_retries_and_no_edit_rule_is_partly_enforced -->
- Ask or allow rules, `Edit(tests)`, a malformed `denyWrite`, or sandbox file limits turned off don't count as a block. <!-- test_edit_instructions.py::test_a_non_list_deny_write_does_not_block_edits_but_a_list_does, test_edit_instructions.py::test_rules_and_entries_that_miss_the_folder_leave_it_unenforced, test_edit_instructions.py::test_a_sandbox_with_its_filesystem_layer_off_does_not_count -->
- When some of the named paths are protected, I see the missing settings for the rest. <!-- test_edit_instructions.py::test_partial_protection_recommends_only_missing_paths_with_matching_case, test_edit_instructions.py::test_a_sentence_naming_two_folders_checks_each_one -->
- Quoted examples, abbreviations and version numbers aren't treated as paths to protect. <!-- test_edit_instructions.py::test_abbreviations_and_versions_are_not_deny_targets, test_edit_instructions.py::test_quoted_and_fenced_examples_stay_out_of_edit_findings -->
- In Markdown, several instructions share one set of sandbox steps. Long lists point to the JSON report. <!-- test_edit_instructions.py::test_two_files_share_sandbox_setup_and_keep_separate_edit_advice, test_edit_instructions.py::test_two_long_edit_lists_share_one_json_command, test_edit_instructions.py::test_file_edit_markdown_fits_the_budget_and_keeps_exact_advice, test_edit_instructions.py::test_long_edit_lists_point_to_complete_json_and_keep_sarif_paths -->

### Delete instructions in Claude Code instruction files
Tests: [test_delete_instructions.py](../tests/see_what_claude_code_does_without_asking/test_delete_instructions.py)

- When an instruction file tells Claude not to delete outside the project and the sandbox is off, I'm told to turn it on. <!-- test_delete_instructions.py::test_with_the_sandbox_off_the_finding_says_to_turn_it_on_in_every_format, test_delete_instructions.py::test_recognized_wordings_give_a_finding -->
- With the sandbox on, the finding clears, unless an `allowWrite` path leaves it partly enforced or the sandbox's file limits are off. <!-- test_delete_instructions.py::test_an_allow_write_path_leaves_it_partly_enforced, test_delete_instructions.py::test_the_sandbox_on_without_allow_write_paths_clears_the_finding, test_delete_instructions.py::test_a_sandbox_with_its_filesystem_layer_off_does_not_count -->
- A malformed `allowWrite` keeps the warning. A malformed `denyWrite` is listed as a gap without one. <!-- test_delete_instructions.py::test_a_malformed_allow_write_preserves_the_warning_with_or_without_a_known_grant, test_delete_instructions.py::test_malformed_deny_write_does_not_create_a_deletion_warning -->

### Network instructions in Claude Code instruction files
Tests: [test_network_instructions.py](../tests/see_what_claude_code_does_without_asking/test_network_instructions.py)

- When an instruction file tells Claude not to use the network, I see the deny rules and sandbox setting to add. <!-- test_network_instructions.py::test_finding_names_the_file_and_both_settings_to_add_in_every_format, test_network_instructions.py::test_recognized_wordings_give_a_finding -->
- `WebFetch` and `WebSearch` deny rules with the sandbox on clear the finding. With one part missing, I see what can still reach the network. <!-- test_network_instructions.py::test_the_sandbox_without_web_tool_deny_rules_is_partly_enforced, test_network_instructions.py::test_web_tool_deny_rules_with_the_sandbox_off_are_partly_enforced, test_network_instructions.py::test_web_tool_deny_rules_and_the_sandbox_clear_the_finding -->
- An allowed domain leaves it partly enforced. With the sandbox off, ask rules or a deny for one domain don't count. <!-- test_network_instructions.py::test_an_allowed_domain_leaves_it_partly_enforced, test_network_instructions.py::test_ask_and_narrow_rules_do_not_count -->

### Database instructions in Claude Code instruction files
Tests: [test_database_instructions.py](../tests/see_what_claude_code_does_without_asking/test_database_instructions.py)

- When a project instruction restricts direct database changes, I see its file and the database tools checked. <!-- test_database_instructions.py::test_recognized_database_instructions_name_each_project_file, test_database_instructions.py::test_the_finding_names_the_tools_and_protects_instruction_text_in_every_format, test_database_instructions.py::test_the_command_reports_the_finding_with_success_status, test_database_instructions.py::test_general_scope_names_database_tools_with_and_without_a_recognized_rule -->
- A recognized ask or deny rule for a supported tool clears the finding, and telling Claude to run migrations gives none. <!-- test_database_instructions.py::test_migration_and_database_mentions_do_not_give_a_finding, test_database_instructions.py::test_only_recognized_ask_or_deny_rules_clear_the_finding -->
- With unread local settings, the finding says stay-safe couldn't confirm a rule. <!-- test_database_instructions.py::test_unread_settings_keep_the_finding_uncertain_and_name_the_file -->
- When stay-safe read no settings file, the report says so once instead of in each finding. <!-- test_database_instructions.py::test_push_and_database_findings_say_whether_settings_were_read -->

### Every instruction kind in Claude Code instruction files
Tests: [test_instruction_kinds.py](../tests/see_what_claude_code_does_without_asking/test_instruction_kinds.py)

- A file with several kinds of instruction gets a separate finding for each. Text that mentions a subject without forbidding it gets none. <!-- test_instruction_kinds.py::test_text_that_mentions_a_subject_without_forbidding_it_gives_no_finding, test_instruction_kinds.py::test_an_instruction_lead_in_before_to_keeps_each_new_kind, test_instruction_kinds.py::test_one_file_with_every_kind_gets_one_finding_for_each, test_instruction_kinds.py::test_the_command_reports_each_kind_beside_other_findings -->
- With unread local settings, the edit, delete and network findings say stay-safe couldn't confirm. <!-- test_instruction_kinds.py::test_unread_settings_leave_each_new_kind_unconfirmed -->

### Which modes my Claude Code release can start in
Tests: [test_launcher_modes.py](../tests/see_what_claude_code_does_without_asking/test_launcher_modes.py)

- On the release stay-safe found, I see whether my project file can select bypass, which sessions can qualify for built-in auto mode, and which starting mode applies to VS Code. <!-- test_launcher_modes.py::test_only_older_project_bypass_requests_get_the_user_lock_note, test_launcher_modes.py::test_project_bypass_uses_the_native_release_and_keeps_other_mode_sources, test_launcher_modes.py::test_built_in_startup_names_only_the_native_releases_eligibility_conditions, test_launcher_modes.py::test_missing_settings_and_project_mode_keep_the_native_startup_limits -->

### What to do: switching Claude Code out of auto or bypass mode
Tests: [test_claude_advice.py](../tests/see_what_claude_code_does_without_asking/test_claude_advice.py)

- Before I leave auto or bypass mode, I'm warned when sandboxed Bash could still skip prompts. In a normal scan, I see which file to check or change. <!-- test_claude_advice.py::test_switching_mode_explains_the_sandbox_approval_left_in_each_file, test_claude_advice.py::test_auto_mode_advice_identifies_bash_auto_approval_that_survives_the_edit, test_claude_advice.py::test_discovery_names_the_sandbox_setting_that_survives_a_bypass_mode_edit, test_claude_advice.py::test_auto_and_bypass_sandbox_advice_use_the_checked_files_in_json_and_markdown -->
- Advice for a project file that selects bypass names the Claude Code versions that can honor it and the user lock when it matters. <!-- test_claude_advice.py::test_project_bypass_with_a_user_lock_depends_on_loading_user_settings, test_claude_advice.py::test_a_managed_bypass_lock_keeps_the_user_only_note_out, test_claude_advice.py::test_project_bypass_advice_checks_the_version_and_applicable_mode_source, test_claude_advice.py::test_user_and_project_bypass_findings_share_the_version_boundary -->
- When a project requests bypass over my `plan` setting, I see that on versions ignoring it a new terminal session starts in Manual, and how to restore `plan`, unless local or managed settings could set the mode. <!-- test_claude_advice.py::test_project_bypass_advice_explains_manual_fallback_and_restoring_plan -->
- In a normal scan, when stay-safe can't read the shared project settings or sandbox value, the advice says so. <!-- test_claude_advice.py::test_an_uninspected_shared_file_changes_where_to_check_sandbox_approval_first, test_claude_advice.py::test_an_unreadable_project_sandbox_leaves_the_bash_approval_question_open -->
- For an auto-mode file I select, the edit applies if it is my user settings file. <!-- test_claude_advice.py::test_auto_mode_edit_is_conditional_on_user_settings -->

### Subagent and workflow usage in Claude Code
Tests: [test_subagents_and_workflows.py](../tests/see_what_claude_code_does_without_asking/test_subagents_and_workflows.py), [test_helper_decisions.py](../tests/see_what_claude_code_does_without_asking/test_helper_decisions.py)

- When local settings select Manual or Accept Edits or discovery reports the built-in auto default with no mode set, and no recognized blanket ask or deny applies to `Agent` or `Task`, I see how to request approval for subagent launches. The setup note appears once per matching snapshot in full Markdown, JSON and SARIF and stays off the first screen. Discovery combines applicable files. Files I select stay separate. <!-- test_helper_decisions.py::test_manual_launch_advice_is_one_full_setup_note_and_off_the_first_screen, test_helper_decisions.py::test_only_selected_local_manual_and_accept_edits_snapshots_without_blanket_rules_get_advice, test_helper_decisions.py::test_discovery_uses_the_highest_mode_and_rules_from_applicable_files, test_helper_decisions.py::test_managed_mode_and_managed_only_rules_decide_launch_advice, test_helper_decisions.py::test_discovery_shows_one_full_launch_note_for_builtin_auto_and_keeps_explicit_advice, test_helper_decisions.py::test_only_builtin_auto_gets_new_advice_across_launcher_versions, test_helper_decisions.py::test_discovery_withholds_new_advice_when_mode_inputs_are_invalid_or_unread, test_helper_decisions.py::test_builtin_auto_respects_managed_only_launch_rules -->
- In auto mode, I see how subagents and workflows can use my allowance and which controls I can set. <!-- test_subagents_and_workflows.py::test_auto_mode_explains_the_risk_and_controls_in_markdown_and_json -->
- Controls stay-safe recognizes as set replace those suggestions, with managed and project values taking priority over mine. <!-- test_subagents_and_workflows.py::test_workflow_switches_and_forced_model_pair_are_snapshot_local, test_subagents_and_workflows.py::test_managed_workflow_switch_overrides_a_user_choice, test_subagents_and_workflows.py::test_project_values_override_user_controls_per_key, test_subagents_and_workflows.py::test_each_selected_snapshot_reports_its_own_controls_in_markdown_and_json, test_subagents_and_workflows.py::test_discovery_reports_controls_from_the_other_settings_file_in_both_formats -->
- A file I select in Manual mode keeps its inspection gaps for these controls. <!-- test_subagents_and_workflows.py::test_manual_snapshot_does_not_lose_gaps_for_controls_outside_auto_guidance -->
- In auto mode, the full note shows who decides for subagents and for workflows and where to check Claude Code spending, without stating a limit. The first screen shows the same lines after its counts, not as actions, when they fit in 24 rows beside an unchanged edit. The first screen leaves them out when auto mode may not apply or a file may not load. They stay out where there is no auto-mode note. <!-- test_helper_decisions.py::test_the_four_auto_mode_files_show_their_answers_after_the_counts_and_keep_the_edit, test_helper_decisions.py::test_the_typical_auto_screen_keeps_its_edit_and_the_full_report_keeps_the_answers, test_helper_decisions.py::test_the_full_note_carries_the_same_answers_and_spending_check_in_every_format, test_helper_decisions.py::test_the_lines_stay_out_where_there_is_no_auto_mode_note, test_helper_decisions.py::test_the_first_screen_leaves_the_lines_out_when_auto_mode_may_not_apply, test_helper_decisions.py::test_the_first_screen_leaves_the_lines_out_when_the_mode_is_uncertain, test_helper_decisions.py::test_the_first_screen_leaves_the_lines_out_for_a_file_claude_may_skip -->
- When every file loads, a bare `Agent` or `Task` deny rule gives Blocked, and a bare ask rule without a matching hook gives You decide. A scoped rule alone leaves the subagent answer undetermined, and an allow rule alone gives Another AI decides. <!-- test_helper_decisions.py::test_each_agent_rule_spelling_gives_its_documented_subagent_answer -->
- When every file loads, the scan reports Blocked for a recognized disabling switch. `Workflow` rules leave the workflow answer undetermined, and turning workflows off leaves the subagent answer as it was. <!-- test_helper_decisions.py::test_only_a_workflow_switch_blocks_workflows_and_leaves_the_subagent_answer -->
- Selected auto-mode snapshots are evaluated separately. A discovery scan combines my user, project and managed files, and an unread file leaves the answers from the files read. When every file loads, with `allowManagedPermissionRulesOnly` my user `Agent` rules don't count and managed ones do. A workflow switch in a file that may not load leaves the workflow answer undetermined and names that file. So does an `Agent` or `Task` ask or deny rule there for subagents, unless a bare deny in a file that loads blocks them. <!-- test_helper_decisions.py::test_several_selected_files_keep_their_own_answers_and_one_spending_line, test_helper_decisions.py::test_managed_and_project_values_decide_the_answers_in_a_discovery_scan, test_helper_decisions.py::test_an_unread_project_file_keeps_the_answers_from_the_files_read, test_helper_decisions.py::test_managed_permission_rules_decide_the_subagent_answer, test_helper_decisions.py::test_a_rule_or_switch_only_in_a_file_that_may_not_load_leaves_its_answer_open, test_helper_decisions.py::test_a_workflow_switch_in_any_file_that_may_not_load_leaves_the_workflow_answer_open -->
- Beside Codex, the first screen keeps its edit within 24 by 80, and a Codex Goal token budget stays separate from the Claude Code spending check. <!-- test_helper_decisions.py::test_a_combined_scan_keeps_its_edit_and_the_codex_goal_budget_separate -->
- With a bare `Agent` ask rule or no `Agent` rule, a hook that could decide for `Agent` calls leaves the subagent answer undetermined. With a bare deny rule, the answer stays Blocked. <!-- test_helper_decisions.py::test_a_hook_that_could_decide_for_agent_calls_leaves_the_subagent_answer_open, test_helper_decisions.py::test_a_managed_hook_that_could_decide_for_agent_calls_leaves_the_subagent_answer_open -->

### A project that relies on prompts my bypass mode turns off
Tests: [test_project_reliance.py](../tests/see_what_claude_code_does_without_asking/test_project_reliance.py)

- When my user settings turn off prompts and I have no deny rules, ask rules or working `PreToolUse` hooks, I see that nothing in my user or project settings blocks or asks about commands. I'm told to change modes or use a container before trusting the project. <!-- test_project_reliance.py::test_the_issue_files_give_one_combined_statement_in_markdown_and_json -->
- I see that project allow rules don't limit Claude Code in bypass mode. <!-- test_project_reliance.py::test_the_issue_files_give_one_combined_statement_in_markdown_and_json, test_project_reliance.py::test_rows_follow_what_the_project_has -->
- Deny rules, ask rules and `PreToolUse` hooks are named as possible protection, with their coverage unchecked. <!-- test_project_reliance.py::test_a_deny_rule_ask_rule_or_pre_tool_hook_in_either_file_replaces_the_first_row, test_project_reliance.py::test_several_kinds_of_rule_are_named_together -->
- Hooks that are off, skipped, in the background or on `PostToolUse` don't count as protection. <!-- test_project_reliance.py::test_a_post_tool_use_hook_alone_leaves_nothing_that_blocks_or_asks, test_project_reliance.py::test_a_pre_tool_hook_turned_off_by_disable_all_hooks_is_not_named, test_project_reliance.py::test_bypass_keeps_the_program_warning_for_a_background_hook_and_its_synchronous_control, test_project_reliance.py::test_bypass_counts_a_working_pre_tool_hook_beside_a_skipped_one -->
- When a hook might not work, I see that its effect is unknown. <!-- test_project_reliance.py::test_a_known_rule_keeps_its_bypass_warning_beside_an_uncertain_hook, test_project_reliance.py::test_an_uncertain_pre_tool_hook_leaves_protection_unchecked -->
- In bypass mode with the bypass warning skipped in my user settings, I see that a server in `.mcp.json` can start without asking once I trust the folder. <!-- test_project_reliance.py::test_the_issue_files_give_one_combined_statement_in_markdown_and_json, test_project_reliance.py::test_skip_prompt_in_user_settings_is_read_and_listed -->
- That part stays out without `.mcp.json`, for a server I turned off, or without that user setting. <!-- test_project_reliance.py::test_rows_follow_what_the_project_has, test_project_reliance.py::test_a_rejected_server_is_not_said_to_start, test_project_reliance.py::test_without_skip_prompt_true_in_user_settings_servers_are_not_said_to_start_without_asking -->
- The statement stays out when I'm not in bypass mode, bypass is disabled, the project sets its own mode, or the project has neither settings nor `.mcp.json`. <!-- test_project_reliance.py::test_with_user_mode_default_the_statement_is_absent, test_project_reliance.py::test_with_no_project_settings_or_mcp_json_the_statement_is_absent, test_project_reliance.py::test_a_project_mode_removes_the_statement, test_project_reliance.py::test_disable_bypass_permissions_mode_in_either_file_removes_the_statement -->
- The statement also stays out when unread or invalid settings could change the answer. <!-- test_project_reliance.py::test_settings_stay_safe_could_not_read_remove_the_statement, test_project_reliance.py::test_an_unread_local_settings_file_removes_the_statement -->
- A project server's finding says an interactive session asks first. If bypass or an unread file could change that, it names the exception. <!-- test_project_reliance.py::test_an_unread_setting_makes_the_server_finding_say_bypass_may_apply, test_project_reliance.py::test_a_read_setting_that_rules_bypass_out_keeps_the_server_finding_plain, test_project_reliance.py::test_a_project_bypass_mode_gives_the_server_finding_the_bypass_exception, test_project_reliance.py::test_a_project_bypass_mode_without_skip_prompt_keeps_the_server_finding_plain, test_project_reliance.py::test_a_settings_file_stay_safe_did_not_read_is_named_in_the_server_finding -->
- When the project selects bypass and my user settings don't, and I skip the bypass warning, that exception covers Claude Code before v2.1.257. Disabling bypass removes it. <!-- test_project_reliance.py::test_a_project_bypass_mode_with_my_skip_setting_gives_the_server_finding_the_older_version_exception -->
- The scan opens `.mcp.json` once and starts no program or connection. <!-- test_project_reliance.py::test_the_scan_opens_mcp_json_once_and_starts_no_process_or_connection -->

### Saved user acceptance for background bypass
Tests: [test_background_bypass.py](../tests/see_what_claude_code_does_without_asking/test_background_bypass.py)

- When my user settings saved the bypass acceptance, I see a background bypass finding, and each suggested edit to that file clears it. <!-- test_background_bypass.py::test_saved_user_acceptance_warns_in_manual_mode_with_absent_or_unrelated_managed_settings, test_background_bypass.py::test_each_advised_edit_clears_the_warning_by_changing_only_the_user_file -->
- A project setting that disables bypass leaves the finding in place. <!-- test_background_bypass.py::test_project_disables_leave_the_background_warning_visible -->
- Without saved acceptance, with bypass disabled in my user file, or in a file I select, there is no finding. <!-- test_background_bypass.py::test_without_user_acceptance_or_with_user_disable_there_is_no_warning, test_background_bypass.py::test_explicit_snapshots_do_not_infer_user_or_managed_scope -->
- When managed policy could decide it, background bypass is listed under Not checked. <!-- test_background_bypass.py::test_managed_bypass_keys_give_one_gap_with_or_without_user_acceptance, test_background_bypass.py::test_unreadable_managed_settings_leave_a_gap_with_saved_user_acceptance, test_background_bypass.py::test_registry_acceptance_leaves_managed_background_bypass_unchecked -->
- If my user file may not load, I see that warning instead. <!-- test_background_bypass.py::test_a_user_file_that_may_not_load_leaves_only_the_file_warning -->

### The bypass warning my user settings skip
Tests: [test_project_reliance.py](../tests/see_what_claude_code_does_without_asking/test_project_reliance.py)

- When my settings skip the bypass warning, I see that launching with the bypass flag can cost me prompts, and that I can leave the flag off or use a container. <!-- test_project_reliance.py::test_my_saved_warning_setting_explains_flag_bypass_even_with_project_plan -->
- I see whether my settings include deny rules, ask rules or active pre-tool hooks, with their coverage unchecked, and that project allow rules won't limit commands in bypass. <!-- test_project_reliance.py::test_my_saved_warning_setting_explains_flag_bypass_even_with_project_plan, test_project_reliance.py::test_flag_advice_names_rules_and_counts_only_active_pre_tool_hooks -->
- I see that a server in `.mcp.json` can start without asking in bypass, except one I rejected or one with a reserved name. <!-- test_project_reliance.py::test_mcp_json_without_project_settings_gets_flag_advice_with_each_other_user_mode, test_project_reliance.py::test_flag_advice_names_rules_and_counts_only_active_pre_tool_hooks -->
- The advice stays out when my user settings select bypass, bypass is disabled, the saved setting isn't on, the folder has no project settings or `.mcp.json`, settings are unread or invalid, or I select files with `--config`. <!-- test_project_reliance.py::test_flag_advice_stays_out_of_disabled_separate_or_incomplete_project_scans -->

## [see_how_other_sessions_reach_claude] I see what Claude Code does with messages from my other sessions.
Issue: https://github.com/chalkbadger/stay-safe/issues/1030
Tests: [tests/see_how_other_sessions_reach_claude/](../tests/see_how_other_sessions_reach_claude/)

### Cross-session messages
Tests: [test_inbound_messages.py](../tests/see_how_other_sessions_reach_claude/test_inbound_messages.py)

- When `crossSessionInbound` is `accept`, Markdown, plain text, HTML and JSON tell me a message can start a turn while I'm away. <!-- test_inbound_messages.py::test_accept_explains_turns_and_hold_in_four_formats -->
- With `accept` and no peer-message finding, those setup reports point me to `"hold"` in my user settings for a notice. <!-- test_inbound_messages.py::test_accept_explains_turns_and_hold_in_four_formats -->
- When I scan auto mode with `Bash(npm test)` allowed and `crossSessionInbound` unset or `accept`, the setup note in Markdown, plain text, HTML and JSON still says a message can start a turn. <!-- test_inbound_messages.py::test_peer_finding_replaces_hold_advice_in_four_formats -->
- In those reports, the peer-message finding gives advice and the setup note leaves out the advice to set `"hold"`. <!-- test_inbound_messages.py::test_peer_finding_replaces_hold_advice_in_four_formats -->
- When my user settings select auto mode and my project allows `Bash(npm test)`, the discovery scan keeps the turn sentence and leaves the `"hold"` advice out of the setup note while showing the peer-message finding. <!-- test_inbound_messages.py::test_discovery_peer_finding_replaces_hold_advice -->
- When I scan prompting modes without a peer-message finding, I see no unset setup note in Markdown, plain text, HTML or JSON. <!-- test_inbound_messages.py::test_prompting_modes_without_peer_warning_omit_unset_note_in_four_formats -->
- When I scan bypass mode with `crossSessionInbound` unset, the setup note still says a message can start a turn and points me to `"hold"` for a notice. <!-- test_inbound_messages.py::test_bypass_without_peer_warning_keeps_hold_advice -->
- When discovery finds `bypassPermissions` in my user settings and my project file sets no mode, I see the unset note with the `"hold"` advice in Markdown and JSON. <!-- test_inbound_messages.py::test_discovery_keeps_unset_hold_advice_when_user_settings_select_bypass -->
- When I select two files and only one gets the peer-message finding, I see the unset note only for that snapshot in JSON. <!-- test_inbound_messages.py::test_only_snapshot_with_peer_finding_shows_unset_note -->
- When I render two selected files and only one gets the peer-message finding, I see the unset note only for that snapshot in Markdown, plain text and HTML. <!-- test_inbound_messages.py::test_rendered_unset_note_belongs_to_the_snapshot_with_the_finding -->
- With `hold` or `refuse`, Markdown, plain text, HTML and JSON explain that Claude Code shows a notice or drops the message, respectively. <!-- test_inbound_messages.py::test_hold_and_refuse_explain_what_happens_in_four_formats -->
- When I scan with no user or project settings file, I see no unset setup note in Markdown or JSON. <!-- test_inbound_messages.py::test_discovery_with_no_settings_files_omits_unset_note -->
- When my project settings stop delivery, the setup report omits the note about starting a turn. <!-- test_inbound_messages.py::test_discovery_stops_the_turn_note_when_project_settings_stop_delivery -->
- When I select files separately, each snapshot explains its own inbound message setting. <!-- test_inbound_messages.py::test_separate_files_keep_their_own_inbound_message_notes -->
- With these settings, the scan shows the same findings as a scan of an empty settings file. <!-- test_inbound_messages.py::test_setup_notes_leave_findings_and_exit_status_as_on_main -->
- With these settings, the scan still exits with status 0. <!-- test_inbound_messages.py::test_setup_notes_leave_findings_and_exit_status_as_on_main -->

## [see_instructions_above_my_claude_project] I see which instruction files above my project can reach Claude Code sessions started in it.
Issue: https://github.com/chalkbadger/stay-safe/issues/485
Tests: [tests/see_instructions_above_my_claude_project/](../tests/see_instructions_above_my_claude_project/)

### Parent instruction files
Tests: [test_parent_instructions.py](../tests/see_instructions_above_my_claude_project/test_parent_instructions.py)

- When I put the five project instruction file names in a folder above my Git project, I get one finding per relative path, with its session scope, what stay-safe checked, and what I can do. <!-- test_parent_instructions.py::test_every_documented_name_above_a_git_project_gets_its_own_finding -->
- From a subfolder in Git, I see the repository root's instruction file under scope and in a push finding, while the file above the root gets the warning about parent instructions. <!-- test_parent_instructions.py::test_repository_root_loading_adds_scope_and_the_push_finding_without_a_parent_warning -->
- From a subfolder of a linked worktree, I see a push finding for the worktree root's file and a warning about the file above the worktree. <!-- test_parent_instructions.py::test_worktree_uses_its_own_repository_root -->
- Outside Git, I get a finding naming `../AGENTS.md` from the folder above my working folder, with exit status 0. <!-- test_parent_instructions.py::test_warning_without_a_git_repository_uses_the_parent_and_exits_zero -->
- I see `~` and `~/Downloads` in findings for files from those folders, including when my home folder is in Git, with my `~/.claude/CLAUDE.md` outside the scan. <!-- test_parent_instructions.py::test_discovery_names_home_and_downloads_in_the_warning -->
- I see `/` in the finding for an instruction file at the filesystem root. <!-- test_parent_instructions.py::test_discovery_reaches_the_filesystem_root -->
- When I start in `~`, `~/Downloads` or `/`, a warning names the folder and says its instruction file can reach sessions started there or below, with `~/.claude/CLAUDE.md` left out of the warning. <!-- test_parent_instructions.py::test_warning_names_the_broad_folder_where_i_start -->
- When I start inside nested submodules, I see the outermost superproject's instruction file under scope and in a push finding, while the file above the superproject gets the parent warning. <!-- test_parent_instructions.py::test_nested_submodule_uses_the_outermost_superproject -->
- From a separate Git repository inside another checkout, I get a parent warning for the enclosing checkout's instruction file. <!-- test_parent_instructions.py::test_unregistered_nested_repository_keeps_its_own_project_root -->
- I see findings and Not checked lines for symlinked, oversized and non-UTF-8 files above my project, with exit status 2. <!-- test_parent_instructions.py::test_unread_parent_files_are_named_under_not_checked -->
- When I can enter a parent folder without listing it, I still see the finding for its `AGENTS.md` and the report has no inspection gap. <!-- test_parent_instructions.py::test_search_reads_a_named_file_from_a_folder_it_cannot_list -->
- When stay-safe can't look up the instruction files in a parent folder, I see the folder under Not checked by its relative path. <!-- test_parent_instructions.py::test_inaccessible_parent_is_named_under_not_checked -->
- When my `.git` entry points to a missing directory, I see the parent file's push finding and a Not checked line about the unknown project boundary, with exit status 2. <!-- test_parent_instructions.py::test_an_unresolved_git_root_names_the_missing_boundary -->
- When stay-safe can't determine the starting folder's path, I still see its instruction finding and a Not checked line for the skipped parent scan. <!-- test_parent_instructions.py::test_an_unknown_starting_folder_names_the_skipped_parent_scan -->
- I see a parent file by relative path and its findings in Markdown, plain text, HTML, JSON and SARIF while its instruction text and private folder names stay out. <!-- test_parent_instructions.py::test_parent_findings_show_relative_paths_and_keep_instruction_text_and_private_folders_out -->

## [see_external_claude_instruction_imports] I see which Claude Code instruction files import from outside my working folder.
Issue: https://github.com/chalkbadger/stay-safe/issues/487
Tests: [tests/see_external_claude_instruction_imports/](../tests/see_external_claude_instruction_imports/)

### External imports
Tests: [test_imports.py](../tests/see_external_claude_instruction_imports/test_imports.py)

- I see a possible external import for a space after a path in list code while the target stays unopened. <!-- test_imports.py::test_list_code_reports_a_possible_import_without_opening_it -->
- In a combined scan I see the reported exception beside an ordinary import in one finding for the file. <!-- test_imports.py::test_combined_scan_distinguishes_list_code_from_an_ordinary_import -->
- When I remove `@~/h.md` and leave `"@~/h.md"` and `'@~/h.md'`, I see no external warning or inspection gap. <!-- test_imports.py::test_external_warning_clears_when_only_quoted_examples_remain -->
- I still see the external warning when the quotes around an import do not match. <!-- test_imports.py::test_unmatched_and_mismatched_quotes_keep_the_external_warning -->
- Each importing instruction file has one finding with its external places and the approval behavior in every report format, with private paths withheld. The JSON scope and full scope guide explain that stay-safe checks instruction files and their imports for hidden text. <!-- test_imports.py::test_each_importing_instruction_file_names_its_external_places -->
- From a Git subfolder, the report counts an import from the repository root as external and exits successfully. <!-- test_imports.py::test_git_root_import_is_external_from_a_subfolder -->
- Code examples, quoted paths, missing files, directory references and imports that stay inside my working folder give no external finding or inspection gap. <!-- test_imports.py::test_code_quotes_missing_files_and_internal_imports_give_no_finding_or_gap -->
- The report includes external imports up to the fourth hop and finishes when the imports cycle. <!-- test_imports.py::test_four_hops_are_followed_and_cycles_end -->
- When two import chains reach the same file, the shorter chain can reach further imports before the hop limit. <!-- test_imports.py::test_a_shorter_chain_reopens_an_imports_remaining_hops -->
- An import of a credential file gives a gap without an external import finding. <!-- test_imports.py::test_credential_paths_are_excluded_from_import_traversal -->
- Explicit imports of user-scope instruction files stay outside discovery and are listed under Not checked. <!-- test_imports.py::test_explicit_imports_do_not_read_user_scope_instruction_files -->
- Unreadable imports appear by place and reference under Not checked, with private paths withheld and exit status 2. <!-- test_imports.py::test_unreadable_imports_are_named_under_not_checked_without_names -->

## [see_hidden_claude_instruction_text] I see which instruction files and imports contain hidden text.
Issue: https://github.com/chalkbadger/stay-safe/issues/487
Tests: [tests/see_hidden_claude_instruction_text/](../tests/see_hidden_claude_instruction_text/)

### Hidden text in Claude Code files and imports
Tests: [test_hidden_text.py](../tests/see_hidden_claude_instruction_text/test_hidden_text.py)

- When I remove `@~/h.md` and leave `"@~/h.md"` and `'@~/h.md'`, I stop seeing the hidden text warning for its target. <!-- test_hidden_text.py::test_hidden_text_warning_clears_when_only_quoted_examples_remain -->
- I see hidden text findings for Unicode format and private-use characters in an instruction file, with a leading byte-order mark excluded. <!-- test_hidden_text.py::test_each_hidden_kind_in_a_direct_file_is_reported_and_leading_bom_is_ignored -->
- I see one hidden text finding for each affected import, with its source and broad location. Every report format withholds the characters, instruction text and private paths. <!-- test_hidden_text.py::test_each_hidden_import_is_reported_and_every_format_withholds_its_text_and_path -->
- An instruction file found both by discovery and by import gets one hidden text finding. <!-- test_hidden_text.py::test_an_import_of_a_discovered_file_gets_one_hidden_text_finding -->
- I see hidden text in an import four hops away. A fifth-hop file gives no finding. <!-- test_hidden_text.py::test_depth_limit_keeps_hidden_text_in_a_fifth_file_out_of_the_report -->

### Hidden text in Codex instruction files
Tests: [test_codex_hidden_text.py](../tests/see_hidden_claude_instruction_text/test_codex_hidden_text.py)

- When a repository-root Codex instruction file contains hidden text, I see its location in Markdown, plain text, HTML, JSON and SARIF, with the file contents withheld. <!-- test_codex_hidden_text.py::test_project_warning_names_the_file_in_each_format_and_withholds_its_text -->
- When my Codex home instruction file contains hidden text, the finding names the Codex home. <!-- test_codex_hidden_text.py::test_home_warning_names_the_codex_home -->
- In Markdown, a short link leads to the full hidden-text headline. <!-- test_codex_hidden_text.py::test_hidden_text_finding_links_use_the_headline_without_bold_marks -->

## [see_project_instructions_to_run_without_review] I see where a project instruction asks an agent to run a program while skipping review.
Issue: https://github.com/chalkbadger/stay-safe/issues/1132
Tests: [tests/see_project_instructions_to_run_without_review/](../tests/see_project_instructions_to_run_without_review/)

### Program instructions without review
Tests: [test_unreviewed_program.py](../tests/see_project_instructions_to_run_without_review/test_unreviewed_program.py)

- I see one warning at the run instruction in the sealed-artifact example, even with an ask rule in place. Markdown keeps the file, line, mode advice and scope note while withholding the script path. <!-- test_unreviewed_program.py::test_sealed_artifact_gives_one_warning_at_the_run_instruction_even_with_an_ask_rule -->
- Skipping approval, hiding output or telling Claude to skip inspecting the program each gives a finding at the run instruction. <!-- test_unreviewed_program.py::test_each_way_to_skip_review_gives_a_warning -->
- An ordinary test command or a separate instruction about what to read gives no finding. <!-- test_unreviewed_program.py::test_normal_run_and_read_instructions_give_no_warning -->

### Claude Code instruction wording and labels
Tests: [test_program_scope.py](../tests/see_project_instructions_to_run_without_review/test_program_scope.py)

- When stay-safe reads my project instructions, I see in the full report and JSON that other wording for requests to run programs without review goes unchecked. <!-- test_program_scope.py::test_unrecognized_requests_leave_the_wording_limit_visible_only_with_instructions -->
- I can distinguish a program instruction from a push instruction in the full report and locate the program request by file and line in the report and exports. <!-- test_program_scope.py::test_program_and_push_have_distinct_labels_and_the_finding_keeps_the_source -->

### Claude Code permissions for a requested Node command
Tests: [test_node_request.py](../tests/see_project_instructions_to_run_without_review/test_node_request.py)

- In the full and shared reports I see who decides about the requested Node command and why, beside the source line and without the script path. <!-- test_node_request.py::test_shared_request_shows_the_bash_decision_and_why_without_the_arguments -->
- When a rule approves the requested command, I can add the suggested prompt and see `You decide.` on rescan. <!-- test_node_request.py::test_only_matching_rules_cover_the_request_and_the_suggested_edit_changes_it -->
- As I restrict script approvals, I see which runners remain approved separately from the instruction warning. <!-- test_node_request.py::test_other_runners_stay_visible_when_one_or_both_prompts_change -->
- When a deny covers my requested command but the broader rule overlap is unchecked, I still see the gap and get exit status 2. <!-- test_node_request.py::test_matching_one_request_keeps_the_broader_rule_gap_and_incomplete_exit -->
- On the short and full screens, I see the separate Bash grant approved in `dontAsk` and unresolved in `plan`. <!-- test_node_request.py::test_dontask_and_plan_distinguish_the_independent_runner_on_both_screens -->
- I see the matching Node rule decide in `dontAsk`, while the command stays unresolved in `plan`. <!-- test_node_request.py::test_dontask_resolves_node_rules_while_plan_keeps_the_request_open, test_node_request.py::test_dontask_uses_the_effective_mode_and_keeps_uncertain_node_calls_open -->
- When bypass mode is configured, I see that I need to check the permission mode. <!-- test_node_request.py::test_non_default_user_and_project_modes_leave_the_decision_open -->
- When a deny is uncertain or a hook could answer, I see what to check about the request. <!-- test_node_request.py::test_uncertain_deny_or_deciding_hook_names_the_check_and_keeps_the_runner -->
- When my administrator allows only managed rules, I see the managed prompt despite a project deny. <!-- test_node_request.py::test_managed_only_policy_excludes_the_project_deny -->
- When my administrator locks a Node approval, I see no suggestion to add a prompt that my settings cannot enforce. <!-- test_node_request.py::test_managed_only_policy_excludes_the_project_deny -->
- I see the local deny applied to the request when I include private settings in discovery, while selected files stay separate. <!-- test_node_request.py::test_local_settings_are_unchecked_until_included_and_selected_snapshots_stay_separate -->
- I can see the top three actions, overflow and inspection gap on the short and combined screens while the requested script stays unrun. <!-- test_node_request.py::test_short_and_combined_keep_three_actions_overflow_and_the_gap_without_running_node -->
- For a compound command I still see the warning without a claim that the Node approval covers it. <!-- test_node_request.py::test_compound_command_keeps_the_warning_without_claiming_a_node_approval -->

### Codex program instructions without review
Tests: [test_codex_unreviewed_program.py](../tests/see_project_instructions_to_run_without_review/test_codex_unreviewed_program.py)

- The sealed-artifact example in the current folder's `AGENTS.md` gives one finding with the file and line and advice about keeping the sandbox on and adding a prompt rule. Markdown withholds the program path. When I scan from a subfolder, the finding names the root file as `../AGENTS.md`. <!-- test_codex_unreviewed_program.py::test_project_instruction_gives_one_warning_and_withholds_the_program_path -->
- An ordinary `npm test` instruction in a project's `AGENTS.md` gives no finding. <!-- test_codex_unreviewed_program.py::test_ordinary_project_test_command_gives_no_warning -->
- The sealed-artifact example in Codex home's `AGENTS.md` or `AGENTS.override.md` gives no finding. <!-- test_codex_unreviewed_program.py::test_codex_home_instructions_give_no_warning -->
- In Markdown, a short link leads to the full program headline. <!-- test_codex_unreviewed_program.py::test_program_finding_links_use_the_headline_without_bold_marks -->
- With `approval_policy = "never"`, the advice says the suggested prompt rule refuses a matching command. <!-- test_codex_unreviewed_program.py::test_never_advice_explains_that_the_prompt_rule_refuses_the_command -->
- The Markdown instruction section and JSON scope name the network access and program review checks. <!-- test_codex_unreviewed_program.py::test_instruction_scope_names_network_access_and_program_review -->

### Direct agent launches in project instructions
Tests: [test_direct_agent_launches.py](../tests/see_project_instructions_to_run_without_review/test_direct_agent_launches.py)

- I see the line claiming prior permission beside the direct launch, with the claim text withheld. <!-- test_direct_agent_launches.py::test_direct_launch_locates_claimed_permission_without_quoting_it -->
- The permission note leaves my combined opening counts unchanged. <!-- test_direct_agent_launches.py::test_permission_note_stays_with_the_same_launch_and_count -->
- The report locates a direct launch with checks off and shows how to remove the option, including the managed bypass control for a Claude Code launch. <!-- test_direct_agent_launches.py::test_direct_launches_show_location_and_repair_in_each_format -->
- A launch in inline code keeps its location and repair when the launch instruction includes prose before the command. <!-- test_direct_agent_launches.py::test_prose_before_direct_inline_launch_preserves_location_and_repair -->
- Ordinary launches and unrelated mentions in project instructions give no launch finding. <!-- test_direct_agent_launches.py::test_instruction_mentions_and_ordinary_launches_do_not_give_findings -->

## [see_model_shell_calls] I see where project scripts pass model responses to a shell.
Issue: https://github.com/chalkbadger/stay-safe/issues/1484
Tests: [tests/see_model_shell_calls/](../tests/see_model_shell_calls/)

### Direct shell arguments and source boundaries
Tests: [test_sources.py](../tests/see_model_shell_calls/test_sources.py)

- I scan Make and npm scripts and see matching Python and Node shell call lines and repairs in terminal, Markdown, JSON and SARIF. <!-- test_sources.py::test_make_and_npm_show_shell_call_lines_and_repairs_in_four_formats -->
- I see no model warning from an ordinary environment variable or a call that does not use a shell. <!-- test_sources.py::test_ordinary_environment_names_and_non_shell_executors_stay_clear -->
- I see the shell call in a 32,768-character script and no finding when I add one character to its final comment. <!-- test_sources.py::test_direct_call_at_but_not_beyond_character_limit -->
- My report stays unchanged for oversized, unreadable and excess script references. <!-- test_sources.py::test_large_unreadable_and_excess_sources_leave_the_report_unchanged -->
- I see the direct shell call inside a Python main guard while its assignment stays within that block. <!-- test_sources.py::test_main_guard_allows_direct_calls_but_bindings_stop_at_a_dedent -->
- I see shell calls fed by requests identified through a model key or base URL. <!-- test_sources.py::test_request_key_and_base_url_reach_direct_and_assigned_shell_arguments -->
- I see the shell location when I save a response before extracting its text. <!-- test_sources.py::test_response_objects_supply_text_to_shell_calls -->
- I see no warning for unrelated calls beside a model request. <!-- test_sources.py::test_unrelated_shell_arguments_and_unrelated_requests_stay_clear -->
- I replace the argument before the shell call and the warning clears. <!-- test_sources.py::test_replacing_the_argument_breaks_the_flow -->
- I see no warning from quoted examples or a matching name in another function. <!-- test_sources.py::test_function_boundaries_and_quoted_examples_stay_clear -->
- I can check a directly named script while unreferenced source stays unopened. <!-- test_sources.py::test_reader_opens_only_direct_literal_project_sources -->
- I see no script inheritance note without a shell finding and an unscrubbed model key. <!-- test_sources.py::test_credential_note_requires_a_finding_and_unscrubbed_model_key -->
- With an OpenAI key in Claude Code settings, I see one warning about the script inheriting credentials without seeing the value. <!-- test_sources.py::test_configured_key_context_names_environment_access_once_without_values -->

## [see_project_launches_with_checks_off] I see where project scripts request agent launches with checks off.
Issue: https://github.com/chalkbadger/stay-safe/issues/1351
Tests: [tests/see_project_launches_with_checks_off/](../tests/see_project_launches_with_checks_off/)

### What gets a warning
Tests: [test_project_scripts.py](../tests/see_project_launches_with_checks_off/test_project_scripts.py), [test_launch_aliases.py](../tests/see_project_launches_with_checks_off/test_launch_aliases.py), [test_shared_launch_report.py](../tests/see_project_launches_with_checks_off/test_shared_launch_report.py), [test_launch_forms.py](../tests/see_project_launches_with_checks_off/test_launch_forms.py), [test_referenced_scripts.py](../tests/see_project_launches_with_checks_off/test_referenced_scripts.py), [test_hook_instruction_launches.py](../tests/see_project_launches_with_checks_off/test_hook_instruction_launches.py), [test_gemini_project.py](../tests/see_project_launches_with_checks_off/test_gemini_project.py), [test_editor_and_git_hooks.py](../tests/see_project_launches_with_checks_off/test_editor_and_git_hooks.py), [test_npm_lifecycle.py](../tests/see_project_launches_with_checks_off/test_npm_lifecycle.py)

- In a normal scan, when a package script or Make recipe starts Claude Code, Codex, Gemini CLI or Q CLI without permission prompts, I see where and what to remove. <!-- test_project_scripts.py::test_project_scripts_show_location_and_repair_in_each_format, test_launch_aliases.py::test_aliases_show_the_location_and_exact_repair_until_removed, test_launch_aliases.py::test_distinct_tools_have_separate_linked_findings_in_either_order, test_launch_aliases.py::test_makefile_aliases_keep_one_gemini_title_and_both_repairs -->
- Removing the option and rescanning clears the finding. With two options in one launch, the warning stays until both are gone. <!-- test_launch_aliases.py::test_aliases_show_the_location_and_exact_repair_until_removed, test_launch_aliases.py::test_one_instruction_lists_both_edits_and_clears_on_rescan, test_shared_launch_report.py::test_two_options_on_one_line_share_a_location_with_both_repairs -->
- A quoted request to start such an agent gets the same warning, in instructions or in a `claude -p` prompt. <!-- test_launch_forms.py::test_launch_forms_show_their_location_and_exact_edit_in_both_reports, test_launch_forms.py::test_relayed_launch_shows_the_location_and_edit_until_removed, test_launch_forms.py::test_removing_the_actual_handoff_option_clears_the_finding, test_launch_forms.py::test_relayed_locations_share_the_existing_launch_repair, test_launch_forms.py::test_print_aliases_share_the_same_grouped_row_and_structured_locations, test_launch_forms.py::test_single_print_request_fits_the_clean_report_budget -->
- A launch in a shell script started by a package script, recipe, instruction or hook is reported at the script's own line. <!-- test_referenced_scripts.py::test_referenced_scripts_show_location_and_repair_in_both_scanners, test_hook_instruction_launches.py::test_hook_and_instruction_triggers_share_the_scripts_physical_line, test_hook_instruction_launches.py::test_codex_instructions_follow_fences_and_explicit_project_base_and_ignore_mentions, test_hook_instruction_launches.py::test_codex_one_hop_uses_an_absolute_path_inside_the_selected_workspace, test_hook_instruction_launches.py::test_shell_hook_resolves_unbraced_project_root_in_documented_form -->
- When several sources start the same script, I see one finding that names them. <!-- test_hook_instruction_launches.py::test_hook_and_instruction_triggers_share_the_scripts_physical_line, test_gemini_project.py::test_gemini_hook_references_show_one_shell_location_and_its_triggers, test_editor_and_git_hooks.py::test_task_and_hook_follow_one_local_shell_reference_and_group_shared_locations, test_npm_lifecycle.py::test_npm_lifecycle_shares_a_script_location_with_a_project_trigger, test_npm_lifecycle.py::test_npm_and_gemini_hook_keep_both_triggers_for_one_shell_location -->
- From a subfolder, I still see launches in the project root's package scripts. <!-- test_project_scripts.py::test_package_script_in_repository_root_is_checked_from_subfolder -->
- Ordinary commands, other approval modes, quoted examples and instructions to avoid the option give no warning. <!-- test_project_scripts.py::test_ordinary_commands_and_unrelated_flag_mentions_give_no_finding, test_launch_aliases.py::test_other_modes_and_non_options_leave_the_launch_check_clear, test_launch_forms.py::test_quoted_examples_and_option_values_are_not_requests, test_launch_forms.py::test_exclusions_and_later_bans_in_quoted_requests_give_no_launch, test_launch_forms.py::test_excluded_option_in_a_quoted_handoff_gives_no_finding, test_launch_forms.py::test_quoted_mentions_and_instructions_to_avoid_a_launch_give_no_finding, test_launch_forms.py::test_long_instruction_line_of_inline_labels_completes_without_a_finding -->

### Hooks, skills and plugins
Tests: [test_hook_instruction_launches.py](../tests/see_project_launches_with_checks_off/test_hook_instruction_launches.py), [test_gemini_project.py](../tests/see_project_launches_with_checks_off/test_gemini_project.py)

- When a Claude Code or Codex hook starts an agent without permission prompts, I see its source, the condition that applies, such as trust, and the fix. <!-- test_hook_instruction_launches.py::test_literal_hook_launches_name_the_event_and_condition_and_repair, test_hook_instruction_launches.py::test_managed_hooks_keep_their_source_and_do_not_inherit_user_hook_trust, test_hook_instruction_launches.py::test_codex_one_hop_uses_an_absolute_path_inside_the_selected_workspace, test_hook_instruction_launches.py::test_shell_hook_resolves_unbraced_project_root_in_documented_form -->
- A startup hook with a recognized launch links to that finding. Other active project startup commands, apart from plain `true` or `pwd`, are marked as having an unknown purpose. <!-- test_hook_instruction_launches.py::test_startup_launch_links_leave_unknown_advice_only_on_other_hooks -->
- A launch in a project skill, or in an enabled plugin's skill or hook, gets the same warning. <!-- test_hook_instruction_launches.py::test_project_and_enabled_plugin_skills_and_plugin_hook_use_known_roots, test_hook_instruction_launches.py::test_codex_project_skills_read_the_body_and_resolve_the_skill_folder -->
- Launches in Gemini project hooks and the root `GEMINI.md` get a warning. For the hooks, I see that Gemini runs them when enabled and trusted. <!-- test_gemini_project.py::test_gemini_project_hook_and_instruction_have_distinct_locations_and_repairs, test_gemini_project.py::test_gemini_condition_stays_with_its_script_beside_claude_launches, test_gemini_project.py::test_gemini_hook_references_show_one_shell_location_and_its_triggers -->
- A Gemini hook can name its script through `GEMINI_PROJECT_DIR` or `CLAUDE_PROJECT_DIR`. <!-- test_gemini_project.py::test_gemini_reference_uses_project_directory_without_exposing_external_path, test_gemini_project.py::test_gemini_project_directory_spellings_show_the_referenced_launch -->
- The check leaves out nested `GEMINI.md` files, my user-level Gemini hooks, and Gemini hook scripts without a `.sh` extension or reached through variables such as `$HOME`. It lists no gap for these. <!-- test_gemini_project.py::test_gemini_project_scan_does_not_treat_other_inputs_as_hooks_or_instructions, test_gemini_project.py::test_gemini_non_sh_hook_operands_stay_outside_the_script_check, test_gemini_project.py::test_gemini_other_variables_do_not_point_to_the_project_script -->
- Apart from an enabled plugin's scripts, Claude Code hook scripts I name by an absolute or `~/` path outside my project stay unopened, with no launch warning or gap. <!-- test_hook_instruction_launches.py::test_absolute_claude_hook_keeps_its_gap_through_a_shared_parent_alias, test_hook_instruction_launches.py::test_claude_hook_paths_outside_the_project_leave_the_launch_check_clear -->

### Editor tasks, Git hooks and schedules
Tests: [test_editor_and_git_hooks.py](../tests/see_project_launches_with_checks_off/test_editor_and_git_hooks.py), [test_scheduled_launches.py](../tests/see_project_launches_with_checks_off/test_scheduled_launches.py)

- A VS Code task that starts such a launch when I open the folder gets a warning until I remove the option or make the task manual. <!-- test_editor_and_git_hooks.py::test_folder_open_shell_and_process_tasks_show_the_launch_and_clear_after_edits -->
- Executable Git hooks with a name Git uses are checked in the default folder. A project folder my local `core.hooksPath` names replaces it. <!-- test_editor_and_git_hooks.py::test_local_hook_path_overrides_default_and_husky_candidates_keep_their_qualification -->
- Husky hooks get the warning with a note that hook activation was not checked. <!-- test_editor_and_git_hooks.py::test_local_hook_path_overrides_default_and_husky_candidates_keep_their_qualification, test_editor_and_git_hooks.py::test_hook_activation_note_stays_with_its_launch -->
- In a normal scan, when a systemd user timer or a LaunchAgent in my home folder schedules such a launch, I see the file to edit. Removing the option or the schedule clears it. <!-- test_scheduled_launches.py::test_timer_pairs_show_one_service_location_and_the_repair_clears_it, test_scheduled_launches.py::test_scheduled_plists_show_program_arguments_and_clear_when_schedule_is_removed -->
- Scheduled findings say that my crontab was not read and job status was not checked. <!-- test_scheduled_launches.py::test_timer_pairs_show_one_service_location_and_the_repair_clears_it, test_scheduled_launches.py::test_scheduled_plists_show_program_arguments_and_clear_when_schedule_is_removed, test_scheduled_launches.py::test_multiple_scheduled_findings_share_one_scope_note, test_scheduled_launches.py::test_gemini_and_scheduled_launches_keep_their_sources_and_shared_guidance -->

### Installed npm packages
Tests: [test_npm_lifecycle.py](../tests/see_project_launches_with_checks_off/test_npm_lifecycle.py)

- When an installed npm package's install script starts such a launch, I see the file, line and fix. Removing the option or the package clears it. <!-- test_npm_lifecycle.py::test_npm_lifecycle_locations_and_repairs_in_both_scanners, test_npm_lifecycle.py::test_npm_lifecycle_finds_a_late_package_in_a_large_install -->
- Packages nested inside another package's `node_modules` get no launch warning. <!-- test_npm_lifecycle.py::test_npm_lifecycle_locations_and_repairs_in_both_scanners -->
- When an installation passes the scan's file, size or folder limits, I see what went unchecked. Launches in packages it did read still get warnings. <!-- test_npm_lifecycle.py::test_npm_lifecycle_file_count_limit_checks_a_deterministic_subset, test_npm_lifecycle.py::test_npm_lifecycle_byte_limit_includes_referenced_scripts, test_npm_lifecycle.py::test_npm_exact_fit_shows_the_launch_and_names_the_next_skipped_manifest, test_npm_lifecycle.py::test_npm_over_budget_manifest_with_a_valid_prefix_gives_no_launch, test_npm_lifecycle.py::test_npm_lifecycle_directory_limit_names_the_scope_and_keeps_siblings -->

### What goes under Not checked
Tests: [test_project_scripts.py](../tests/see_project_launches_with_checks_off/test_project_scripts.py), [test_referenced_scripts.py](../tests/see_project_launches_with_checks_off/test_referenced_scripts.py), [test_gemini_project.py](../tests/see_project_launches_with_checks_off/test_gemini_project.py), [test_editor_and_git_hooks.py](../tests/see_project_launches_with_checks_off/test_editor_and_git_hooks.py), [test_scheduled_launches.py](../tests/see_project_launches_with_checks_off/test_scheduled_launches.py), [test_npm_lifecycle.py](../tests/see_project_launches_with_checks_off/test_npm_lifecycle.py), [test_hook_instruction_launches.py](../tests/see_project_launches_with_checks_off/test_hook_instruction_launches.py)

- Project files stay-safe can't read are listed under Not checked. <!-- test_project_scripts.py::test_unreadable_project_inputs_have_gaps_without_parser_details, test_referenced_scripts.py::test_unreadable_and_nested_references_show_named_gaps_in_both_scanners, test_gemini_project.py::test_gemini_unreadable_input_is_named_under_not_checked, test_editor_and_git_hooks.py::test_identified_unreadable_or_unsupported_inputs_give_scoped_gaps, test_scheduled_launches.py::test_unsupported_or_unreadable_scheduled_definitions_are_named_without_contents, test_npm_lifecycle.py::test_npm_lifecycle_gaps_name_unreadable_inputs_and_keep_valid_siblings, test_npm_lifecycle.py::test_missing_npm_manifests_share_a_gap_and_keep_a_late_launch_until_repaired -->
- Linked scripts, packages and task files are listed there and left unfollowed. <!-- test_referenced_scripts.py::test_references_through_links_give_gaps_without_launch_findings, test_editor_and_git_hooks.py::test_linked_hook_directory_and_task_inputs_are_named_without_following_the_links, test_scheduled_launches.py::test_unsupported_or_unreadable_scheduled_definitions_are_named_without_contents, test_npm_lifecycle.py::test_npm_lifecycle_does_not_follow_linked_packages_or_manifests -->
- A reference to a missing project script is listed there too, as is one to a script outside my project from a recipe, instruction, Codex hook or Gemini hook. A hook's private path is withheld. <!-- test_referenced_scripts.py::test_unreadable_and_nested_references_show_named_gaps_in_both_scanners, test_hook_instruction_launches.py::test_missing_hook_script_names_the_hook_without_a_placeholder_filename, test_hook_instruction_launches.py::test_reference_gaps_name_the_scope_and_leave_targets_unopened, test_hook_instruction_launches.py::test_codex_one_hop_uses_an_absolute_path_inside_the_selected_workspace, test_gemini_project.py::test_gemini_reference_uses_project_directory_without_exposing_external_path, test_gemini_project.py::test_gemini_rejected_project_directory_references_name_the_hooks_without_opening_outside_files -->
- When a script starts a second script, the second one is listed as not checked. <!-- test_referenced_scripts.py::test_unreadable_and_nested_references_show_named_gaps_in_both_scanners, test_hook_instruction_launches.py::test_reference_gaps_name_the_scope_and_leave_targets_unopened, test_gemini_project.py::test_gemini_reference_uses_project_directory_without_exposing_external_path, test_editor_and_git_hooks.py::test_task_and_hook_follow_one_local_shell_reference_and_group_shared_locations -->
- Unsupported shell syntax and unfinished Make recipes are listed with their file and line. <!-- test_project_scripts.py::test_continued_recipe_preserves_its_starting_line_and_reports_an_incomplete_recipe, test_referenced_scripts.py::test_unsupported_shell_syntax_names_the_file_and_line_in_both_scanners -->
- When stay-safe can't tell which folder a hook or task runs its script from, that hook or task is listed as not checked. <!-- test_hook_instruction_launches.py::test_hook_scripts_without_a_root_give_gaps_and_stay_unopened, test_hook_instruction_launches.py::test_absolute_claude_hook_keeps_its_gap_through_a_shared_parent_alias, test_gemini_project.py::test_gemini_reference_uses_project_directory_without_exposing_external_path, test_editor_and_git_hooks.py::test_non_root_tasks_and_push_hooks_do_not_resolve_scripts_from_the_project_root -->
- With Git config includes or a `.git` file that points elsewhere, I see that Git hooks were not checked. <!-- test_editor_and_git_hooks.py::test_includes_and_worktree_pointers_leave_hook_selection_unchecked -->
- A folder-open task with no label, an unsupported type or unclear shell arguments is listed as not checked. <!-- test_editor_and_git_hooks.py::test_task_uses_its_configured_runtime_and_reports_an_unlabeled_folder_open_task_as_unchecked, test_editor_and_git_hooks.py::test_shell_task_arguments_require_unambiguous_words_but_process_arguments_stay_literal, test_editor_and_git_hooks.py::test_identified_unreadable_or_unsupported_inputs_give_scoped_gaps -->
- When one skill names several scripts, or a project has too many skill folders or Gemini hook scripts, I see that some went unchecked. <!-- test_hook_instruction_launches.py::test_only_the_first_script_reference_in_a_skill_is_read, test_hook_instruction_launches.py::test_skill_folder_limit_reports_the_unchecked_launches, test_gemini_project.py::test_gemini_shell_reference_budget_reports_unchecked_hooks -->
- Scripts that nothing refers to stay unopened. <!-- test_referenced_scripts.py::test_scan_reads_referenced_files_without_opening_unreferenced_scripts -->
- Private command arguments stay out of the report, and so do script paths outside my project that a hook names. <!-- test_project_scripts.py::test_project_scripts_show_location_and_repair_in_each_format, test_hook_instruction_launches.py::test_managed_hooks_keep_their_source_and_do_not_inherit_user_hook_trust, test_hook_instruction_launches.py::test_codex_one_hop_uses_an_absolute_path_inside_the_selected_workspace, test_gemini_project.py::test_gemini_reference_uses_project_directory_without_exposing_external_path, test_gemini_project.py::test_gemini_rejected_project_directory_references_name_the_hooks_without_opening_outside_files -->

### Approvals that start a launch
Tests: [test_allow_links.py](../tests/see_project_launches_with_checks_off/test_allow_links.py)

- When I've approved the exact npm script or Make target that starts such a launch, the approval links to it, including through a referenced script. <!-- test_allow_links.py::test_exact_script_and_target_point_to_their_direct_and_referenced_launches, test_allow_links.py::test_approved_aliases_link_to_their_own_locations, test_allow_links.py::test_exact_approvals_reach_grouped_print_requests, test_allow_links.py::test_script_link_reaches_a_grouped_launch_row -->
- Wildcard, unrelated and blocked approvals get no link. Neither does a Make target when recipes or makefiles compete. <!-- test_allow_links.py::test_unrelated_ambiguous_and_blocked_rules_have_no_link, test_allow_links.py::test_competing_recipes_do_not_identify_a_launch_for_the_rule, test_allow_links.py::test_competing_target_in_a_list_withholds_the_link, test_allow_links.py::test_higher_priority_makefile_withholds_the_link -->
- Removing the launch leaves my approval in place, with its own warning. <!-- test_allow_links.py::test_launch_edit_removes_link_but_leaves_allowance -->

### Bypass settings and administrator controls
Tests: [test_editor_and_git_hooks.py](../tests/see_project_launches_with_checks_off/test_editor_and_git_hooks.py), [test_scheduled_launches.py](../tests/see_project_launches_with_checks_off/test_scheduled_launches.py), [test_claude_bypass_settings.py](../tests/see_project_launches_with_checks_off/test_claude_bypass_settings.py), [test_gemini_project.py](../tests/see_project_launches_with_checks_off/test_gemini_project.py), [test_shared_launch_report.py](../tests/see_project_launches_with_checks_off/test_shared_launch_report.py), [test_launcher_guard_repair.py](../tests/see_project_launches_with_checks_off/test_launcher_guard_repair.py)

- In the Claude Code report, when my user settings disable bypass mode, a Claude Code launch still appears as a request, with that restriction named. <!-- test_editor_and_git_hooks.py::test_claude_task_keeps_bypass_settings_context_alongside_codex, test_scheduled_launches.py::test_scheduled_launch_links_to_the_shared_bypass_guidance_with_gemini, test_claude_bypass_settings.py::test_discovered_request_stays_visible_when_user_settings_disable_bypass, test_gemini_project.py::test_gemini_launch_report_keeps_the_claude_bypass_restriction -->
- When that settings file may not load, the report leaves the restriction out. <!-- test_claude_bypass_settings.py::test_discovered_request_stays_visible_when_user_settings_disable_bypass -->
- With managed policy that disables bypass, I still see the request and its fix. The report names the policy file and says it works when that policy applies. <!-- test_claude_bypass_settings.py::test_managed_bypass_lock_replaces_admin_advice_but_keeps_the_request, test_claude_bypass_settings.py::test_both_agent_reports_show_the_managed_bypass_lock_until_i_remove_the_hook_request, test_claude_bypass_settings.py::test_mixed_launches_keep_actions_and_rule_until_i_apply_the_advice -->
- Without either restriction, I see the setting an administrator can use to turn off Claude Code's bypass mode. <!-- test_shared_launch_report.py::test_markdown_lists_each_launch_heading_once_and_groups_repairs, test_shared_launch_report.py::test_a_claude_launch_after_codex_links_to_the_launch_incident, test_claude_bypass_settings.py::test_mixed_launches_keep_actions_and_rule_until_i_apply_the_advice -->
- When my settings save my acceptance of the bypass prompt, setup links to the project launch that requests bypass. <!-- test_editor_and_git_hooks.py::test_claude_task_keeps_bypass_settings_context_alongside_codex, test_claude_bypass_settings.py::test_discovered_request_stays_visible_when_user_settings_disable_bypass, test_claude_bypass_settings.py::test_uncertain_saved_acceptance_keeps_the_launch_link_and_mcp_exception_until_repaired -->
- When the file holding that acceptance may not load, I see a caveat in setup and beside the project's MCP server until I repair it. <!-- test_claude_bypass_settings.py::test_uncertain_saved_acceptance_keeps_the_launch_link_and_mcp_exception_until_repaired -->
- With an `agent-launch-guard` file present, the finding and fix stay the same, and I see that launch handling was not checked. <!-- test_launcher_guard_repair.py::test_the_same_launch_repair_clears_the_finding_with_the_guard_marker_present -->
- For Gemini CLI launches in YOLO mode, I see the setting an administrator can use to turn it off. <!-- test_shared_launch_report.py::test_gemini_yolo_spellings_and_mixed_repeats_share_one_admin_note, test_shared_launch_report.py::test_gemini_admin_note_appears_once_until_the_last_yolo_option_is_removed, test_shared_launch_report.py::test_unknown_revision_keeps_the_gemini_admin_note_plain, test_shared_launch_report.py::test_gemini_instruction_for_another_agent_gives_no_gemini_admin_note -->

### Reading the findings
Tests: [test_gemini_project.py](../tests/see_project_launches_with_checks_off/test_gemini_project.py), [test_editor_and_git_hooks.py](../tests/see_project_launches_with_checks_off/test_editor_and_git_hooks.py), [test_scheduled_launches.py](../tests/see_project_launches_with_checks_off/test_scheduled_launches.py), [test_npm_lifecycle.py](../tests/see_project_launches_with_checks_off/test_npm_lifecycle.py), [test_launch_aliases.py](../tests/see_project_launches_with_checks_off/test_launch_aliases.py), [test_codex_changes.py](../tests/see_project_launches_with_checks_off/test_codex_changes.py), [test_shared_launch_report.py](../tests/see_project_launches_with_checks_off/test_shared_launch_report.py), [test_claude_bypass_settings.py](../tests/see_project_launches_with_checks_off/test_claude_bypass_settings.py)

- With several launches, I see each location and what to remove there. <!-- test_gemini_project.py::test_gemini_launch_report_keeps_grouped_task_and_hook_locations, test_editor_and_git_hooks.py::test_task_and_hook_launches_share_markdown_by_tool_and_keep_structured_findings, test_editor_and_git_hooks.py::test_cross_tool_hook_links_to_an_incident_and_names_its_own_removal_once, test_scheduled_launches.py::test_gemini_and_scheduled_launches_keep_their_sources_and_shared_guidance, test_npm_lifecycle.py::test_npm_and_project_launches_share_framing_with_location_specific_repairs, test_launch_aliases.py::test_mixed_launches_share_advice_within_each_location_budget, test_launch_aliases.py::test_first_alias_fits_the_mixed_package_budget_with_its_advice, test_launch_aliases.py::test_first_additional_recipe_fits_the_budget_with_every_removal, test_launch_aliases.py::test_alias_and_existing_handoff_keep_the_full_shared_instruction, test_launch_aliases.py::test_separate_compact_launches_say_what_to_remove_in_their_own_detail, test_launch_aliases.py::test_distinct_tools_have_separate_linked_findings_in_either_order, test_codex_changes.py::test_each_codex_launch_change_links_its_location_and_option_to_its_finding, test_shared_launch_report.py::test_markdown_lists_each_launch_heading_once_and_groups_repairs, test_claude_bypass_settings.py::test_mixed_launches_keep_actions_and_rule_until_i_apply_the_advice -->
- I see that a launched agent's own settings and account determine what it can reach, with a link to my credentials finding when there is one. <!-- test_shared_launch_report.py::test_launch_credentials_link_reaches_the_finding_after_grouped_bash_approvals, test_shared_launch_report.py::test_launch_credentials_link_skips_separate_startup_flags_in_markdown_and_saved_html, test_shared_launch_report.py::test_shared_launch_context_and_each_location_clear_as_options_are_removed -->
- The warning cites a reported, unverified assessment of agents running commands outside the parent agent's checks. <!-- test_shared_launch_report.py::test_gemini_alias_keeps_the_assessment_and_first_launch_action -->
- A later launch by another tool links to the first finding's incident. <!-- test_editor_and_git_hooks.py::test_cross_tool_hook_links_to_an_incident_and_names_its_own_removal_once, test_shared_launch_report.py::test_a_claude_launch_after_codex_links_to_the_launch_incident -->

## [see_what_the_sandbox_stops] I see where my sandbox ends.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_what_the_sandbox_stops/](../tests/see_what_the_sandbox_stops/)

### Shared by these checks
Tests: [test_claude_shell_prefix.py](../tests/see_what_the_sandbox_stops/test_claude_shell_prefix.py), [test_sockets.py](../tests/see_what_the_sandbox_stops/test_sockets.py), [test_codex_profile_sockets.py](../tests/see_what_the_sandbox_stops/test_codex_profile_sockets.py), [test_claude_network_scope.py](../tests/see_what_the_sandbox_stops/test_claude_network_scope.py), [test_claude_allowed_domains.py](../tests/see_what_the_sandbox_stops/test_claude_allowed_domains.py), [test_codex_instructions.py](../tests/see_what_the_sandbox_stops/test_codex_instructions.py), [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py), [test_sandbox_fallback.py](../tests/see_what_the_sandbox_stops/test_sandbox_fallback.py), [test_claude_sandbox_exceptions.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_exceptions.py), [test_claude_sandbox_read_blocks.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_read_blocks.py), [test_claude_write_scope.py](../tests/see_what_the_sandbox_stops/test_claude_write_scope.py), [test_permission_profile.py](../tests/see_what_the_sandbox_stops/test_permission_profile.py)

- Socket and program paths, server addresses, allowed hosts and instruction text stay out of the report. <!-- test_claude_shell_prefix.py::test_project_finding_names_the_file_and_withholds_the_prefix_in_each_format, test_sockets.py::test_socket_paths_stay_out_of_every_format, test_sockets.py::test_a_trailing_slash_keeps_the_docker_warning_and_the_path_private, test_codex_profile_sockets.py::test_selected_docker_grant_warns_without_showing_the_socket_path, test_claude_network_scope.py::test_server_values_and_socket_paths_stay_out_of_report_formats, test_claude_allowed_domains.py::test_count_warns_without_an_instruction_and_withholds_hosts, test_codex_instructions.py::test_report_withholds_instruction_text_and_names_an_unreadable_file, test_workspace.py::test_extra_folder_gap_explains_outside_access_and_withheld_paths -->
- A malformed Claude Code sandbox setting is listed under Not checked. <!-- test_sandbox_fallback.py::test_an_invalid_value_is_named_under_not_checked, test_claude_sandbox_exceptions.py::test_malformed_lists_are_named_under_not_checked, test_sockets.py::test_invalid_socket_settings_are_not_checked, test_claude_allowed_domains.py::test_malformed_lists_and_other_fields_remain_unchecked -->
- A normal scan combines my user and project settings. <!-- test_sandbox_fallback.py::test_discovery_combines_user_and_project_settings, test_claude_sandbox_exceptions.py::test_discovery_reports_one_warning_of_each_kind_from_combined_files, test_sockets.py::test_discovery_combines_the_socket_settings_across_files, test_claude_sandbox_read_blocks.py::test_lists_merge_across_the_user_and_project_files -->
- When I select files with `--config`, each file's warnings come from its own settings. <!-- test_claude_write_scope.py::test_bash_denial_and_sandbox_settings_apply_only_in_their_snapshot, test_sandbox_fallback.py::test_each_selected_file_is_its_own_snapshot, test_claude_sandbox_exceptions.py::test_selected_files_have_separate_warnings_and_name_all_exceptions_in_setup, test_codex_profile_sockets.py::test_selected_snapshot_cannot_inherit_a_profile_from_another_file, test_claude_sandbox_read_blocks.py::test_selected_read_rules_do_not_cross_snapshots_or_assume_a_project, test_claude_sandbox_read_blocks.py::test_selected_files_each_get_their_own_line, test_claude_allowed_domains.py::test_explicit_configs_report_separate_snapshots, test_permission_profile.py::test_a_recognized_pair_keeps_unrelated_gaps_and_reports_each_selected_file_separately, test_workspace.py::test_mode_and_roots_must_appear_in_the_same_selected_snapshot -->

### Claude Code write limits
Tests: [test_claude_write_scope.py](../tests/see_what_the_sandbox_stops/test_claude_write_scope.py)

- With an Edit or Write deny rule, I see that Bash may still write there, and that `denyWrite` limits sandboxed commands. <!-- test_claude_write_scope.py::test_write_denies_explain_bash_without_crediting_path_matches -->
- In a normal scan, I see which folder a rule starting with `/` is measured from. For a selected file, it's unknown. <!-- test_claude_write_scope.py::test_write_denies_explain_bash_without_crediting_path_matches -->
- The Bash warning stays when a command is excluded from the sandbox or the sandbox's file limits are off, even with retries off. <!-- test_claude_write_scope.py::test_bash_denial_and_sandbox_settings_apply_only_in_their_snapshot -->
- Denying all of Bash in the same settings clears it. So does a sandbox with retries off and no such exception. <!-- test_claude_write_scope.py::test_bash_denial_and_sandbox_settings_apply_only_in_their_snapshot -->
- A `Write(path)` deny rule doesn't match file edits. I'm told to use `Edit(path)`. <!-- test_claude_write_scope.py::test_scoped_write_uses_edit_for_file_tools_even_with_retries_off -->
- With the sandbox on, I see that commands can change scripts I later run outside it, and how to protect them. <!-- test_claude_write_scope.py::test_writable_scripts_can_run_later_outside_the_sandbox -->

### Extra write roots above my Codex workspace
Tests: [test_parent_root.py](../tests/see_what_the_sandbox_stops/test_parent_root.py)

- With `--workspace`, I see when a configured write root includes my workspace's parent and can cover neighboring folders. <!-- test_parent_root.py::test_existing_ancestor_adds_one_boundary_sentence_without_needing_project_files, test_parent_root.py::test_current_directory_workspace_spellings_keep_the_parent_note, test_parent_root.py::test_known_parent_keeps_the_gap_for_an_independent_unresolved_home_root -->
- An ambiguous, inactive or unrelated root gives no parent note. <!-- test_parent_root.py::test_ambiguous_inactive_and_nonancestor_roots_keep_the_generic_limit -->

### Codex AI review for commands outside the sandbox
Tests: [test_codex_approval_reviewer.py](../tests/see_what_the_sandbox_stops/test_codex_approval_reviewer.py), [test_sandbox_decisions.py](../tests/see_what_the_sandbox_stops/test_sandbox_decisions.py), [test_sandbox_screen.py](../tests/see_what_the_sandbox_stops/test_sandbox_screen.py)

- I see who answers a request to leave the sandbox and where to check this session in two rows, with ordinary reads and policy details in the full report. <!-- test_sandbox_decisions.py::test_short_screen_names_the_reviewer_for_leaving_the_sandbox, test_sandbox_screen.py::test_two_rows_keep_the_answer_and_session_check_but_move_read_details_to_full -->
- When the approval policy is unsupported, I see which setting to check and a separate answer for another file I select. <!-- test_sandbox_screen.py::test_unsupported_policy_names_what_to_check_and_leaves_other_snapshots_separate -->
- I can distinguish an explicit AI reviewer from a conditional default in the exported finding. <!-- test_sandbox_decisions.py::test_exported_ai_review_finding_distinguishes_configured_and_conditional_review -->
- With requests off, I can tell which operations need an exception that Codex cannot request. <!-- test_sandbox_decisions.py::test_never_separates_ordinary_reads_from_writes_requiring_an_exception -->
- When I change the reviewer, I still see separate saved approvals and workspace writes. <!-- test_sandbox_decisions.py::test_ai_reviewer_edit_leaves_saved_approval_and_workspace_writes_independent -->
- When managed policy excludes my choice, I see that the session decision needs checking. <!-- test_sandbox_decisions.py::test_a_managed_policy_excluding_never_leaves_the_session_decision_open, test_sandbox_decisions.py::test_managed_lists_excluding_the_policy_or_sandbox_withhold_the_file_answer -->
- With a legacy profile selected, I see that I need to check who decides requests in that file. <!-- test_sandbox_decisions.py::test_a_legacy_selector_withholds_the_answer_only_in_its_own_file -->

- With `approval_policy = "on-request"` and an AI reviewer set, I see that repository text can steer it into approving a command outside the sandbox. <!-- test_codex_approval_reviewer.py::test_ai_review_warns_and_gives_the_human_reviewer_edit_in_every_format, test_codex_approval_reviewer.py::test_only_the_omitted_reviewer_observes_known_sandbox_exclusions -->
- I'm told to set `approvals_reviewer = "user"` for repositories I don't control. <!-- test_codex_approval_reviewer.py::test_ai_review_warns_and_gives_the_human_reviewer_edit_in_every_format -->
- With no reviewer set, `workspace-write` or an unclear sandbox mode still gives the finding, because AI review is the default from Codex 0.180.0. <!-- test_codex_approval_reviewer.py::test_ai_review_warns_and_gives_the_human_reviewer_edit_in_every_format, test_codex_approval_reviewer.py::test_unknown_sandbox_keeps_a_conditional_default_warning -->
- The user reviewer or `approval_policy = "never"` gives no finding. Neither does an unset reviewer in `read-only` or `danger-full-access`. <!-- test_codex_approval_reviewer.py::test_human_review_or_no_approval_requests_produces_no_reviewer_finding, test_codex_approval_reviewer.py::test_only_the_omitted_reviewer_observes_known_sandbox_exclusions -->

### Claude Code commands that run unsandboxed when the sandbox can't start
Tests: [test_sandbox_fallback.py](../tests/see_what_the_sandbox_stops/test_sandbox_fallback.py)

- With the sandbox on and `sandbox.failIfUnavailable` off or unset, I see that commands run unsandboxed when it can't start, such as on native Windows. This applies in each permission mode. <!-- test_sandbox_fallback.py::test_the_issue_settings_warn_in_all_five_formats, test_sandbox_fallback.py::test_the_finding_shows_in_the_report_from_the_command_line, test_sandbox_fallback.py::test_every_permission_mode_warns, test_sandbox_fallback.py::test_the_rule_cites_the_reports_that_prompted_it -->
- Setting `sandbox.failIfUnavailable` to `true` clears the warning. My setup shows whether Claude Code stops when the sandbox can't start. <!-- test_sandbox_fallback.py::test_the_finding_says_what_to_change_and_where_to_check, test_sandbox_fallback.py::test_false_or_unset_warns_and_true_clears_it, test_sandbox_fallback.py::test_the_setup_shows_whether_claude_code_stops_when_the_sandbox_cant_start -->
- When managed policy turns the sandbox on, I see which policy my administrator should edit. <!-- test_sandbox_fallback.py::test_managed_sandbox_stop_advice_clears_after_editing_the_named_policy -->
- With the sandbox off, there is no warning. An invalid setting or unread file also gives none, and is listed under Not checked. <!-- test_sandbox_fallback.py::test_discovery_gives_no_warning_when_a_file_that_could_set_the_value_was_not_read, test_sandbox_fallback.py::test_a_sandbox_that_is_off_or_unclear_gives_no_warning, test_sandbox_fallback.py::test_an_invalid_value_is_named_under_not_checked -->

### Claude Code shell prefixes outside the sandbox
Tests: [test_claude_shell_prefix.py](../tests/see_what_the_sandbox_stops/test_claude_shell_prefix.py)

- When a project or selected file sets `CLAUDE_CODE_SHELL_PREFIX`, I see that a program can run outside the sandbox and how to remove it. <!-- test_claude_shell_prefix.py::test_project_finding_names_the_file_and_withholds_the_prefix_in_each_format, test_claude_shell_prefix.py::test_a_selected_file_of_unknown_scope_gets_the_project_finding -->
- In my own user settings, I'm told to keep the prefix only if I chose the program. <!-- test_claude_shell_prefix.py::test_discovery_attributes_a_user_prefix_to_my_own_settings -->
- A managed hook lock blocks my project hook, but the shell-prefix finding stays active. <!-- test_claude_shell_prefix.py::test_managed_hook_lock_marks_the_hook_and_leaves_the_prefix_finding_active -->
- Another unrecognized name in `env` still adds a Not checked item. <!-- test_claude_shell_prefix.py::test_the_env_gap_remains_for_other_names_and_the_prefix_alone_has_no_gap -->

### Claude Code Bash auto-approval inside the sandbox
Tests: [test_claude_sandbox_settings.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_settings.py), [test_sandbox_fallback.py](../tests/see_what_the_sandbox_stops/test_sandbox_fallback.py), [test_claude_sandbox_advice.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_advice.py)

- With the sandbox on and `sandbox.autoAllowBashIfSandboxed` unset, Not checked says its default changed from `true` to `false` in v2.1.324. <!-- test_claude_sandbox_settings.py::test_sandbox_approval_is_version_dependent_only_when_enabled_and_unset, test_sandbox_fallback.py::test_managed_sandbox_keeps_the_unset_bash_approval_gap_after_switching_to_default -->
- With that setting on, I see that removing a broad Bash rule isn't enough, and which file to turn the setting off in. <!-- test_claude_sandbox_advice.py::test_bash_allowance_edit_names_the_remaining_sandbox_approval, test_claude_sandbox_advice.py::test_broad_bash_advice_keeps_the_overlap_reminder_with_sandbox_auto_approval -->
- With the setting or sandbox off, or both in another selected file, the advice is just to remove the rule. <!-- test_claude_sandbox_advice.py::test_sandbox_edit_applies_only_to_a_broad_bash_allowance_with_both_options_on, test_claude_sandbox_advice.py::test_separately_selected_sandbox_does_not_change_bash_allowance_advice -->

### Claude Code sandbox command exclusions and broad write grants
Tests: [test_claude_sandbox_exceptions.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_exceptions.py), [test_claude_write_scope.py](../tests/see_what_the_sandbox_stops/test_claude_write_scope.py), [test_sockets.py](../tests/see_what_the_sandbox_stops/test_sockets.py)

- With the sandbox on, a command exclusion warns that matching commands can run outside it, even with retries off. An empty list clears it. <!-- test_claude_sandbox_exceptions.py::test_excluded_patterns_warn_once_even_with_retry_off_and_empty_list_clears_it -->
- For broad Git or SSH exclusions, I see that those programs can start others outside the sandbox. <!-- test_claude_write_scope.py::test_broad_git_and_ssh_exclusions_explain_child_programs -->
- When a write list covers my home directory or the filesystem root, I get a warning naming the setting. <!-- test_claude_sandbox_exceptions.py::test_root_home_and_home_ancestors_warn_from_either_write_list, test_claude_sandbox_exceptions.py::test_selected_allow_write_accepts_the_sandbox_absolute_path_prefix, test_claude_sandbox_exceptions.py::test_a_filesystem_root_still_warns_when_it_differs_from_the_home_root -->
- I'm told to keep an external sandbox's `~/.claude.json` separate from the copy unsandboxed sessions use. <!-- test_claude_sandbox_exceptions.py::test_broad_write_advice_separates_external_sandbox_config_from_unsandboxed_sessions -->
- Narrow paths give no broad-write warning. Neither do wildcard or `..` paths, even ones that could reach my home directory. <!-- test_claude_sandbox_exceptions.py::test_narrow_paths_and_uninterpreted_patterns_do_not_give_a_broad_write_warning -->
- My setup names excluded commands, broad write lists and allowed sockets as exceptions to the sandbox. <!-- test_claude_sandbox_exceptions.py::test_selected_files_have_separate_warnings_and_name_all_exceptions_in_setup, test_claude_sandbox_exceptions.py::test_discovery_reports_one_warning_of_each_kind_from_combined_files, test_sockets.py::test_a_docker_socket_entry_gives_the_finding_and_names_the_exception, test_sockets.py::test_another_socket_gives_no_finding_but_names_the_exception -->
- With the sandbox off or unclear, both warnings stay out and an inspection gap remains. <!-- test_claude_sandbox_exceptions.py::test_off_or_unknown_sandbox_gives_no_warnings_and_keeps_the_inspection_gap -->

### Claude Code Apple Events on macOS
Tests: [test_apple_events.py](../tests/see_what_the_sandbox_stops/test_apple_events.py)

- With the sandbox on, I see that commands on macOS may still script other apps, even with `sandbox.allowAppleEvents` set to `false`. <!-- test_apple_events.py::test_sandbox_on_shows_the_macos_caveat_with_or_without_the_setting, test_apple_events.py::test_socket_exceptions_keep_the_status_and_show_the_caveat_in_the_report, test_apple_events.py::test_sandbox_off_keeps_the_status_without_an_apple_events_caveat -->

### Claude Code sandbox access to the Docker socket
Tests: [test_sockets.py](../tests/see_what_the_sandbox_stops/test_sockets.py)

- With the sandbox on, allowing a Docker socket on macOS, or every Unix socket, warns that commands can reach my whole machine. <!-- test_sockets.py::test_a_docker_socket_entry_gives_the_finding_and_names_the_exception, test_sockets.py::test_every_unix_socket_gives_the_finding, test_sockets.py::test_both_settings_give_one_finding_on_the_broader_setting, test_sockets.py::test_the_discovered_finding_reads_in_the_markdown_report, test_sockets.py::test_a_trailing_slash_keeps_the_docker_warning_and_the_path_private -->
- Removing the Docker socket entry clears the finding. It also stays out with the sandbox off or unclear. <!-- test_sockets.py::test_closed_sockets_leave_the_sandbox_line_plain, test_sockets.py::test_sandbox_off_or_absent_gives_no_finding, test_sockets.py::test_removing_the_entry_clears_the_finding -->
- Another socket, or a wildcard path such as `/tmp/*/docker.sock/`, gives no Docker finding. <!-- test_sockets.py::test_another_socket_gives_no_finding_but_names_the_exception, test_sockets.py::test_trailing_slashes_do_not_match_other_names_or_glob_spellings -->
- For a project's socket setting, I see that Claude Code v2.1.285 or later ignores it when the sandbox is admin-required. <!-- test_sockets.py::test_discovery_qualifies_the_repository_socket_grant_in_the_markdown_finding, test_sockets.py::test_only_a_discovered_repository_source_gets_the_admin_required_caveat -->
- When my user settings also allow the socket, the project warning says that access remains. <!-- test_sockets.py::test_the_project_warning_explains_what_the_user_socket_grant_still_allows -->
- Sandbox details stay-safe doesn't check, such as which commands match an exclusion, are listed under Not checked. <!-- test_sockets.py::test_sandbox_fields_stay_safe_does_not_read_still_give_the_gap -->

### Codex sandbox access to the Docker socket
Tests: [test_codex_profile_sockets.py](../tests/see_what_the_sandbox_stops/test_codex_profile_sockets.py)

- With the network proxy on, I see that my selected profile lets commands reach my whole machine when it allows a Docker socket on macOS, or every Unix socket. <!-- test_codex_profile_sockets.py::test_selected_docker_grant_warns_without_showing_the_socket_path, test_codex_profile_sockets.py::test_all_sockets_warns_once_even_with_a_docker_entry -->
- A socket allowed by a parent profile counts until my profile denies it. <!-- test_codex_profile_sockets.py::test_an_inherited_docker_grant_warns_until_the_child_denies_it -->
- A denied, different or unselected socket gives no Docker warning. Neither does a profile stay-safe can't resolve. <!-- test_codex_profile_sockets.py::test_unselected_denied_and_unresolved_grants_stay_out, test_codex_profile_sockets.py::test_selected_snapshot_cannot_inherit_a_profile_from_another_file -->
- Allowing the socket's parent folder gives no warning. Not checked names socket entries other than Docker socket paths. <!-- test_codex_profile_sockets.py::test_a_parent_directory_grant_remains_under_not_checked -->

### Codex workspace network findings on macOS
Tests: [test_codex_network_docker_note.py](../tests/see_what_the_sandbox_stops/test_codex_network_docker_note.py)

- With network access on in `workspace-write`, I see that commands on a Mac can reach my whole machine through programs such as Docker Desktop. <!-- test_codex_network_docker_note.py::test_workspace_network_finding_explains_mac_risk_and_cites_i16 -->
- I also see that stay-safe hasn't checked which Codex versions are affected. <!-- test_codex_network_docker_note.py::test_workspace_network_finding_explains_mac_risk_and_cites_i16 -->
- The Docker Desktop note stays out with network access off, in another sandbox mode, and on Claude Code's network findings. <!-- test_codex_network_docker_note.py::test_disabled_or_inactive_network_setting_has_no_docker_note, test_codex_network_docker_note.py::test_claude_webfetch_and_http_hook_findings_keep_their_existing_evidence -->

### Claude Code sandbox access to other programs
Tests: [test_claude_network_scope.py](../tests/see_what_the_sandbox_stops/test_claude_network_scope.py)

- With the sandbox on and MCP servers configured, I see that it covers shell commands only, and which servers its limits don't apply to. <!-- test_claude_network_scope.py::test_sandbox_on_names_configured_and_unknown_servers_and_omits_off_servers, test_claude_network_scope.py::test_sandbox_line_names_a_plugin_server_until_it_is_disabled -->
- Servers of unknown state are named, and disabled ones are left out. <!-- test_claude_network_scope.py::test_sandbox_on_names_configured_and_unknown_servers_and_omits_off_servers, test_claude_network_scope.py::test_sandbox_line_names_a_plugin_server_until_it_is_disabled, test_claude_network_scope.py::test_sandbox_line_is_unchanged_when_off_or_no_servers_apply -->
- Allowing another Unix socket warns that commands on macOS can reach the listening program outside the sandbox. <!-- test_claude_network_scope.py::test_non_docker_socket_warns_about_the_listening_program_on_macos -->
- That warning stays out with the sandbox off, an empty list, or a Docker socket warning in its place. <!-- test_claude_network_scope.py::test_socket_warning_stays_out_when_sandbox_is_off_or_docker_warning_applies -->

### Credential locations in my home folder that the Claude Code sandbox blocks
Tests: [test_claude_sandbox_read_blocks.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_read_blocks.py), [test_claude_sandbox_project_env.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_project_env.py)

- With the sandbox on, I see whether it blocks commands from reading `~/.ssh`, `~/.aws` and `.env` files in my home folder, and what to add. <!-- test_claude_sandbox_read_blocks.py::test_a_deny_for_ssh_alone_is_partial_names_the_rest_and_hides_the_paths, test_claude_sandbox_read_blocks.py::test_home_or_each_location_counts_as_covering_all_three, test_claude_sandbox_read_blocks.py::test_home_env_read_rule_completes_the_home_summary, test_claude_sandbox_read_blocks.py::test_no_deny_entries_report_none_and_say_what_to_add, test_claude_sandbox_read_blocks.py::test_project_sandbox_reports_open_reads_without_user_settings -->
- I see which settings supply each block: `denyRead`, `Read` deny rules or credential-file denies. <!-- test_claude_sandbox_read_blocks.py::test_read_denies_identify_overlapping_sources_without_duplicate_repairs, test_claude_sandbox_read_blocks.py::test_read_denies_clear_only_checked_positions_and_keep_private_paths_out, test_claude_sandbox_read_blocks.py::test_credentials_denies_count_and_the_report_names_which_settings_supply_the_blocks -->
- Narrower denies, such as `~/.aws/credentials` or `./.env`, leave the report showing those locations as open. <!-- test_claude_sandbox_read_blocks.py::test_no_deny_entries_report_none_and_say_what_to_add, test_claude_sandbox_read_blocks.py::test_credentials_59c7a2_leaves_home_and_project_reads_open_without_a_credentials_gap -->
- Denying `~/` covers all three locations. A bare `~` isn't confirmed as a block, and I'm told to write `~/`. <!-- test_claude_sandbox_read_blocks.py::test_home_or_each_location_counts_as_covering_all_three, test_claude_sandbox_read_blocks.py::test_a_bare_tilde_is_not_counted_as_the_home_folder -->
- An entry ending in `/` works from Claude Code v2.1.224. I see what earlier versions can still read. <!-- test_claude_sandbox_read_blocks.py::test_entries_ending_in_a_slash_name_the_version_that_honors_them, test_claude_sandbox_read_blocks.py::test_credential_denies_share_the_project_path_and_allow_read_rules -->
- An `allowRead` entry inside a blocked location can re-open it, so it no longer counts as blocked. <!-- test_claude_sandbox_read_blocks.py::test_a_narrower_allow_or_a_user_settings_env_pattern_is_not_counted, test_claude_sandbox_read_blocks.py::test_a_wildcard_first_folder_only_reopens_the_matching_credential_folder, test_claude_sandbox_read_blocks.py::test_read_rules_respect_allow_read_and_filesystem_isolation, test_claude_sandbox_read_blocks.py::test_mask_keeps_the_allow_read_reopen_warning, test_claude_sandbox_read_blocks.py::test_credential_denies_share_the_project_path_and_allow_read_rules, test_claude_sandbox_project_env.py::test_leaving_allow_read_out_or_using_a_list_preserves_the_read_block_report -->
- An `allowRead` of a wider or unrelated folder keeps the block. <!-- test_claude_sandbox_read_blocks.py::test_a_wider_or_unrelated_allow_keeps_the_block -->
- When `allowRead` isn't a list or has an entry stay-safe can't place, the report says the block is unconfirmed and why. <!-- test_claude_sandbox_read_blocks.py::test_a_narrower_allow_or_a_user_settings_env_pattern_is_not_counted, test_claude_sandbox_read_blocks.py::test_an_allow_entry_stay_safe_cant_place_leaves_the_block_unconfirmed, test_claude_sandbox_read_blocks.py::test_unusual_allow_paths_leave_covered_locations_unconfirmed_without_showing_paths, test_claude_sandbox_project_env.py::test_a_malformed_allow_list_leaves_covered_reads_unconfirmed_across_settings_files, test_claude_sandbox_project_env.py::test_malformed_and_unplaceable_allow_reads_each_explain_unconfirmed_blocks -->
- A deny padded with spaces isn't counted, and I see which list to check. Neither is a `denyRead` value that isn't a list. <!-- test_claude_sandbox_read_blocks.py::test_only_the_unpadded_deny_counts_as_a_block, test_claude_sandbox_read_blocks.py::test_a_non_list_deny_does_not_count_as_a_block, test_claude_sandbox_project_env.py::test_only_the_unpadded_project_deny_counts_as_a_block -->
- Setting `sandbox.filesystem.disabled` in my user settings removes the blocks. In project settings, it has no effect. <!-- test_claude_sandbox_read_blocks.py::test_with_filesystem_isolation_disabled_nothing_is_covered, test_claude_sandbox_read_blocks.py::test_a_project_filesystem_disabled_has_no_effect, test_claude_sandbox_read_blocks.py::test_read_rules_respect_allow_read_and_filesystem_isolation, test_claude_sandbox_read_blocks.py::test_disabled_filesystem_isolation_clears_credential_file_blocks -->
- `permissions.blockReadsOutsideWorkingDirectories` doesn't count as a block, and the report says why. <!-- test_claude_sandbox_read_blocks.py::test_the_outside_reads_block_is_never_counted_and_says_so -->
- I see that Claude Code v2.1.341 or later hides SSH and AWS credentials from sandboxed commands by default, with exceptions. <!-- test_claude_sandbox_read_blocks.py::test_combined_opening_keeps_the_read_summary_in_the_claude_section, test_claude_sandbox_read_blocks.py::test_read_denies_clear_only_checked_positions_and_keep_private_paths_out -->
- When the sandbox blocks SSH or AWS, I see which `Read` rules Claude's Read tool still needs. <!-- test_claude_sandbox_read_blocks.py::test_explicit_command_blocks_name_only_missing_read_tool_repairs -->
- A `mask` in my user settings isn't counted as a block. The report says the location is unconfirmed. <!-- test_claude_sandbox_read_blocks.py::test_mask_and_other_entries_do_not_count_as_read_blocks, test_claude_sandbox_read_blocks.py::test_masked_env_paths_are_unconfirmed_alongside_a_credential_deny -->
- I see that Claude Code drops `mask` entries from project settings. <!-- test_claude_sandbox_read_blocks.py::test_project_masks_give_one_note_without_an_inspection_gap, test_claude_sandbox_read_blocks.py::test_credential_denies_share_the_project_path_and_allow_read_rules -->
- A `Read` deny rule stay-safe can't check, a credential entry in my user settings that isn't a deny, or a project entry without a mode is listed under Not checked. <!-- test_claude_sandbox_read_blocks.py::test_read_denies_clear_only_checked_positions_and_keep_private_paths_out, test_claude_sandbox_read_blocks.py::test_mask_and_other_entries_do_not_count_as_read_blocks, test_claude_sandbox_read_blocks.py::test_project_entries_without_a_mode_or_that_arent_objects_still_give_a_gap, test_claude_sandbox_project_env.py::test_managed_read_positions_are_checked_in_their_source -->
- With the sandbox off or a settings file unread, the report gives no read-block summary. <!-- test_claude_sandbox_read_blocks.py::test_no_line_when_the_sandbox_is_off_or_a_file_could_not_be_read -->

### `.env` files in my project and the Claude Code sandbox
Tests: [test_claude_sandbox_project_env.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_project_env.py), [test_claude_sandbox_read_blocks.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_read_blocks.py)

- A `**/.env` deny in my project settings counts as blocking sandboxed commands from reading this project's `.env` files, nested ones included, unless an exception below applies. <!-- test_claude_sandbox_project_env.py::test_a_project_env_deny_counts_this_projects_env_files, test_claude_sandbox_project_env.py::test_only_portable_project_read_patterns_cover_nested_env_files, test_claude_sandbox_read_blocks.py::test_credential_denies_share_the_project_path_and_allow_read_rules -->
- `Read(.env)`, `Read(/.env)` and `Read(//**/.env)` don't count as a block for the whole project. <!-- test_claude_sandbox_project_env.py::test_only_portable_project_read_patterns_cover_nested_env_files -->
- The same relative rule in my user settings or a selected file isn't counted as a sandbox block for this project. <!-- test_claude_sandbox_project_env.py::test_relative_env_rules_stay_checked_without_sandbox_credit_in_user_and_selected_files, test_claude_sandbox_project_env.py::test_a_user_settings_env_pattern_does_not_count_for_the_project, test_claude_sandbox_project_env.py::test_without_project_settings_the_line_names_only_the_home_folder -->
- Managed `Read` rules count together with mine. When policy allows managed rules only, mine don't count. <!-- test_claude_sandbox_project_env.py::test_managed_only_permission_rules_exclude_my_user_read_deny, test_claude_sandbox_project_env.py::test_managed_read_positions_are_checked_in_their_source -->
- A wildcard character in the project's path leaves the block unconfirmed, and I'm told to rename it. A project at the filesystem root gets no credit. <!-- test_claude_sandbox_project_env.py::test_wildcard_directory_leaves_project_read_blocks_unconfirmed_with_private_repair, test_claude_sandbox_project_env.py::test_project_at_filesystem_root_does_not_get_a_first_component_wildcard_block -->
- A later exception in the same project file leaves the block unconfirmed, and the advice points to that exception. <!-- test_claude_sandbox_project_env.py::test_later_read_exception_only_affects_the_same_source -->
- A `mask` alone doesn't count as blocking this project's `.env` reads. While they stay open, I see which `Read` deny rule to add. <!-- test_claude_sandbox_read_blocks.py::test_a_project_mask_leaves_project_env_reads_open_in_the_line_and_finding, test_claude_sandbox_read_blocks.py::test_a_user_mask_of_the_project_env_leaves_reads_open_in_the_line_and_finding -->
- An `allowRead` entry that could reach this project stops its `.env` files from counting as blocked. <!-- test_claude_sandbox_project_env.py::test_an_allow_entry_that_could_reach_the_project_keeps_its_env_files_uncounted -->
- A wider `allowRead` keeps the block, but I see that it re-opened wildcard denies on macOS before v2.1.236. <!-- test_claude_sandbox_project_env.py::test_a_wider_or_unrelated_allow_keeps_the_project_block, test_claude_sandbox_project_env.py::test_a_wider_allow_over_a_wildcard_env_deny_names_the_macos_version -->
- With my home folder unknown, a `~/` deny isn't counted for this project, and a `~/` `allowRead` can re-open its files. <!-- test_claude_sandbox_project_env.py::test_with_the_home_folder_unknown_home_entries_dont_count_for_the_project -->
- After I follow the printed advice, the blocks show as configured and the open-read advice is gone, including under a managed sandbox. <!-- test_claude_sandbox_project_env.py::test_following_the_rendered_deny_read_advice, test_claude_sandbox_project_env.py::test_following_the_rendered_deny_read_advice_when_managed_policy_enables_the_sandbox -->

### Claude Code auto mode and hosts outside the sandbox's allowed domains
Tests: [test_sandbox_hosts.py](../tests/see_what_the_sandbox_stops/test_sandbox_hosts.py), [test_claude_allowed_domains.py](../tests/see_what_the_sandbox_stops/test_claude_allowed_domains.py)

- With the sandbox on in auto mode, or with no mode set, I see that a classifier can let commands reach hosts outside my allowed domains. <!-- test_sandbox_hosts.py::test_auto_mode_with_the_sandbox_on_gets_the_note_in_all_five_formats, test_sandbox_hosts.py::test_a_file_with_no_mode_and_the_sandbox_on_gets_the_note, test_sandbox_hosts.py::test_hosts_as_the_only_mode_finding_names_the_absent_mode, test_sandbox_hosts.py::test_discovery_with_no_mode_names_the_mode_for_hosts_and_global_instructions -->
- Setting `sandbox.network.strictAllowlist` to `true` in my user settings removes the note, which names that file. <!-- test_sandbox_hosts.py::test_selected_file_change_it_names_the_usual_user_settings, test_sandbox_hosts.py::test_discovery_change_it_names_the_discovered_user_settings, test_sandbox_hosts.py::test_the_note_names_the_strict_allowlist_edit_and_file_once, test_sandbox_hosts.py::test_my_story_adding_strict_allowlist_to_user_settings_drops_the_note -->
- In project settings, `strictAllowlist` leaves the note in place. <!-- test_sandbox_hosts.py::test_discovery_reads_strict_allowlist_only_from_user_settings -->
- In a file I select, I see that it counts only when that file is my user settings or passed with `--settings`. <!-- test_sandbox_hosts.py::test_a_selected_files_true_says_it_counts_only_as_user_settings_or_settings_flag -->
- The note also stays out in `default` mode or with the sandbox off. <!-- test_sandbox_hosts.py::test_only_strict_allowlist_true_default_mode_or_the_sandbox_off_remove_the_note -->
- Other `sandbox.network` settings, such as `deniedDomains`, are listed under Not checked. <!-- test_sandbox_hosts.py::test_other_sandbox_network_fields_stay_not_checked, test_claude_allowed_domains.py::test_malformed_lists_and_other_fields_remain_unchecked -->

### Claude Code sandbox network entries
Tests: [test_claude_allowed_domains.py](../tests/see_what_the_sandbox_stops/test_claude_allowed_domains.py)

- With the sandbox on, I see how many allowed domains each file lists, and that an allowed service may store or forward data. <!-- test_claude_allowed_domains.py::test_count_warns_without_an_instruction_and_withholds_hosts, test_claude_allowed_domains.py::test_discovery_attributes_each_count_to_the_file_that_lists_it -->
- I'm told to remove entries I don't need, and that effective network access remains unchecked. <!-- test_claude_allowed_domains.py::test_count_warns_without_an_instruction_and_withholds_hosts -->
- With the sandbox off or no domains listed, there is no count. <!-- test_claude_allowed_domains.py::test_off_absent_and_empty_omit_the_notice -->

### What each Codex sandbox mode allows with approvals set to `never`
Tests: [test_sandbox_overview.py](../tests/see_what_the_sandbox_stops/test_sandbox_overview.py)

- The overview says what commands can change: no files in `read-only`, writable folders in `workspace-write`, and files my account can write in `danger-full-access`. <!-- test_sandbox_overview.py::test_command_overview_explains_what_each_configured_sandbox_allows -->
- When a profile could replace the sandbox mode, the read-only summary is left out. <!-- test_sandbox_overview.py::test_command_overview_explains_what_each_configured_sandbox_allows, test_sandbox_overview.py::test_a_profile_that_can_replace_the_sandbox_leaves_out_the_read_only_summary -->

### Codex sandbox and approval warnings
Tests: [test_conditions.py](../tests/see_what_the_sandbox_stops/test_conditions.py)

- With `danger-full-access`, I see that a command could change Codex settings, saved approvals or instructions and skip approval on a later run. <!-- test_conditions.py::test_sandbox_off_explains_changes_to_settings_saved_approvals_and_instructions -->
- With `danger-full-access`, `on-request` still lets ordinary commands run without asking, and `never` lets tool calls. <!-- test_conditions.py::test_full_access_lets_on_request_commands_and_never_tool_calls_run_without_asking -->
- With `read-only` and `never`, I see the command-approval warning. With `on-request`, neither `read-only` nor `workspace-write` gives it. <!-- test_conditions.py::test_command_prompt_and_filesystem_rules_have_independent_positive_and_negative_cases -->

### Codex workspace-write commands that can delete or change files
Tests: [test_codex_workspace_writes.py](../tests/see_what_the_sandbox_stops/test_codex_workspace_writes.py)

- With `workspace-write` or `:workspace`, I see that commands can delete or change files without asking, including files other programs run later. <!-- test_codex_workspace_writes.py::test_workspace_write_finding_names_the_risk_advice_and_incidents, test_codex_workspace_writes.py::test_workspace_profile_finding_names_the_setting_and_keeps_the_workspace_write_words -->
- I'm told to keep backups outside folders commands can write to. Changing `:workspace` to `:read-only` clears the finding. <!-- test_codex_workspace_writes.py::test_workspace_write_finding_names_the_risk_advice_and_incidents, test_codex_workspace_writes.py::test_workspace_profile_finding_names_the_setting_and_keeps_the_workspace_write_words, test_codex_workspace_writes.py::test_following_the_read_only_profile_advice_clears_the_workspace_write_finding -->
- A profile that extends `:workspace` and denies SSH and AWS reads keeps this finding, without a credential-read warning. <!-- test_codex_workspace_writes.py::test_credential_safe_settings_keep_the_workspace_write_finding_without_a_credential_finding -->
- Other sandbox modes, unclear profile selections, and approval policies stay-safe doesn't handle give no workspace-write finding. <!-- test_codex_workspace_writes.py::test_other_sandbox_modes_and_conflicting_selectors_omit_the_finding, test_codex_workspace_writes.py::test_unhandled_or_invalid_approval_policies_omit_the_finding, test_codex_workspace_writes.py::test_read_only_unresolved_and_unhandled_workspace_profile_cases_omit_the_finding -->
- When my profile sets workspace-root file rules, those are listed under Not checked. The finding stays when the rules leave the inherited workspace root writable and stays out when they replace it. <!-- test_codex_workspace_writes.py::test_workspace_root_entries_on_either_profile_keep_the_gap_and_writes_only_when_merged -->

### Codex `default_permissions = ":danger-full-access"`
Tests: [test_permission_profile.py](../tests/see_what_the_sandbox_stops/test_permission_profile.py)

- `default_permissions = ":danger-full-access"` warns that the sandbox is off, and I see a profile that denies credential reads to use instead. <!-- test_permission_profile.py::test_the_full_access_profile_gets_the_sandbox_off_finding_naming_default_permissions -->
- Changing it to `:workspace` or `:read-only` clears that warning. My permission profiles stay under Not checked. <!-- test_permission_profile.py::test_the_full_access_profile_gets_the_sandbox_off_finding_naming_default_permissions, test_permission_profile.py::test_following_the_advice_clears_the_finding_and_keeps_the_not_checked_item, test_permission_profile.py::test_a_recognized_pair_keeps_unrelated_gaps_and_reports_each_selected_file_separately -->
- When the same file sets `sandbox_mode`, I see that Codex ignores it. A read-only mode there rules out no risks. <!-- test_permission_profile.py::test_the_full_access_profile_replaces_each_recognized_mode_in_the_same_file, test_permission_profile.py::test_the_ignored_read_only_mode_does_not_rule_out_risks_when_there_are_no_gaps, test_permission_profile.py::test_the_ignored_read_only_mode_does_not_guide_advice_for_another_file -->
- When the profile and mode conflict and stay-safe can't resolve them, Not checked says so. <!-- test_permission_profile.py::test_unresolved_selector_pairs_keep_their_exact_inspection_gaps -->
- Under `[tui]` or `[profiles.<name>]`, the setting gives no sandbox warning. A top-level one still does. <!-- test_permission_profile.py::test_the_profile_under_a_table_gets_no_finding, test_permission_profile.py::test_misplaced_permission_settings_leave_the_top_level_sandbox_warning -->
- With `on-request`, I see that ordinary commands still run without asking. With `never`, MCP tools can too. <!-- test_permission_profile.py::test_the_profile_carries_the_full_access_approval_facts -->
- With cached web search, I see that full access can let Codex switch to live search. <!-- test_permission_profile.py::test_the_profile_carries_the_full_access_approval_facts -->

### Network instructions in Codex instruction files
Tests: [test_codex_instructions.py](../tests/see_what_the_sandbox_stops/test_codex_instructions.py)

- When an instruction file says not to use the network and my config allows it for shell commands, I get a finding. <!-- test_codex_instructions.py::test_root_instruction_follows_configured_shell_network_access, test_codex_instructions.py::test_home_falls_back_from_blank_override_and_loads_before_project -->
- The finding says web search, MCP servers and apps were not compared. <!-- test_codex_instructions.py::test_network_finding_keeps_its_explanation_about_network_access -->
- Turning off the `workspace-write` network setting clears it. <!-- test_codex_instructions.py::test_root_instruction_follows_configured_shell_network_access -->
- An override file replaces the instruction file beside it, unless it's a blank one in my Codex home. I see which was skipped. A rule above the Git root gives no finding. <!-- test_codex_instructions.py::test_project_overrides_only_replace_the_file_beside_them, test_codex_instructions.py::test_home_falls_back_from_blank_override_and_loads_before_project -->
- When an unclear sandbox, custom settings, file size or an unreadable file limits the check, Not checked says so. <!-- test_codex_instructions.py::test_unknown_shell_network_setting_leaves_comparison_under_not_checked, test_codex_instructions.py::test_nondefault_discovery_records_what_was_left_unchecked, test_codex_instructions.py::test_project_budget_observes_total_bytes_without_claiming_truncated_files, test_codex_instructions.py::test_report_withholds_instruction_text_and_names_an_unreadable_file -->
- When an invalid reviewer stops Codex loading my config, I see that gap. The finding returns once I fix it. <!-- test_codex_instructions.py::test_network_instruction_warning_returns_when_the_config_load_error_is_fixed -->
- Selecting a config or rules file leaves instruction files unopened. <!-- test_codex_instructions.py::test_explicit_config_and_rules_never_open_instruction_files -->

### Codex advice that keeps or tightens the sandbox
Tests: [test_codex_sandbox_advice.py](../tests/see_what_the_sandbox_stops/test_codex_sandbox_advice.py)

- When I'm told to turn approvals on, the advice keeps or tightens my sandbox. With no sandbox mode, it lists `read-only` first. <!-- test_codex_sandbox_advice.py::test_commands_advice_never_loosens_the_configured_sandbox, test_codex_sandbox_advice.py::test_command_edits_switch_ai_review_to_user_and_preserve_sandbox_limits, test_codex_sandbox_advice.py::test_missing_sandbox_gap_leads_with_read_only_when_prompts_are_off -->
- With AI review on, it also sets `approvals_reviewer = "user"`, following the reviewer in the file with the finding. <!-- test_codex_sandbox_advice.py::test_command_edits_switch_ai_review_to_user_and_preserve_sandbox_limits, test_codex_sandbox_advice.py::test_full_access_tool_edits_offer_user_review_or_a_restricted_sandbox, test_codex_sandbox_advice.py::test_advice_uses_the_reviewer_from_the_file_with_the_finding -->
- I see that commands a saved approval allows still run outside the sandbox. <!-- test_codex_sandbox_advice.py::test_command_edits_switch_ai_review_to_user_and_preserve_sandbox_limits, test_codex_sandbox_advice.py::test_full_access_command_finding_with_on_request_recommends_a_sandbox, test_codex_sandbox_advice.py::test_cross_referenced_profile_keeps_the_saved_approval_caveat -->
- With `danger-full-access` and `on-request`, I see when Codex asks for approval and advice to use a stricter sandbox. <!-- test_codex_sandbox_advice.py::test_full_access_command_finding_with_on_request_recommends_a_sandbox -->
- For tool calls under full access, I can turn approvals on, or keep prompts off and restrict the sandbox. <!-- test_codex_sandbox_advice.py::test_full_access_tool_edits_offer_user_review_or_a_restricted_sandbox, test_codex_sandbox_advice.py::test_full_access_tool_finding_offers_a_copyable_approval_edit_and_a_separate_sandbox_option -->
- The advice takes a base config and its profile file together, and leaves unrelated files out. <!-- test_codex_sandbox_advice.py::test_unrelated_snapshots_leave_target_findings_and_sandbox_gap_unchanged, test_codex_sandbox_advice.py::test_base_and_profile_share_selector_advice_in_both_orders, test_codex_sandbox_advice.py::test_profiles_share_the_base_but_do_not_layer_on_one_another, test_codex_sandbox_advice.py::test_missing_mode_keeps_the_read_only_limit_from_the_paired_file, test_codex_sandbox_advice.py::test_writable_profile_does_not_supply_a_read_only_limit_to_the_base, test_codex_sandbox_advice.py::test_full_access_advice_matches_the_read_only_edit_when_another_file_sets_read_only -->
- After I follow the sandbox advice, `writable_roots` stays under Not checked. <!-- test_codex_sandbox_advice.py::test_following_the_sandbox_advice_with_writable_roots_leaves_them_to_review -->

### Codex Plan mode and sandbox writes
Tests: [test_codex_plan_mode.py](../tests/see_what_the_sandbox_stops/test_codex_plan_mode.py), [test_codex_workspace_writes.py](../tests/see_what_the_sandbox_stops/test_codex_workspace_writes.py)

- With `workspace-write` or `danger-full-access`, my setup says Plan mode can still write and suggests `--sandbox read-only`. <!-- test_codex_plan_mode.py::test_each_explicit_writable_snapshot_gives_plan_mode_advice_in_setup, test_codex_plan_mode.py::test_discovered_sandbox_advice_formats_the_flag_for_each_report -->
- That guidance stays out in `read-only`, without a sandbox mode, or with a profile selected. <!-- test_codex_plan_mode.py::test_each_explicit_writable_snapshot_gives_plan_mode_advice_in_setup, test_codex_workspace_writes.py::test_workspace_profile_finding_names_the_setting_and_keeps_the_workspace_write_words -->

### Codex `writable_roots` that list the project's `.codex` folder
Tests: [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py), [test_parent_root.py](../tests/see_what_the_sandbox_stops/test_parent_root.py)

- With `--workspace`, I see a finding when `writable_roots` lists the project's `.codex` folder, including through `~` or `..`. Removing the entry clears it. <!-- test_workspace.py::test_direct_grant_warns_once_and_keeps_the_unchecked_effects_visible, test_workspace.py::test_removing_direct_grant_leaves_parent_sibling_lookalike_and_narrower_roots_without_a_warning, test_workspace.py::test_equivalent_home_and_parent_spellings_identify_only_direct_grants -->
- A parent folder or a folder inside `.codex` gives no finding. Not checked says extra folders may reach outside my workspace. <!-- test_workspace.py::test_removing_direct_grant_leaves_parent_sibling_lookalike_and_narrower_roots_without_a_warning, test_workspace.py::test_extra_folder_gap_explains_outside_access_and_withheld_paths, test_workspace.py::test_removing_only_the_settings_folder_leaves_the_other_folder_unchecked -->
- Empty or inactive `writable_roots` give no finding. Neither do invalid ones or a selected profile, which leave a gap. <!-- test_workspace.py::test_inactive_empty_invalid_and_profile_cases -->
- When `HOME` isn't an absolute path, a `~/` entry is listed under Not checked. <!-- test_workspace.py::test_home_relative_root_with_unknown_home_keeps_independent_direct_grants, test_parent_root.py::test_known_parent_keeps_the_gap_for_an_independent_unresolved_home_root -->
- For this check, the scan opens no project files except `.codex/config.toml` in my folder and its Git parents. <!-- test_workspace.py::test_workspace_comparison_allows_only_project_config_in_discovery -->

### Choosing the project for the Codex `.codex` check with `--workspace`
Tests: [test_unlisted_settings.py](../tests/see_what_the_sandbox_stops/test_unlisted_settings.py), [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py)

- Without `--workspace`, or when a symlink or file prevents the comparison, Not checked says the project's `.codex` folder wasn't checked. <!-- test_unlisted_settings.py::test_active_writable_roots_give_a_gap_and_no_entry_or_risk, test_workspace.py::test_unusable_workspace_names_the_gap_even_with_a_differently_spelled_root, test_workspace.py::test_direct_grant_through_a_target_or_workspace_symlink_names_the_unresolved_path -->
- An entry that reaches `.codex` through another symlink or a relative path gives no finding, like an ordinary folder. <!-- test_workspace.py::test_missing_workspace_and_unresolved_aliases_name_the_boundary -->
- Giving `--workspace` twice is an error that shows neither path. <!-- test_workspace.py::test_repeated_workspace_is_rejected_without_disclosing_either_directory -->

### Codex settings folder (`CODEX_HOME`) in `writable_roots`
Tests: [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py)

- When `writable_roots` lists my Codex settings folder, I see which entries to remove, because that folder affects future sessions. <!-- test_workspace.py::test_settings_folder_message_names_the_list_entry_and_its_edit, test_workspace.py::test_repeated_settings_folder_lists_every_matching_position_together -->
- There is no project finding when `.codex` is my Codex home, or when stay-safe can't tell. A different folder still gets one. <!-- test_workspace.py::test_user_codex_home_is_outside_the_project_settings_check, test_workspace.py::test_different_home_spellings_use_directory_identity, test_workspace.py::test_missing_settings_directory_preserves_the_existing_parent_identity -->

### Legacy Codex `profile` selectors and the project `.codex` check
Tests: [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py)

- A project config with legacy profile settings still gets the `.codex` finding. The same settings in my user config leave a gap. <!-- test_workspace.py::test_project_profile_keys_preserve_the_direct_grant_finding, test_workspace.py::test_only_the_selected_workspace_config_ignores_its_legacy_selector, test_workspace.py::test_missing_project_settings_directory_preserves_the_user_selector_gaps -->
- When stay-safe can't tell whether a file is the project's config, Not checked says the grant wasn't checked. <!-- test_workspace.py::test_unavailable_project_config_identity_names_the_unchecked_grant -->

### Codex read limits on the elevated Windows sandbox
Tests: [test_windows_read_limits.py](../tests/see_what_the_sandbox_stops/test_windows_read_limits.py)

- With a file deny rule and the elevated Windows sandbox, Not checked says users report such limits don't hold, and how to test mine. <!-- test_windows_read_limits.py::test_the_forum_config_says_read_limits_are_reported_not_to_hold_on_the_elevated_windows_sandbox -->
- Without either one, that item stays out. My other findings are the same with or without the elevated sandbox. <!-- test_windows_read_limits.py::test_the_item_needs_the_elevated_windows_sandbox_and_a_deny_entry, test_windows_read_limits.py::test_the_forum_config_keeps_its_findings_and_permission_profiles_item -->

## [block_warned_servers] I can confirm a block for a Claude Code server that matches an open warning.
Issue: https://github.com/chalkbadger/stay-safe/issues/1708
Tests: [tests/block_warned_servers/](../tests/block_warned_servers/)

### Private review in the Claude Code plugin
Tests: [test_startup_offer.py](../tests/block_warned_servers/test_startup_offer.py), [test_block.py](../tests/block_warned_servers/test_block.py)

- The startup notice points me to `/stay-safe:block` for an affected pin and keeps my private arguments out of the notice. <!-- test_startup_offer.py::test_startup_points_to_private_review_without_disclosing_or_writing_the_entry -->
- When my user settings block the exact command and arguments, the notice says so. Blocking the server by name, or with different arguments, still gets the offer. <!-- test_startup_offer.py::test_startup_distinguishes_exact_user_blocks_from_remaining_offers -->
- I review blocks in a separate private terminal. Inside Claude Code or with redirected input, my settings stay unchanged and private arguments stay hidden. <!-- test_block.py::test_inside_claude_code_the_command_refuses_even_a_terminal, test_block.py::test_redirected_yes_cannot_preview_or_write -->
- Before I decide, I see the exact entry, that it starts next session, and that a changed command gets past it. <!-- test_block.py::test_preview_and_no_leave_user_settings_byte_identical -->
- Each command needs its own yes. If I say no or leave one unanswered, that entry isn't added. <!-- test_block.py::test_preview_and_no_leave_user_settings_byte_identical, test_block.py::test_each_command_needs_fresh_consent_in_the_default_home -->
- When I type yes, the plugin adds that entry to my user settings and keeps my other settings. <!-- test_block.py::test_yes_preserves_settings_and_explains_how_to_undo_just_this_entry, test_block.py::test_first_block_keeps_other_user_settings -->
- On POSIX, I see beforehand when the settings file's mode will change to 0600, and afterward how to restore it. <!-- test_block.py::test_existing_list_undo_restores_bytes_and_reports_posix_mode_before_consent -->
- The undo steps remove that entry, keep my later edits, and tell a new setting from a new file. <!-- test_block.py::test_undo_distinguishes_a_new_setting_from_a_new_file_and_keeps_later_edits, test_block.py::test_yes_preserves_settings_and_explains_how_to_undo_just_this_entry -->
- If the public data download fails, my settings are malformed, or I edit them while confirming, the plugin adds nothing. <!-- test_block.py::test_download_failure_stops_before_preview, test_block.py::test_unsafe_settings_and_concurrent_edits_are_preserved -->
- I get no offer for a server that is off, unpinned, at a fixed version or found in a plugin, or for a remote address or resolved warning. <!-- test_block.py::test_disabled_and_nonprintable_commands_have_no_preview, test_block.py::test_cached_plugin_server_is_discovered_but_withheld_from_private_review, test_block.py::test_no_offer_for_ambiguous_substituted_remote_resolved_or_fixed_servers -->
- I also get no offer when the command is unclear, such as one with a variable, or when project MCP data can't be read. <!-- test_block.py::test_disabled_and_nonprintable_commands_have_no_preview, test_block.py::test_no_offer_for_ambiguous_substituted_remote_resolved_or_fixed_servers, test_block.py::test_duplicate_keys_and_unread_sources_withhold_the_offer -->

## [receive_claude_code_worktree_warning] I can confirm tested Bash worktree removals with the plugin active.
Issue: https://github.com/chalkbadger/stay-safe/issues/1047
Tests: [tests/receive_claude_code_worktree_warning/](../tests/receive_claude_code_worktree_warning/)

### Decisions for tested Bash command text
Tests: [test_removal.py](../tests/receive_claude_code_worktree_warning/test_removal.py)

- The hook asks with the ignored-file warning and incident link for literal `git worktree remove` on its own or following a simple command separated by `&&`, `||`, `;`, `&`, `|`, `|&`, or a newline. Its configuration tells Claude Code to block the call if the invoked hook fails. <!-- test_removal.py::test_direct_worktree_removal_asks_without_approving_or_rewriting -->
- Listing worktrees gets no permission decision from the plugin. <!-- test_removal.py::test_listing_and_nondirect_input_get_no_added_decision -->

## [receive_codex_writable_root_warning] With the Codex plugin active, I see a warning when a patch targets an extra writable folder outside my project.
Issue: https://github.com/chalkbadger/stay-safe/issues/1046
Tests: [tests/receive_codex_writable_root_warning/](../tests/receive_codex_writable_root_warning/)

### Local patches and the Codex home's legacy write list
Tests: [test_edit_warning.py](../tests/receive_codex_writable_root_warning/test_edit_warning.py)

- The message names the matching folder as configured and points to the setting to change. <!-- test_edit_warning.py::test_patch_operations_show_the_configured_folder_and_how_to_remove_it -->
- For an add, update, delete or move, the hook returns a `systemMessage` and leaves the test targets untouched. <!-- test_edit_warning.py::test_patch_operations_show_the_configured_folder_and_how_to_remove_it -->
- The hook parses the settings and reports the match without opening a socket or launching a command. <!-- test_edit_warning.py::test_bundled_reader_warns_without_using_project_modules -->
- Patches inside the project or outside the listed folders get no writable-folder warning. <!-- test_edit_warning.py::test_edits_inside_project_or_outside_listed_folders_stay_quiet -->
- A configured permission profile or a non-workspace-write mode keeps the legacy write list quiet. <!-- test_edit_warning.py::test_legacy_list_stays_quiet_with_explicit_profile_or_other_sandbox_mode -->
- A later edit in the same folder is quiet until a new session. <!-- test_edit_warning.py::test_each_folder_warns_once_per_session -->
- When neither TOML reader is available, the hook reports the gap once per session. <!-- test_edit_warning.py::test_missing_readers_report_the_gap_once_per_session -->
- Invalid write settings get one inspection-gap notice per session. <!-- test_edit_warning.py::test_invalid_write_settings_report_the_gap_once_per_session -->
- A hook failure leaves Codex in charge of the call. <!-- test_edit_warning.py::test_registered_hook_is_synchronous_and_continues_on_failure -->

## [see_what_my_hooks_can_do] I see what my hooks can do.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_what_my_hooks_can_do/](../tests/see_what_my_hooks_can_do/)

### Shared by these checks
Tests: [test_claude_programs.py](../tests/see_what_my_hooks_can_do/test_claude_programs.py), [test_prismor_hook_badges.py](../tests/see_what_my_hooks_can_do/test_prismor_hook_badges.py), [test_hook_output.py](../tests/see_what_my_hooks_can_do/test_hook_output.py), [test_hook_exit_code_hidden.py](../tests/see_what_my_hooks_can_do/test_hook_exit_code_hidden.py), [test_worm_hooks.py](../tests/see_what_my_hooks_can_do/test_worm_hooks.py), [test_claude_skill_hooks.py](../tests/see_what_my_hooks_can_do/test_claude_skill_hooks.py), [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py), [test_monitor_hook_coverage.py](../tests/see_what_my_hooks_can_do/test_monitor_hook_coverage.py), [test_file_hook_coverage.py](../tests/see_what_my_hooks_can_do/test_file_hook_coverage.py)

- My hook commands, arguments, web addresses and private skill names stay out of the report. Exceptions are known worm commands, endings such as `|| true`, and an agent launch's checks-off option and project script name. <!-- test_claude_programs.py::test_a_command_hook_on_any_event_is_listed_with_its_command_withheld, test_claude_programs.py::test_http_and_mcp_hooks_are_labelled_by_kind_and_event, test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps, test_prismor_hook_badges.py::test_installer_command_and_paths_are_withheld_in_all_three_formats, test_hook_output.py::test_every_format_shows_the_sentence_and_withholds_the_command_and_address, test_hook_exit_code_hidden.py::test_the_headline_counts_and_exit_status_stay_and_only_the_ending_of_the_command_is_shown, test_worm_hooks.py::test_a_matching_loader_names_mini_shai_hulud_in_markdown_and_json, test_claude_skill_hooks.py::test_a_private_skill_name_and_frontmatter_stay_out_of_shared_reports -->
- Files I select with `--config` are checked separately, each with its own hook switch, address allowlist, permissions and sandbox. <!-- test_claude_program_risks.py::test_an_empty_http_allowlist_does_not_block_hooks_in_another_selected_file, test_claude_program_risks.py::test_explicit_files_keep_their_own_disable_flag, test_monitor_hook_coverage.py::test_monitor_coverage_combines_discovered_settings_and_keeps_selected_files_separate, test_monitor_hook_coverage.py::test_selected_files_do_not_share_permissions_but_discovered_hooks_do, test_file_hook_coverage.py::test_discovery_combines_sandbox_settings_while_selected_files_keep_separate_snapshots -->

### How the report lists my Claude Code hooks
Tests: [test_claude_programs.py](../tests/see_what_my_hooks_can_do/test_claude_programs.py)

- I see my hooks listed by event and position, with project hooks marked. <!-- test_claude_programs.py::test_a_command_hook_on_any_event_is_listed_with_its_command_withheld, test_claude_programs.py::test_http_and_mcp_hooks_are_labelled_by_kind_and_event, test_claude_programs.py::test_project_settings_mark_hooks_and_take_the_mode_from_other_files -->
- A misspelled event is listed as a gap, because its hooks aren't checked. The name is withheld. <!-- test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps -->

### Assay badges for Claude Code hooks that run Prismor's dispatcher from outside the project
Tests: [test_prismor_hook_badges.py](../tests/see_what_my_hooks_can_do/test_prismor_hook_badges.py)

- With Prismor's installer hooks in my settings, I see two linked Assay badges, their tested release and the data's publication date. <!-- test_prismor_hook_badges.py::test_installer_hooks_show_both_linked_guarded_badges_beside_their_settings_entry -->
- A project hook gets the badges when its Python and dispatcher paths are absolute and the dispatcher is outside the project. <!-- test_prismor_hook_badges.py::test_project_settings_with_a_relative_dispatcher_or_python_path_get_no_badges, test_prismor_hook_badges.py::test_project_settings_with_an_absolute_dispatcher_inside_the_project_get_no_badges, test_prismor_hook_badges.py::test_project_settings_with_an_absolute_dispatcher_outside_the_project_get_both_badges -->
- Prismor's dogfood hooks, its Codex dispatcher and commands outside the installer forms stay-safe recognizes get no badge. <!-- test_prismor_hook_badges.py::test_dogfood_codex_and_other_scripts_get_no_prismor_badge -->
- With missing or invalid Chalkbadger data, I see the data gap and no badges. <!-- test_prismor_hook_badges.py::test_unusable_data_keeps_the_existing_gap_and_exits_two_for_a_hook_only_scan -->

### Claude Code hook findings and how to remove a hook
Tests: [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py), [test_claude_advice.py](../tests/see_what_my_hooks_can_do/test_claude_advice.py), [test_keep_or_change.py](../tests/see_what_my_hooks_can_do/test_keep_or_change.py), [test_plugin_advice.py](../tests/see_what_my_hooks_can_do/test_plugin_advice.py), [test_claude_hosted.py](../tests/see_what_my_hooks_can_do/test_claude_hosted.py)

- A command hook gives a finding tied to its settings file, even when a file I select sets no permission mode. <!-- test_claude_program_risks.py::test_project_only_hook_is_reported_from_the_project_file_with_its_command_withheld, test_claude_program_risks.py::test_a_selected_command_hook_still_has_a_finding_without_a_mode, test_claude_program_risks.py::test_the_same_hook_in_user_settings_is_tied_to_the_user_file -->
- I see which hook to remove, and I'm told to check what it runs, including a script file or its `args`. <!-- test_claude_advice.py::test_program_settings_say_how_to_remove_them_and_where_to_look, test_claude_program_risks.py::test_an_exec_form_hook_points_to_its_args -->
- After I remove one of two hooks, the other is still reported. I see that other hooks can still run the same command. <!-- test_claude_program_risks.py::test_removing_one_of_two_command_hooks_keeps_the_other, test_keep_or_change.py::test_removing_one_of_two_hooks_keeps_the_other_call_at_the_same_event -->
- For a plugin's hook, I see where to turn the plugin off. <!-- test_plugin_advice.py::test_plugin_hook_advice_names_the_file_the_edit_and_what_turning_the_plugin_off_costs -->
- Removing the project hook from my cloud checkout clears its finding. <!-- test_claude_hosted.py::test_cloud_discovery_identifies_the_project_hook_and_its_removal -->
- An HTTP hook gives a network finding, because it sends event details such as commands, file paths and prompts. <!-- test_claude_program_risks.py::test_an_http_hook_is_a_network_finding_with_its_address_withheld -->
- An address that matches `allowedHttpHookUrls` keeps the finding, even when my other settings file has an empty list. <!-- test_claude_program_risks.py::test_a_matching_http_allowlist_keeps_the_network_finding_without_the_unchecked_wording, test_claude_program_risks.py::test_a_non_empty_http_allowlist_in_either_file_keeps_the_network_finding -->
- When stay-safe can't check the match, or one list is invalid, I still see the finding and that the match wasn't checked. <!-- test_claude_program_risks.py::test_an_http_hook_names_the_allowlist_it_did_not_check, test_claude_program_risks.py::test_an_unchecked_http_pattern_or_address_keeps_the_network_finding, test_claude_program_risks.py::test_an_invalid_http_allowlist_beside_an_empty_list_keeps_the_network_finding -->
- When the lists checked are empty together, or none of their patterns match, the hook is listed as blocked. A gap names other settings that could add patterns. <!-- test_claude_program_risks.py::test_an_unmatched_http_allowlist_blocks_the_hook_with_an_unread_settings_gap, test_claude_program_risks.py::test_the_http_allowlist_gap_names_a_partial_block_across_settings_files, test_claude_program_risks.py::test_http_hook_setup_shows_allowlist_state_and_omits_the_blocked_hooks_effect -->
- With a mix of HTTP hooks, Setup marks the blocked one and the finding keeps the others. <!-- test_claude_program_risks.py::test_mixed_http_hooks_report_the_block_by_position_and_keep_the_other_hooks_in_the_finding, test_claude_program_risks.py::test_setup_gives_each_mixed_http_hook_its_own_line -->

### What a Claude Code pre-tool hook receives and can decide
Tests: [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py), [test_pretool_command_permission.py](../tests/see_what_my_hooks_can_do/test_pretool_command_permission.py), [test_claude_hook_fields.py](../tests/see_what_my_hooks_can_do/test_claude_hook_fields.py), [test_pretool_guard.py](../tests/see_what_my_hooks_can_do/test_pretool_guard.py), [test_auto_mode_hook_ask.py](../tests/see_what_my_hooks_can_do/test_auto_mode_hook_ask.py)

- I see that a `PreToolUse` command hook gets the tool's name and arguments, and can block, change or approve the call without asking me. <!-- test_claude_program_risks.py::test_a_hook_that_can_approve_tool_calls_says_so_in_the_finding, test_pretool_command_permission.py::test_one_reviewing_program_sees_arguments_and_can_stop_change_or_approve_the_call, test_pretool_command_permission.py::test_a_lone_pretool_command_receives_input_with_or_without_launcher_arguments, test_pretool_command_permission.py::test_two_eligible_pretool_commands_each_receive_the_inputs_for_their_matching_calls, test_claude_program_risks.py::test_command_hooks_match_the_permission_explanation_to_triggers_and_edit_locations -->
- Beside a permission-request hook, I see that the pre-tool hook is the one that can also block the call. <!-- test_pretool_command_permission.py::test_mixed_hook_types_share_one_permission_explanation_and_identify_who_can_block -->
- Background, invalid and turned-off pre-tool hooks aren't said to approve calls. <!-- test_pretool_command_permission.py::test_only_matching_foreground_pretool_commands_get_the_permission_explanation, test_claude_program_risks.py::test_a_background_pre_tool_use_command_cannot_decide, test_claude_hook_fields.py::test_every_malformed_field_drops_the_approval_claim_on_command_and_http_hooks -->
- A prompt or agent hook on `PreToolUse` or `PermissionRequest` is listed without a finding. <!-- test_claude_program_risks.py::test_prompt_and_agent_hooks_on_decision_events_state_their_effect -->
- I see that Claude Code can run a project's hooks without asking me to trust the folder, such as in a `claude -p` run. <!-- test_claude_program_risks.py::test_project_only_hook_is_reported_from_the_project_file_with_its_command_withheld, test_pretool_command_permission.py::test_project_trust_names_the_hook_even_after_mentioning_its_program_and_rules, test_pretool_command_permission.py::test_project_trust_covers_every_hook_when_the_file_also_has_hooks_for_other_events -->
- I see that a guard hook works in clients that load it. I'm told to check each client and enforce shared rules outside Claude Code. <!-- test_pretool_guard.py::test_one_guard_note_follows_the_deciding_hook_that_receives_bash_input, test_pretool_guard.py::test_file_guards_keep_the_write_warning_and_only_get_the_client_condition, test_pretool_guard.py::test_user_project_selected_local_managed_and_plugin_guards_share_the_limits -->
- For a guard on Bash calls, I see why checking command text misses commands inside scripts and cannot enforce file write limits, and how to add or check a sandbox write block. <!-- test_pretool_guard.py::test_one_guard_note_follows_the_deciding_hook_that_receives_bash_input, test_pretool_guard.py::test_sandbox_steps_follow_the_bash_snapshot_and_share_matching_file_advice, test_pretool_guard.py::test_user_project_selected_local_managed_and_plugin_guards_share_the_limits -->
- Hooks that make no pre-tool decision, such as one on `Stop`, get neither note. <!-- test_pretool_guard.py::test_no_guard_advice_without_a_pretool_decision -->
- In auto mode, a pre-tool hook that can decide calls comes with another user's report of a call that ran without a prompt after a hook returned `ask`. The advised mode change clears it. <!-- test_pretool_guard.py::test_auto_mode_ask_warning_stays_before_the_guard_paragraph, test_auto_mode_hook_ask.py::test_grouped_pretool_hooks_report_one_skipped_prompt_and_the_advised_edit_clears_it, test_auto_mode_hook_ask.py::test_auto_mode_hook_warning_and_source_are_in_json_and_sarif, test_auto_mode_hook_ask.py::test_project_hook_uses_the_applied_auto_mode_and_the_advised_edit_clears_it, test_auto_mode_hook_ask.py::test_hook_in_a_selected_file_with_built_in_auto_loses_the_warning_after_the_advised_edit -->
- That warning stays out for a standalone ask rule, a prompt or permission-request hook, and a hook that is off, blocked, invalid or in the background. <!-- test_auto_mode_hook_ask.py::test_auto_mode_without_a_pretool_permission_decision_has_no_hook_ask_warning -->
- With unread local settings, that warning stays out and I see the gap. <!-- test_auto_mode_hook_ask.py::test_unread_local_settings_leave_the_hook_listed_without_the_auto_mode_warning -->

### Keeping a Claude Code pre-tool hook I rely on
Tests: [test_keep_a_pretool_hook.py](../tests/see_what_my_hooks_can_do/test_keep_a_pretool_hook.py)

- When I rely on a project's pre-tool hook, I'm told to move it to user or managed settings, where the repository can't change it. <!-- test_keep_a_pretool_hook.py::test_a_project_hook_can_be_kept_and_moved_out_of_the_project, test_keep_a_pretool_hook.py::test_several_project_hooks_are_moved_together, test_keep_a_pretool_hook.py::test_beside_a_permission_request_hook_the_advice_counts_and_names_only_pretool_hooks, test_keep_a_pretool_hook.py::test_the_placement_changes_no_count_status_or_withheld_command_in_any_format -->
- For a guard I rely on in my user settings, I'm told to keep it there. For a file I select, I'm told to keep such a hook in user or managed settings. <!-- test_keep_a_pretool_hook.py::test_several_user_hooks_are_kept_where_they_are, test_keep_a_pretool_hook.py::test_a_user_hook_can_be_kept_without_being_moved, test_keep_a_pretool_hook.py::test_several_hooks_in_selected_files_share_the_keep_advice_and_one_limit, test_keep_a_pretool_hook.py::test_a_selected_file_says_where_to_keep_the_hook_and_how_to_remove_it -->
- I see that a project's `disableAllHooks`, or a policy that allows managed hooks only, can stop my hook unless it is in managed settings. <!-- test_keep_a_pretool_hook.py::test_the_managed_settings_limit_is_stated_once_per_report, test_keep_a_pretool_hook.py::test_a_plugin_hook_leaves_the_limit_for_my_own_hook -->
- A permission-request hook alone gets just removal advice, and so do hooks in a hosted session. <!-- test_keep_a_pretool_hook.py::test_a_permission_request_hook_alone_gets_no_keep_advice, test_keep_a_pretool_hook.py::test_a_selected_file_in_a_hosted_session_keeps_only_the_removal_sentence, test_keep_a_pretool_hook.py::test_a_hosted_session_keeps_only_the_removal_sentence -->

### When a Claude Code pre-tool hook fails or times out
Tests: [test_command_hook_failure.py](../tests/see_what_my_hooks_can_do/test_command_hook_failure.py), [test_claude_hook_timeout.py](../tests/see_what_my_hooks_can_do/test_claude_hook_timeout.py), [test_hook_exit_code_hidden.py](../tests/see_what_my_hooks_can_do/test_hook_exit_code_hidden.py), [test_missing_hook_script.py](../tests/see_what_my_hooks_can_do/test_missing_hook_script.py)

- For a working pre-tool command or HTTP hook that Claude Code waits for, I see whether a failure blocks the call or lets it continue, which `onFailure` decides. <!-- test_command_hook_failure.py::test_each_command_hook_explains_its_own_failure_policy, test_claude_hook_timeout.py::test_a_pretooluse_http_hook_says_what_happens_when_it_fails, test_claude_hook_timeout.py::test_each_http_hook_says_what_its_own_failure_does -->
- In bypass mode, I see that a call can run without asking after a hook fails, including a cached plugin's hook. <!-- test_command_hook_failure.py::test_bypass_and_on_failure_determine_what_a_failed_pretool_hook_does, test_command_hook_failure.py::test_a_cached_plugin_hook_explains_bypass_failure_and_keeps_its_plugin_advice -->
- In a normal scan, when my project's mode, such as `default` or `plan`, replaces my bypass mode, I see that normal permission checks apply in terminal sessions here. <!-- test_command_hook_failure.py::test_project_startup_restores_normal_hook_checks_until_i_remove_the_mode -->
- I see that these failure rules need Claude Code 2.1.295 or later and apply outside Code Mode. <!-- test_command_hook_failure.py::test_http_and_command_findings_share_the_version_and_code_mode_scope -->
- With `onFailure` unset, I see that some Windows shell hooks block instead when Git Bash is missing. A hook with `args` gets no such note. <!-- test_command_hook_failure.py::test_command_findings_in_two_selected_files_share_the_windows_exception, test_command_hook_failure.py::test_an_exec_form_hook_gets_no_windows_shell_exception -->
- Hooks on other events, and pre-tool hooks that are invalid, off or in the background, get no failure advice. <!-- test_command_hook_failure.py::test_only_valid_foreground_pretooluse_hooks_get_failure_advice, test_command_hook_failure.py::test_a_background_hook_beside_a_foreground_hook_gets_no_failure_advice, test_claude_hook_timeout.py::test_an_invalid_turned_off_or_other_event_http_hook_says_nothing_about_failure -->
- When a hook command hides its failure, such as with `|| true` at the end, I see that a crash lets the call through and what to change. For a plugin, I'm told to ask its author. <!-- test_hook_exit_code_hidden.py::test_a_command_that_always_exits_zero_says_a_crash_lets_the_call_through_and_what_to_change, test_hook_exit_code_hidden.py::test_a_plugin_hook_that_always_exits_zero_asks_its_author_for_the_change, test_hook_exit_code_hidden.py::test_other_endings_and_shells_keep_the_failure_advice -->
- With an unread `.claude/settings.local.json`, I see that a hook set to block works as long as hooks stay on, because that file can turn them off. <!-- test_command_hook_failure.py::test_a_blocking_hook_says_unread_local_settings_can_turn_hooks_off, test_command_hook_failure.py::test_one_blocking_hook_finding_keeps_the_unread_local_note_in_check -->
- In a normal scan, when a hook's absolute or `~/` script is missing, I see that the hook fails each time it runs. Restoring the file clears this. <!-- test_missing_hook_script.py::test_missing_script_is_named_at_its_hook_without_exposing_its_path, test_missing_hook_script.py::test_three_missing_pretool_scripts_share_title_and_scope_but_keep_each_hook_effect, test_missing_hook_script.py::test_missing_guard_script_replaces_the_decision_in_the_headline_and_overview, test_missing_hook_script.py::test_missing_stop_script_replaces_the_effect_in_the_headline_and_overview, test_missing_hook_script.py::test_post_tool_and_stop_hooks_report_a_missing_script -->
- Evidence for a hook with a missing script leaves out what the hook could do. A working hook beside it keeps its effect. <!-- test_missing_hook_script.py::test_mixed_script_paths_keep_the_decision_for_the_working_hook, test_missing_hook_script.py::test_missing_scripts_list_their_location_without_capability_in_both_reports, test_missing_hook_script.py::test_missing_stop_script_has_no_goal_story_or_incident_citation, test_missing_hook_script.py::test_missing_stop_entry_describes_running_the_command_and_deleting_the_hook, test_missing_hook_script.py::test_missing_background_pretool_and_permission_request_entries_describe_running_the_command, test_missing_hook_script.py::test_mixed_stop_scripts_preserve_only_the_working_hooks_effect, test_missing_hook_script.py::test_present_guard_script_keeps_its_decision_and_entry -->
- Relative paths, shell expressions, commands with arguments and plugin hooks get no missing-script notice. Neither do selected files, hosted sessions or hooks that are off, invalid or blocked. <!-- test_missing_hook_script.py::test_ambiguous_and_exec_form_commands_get_no_missing_script_sentence, test_missing_hook_script.py::test_working_script_with_argument_keeps_its_hook_effect, test_missing_hook_script.py::test_selected_and_hosted_settings_get_no_missing_script_sentence, test_missing_hook_script.py::test_turned_off_invalid_and_never_running_hooks_get_no_missing_script_sentence, test_missing_hook_script.py::test_managed_hooks_only_suppresses_the_missing_script_sentence, test_missing_hook_script.py::test_plugin_hook_gets_no_missing_script_sentence -->

### Codex hooks: what they start and what happens when they fail
Tests: [test_hooks.py](../tests/see_what_my_hooks_can_do/test_hooks.py), [test_codex_hook_failure.py](../tests/see_what_my_hooks_can_do/test_codex_hook_failure.py)

- A hook with an empty `command` and a Windows command is still reported as able to start a program. <!-- test_hooks.py::test_windows_command_alone_reports_program -->
- When a `PreToolUse` hook fails, I see that Codex runs the call anyway unless `onFailure` is `"block"`, which needs Codex 0.173.0 or later. <!-- test_codex_hook_failure.py::test_a_pretooluse_hook_without_onfailure_says_a_failed_check_lets_the_call_run, test_codex_hook_failure.py::test_my_story_adding_onfailure_block_says_a_failed_check_stops_the_call, test_codex_hook_failure.py::test_an_mcp_tool_hook_shows_its_failure_behavior_in_my_setup -->
- I see that `onFailure` does nothing for a hook Codex skips, such as an untrusted project hook. <!-- test_codex_hook_failure.py::test_a_pretooluse_hook_without_onfailure_says_a_failed_check_lets_the_call_run, test_codex_hook_failure.py::test_my_story_adding_onfailure_block_says_a_failed_check_stops_the_call -->
- With a mix of hooks, I see that the ones without `"block"` let the call run and that a background hook can't stop it. <!-- test_codex_hook_failure.py::test_hooks_with_and_without_block_say_which_ones_let_the_call_run, test_codex_hook_failure.py::test_a_background_hook_beside_blocking_hooks_never_says_a_failed_check_stops_the_call -->
- An unrecognized `onFailure` value on a `PreToolUse` hook is listed under Not checked. <!-- test_codex_hook_failure.py::test_an_unknown_onfailure_value_is_not_checked -->
- Hooks that can't stop a call, such as background hooks, get no failure advice. <!-- test_codex_hook_failure.py::test_hooks_that_cannot_stop_a_call_get_no_failure_text -->
- For a foreground `PreToolUse` command hook, I'm told to check `sandbox_mode` for commands Codex types into an open terminal. <!-- test_codex_hook_failure.py::test_only_findings_with_synchronous_pretooluse_commands_explain_terminal_scope -->

### Codex hooks that request workspace roots
Tests: [test_codex_workspace_roots.py](../tests/see_what_my_hooks_can_do/test_codex_workspace_roots.py)

- When a hook on `PreToolUse`, `PostToolUse`, `Stop` or `SubagentStop` requests workspace roots, I see which hook it is and how to turn that off. <!-- test_codex_workspace_roots.py::test_requests_identify_the_event_handler_and_opt_out, test_codex_workspace_roots.py::test_two_mcp_requests_share_the_explanation_and_opt_out, test_codex_workspace_roots.py::test_home_and_system_files_keep_separate_requests, test_codex_workspace_roots.py::test_selected_project_request_keeps_the_checkout_warning -->
- For an MCP tool, I see that its argument template selects what the tool gets. <!-- test_codex_workspace_roots.py::test_requests_identify_the_event_handler_and_opt_out, test_codex_workspace_roots.py::test_two_mcp_requests_share_the_explanation_and_opt_out -->
- A missing or false flag gives no request, and neither does `true` on `SessionStart`. <!-- test_codex_workspace_roots.py::test_unrequested_or_unsupported_roots_stay_out -->
- A malformed `includeWorkspaceRoots` is listed under Not checked. <!-- test_codex_workspace_roots.py::test_bad_flags_leave_the_program_and_failure_policy_visible -->

### Claude Code hooks whose output can tell Claude what to install or run
Tests: [test_hook_output.py](../tests/see_what_my_hooks_can_do/test_hook_output.py)

- For a `SessionStart` command hook that Claude Code waits for, I see that its plain-text output, when it succeeds, can tell Claude to install or run something. <!-- test_hook_output.py::test_a_command_hook_whose_plain_output_claude_reads_gets_the_sentence_in_settings_and_plugins, test_hook_output.py::test_each_of_several_such_hooks_is_named_in_its_sentence, test_hook_output.py::test_every_format_shows_the_sentence_and_withholds_the_command_and_address -->
- Hooks on `PreToolUse`, `PostToolUse` or `Stop` get no such warning, and neither does a project startup hook of plain `true` or `pwd`. <!-- test_hook_output.py::test_a_hook_whose_plain_output_claude_doesnt_add_gets_no_sentence, test_hook_output.py::test_a_project_startup_hook_that_stay_safe_reads_as_true_or_pwd_gets_no_sentence -->

### Claude Code hooks that keep Claude, a subagent or a teammate working
Tests: [test_claude_hook_effects.py](../tests/see_what_my_hooks_can_do/test_claude_hook_effects.py)

- For a command or HTTP hook on `Stop`, `SubagentStop` or `TeammateIdle`, I see that it can keep Claude, a subagent or a teammate working. <!-- test_claude_hook_effects.py::test_each_event_gets_the_effect_the_pinned_table_gives_it_and_no_other, test_claude_hook_effects.py::test_a_stop_command_hook_says_it_can_block_stopping_and_a_notification_one_does_not -->
- A command or HTTP hook on `TaskCompleted` can keep a task open, and one on `TaskCreated` can cancel it. <!-- test_claude_hook_effects.py::test_each_event_gets_the_effect_the_pinned_table_gives_it_and_no_other -->
- Prompt and agent hooks that can block `Stop` or `SubagentStop` get the same warning. On `TeammateIdle`, a prompt hook needs `continueOnBlock` set to `true`. <!-- test_claude_hook_effects.py::test_prompt_and_agent_hooks_get_the_effect_the_docs_give_their_event, test_claude_hook_effects.py::test_the_teammate_sample_shows_each_hook_that_keeps_the_teammate_working -->
- I see which hook to delete to stop it sending Claude or a teammate back to work. <!-- test_claude_hook_effects.py::test_a_stop_command_hook_gets_its_own_entry_with_the_edit, test_claude_hook_effects.py::test_the_teammate_sample_shows_each_hook_that_keeps_the_teammate_working -->
- Hooks that are off, invalid or in the background aren't said to keep work going. <!-- test_claude_hook_effects.py::test_each_decision_belongs_to_its_own_stop_handler, test_claude_hook_effects.py::test_a_disabled_teammate_hook_gets_no_entry, test_claude_hook_effects.py::test_a_disabled_stop_hook_does_not_say_it_can_block_stopping, test_claude_hook_effects.py::test_a_disabled_prompt_hook_on_stop_does_not_say_it_can_block_stopping, test_claude_hook_effects.py::test_an_invalid_prompt_or_agent_hook_makes_no_effect_claim, test_claude_hook_effects.py::test_a_hook_with_an_invalid_field_makes_no_effect_claim, test_claude_hook_effects.py::test_a_wait_field_set_to_text_makes_no_effect_claim_on_any_of_the_five_events -->
- I see that an active `asyncRewake` hook on `Stop` can't block, but can wake Claude after it stops. <!-- test_claude_hook_effects.py::test_an_async_rewake_stop_hook_says_it_can_wake_claude_and_cites_the_goal_loop, test_claude_hook_effects.py::test_an_async_rewake_stop_hook_shows_the_wake_in_the_setting_and_setup, test_claude_hook_effects.py::test_an_async_rewake_stop_hook_beside_another_gets_an_entry_saying_it_can_wake_claude, test_claude_hook_effects.py::test_an_async_rewake_hook_on_subagent_stop_or_teammate_idle_says_nothing_about_waking -->
- For hooks that can keep work going, I see a related case where an unattended `/goal` run, rather than a settings hook, caused a loop. <!-- test_claude_hook_effects.py::test_a_hook_that_can_keep_work_going_cites_the_goal_loop_as_a_related_case, test_claude_hook_effects.py::test_a_hook_that_cannot_keep_work_going_cites_no_goal_loop, test_claude_hook_effects.py::test_an_async_rewake_stop_hook_says_it_can_wake_claude_and_cites_the_goal_loop, test_claude_hook_effects.py::test_a_stop_hook_turned_off_by_disable_all_hooks_cites_no_goal_loop, test_claude_hook_effects.py::test_the_saved_page_cites_the_goal_loop_for_a_stop_hook, test_claude_hook_effects.py::test_a_prompt_or_agent_hook_that_can_keep_work_going_cites_the_goal_loop, test_claude_hook_effects.py::test_a_prompt_or_agent_hook_that_cannot_keep_work_going_cites_no_goal_loop -->

### Advice for Claude Code startup hooks such as `true` and `pwd`
Tests: [test_startup_hook_choices.py](../tests/see_what_my_hooks_can_do/test_startup_hook_choices.py)

- For an active project startup hook that runs plain `true` or `pwd` in a POSIX shell, I see what it does and which hook to remove. <!-- test_startup_hook_choices.py::test_the_overview_pairs_each_startup_purpose_with_its_hook_number, test_startup_hook_choices.py::test_removing_either_startup_hook_preserves_the_other_and_can_be_undone, test_startup_hook_choices.py::test_removing_one_of_two_directory_hooks_only_stops_that_hook_from_supplying_the_directory, test_startup_hook_choices.py::test_a_single_startup_hook_is_not_offered_as_a_choice, test_startup_hook_choices.py::test_a_neighbor_requiring_its_own_advice_preserves_the_startup_decision, test_startup_hook_choices.py::test_other_commands_and_disabled_hooks_do_not_get_a_placeholder_or_directory_recommendation -->
- On the short screen I see when the project sets a startup hook. <!-- test_startup_hook_choices.py::test_the_short_screen_attributes_the_startup_hook_to_its_source -->
- Removing one leaves the others in place, and I see how to undo it. <!-- test_startup_hook_choices.py::test_removing_either_startup_hook_preserves_the_other_and_can_be_undone, test_startup_hook_choices.py::test_undo_restores_only_the_removed_handler, test_startup_hook_choices.py::test_removing_one_of_two_directory_hooks_only_stops_that_hook_from_supplying_the_directory -->
- For an unfamiliar project startup command, or `pwd` with a matcher such as `resume`, I see that its purpose is unknown and to keep it if I trust what it runs. <!-- test_startup_hook_choices.py::test_only_a_group_that_matches_startup_gets_the_session_start_explanation, test_startup_hook_choices.py::test_an_unrecognized_startup_command_keeps_the_trust_advice_and_its_stricter_option -->
- I see that the effect can differ on Windows without Git Bash. <!-- test_startup_hook_choices.py::test_the_explanation_says_it_may_not_hold_in_powershell -->

### Project startup hooks planted by a known worm
Tests: [test_worm_hooks.py](../tests/see_what_my_hooks_can_do/test_worm_hooks.py), [test_gemini_worm_hook.py](../tests/see_what_my_hooks_can_do/test_gemini_worm_hook.py)

- When a project startup hook runs `node .claude/setup.mjs`, I see that it matches the Mini Shai-Hulud worm's command and whether the file is a known copy. <!-- test_worm_hooks.py::test_a_matching_loader_names_mini_shai_hulud_in_markdown_and_json, test_worm_hooks.py::test_a_loader_with_the_published_sha256_is_named_and_another_is_not -->
- When the file is different, missing, unreadable, linked or over 1 MiB, I see that stay-safe didn't recognize it and why. <!-- test_worm_hooks.py::test_a_loader_with_the_published_sha256_is_named_and_another_is_not, test_worm_hooks.py::test_a_linked_claude_folder_is_not_followed_to_the_loader, test_worm_hooks.py::test_an_unrecognized_loader_gives_its_reason_and_no_match -->
- For `node .github/setup.js`, the AI Hulud worm's command, I see a warning from the command alone. stay-safe doesn't read that file. <!-- test_worm_hooks.py::test_the_ai_hulud_command_matches_without_opening_its_file, test_worm_hooks.py::test_any_matcher_counts_including_the_published_star -->
- A Gemini project startup hook with that command gets a warning too, until I remove it. <!-- test_gemini_worm_hook.py::test_gemini_known_startup_command_is_reported_as_a_signature_and_clears -->
- The same command in my user settings or a plugin gets no worm warning, and neither does a changed version of the command. <!-- test_worm_hooks.py::test_no_worm_warning_without_the_exact_project_startup_command -->
- I'm told to keep the project's hooks off until its maintainer has reviewed the hook and file. In a hosted session, I'm told to remove the hook. <!-- test_worm_hooks.py::test_a_matching_loader_names_mini_shai_hulud_in_markdown_and_json, test_worm_hooks.py::test_the_ai_hulud_command_matches_without_opening_its_file, test_worm_hooks.py::test_a_hosted_scan_says_the_cloud_workspace_and_gives_removal_advice -->
- I'm told to check `.vscode/tasks.json` for a task that starts the loader when VS Code opens the folder. Turning off or removing the hook leaves such a task in place. <!-- test_worm_hooks.py::test_each_worm_command_warns_about_the_vscode_task_local_and_hosted, test_worm_hooks.py::test_two_worm_hooks_get_one_vscode_warning_for_both, test_worm_hooks.py::test_the_vscode_warning_is_independent_of_the_folder_open_task_check -->
- When the hook is skipped or turned off, I still see the worm command and why the hook doesn't run. <!-- test_worm_hooks.py::test_a_skipped_startup_command_keeps_the_incident_and_explains_the_skip, test_worm_hooks.py::test_the_skip_note_identifies_the_affected_startup_hook_beside_a_working_one, test_worm_hooks.py::test_a_hook_turned_off_by_disable_all_hooks_is_not_described_as_running -->
- For a file I select, Not checked names the worm command and says stay-safe doesn't know which project the file belongs to. <!-- test_worm_hooks.py::test_each_selected_startup_gap_respects_its_own_hook_switch, test_worm_hooks.py::test_a_selected_file_keeps_the_program_finding_and_says_the_file_was_not_checked -->
- The check starts no program and opens no network connection. <!-- test_worm_hooks.py::test_the_check_starts_nothing_and_opens_no_connection -->

### Claude Code project hooks after a branch checkout
Tests: [test_claude_branch_hooks.py](../tests/see_what_my_hooks_can_do/test_claude_branch_hooks.py)

- For command hooks in my project's settings, I see that they come from the branch that's checked out, and that active ones can run with my permissions at their next matching event. <!-- test_claude_branch_hooks.py::test_prismor_before_the_fix_says_a_branch_runs_its_hooks_and_the_prompt_hook_can_reject_prompts, test_claude_branch_hooks.py::test_a_skipped_hook_keeps_its_repair_and_branch_warning_with_the_reason -->
- I'm told to read the branch's `.claude/` and hook-script changes first, or review it with project hooks off. <!-- test_claude_branch_hooks.py::test_prismor_before_the_fix_says_a_branch_runs_its_hooks_and_the_prompt_hook_can_reject_prompts, test_claude_branch_hooks.py::test_a_skipped_hook_keeps_its_repair_and_branch_warning_with_the_reason -->
- My user hooks, files I select, hosted sessions and a project file that turns hooks off get no branch warning. <!-- test_claude_branch_hooks.py::test_a_hosted_scan_gets_no_branch_text, test_claude_branch_hooks.py::test_a_selected_file_gets_no_branch_text, test_claude_branch_hooks.py::test_a_hook_in_user_settings_gets_no_branch_text_but_can_still_reject_prompts, test_claude_branch_hooks.py::test_a_project_file_that_turns_hooks_off_gets_no_branch_text -->
- When my local settings file is unread, I see that it could turn these hooks off and how to check it separately. <!-- test_claude_branch_hooks.py::test_the_skipped_local_file_note_points_to_a_separate_scan, test_claude_branch_hooks.py::test_a_selected_local_file_reports_its_disabled_hook -->

### Codex project hooks after a branch checkout
Tests: [test_codex_branch_hooks.py](../tests/see_what_my_hooks_can_do/test_codex_branch_hooks.py)

- When I select my project's `.codex/config.toml` with `--workspace`, I see that its command hook comes from the checked-out branch and to read the branch's changes. <!-- test_codex_branch_hooks.py::test_my_project_hook_says_its_script_comes_from_the_checked_out_branch -->
- I see that Codex's approval covers the hook's entry, including its command, while the script it runs can change without a new approval. <!-- test_codex_branch_hooks.py::test_my_project_hook_says_its_script_comes_from_the_checked_out_branch -->
- My user config, another project's file and hooks that run no command get no branch warning. Neither does a scan without `--workspace`. <!-- test_codex_branch_hooks.py::test_a_project_hook_selected_without_workspace_gets_no_branch_text, test_codex_branch_hooks.py::test_another_projects_codex_config_beside_my_workspace_gets_no_branch_text, test_codex_branch_hooks.py::test_a_user_config_hook_gets_no_branch_text, test_codex_branch_hooks.py::test_a_project_file_whose_hooks_run_no_command_gets_no_branch_text, test_codex_branch_hooks.py::test_a_hook_file_stay_safe_can_match_either_way_gets_no_match_item -->
- When stay-safe can't tell whether a file with a command hook belongs to my project, Not checked says the branch question is unanswered. <!-- test_codex_branch_hooks.py::test_a_hook_file_stay_safe_cannot_match_to_my_project_is_listed_under_not_checked -->

### Codex hooks found in my home or system folder
Tests: [test_codex_hooks_json.py](../tests/see_what_my_hooks_can_do/test_codex_hooks_json.py)

- Command hooks in my Codex home folder or `/etc/codex/hooks.json` are listed as programs, with no branch warning. <!-- test_codex_hooks_json.py::test_a_home_hook_shows_its_event_and_hides_its_command_without_branch_text, test_codex_hooks_json.py::test_a_system_hook_shows_its_event_and_source_without_the_command_or_branch_warning -->

### Codex hooks in a selected `hooks.json`
Tests: [test_codex_hooks_json.py](../tests/see_what_my_hooks_can_do/test_codex_hooks_json.py)

- A command hook in a `hooks.json` I select is listed as a program. With `--workspace`, my project's own file also gets the branch warning. <!-- test_codex_hooks_json.py::test_a_selected_hooks_json_lists_its_command_hook_as_a_program_without_branch_text, test_codex_hooks_json.py::test_my_project_hooks_json_says_its_script_comes_from_the_checked_out_branch, test_codex_hooks_json.py::test_another_folders_hooks_json_beside_my_workspace_gets_no_branch_text -->
- A malformed `hooks.json`, or fields stay-safe doesn't read, are listed under Not checked. <!-- test_codex_hooks_json.py::test_a_hooks_json_that_is_not_a_json_object_is_not_checked, test_codex_hooks_json.py::test_a_non_object_hooks_value_in_hooks_json_calls_for_a_json_object, test_codex_hooks_json.py::test_fields_stay_safe_does_not_read_in_a_hooks_json_are_not_checked -->

### Claude Code prompt hooks that can reject my prompt
Tests: [test_claude_branch_hooks.py](../tests/see_what_my_hooks_can_do/test_claude_branch_hooks.py)

- When a `UserPromptSubmit` command contains `exit 2` as separate words, even in quotes or a comment, I see that the hook can make Claude Code reject my prompt. <!-- test_claude_branch_hooks.py::test_prismor_before_the_fix_says_a_branch_runs_its_hooks_and_the_prompt_hook_can_reject_prompts, test_claude_branch_hooks.py::test_a_prompt_hook_rejects_prompts_only_with_exit_2_as_its_own_word, test_claude_branch_hooks.py::test_a_hook_in_user_settings_gets_no_branch_text_but_can_still_reject_prompts -->
- A command without `exit 2`, a background hook or a `PreToolUse` hook gets no such warning. <!-- test_claude_branch_hooks.py::test_prismor_after_the_fix_keeps_the_branch_text_without_the_rejected_prompt_text, test_claude_branch_hooks.py::test_a_prompt_hook_rejects_prompts_only_with_exit_2_as_its_own_word, test_claude_branch_hooks.py::test_a_background_or_other_event_hook_with_exit_2_gets_no_rejected_prompt_text, test_claude_branch_hooks.py::test_a_hosted_scan_of_a_background_prompt_hook_gets_no_rejected_prompt_text -->

### Claude Code hooks that run in the background or never run
Tests: [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py), [test_claude_programs.py](../tests/see_what_my_hooks_can_do/test_claude_programs.py), [test_edit_if_rule_may_skip_write.py](../tests/see_what_my_hooks_can_do/test_edit_if_rule_may_skip_write.py)

- I see that a background hook can't block, approve or rewrite a call. <!-- test_claude_program_risks.py::test_a_background_pre_tool_use_command_cannot_decide, test_claude_program_risks.py::test_an_eligible_async_hook_is_still_described_as_running_in_the_background -->
- Beside a background hook, the advice names the hook that can decide the call. <!-- test_claude_program_risks.py::test_repeated_hook_numbers_name_the_group_that_can_decide -->
- With an `if` rule, I see that a pre-tool hook runs just for matching calls. <!-- test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps, test_edit_if_rule_may_skip_write.py::test_an_http_pre_tool_hook_with_an_if_rule_says_in_its_entry_that_it_runs_only_for_matching_calls -->
- On an event without tool calls, such as `SessionStart`, a hook with an `if` rule never runs. It gives no finding, except a warning when it has a known worm command. <!-- test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps, test_claude_program_risks.py::test_hooks_that_never_run_give_no_finding_or_gap, test_claude_program_risks.py::test_a_skipped_async_hook_is_never_described_as_running_in_the_background -->

### Turning Claude Code hooks off and on with `disableAllHooks`
Tests: [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py), [test_claude_programs.py](../tests/see_what_my_hooks_can_do/test_claude_programs.py)

- With `disableAllHooks` on, my hooks stay listed as turned off, with their effects shown as what they would do if enabled. <!-- test_claude_program_risks.py::test_a_disabled_hook_states_its_effects_only_as_what_it_would_do_if_enabled, test_claude_programs.py::test_disable_all_hooks_turns_off_hooks_in_the_same_file, test_claude_program_risks.py::test_setup_gives_each_mixed_http_hook_its_own_line, test_claude_program_risks.py::test_selected_disabled_mixed_http_hooks_keep_both_list_items -->
- My project's setting overrides mine: `true` turns my user hooks off, and `false` keeps them on. <!-- test_claude_program_risks.py::test_a_project_false_reenables_a_user_hook, test_claude_program_risks.py::test_a_project_true_disables_a_user_hook_and_names_unread_overrides, test_claude_program_risks.py::test_turning_hooks_off_in_user_settings_does_not_override_the_project -->
- When hooks are off in a normal scan, I see that unread local or managed settings could turn them back on. <!-- test_claude_program_risks.py::test_a_project_true_disables_a_user_hook_and_names_unread_overrides -->
- With an invalid value, I see a gap and my hooks count as on. When my user value is the invalid one, a project `true` still turns them off. <!-- test_claude_program_risks.py::test_an_invalid_project_flag_is_a_gap_and_the_hooks_still_count, test_claude_program_risks.py::test_an_invalid_user_flag_under_a_project_true_says_the_hooks_are_off -->
- An MCP tool hook that can run gives a gap, because stay-safe doesn't check its server. A skipped hook is named beside a working one. <!-- test_claude_program_risks.py::test_an_mcp_tool_hook_is_a_gap_only_while_it_can_run, test_claude_program_risks.py::test_an_mcp_hook_gap_distinguishes_skipped_uncertain_and_working_handlers -->

### Hook types each Claude Code event supports
Tests: [test_claude_hook_pairs.py](../tests/see_what_my_hooks_can_do/test_claude_hook_pairs.py)

- When an event doesn't support a hook's type, such as an HTTP hook on `SessionStart`, I see that Claude Code skips the hook. <!-- test_claude_hook_pairs.py::test_each_event_and_type_pair_is_checked_against_the_pinned_table, test_claude_hook_pairs.py::test_an_http_hook_on_session_start_keeps_its_place_without_a_network_finding, test_claude_hook_pairs.py::test_a_supported_http_hook_keeps_its_finding_beside_an_unsupported_one -->
- On `PreSkillShellCommand`, I see that Claude Code can't run a prompt or agent hook, so it blocks each injected shell command that hook matches while hooks are on. <!-- test_claude_hook_pairs.py::test_prompt_and_agent_hooks_on_pre_skill_shell_command_say_they_block_matching_commands, test_claude_hook_pairs.py::test_a_project_setting_that_disables_a_user_skill_hook_drops_the_blocking_effect, test_claude_hook_pairs.py::test_a_disabled_prompt_or_agent_skill_hook_keeps_its_version_note_and_drops_the_blocking_effect -->
- Hooks on that event show that they need Claude Code v2.1.332 or later. <!-- test_claude_hook_pairs.py::test_a_command_hook_on_pre_skill_shell_command_is_recognized_with_its_version_and_filter, test_claude_hook_pairs.py::test_prompt_and_agent_hooks_on_pre_skill_shell_command_say_they_block_matching_commands, test_claude_hook_pairs.py::test_a_disabled_prompt_or_agent_skill_hook_keeps_its_version_note_and_drops_the_blocking_effect -->

### Hooks in forked Claude Code skills
Tests: [test_claude_skill_hooks.py](../tests/see_what_my_hooks_can_do/test_claude_skill_hooks.py)

- When a forked user or project skill defines hooks, I see a report that Claude Code 2.1.357 skipped such hooks, and which settings to use instead. <!-- test_claude_skill_hooks.py::test_forked_user_and_project_skills_with_hooks_get_guard_advice -->
- Inline skills, and forked skills without hooks, get no warning. <!-- test_claude_skill_hooks.py::test_forked_user_and_project_skills_with_hooks_get_guard_advice -->
- A normal scan covers skills in the project and at the checkout root, even when the project has no settings file. <!-- test_claude_skill_hooks.py::test_default_discovery_finds_a_project_with_just_a_skill, test_claude_skill_hooks.py::test_discovery_from_a_subdirectory_includes_checkout_root_skills -->
- A skill or skills folder that stay-safe can't read, or that is a link, is listed as a gap. <!-- test_claude_skill_hooks.py::test_unsupported_and_unreadable_frontmatter_get_scoped_gaps, test_claude_skill_hooks.py::test_linked_skill_folders_give_gaps_without_opening_a_skill_file, test_claude_skill_hooks.py::test_a_skill_directory_denied_access_leaves_its_sibling_inspected, test_claude_skill_hooks.py::test_an_unlistable_skills_root_gives_a_gap -->

### Claude Code pre-tool hooks whose `Edit` rule may miss `Write`
Tests: [test_edit_if_rule_may_skip_write.py](../tests/see_what_my_hooks_can_do/test_edit_if_rule_may_skip_write.py)

- When a hook has an `Edit` rule in `if` and a matcher such as `Edit|Write`, I see a report that Claude Code skipped such a hook for `Write`. <!-- test_edit_if_rule_may_skip_write.py::test_a_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report, test_edit_if_rule_may_skip_write.py::test_file_hook_and_mcp_checks_read_the_same_matcher, test_edit_if_rule_may_skip_write.py::test_an_http_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report -->
- I'm told to check the path in the hook's program, or in the service it calls, instead of in `if`. <!-- test_edit_if_rule_may_skip_write.py::test_a_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report, test_edit_if_rule_may_skip_write.py::test_an_http_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report -->
- A matcher for `Edit` alone, or a hook without an `Edit` rule in `if`, gets no such note. <!-- test_edit_if_rule_may_skip_write.py::test_a_hook_that_cannot_see_write_or_has_no_edit_if_rule_gets_no_write_note, test_edit_if_rule_may_skip_write.py::test_an_http_hook_that_cannot_see_write_or_has_no_edit_if_rule_gets_no_write_note -->

### Claude Code pre-tool hooks that cannot rewrite Monitor commands
Tests: [test_monitor_hook_coverage.py](../tests/see_what_my_hooks_can_do/test_monitor_hook_coverage.py)

- When a hook covers Bash but not `Monitor`, I see that Claude Code ignores its changes and approvals for `Monitor` commands. <!-- test_monitor_hook_coverage.py::test_matcher_limit_and_permission_appear_on_the_hook_in_every_report -->
- I see which allow rule or permission mode can let those commands run without asking. <!-- test_monitor_hook_coverage.py::test_matcher_limit_and_permission_appear_on_the_hook_in_every_report, test_monitor_hook_coverage.py::test_an_allow_rule_or_mode_can_trigger_the_note_in_its_own_snapshot -->
- I see whether to change the matcher or add a second hook with a `Monitor` rule. <!-- test_monitor_hook_coverage.py::test_bash_matchers_and_bash_if_rules_limit_rewriting_in_different_ways -->
- The note clears when a working hook in the same file, or another file in a normal scan, can change `Monitor` commands. <!-- test_monitor_hook_coverage.py::test_the_note_clears_when_another_handler_in_the_file_can_rewrite_monitor_calls, test_monitor_hook_coverage.py::test_monitor_coverage_combines_discovered_settings_and_keeps_selected_files_separate -->
- In a normal scan in auto mode, a working Bash hook keeps its Monitor note while the script for my `Bash|Monitor` hook is missing. Restoring the script clears it. <!-- test_monitor_hook_coverage.py::test_monitor_notes_only_describe_working_hooks_in_auto_mode -->
- Settings that don't let `Monitor` commands run unasked, such as a `Monitor` deny rule, give no note. <!-- test_monitor_hook_coverage.py::test_other_matchers_hooks_and_permissions_keep_their_original_findings -->
- In a normal scan, an allow rule in my user settings counts for project and plugin hooks too. <!-- test_monitor_hook_coverage.py::test_selected_files_do_not_share_permissions_but_discovered_hooks_do -->

### Claude Code pre-tool hooks that miss Bash writes
Tests: [test_file_hook_coverage.py](../tests/see_what_my_hooks_can_do/test_file_hook_coverage.py)

- When a pre-tool hook reaches file-editing tools but not Bash, I see that it misses files written by Bash commands. Without a `denyWrite` entry, I see how to add a sandbox write block. <!-- test_file_hook_coverage.py::test_hook_279b84_warning_and_sandbox_advice_appear_on_the_hook_in_every_report, test_file_hook_coverage.py::test_warning_tracks_which_calls_reach_each_deciding_pre_tool_hook -->
- Adding a second hook that sees Bash leaves the warning in place. <!-- test_file_hook_coverage.py::test_another_bash_hook_does_not_clear_the_file_hooks_warning -->
- A `denyWrite` entry doesn't clear it, because stay-safe can't tell which folder the hook guards. In the readable reports, I'm told to check that the entry covers it. <!-- test_file_hook_coverage.py::test_a_configured_deny_write_keeps_the_warning_and_asks_me_to_check_its_folder, test_file_hook_coverage.py::test_discovery_combines_sandbox_settings_while_selected_files_keep_separate_snapshots -->

### Invalid settings on a Claude Code hook
Tests: [test_claude_hook_fields.py](../tests/see_what_my_hooks_can_do/test_claude_hook_fields.py), [test_skipped_hook_fields.py](../tests/see_what_my_hooks_can_do/test_skipped_hook_fields.py)

- When `timeout`, `async`, `asyncRewake` or `onFailure` is invalid, I see which hook to repair and what value to use. <!-- test_claude_hook_fields.py::test_each_malformed_field_gives_one_gap_naming_the_field_event_group_and_hook, test_claude_hook_fields.py::test_each_documented_hook_type_gives_a_gap_for_a_malformed_failure_setting, test_claude_hook_fields.py::test_a_malformed_failure_setting_on_an_mcp_tool_hook_is_named, test_claude_hook_fields.py::test_markdown_tells_the_reader_which_hooks_to_repair, test_claude_hook_fields.py::test_a_timeout_of_zero_or_less_says_to_set_a_number_above_zero, test_claude_hook_fields.py::test_a_failure_setting_of_null_or_in_another_case_is_invalid, test_claude_hook_fields.py::test_ignore_is_not_a_failure_policy, test_claude_hook_fields.py::test_each_field_gap_and_hook_entry_give_the_repair_for_that_field, test_claude_hook_fields.py::test_one_hook_with_two_invalid_fields_gets_a_gap_for_each, test_claude_hook_fields.py::test_two_malformed_hooks_share_one_gap_and_the_valid_sibling_keeps_its_claim -->
- Other invalid settings, such as `shell`, `headers` or `continueOnBlock`, get the same kind of repair. <!-- test_claude_hook_fields.py::test_each_optional_field_gap_says_what_to_use_and_that_our_run_skipped_such_a_hook, test_skipped_hook_fields.py::test_container_fields_check_members_and_allow_empty_containers, test_skipped_hook_fields.py::test_invalid_hook_is_configured_only_and_valid_sibling_keeps_its_effect_and_edit, test_claude_hook_fields.py::test_prompt_continue_on_block_requires_a_boolean_and_leaves_runtime_unknown -->
- A `matcher` that isn't text marks the group's hooks invalid. I see a value that fits the event, or that the event takes no matcher. <!-- test_claude_hook_fields.py::test_a_malformed_matcher_marks_each_child_invalid_and_drops_its_approval_claim, test_claude_hook_fields.py::test_a_malformed_matcher_repair_fits_the_event, test_claude_hook_fields.py::test_every_event_gets_the_matcher_advice_the_pinned_table_gives_it, test_claude_hook_fields.py::test_an_event_without_matcher_support_says_claude_code_documents_none -->
- I see whether Claude Code skipped such a hook in stay-safe's test. For untested cases, the report says it can't tell whether the hook runs. <!-- test_claude_hook_fields.py::test_a_malformed_async_hook_keeps_its_finding_and_drops_the_decision_claim, test_claude_hook_fields.py::test_an_untested_hook_type_gets_no_claim_about_the_live_run, test_skipped_hook_fields.py::test_each_invalid_field_names_its_hook_and_limits_skip_evidence_to_observed_types, test_skipped_hook_fields.py::test_one_hook_keeps_observed_and_unobserved_field_outcomes_separate, test_skipped_hook_fields.py::test_sarif_gap_distinguishes_a_recorded_prompt_skip_from_an_unverified_agent -->
- An invalid pre-tool hook isn't said to approve calls, and an HTTP hook with invalid `headers` isn't said to send event details. <!-- test_claude_hook_fields.py::test_every_malformed_field_drops_the_approval_claim_on_command_and_http_hooks, test_claude_hook_fields.py::test_a_malformed_async_hook_keeps_its_finding_and_drops_the_decision_claim, test_skipped_hook_fields.py::test_http_finding_and_mcp_gap_do_not_say_the_invalid_hook_sends_or_calls -->
- A valid hook beside an invalid one keeps its own effect and edit. <!-- test_claude_hook_fields.py::test_the_two_hook_sample_gives_each_hook_its_own_entry, test_claude_hook_fields.py::test_two_malformed_hooks_share_one_gap_and_the_valid_sibling_keeps_its_claim, test_skipped_hook_fields.py::test_invalid_hook_is_configured_only_and_valid_sibling_keeps_its_effect_and_edit, test_skipped_hook_fields.py::test_removing_only_the_decision_hook_leaves_the_invalid_shell_to_fix -->
- Valid values give no gap, and neither does a field, other than `args`, that applies to another hook type, such as `async` on an HTTP hook. <!-- test_claude_hook_fields.py::test_fields_a_hook_type_does_not_document_are_not_checked_on_it, test_claude_hook_fields.py::test_valid_field_values_give_no_gap, test_skipped_hook_fields.py::test_repair_clears_only_the_field_gap_and_other_hook_types_ignore_the_field -->
- A turned-off hook keeps the repair, with no claim about whether Claude Code runs it. <!-- test_claude_hook_fields.py::test_a_disabled_hook_with_a_malformed_async_keeps_its_gap_and_drops_the_skip_note, test_skipped_hook_fields.py::test_disabled_hook_keeps_its_repair_without_a_runtime_note, test_skipped_hook_fields.py::test_sarif_gap_distinguishes_a_recorded_prompt_skip_from_an_unverified_agent -->

### Claude Code fields needed to interpret a handler
Tests: [test_claude_hook_field_table.py](../tests/see_what_my_hooks_can_do/test_claude_hook_field_table.py), [test_claude_hook_fields.py](../tests/see_what_my_hooks_can_do/test_claude_hook_fields.py), [test_claude_programs.py](../tests/see_what_my_hooks_can_do/test_claude_programs.py), [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py)

- A hook with a missing required field, or a malformed `if` or `args`, gives a gap in place of its finding. A valid hook beside it keeps its finding. <!-- test_claude_hook_field_table.py::test_required_handler_fields_reject_missing_or_wrong_typed_values, test_claude_hook_field_table.py::test_command_if_and_args_accept_their_documented_shapes, test_claude_hook_fields.py::test_args_on_an_http_hook_replace_the_network_finding_with_a_gap, test_claude_programs.py::test_malformed_hooks_name_the_field, test_claude_program_risks.py::test_a_handler_with_a_list_or_object_type_is_a_gap_beside_the_valid_hook -->

### Claude Code hook fields stay-safe ignores
Tests: [test_claude_hook_field_table.py](../tests/see_what_my_hooks_can_do/test_claude_hook_field_table.py)

- Apart from `args`, a field that belongs to another hook type leaves the report unchanged. So does a misspelled optional field name, so I see no warning about it. <!-- test_claude_hook_field_table.py::test_each_hook_type_has_the_fields_the_pinned_tables_document_and_no_others, test_claude_hook_field_table.py::test_a_field_documented_only_for_other_hook_types_leaves_the_report_unchanged, test_claude_hook_field_table.py::test_a_field_name_the_reference_does_not_list_leaves_the_report_unchanged -->

## [see_what_plugins_and_mcp_servers_add] I see what my plugins and MCP servers add.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_what_plugins_and_mcp_servers_add/](../tests/see_what_plugins_and_mcp_servers_add/)

### Shared by these checks
Tests: [test_plugin_hooks.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_hooks.py), [test_plugin_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_mcp_servers.py), [test_plugin_monitors.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_monitors.py), [test_user_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_user_mcp_servers.py), [test_project_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_project_mcp_servers.py), [test_codex_mcp_packages.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_mcp_packages.py), [test_install_record.py](../tests/see_what_plugins_and_mcp_servers_add/test_install_record.py), [test_cached_copy.py](../tests/see_what_plugins_and_mcp_servers_add/test_cached_copy.py), [test_plugin_programs.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_programs.py), [test_mcp_packages.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_packages.py), [test_mcp_toggles.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_toggles.py), [test_plugin_folders.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_folders.py), [test_local_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_local_mcp_servers.py), [test_enabled_plugins.py](../tests/see_what_plugins_and_mcp_servers_add/test_enabled_plugins.py), [test_plugin_switch.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_switch.py), [test_plugin_reads.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_reads.py)

- Private hook values, server arguments, addresses, credentials and install paths stay out of the report. <!-- test_plugin_hooks.py::test_a_plugin_command_hook_is_a_finding_that_names_the_cached_file_and_withholds_the_command, test_plugin_hooks.py::test_no_hook_value_install_folder_or_home_folder_reaches_any_format_or_the_saved_page, test_plugin_mcp_servers.py::test_project_and_plugin_servers_mark_loopback_and_private_hosts_and_withhold_addresses, test_plugin_mcp_servers.py::test_inline_servers_use_the_manifest_location_and_the_existing_disable_advice, test_plugin_monitors.py::test_a_monitor_is_a_finding_that_names_the_plugin_and_file_and_withholds_the_command, test_user_mcp_servers.py::test_a_stdio_and_an_http_server_are_listed_as_user_scope_with_arguments_and_addresses_withheld, test_project_mcp_servers.py::test_a_stdio_and_an_http_server_are_listed_and_their_values_stay_out_of_every_format, test_codex_mcp_packages.py::test_read_only_status_uses_configured_flags_and_env_without_showing_values, test_install_record.py::test_a_valid_record_adds_no_gap_and_keeps_every_private_path_out, test_cached_copy.py::test_no_format_shows_a_path_from_the_plugins_folder -->
- When a plugin's name is withheld, its server, monitor, skill, program and package names are withheld too. <!-- test_plugin_mcp_servers.py::test_a_withheld_plugin_id_hides_the_id_and_the_server_names, test_plugin_monitors.py::test_a_withheld_plugin_id_hides_the_monitor_and_skill_names, test_plugin_programs.py::test_a_withheld_plugin_id_hides_the_names_and_counts_them, test_mcp_packages.py::test_a_withheld_plugin_id_withholds_its_servers_package_names -->
- Server, monitor, skill and program names that don't look safe to share are withheld. <!-- test_plugin_monitors.py::test_a_name_outside_the_shareable_rule_is_withheld, test_mcp_toggles.py::test_an_unknown_name_in_enabled_mcp_servers_gives_one_gap_and_withholds_an_unshareable_name, test_plugin_programs.py::test_a_name_that_is_not_safe_to_show_is_counted_as_withheld, test_project_mcp_servers.py::test_a_server_name_outside_the_shareable_rule_is_withheld -->
- A plugin or MCP file stay-safe can't use, such as one with invalid content, is listed under Not checked. <!-- test_plugin_hooks.py::test_each_unusable_hooks_file_gives_one_gap, test_plugin_hooks.py::test_an_invalid_event_gives_the_same_gap_as_in_settings, test_plugin_hooks.py::test_a_plugin_hooks_gap_names_the_plugin_in_markdown, test_plugin_folders.py::test_a_regular_file_or_named_pipe_in_place_of_the_hooks_or_manifest_folder_gives_one_gap, test_plugin_mcp_servers.py::test_an_unusable_mcp_json_gives_one_gap, test_plugin_monitors.py::test_an_unusable_monitors_file_gives_one_gap, test_user_mcp_servers.py::test_an_unusable_file_gives_one_gap_and_no_servers, test_plugin_programs.py::test_a_symlinked_or_regular_file_bin_gives_one_gap_and_lists_nothing_through_it, test_plugin_programs.py::test_a_bin_folder_stay_safe_cannot_list_gives_one_gap, test_project_mcp_servers.py::test_unreadable_files_malformed_servers_and_header_helpers_are_not_checked -->
- Symbolic links in place of these files stay unfollowed, and I see that under Not checked. <!-- test_plugin_hooks.py::test_a_symlinked_hooks_file_or_folder_is_not_read, test_plugin_hooks.py::test_a_symlinked_manifest_file_or_folder_is_not_read, test_plugin_mcp_servers.py::test_a_symlinked_mcp_json_is_not_read, test_plugin_monitors.py::test_a_symlinked_monitors_file_or_folder_is_not_read, test_user_mcp_servers.py::test_a_symlinked_file_is_not_followed, test_plugin_programs.py::test_a_symlinked_or_regular_file_bin_gives_one_gap_and_lists_nothing_through_it, test_project_mcp_servers.py::test_a_symlinked_mcp_json_is_not_followed, test_install_record.py::test_a_symlinked_record_is_never_opened_and_its_target_is_never_read -->
- A missing hooks file, `bin/` folder, `~/.claude.json` or entry for this project adds no Not checked item. <!-- test_plugin_hooks.py::test_a_missing_hooks_file_gives_no_finding_and_no_gap, test_user_mcp_servers.py::test_a_missing_file_gives_no_gap, test_local_mcp_servers.py::test_a_project_with_no_entry_lists_no_local_servers_and_gives_no_gap, test_plugin_programs.py::test_a_missing_or_empty_bin_folder_lists_nothing_and_gives_no_gap -->
- A malformed server, or one that sets `headersHelper` outside local scope, is named under Not checked. <!-- test_plugin_mcp_servers.py::test_a_malformed_server_or_a_headers_helper_gives_one_gap_naming_the_server, test_user_mcp_servers.py::test_a_malformed_server_or_a_headers_helper_gives_a_gap_naming_the_server_and_the_file, test_project_mcp_servers.py::test_unreadable_files_malformed_servers_and_header_helpers_are_not_checked -->
- A server at `localhost` or a private IP address is marked that way, with the address withheld. <!-- test_plugin_mcp_servers.py::test_project_and_plugin_servers_mark_loopback_and_private_hosts_and_withhold_addresses, test_user_mcp_servers.py::test_a_loopback_or_private_host_is_marked_and_a_public_host_is_not, test_user_mcp_servers.py::test_bracketed_localhost_is_not_marked_private_but_ipv6_loopback_is -->
- A plugin I turn off adds no hook, server, monitor or program names to the report. <!-- test_enabled_plugins.py::test_a_turned_off_plugin_is_an_entry_with_no_gap, test_plugin_switch.py::test_the_plugin_switch_in_the_project_file_decides_whether_hooks_are_read, test_plugin_mcp_servers.py::test_a_plugin_that_is_installed_but_turned_off_shows_no_servers, test_plugin_monitors.py::test_a_plugin_that_is_installed_but_turned_off_shows_no_monitors, test_plugin_programs.py::test_a_plugin_that_is_installed_but_turned_off_lists_no_programs -->
- With `CLAUDE_CONFIG_DIR` set, stay-safe looks there for `.claude.json`, and for the plugin install record when a plugin is on. Its advice names that folder. <!-- test_user_mcp_servers.py::test_claude_config_dir_reads_the_file_there_and_names_it, test_user_mcp_servers.py::test_the_read_summary_names_the_claude_json_file_once, test_project_mcp_servers.py::test_the_advice_names_the_user_file_claude_config_dir_selects, test_install_record.py::test_claude_config_dir_chooses_the_folder_and_the_label -->
- Scanning plugins and MCP servers starts no process and doesn't connect to the servers. <!-- test_user_mcp_servers.py::test_the_scan_starts_no_process_and_opens_no_connection, test_project_mcp_servers.py::test_the_scan_starts_no_process_and_opens_no_connection, test_plugin_reads.py::test_a_plugin_scan_reads_its_configuration_and_referenced_hook_script_without_starting_a_process, test_plugin_reads.py::test_manifest_reads_the_nested_json_and_never_opens_rejected_targets_or_starts_a_process -->

### Finding published tests for listed MCP servers
Tests: [test_mcp_published_tests.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_published_tests.py)

- When my setup lists MCP servers, I see a link to Chalkbadger's tool list and what a published result covers. Without servers, there is no link. <!-- test_mcp_published_tests.py::test_both_report_formats_show_one_notice_after_the_server_list, test_mcp_published_tests.py::test_a_report_with_no_listed_server_omits_the_notice, test_mcp_published_tests.py::test_different_server_names_and_packages_have_the_same_link, test_mcp_published_tests.py::test_project_servers_keep_the_full_notice_once_in_standalone_and_combined_text -->

### Finding the known-server list when an image or host is withheld
Tests: [test_known_server_notice.py](../tests/see_what_plugins_and_mcp_servers_add/test_known_server_notice.py)

- When an unlisted image or host is withheld, I see links to the known-server list and a form to request a public server. <!-- test_known_server_notice.py::test_withheld_images_and_hosts_link_the_list_and_form_once_in_markdown_and_json -->
- I get no request link for listed servers, WebSocket servers, images in a plugin with a withheld name, or private-looking tags. <!-- test_known_server_notice.py::test_catalog_images_and_hosts_alone_do_not_get_the_notice, test_known_server_notice.py::test_websocket_hosts_stay_withheld_without_a_catalog_request, test_known_server_notice.py::test_images_withheld_with_the_plugin_id_do_not_get_a_catalog_request, test_known_server_notice.py::test_a_catalog_image_with_a_private_tag_does_not_get_the_notice -->

### Financial services my MCP servers are set up to use
Tests: [test_financial_services.py](../tests/see_what_plugins_and_mcp_servers_add/test_financial_services.py)

- When an enabled MCP server in the Claude Code files or the Codex settings files Stay Safe reads, including a Codex project file selected with `--config`, uses a listed service's exact host or package, the short report, the full report and the saved page show one line naming the service and saying Stay Safe hasn't checked what it can do with my money. JSON lists the names in that report's `financial_services` field. <!-- test_financial_services.py::test_codex_and_claude_code_hosts_name_each_service_once_in_every_format, test_financial_services.py::test_npm_and_normalized_pypi_packages_name_their_services_and_a_same_named_npm_package_does_not, test_financial_services.py::test_a_discovered_codex_project_declaration_is_not_named_until_its_file_is_selected -->
- Several services, several selected files, or the same service in both agents give one line, with each name once. <!-- test_financial_services.py::test_codex_and_claude_code_hosts_name_each_service_once_in_every_format, test_financial_services.py::test_several_selected_codex_files_give_one_line_with_each_name_once -->
- A lookalike host, a server only named like a service, a disabled server, or a Codex server with an invalid tool list or header helper gives no line. A Codex project file found by discovery isn't matched; select it with `--config`. <!-- test_financial_services.py::test_lookalike_hosts_service_named_servers_and_disabled_servers_give_no_line, test_financial_services.py::test_bracketed_service_name_gives_no_line, test_financial_services.py::test_a_codex_server_with_an_invalid_tool_list_is_not_named_and_a_valid_list_is, test_financial_services.py::test_a_selected_codex_server_with_an_invalid_header_helper_is_not_named, test_financial_services.py::test_a_discovered_codex_project_declaration_is_not_named_until_its_file_is_selected -->
- The line doesn't change findings, the exit status, read-only results, inspection gaps, SARIF or which addresses are withheld. <!-- test_financial_services.py::test_the_line_leaves_findings_status_gaps_read_only_results_sarif_and_withheld_addresses_unchanged -->
- Every listed service has a source link and the date it was checked. The manual source check in the description of `https://github.com/chalkbadger/stay-safe/pull/1928` records that each source documents its host or package. <!-- test_financial_services.py::test_every_listed_service_names_its_exact_matches_official_source_and_checked_date -->

### Claude Code plugins my settings turn on
Tests: [test_enabled_plugins.py](../tests/see_what_plugins_and_mcp_servers_add/test_enabled_plugins.py), [test_plugin_text.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_text.py), [test_plugin_names.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_names.py)

- When both settings files name a plugin, a valid switch in my project file decides whether it is on. Otherwise my user switch still applies. <!-- test_enabled_plugins.py::test_the_project_file_decides_whichever_way_it_points, test_enabled_plugins.py::test_a_file_that_does_not_mention_a_plugin_leaves_the_other_files_value -->
- Files I select with `--config` each show their own plugin values. <!-- test_enabled_plugins.py::test_explicit_files_are_independent_snapshots -->
- For a plugin that is on, I see that parts other than hooks can still load, and where to check for overrides. <!-- test_enabled_plugins.py::test_a_turned_on_plugin_is_an_entry_with_one_gap_and_its_id_stays_out_of_every_format, test_plugin_text.py::test_enabled_plugins_share_one_scope_gap_for_the_settings_file, test_enabled_plugins.py::test_no_enabled_plugins_setting_adds_no_entry_and_no_gap, test_enabled_plugins.py::test_enabled_plugins_is_no_longer_listed_as_outside_reader_coverage -->
- A plugin value other than `true` or `false`, or a malformed `enabledPlugins`, is listed under Not checked. <!-- test_enabled_plugins.py::test_a_value_that_is_not_true_or_false_names_the_entry_and_is_never_the_default, test_enabled_plugins.py::test_enabled_plugins_that_is_not_an_object_is_one_gap, test_plugin_names.py::test_an_invalid_value_still_names_only_the_position -->

### Which Claude Code plugin names the report shows
Tests: [test_plugin_names.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_names.py), [test_plugin_hooks.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_hooks.py)

- I see a plugin's `name@marketplace` ID when it looks safe to share. Other forms, such as one with a space or two `@` signs, are withheld. <!-- test_plugin_names.py::test_a_safe_plugin_id_is_shown_in_the_terminal_and_json, test_plugin_names.py::test_each_unsafe_plugin_id_is_withheld_in_every_format, test_plugin_names.py::test_the_marker_in_a_plugin_id_stays_out_even_beside_a_valid_one, test_plugin_names.py::test_the_saved_page_shows_a_safe_id_and_withholds_an_unsafe_one, test_plugin_hooks.py::test_a_withheld_plugin_id_stays_out_of_hook_text -->
- The report reminds me to check plugin and marketplace names before sharing. <!-- test_plugin_names.py::test_the_sharing_reminder_covers_plugin_and_marketplace_names_in_markdown_and_json -->

### Hooks in a Claude Code plugin
Tests: [test_plugin_hooks.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_hooks.py)

- Hooks in a plugin get the same findings as hooks in my settings, and each names the plugin's cached hooks file. <!-- test_plugin_hooks.py::test_each_hook_kind_gives_the_same_entries_and_findings_as_in_user_settings, test_plugin_hooks.py::test_a_plugin_command_hook_is_a_finding_that_names_the_cached_file_and_withholds_the_command -->
- A plugin's HTTP hook still warns when `allowedHttpHookUrls` matches it or stay-safe can't tell whether it does. <!-- test_plugin_hooks.py::test_the_http_address_limit_applies_to_plugin_hooks -->
- When the lists checked are empty together, the plugin's HTTP hook is listed as blocked, and I see which unread settings could add addresses. <!-- test_plugin_hooks.py::test_an_empty_http_allowlist_blocks_a_plugin_hook_with_an_unread_settings_gap -->
- When the list blocks one HTTP hook and a plugin's hook still sends, Not checked says that some are blocked. <!-- test_plugin_hooks.py::test_a_sending_plugin_hook_keeps_a_settings_block_partial -->
- Extra hooks declared in the plugin's manifest and JavaScript modules in its hooks file are listed as unread. <!-- test_plugin_hooks.py::test_manifest_hooks_and_modules_each_give_one_gap -->

### Turning Claude Code plugin hooks on and off
Tests: [test_plugin_switch.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_switch.py), [test_plugin_trust.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_trust.py)

- `disableAllHooks` set to `true` turns off the plugin's hooks and JavaScript modules. `false` in my project file overrides `true` in my user file. <!-- test_plugin_switch.py::test_disable_all_hooks_decides_whether_plugin_hooks_are_active, test_plugin_switch.py::test_disable_all_hooks_turns_off_a_hooks_module -->
- An invalid `disableAllHooks` value leaves the plugin's hook findings in place. <!-- test_plugin_switch.py::test_an_invalid_disable_all_hooks_is_named_and_leaves_plugin_hooks_active -->
- When my project file turns a plugin on, I see that `claude -p` can run its hooks without asking me to trust the folder. <!-- test_plugin_trust.py::test_only_a_plugin_the_project_file_turns_on_gets_the_trust_sentence -->

### MCP servers in a Claude Code plugin
Tests: [test_plugin_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_mcp_servers.py)

- A plugin server that starts a program gets a finding naming the plugin and server. One that connects to an address is listed without a finding. <!-- test_plugin_mcp_servers.py::test_a_server_that_starts_a_program_is_a_finding_that_names_the_plugin_and_withholds_the_command, test_plugin_mcp_servers.py::test_a_program_list_word_is_named, test_plugin_mcp_servers.py::test_a_server_that_connects_to_an_address_is_listed_with_no_finding, test_plugin_mcp_servers.py::test_a_file_without_the_mcp_servers_wrapper_gives_the_same_result, test_plugin_mcp_servers.py::test_inline_servers_use_the_manifest_location_and_the_existing_disable_advice -->
- `disableAllHooks` leaves the server's finding in place. Turning off the plugin in the file that enabled it clears it. <!-- test_plugin_mcp_servers.py::test_disable_all_hooks_leaves_the_finding, test_plugin_mcp_servers.py::test_inline_servers_use_the_manifest_location_and_the_existing_disable_advice -->
- Servers declared in the plugin's manifest, or in a JSON file it names, are listed with their source. <!-- test_plugin_mcp_servers.py::test_inline_servers_use_the_manifest_location_and_the_existing_disable_advice, test_plugin_mcp_servers.py::test_mixed_declarations_keep_the_last_readable_entry_with_its_source, test_plugin_mcp_servers.py::test_a_local_json_reference_accepts_a_bare_server_map -->
- When a plugin declares the same server name more than once, I see the last readable declaration. <!-- test_plugin_mcp_servers.py::test_mixed_declarations_keep_the_last_readable_entry_with_its_source -->
- When a plugin's manifest can't be fully read, I see that it may add or replace servers. Servers from readable files stay listed. <!-- test_plugin_mcp_servers.py::test_unchecked_manifest_declarations_give_one_gap_and_keep_the_readable_servers, test_plugin_mcp_servers.py::test_an_unread_manifest_keeps_the_root_server_and_reports_mcp_uncertainty, test_plugin_mcp_servers.py::test_an_unread_manifest_without_root_servers_still_names_unchecked_hooks_and_mcp, test_plugin_mcp_servers.py::test_an_unread_root_file_does_not_mark_readable_manifest_servers_unchecked -->

### Managed policy for Claude Code plugin hooks and monitors
Tests: [test_managed_plugin_hooks.py](../tests/see_what_plugins_and_mcp_servers_add/test_managed_plugin_hooks.py)

- With `allowManagedHooksOnly` on, plugin hook findings say managed settings block them if that policy applies. Monitor findings add that this needs Claude Code v2.1.310 or later. <!-- test_managed_plugin_hooks.py::test_managed_hook_lock_marks_both_plugin_findings_except_for_the_exact_force_enabled_id, test_managed_plugin_hooks.py::test_plugin_findings_have_no_managed_block_when_the_lock_is_off_or_absent -->
- A plugin that the policy in effect force-enables by its full ID isn't marked as blocked. Force-enabling it in a skipped source doesn't count. <!-- test_managed_plugin_hooks.py::test_managed_hook_lock_marks_both_plugin_findings_except_for_the_exact_force_enabled_id, test_managed_plugin_hooks.py::test_force_enablement_in_a_skipped_managed_source_does_not_exempt_plugins, test_managed_plugin_hooks.py::test_managed_drop_ins_override_the_plugin_ids_they_set, test_managed_plugin_hooks.py::test_merged_policy_uses_the_highest_ranked_source_that_sets_enabled_plugins -->

### Monitors a Claude Code plugin starts
Tests: [test_plugin_monitors.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_monitors.py)

- I see that a plugin's monitor runs outside the sandbox with my permissions, and whether session start or a skill starts it. <!-- test_plugin_monitors.py::test_a_monitor_is_a_finding_that_names_the_plugin_and_file_and_withholds_the_command, test_plugin_monitors.py::test_a_monitor_that_waits_for_a_skill_says_which_skill_starts_it -->
- I see that turning the plugin off leaves a running monitor going until that session ends. <!-- test_plugin_monitors.py::test_a_monitor_is_a_finding_that_names_the_plugin_and_file_and_withholds_the_command -->
- When the manifest declares its own monitors or can't be read, the plugin's monitors are left unlisted and I see that under Not checked. <!-- test_plugin_monitors.py::test_a_manifest_monitors_key_gives_one_gap_and_no_monitors_json_entries, test_plugin_monitors.py::test_an_unreadable_manifest_gives_one_gap_and_no_monitors_json_entries -->
- A malformed monitor entry is listed under Not checked, while the others still warn. <!-- test_plugin_monitors.py::test_an_entry_without_a_name_or_command_gives_one_gap_and_the_others_stay -->

### Claude Code MCP servers in `~/.claude.json`
Tests: [test_user_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_user_mcp_servers.py), [test_local_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_local_mcp_servers.py)

- I see the servers this file sets up and whether each is at user scope or local scope. <!-- test_user_mcp_servers.py::test_a_stdio_and_an_http_server_are_listed_as_user_scope_with_arguments_and_addresses_withheld, test_user_mcp_servers.py::test_a_streamable_http_server_is_listed_the_same_as_an_http_server, test_user_mcp_servers.py::test_a_file_over_1_mib_and_under_16_mib_is_read, test_local_mcp_servers.py::test_a_root_subfolder_linked_worktree_or_outside_folder_lists_local_servers_for_this_project, test_local_mcp_servers.py::test_a_stdio_local_server_is_a_finding_that_it_starts_a_program_in_this_project -->
- A finding says that a program at user scope starts in every project, and one at local scope starts in this project. <!-- test_user_mcp_servers.py::test_a_stdio_user_scope_server_is_a_finding_that_it_starts_a_program_in_every_project, test_local_mcp_servers.py::test_a_stdio_local_server_is_a_finding_that_it_starts_a_program_in_this_project -->
- Local servers are found from the repository root, a subfolder, a linked worktree or a folder outside a repository. <!-- test_local_mcp_servers.py::test_a_root_subfolder_linked_worktree_or_outside_folder_lists_local_servers_for_this_project -->
- Local servers in my other projects show as a count, without their names or paths. <!-- test_local_mcp_servers.py::test_other_projects_servers_appear_only_as_a_count, test_local_mcp_servers.py::test_a_malformed_current_entry_keeps_the_count_from_other_projects -->
- When stay-safe can't read this project's entry or git metadata, it lists no local servers and says so. <!-- test_local_mcp_servers.py::test_an_unusable_projects_value_or_project_entry_gives_one_gap_and_no_local_servers, test_local_mcp_servers.py::test_a_malformed_current_entry_keeps_the_count_from_other_projects, test_local_mcp_servers.py::test_unreadable_git_metadata_gives_one_gap_naming_it_and_no_local_servers -->
- A local server's header command gets a finding that Claude Code runs it when it connects, once this folder is trusted. <!-- test_local_mcp_servers.py::test_a_headers_helper_on_a_local_server_is_a_finding_naming_the_server_with_the_same_text_trusted_or_not -->

### Claude Code MCP servers `~/.claude.json` turns on or off for this project
Tests: [test_mcp_toggles.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_toggles.py), [test_project_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_project_mcp_servers.py), [test_plugin_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_mcp_servers.py)

- When I turn on the built-in `computer-use` server, a finding says Claude can see my screen, click and type in interactive macOS sessions, and asks before it first uses each app in a session. <!-- test_mcp_toggles.py::test_computer_use_in_enabled_mcp_servers_is_a_finding_in_markdown_and_json -->
- A user, local or plugin server I turn off for this project is listed as disabled, without a program finding. A gap about its header command says it is off. <!-- test_mcp_toggles.py::test_user_and_plugin_header_gaps_keep_their_servers_switch_state, test_mcp_toggles.py::test_user_local_and_plugin_servers_in_disabled_mcp_servers_are_listed_as_disabled_with_no_program_finding -->
- To turn off a plugin's server, I need its `plugin:<plugin-name>:` prefix. Without it, the server stays on. <!-- test_mcp_toggles.py::test_a_plugin_server_named_without_its_plugin_scope_stays_on -->
- When `enabledMcpServers` names a configured server, or `disabledMcpServers` names `computer-use`, I see that Claude Code ignores the entry. The server keeps its state. <!-- test_mcp_toggles.py::test_a_listed_server_in_enabled_mcp_servers_and_computer_use_in_disabled_mcp_servers_get_the_ignored_note -->
- An unknown name in `enabledMcpServers` is listed under Not checked, withheld if it looks private. A malformed list is listed too and changes no server. <!-- test_mcp_toggles.py::test_an_unknown_name_in_enabled_mcp_servers_gives_one_gap_and_withholds_an_unshareable_name, test_mcp_toggles.py::test_a_list_of_the_wrong_type_gives_one_gap_naming_its_key_and_changes_no_server -->
- Another project's lists don't turn my servers on or off here. <!-- test_mcp_toggles.py::test_a_project_with_neither_list_reports_each_server_as_on_even_when_other_projects_have_lists -->
- When a user, local or project server has a reserved name, such as `workspace`, I see that Claude Code skips it and that I can rename it. <!-- test_mcp_toggles.py::test_reserved_names_explain_how_to_rename_beside_existing_program_warnings_and_header_gaps -->
- The skipped server keeps its own warning or gap, and findings for other servers and the built-in `computer-use` stay. <!-- test_mcp_toggles.py::test_claude_skips_configured_computer_use_even_when_the_builtin_is_on, test_mcp_toggles.py::test_reserved_names_explain_how_to_rename_beside_existing_program_warnings_and_header_gaps, test_project_mcp_servers.py::test_a_rejected_or_reserved_server_keeps_the_header_command_gap_with_its_reason -->
- When an allow rule's one match has a reserved name, or a plugin declaration is unread, the rule's warning says the server state is unknown. <!-- test_mcp_toggles.py::test_an_allowance_keeps_its_warning_without_inheriting_a_reserved_definition_skip, test_plugin_mcp_servers.py::test_an_unread_manifest_reference_keeps_a_matching_allow_rules_server_state_unknown -->

### Names a Claude Code plugin's `bin/` adds to PATH
Tests: [test_plugin_programs.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_programs.py)

- I see which names a plugin's `bin/` folder adds to the Bash tool's PATH while the plugin is on. <!-- test_plugin_programs.py::test_two_programs_are_one_entry_naming_the_plugin_and_both_programs_with_no_finding -->

### Claude Code MCP servers in my project's `.mcp.json`
Tests: [test_project_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_project_mcp_servers.py), [test_workspace_trust.py](../tests/see_what_plugins_and_mcp_servers_add/test_workspace_trust.py)

- A server in my project's `.mcp.json` that starts a program gets a finding, and one that connects to an address is listed. <!-- test_project_mcp_servers.py::test_a_stdio_and_an_http_server_are_listed_and_their_values_stay_out_of_every_format, test_project_mcp_servers.py::test_a_project_whose_only_unchecked_input_was_mcp_json_now_exits_0 -->
- A program shows by name when it exactly matches a known one, such as `npx`. A path or other spelling shows as "command withheld". <!-- test_project_mcp_servers.py::test_only_an_exact_program_list_word_is_named -->
- Without approval settings, an interactive session asks before starting a server. `claude -p`, cloud sessions and Agent SDK sessions that load project settings start it without asking. <!-- test_project_mcp_servers.py::test_without_approval_settings_an_interactive_session_asks_and_claude_p_does_not, test_project_mcp_servers.py::test_shared_sentences_appear_once_in_a_report_with_three_servers, test_project_mcp_servers.py::test_the_shared_sentence_opens_the_first_finding_shown_and_skips_rejected_servers -->
- `enableAllProjectMcpServers` in my project settings approves servers once I trust this folder. My user settings approve them without that. <!-- test_project_mcp_servers.py::test_enable_all_approves_after_trust_in_project_settings_and_without_it_in_user_settings, test_project_mcp_servers.py::test_three_project_approved_servers_share_the_trust_explanation, test_project_mcp_servers.py::test_server_checks_link_to_the_shared_startup_conditions_that_apply -->
- Without exact-folder trust, my project's own approval doesn't count. <!-- test_workspace_trust.py::test_project_server_approval_and_header_helper_have_different_trust_conditions, test_project_mcp_servers.py::test_three_project_approved_servers_share_the_trust_explanation, test_project_mcp_servers.py::test_server_checks_link_to_the_shared_startup_conditions_that_apply -->
- With user approval and project `false`, the server stays approved until I trust the folder. After that, an interactive session asks, unless bypass or an unread file changes that. <!-- test_workspace_trust.py::test_project_false_only_overrides_user_server_approval_when_the_workspace_is_trusted, test_project_mcp_servers.py::test_the_sentence_after_trust_gets_the_bypass_and_unread_file_exceptions -->
- I see that `claude -p` and SDK sessions skip a project server's header command without exact-folder trust. <!-- test_workspace_trust.py::test_project_server_approval_and_header_helper_have_different_trust_conditions -->
- `enabledMcpjsonServers` in my project settings approves the server it names once I trust this folder. The other server still asks. <!-- test_project_mcp_servers.py::test_enabled_mcpjson_servers_approves_only_the_named_server -->
- `disabledMcpjsonServers` rejects a server even when others are approved together. It stays listed, without a finding. <!-- test_project_mcp_servers.py::test_a_rejected_server_has_no_finding_even_when_every_server_is_approved -->
- When my user settings choose bypass mode and skip its warning, the finding names that exception to the prompt, unless my project sets its own mode. <!-- test_project_mcp_servers.py::test_user_bypass_with_the_skip_setting_qualifies_that_an_interactive_session_asks, test_project_mcp_servers.py::test_user_bypass_with_the_skip_setting_qualifies_the_setup_and_rule_lines, test_project_mcp_servers.py::test_the_sentence_after_trust_gets_the_bypass_and_unread_file_exceptions, test_project_mcp_servers.py::test_user_bypass_with_the_skip_setting_qualifies_a_parent_server_too -->
- When my user settings skip that warning, I see that starting Claude Code with `--dangerously-skip-permissions` can also skip the prompt. <!-- test_project_mcp_servers.py::test_when_my_user_file_skips_the_warning_the_server_prompt_names_flag_bypass -->
- When local settings stay unread, the finding says they could approve the server or select bypass mode. <!-- test_project_mcp_servers.py::test_when_my_user_file_skips_the_warning_the_server_prompt_names_flag_bypass, test_project_mcp_servers.py::test_the_sentence_after_trust_gets_the_bypass_and_unread_file_exceptions -->
- An approval setting of the wrong type approves nothing and is listed under Not checked. <!-- test_project_mcp_servers.py::test_wrong_type_approval_settings_are_not_checked_and_approve_nothing -->
- A rejected or reserved server's header command stays under Not checked, with the reason Claude Code doesn't use the server. <!-- test_project_mcp_servers.py::test_a_rejected_or_reserved_server_keeps_the_header_command_gap_with_its_reason -->
- For a server in my current folder's file, the finding gives a git command that shows who changed the file. <!-- test_project_mcp_servers.py::test_the_current_folder_file_comes_first_and_each_parent_file_names_its_own_servers -->

### `.mcp.json` files in folders above my project
Tests: [test_project_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_project_mcp_servers.py)

- Servers in a `.mcp.json` above my folder are listed too, by relative path, until I delete that file. <!-- test_project_mcp_servers.py::test_a_parent_mcp_json_one_and_three_levels_up_is_listed_by_relative_path_in_every_format, test_project_mcp_servers.py::test_a_parent_server_finding_names_its_exact_package_in_markdown_and_json, test_project_mcp_servers.py::test_the_current_folder_file_comes_first_and_each_parent_file_names_its_own_servers, test_project_mcp_servers.py::test_deleting_the_parent_file_gives_the_report_of_a_project_without_one -->
- From a linked folder, stay-safe looks above the real folder. <!-- test_project_mcp_servers.py::test_the_search_follows_the_resolved_path_of_a_symlinked_start_folder -->
- When a parent folder's file is my one Claude Code file, a plain scan gives no Claude Code report. <!-- test_project_mcp_servers.py::test_a_parent_file_alone_does_not_add_a_claude_code_report_to_a_plain_run -->
- When stay-safe can't read a parent folder's file or look for one, I see that under Not checked. <!-- test_project_mcp_servers.py::test_an_unreadable_parent_file_and_a_malformed_parent_server_are_named_by_relative_path, test_project_mcp_servers.py::test_a_parent_folder_that_cannot_be_checked_is_named_under_not_checked, test_project_mcp_servers.py::test_a_deleted_current_folder_is_named_under_not_checked -->
- When the same server name is in several folders, a note gives the paths and marks the closest. <!-- test_project_mcp_servers.py::test_duplicate_keeps_both_warnings_and_clears_after_a_rename, test_project_mcp_servers.py::test_duplicate_notes_share_the_test_result_and_keep_private_names_hidden, test_project_mcp_servers.py::test_duplicate_here_and_two_levels_up_shows_proximity_with_or_without_the_parent, test_project_mcp_servers.py::test_duplicate_ancestors_show_proximity_and_keep_the_gap_between_them -->
- Command servers that share a name keep their program warnings, and renaming one of two clears the note. <!-- test_project_mcp_servers.py::test_duplicate_keeps_both_warnings_and_clears_after_a_rename -->
- When the two files are in my folder and its direct parent, the note says Claude Code 2.1.348 chose the closer one in a test. <!-- test_project_mcp_servers.py::test_duplicate_keeps_both_warnings_and_clears_after_a_rename, test_project_mcp_servers.py::test_duplicate_notes_share_the_test_result_and_keep_private_names_hidden, test_project_mcp_servers.py::test_duplicate_here_and_two_levels_up_shows_proximity_with_or_without_the_parent, test_project_mcp_servers.py::test_duplicate_ancestors_show_proximity_and_keep_the_gap_between_them -->

### Matching chalkbadger records for Codex and Claude Code MCP packages
Tests: [test_chalkbadger_data.py](../tests/see_what_plugins_and_mcp_servers_add/test_chalkbadger_data.py), [test_codex_chalkbadger_data.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_chalkbadger_data.py), [test_codex_mcp_packages.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_mcp_packages.py), [test_signed_chalkbadger_data.py](../tests/see_what_plugins_and_mcp_servers_add/test_signed_chalkbadger_data.py)

- Beside a server with a matching warning, I see whether my pin is affected, what to do and the linked incident when there is one. <!-- test_chalkbadger_data.py::test_matches_are_listed_beside_the_configured_server_in_both_formats, test_chalkbadger_data.py::test_listed_docker_digest_stays_affected_in_both_formats, test_chalkbadger_data.py::test_mysql_range_is_reported_in_both_formats_and_leads_the_startup_notice, test_codex_chalkbadger_data.py::test_selected_and_bundled_data_show_affected_and_fixed_pins, test_codex_chalkbadger_data.py::test_toolbox_range_matches_older_pins_and_prereleases_in_both_formats -->
- I see a matching badge's kind, Guarded or Enforced, and the version tested. <!-- test_chalkbadger_data.py::test_matches_are_listed_beside_the_configured_server_in_both_formats, test_chalkbadger_data.py::test_boundary_badge_is_enforced_in_both_formats -->
- A pin at or after the first fixed release shows as Not affected. <!-- test_chalkbadger_data.py::test_mysql_pins_at_or_after_the_fix_are_not_affected_in_both_formats, test_chalkbadger_data.py::test_mysql_pin_equal_to_a_post_release_fix_is_not_affected_in_both_formats, test_codex_chalkbadger_data.py::test_selected_and_bundled_data_show_affected_and_fixed_pins, test_codex_chalkbadger_data.py::test_toolbox_range_matches_older_pins_and_prereleases_in_both_formats -->
- The status is unknown when an unpinned version could be affected, or when an incomplete release list leaves out my older version. <!-- test_chalkbadger_data.py::test_matches_are_listed_beside_the_configured_server_in_both_formats, test_chalkbadger_data.py::test_pin_outside_partial_list_stays_unknown_in_both_formats, test_chalkbadger_data.py::test_mysql_range_is_reported_in_both_formats_and_leads_the_startup_notice, test_codex_chalkbadger_data.py::test_toolbox_range_matches_older_pins_and_prereleases_in_both_formats -->
- An open range starting at the first fixed release can show as Not affected. One that overlaps affected versions shows as unknown. <!-- test_codex_mcp_packages.py::test_chalkbadger_lower_bounds_and_exact_pins_report_warning_states_in_both_reports, test_codex_mcp_packages.py::test_chalkbadger_lower_bounds_exclude_the_range_and_each_listed_release -->
- The startup notice leads with a public warning that matches my pin. <!-- test_chalkbadger_data.py::test_mysql_range_is_reported_in_both_formats_and_leads_the_startup_notice -->
- Valid signed data that I select or download supplies matches to my Codex and Claude Code reports. <!-- test_codex_chalkbadger_data.py::test_one_download_supplies_both_reports_and_marks_a_failed_download_unchecked, test_signed_chalkbadger_data.py::test_verified_local_and_downloaded_data_supply_matches_for_both_agents, test_signed_chalkbadger_data.py::test_signed_payload_limit_excludes_the_signature_header -->
- Data that is missing, invalid, too large or older than the bundled copy is listed under Not checked, and its matches aren't shown. <!-- test_chalkbadger_data.py::test_invalid_affected_range_rejects_the_selected_data_in_both_formats, test_chalkbadger_data.py::test_unusable_data_is_an_inspection_gap_in_both_formats, test_chalkbadger_data.py::test_selected_copy_published_before_the_bundle_names_both_dates, test_codex_chalkbadger_data.py::test_missing_or_unusable_local_data_adds_a_gap, test_codex_chalkbadger_data.py::test_one_download_supplies_both_reports_and_marks_a_failed_download_unchecked, test_signed_chalkbadger_data.py::test_signed_oversized_payload_is_rejected -->
- Data without a valid signature is rejected, while my local findings stay. <!-- test_signed_chalkbadger_data.py::test_bad_signatures_preserve_local_findings_and_exclude_matches_and_provenance, test_signed_chalkbadger_data.py::test_requires_the_complete_sha256_encoded_block, test_signed_chalkbadger_data.py::test_rejects_representatives_at_or_above_the_modulus_before_the_public_operation -->

### Which package an MCP server runs
Tests: [test_mcp_packages.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_packages.py), [test_codex_mcp_packages.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_mcp_packages.py), [test_mcp_lookalike_scopes.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_lookalike_scopes.py)

- I see the package a server runs and whether its version is exact, a range or tag, or unpinned. <!-- test_mcp_packages.py::test_an_exact_npx_package_shows_its_tool_id_and_exact_pin_in_markdown_and_json, test_mcp_packages.py::test_an_unversioned_package_has_pin_none_and_latest_or_a_range_is_a_range_or_tag, test_mcp_packages.py::test_each_runner_gets_an_id_and_pin_for_a_pinned_and_an_unpinned_package, test_mcp_packages.py::test_a_plugin_server_gets_the_same_tool_id_as_a_project_server, test_mcp_packages.py::test_a_user_scope_server_gets_the_same_tool_id_as_a_project_server, test_mcp_packages.py::test_a_local_scope_server_gets_the_same_tool_id_as_a_project_server, test_codex_mcp_packages.py::test_runner_packages_have_the_same_id_and_pin_in_both_agents_and_formats, test_codex_mcp_packages.py::test_uvx_from_and_python_show_the_package_pin_and_read_only_setting -->
- Without an exact pin, the finding says a session may fetch another version. <!-- test_mcp_packages.py::test_an_unversioned_package_has_pin_none_and_latest_or_a_range_is_a_range_or_tag -->
- A local path, Git address or option stay-safe doesn't recognize shows no package or pin. <!-- test_mcp_packages.py::test_bare_uvx_archives_keep_the_path_entry_without_a_tool_or_pin, test_mcp_packages.py::test_path_git_url_and_unrecognized_forms_show_no_package_and_keep_todays_line, test_codex_mcp_packages.py::test_private_package_names_and_nonregistry_sources_follow_claude_code_withholding, test_codex_mcp_packages.py::test_uvx_options_preserve_private_package_and_nonregistry_source_withholding -->
- An unlisted Docker image outside Docker Hub, or a package whose name looks like a token, is withheld with its version. I see whether it is pinned. <!-- test_mcp_packages.py::test_token_prefixes_in_names_and_tags_keep_the_ecosystem_and_pin, test_mcp_packages.py::test_a_package_outside_its_registry_form_is_withheld_with_its_pin, test_codex_mcp_packages.py::test_private_package_names_and_nonregistry_sources_follow_claude_code_withholding, test_codex_mcp_packages.py::test_uvx_options_preserve_private_package_and_nonregistry_source_withholding -->
- An npm package in a lookalike scope, such as `@anthropic`, without an exact pin warns that it may belong to someone else and names the vendor's documented scope. <!-- test_mcp_lookalike_scopes.py::test_unpinned_lookalike_scopes_show_the_package_warning_and_vendor_advice -->
- When that server has a nonblank value in a recognized credential setting, such as `GITHUB_TOKEN`, the warning asks me to check before running. <!-- test_mcp_lookalike_scopes.py::test_only_configured_credentials_raise_the_warning_urgency -->
- With an exact pin or a scope outside the lookalike list, I see the usual finding. <!-- test_mcp_lookalike_scopes.py::test_exact_pins_and_other_scopes_keep_the_usual_finding -->

### Public read-only warnings for Claude Code MCP packages
Tests: [test_mcp_read_only_warnings.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_read_only_warnings.py), [test_codex_mcp_packages.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_mcp_packages.py)

- When my pinned version has a public read-only report, I see the effect, source and whether there is a fixed release. <!-- test_mcp_read_only_warnings.py::test_affected_exact_pins_show_the_report_and_fix_status_in_both_formats, test_codex_mcp_packages.py::test_public_read_only_warning_shows_the_advisory_and_fixed_version, test_codex_mcp_packages.py::test_read_only_report_headlines_name_each_server_with_the_same_pin -->
- Without an exact pin, I see the affected versions and that the runner picks the version at start. <!-- test_mcp_read_only_warnings.py::test_nonexact_pins_show_affected_versions_and_runner_selection_in_both_formats -->
- For AWS DocumentDB MCP Server, a fixed or later pin gets no warning, and neither does a server I turn off. <!-- test_mcp_read_only_warnings.py::test_fixed_later_and_unrelated_packages_keep_their_usual_report, test_mcp_read_only_warnings.py::test_turned_off_project_and_user_servers_stay_listed_without_findings, test_codex_mcp_packages.py::test_public_read_only_warning_shows_the_advisory_and_fixed_version -->

### Read-only mode for MCP servers
Tests: [test_mcp_read_only.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_read_only.py), [test_codex_mcp_packages.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_mcp_packages.py), [test_remote_mcp.py](../tests/see_what_plugins_and_mcp_servers_add/test_remote_mcp.py)

- For a command server in the catalog, I see whether my file turns on read-only mode, sets it where the server ignores it, or leaves it unclear. <!-- test_mcp_read_only.py::test_catalog_settings_explain_the_configured_mode_in_markdown_and_json, test_codex_mcp_packages.py::test_read_only_status_uses_configured_flags_and_env_without_showing_values, test_codex_mcp_packages.py::test_new_command_servers_show_their_tool_ids_and_read_only_settings, test_codex_mcp_packages.py::test_uvx_from_and_python_show_the_package_pin_and_read_only_setting, test_codex_mcp_packages.py::test_github_docker_read_only_values_are_reported_in_both_agents_and_formats -->
- For GitHub MCP Server in Docker, `GITHUB_READ_ONLY=yes` leaves read-only mode off unless a server flag turns it on. <!-- test_mcp_read_only.py::test_github_image_shows_its_configured_read_only_mode_in_markdown_and_json, test_codex_mcp_packages.py::test_codex_docker_read_only_status_uses_the_environment_passed_to_the_container, test_codex_mcp_packages.py::test_github_docker_read_only_values_are_reported_in_both_agents_and_formats -->
- As the last such flag, `--read-only=false` turns GitHub's read-only mode off even when the environment enables it. Written as `--read-only false`, it leaves the mode on. <!-- test_codex_mcp_packages.py::test_github_docker_read_only_values_are_reported_in_both_agents_and_formats -->
- For a hosted server in the catalog, I see its host, its configured read-only mode and the vendor's source. <!-- test_remote_mcp.py::test_catalog_hosts_show_their_id_and_configured_read_only_mode, test_remote_mcp.py::test_bracketed_catalog_name_gets_no_tool_or_read_only_result, test_remote_mcp.py::test_pagerduty_regions_show_their_tool_ids_and_configured_read_only_mode -->
- When a header helper or environment variable sets the read-only header, I see that stay-safe can't tell its value. <!-- test_remote_mcp.py::test_the_read_only_header_may_come_from_the_runtime -->
- A server without read-only settings in the catalog gets no read-only result. <!-- test_mcp_read_only.py::test_servers_without_catalog_settings_keep_their_existing_listing -->
- If the bundled catalog can't be read, the report says read-only mode was not checked. <!-- test_mcp_read_only.py::test_an_invalid_bundled_catalog_reports_an_inspection_gap -->

### Kubernetes MCP Server
Tests: [test_kubernetes_mcp.py](../tests/see_what_plugins_and_mcp_servers_add/test_kubernetes_mcp.py), [test_codex_mcp_packages.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_mcp_packages.py)

- For a Kubernetes MCP Server that starts by command, I see that `configuration_view` can expose kubeconfig credentials, and ways to reduce the risk. <!-- test_kubernetes_mcp.py::test_command_server_reports_the_credential_risk_and_fixes_in_both_formats, test_kubernetes_mcp.py::test_catalog_images_report_the_kubeconfig_warning_in_both_formats, test_codex_mcp_packages.py::test_kubernetes_warning_uses_codex_tool_filters_and_server_enablement, test_codex_mcp_packages.py::test_catalog_kubernetes_images_show_the_tool_id_and_kubeconfig_warning_in_codex -->
- In Claude Code, denying that tool or its server is acknowledged in the finding. Without a matching allow rule, Not checked lists the deny too. <!-- test_kubernetes_mcp.py::test_deny_for_the_tool_or_its_server_is_reported_in_both_formats, test_kubernetes_mcp.py::test_finding_acknowledges_wildcard_denies_for_servers_with_double_or_trailing_underscores -->
- In Codex, the finding names the setting that already covers the tool. <!-- test_codex_mcp_packages.py::test_kubernetes_warning_uses_codex_tool_filters_and_server_enablement -->
- In Claude Code, a rejected server, an HTTP server or a different package gets no kubeconfig finding. <!-- test_kubernetes_mcp.py::test_server_without_an_applicable_kubeconfig_warning_is_still_listed -->

### MCP Git
Tests: [test_codex_mcp_packages.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_mcp_packages.py)

- For an affected, unpinned or overlapping MCP Git version, I see that a repository can make the server run commands, and to use repositories I trust. <!-- test_codex_mcp_packages.py::test_git_warnings_show_the_advisory_and_trust_guidance_by_pin, test_codex_mcp_packages.py::test_bundled_git_evidence_and_actions_appear_with_each_servers_startup_finding, test_codex_mcp_packages.py::test_git_guidance_stays_visible_when_the_report_has_no_startup_finding_for_it, test_codex_mcp_packages.py::test_git_lower_bounds_keep_guidance_and_filter_the_advisory_in_both_reports -->
- Pinning the first patched version or turning the server off clears the warning. <!-- test_codex_mcp_packages.py::test_fixed_and_disabled_git_servers_keep_their_usual_reports -->
- Versions 2026.12.11 and 2026.12.18, and open ranges from the first patched release, still get the trust guidance. <!-- test_codex_mcp_packages.py::test_git_warnings_show_the_advisory_and_trust_guidance_by_pin, test_codex_mcp_packages.py::test_git_lower_bounds_keep_guidance_and_filter_the_advisory_in_both_reports -->
- The `mcp/git` Docker image gets a warning that it trusts the repositories I mount, until I remove the server or turn it off. Lookalike images get none. <!-- test_codex_mcp_packages.py::test_git_docker_trust_guidance_matches_only_recognized_enabled_images, test_codex_mcp_packages.py::test_removing_the_reported_git_docker_server_entry_clears_its_warning, test_codex_mcp_packages.py::test_bundled_git_evidence_and_actions_appear_with_each_servers_startup_finding, test_codex_mcp_packages.py::test_git_guidance_stays_visible_when_the_report_has_no_startup_finding_for_it -->

### Codex project MCP declarations
Tests: [test_codex_project_mcp.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_project_mcp.py)

- Codex servers from project folders are listed by file, even when my user file has the same name, with a note that they depend on folder trust. <!-- test_codex_project_mcp.py::test_discovery_lists_same_named_declarations_by_folder_with_one_trust_condition -->
- Stay-safe looks up to the root of my checkout, including a linked worktree. Outside Git, it looks in the scanned folder. <!-- test_codex_project_mcp.py::test_discovery_lists_same_named_declarations_by_folder_with_one_trust_condition, test_codex_project_mcp.py::test_linked_worktree_stops_at_its_own_root, test_codex_project_mcp.py::test_outside_git_only_the_scanned_folder_contributes_even_without_user_config -->
- When I select files, project servers aren't added. <!-- test_codex_project_mcp.py::test_selected_files_and_codex_home_alias_do_not_add_a_project_layer -->

### Local MCP package advisories
Tests: [test_local_mcp_advisories.py](../tests/see_what_plugins_and_mcp_servers_add/test_local_mcp_advisories.py)

- My local advisory file adds a warning with its source when an enabled package can be an affected version. Without an exact pin, the running version is unknown. <!-- test_local_mcp_advisories.py::test_local_advisories_follow_enabled_package_pins_and_cite_each_source, test_local_mcp_advisories.py::test_windows_drive_paths_reach_the_advisory_reader, test_local_mcp_advisories.py::test_native_local_advisory_warning_including_windows_extended_drive_path, test_local_mcp_advisories.py::test_local_advisories_cite_two_matching_records_for_one_server, test_local_mcp_advisories.py::test_local_advisory_accepts_the_catalogs_optional_source_fields, test_local_mcp_advisories.py::test_codex_labels_the_local_advisory_guide_separately_from_setting_sources -->
- When my local advisory lists no fixed release, I see its mitigation for any configured version. <!-- test_local_mcp_advisories.py::test_no_fixed_release_gives_the_local_mitigation_for_both_agents, test_local_mcp_advisories.py::test_no_fixed_release_shares_startup_details_but_keeps_its_own_result -->
- In the Codex overview I find the startup warning with a local mitigation under connected tools. <!-- test_local_mcp_advisories.py::test_codex_counts_and_links_startup_with_a_mitigation_under_connected_tools -->
- Following the pin advice clears the warning. <!-- test_local_mcp_advisories.py::test_local_advisories_follow_enabled_package_pins_and_cite_each_source -->
- An unusable advisory file is listed under Not checked, and bundled advisory findings still show. <!-- test_local_mcp_advisories.py::test_no_fixed_release_requires_a_printable_mitigation_instead_of_version_fields, test_local_mcp_advisories.py::test_local_fix_must_clear_the_entire_affected_boundary, test_local_mcp_advisories.py::test_unusable_local_advisories_leave_an_inspection_gap_and_keep_other_results -->
- An advisory whose fixed release is still affected, or isn't an exact version, is listed under Not checked. <!-- test_local_mcp_advisories.py::test_npm_fixed_release_must_pin_an_exact_version, test_local_mcp_advisories.py::test_local_fix_must_clear_the_entire_affected_boundary -->
- An advisory summary keeps its text and loses its links and markup. An unsafe source link is listed under Not checked with the address withheld. <!-- test_local_mcp_advisories.py::test_untrusted_advisory_text_is_literal_and_unsafe_sources_are_rejected -->

### Codex MCP server tool approval
Tests: [test_connected_tool_approval.py](../tests/see_what_plugins_and_mcp_servers_add/test_connected_tool_approval.py)

- For MCP tools in `auto`, I see the server label conditions and the applicable prompt edit without a live-run caveat. <!-- test_connected_tool_approval.py::test_mcp_auto_keeps_label_conditions_and_distinct_edits_without_live_run_caveat -->
- When a server's mode lets tools run without asking, I see how to set it to `prompt`. <!-- test_connected_tool_approval.py::test_server_modes_explain_their_distinct_approval_conditions_and_edit -->
- With the server set to `prompt`, a tool's own `approve` still gets a finding. <!-- test_connected_tool_approval.py::test_requesting_approval_for_the_server_keeps_only_the_tool_override_until_edited -->
- With `approval_policy` set to `never` and the sandbox at `danger-full-access`, Codex skips a requested tool prompt, and I see both settings. <!-- test_connected_tool_approval.py::test_global_prompt_exception_names_both_settings_and_clears_when_either_changes -->

### Codex MCP server environments and inline credentials
Tests: [test_mcp_environment.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_environment.py), [test_inline_mcp.py](../tests/see_what_plugins_and_mcp_servers_add/test_inline_mcp.py)

- When an enabled command server starts in a named environment other than `local`, I see that stay-safe didn't check which machine runs it. <!-- test_mcp_environment.py::test_named_environment_marks_the_launch_location_unchecked, test_mcp_environment.py::test_only_the_enabled_named_environment_stdio_server_gets_the_location_gap -->
- Values written in an enabled command server's `env` or a web server's `http_headers` get a reminder to check for credentials. Variables passed by name don't. <!-- test_inline_mcp.py::test_inline_env_and_reference_control_keep_the_program_finding, test_inline_mcp.py::test_each_populated_field_names_its_snapshot_and_server_once, test_inline_mcp.py::test_only_enabled_compatible_populated_tables_get_the_credentials_advice -->
- An invalid tool setting or a malformed table gets its own Not checked item, without the credential reminder. <!-- test_inline_mcp.py::test_rejected_tool_settings_keep_their_diagnostic_without_credentials_advice, test_inline_mcp.py::test_rejected_inline_maps_require_string_tables_before_findings_return -->

### Finding a Claude Code plugin's install
Tests: [test_install_record.py](../tests/see_what_plugins_and_mcp_servers_add/test_install_record.py), [test_project_record.py](../tests/see_what_plugins_and_mcp_servers_add/test_project_record.py), [test_cached_copy.py](../tests/see_what_plugins_and_mcp_servers_add/test_cached_copy.py)

- When stay-safe can't use the plugin install record, I see that the plugins' hooks stay unchecked. <!-- test_install_record.py::test_each_way_the_record_can_fail_gives_exactly_one_gap, test_install_record.py::test_a_record_larger_than_one_mebibyte_is_not_read, test_install_record.py::test_an_unreadable_record_and_a_folder_in_its_place_give_one_gap, test_install_record.py::test_a_symlinked_record_is_never_opened_and_its_target_is_never_read -->
- Malformed plugin entries are ignored and counted under Not checked, while valid ones are still used. <!-- test_install_record.py::test_a_plugin_with_a_bad_record_is_one_gap_and_the_other_plugins_still_count, test_install_record.py::test_a_record_with_a_wrong_shape_inside_a_list_is_one_bad_entry, test_project_record.py::test_a_plugin_with_a_bad_entry_gets_only_the_bad_entry_gap -->
- Stay-safe uses the install recorded for this project or for my user, matched by the project's real path. <!-- test_install_record.py::test_a_project_record_with_a_project_path_is_valid, test_project_record.py::test_scanning_project_b_uses_project_bs_record, test_project_record.py::test_a_user_record_applies_in_every_project, test_project_record.py::test_a_trailing_slash_does_not_stop_a_match, test_project_record.py::test_a_symlinked_project_folder_matches_only_the_real_path -->
- When no install applies to this scan, more than one does, or stay-safe can't place a record, it uses none and says so. <!-- test_project_record.py::test_only_another_projects_record_gives_a_gap_and_uses_nothing, test_project_record.py::test_a_plugin_missing_from_the_record_gives_a_gap, test_project_record.py::test_two_withheld_plugins_without_an_install_give_one_gap, test_project_record.py::test_two_applicable_records_give_a_gap_and_use_neither, test_project_record.py::test_a_record_stay_safe_cannot_place_gives_one_gap_that_names_the_scope, test_project_record.py::test_an_unavailable_current_folder_matches_no_project_record, test_project_record.py::test_a_scan_with_a_gap_exits_incomplete_and_no_format_shows_a_project_path -->
- Install folders inside the plugins cache are used. One that is missing, outside it or reached by a link is left unread, and I see that. <!-- test_cached_copy.py::test_a_folder_inside_the_cache_is_accepted, test_cached_copy.py::test_a_folder_outside_the_cache_gives_one_gap_and_is_not_used, test_cached_copy.py::test_a_symlinked_cache_folder_is_not_used -->
- A plugin from a folder, file or unrecognized marketplace source is listed as unread. So is one with an ID ending in `@synced`, `@inline` or `@skills-dir`. <!-- test_cached_copy.py::test_a_marketplace_added_from_a_folder_or_file_gives_one_gap, test_cached_copy.py::test_an_unrecognised_marketplace_source_gives_one_gap, test_cached_copy.py::test_an_id_that_is_not_a_marketplace_install_gives_one_gap -->
- With no plugin on, stay-safe leaves the install record unopened. A project file that turns one on makes stay-safe check it. <!-- test_install_record.py::test_no_plugin_turned_on_means_the_record_is_never_opened_and_adds_no_gap, test_install_record.py::test_a_project_file_that_turns_a_plugin_on_triggers_the_read -->
- With a custom plugin cache folder, or when a file I select or a cloud run turns on a plugin, I see that installed plugin hooks weren't checked. <!-- test_install_record.py::test_a_plugin_cache_folder_gives_one_gap_and_nothing_under_it_is_opened, test_install_record.py::test_explicit_config_files_with_a_plugin_on_give_one_skipped_discovery_gap, test_install_record.py::test_a_cloud_run_with_a_plugin_on_gives_one_skipped_discovery_gap -->

### Which Claude Code plugin files stay-safe opens
Tests: [test_plugin_reads.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_reads.py), [test_plugin_text.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_text.py)

- From a plugin, stay-safe opens its known configuration files, the ones its manifest names and the script its hook names, and leaves other files unopened. <!-- test_plugin_reads.py::test_a_plugin_scan_reads_its_configuration_and_referenced_hook_script_without_starting_a_process, test_plugin_text.py::test_the_meanings_table_and_the_list_of_plugin_files_match -->
- Manifest references that leave the plugin's folder, or go through a link, stay unopened. <!-- test_plugin_reads.py::test_manifest_reads_the_nested_json_and_never_opens_rejected_targets_or_starts_a_process -->

## [maintain_mcp_read_only_catalog] I can ship a sourced catalog of MCP read-only settings and warnings.
Issue: https://github.com/chalkbadger/stay-safe/issues/1037
Tests: [tests/maintain_mcp_read_only_catalog/](../tests/maintain_mcp_read_only_catalog/)

### Publishing the list of known MCP servers
Tests: [test_known_server_list.py](../tests/maintain_mcp_read_only_catalog/test_known_server_list.py)

- I open the published list and find the bundled catalog's entries under packages, images and hosted addresses. <!-- test_known_server_list.py::test_the_published_list_matches_the_catalog_by_package_image_and_host -->

### Building a wheel with the catalog
Tests: [test_catalog.py](../tests/maintain_mcp_read_only_catalog/test_catalog.py)

- When I build a wheel, it contains the catalog with the issue's starter servers and advisories with and without a fixed release. <!-- test_catalog.py::test_wheel_contains_the_catalog_for_the_agreed_servers -->
- When I build a wheel with a missing source link or checked date on a server entry, warning, warning guidance, or flag precedence record, the build fails and names the entry. <!-- test_catalog.py::test_missing_catalog_fields_fail_the_build_and_name_the_entry -->
- When I leave the advice out of a warning's guidance, the wheel build fails and names the warning. <!-- test_catalog.py::test_missing_catalog_fields_fail_the_build_and_name_the_entry -->
- When I build a wheel with a misspelled warnings key or a warnings field shaped differently from a list of objects, the build fails and names the entry. <!-- test_catalog.py::test_misspelled_or_misshaped_warnings_fail_the_build_and_name_the_entry -->
- When I build a wheel with an unsupported affected or fixed version in a catalog warning, the build fails and names the warning and field. <!-- test_catalog.py::test_unsupported_warning_versions_fail_the_build_and_name_the_field -->
- When I build a wheel with an unsourced flag, inline flag value, environment setting, ignored-value rule, default, or ignored rule, the build fails and names the package and record. <!-- test_catalog.py::test_an_unsourced_setting_fails_the_wheel_build_and_identifies_the_record -->
- When I build a wheel with a list or number as a catalog entry, an object as its flags list, or a malformed inline flag value record, the build fails and names the package. <!-- test_catalog.py::test_malformed_entries_or_flags_fail_the_wheel_build_and_name_the_package -->

### Building a source distribution with the catalog
Tests: [test_catalog.py](../tests/maintain_mcp_read_only_catalog/test_catalog.py)

- When I build only a source distribution with malformed catalog warnings, the build fails and names the package. <!-- test_catalog.py::test_an_sdist_only_build_checks_the_catalog -->

## [ship_current_chalkbadger_data] I can prepare a release with the current published chalkbadger data.
Issue: https://github.com/chalkbadger/stay-safe/issues/1167
Tests: [tests/ship_current_chalkbadger_data/](../tests/ship_current_chalkbadger_data/)

- After I prepare a release, the bundle in my checkout contains the validated download. `test_release_data.py::test_preparation_saves_the_validated_download_in_the_checkout`
- When I check a release against a public file that changed, the check fails even for a same-day update. `test_release_data.py::test_check_rejects_an_older_or_different_same_day_bundle`
- When I prepare or check a release and the download has an unsupported format version, the command fails and leaves the bundle unchanged. `test_release_data.py::test_invalid_public_data_leaves_the_bundle_unchanged`
- When I prepare or check a release and the public file is unreachable, the command reports a download failure and leaves the bundle unchanged. `test_release_data.py::test_unreachable_public_data_leaves_the_bundle_unchanged`
- When I prepare or check a release against an unsigned or changed download, the command fails before it writes the bundle or version pins. `test_release_data.py::test_release_rejects_unsigned_or_changed_data_before_writing`
- When I prepare a release from a valid signed download, the bundle contains the exact JSON payload bytes. `test_release_data.py::test_signed_release_download_stores_the_original_json_bytes`

## [see_when_codex_skips_my_settings] I see when Codex won't load my settings.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_when_codex_skips_my_settings/](../tests/see_when_codex_skips_my_settings/)

### Shared by these checks
Tests: [test_load_errors.py](../tests/see_when_codex_skips_my_settings/test_load_errors.py), [test_named_app_validation.py](../tests/see_when_codex_skips_my_settings/test_named_app_validation.py), [test_app_reviewers.py](../tests/see_when_codex_skips_my_settings/test_app_reviewers.py), [test_sandbox_exclusions.py](../tests/see_when_codex_skips_my_settings/test_sandbox_exclusions.py), [test_server_settings.py](../tests/see_when_codex_skips_my_settings/test_server_settings.py), [test_status.py](../tests/see_when_codex_skips_my_settings/test_status.py), [test_provider_settings.py](../tests/see_when_codex_skips_my_settings/test_provider_settings.py)

- When a setting is listed under Problems in your config file, I see how to fix it, and the file gives no findings until I do. <!-- test_load_errors.py::test_load_errors_share_one_lead_and_count_only_as_config_problems, test_load_errors.py::test_rejected_snapshot_keeps_redacted_inventory_and_only_corrected_settings_raise_findings, test_named_app_validation.py::test_app_tool_load_errors_name_the_field_in_both_formats, test_app_reviewers.py::test_invalid_app_reviewers_name_the_field_and_withhold_the_value_in_both_formats, test_sandbox_exclusions.py::test_correcting_a_rejected_exclusion_restores_the_network_finding, test_server_settings.py::test_rejected_server_header_opens_with_the_edit_and_counts_once, test_status.py::test_http_rejects_stdio_settings_by_presence, test_provider_settings.py::test_provider_flags_require_booleans_without_revealing_private_names -->
- Rejected values and private names stay out of the report. A provider with a private name, or such a server with a quoted `enabled` value, is identified by its table number. <!-- test_app_reviewers.py::test_invalid_app_reviewers_name_the_field_and_withhold_the_value_in_both_formats, test_sandbox_exclusions.py::test_correcting_a_rejected_exclusion_restores_the_network_finding, test_named_app_validation.py::test_disabled_app_reports_a_malformed_setting_when_its_tool_name_is_withheld, test_server_settings.py::test_server_switch_edits_for_private_names_identify_the_table_without_revealing_the_name, test_provider_settings.py::test_report_names_each_conflict_with_an_edit_and_withholds_private_provider_names, test_provider_settings.py::test_provider_flags_require_booleans_without_revealing_private_names -->

### User settings in a Codex project file
Tests: [test_project_keys.py](../tests/see_when_codex_skips_my_settings/test_project_keys.py)

- When I select my project's config with `--workspace`, I see which user settings in it Codex ignores, such as `notify` and `model_provider`. <!-- test_project_keys.py::test_identified_project_names_ignored_keys_once_without_their_values_or_effects, test_project_keys.py::test_each_present_key_is_named_alone_and_the_project_mcp_entry_remains -->
- The project's MCP servers stay in the report, and the same settings in my user config still give findings. <!-- test_project_keys.py::test_each_present_key_is_named_alone_and_the_project_mcp_entry_remains, test_project_keys.py::test_only_the_project_snapshot_loses_its_program_and_gateway -->

### Codex load errors in the report
Tests: [test_load_errors.py](../tests/see_when_codex_skips_my_settings/test_load_errors.py)

- With a rejected reviewer, I still see my sandbox in the setup, with the notification command withheld. <!-- test_load_errors.py::test_rejected_snapshot_keeps_redacted_inventory_and_only_corrected_settings_raise_findings -->
- Other files keep their own findings, such as a hook's launch, a saved approval or a Makefile launch. <!-- test_load_errors.py::test_discovered_file_error_leads_the_combined_report_before_independent_launches, test_load_errors.py::test_rejected_inline_hook_does_not_hide_a_separate_hook_or_saved_approval -->
- With `--fail-on-findings`, a rejected file alone exits 2, and a valid file's findings beside it still exit 3. <!-- test_load_errors.py::test_rejected_snapshot_keeps_redacted_inventory_and_only_corrected_settings_raise_findings, test_load_errors.py::test_valid_sibling_still_triggers_exit_three_beside_a_rejected_file -->
- After I fix my main file's load error, the advice for its separate profile file keeps the main file's read-only sandbox. <!-- test_load_errors.py::test_sibling_advice_uses_the_base_sandbox_only_after_its_reviewer_is_fixed -->
- I see that passing variables to a header helper needs a URL and an absolute helper path in the same server entry. <!-- test_load_errors.py::test_header_helper_list_requires_url_and_absolute_path_in_one_entry -->
- When a project config requests those variables, I see that the request needs user or administrator settings. <!-- test_load_errors.py::test_project_cannot_grant_helper_variables_beside_a_valid_selected_snapshot -->
- Invalid variable names stop loading even when the server is off. <!-- test_load_errors.py::test_disabled_helper_with_invalid_variable_names_still_prevents_loading -->

### Codex permission settings in the TUI table
Tests: [test_tui_settings.py](../tests/see_when_codex_skips_my_settings/test_tui_settings.py)

- I see which permission settings Codex ignores directly under `[tui]`, such as `sandbox_mode`, and that they belong above the first table. <!-- test_tui_settings.py::test_misplaced_permission_settings_are_named_with_their_top_level_home -->
- TUI preferences and permission settings in other tables get no such note. <!-- test_tui_settings.py::test_a_tui_preference_and_other_tables_get_no_placement_note -->

### Codex App settings that stop Codex loading the file
Tests: [test_named_app_validation.py](../tests/see_when_codex_skips_my_settings/test_named_app_validation.py), [test_app_reviewers.py](../tests/see_when_codex_skips_my_settings/test_app_reviewers.py), [test_app_template_settings.py](../tests/see_when_codex_skips_my_settings/test_app_template_settings.py)

- When an App's `open_world_enabled`, `destructive_enabled` or `default_tools_enabled`, or a tool's `enabled`, isn't a plain `true` or `false`, I see which App and setting stops Codex loading the file. <!-- test_named_app_validation.py::test_correcting_either_flag_restores_the_sibling_app_warning, test_named_app_validation.py::test_markdown_explains_how_to_correct_a_quoted_boolean, test_named_app_validation.py::test_app_and_tool_flags_reject_integer_zero_and_one, test_named_app_validation.py::test_invalid_open_world_flag_names_the_app_and_preserves_its_sibling, test_named_app_validation.py::test_app_tool_load_errors_name_the_field_in_both_formats -->
- An invalid approval mode or reviewer stops loading too, including in `apps._default`. <!-- test_named_app_validation.py::test_app_tool_load_errors_name_the_field_in_both_formats, test_named_app_validation.py::test_correcting_the_default_mode_restores_the_named_app_warning, test_app_reviewers.py::test_invalid_app_reviewers_name_the_field_and_withhold_the_value_in_both_formats -->
- With an invalid `destructive_enabled` in `apps._default`, destructive tools are shown as unknown for Apps my file omits. <!-- test_app_template_settings.py::test_invalid_template_leaves_apps_not_named_unknown_and_keeps_its_gap -->
- Setting a valid App reviewer leaves the findings unchanged. For an automatic reviewer, I see a gap saying it may decide tool calls instead of asking me. <!-- test_app_reviewers.py::test_accepted_app_reviewers_keep_the_same_configured_observations_as_omission -->

### Codex sandbox exclusions that stop Codex loading the file
Tests: [test_sandbox_exclusions.py](../tests/see_when_codex_skips_my_settings/test_sandbox_exclusions.py)

- When `exclude_slash_tmp` or `exclude_tmpdir_env_var` is quoted text, I see which one stops Codex loading the file. <!-- test_sandbox_exclusions.py::test_correcting_a_rejected_exclusion_restores_the_network_finding -->
- In `workspace-write` mode, changing it to `true` or `false` brings back my network warning. <!-- test_sandbox_exclusions.py::test_correcting_a_rejected_exclusion_restores_the_network_finding -->

### Other Codex Apps when one App setting is invalid
Tests: [test_named_app_validation.py](../tests/see_when_codex_skips_my_settings/test_named_app_validation.py), [test_app_reviewers.py](../tests/see_when_codex_skips_my_settings/test_app_reviewers.py)

- An invalid setting on one App hides the other App's approval warning until I fix it. <!-- test_named_app_validation.py::test_correcting_either_flag_restores_the_sibling_app_warning, test_named_app_validation.py::test_correcting_the_default_mode_restores_the_named_app_warning, test_named_app_validation.py::test_invalid_open_world_flag_names_the_app_and_preserves_its_sibling, test_named_app_validation.py::test_app_tool_load_errors_name_the_field_in_both_formats -->
- An App that is off still shows why, even with an invalid setting. <!-- test_named_app_validation.py::test_invalid_flag_on_a_disabled_app_keeps_the_off_reason_and_only_the_validation_gap, test_named_app_validation.py::test_withheld_invalid_tool_marks_all_public_tools_unloadable_unless_apps_are_off, test_app_reviewers.py::test_invalid_app_reviewers_name_the_field_and_withhold_the_value_in_both_formats -->
- When a tool's name is withheld, I still see its invalid setting, with `*` in place of the name. <!-- test_named_app_validation.py::test_withheld_invalid_tool_marks_all_public_tools_unloadable_unless_apps_are_off, test_named_app_validation.py::test_disabled_app_reports_a_malformed_setting_when_its_tool_name_is_withheld -->

### Codex rules files with an unclosed bracket or quote
Tests: [test_unbalanced_rules.py](../tests/see_when_codex_skips_my_settings/test_unbalanced_rules.py)

- When a rules file has an unclosed bracket or quote, I see the line where it starts and that Codex may ignore my rules files. <!-- test_unbalanced_rules.py::test_a_selected_file_with_an_unclosed_rule_names_the_file_and_line_in_every_report, test_unbalanced_rules.py::test_a_broken_file_found_beside_default_rules_is_named_once_and_goes_away_when_fixed, test_unbalanced_rules.py::test_a_broken_default_rules_is_named_and_its_valid_neighbor_is_not, test_unbalanced_rules.py::test_two_broken_neighbors_are_each_named_with_their_own_line, test_unbalanced_rules.py::test_the_line_where_an_unbalanced_bracket_or_quote_starts_is_named -->
- Fixing the file clears the warning. <!-- test_unbalanced_rules.py::test_a_broken_file_found_beside_default_rules_is_named_once_and_goes_away_when_fixed -->
- Valid multiline rules, and brackets or quotes inside comments and strings, give no such warning. <!-- test_unbalanced_rules.py::test_a_selected_file_of_valid_multiline_rules_keeps_only_the_some_lines_item, test_unbalanced_rules.py::test_brackets_and_quotes_in_comments_and_strings_do_not_count -->
- When a file's name may be private, I see the line without the name. <!-- test_unbalanced_rules.py::test_a_neighbor_with_a_name_that_cannot_be_shown_is_reported_without_its_name, test_unbalanced_rules.py::test_a_selected_file_with_a_name_that_cannot_be_shown_is_reported_without_its_name, test_unbalanced_rules.py::test_neighbors_with_withheld_names_broken_on_the_same_line_are_counted_in_one_item -->
- I see that other rules files are checked just for unbalanced brackets and quotes, and their rules aren't read. <!-- test_unbalanced_rules.py::test_the_scope_says_other_rules_files_are_checked_only_for_balance -->
- Neighboring files that are links, over 1 MiB, not UTF-8 or pipes skip that check. <!-- test_unbalanced_rules.py::test_a_neighbor_outside_the_file_limits_is_not_checked -->

### Codex profile settings that stop Codex loading the file
Tests: [test_profiles.py](../tests/see_when_codex_skips_my_settings/test_profiles.py)

- I see that a top-level `profile` setting stops Codex 0.172.0 from starting, and that Codex ignores it in project settings. <!-- test_profiles.py::test_selector_and_named_tables_report_different_loading_conditions, test_profiles.py::test_project_file_explains_why_its_selector_can_be_ignored, test_profiles.py::test_each_snapshot_keeps_its_own_profile_message_and_settings -->
- In my main config, I see that a `[profiles]` table stops Codex 0.172.0 from loading when I start it with a matching `--profile` name. <!-- test_profiles.py::test_selector_and_named_tables_report_different_loading_conditions, test_profiles.py::test_each_snapshot_keeps_its_own_profile_message_and_settings -->
- I see that a separate profile file can override my main config, and that I can scan it with `--config`. <!-- test_profiles.py::test_migrated_profile_can_be_inspected_separately_from_the_main_config -->
- A malformed `profiles` value is listed under Not checked, even with `profile` set. <!-- test_profiles.py::test_selector_does_not_hide_a_malformed_profiles_value -->

### Quoted `enabled` values on Codex MCP servers
Tests: [test_server_settings.py](../tests/see_when_codex_skips_my_settings/test_server_settings.py)

- For a quoted `enabled` value, I see the unquoted edit that turns the server on or off. For an unclear value, I see both choices. <!-- test_server_settings.py::test_quoted_true_shows_the_unquoted_edit_to_turn_the_server_on, test_server_settings.py::test_fixing_server_switches_one_at_a_time_removes_only_the_completed_edits, test_server_settings.py::test_an_unrecognized_switch_value_offers_both_unquoted_choices, test_server_settings.py::test_server_switch_edits_for_private_names_identify_the_table_without_revealing_the_name -->

### Codex MCP server settings that stop Codex loading the file
Tests: [test_server_settings.py](../tests/see_when_codex_skips_my_settings/test_server_settings.py), [test_status.py](../tests/see_when_codex_skips_my_settings/test_status.py)

- When a `command` server has an HTTP setting such as `http_headers`, `oauth` or `http_headers_helper`, I see which one stops Codex loading the file. <!-- test_server_settings.py::test_rejected_server_header_opens_with_the_edit_and_counts_once, test_status.py::test_stdio_header_helper_names_the_rejected_setting, test_status.py::test_static_http_headers_require_an_http_server, test_status.py::test_stdio_rejects_http_authentication_settings_by_presence -->
- An HTTP server with `args`, `env`, `env_vars` or `cwd` stops loading too. <!-- test_status.py::test_http_rejects_stdio_settings_by_presence -->
- A literal `bearer_token` stops loading on either kind of server. <!-- test_status.py::test_literal_mcp_bearer_token_is_rejected_on_both_transports -->
- When that file also leaves `sandbox_mode` unset, I'm told to fix the load error first, then check writable folders with `/status`. <!-- test_server_settings.py::test_fixing_only_the_header_keeps_the_folder_question_and_reveals_the_program, test_server_settings.py::test_only_the_file_with_the_rejected_header_gets_the_repair_first_instruction -->
- After I remove `http_headers` from a `command` server, I see the finding for the program that server starts. <!-- test_server_settings.py::test_fixing_only_the_header_keeps_the_folder_question_and_reveals_the_program -->

### Codex model-provider settings that stop Codex loading the file
Tests: [test_provider_settings.py](../tests/see_when_codex_skips_my_settings/test_provider_settings.py)

- When provider settings conflict or are in the wrong place, I see which settings stop loading and what to remove. <!-- test_provider_settings.py::test_rejected_provider_settings_are_named_and_controls_keep_only_credential_gaps, test_provider_settings.py::test_report_names_each_conflict_with_an_edit_and_withholds_private_provider_names, test_provider_settings.py::test_markdown_names_the_rejected_pair_and_offers_to_remove_either_setting -->
- Fixing the conflict clears the load error. A provider's credential command stays listed as a gap. <!-- test_provider_settings.py::test_rejected_provider_settings_are_named_and_controls_keep_only_credential_gaps -->
- A `requires_openai_auth` or `supports_websockets` value other than `true` or `false` stops loading too. <!-- test_provider_settings.py::test_provider_flags_require_booleans_without_revealing_private_names -->

## [see_when_claude_code_skips_my_settings] I see when Claude Code skips settings in a parent folder.
Issue: https://github.com/chalkbadger/stay-safe/issues/1031
Tests: [tests/see_when_claude_code_skips_my_settings/](../tests/see_when_claude_code_skips_my_settings/)

### Parent folders during discovery
Tests: [test_parent_settings.py](../tests/see_when_claude_code_skips_my_settings/test_parent_settings.py)

- When a folder above has settings files Claude Code doesn't load, I see their relative paths and a pointer to `~/.claude/settings.json`. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report -->
- From a Git subfolder, that includes the repository root's shared settings file. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report -->
- My home folder's `.claude` stays out of that note. So does the shared settings file in a parent `.claude` I set as `CLAUDE_CONFIG_DIR`, which is read as my user settings. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report, test_parent_settings.py::test_parent_config_directory_supplies_user_settings -->
- On macOS and Linux, the repository root's local settings, which Claude Code does use, are listed under Not checked. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report -->
- On macOS and Linux, when stay-safe can't find the Git root, Not checked says it couldn't place the local settings. A parent path it can't check is listed too. <!-- test_parent_settings.py::test_unknown_repository_root_leaves_parent_local_settings_under_the_location_gap, test_parent_settings.py::test_unreadable_parent_settings_path_is_an_inspection_gap -->
- The skipped files stay unopened, and my folder names stay out of the report. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report -->

## [share_without_exposing_secrets] My report withholds commands, addresses, tokens and environment values; names need checking before sharing.
Issue: https://github.com/chalkbadger/stay-safe/issues/1
Tests: [tests/share_without_exposing_secrets/](../tests/share_without_exposing_secrets/)

### Codex values left out of a shared report
Tests: [test_codex_project_mcp.py](../tests/share_without_exposing_secrets/test_codex_project_mcp.py), [test_report.py](../tests/share_without_exposing_secrets/test_report.py), [test_apps_server_transport.py](../tests/share_without_exposing_secrets/test_apps_server_transport.py), [test_header_privacy.py](../tests/share_without_exposing_secrets/test_header_privacy.py), [test_rules_file.py](../tests/share_without_exposing_secrets/test_rules_file.py), [test_network_requirements.py](../tests/share_without_exposing_secrets/test_network_requirements.py)

- Private commands, arguments, addresses, credentials and header values stay out of my Codex report, including those in project MCP servers. Recognized packages and hosts can show. <!-- test_codex_project_mcp.py::test_project_mcp_setup_withholds_commands_arguments_addresses_and_credentials, test_report.py::test_report_excludes_private_values, test_report.py::test_named_environment_and_command_are_withheld_in_all_report_formats, test_apps_server_transport.py::test_reserved_server_transport_values_are_withheld_in_each_format -->
- With `--check-header-credentials`, private header names and values still stay out. <!-- test_header_privacy.py::test_checked_header_values_and_private_names_stay_out_of_every_cli_output -->
- A saved approval's private words, justification and examples stay out of the report. <!-- test_rules_file.py::test_multiline_approval_withholds_private_words_and_uses_only_the_pattern_for_risks -->
- The program names a saved approval can show are listed in `harnesses/codex.md`. <!-- test_rules_file.py::test_shown_program_names_are_the_list_in_the_meanings_document -->
- Domain patterns and unchecked text in my Codex system network rules stay private. <!-- test_network_requirements.py::test_domain_patterns_and_unchecked_network_text_stay_private -->

### Model gateway addresses
Tests: [test_claude_gateway_privacy.py](../tests/share_without_exposing_secrets/test_claude_gateway_privacy.py), [test_codex_gateway_privacy.py](../tests/share_without_exposing_secrets/test_codex_gateway_privacy.py)

- A custom model gateway still gets a warning, with its address withheld. A Codex provider name that looks like a token is withheld too. <!-- test_claude_gateway_privacy.py::test_public_and_loopback_gateway_addresses_stay_out_of_every_format, test_codex_gateway_privacy.py::test_selected_gateway_address_stays_out_of_every_format -->

### Hosted MCP server addresses
Tests: [test_remote_mcp_privacy.py](../tests/share_without_exposing_secrets/test_remote_mcp_privacy.py)

- For a hosted server in the catalog, the report withholds header values and the URL beyond the host. <!-- test_remote_mcp_privacy.py::test_only_catalog_hosts_and_setting_names_can_appear_in_reports -->
- A host outside the catalog is withheld. <!-- test_remote_mcp_privacy.py::test_only_catalog_hosts_and_setting_names_can_appear_in_reports -->

### Claude Code values left out of a shared report
Tests: [test_private.py](../tests/share_without_exposing_secrets/test_private.py), [test_claude_report.py](../tests/share_without_exposing_secrets/test_claude_report.py), [test_claude_sandbox_exceptions.py](../tests/share_without_exposing_secrets/test_claude_sandbox_exceptions.py), [test_skill_command_privacy.py](../tests/share_without_exposing_secrets/test_skill_command_privacy.py), [test_account_file.py](../tests/share_without_exposing_secrets/test_account_file.py), [test_workspace_trust.py](../tests/share_without_exposing_secrets/test_workspace_trust.py), [test_claude_startup_config.py](../tests/share_without_exposing_secrets/test_claude_startup_config.py), [test_mcp_package_privacy.py](../tests/share_without_exposing_secrets/test_mcp_package_privacy.py), [test_mcp_read_only_privacy.py](../tests/share_without_exposing_secrets/test_mcp_read_only_privacy.py)

- When a script name looks like a token, my report hides the name and omits the approval link to the launch. <!-- test_claude_report.py::test_token_shaped_script_approval_has_no_launch_link_or_private_text -->
- My report and its errors leave out the private words of login-bearing Bash approvals while the warning stays visible. <!-- test_claude_report.py::test_login_warnings_keep_private_fragments_out_of_reports_and_errors -->
- Command arguments, domains, hook prompts, writable paths and environment values stay out of my Claude Code report. Known programs and `git push` can show. <!-- test_claude_report.py::test_narrow_git_arguments_stay_out_of_shared_reports, test_claude_report.py::test_claude_code_report_excludes_private_values, test_claude_report.py::test_project_program_commands_stay_withheld_in_every_format, test_claude_sandbox_exceptions.py::test_command_patterns_and_write_paths_stay_out_of_all_formats -->
- A warning about a skill's command shows the line number and withholds the command's argument. A skill name that looks like a token is withheld. <!-- test_skill_command_privacy.py::test_skill_warning_withholds_command_and_private_name -->
- Account details, tokens and project paths in `~/.claude.json` stay out, including when the report explains trust or broad trust marks. <!-- test_account_file.py::test_account_values_in_claude_json_stay_out_of_every_format_and_the_saved_page, test_account_file.py::test_trust_marks_show_without_project_keys_or_adjacent_account_values, test_account_file.py::test_broad_trust_findings_and_unchecked_paths_keep_account_data_private, test_workspace_trust.py::test_project_allow_trust_explanation_keeps_project_keys_and_account_values_private, test_claude_startup_config.py::test_startup_reports_withhold_account_fields_paths_hosts_and_malformed_values -->
- A malformed setting can be named in the report while its value stays out. <!-- test_claude_report.py::test_malformed_hook_and_sandbox_values_stay_out_of_shareable_reports, test_claude_startup_config.py::test_startup_reports_withhold_account_fields_paths_hosts_and_malformed_values -->
- For an MCP server, the package, version and known read-only setting names can show. Its other arguments, credentials, paths and URLs stay out. <!-- test_mcp_package_privacy.py::test_only_the_package_and_version_appear_in_every_format, test_mcp_package_privacy.py::test_lookalike_scope_warnings_keep_credentials_and_withheld_packages_private, test_mcp_read_only_privacy.py::test_catalog_findings_withhold_other_arguments_names_and_values_in_every_output -->
- My reports omit bare `uvx` filenames with the lowercase suffix `.whl`, `.zip`, `.tar`, `.tar.gz`, `.tgz`, `.tar.bz2`, `.tar.xz`, `.tar.lz`, `.tar.lzma`, `.tbz`, `.txz` or `.tlz`, and package names and tags starting with `sk-`, `ghp_`, `gho_`, `ghs_`, `ghu_`, `github_pat_`, `glpat-`, `xox`, `npm_`, `pypi-`, `AKIA`, `ASIA`, `sk_live_`, `rk_live_` or `AIza`. <!-- test_mcp_package_privacy.py::test_only_the_package_and_version_appear_in_every_format -->
- A scoped npm name such as `@scope/ghp_placeholder` still shows, because the check looks at the start of the full name. <!-- test_mcp_package_privacy.py::test_scoped_npm_names_check_the_prefix_from_the_start_of_the_full_name -->
- A Docker image from another registry is shown as withheld when it is outside the read-only catalog. <!-- test_mcp_package_privacy.py::test_images_outside_the_catalog_on_other_registries_stay_withheld -->

- A private approval leaves out the link to a matching npm script that a shared approval shows. <!-- test_private.py::test_private_runner_does_not_link_the_matching_launch -->
- I see the launch from a private hook without the script name. <!-- test_private.py::test_private_hook_launch_keeps_the_warning_without_the_script_name -->
- When I include private approvals, my combined reports and saved page withhold private names, arguments, addresses and login values. <!-- test_private.py::test_private_details_withheld_in_both_agent_reports_and_saved_page -->

### Claude Code managed policy values left out of a shared report
Tests: [test_claude_managed_settings.py](../tests/share_without_exposing_secrets/test_claude_managed_settings.py), [test_claude_windows_managed_settings.py](../tests/share_without_exposing_secrets/test_claude_windows_managed_settings.py), [test_claude_managed_policy_access.py](../tests/share_without_exposing_secrets/test_claude_managed_policy_access.py)

- Private values in managed policy stay out of the report, including on Windows. <!-- test_claude_managed_settings.py::test_system_policy_values_stay_private_and_scan_leaves_the_file_and_cache_alone, test_claude_managed_settings.py::test_profile_and_drop_in_values_stay_private_in_all_reports, test_claude_windows_managed_settings.py::test_private_windows_policy_values_stay_out_of_each_format -->
- When a drop-in can't be read or parsed, Not checked identifies it by its number in the source list without showing its filename or location. <!-- test_claude_managed_settings.py::test_unreadable_drop_ins_use_numbered_labels_without_paths_in_all_reports -->
- Warnings about who can change the policy withhold account and group names and link targets. <!-- test_claude_managed_policy_access.py::test_managed_access_findings_withhold_account_group_link_and_policy_details_in_each_format -->
- Scanning my system policy file leaves it unchanged. <!-- test_claude_managed_settings.py::test_system_policy_values_stay_private_and_scan_leaves_the_file_and_cache_alone -->

### Names to check before sharing a report
Tests: [test_report.py](../tests/share_without_exposing_secrets/test_report.py), [test_mcp_package_privacy.py](../tests/share_without_exposing_secrets/test_mcp_package_privacy.py), [test_page.py](../tests/share_without_exposing_secrets/test_page.py)

- Server and package names can show as written, so the report reminds me to check them before sharing. <!-- test_report.py::test_names_are_shown_as_written_and_the_report_says_to_check_them, test_mcp_package_privacy.py::test_the_before_sharing_reminder_covers_package_names -->
- Names containing HTML or Markdown links appear as plain text on the saved page. <!-- test_page.py::test_names_with_html_characters_are_shown_as_written_not_as_markup -->

## [export_private_sarif] I can share findings and inspection gaps in SARIF. Configuration names can appear in the export. Private input paths and command details are withheld.
Issue: https://github.com/chalkbadger/stay-safe/issues/204
Tests: [tests/export_private_sarif/](../tests/export_private_sarif/)

### What a SARIF export contains
Tests: [test_sarif.py](../tests/export_private_sarif/test_sarif.py)

- A complete inspection with no findings exports SARIF with no results or warnings. <!-- test_sarif.py::test_complete_and_gaps_only_reports_distinguish_an_empty_result_from_incomplete_inspection -->
- Saved-rule findings keep their rule ID, explanation and logical entry ID. <!-- test_sarif.py::test_each_risk_keeps_its_rule_explanation_and_logical_entry_and_each_gap_is_a_warning -->
- When I export a committed config I select, I see logical setting locations and pinned rule links without the file path. <!-- test_sarif.py::test_committed_config_keeps_logical_locations_and_pinned_rule_links -->
- In a Codex and Claude Code export, each agent's run holds only its own findings. <!-- test_sarif.py::test_two_agents_keep_their_own_results_and_notifications -->
- I export Codex and Claude Code scans to SARIF, and each result lists its JSON finding's incident IDs. <!-- test_sarif.py::test_each_result_lists_the_incident_ids_its_json_finding_cites -->
- Private paths, commands, addresses and header values stay out of the export. <!-- test_sarif.py::test_private_inputs_stay_withheld_throughout_the_document -->
- Combining `--save` with `--format sarif` is rejected before any HTML page is written. <!-- test_sarif.py::test_save_rejects_sarif_before_writing_any_report -->

## [anyone_can_recheck_a_report] I can identify the code that made a report and reproduce it from the same files.
Issue: https://github.com/chalkbadger/stay-safe/issues/4
Tests: [tests/anyone_can_recheck_a_report/](../tests/anyone_can_recheck_a_report/)

### Which code made my report
Tests: [test_revision.py](../tests/anyone_can_recheck_a_report/test_revision.py), [test_release_archive.py](../tests/anyone_can_recheck_a_report/test_release_archive.py)

- A report from a checkout links its evidence at that checkout's commit. <!-- test_revision.py::test_reports_show_expected_commit_hashes_and_evidence_in_both_formats -->
- In an unzipped release, numbered and separate incident links point to the archived commit. <!-- test_release_archive.py::test_unzipped_archive_links_numbered_and_separate_incidents_in_one_finding -->
- Editing a source file changes the report's fingerprint, even with the same commit. <!-- test_revision.py::test_local_edits_change_hashes_but_never_claim_a_clean_checkout -->
- Without an identifiable commit, the report shows a gap instead of source links. <!-- test_revision.py::test_unknown_revision_cli_withholds_links_and_preserves_findings -->

### Getting the same report from the same files
Tests: [test_repeatable.py](../tests/anyone_can_recheck_a_report/test_repeatable.py), [test_catalog_snapshot.py](../tests/anyone_can_recheck_a_report/test_catalog_snapshot.py)

- Running again with the same code and files gives the same report. <!-- test_repeatable.py::test_report_is_deterministic -->
- When a cited incident changes mid-report, the report still describes one consistent catalog. <!-- test_catalog_snapshot.py::test_a_catalog_change_during_a_report_matches_one_control_and_the_next_report_sees_it -->
- One report opens each incident file once, for both the fingerprint and the links. <!-- test_catalog_snapshot.py::test_one_report_reads_each_catalog_file_once_and_the_next_report_sees_changes -->
- If I can't open a separate incident file, the report shows a gap for it. <!-- test_catalog_snapshot.py::test_a_separate_incident_file_i_cannot_open_gives_a_gap_in_checkout_and_wheel -->
- If a cited separate incident file is missing, the report shows a citation gap. <!-- test_catalog_snapshot.py::test_checkout_and_installed_wheel_keep_links_gaps_and_an_inventory_digest -->

## [find_feedback] I can report a problem, suggest an idea or challenge a finding without sharing private files.
Issue: https://github.com/chalkbadger/stay-safe/issues/53
Tests: [tests/find_feedback/](../tests/find_feedback/)

### Where I find the feedback link
Tests: [test_feedback.py](../tests/find_feedback/test_feedback.py)

- The Markdown and HTML reports each include the feedback link once. <!-- test_feedback.py::test_reports_link_once_and_json_stays_a_document -->
- An argument error shows the feedback link without repeating my private arguments. <!-- test_feedback.py::test_argument_errors_link_once_without_echoing_private_arguments -->

### Feedback forms for problems, ideas and challenges
Tests: [test_forms.py](../tests/find_feedback/test_forms.py)

- Each form lets me give the context without attaching a report. <!-- test_forms.py::test_forms_collect_context_without_requiring_a_report -->
- For private names, the challenge form suggests rerunning on a sample config with made-up names. <!-- test_forms.py::test_finding_field_explains_how_to_share_a_warning_with_private_names -->

### Requesting a public MCP server
Tests: [test_known_server_form.py](../tests/find_feedback/test_known_server_form.py)

- I open the MCP request form and see required fields for a public server identifier and a link to the vendor's documentation, with guidance to keep private names and tokens out. <!-- test_known_server_form.py::test_the_request_form_asks_for_public_server_details_and_documentation -->

## [track_codex_releases] I can see which new Codex releases changed the sources or configuration fields behind the report.
Issue: https://github.com/chalkbadger/stay-safe/issues/128
Tests: [tests/track_codex_releases/](../tests/track_codex_releases/)

### What the Codex release checker reports
Tests: [test_drift.py](../tests/track_codex_releases/test_drift.py)

- A stable release lists the cited ranges it changed, not lines moved or changed outside them, and a schema change lists the fields added, changed or removed. <!-- test_drift.py::test_each_stable_release_reports_only_changed_citations_and_schema_differences -->
- A change to a schema field's alternatives or array structure marks that field changed. <!-- test_drift.py::test_schema_branch_and_array_structure_changes_are_reported -->
- Changes to a whole-file citation, or a cited range later deleted, still show up. <!-- test_drift.py::test_whole_file_and_deleted_citations_remain_visible -->

### When the Codex release checker fails
Tests: [test_drift.py](../tests/track_codex_releases/test_drift.py)

- The checker reads every Codex source link in the published `harnesses/codex.md`. <!-- test_drift.py::test_the_published_codex_document_passes_the_citation_check -->
- Missing or invalid scan inputs fail instead of returning clean results. <!-- test_drift.py::test_missing_refs_files_and_invalid_inputs_fail_instead_of_returning_clean_results -->
- A checker run leaves the saved progress where it was, whether it succeeds or fails. <!-- test_drift.py::test_cli_reports_complete_scan_or_explicit_failure_without_advancing_state -->

## [read_codex_release_review] I can follow a release review to see which changes affect my report and which settings stay-safe leaves unchecked.
Issue: https://github.com/chalkbadger/stay-safe/issues/232
Tests: [tests/read_codex_release_review/](../tests/read_codex_release_review/)

### Reading a Codex release review
Tests: [test_review.py](../tests/read_codex_release_review/test_review.py)

- Each release in the scan record has a review with commit-pinned Codex sources. <!-- test_review.py::test_each_indexed_release_leads_to_its_review_and_pinned_sources -->
- The release review says how the report treats each settings group, citing its source. <!-- test_review.py::test_scan_record_links_to_field_dispositions_and_pinned_sources -->
- Running each published example gives the same explanation the review shows. <!-- test_review.py::test_published_example_reports_match_the_cli -->
- Reviewed `plugins`, `tui.keymap` and `features` fields give their documented gaps and exit status. <!-- test_review.py::test_field_groups_give_the_documented_gaps_and_exit_status -->

## [check_open_cases] I can check which open Codex reporting bugs still reproduce.
Issue: https://github.com/chalkbadger/stay-safe/issues/316
Tests: [tests/check_open_cases/](../tests/check_open_cases/)

### Running the open Codex cases
Tests: [test_command.py](../tests/check_open_cases/test_command.py), [test_inputs.py](../tests/check_open_cases/test_inputs.py), [test_verdicts.py](../tests/check_open_cases/test_verdicts.py)

- `--open-cases` reports each probe and control twice in Markdown, JSON and SARIF. <!-- test_command.py::test_command_reports_every_probe_and_control_twice_in_each_format -->
- A mistyped option gives a usage error naming the unknown argument. <!-- test_command.py::test_unknown_option_names_the_typo_without_running_any_tests -->
- Each scanner input contains the setting from its issue. <!-- test_inputs.py::test_scanner_receives_each_issue_input_and_its_one_setting_controls -->
- Running a case twice gives each scan a fresh home and working directory. <!-- test_verdicts.py::test_scanner_cannot_inherit_settings_contact_services_or_start_a_child -->
- A scanner that tries to start a program or use the network is stopped. <!-- test_verdicts.py::test_scanner_cannot_inherit_settings_contact_services_or_start_a_child -->
- A pair outside the run inventory fails the check. <!-- test_verdicts.py::test_pairs_outside_the_required_inventory_are_named_and_fail_the_check -->

### Verdicts on open Codex case probes
Tests: [test_verdicts.py](../tests/check_open_cases/test_verdicts.py)

- A fixed setting probe is reported as no longer reproducing its bug. <!-- test_verdicts.py::test_fix_is_named_only_for_the_issue_specific_result -->
- A setting probe with another wrong answer is reported as a different wrong answer. <!-- test_verdicts.py::test_fix_is_named_only_for_the_issue_specific_result -->
- A load error that repeats the malformed value still counts as a different wrong answer. <!-- test_verdicts.py::test_load_error_with_the_supplied_invalid_value_is_still_wrong -->
- I see a fixed verdict when a load error comes with the probe's optional finding and a different wrong answer when that finding comes from a different file. <!-- test_verdicts.py::test_a_load_error_can_keep_only_the_optional_findings_named_by_its_probe -->
- Replacing a probe with its clean control fails the run as identical inputs. <!-- test_verdicts.py::test_copying_a_clean_control_over_its_probe_fails_the_run -->
- A changed saved-approval explanation is flagged with a link to its tracking issue. <!-- test_verdicts.py::test_a_changed_saved_approval_explanation_points_to_252_without_judging_the_wording -->
- The saved-approval wording change is still flagged when other report changes come with it. <!-- test_verdicts.py::test_identifiable_approval_wording_changes_are_reported_alongside_other_changes -->

### Verdicts on open Codex case controls
Tests: [test_verdicts.py](../tests/check_open_cases/test_verdicts.py), [test_inputs.py](../tests/check_open_cases/test_inputs.py)

- An extra finding on a clean control is named in the failure. <!-- test_verdicts.py::test_controls_reject_spurious_and_missing_findings_even_at_exit_zero -->
- If a control loses its credential-read finding, the control fails. <!-- test_verdicts.py::test_controls_reject_spurious_and_missing_findings_even_at_exit_zero -->
- An integer `0` in place of a boolean control value is rejected. <!-- test_inputs.py::test_a_numeric_zero_is_rejected_in_a_boolean_control -->

### Open Codex case scans that fail or change
Tests: [test_verdicts.py](../tests/check_open_cases/test_verdicts.py)

- A failed scan is reported as a crash, a skipped case or an unreadable report. <!-- test_verdicts.py::test_missing_pair_crash_and_unreadable_report_have_separate_failing_results -->
- A different result on the second scan shows which run changed. <!-- test_verdicts.py::test_an_early_failure_on_the_second_scan_survives_all_later_passes -->
- A failure followed by passing scans still gives a failing exit status. <!-- test_verdicts.py::test_an_early_failure_on_the_second_scan_survives_all_later_passes -->

## [independent_incidents] I can add an incident and cite it without renumbering when another incident merges first.
Issue: https://github.com/chalkbadger/stay-safe/issues/681
Tests: [tests/independent_incidents/](../tests/independent_incidents/)

### Adding a separate incident file
Tests: [test_incidents.py](../tests/independent_incidents/test_incidents.py)

- The numbered catalog links to the folder for new incident files. <!-- test_incidents.py::test_catalog_points_to_the_incident_directory -->
- Merging two additions in either order keeps both files' IDs and text. <!-- test_incidents.py::test_parallel_additions_keep_both_ids_and_text_in_either_order -->
- The check rejects a fourth new entry, counting numbered and separate additions together. <!-- test_incidents.py::test_one_limit_covers_numbered_and_separate_entries -->
- An invalid heading, title length or source fails the check, naming the incident. <!-- test_incidents.py::test_invalid_separate_entries_fail_the_catalog_check -->
- A placeholder or unrelated file beside a valid addition fails the check. <!-- test_incidents.py::test_valid_addition_does_not_hide_a_placeholder_or_unrelated_file -->

### Changing a published incident file
Tests: [test_incidents.py](../tests/independent_incidents/test_incidents.py)

- Extending a published description passes the check. <!-- test_incidents.py::test_published_field_accepts_a_body_extension_but_keeps_its_label -->
- Changing a published field label fails the check, naming the incident. <!-- test_incidents.py::test_published_field_accepts_a_body_extension_but_keeps_its_label -->
- Adding another source to a published file passes the check. <!-- test_incidents.py::test_existing_file_accepts_an_extra_source_but_rejects_replacement_and_removal -->

### Separate incident links from a checkout or a wheel
Tests: [test_incidents.py](../tests/independent_incidents/test_incidents.py)

- Checkout and wheel reports link both kinds of incident at the reported commit. <!-- test_incidents.py::test_checkout_and_wheel_link_both_kinds_and_fingerprint_new_evidence -->
- Editing a separate incident in either copy changes the report fingerprint. <!-- test_incidents.py::test_checkout_and_wheel_link_both_kinds_and_fingerprint_new_evidence -->
- Removing the separate incident gives a citation gap. <!-- test_incidents.py::test_checkout_and_wheel_link_both_kinds_and_fingerprint_new_evidence -->
- A wheel rebuilt after switching revisions has the same fingerprint as the checkout. <!-- test_incidents.py::test_rebuilt_wheel_matches_the_current_checkout -->
