# stay-safe claims

## Contents

### Run a scan

- [Run without an agent and find a compatible Python](#runs_without_a_coding_agent-i-can-run-stay-safe-without-an-agent-and-get-guidance-if-my-python-is-too-old)
- [Scan Codex and Claude Code together or choose one with `--agent`](#check_every_installed_agent-i-can-check-my-codex-and-claude-code-settings-in-one-run-or-choose-one-agent-with---agent)
- [Read local Claude Code activity](#read_claude_activity-i-can-see-recorded-claude-code-agents-and-their-starters-for-my-project-and-dates)
- [See what changes when you scan or save a report](#nothing_in_my_setup_changes-stay-safe-leaves-my-settings-unchanged-it-writes-the-report-to-a-file-only-when-i-use---save)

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
- [See what Claude Code can do without asking](#see_what_claude_code_does_without_asking-i-see-what-claude-code-can-do-without-asking-me-including-in-auto-mode)
- [See how messages from other Claude Code sessions reach me](#see_how_other_sessions_reach_claude-i-see-what-claude-code-does-with-messages-from-my-other-sessions)
- [Find Claude Code instruction files above my project](#see_instructions_above_my_claude_project-i-see-which-instruction-files-above-my-project-can-reach-claude-code-sessions-started-in-it)
- [Find Claude Code instruction imports outside my working folder](#see_external_claude_instruction_imports-i-see-which-claude-code-instruction-files-import-from-outside-my-working-folder)
- [Find hidden text in instruction files](#see_hidden_claude_instruction_text-i-see-which-instruction-files-and-imports-contain-hidden-text)
- [Find project instructions to run a program while skipping review](#see_project_instructions_to_run_without_review-i-see-where-a-project-instruction-asks-an-agent-to-run-a-program-while-skipping-review)
- [Find model responses passed to a shell](#see_model_shell_calls-i-see-where-project-scripts-pass-model-responses-to-a-shell)
- [Find project scripts that request agent launches with checks off](#see_project_launches_with_checks_off-i-see-where-project-scripts-request-agent-launches-with-checks-off)
- [See what your sandbox actually stops](#see_what_the_sandbox_stops-i-see-what-my-sandbox-actually-stops)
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
Tests: [test_agents.py](../tests/check_every_installed_agent/test_agents.py), [test_project_agent_selection.py](../tests/check_every_installed_agent/test_project_agent_selection.py), [test_mcp_json.py](../tests/check_every_installed_agent/test_mcp_json.py)

- With settings for both agents, I get the Codex report, then the Claude Code report. <!-- test_agents.py::test_default_run_reports_every_installed_agent -->
- With Codex at home and Claude Code in my project, I get both reports. <!-- test_project_agent_selection.py::test_without_agent_homes_or_a_project_file_the_codex_fallback_still_runs -->
- With no Codex folder, I get only the Claude Code report, even with plugins installed. <!-- test_agents.py::test_claude_only_home_keeps_just_its_report_even_with_account_and_extensions -->
- With `.codex` but no `.claude` folder, I get the same report as `--agent codex`. <!-- test_agents.py::test_without_a_claude_folder_the_default_run_is_the_codex_report -->
- With no agent folders, my project's hook appears in a Claude Code report. <!-- test_project_agent_selection.py::test_a_project_hook_is_reported_without_a_claude_home -->
- With only `.claude/settings.local.json` in my project, the Claude Code report says it wasn't inspected. <!-- test_agents.py::test_default_run_names_a_project_local_only_file_without_opening_it -->
- With only `.mcp.json` in my project, the Claude Code report lists its server. <!-- test_mcp_json.py::test_default_run_lists_the_server_of_an_mcp_json_only_project -->
- With no agent folders or project settings, I get the default Codex report. <!-- test_project_agent_selection.py::test_without_agent_homes_or_a_project_file_the_codex_fallback_still_runs -->
- With no agent folders or project settings, adding `--agent codex` gives the same report. <!-- test_agents.py::test_neither_home_keeps_codex_defaults_and_any_explicit_claude_gap -->
- `--workspace` without `--agent` still gives a Codex report saying no Codex config file was found. <!-- test_project_agent_selection.py::test_workspace_keeps_the_codex_report_beside_claude_code_settings -->

### Windows and Unix fixture scans
Tests: [test_native_readers.py](../tests/check_every_installed_agent/test_native_readers.py)

- A fixture home with both agents' settings shows findings for both agents in Markdown and JSON. <!-- test_native_readers.py::test_fixture_home_reports_both_agents_in_markdown_and_json -->
- Selecting a symlinked Claude Code settings file, or a file reached through a Windows junction, gives an inspection gap and no settings. <!-- test_native_readers.py::test_linked_settings_are_reported_as_unread_in_both_formats -->

### Choosing one agent or file on the command line
Tests: [test_agents.py](../tests/check_every_installed_agent/test_agents.py), [test_select_claude_settings.py](../tests/check_every_installed_agent/test_select_claude_settings.py)

- With both agents' settings, `--agent claude` gives only the Claude Code report. <!-- test_agents.py::test_agent_claude_reports_only_claude_code -->
- With `CLAUDE_CONFIG_DIR` set, `--agent claude` reads the permission mode from that folder's `settings.json`. <!-- test_agents.py::test_claude_config_dir_selects_the_claude_folder -->
- `--agent claude` without a Claude Code folder says the folder was not found and no files in it were inspected. <!-- test_agents.py::test_agent_claude_without_its_folder_says_the_folder_was_not_found -->
- Without a Claude Code folder, `--agent claude` still lists servers from `~/.claude.json` or `.mcp.json`. <!-- test_agents.py::test_without_a_claude_folder_the_gap_names_the_folder_and_servers_are_listed -->
- Without a Claude Code folder, `--agent claude` gives a Markdown report that says `~/.claude` was not checked. <!-- test_agents.py::test_without_a_claude_folder_the_gap_names_the_folder_and_servers_are_listed -->
- Selecting both agents with `--config` asks me to choose `codex` or `claude`. <!-- test_agents.py::test_selected_files_need_exactly_one_agent_and_rules_need_codex -->
- `--rules` with `--agent claude` tells me `--rules` reads Codex files only. <!-- test_agents.py::test_selected_files_need_exactly_one_agent_and_rules_need_codex -->
- stay-safe never opens `.claude.json` or `.credentials.json` passed to `--config` or `--rules`. <!-- test_agents.py::test_selected_account_file_never_reaches_the_opener -->
- The report's suggested command, run on a file setting `apiKeyHelper`, reports the configured helper. <!-- test_select_claude_settings.py::test_report_command_finds_the_selected_files_credential_helper -->
- `--help` says `--config` reads Codex settings unless I add `--agent claude`. <!-- test_select_claude_settings.py::test_help_explains_agent_selection_and_independent_files -->
- `--help` says repeating `--config` checks each file independently. <!-- test_select_claude_settings.py::test_help_explains_agent_selection_and_independent_files -->

### Unusual `HOME` and Claude Code folder settings
Tests: [test_agents.py](../tests/check_every_installed_agent/test_agents.py), [test_account_home.py](../tests/check_every_installed_agent/test_account_home.py)

- If `CLAUDE_CONFIG_DIR` names a missing folder or a file, I keep my Codex findings. <!-- test_agents.py::test_bad_configured_claude_home_keeps_codex_findings_and_reports_gap -->
- If `~/.claude` can't be checked, I still get my Codex findings. <!-- test_agents.py::test_inaccessible_claude_directory_keeps_the_other_report -->
- With `HOME` unset, Claude Code findings match those when `HOME` names my home folder. <!-- test_account_home.py::test_an_unset_home_finds_the_claude_settings_in_the_account_home -->
- An empty `HOME` gives no Claude Code findings from my account's home folder. <!-- test_account_home.py::test_an_empty_home_does_not_use_the_account_home -->

### Codex: unusual `CODEX_HOME` folder names
Tests: [test_codex_home_selection.py](../tests/check_every_installed_agent/test_codex_home_selection.py)

- On Unix, a missing folder with an invalid UTF-8 name falls back to `~/.codex`. <!-- test_codex_home_selection.py::test_non_unicode_override_reads_and_labels_the_default_codex_files -->
- On Unix, an existing folder with an invalid UTF-8 name also falls back to `~/.codex`. <!-- test_codex_home_selection.py::test_existing_non_unicode_folder_reads_and_labels_the_default_codex_files -->
- In a Claude Code-only home, an invalid UTF-8 name still gives the Claude Code report. <!-- test_codex_home_selection.py::test_non_unicode_override_does_not_select_codex_in_a_claude_only_home -->
- Under an ASCII filesystem codec, a valid UTF-8 name still gives findings from that folder. <!-- test_codex_home_selection.py::test_valid_utf8_override_keeps_its_original_filesystem_path -->
- On Windows, a name with an unpaired surrogate falls back to the default folder. <!-- test_codex_home_selection.py::test_windows_home_lookup_accepts_paired_surrogates_and_ignores_unpaired_ones -->

### Claude Code: unread `.claude/settings.local.json` in Git folders on macOS and Linux
Tests: [test_local_settings.py](../tests/check_every_installed_agent/test_local_settings.py)

- Copies in my Git subfolder and at the repository root are both listed as unread. <!-- test_local_settings.py::test_subfolder_discovery_names_both_root_and_starting_copies -->
- From a subfolder, I see the repository root named before the command to inspect its local settings. <!-- test_local_settings.py::test_subfolder_discovery_names_both_root_and_starting_copies -->
- From a linked worktree, I see the main checkout named before the command to inspect its local settings. <!-- test_local_settings.py::test_worktree_discovery_reports_the_unread_main_checkout_file_privately -->
- A repository-root copy is enough for discovery to select Claude Code. <!-- test_local_settings.py::test_subfolder_discovery_names_both_root_and_starting_copies -->
- When the repository root holds the only unread copy, my report links to the manual Git checks. <!-- test_local_settings.py::test_subfolder_discovery_names_both_root_and_starting_copies -->
- My Markdown and SARIF reports link to the manual Git checks once when they name two unread copies. <!-- test_local_settings.py::test_subfolder_discovery_names_both_root_and_starting_copies -->
- In a linked worktree, the main checkout's copy is listed as unread. <!-- test_local_settings.py::test_worktree_discovery_reports_the_unread_main_checkout_file_privately -->
- My linked worktree report links to the manual Git checks for the main checkout's copy. <!-- test_local_settings.py::test_worktree_discovery_reports_the_unread_main_checkout_file_privately -->
- Every report format says "main checkout" instead of my private folder names. <!-- test_local_settings.py::test_worktree_discovery_reports_the_unread_main_checkout_file_privately -->
- If `.git` points to a missing directory, I'm warned the file's location couldn't be checked. <!-- test_local_settings.py::test_uncertain_location_keeps_the_starting_copy_visible -->
- With a broken `.git` file, my starting folder's copy is still listed as unread. <!-- test_local_settings.py::test_uncertain_location_keeps_the_starting_copy_visible -->
- With a broken `.git` file and no agent settings, I get the default Codex report. <!-- test_local_settings.py::test_an_unresolved_git_marker_alone_keeps_the_default_codex_report -->
- Outside Git, a copy only in a parent folder produces no finding or inspection gap. <!-- test_local_settings.py::test_outside_git_and_home_root_ignore_a_parent_copy -->
- When my home folder is the Git root, a copy there gets no warning. <!-- test_local_settings.py::test_outside_git_and_home_root_ignore_a_parent_copy -->
- When I scan from a Git subfolder with empty user settings and the root copy is unread or its location is unknown, I see neither the Bash sandbox-off summary nor the advice to set `permissions.defaultMode`. <!-- test_local_settings.py::test_unread_root_or_unknown_location_withholds_sandbox_and_mode_messages -->

## [read_claude_activity] I can see recorded Claude Code agents and their starters for my project and dates.
Issue: https://github.com/chalkbadger/stay-safe/issues/1760
Tests: [tests/read_claude_activity/](../tests/read_claude_activity/)

### Local sessions and their starters
Tests: [test_activity.py](../tests/read_claude_activity/test_activity.py)

- I see a dated main session with three helpers grouped by starter when I select the project by relative or absolute path. <!-- test_activity.py::test_starters_and_scope -->
- I see another agent for a helper with the spawning tool ID. <!-- test_activity.py::test_starters_and_scope -->
- I see a script for a workflow worker. <!-- test_activity.py::test_starters_and_scope -->
- I see `starter not recorded` for a main session and a helper without launch metadata. <!-- test_activity.py::test_starters_and_scope -->
- My made-up login stays out of the activity output and errors. <!-- test_activity.py::test_starters_and_scope -->
- I see why a missing record cannot rule out activity and who can change these files. <!-- test_activity.py::test_starters_and_scope -->
- I get usage guidance for missing arguments or invalid dates. <!-- test_activity.py::test_arguments -->
- With supported activity outside my dates I see no matches. <!-- test_activity.py::test_valid_history_outside_window -->
- I see `Not checked` for missing history or a damaged session. <!-- test_activity.py::test_incomplete -->
- I still see the readable session alongside a warning about unsupported records. <!-- test_activity.py::test_damaged_lines_keep_neighbor_and_flag_gaps -->
- I still see a helper when its parent session is missing and its starter metadata is malformed. <!-- test_activity.py::test_preserves_helper -->
- I get a partial report with links and a pipe present, with file writes and socket use trapped. <!-- test_activity.py::test_only_selected_regular_files -->
- I get my usual Claude Code scan with conversation access trapped. <!-- test_activity.py::test_plain_scan -->
- I see `you` for the typed prompt and a reference to its session for the subprocess it started. <!-- test_activity.py::test_recorded_parent_after_selection -->
- I see that the parent is outside my selection when its activity falls before my dates. <!-- test_activity.py::test_recorded_parent_after_selection -->
- I see `a program (claude -p or the SDK)` for an initial SDK prompt even with a later typed prompt. <!-- test_activity.py::test_first_prompt_metadata -->
- I see an unknown starter when a later prompt is the first with recognized launch metadata. <!-- test_activity.py::test_first_prompt_metadata -->
- I see `Not checked` and an unknown starter for a malformed or conflicting subprocess marker. <!-- test_activity.py::test_rejects_unreliable_parent -->
- I see the sessions in a parent cycle without a starter attribution. <!-- test_activity.py::test_cyclic_links -->
- I still see the typed starter and recorded parent when extra event types appear. <!-- test_activity.py::test_other_row_types_preserve_starters -->
- I see `Not checked` and an unknown starter for malformed opening records. <!-- test_activity.py::test_broken_records_clear_starter -->
- I see a bare helper count when the metadata gives a parent agent ID without a tool ID. <!-- test_activity.py::test_parent_agent_without_tool_id -->
- I see the recorded terminal, desktop or program starter on older prompts and prompts without a version. <!-- test_activity.py::test_older_prompt_labels -->
- I see an unknown starter when a desktop label is missing or unrecognized. <!-- test_activity.py::test_older_prompt_labels -->
- I see the terminal, desktop or program starter in the first line for a matching prompt. <!-- test_activity.py::test_older_prompt_labels -->
- I see a session counted as started from another session when its parent falls outside my dates. <!-- test_activity.py::test_recorded_parent_after_selection -->
- I see the desktop starter alongside an unknown launch origin for a null or external UUID launch ID. <!-- test_activity.py::test_launch_id -->
- I see an invalid marker gap for a missing or malformed launch ID. <!-- test_activity.py::test_launch_id -->
- I see the helper without a gap when access to the title, paired prefix and model logs is trapped. <!-- test_activity.py::test_title_prefix_and_model_logs -->
- I see an unsupported entry for a lone prefix, a lookalike or a misplaced artifact. <!-- test_activity.py::test_artifact_limits -->
- I see one stopped file and no later session row after an oversized line. <!-- test_activity.py::test_oversized_line -->
- I see a first line summarizing sessions by starter and the helper total. <!-- test_activity.py::test_order_and_grouping -->
- I see the correct parent number after sorting sessions by day. <!-- test_activity.py::test_order_and_grouping -->
- I see two helpers started by another agent on the main session line. <!-- test_activity.py::test_order_and_grouping -->
- I see file counts by problem alongside the unsupported directory entry count. <!-- test_activity.py::test_gap_counts -->
- I still see the typed starter after compaction or a clear. <!-- test_activity.py::test_continuations -->
- I see a gap for an unknown launch origin or link method alongside the typed starter. <!-- test_activity.py::test_launch_and_unsupported_links -->
- I see an unknown starter when a subprocess link conflicts with another origin. <!-- test_activity.py::test_conflicting_sources -->
- I still see the typed starter after later damage. <!-- test_activity.py::test_later_damage -->
- I see one affected file for two bad timestamps in that file. <!-- test_activity.py::test_later_damage -->
- I see activity on the days my session moves into a subfolder and back. <!-- test_activity.py::test_scope_follows_main -->
- I see a helper in a worktree once the main session establishes my project. <!-- test_activity.py::test_helper_scope -->
- I see neither the other project's session nor its helper when the folders share a storage key. <!-- test_activity.py::test_collision -->
- I see no gap for an empty session folder or one containing tool results and task data. <!-- test_activity.py::test_session_artifacts -->
- I see a gap for an unrecognized folder beside the tool results. <!-- test_activity.py::test_session_artifacts -->
- I see which identity or directory check failed for an invalid activity entry. <!-- test_activity.py::test_bad_identity -->
- I see `you` for a typed prompt on 2.1.357. <!-- test_activity.py::test_typed_version_boundary -->
- I see `a program (claude -p or the SDK)` for the SDK prompt on 2.1.357. <!-- test_activity.py::test_program_version_boundary -->
- I see `a program (claude -p or the SDK)` for the SDK prompt on 2.1.1. <!-- test_activity.py::test_program_version_boundary -->
- I see `starter not recorded` when the typed or SDK prompt lacks `parentUuid`. <!-- test_activity.py::test_missing_parent_uuid -->
- I see `Not checked` in place of the session when I add a hard link to its transcript. <!-- test_activity.py::test_hard_linked_transcript -->

## [nothing_in_my_setup_changes] stay-safe leaves my settings unchanged. It writes the report to a file only when I use `--save`.
Issue: https://github.com/chalkbadger/stay-safe/issues/1
Tests: [tests/nothing_in_my_setup_changes/](../tests/nothing_in_my_setup_changes/)

### What the Codex plugin does at startup
Tests: [test_codex_plugin_data_access.py](../tests/nothing_in_my_setup_changes/test_codex_plugin_data_access.py)

- The startup scan makes one GET for the fixed public data file with no settings in the request and leaves my setup unchanged. <!-- test_codex_plugin_data_access.py::test_startup_fetches_only_the_public_file_and_leaves_setup_unchanged -->

### What a scan leaves untouched
Tests: [test_inspected_setup.py](../tests/nothing_in_my_setup_changes/test_inspected_setup.py), [test_save.py](../tests/nothing_in_my_setup_changes/test_save.py)

- Scanning a Codex settings or rules file, with or without `--save`, leaves it unchanged. <!-- test_inspected_setup.py::test_inspection_leaves_inspected_files_unchanged_and_adds_no_files -->
- Before my first saved report, `python3 -B -m stay_safe` without `--save` writes nothing. <!-- test_save.py::test_without_save_nothing_is_written_and_with_save_only_the_report_is_added_or_replaced -->
- Scanning again without `--save` leaves my saved report unchanged. <!-- test_save.py::test_plain_scan_preserves_an_existing_saved_report -->

### Claude Code local settings
Tests: [test_unread_claude_settings.py](../tests/nothing_in_my_setup_changes/test_unread_claude_settings.py)

- Scanning my repository leaves it unchanged and opens neither the local settings nor Git's ignore files. <!-- test_unread_claude_settings.py::test_ordinary_reports_leave_settings_unopened_and_the_repository_unchanged -->
- Scanning my repository starts no program to check the local settings copy. <!-- test_unread_claude_settings.py::test_ordinary_reports_leave_settings_unopened_and_the_repository_unchanged -->
- The manual Git commands in Usage check tracking first and leave the filesystem monitor disabled. <!-- test_unread_claude_settings.py::test_usage_status_checks_run_with_the_configured_filesystem_monitor_disabled -->

### Saving the report with `--save`
Tests: [test_save.py](../tests/nothing_in_my_setup_changes/test_save.py), [test_page.py](../tests/nothing_in_my_setup_changes/test_page.py)

- Running the checkout with `--save` adds or replaces only `stay-safe-report.html` in the checkout folder. <!-- test_save.py::test_without_save_nothing_is_written_and_with_save_only_the_report_is_added_or_replaced -->
- Saving over a `stay-safe-report.html` symbolic link leaves the linked file unchanged. <!-- test_save.py::test_without_save_nothing_is_written_and_with_save_only_the_report_is_added_or_replaced -->
- If the report can't be saved, I see "Could not save" and the full report. <!-- test_save.py::test_when_the_report_cannot_be_written_one_line_says_so_then_the_markdown_report_follows -->
- The saved report has no scripts and loads nothing from outside the file. <!-- test_page.py::test_saved_page_has_no_script_and_loads_nothing_from_outside_the_file -->

### Programs a run starts
Tests: [test_starts_no_program.py](../tests/nothing_in_my_setup_changes/test_starts_no_program.py), [test_chalkbadger_data_access.py](../tests/nothing_in_my_setup_changes/test_chalkbadger_data_access.py), [test_claude_version_offline.py](../tests/nothing_in_my_setup_changes/test_claude_version_offline.py)

- I get matching results with the bundled data and a selected copy while networking is blocked. <!-- test_chalkbadger_data_access.py::test_bundled_and_selected_data_produce_the_same_matches_without_network -->
- When I scan Claude Code with `--fetch-data`, the scanner makes one GET to the fixed chalkbadger.com address with no setup data and writes nothing. <!-- test_chalkbadger_data_access.py::test_opt_in_makes_one_fixed_get_without_setup_data_or_writes -->

- My Claude Code scan writes nothing and stays offline with bundled or local signed data, or makes one bounded GET without setup data with `--fetch-data`. <!-- test_chalkbadger_data_access.py::test_signed_download_is_bounded_and_offline_modes_make_no_request_or_write -->

- Scanning Codex settings that configure hooks, `notify` and an MCP server starts no program. <!-- test_starts_no_program.py::test_codex_and_claude_code_scans_rules_save_and_check_env_start_no_program -->
- Scanning Claude Code settings that configure hooks, a status line and an MCP server starts no program. <!-- test_starts_no_program.py::test_codex_and_claude_code_scans_rules_save_and_check_env_start_no_program -->
- When I scan an MCP server with an unpinned lookalike package scope, the scan starts no program and makes no network lookup. <!-- test_starts_no_program.py::test_scanning_an_unpinned_lookalike_package_starts_no_program_or_network_lookup -->
- When I scan a Supabase MCP server with read-only mode configured, I see the read-only result without starting a program or making a network lookup. <!-- test_starts_no_program.py::test_catalog_read_only_check_starts_no_program_and_makes_no_network_lookup -->
- When I run an ordinary scan with an affected MCP Git server pin, I see the bundled advisory and the maintainers' trust guidance without starting a program or making a network lookup. <!-- test_starts_no_program.py::test_default_scan_reports_the_bundled_git_advisory_without_a_network_lookup -->
- An ordinary Claude Code scan reports the version from my affected native launcher and gives the advisory and fixed release without starting a program or making a network request. <!-- test_claude_version_offline.py::test_scanning_the_native_launcher_reports_the_advisory_without_running_programs_or_network -->
- When I run an ordinary scan with the MCP Git Docker image configured in both agents, I see the upstream trust guidance without starting a program or making a network lookup. <!-- test_starts_no_program.py::test_default_scan_reports_git_docker_guidance_without_running_a_program_or_using_network -->
- I see selected local MCP advisories without the scanner starting a program or making a network lookup. <!-- test_starts_no_program.py::test_selected_advisory_starts_no_program_and_uses_no_network -->
- When I select a Windows network share for local advisories, the scanner reports an inspection gap before reading the file. <!-- test_starts_no_program.py::test_selected_advisory_rejects_windows_shares_before_reading -->
- When I select an extended Windows share or another unsupported device path, I see the local-file gap before the scanner reads the file. <!-- test_starts_no_program.py::test_extended_windows_shares_and_non_drive_paths_stop_before_reading -->
- Scanning a rules file with `--rules` starts no program. <!-- test_starts_no_program.py::test_codex_and_claude_code_scans_rules_save_and_check_env_start_no_program -->
- Saving a Codex and Claude Code report with `--save` starts no program. <!-- test_starts_no_program.py::test_codex_and_claude_code_scans_rules_save_and_check_env_start_no_program -->
- Checking environment names with `--check-env` starts no program. <!-- test_starts_no_program.py::test_codex_and_claude_code_scans_rules_save_and_check_env_start_no_program -->
- Scanning with `--config`, `--workspace`, `--check-header-credentials`, `--format json` or `--format sarif` starts no program. <!-- test_starts_no_program.py::test_selected_files_workspace_header_check_json_and_sarif_start_no_program -->

### Claude Code plugin startup
Tests: [test_claude_plugin_data_access.py](../tests/nothing_in_my_setup_changes/test_claude_plugin_data_access.py)

- The startup hook uses the scanner's fixed public GET, leaves settings unchanged, and writes no data or report. <!-- test_claude_plugin_data_access.py::test_startup_fetches_public_data_without_writing_to_the_project_or_home -->

## [overview_lists_findings_first] I can scan the report and reach each finding's details.
Issue: https://github.com/chalkbadger/stay-safe/issues/82
Tests: [tests/overview_lists_findings_first/](../tests/overview_lists_findings_first/)

### Managed settings
Tests: [test_managed_sandbox_scope.py](../tests/overview_lists_findings_first/test_managed_sandbox_scope.py)

- When managed policy and my user file disagree, I see `Sandbox in this file:` for my user switch beside the summary naming the managed file. <!-- test_managed_sandbox_scope.py::test_user_switch_is_file_scoped_beside_the_managed_sandbox_summary_in_both_directions -->

### Combined report opening
Tests: [test_combined_summary.py](../tests/overview_lists_findings_first/test_combined_summary.py)

- In a mixed project, I see each agent's finding count and leading risk before the two full Markdown reports. <!-- test_combined_summary.py::test_mixed_project_opens_with_counts_and_top_risks_linked_to_complete_reports -->
- On the saved page, I can jump to each agent's report heading. <!-- test_combined_summary.py::test_saved_page_links_land_on_the_two_report_headings -->
- In the terminal, I see a separate start-up flag count that disappears when I rescan without flags. <!-- test_combined_summary.py::test_terminal_separates_startup_flags_from_numbered_findings_and_clears_on_rescan -->
- If Claude Code settings were unavailable, I see the saved page link to its unassessed report beside the Codex credential warning. <!-- test_combined_summary.py::test_unassessed_claude_links_to_its_gap_beside_the_codex_credential_warning -->
- I can follow the combined report's link to shared project launch repairs and evidence. <!-- test_combined_summary.py::test_combined_launch_guidance_links_to_the_shared_repairs_and_evidence -->

### Codex report overview
Tests: [test_terminal.py](../tests/overview_lists_findings_first/test_terminal.py), [test_overview.py](../tests/overview_lists_findings_first/test_overview.py)

- By default, I see plain text and full source URLs in the terminal. <!-- test_terminal.py::test_terminal_default_is_plain_with_links_and_private_values_withheld -->
- In Markdown, I see each finding once in fixed group order, linked to numbered details for its setting and file. <!-- test_overview.py::test_every_finding_appears_once_in_policy_order_with_matching_details -->
- The Codex opening identifies the files read and counts project launches as findings. <!-- test_overview.py::test_codex_opening_counts_launches_as_findings_and_limits_the_file_list -->
- I see a count for the network access, credentials and connected tools group. <!-- test_overview.py::test_network_credentials_and_tools_group_uses_topic_and_count -->
- With a system policy access warning, the Markdown overview describes the access check and counts it as a finding. <!-- test_overview.py::test_system_policy_access_overview_counts_findings_and_names_access_check -->
- With no findings, I still see a reminder that scans can miss risks and the reason for a skipped setting under "Not checked". <!-- test_overview.py::test_no_findings_does_not_imply_safety_or_hide_incomplete_checks -->

### Links from the overview to finding details
Tests: [test_overview.py](../tests/overview_lists_findings_first/test_overview.py), [test_claude_snapshot_labels.py](../tests/overview_lists_findings_first/test_claude_snapshot_labels.py)

- When two files share a title, I see file labels beside the Markdown links and can follow each sandbox-off link in HTML to its own file's details. <!-- test_overview.py::test_two_files_with_the_same_title_keep_their_labels_and_each_link_reaches_its_own_finding -->
- In a saved two-agent report, each overview link takes me to the right agent's finding. <!-- test_overview.py::test_saved_overview_links_reach_each_agents_own_finding_details -->
- When I compare Claude Code auto and bypass snapshots, each repeated title links to the numbered finding for the file named after the link. <!-- test_claude_snapshot_labels.py::test_repeated_titles_label_each_link_to_its_own_snapshot -->

### Sharing paths in the opening
Tests: [test_sharing_path.py](../tests/overview_lists_findings_first/test_sharing_path.py)

- I see how outside text could lead to code execution alongside the warning about reaching other people in Markdown, terminal, saved HTML, JSON and SARIF. <!-- test_sharing_path.py::test_overlapping_paths_lead_once_and_withhold_arguments_in_each_format -->
- The combined report leads its Claude Code summary with the shared risk. <!-- test_sharing_path.py::test_overlapping_paths_lead_once_and_withhold_arguments_in_each_format -->
- The warning withholds my push destination. <!-- test_sharing_path.py::test_overlapping_paths_lead_once_and_withhold_arguments_in_each_format -->
- My warning qualifies the approvals outside auto mode and points out GitHub reviews the scan cannot see. <!-- test_sharing_path.py::test_overlapping_paths_lead_once_and_withhold_arguments_in_each_format -->
- I see one API wildcard supply both file access and a possible GitHub write alongside script execution, with its arguments withheld. <!-- test_sharing_path.py::test_api_prefix_supplies_both_steps_once_and_keeps_arguments_private -->
- I see the API path across discovered settings and in a selected local file, while separate snapshots stay independent. <!-- test_sharing_path.py::test_api_prefix_supplies_both_steps_once_and_keeps_arguments_private -->
- After I add the proposed push prompt, the curl wildcard and script still appear without the direct sharing warning. <!-- test_sharing_path.py::test_wildcard_reader_keeps_the_push_prompt_scoped -->
- I see the six approvals in my mixed project beside their settings positions, with shared removal advice and a warning about overlapping rules. <!-- test_sharing_path.py::test_mixed_web_rules_pair_each_safe_label_with_its_slot_and_share_removal_advice -->
- I still see a possible GitHub write after adding the push prompt, until I move the API approval to ask. <!-- test_sharing_path.py::test_mixed_web_rules_pair_each_safe_label_with_its_slot_and_share_removal_advice -->
- I see the managed API path and administrator guidance without a user-level permission edit under enforced policy. <!-- test_sharing_path.py::test_managed_api_wildcard_and_script_respect_policy -->

### Claude Code web approvals
Tests: [test_web_approvals.py](../tests/overview_lists_findings_first/test_web_approvals.py)

- I see the broad web approval first in Markdown, terminal, saved HTML, JSON and SARIF. <!-- test_web_approvals.py::test_broad_approvals_lead_in_each_format_and_name_the_rule -->
- I see its title on the combined report's Claude Code line. <!-- test_web_approvals.py::test_broad_approvals_lead_in_each_format_and_name_the_rule -->
- I find the covered rule's position in the web warning, outside the remaining saved approvals. <!-- test_web_approvals.py::test_broad_approvals_lead_in_each_format_and_name_the_rule -->
- I see that blanket Bash approvals apply outside auto mode. <!-- test_web_approvals.py::test_broad_approvals_lead_in_each_format_and_name_the_rule -->
- I see why trailing wildcards on curl, wget and gh api leave additional arguments open, including `curl*` and `gh api read *`. <!-- test_web_approvals.py::test_trailing_wildcards_lead_and_offer_scoped_choices -->
- I see why a curl wildcard starting at a local address can reach other addresses while its arguments stay private. <!-- test_web_approvals.py::test_local_curl_wildcards_explain_other_addresses_without_disclosing_arguments -->
- My existing broad approvals keep their shorter advice while a broad API approval can still complete the sharing path. <!-- test_web_approvals.py::test_existing_broad_rules_keep_their_advice_and_api_sharing -->
- I see choices for reading a site, downloading files and approving individual commands. <!-- test_web_approvals.py::test_trailing_wildcards_lead_and_offer_scoped_choices -->
- I see a matching project or managed restriction clear the wildcard warning during discovery while separate scans keep their own warnings. <!-- test_web_approvals.py::test_wildcard_scope_and_sandbox_leave_only_open_prefixes -->
- With a required strict sandbox, I see the warning return for an overlapping command exclusion. <!-- test_web_approvals.py::test_wildcard_scope_and_sandbox_leave_only_open_prefixes -->
- I get no web warning for a fixed address or a matching ask or deny rule. <!-- test_web_approvals.py::test_bounded_and_overridden_rules_stay_out -->
- I see the shell warning clear after requiring a working sandbox with strict, empty network permissions and no retries or exclusions. <!-- test_web_approvals.py::test_shell_repair_closes_only_restricted_commands_and_names_remaining_approvals -->
- I see the other broad approvals that could still work with allowed sites or outside the sandbox. <!-- test_web_approvals.py::test_shell_repair_closes_only_restricted_commands_and_names_remaining_approvals -->
- With strict network limits I see the shell approval return for the WebFetch domain wildcard but stay out for bare WebFetch. <!-- test_web_approvals.py::test_domain_wildcard_also_opens_shell_access_and_hooks_may_intervene -->
- With a command hook I see that it might intervene and Stay Safe can't tell. <!-- test_web_approvals.py::test_domain_wildcard_also_opens_shell_access_and_hooks_may_intervene -->
- I see a project ask rule stop the warning during discovery while separate snapshots keep their own results. <!-- test_web_approvals.py::test_discovery_respects_scope_and_managed_rules_but_selections_are_independent -->
- I see the selected managed policy restrict or supply the approval. <!-- test_web_approvals.py::test_discovery_respects_scope_and_managed_rules_but_selections_are_independent -->
- I see unread local approvals before the count and the local rule when I select its file. <!-- test_web_approvals.py::test_unread_local_notice_precedes_count_and_explicit_local_scan_leads_with_web_finding -->
- I see the sandbox respect which sources can add hosts and exclusions under user and managed restrictions. <!-- test_web_approvals.py::test_managed_and_user_network_limits_filter_project_exceptions_and_hosts -->
- I see a domain grant affect shell access even with WebFetch blocked. <!-- test_web_approvals.py::test_shell_uses_domain_grants_even_with_fetch_blocked_and_checks_proxy_and_denied_hosts -->
- With a custom network proxy I still see the warning despite a sandbox domain denial. <!-- test_web_approvals.py::test_shell_uses_domain_grants_even_with_fetch_blocked_and_checks_proxy_and_denied_hosts -->
- With shell classification enabled I see the remaining shell approval qualified for auto mode. <!-- test_web_approvals.py::test_shell_classifier_qualification_and_mixed_blocked_rules -->
- With the same required sandbox, I see the shell warning in hosted and cloud scans but not locally. <!-- test_web_approvals.py::test_only_local_scan_trusts_the_required_shell_sandbox -->
- I can check the approval and ask Claude Code to remove it from the first finding. <!-- test_web_approvals.py::test_first_finding_keeps_the_approval_edit_check_and_blanket_scope -->
- With a blanket approval I see which Bash commands qualify and how to narrow the rule. <!-- test_web_approvals.py::test_first_finding_keeps_the_approval_edit_check_and_blanket_scope -->
- After limiting sandboxed commands to named sites, I see the unrestricted curl and wget warning clear. <!-- test_web_approvals.py::test_strict_named_sites_close_open_web_access_but_github_and_fetch_can_remain -->
- When GitHub stays allowed, I see the broad GitHub CLI approval in the warning. <!-- test_web_approvals.py::test_strict_named_sites_close_open_web_access_but_github_and_fetch_can_remain -->
- With GitHub CLI approvals alone I see GitHub text named in the title. <!-- test_web_approvals.py::test_broad_approvals_lead_in_each_format_and_name_the_rule -->
- With WebFetch alone I see how a web request could share information. <!-- test_web_approvals.py::test_first_repair_merges_shared_sandbox_step_and_names_remaining_edits -->
- For sandboxed commands without an allowed host I see the warning depend on the configured permission mode. <!-- test_web_approvals.py::test_new_host_decisions_depend_on_mode_unless_commands_can_run_outside -->
- I see the web repair first with the shared sandbox step and the remaining GitHub and WebFetch changes. <!-- test_web_approvals.py::test_first_repair_merges_shared_sandbox_step_and_names_remaining_edits -->
- I read a plain sentence before the settings in the web repair. <!-- test_web_approvals.py::test_first_repair_merges_shared_sandbox_step_and_names_remaining_edits -->
- I can clear the curl warning by applying the first step in user settings with a named site. <!-- test_web_approvals.py::test_applying_first_step_in_user_settings_clears_the_web_warning -->
- When the sandbox is on, the first step skips the instruction to turn it on. <!-- test_web_approvals.py::test_applying_first_step_in_user_settings_clears_the_web_warning -->
- I see the allowed-site caution after the action in the first finding. <!-- test_web_approvals.py::test_applying_first_step_in_user_settings_clears_the_web_warning -->
- With sandboxing off I see the curl warning without a statement that sandbox limits apply. <!-- test_web_approvals.py::test_disabled_sandbox_does_not_claim_limits_apply -->

### Claude Code saved approvals
Tests: [test_saved_approvals.py](../tests/overview_lists_findings_first/test_saved_approvals.py)

- In the terminal, Markdown and saved page, I see broad program approvals before the narrower count in each selected file's summary. <!-- test_saved_approvals.py::test_each_file_links_to_one_group_with_all_rule_positions_and_separate_credentials -->
- With many approvals, I see names only for recognized broad programs in the opening. <!-- test_saved_approvals.py::test_many_rules_add_counts_but_only_known_broad_program_names_to_the_opening -->
- After a curl or wget web finding, a single remaining Bash shortcut still says "Check its scope." <!-- test_saved_approvals.py::test_one_shortcut_after_a_bash_web_finding_keeps_its_short_scope -->
- With 40 or 120 Bash approvals, the terminal, Markdown and saved page show the shared scope and advice once beside the individual edits. <!-- test_saved_approvals.py::test_many_bash_approvals_share_scope_and_advice_but_keep_their_edits -->
- I see unclassified Bash patterns counted as unclear in the opening. <!-- test_saved_approvals.py::test_unclassified_patterns_do_not_count_as_narrower_commands -->
- From the abilities and changes in Markdown and the saved page, I can reach every Bash approval's position in its file. <!-- test_saved_approvals.py::test_each_file_links_to_one_group_with_all_rule_positions_and_separate_credentials -->
- I see each possible credential in a separate numbered finding. <!-- test_saved_approvals.py::test_each_file_links_to_one_group_with_all_rule_positions_and_separate_credentials -->
- In a combined scan, I see the unread local approvals notice before the count of user and project findings. <!-- test_saved_approvals.py::test_combined_discovery_warns_before_the_group_count_and_keeps_project_rules_separate -->
- When the combined report groups saved approvals, I still get one entry per approval in JSON and SARIF. <!-- test_saved_approvals.py::test_exports_keep_the_entry_for_each_approval_after_rendering_a_group -->

### Codex changes in finding order
Tests: [test_fix_first.py](../tests/overview_lists_findings_first/test_fix_first.py)

- With no Codex findings, I see no What to change list. <!-- test_fix_first.py::test_no_findings_leave_out_fix_first -->
- With one to three findings, I see Markdown change links in finding order. <!-- test_fix_first.py::test_markdown_lists_every_fix_when_there_are_one_to_three_findings -->
- With four findings, I can follow four numbered What to change links in finding order to their repairs in Markdown and saved HTML. <!-- test_fix_first.py::test_codex_markdown_and_saved_page_link_all_fixes_before_the_full_list -->
- I still see all four findings in their original overview order. <!-- test_fix_first.py::test_codex_markdown_and_saved_page_link_all_fixes_before_the_full_list -->
- Comparing Codex files, I see a file label beside the findings that share a sandbox change. <!-- test_fix_first.py::test_numbered_fixes_keep_configuration_labels -->
- With full access and on-request approval, I can follow one sandbox change to both findings in Markdown and saved HTML. <!-- test_fix_first.py::test_shared_sandbox_change_links_to_both_findings_and_clears_them -->
- After I apply the workspace-write edit and rescan, the full-access and command findings clear. <!-- test_fix_first.py::test_shared_sandbox_change_links_to_both_findings_and_clears_them -->
- With full access and approvals set to `never`, I see separate changes for commands and tool requests. <!-- test_fix_first.py::test_full_access_distinguishes_command_and_tool_approval_changes -->
- With workspace-write, I can tell credential reads from backup advice and server startup from tool approvals. <!-- test_fix_first.py::test_workspace_and_server_changes_name_the_action_for_each_finding -->
- I can find each rule ranked for the Codex summary in the rule index. <!-- test_fix_first.py::test_every_ranked_rule_has_a_rule_index_entry -->

### Claude Code session findings
Tests: [test_session.py](../tests/overview_lists_findings_first/test_session.py)

- I see start-up flags and restart advice under a separate session count, with one explanation for two options requesting prompts off. <!-- test_session.py::test_session_counts_flags_once_and_file_links_start_at_one -->
- With start-up flags and one file finding, I see only the file finding numbered and counted as a finding. <!-- test_session.py::test_session_counts_flags_once_and_file_links_start_at_one -->
- With or without a start-up flag, I see the bypass mode Claude Code reported before the scan numbered separately from the allow rule. <!-- test_session.py::test_live_bypass_stays_numbered_with_or_without_a_launch_flag -->
- I see the launcher advisory counted and numbered without a file label. <!-- test_session.py::test_launcher_advisory_stays_in_the_numbered_count -->

### Claude Code finding titles and numbering
Tests: [test_overview.py](../tests/overview_lists_findings_first/test_overview.py), [test_terminal.py](../tests/overview_lists_findings_first/test_terminal.py), [test_claude_opening.py](../tests/overview_lists_findings_first/test_claude_opening.py), [test_claude_snapshot_labels.py](../tests/overview_lists_findings_first/test_claude_snapshot_labels.py)

- When Claude Code settings are read and no risks turn up, I see zero findings and a reminder that scans can miss risks. <!-- test_overview.py::test_claude_settings_with_no_findings_keep_the_count_and_reminder -->
- With no findings in my selected settings, I see neither the abilities nor the changes section in Markdown. <!-- test_claude_opening.py::test_no_findings_omit_both_sections -->
- In Markdown and saved HTML, I see numbering continue across groups. <!-- test_overview.py::test_claude_finding_groups_keep_numbered_lists_in_markdown_and_html -->
- For Claude Code report-size fixtures, I see What Claude can do without asking you followed by What to change in the terminal, with no Fix first section. <!-- test_terminal.py::test_claude_size_fixtures_open_with_abilities_and_changes_and_show_titles_once -->
- In those terminal reports, I see each title once at the start of its numbered detail. <!-- test_terminal.py::test_claude_size_fixtures_open_with_abilities_and_changes_and_show_titles_once -->
- In the auto fixture's Markdown, I see the mode and sandbox sentences once above the groups and each linked consequence once at the start of its numbered details. <!-- test_claude_opening.py::test_auto_markdown_moves_the_conditions_and_links_each_title_once -->
- In the auto-mode fixture's terminal report, I see mode and sandbox sentences once above the groups. <!-- test_terminal.py::test_claude_size_fixtures_open_with_abilities_and_changes_and_show_titles_once -->
- In saved auto-mode HTML, I can follow the opening links to numbered findings. <!-- test_claude_opening.py::test_saved_page_has_both_sections_and_working_links -->
- In the bypass fixture's Markdown, I see the mode once above the consequences with its dependent findings. <!-- test_claude_opening.py::test_bypass_mode_uses_the_linked_title_and_keeps_the_bash_consequence_in_details -->
- In that fixture's Markdown details, I see that Bash runs without asking when bypass applies. <!-- test_claude_opening.py::test_bypass_mode_uses_the_linked_title_and_keeps_the_bash_consequence_in_details -->
- In the bypass fixture's terminal opening, I see the mode once above the consequences with its dependent findings. <!-- test_terminal.py::test_claude_size_fixtures_open_with_abilities_and_changes_and_show_titles_once -->
- In the auto and default fixtures, I see short consequences and a shared mode condition listing affected findings, including global instructions for built-in auto. <!-- test_claude_opening.py::test_short_shell_consequences_show_which_lines_depend_on_auto_mode -->
- With sandboxed auto mode and no credential finding, I still see which shell findings depend on auto mode in the opening. <!-- test_claude_opening.py::test_sandboxed_auto_without_the_read_warning_still_scopes_auto_mode -->
- When I select auto and default files, Markdown names the auto file in the mode and sandbox sentences. <!-- test_claude_opening.py::test_two_selected_files_name_the_file_that_selects_auto_and_leaves_the_sandbox_off -->
- For selected explicit and built-in auto snapshots, I see which findings depend on each file's mode. <!-- test_claude_opening.py::test_explicit_and_built_in_auto_conditions_name_their_own_findings -->
- Selecting bypass and auto files, I see each file and its mode-dependent findings in Markdown. <!-- test_claude_opening.py::test_bypass_and_auto_conditions_name_their_own_findings -->
- Selecting two bypass files, I see a separate Markdown mode sentence with each file's own dependent findings. <!-- test_claude_opening.py::test_two_bypass_files_list_only_their_own_mode_findings -->
- In the cloud overview, I can tell the three project commands apart by setting name. <!-- test_overview.py::test_claude_command_titles_name_the_source_and_trigger -->
- I see the command source in credential helper, file suggestion and status line titles. <!-- test_overview.py::test_claude_command_titles_name_the_source_and_trigger -->
- The hook title counts only hooks that can change or approve a matching tool call. <!-- test_terminal.py::test_command_hook_overviews_count_only_hooks_that_can_decide -->
- In grouped Bash details, I see recognized program names and the position of the rule whose program was withheld. <!-- test_claude_opening.py::test_grouped_bash_details_keep_programs_and_withheld_rule_numbers -->
- Comparing two WebFetch snapshots, I see each link identify its snapshot. <!-- test_claude_snapshot_labels.py::test_this_file_titles_name_their_snapshots_even_when_distinct -->
- When discovery reads user and project settings, I see the project path after the WebFetch link. <!-- test_claude_snapshot_labels.py::test_discovery_uses_the_project_path_and_leaves_out_the_setup_pointer -->
- When two selected snapshots have MCP findings, I see the file label before the server state note. <!-- test_claude_snapshot_labels.py::test_mcp_labels_precede_the_state_note -->

### Claude Code: sentence at the top when the Bash sandbox is off
Tests: [test_claude_sandbox_summary.py](../tests/overview_lists_findings_first/test_claude_sandbox_summary.py), [test_claude_snapshot_labels.py](../tests/overview_lists_findings_first/test_claude_snapshot_labels.py)

- With the sandbox off and no sandbox step in What to change, I see advice to set `sandbox.enabled` to `true` in the opening. <!-- test_claude_sandbox_summary.py::test_opening_gives_the_sandbox_step_or_the_sandbox_off_paragraph -->
- If I explicitly disable the sandbox, the opening still says it's off alongside the What to change step and names the file in discovery. <!-- test_claude_sandbox_summary.py::test_explicit_sandbox_off_keeps_the_short_sentence_with_a_sandbox_step -->
- When discovery finds user auto or bypass mode with the sandbox off, I see one sandbox edit in the opening. <!-- test_claude_sandbox_summary.py::test_discovery_gives_one_sandbox_edit_in_the_opening -->
- When my project turns off the sandbox my auto-mode user settings turn on, I see the project sandbox edit once in the opening. <!-- test_claude_sandbox_summary.py::test_discovery_gives_the_project_sandbox_edit_once_when_it_overrides_the_user_setting -->
- With user auto or bypass mode and both files disabling the sandbox, I see both paths in the discovery opening. <!-- test_claude_sandbox_summary.py::test_discovery_names_both_files_that_turn_the_sandbox_off -->
- With no user file and the project sandbox explicitly off, I see the project file's sandbox step in the opening. <!-- test_claude_sandbox_summary.py::test_project_sandbox_reports_off_without_user_settings -->
- When my project enables the sandbox, I see no sandbox-off sentence in the opening. <!-- test_claude_sandbox_summary.py::test_an_override_unknown_or_project_only_omission_does_not_report_sandbox_off -->
- In the discovery opening, I see the project file credited for enabling the sandbox and the user file for selecting auto mode. <!-- test_claude_sandbox_summary.py::test_discovery_names_the_project_sandbox_and_user_mode -->
- If the project file enabling the sandbox may fail to load, I see its path and a conditional sandbox statement in the discovery opening. <!-- test_claude_sandbox_summary.py::test_discovery_qualifies_the_project_sandbox_when_its_file_may_not_load -->
- When my user settings enable the sandbox, I see the user path in the discovery opening. <!-- test_claude_sandbox_summary.py::test_discovery_names_the_user_sandbox_when_enabled_there -->
- When discovery finds user auto mode and project default mode, I see no pointer to other snapshots in the opening. <!-- test_claude_snapshot_labels.py::test_discovery_uses_the_project_path_and_leaves_out_the_setup_pointer -->
- Selecting two files that disable the sandbox, I see the sandbox-off paragraph for the file without a What to change step when the other has one. <!-- test_claude_sandbox_summary.py::test_selected_files_keep_the_sandbox_paragraph_for_the_file_without_an_edit -->
- If I select files that enable, disable and omit the sandbox and What to change has no sandbox step, the sandbox-off sentence names only the file that disables it. <!-- test_claude_sandbox_summary.py::test_selected_files_identify_only_the_snapshot_with_sandbox_explicitly_off -->
- Comparing auto and default files, I get a Claude Code setup pointer for the default file's sandbox state when only the auto file appears in the sandbox-off sentence. <!-- test_claude_snapshot_labels.py::test_sandbox_sentence_points_to_setup_when_it_leaves_out_a_selected_file -->
- When sandbox-on and sandbox-off sentences cover both selected auto files, I see no Claude Code setup pointer. <!-- test_claude_snapshot_labels.py::test_sandbox_sentences_cover_both_selected_files_without_a_setup_pointer -->
- Adding a default-mode file omitted from both sandbox sentences, I see the Claude Code setup pointer in the opening. <!-- test_claude_snapshot_labels.py::test_sandbox_sentences_keep_the_setup_pointer_for_an_unmentioned_third_file -->
- On native Windows without an `unsandboxed_reads` finding, I see advice to use WSL2 once in the sandbox-off opening. <!-- test_claude_sandbox_summary.py::test_on_native_windows_without_the_reads_finding_the_opening_says_the_sandbox_needs_wsl2_once -->
- On native Windows with an `unsandboxed_reads` finding, I see the WSL2 sandbox step without the full Windows note in the opening. <!-- test_claude_sandbox_summary.py::test_on_native_windows_with_the_reads_finding_the_opening_leaves_out_the_windows_note -->
- On macOS or Linux, I see no Windows note in the sandbox-off opening. <!-- test_claude_sandbox_summary.py::test_on_macos_and_linux_the_opening_leaves_out_the_windows_note -->

## [group_claude_report_changes] I can see which settings to change to address Claude Code findings.
Issue: https://github.com/chalkbadger/stay-safe/issues/1249
Tests: [tests/group_claude_report_changes/](../tests/group_claude_report_changes/)

- In auto mode I get Git push and npm publish prompts for leading options with or without arguments, even without a saved publishing approval. `test_sharing_changes.py::test_auto_without_publish_grant_prompts_for_option_forms_and_explains_costs`
- The report distinguishes what auto mode can approve before the change from what prompts after it. `test_sharing_changes.py::test_auto_mode_explains_what_matching_publish_asks_change`
- With Git and GitHub already covered, I can add npm prompts and rescan while script or package access stays visible. `test_sharing_changes.py::test_publish_prompts_remain_after_git_and_github_are_covered`
- Overlapping sharing and built-in auto-mode advice explains the Git option cost once. `test_sharing_changes.py::test_overlapping_implicit_auto_and_sharing_show_option_cost_once`
- A middle wildcard or leading-option prefix can cover option forms while leaving plain push and publish prompts in my block. `test_sharing_changes.py::test_middle_wildcards_and_option_prefixes_cover_only_option_forms`
- The sandbox cost explains that a registry allowed for installs is reachable for publishing. `test_sharing_changes.py::test_auto_without_publish_grant_prompts_for_option_forms_and_explains_costs`
- My block omits Git and npm prompts already covered by a matching ask or deny. `test_sharing_changes.py::test_existing_rules_cover_only_matching_prompts`
- Adding the suggested GitHub MCP prompts closes the remaining direct writes on rescan. `test_sharing_changes.py::test_github_mcp_block_prompts_for_remaining_writes`
- Sandbox advice for a sharing path tells me once that npm and GitHub logins stay readable unless blocked. `test_sharing_changes.py::test_sandbox_advice_names_readable_logins_once_for_install_and_curl`
- The selected bypass finding still warns about script pushes after I add the direct prompts. `test_sharing_changes.py::test_script_warning_stays_with_selected_bypass_after_direct_asks`
- A selected bypass mode offers matching interactive sharing prompts where my rules leave them uncovered. `test_sharing_changes.py::test_bypass_offers_matching_interactive_prompts_and_rescans`
- When a block enables the sandbox I see what can interrupt npm caching and Git staging. `test_sharing_changes.py::test_enabling_sandbox_names_cache_and_staging_costs`
- For a configured GitHub MCP server I see how to ask for a write tool by name without assuming a live tool list. `test_sharing_changes.py::test_only_configured_github_server_supplies_a_write_tool_template`
- After merging the proposed asks for push, merge and publish, I see the remaining script or install approval that could still allow a push. `test_sharing_changes.py::test_merged_block_leaves_only_script_or_package_access`
- With push already covered, the block adds the publishing prompt and the sandbox advice names logins that remain readable. `test_sharing_changes.py::test_mixed_readers_share_one_change_and_name_the_remaining_command`
- After I add direct sharing prompts to a blanket Bash approval, the report still shows how outside text could trigger a script. `test_sharing_changes.py::test_blanket_bash_rescan_keeps_web_and_script_risk_after_direct_asks`
- The custom directory paste block warns me that bare `Edit` asks before every file edit. `test_paste.py::test_bare_edit_cost_precedes_the_custom_directory_paste_block`
- Before enabling failure on sandbox unavailability I see what Claude Code needs to start. `test_paste.py::test_startup_and_merge_instructions_before_paste`
- My Git dry-run add leaves the private backup out whether Git ignores the source or lists it. `test_paste.py::test_private_backup_stays_out_of_git_and_undo_leaves_user_edits`
- My backup and its folder restrict access to me. `test_paste.py::test_private_backup_stays_out_of_git_and_undo_leaves_user_edits`
- My separate user edit leaves the selected scan unchanged. `test_paste.py::test_private_backup_stays_out_of_git_and_undo_leaves_user_edits`
- Undo returns my selected file to its original bytes while keeping my separate user edit. `test_paste.py::test_private_backup_stays_out_of_git_and_undo_leaves_user_edits`
- An unsafe backup folder or symbolic link gives me an error without overwriting my settings. `test_paste.py::test_unsafe_folder_or_link_fails_without_overwriting_settings`
- In Markdown, terminal output and saved HTML I see which file the explicit rescan and undo cover. `test_paste.py::test_rescan_and_undo_scope_and_legacy_instructions_in_readable_formats`
- I see how to restore my older sibling copy. `test_paste.py::test_rescan_and_undo_scope_and_legacy_instructions_in_readable_formats`
- I see how to merge the settings and keep my private backup out of Git. `test_paste.py::test_startup_and_merge_instructions_before_paste`
- I can distinguish the findings cleared by direct prompts from the one that still needs work. `test_paste.py::test_direct_asks_leave_saved_approvals_to_remove`
- I see what can prompt me when the block switches off bypass. `test_paste.py::test_whole_paste_replaces_bypass_only_in_target`
- Entering the settings path with a six-character extension leaves its sibling intact. `test_paste.py::test_six_character_settings_extension_is_not_a_backup`
- I can restore from a different directory using the printed absolute path, while the relative path fails. `test_paste.py::test_six_character_settings_extension_is_not_a_backup`
- I see which saved approvals still need removal after adding direct prompts. `test_paste.py::test_direct_asks_leave_saved_approvals_to_remove`
- I get a default mode replacement when the block targets my selected bypass file. `test_paste.py::test_whole_paste_replaces_bypass_only_in_target`
- When my user file selects bypass, its block includes the switch to default mode. `test_grouped_changes.py::test_discovered_bypass_step_links_the_mode_findings_and_preserves_the_edit_step`
- After merging the block clears my bypass warning, restoring the backup brings it back. `test_paste.py::test_backup_merge_rescan_and_undo_selected_settings`
- A malformed backup path or missing destination gives me an error without changing my files. `test_paste.py::test_restore_rejects_non_backup_and_missing_destination`
- I see confirmation when my settings are restored. `test_paste.py::test_backup_restore_in_new_shell_and_visible_failure`
- With `Read(~/**)` or `Read` already denied, I merge the proposed SSH and AWS denies and see both sandbox blocks confirmed on rescan. `test_paste.py::test_broad_read_rules_keep_missing_sandbox_denies_in_the_block`
- From a different project I can restore the original settings without changing the current project. `test_paste.py::test_restore_from_another_project_uses_only_the_printed_backup_path`
- Leaving the backup placeholder unchanged fails without changing my files. `test_paste.py::test_restore_from_another_project_uses_only_the_printed_backup_path`
- With a relative configuration directory I get an absolute backup path that restores settings even with shell metacharacters in the path. `test_paste.py::test_relative_config_dir_backup_is_absolute_and_restores_literal_characters`
- With the sandbox already on, I merge the auto-mode block and see the home .env block confirmed on rescan without another addition for that file. `test_paste.py::test_merge_auto_with_sandbox_already_on_and_rescan`
- When my first selected snapshot cannot use another home .env deny, I still see the other snapshot's addition in its own advice. `test_paste.py::test_already_on_home_rule_stays_with_its_snapshot`
- With a covering user or managed `kill` ask, grouped edits and Markdown and JSON paste blocks keep the process denies and omit the redundant ask. `test_paste.py::test_managed_kill_ask_leaves_only_the_process_denies`
- With the managed sandbox off and both process denies in place, my grouped edits and paste block add only the plain `kill` ask for that warning. `test_paste.py::test_only_plain_kill_remains_in_process_edits_and_paste`
- With the managed sandbox off, the grouped edits and paste block put `kill` under ask and `pkill` and `killall` under deny. `test_paste.py::test_managed_sandbox_off_keeps_process_ask_and_denies_separate`
- After merging the auto-mode block I see no further block on rescan. `test_paste.py::test_merge_auto_and_rescan`
- I can restore my discovered user settings from the private folder. `test_paste.py::test_discovered_asks_and_costs`
- I see the user file's grouped asks together in the block. `test_paste.py::test_discovered_asks_and_costs`
- I see a separate line for each cost in the auto-mode user report. `test_paste.py::test_discovered_asks_and_costs`
- When I turn on the sandbox, my block omits secret rules that existing blocks or exceptions make unnecessary or ineffective. `test_paste.py::test_sandbox_on_coverage_before_enabling`
- I see the missing-settings command as code in the saved page. `test_paste.py::test_missing_settings_command_in_terminal_and_html`
- When I select a settings file, the backup command prompts for its path on stderr so I can capture the backup path from stdout. `test_paste.py::test_backup_restore_in_new_shell_and_visible_failure`
- I see the new backup path on success and an error when the copy fails. `test_paste.py::test_backup_restore_in_new_shell_and_visible_failure`
- After I merge the auto-mode block and rescan, the push and deletion findings clear. `test_paste.py::test_merge_auto_and_rescan`
- When my project disables the sandbox and my user file selects auto mode, I get a project block with the user asks left in the steps. `test_paste.py::test_mixed_project_keeps_user_asks_manual`
- When my project needs a .env deny, I see its exact pattern and the cost to test commands. `test_paste.py::test_project_rule_and_exception`
- When my sandbox already blocks project `.env` reads, merging the project block clears my partly enforced instruction finding on rescan. `test_paste.py::test_project_instruction_uses_its_grouped_deny_before_unrelated_read_advice`
- When I select two files, the first block asks for the missing GitHub actions in that snapshot. `test_paste.py::test_selected_snapshots_and_conflicts`
- When I use a custom configuration directory, the backup uses its variable. `test_paste.py::test_custom_directory_and_managed_rules`
- With managed-only permission rules, I see the administrator step without a local Read block. `test_paste.py::test_custom_directory_and_managed_rules`
- I see the same proposed settings in Markdown, terminal output, saved HTML and grouped JSON. `test_paste.py::test_formats_agree`
- I can restore my second backup in a new POSIX shell and still have the first copy. `test_paste.py::test_backup_restore_in_new_shell_and_visible_failure`
- When I scan the auto-mode fixture, the Markdown summary links the sandbox and permission edits in finding order, gives the peer-message setting to change and closes with a separate link to the fix in the saved approval finding. `test_grouped_changes.py::test_markdown_groups_fixes_in_finding_order_and_links_the_rest`
- When I scan the auto-mode test settings by discovery or by selecting the file, the findings for rewriting global instructions, pushing, deleting and installing plugins link to their numbered step in place of Change it and Check. `test_grouped_changes.py::test_auto_findings_point_to_their_steps_in_selected_and_discovered_reports`
- When the sandbox step covers the finding for stopping programs, the finding keeps its instructions for where to edit and check the deny rules. `test_grouped_changes.py::test_auto_findings_point_to_their_steps_in_selected_and_discovered_reports`
- In my saved page, the global instructions finding links to What to change and names the step after the bypass and sandbox edits. `test_grouped_changes.py::test_saved_finding_links_to_the_numbered_step_after_the_bypass_step`
- When discovery finds bypass in my user settings and writable global instructions, the Markdown bypass step links the findings named in the opening's bypass sentence. `test_grouped_changes.py::test_discovered_bypass_step_links_the_mode_findings_and_preserves_the_edit_step`
- When discovery finds bypass in my user settings and writable global instructions, the Markdown instructions finding links to its own edit step. `test_grouped_changes.py::test_discovered_bypass_step_links_the_mode_findings_and_preserves_the_edit_step`
- When I scan two auto-mode snapshots, JSON keeps the permission-rule edits for the two snapshots separate and lists the shared user-settings rule once. `test_grouped_changes.py::test_json_keeps_independent_snapshots_and_deduplicates_user_rules`
- Each auto-mode snapshot's sandbox edit points to its own file-access and process findings by position in JSON. `test_grouped_changes.py::test_sandbox_change_covers_the_process_finding_for_its_own_file`
- In discovery, when the project's `.claude/settings.json` sets `sandbox.enabled` to `false` and my user settings select auto or bypass mode, the sandbox step names `.claude/settings.json`. `test_grouped_changes.py::test_discovery_sandbox_step_names_the_file_that_sets_enabled`
- In discovery, when my project turns the sandbox off and my user settings select auto or bypass mode, the sandbox finding names `.claude/settings.json` in its linked change and Check line. `test_grouped_changes.py::test_discovery_sandbox_step_names_the_file_that_sets_enabled`
- In discovery, when my project turns the sandbox off and my user settings select auto or bypass mode, I see the instruction to set `sandbox.enabled` to `true` once above the findings. `test_grouped_changes.py::test_discovery_sandbox_step_names_the_file_that_sets_enabled`
- The Markdown report gives the shared Bash rule limit once and keeps each finding's examples. `test_grouped_changes.py::test_markdown_states_the_bash_rule_limit_once_and_keeps_each_findings_examples`
- When no change adds Bash rules, the shared limit stays in the finding. `test_grouped_changes.py::test_bash_note_stays_in_the_first_finding_when_no_change_adds_bash_rules`
- In the auto-mode fixture, the saved page links the Monitor edit when my Bash hook's matcher omits Monitor. `test_grouped_changes.py::test_saved_page_links_the_bash_hook_matcher_edit_only_when_monitor_is_missing`
- With two Bash-only hook matcher groups in the auto-mode fixture, the Monitor step names both groups as needing the edit. `test_grouped_changes.py::test_auto_mode_monitor_edit_covers_each_bash_matcher_group`
- In the auto-mode fixture with a plugin Bash hook that omits Monitor, the closing line links the saved approval and hook findings by number without saying they each have their own fix. `test_grouped_changes.py::test_auto_mode_keeps_the_plugin_hook_with_a_monitor_gap_on_the_closing_line`
- When my user settings select bypass mode, I see the `permissions.defaultMode` edit first in What to change. With `--config`, the closing line links to the fix in the bypass finding. `test_grouped_changes.py::test_bypass_change_comes_first_for_a_known_settings_file`
- When my Bash hook continues on failure in bypass mode, What to change gives one `"onFailure": "block"` step with the hook's file, position and finding link, even when I deny `Monitor`. `test_grouped_changes.py::test_what_to_change_names_the_failing_hook_and_links_its_finding_in_bypass_mode`
- When my Bash hook already blocks on failure or my settings select default mode, What to change leaves out the `onFailure` step. `test_grouped_changes.py::test_what_to_change_names_the_failing_hook_and_links_its_finding_in_bypass_mode`
- In What to change I can follow a Codex alias to its own repair and reach the shared launch fix when a Gemini instruction is present. `test_grouped_changes.py::test_what_to_change_links_the_codex_alias_and_shared_launch_advice`
- With Gemini and Claude Code project launches, What to change links to the shared removal advice. `test_grouped_changes.py::test_what_to_change_points_mixed_launches_to_their_shared_fix`
- With one Gemini launch, What to change links to the fix in that finding without saying it has its own fix. `test_grouped_changes.py::test_what_to_change_points_one_gemini_launch_to_its_own_fix`

## [see_every_connection_and_setting] I see supported settings and saved approvals from my files, with defaults identified.
Issue: https://github.com/chalkbadger/stay-safe/issues/13
Tests: [tests/see_every_connection_and_setting/](../tests/see_every_connection_and_setting/)

### Claude Code workspace trust marks
Tests: [test_claude_project_trust.py](../tests/see_every_connection_and_setting/test_claude_project_trust.py)

- From a repository root, a subfolder or a folder outside Git, I see what `~/.claude.json` records for this project in Markdown and JSON. <!-- test_claude_project_trust.py::test_the_report_shows_the_mark_for_the_repository_root_or_the_folder_outside_git -->
- With `CLAUDE_CONFIG_DIR` set, I see the total marks from that account file in Markdown and JSON, with a relative key excluded from the count. <!-- test_claude_project_trust.py::test_the_custom_account_file_counts_only_absolute_project_keys_and_shows_zero -->
- In Markdown and JSON I see how many marked paths are missing (zero when the marked folder still exists) and, beside a positive count, the incident reference and how a folder could be deleted or marked before cloning. <!-- test_claude_project_trust.py::test_the_discovery_report_counts_confirmed_missing_marks_and_explains_them -->

### Codex settings listed from each config file
Tests: [test_config.py](../tests/see_every_connection_and_setting/test_config.py), [test_saved_scan_example.py](../tests/see_every_connection_and_setting/test_saved_scan_example.py)

- I see `notify` in my settings with its command withheld and a finding that it can start a program. <!-- test_config.py::test_known_configuration_has_exact_named_catalog_and_risks -->
- With two config files, each approval policy appears under its own file's label. <!-- test_config.py::test_files_remain_independent_and_identity_preserves_dotted_name -->
- An MCP server name with a period stays whole, quoted in its JSON entry ID. <!-- test_config.py::test_files_remain_independent_and_identity_preserves_dotted_name -->
- The saved-scan example prints the tool-description flag for `team.api` beside its `approve` policy. <!-- test_saved_scan_example.py::test_published_example_pairs_the_flag_with_the_selected_snapshot -->

### Codex network access for commands
Tests: [test_mcp_network_scope.py](../tests/see_every_connection_and_setting/test_mcp_network_scope.py)

- With workspace-write network access off, my snapshot's network line says the limit covers commands only and lists stdio and HTTP MCP servers, including unknown enablement but excluding disabled servers and the reserved ChatGPT Apps server. <!-- test_mcp_network_scope.py::test_network_off_names_stdio_http_and_unknown_servers_in_its_snapshot -->
- With no applicable server or workspace-write network limit, the network line stays unchanged. <!-- test_mcp_network_scope.py::test_network_line_with_no_applicable_servers_or_network_limit_stays_unchanged -->
- My MCP command, host and endpoint stay out of Markdown, plain text, HTML, JSON and SARIF. <!-- test_mcp_network_scope.py::test_server_commands_hosts_and_urls_stay_out_of_report_formats -->

### Codex inheritance left unset in a project file
Tests: [test_codex_project_inheritance.py](../tests/see_every_connection_and_setting/test_codex_project_inheritance.py)

- When I select my workspace's `.codex/config.toml` without `inherit`, Markdown setup and the JSON catalog show it as unset with effective value unknown, alongside `ignore_default_excludes` when set. <!-- test_codex_project_inheritance.py::test_selected_project_setup_shows_unset_inheritance_and_supported_policy_fields -->

### Hooks in the Codex home
Tests: [test_hooks_json.py](../tests/see_every_connection_and_setting/test_hooks_json.py)

- When both files define `PreToolUse`, I see separate entries for `config.toml` and `hooks.json`. <!-- test_hooks_json.py::test_the_same_event_in_both_files_has_two_distinct_sources -->
- Without `config.toml`, I still see my `hooks.json` program alongside command environment and ChatGPT Apps defaults. <!-- test_hooks_json.py::test_home_hooks_give_a_policy_gap_or_a_read_error_even_without_config_toml -->
- I get no hook gap when `hooks.json` is missing or names a directory. <!-- test_hooks_json.py::test_codex_home_without_a_hooks_json_file_gives_no_such_gap -->

### System hooks in a normal Codex scan
Tests: [test_system_folder.py](../tests/see_every_connection_and_setting/test_system_folder.py)

- With `PreToolUse` in my Codex home and system hooks files and no `config.toml` in either folder, I can match each finding to its own file label. <!-- test_system_folder.py::test_system_and_home_hooks_have_distinct_sources_when_both_config_files_are_missing -->
- With a system hooks file and no home config, I still see the command environment and ChatGPT Apps defaults. <!-- test_system_folder.py::test_defaults_are_still_identified_with_a_system_hooks_file_and_no_home_config -->
- With `--config`, `--rules` or both, I get the same report with or without a system hooks file. <!-- test_system_folder.py::test_runs_with_file_arguments_keep_their_selected_scope -->

### Codex system sandbox and approval requirements
Tests: [test_codex_requirements.py](../tests/see_every_connection_and_setting/test_codex_requirements.py)

- I see the legacy approval policy, reviewer and sandbox mode alongside system lists, each with its configured value and source in Markdown and JSON. <!-- test_codex_requirements.py::test_legacy_requirements_show_each_configured_value_and_source_beside_system_lists -->
- For configured sandbox and approval limits, I see the allowed values and their system file in Markdown and JSON. <!-- test_codex_requirements.py::test_system_file_shows_configured_choices_and_source_in_both_reports -->
- When neither `allowed_sandbox_modes` nor `allowed_permission_profiles` sets a sandbox limit, Markdown and JSON say I can change my sandbox and name both keys where an administrator can set the limit. <!-- test_codex_requirements.py::test_sandbox_and_approval_show_where_admins_can_set_missing_limits -->
- When the system file sets no approval limit, Markdown and JSON say I can change my approval policy and name the key where an administrator can limit it. <!-- test_codex_requirements.py::test_sandbox_and_approval_show_where_admins_can_set_missing_limits -->
- When I select a config snapshot or scan only Claude Code, the system requirements file stays unopened. <!-- test_codex_requirements.py::test_selected_snapshots_and_claude_only_leave_the_system_file_unopened -->
- A Windows scan leaves the Unix system requirements file unopened. <!-- test_codex_requirements.py::test_windows_leaves_system_requirements_unopened -->

### Codex system network requirements
Tests: [test_network_requirements.py](../tests/see_every_connection_and_setting/test_network_requirements.py)

- For `network_proxy` and its alias `experimental_network`, I see the source, configured switches and domain rule counts for supported command traffic in Markdown and JSON. <!-- test_network_requirements.py::test_configured_switches_and_domain_counts_for_supported_command_traffic -->

### Codex system plugin requirements
Tests: [test_codex_requirements.py](../tests/see_every_connection_and_setting/test_codex_requirements.py)

- When the system file pins plugins, I see the lock, its value and its source in Markdown and JSON, with an override when my setting differs. <!-- test_codex_requirements.py::test_plugins_pin_shows_the_lock_and_any_override_in_both_reports -->
- Without a plugins pin, my own plugins setting stays outside coverage in Markdown and JSON. <!-- test_codex_requirements.py::test_without_a_plugins_pin_the_user_setting_stays_outside_coverage -->

### Codex system MCP requirements
Tests: [test_codex_requirements.py](../tests/see_every_connection_and_setting/test_codex_requirements.py)

- When the system file lists allowed MCP servers, I see the shareable server names and source in Markdown and JSON, with their command and URL identities withheld. <!-- test_codex_requirements.py::test_mcp_allowlist_shows_names_and_source_with_identities_withheld -->
- When the allowlist is empty, I see that the file allows no MCP servers, and my configured MCP server shows as off in Markdown and JSON. <!-- test_codex_requirements.py::test_empty_mcp_allowlist_shows_no_servers_allowed_and_keeps_codex_apps -->
- In Markdown and JSON I keep my MCP server's configured state and warnings on a match, but a missing list entry or command or URL mismatch shows it as off with the system file named and warnings removed. <!-- test_codex_requirements.py::test_mcp_requirements_filter_by_name_and_identity_in_both_reports -->
- When the system file is absent or has no MCP allowlist, Markdown and JSON keep my MCP servers' configured state and warnings. <!-- test_codex_requirements.py::test_empty_mcp_allowlist_shows_no_servers_allowed_and_keeps_codex_apps -->

### Codex with no config file or approval left unset
Tests: [test_defaults.py](../tests/see_every_connection_and_setting/test_defaults.py), [test_plain_gaps.py](../tests/see_every_connection_and_setting/test_plain_gaps.py)

- Without a default config file, the report opens by saying it checked the defaults. <!-- test_defaults.py::test_absent_config_opens_with_the_defaults_even_when_saved_approvals_are_read -->
- Without a config file, I see the command environment and ChatGPT Apps defaults checked and approval policy and sandbox mode unchecked. <!-- test_defaults.py::test_both_formats_report_cited_defaults_and_retained_gaps -->
- Without a config file, the advice says I can leave approval and sandbox settings unset. <!-- test_plain_gaps.py::test_absent_settings_say_there_is_no_config_file_when_none_was_found -->
- When my file leaves out `approval_policy`, the advice offers keeping it unset before `on-request`. <!-- test_plain_gaps.py::test_an_omitted_approval_policy_offers_inheritance_before_the_on_request_edit -->

### Who answers Codex approval requests
Tests: [test_approvals_reviewer.py](../tests/see_every_connection_and_setting/test_approvals_reviewer.py)

- With `on-request` and `auto_review` or `guardian_subagent`, Markdown and JSON say an AI reviewer answers requests. <!-- test_approvals_reviewer.py::test_an_ai_reviewer_answers_requests_instead_of_me -->
- Setting `approvals_reviewer = "auto_review"` adds no unread-setting item in Markdown, JSON or SARIF. <!-- test_approvals_reviewer.py::test_a_recognized_reviewer_is_not_listed_as_an_unread_setting -->
- With `on-request` and `user`, the reviewer line says Codex asks me, without a desktop-app note. <!-- test_approvals_reviewer.py::test_the_user_reviewer_says_codex_asks_me -->
- With `on-request` and no reviewer set, the reviewer line explains the CLI default from Codex 0.180.0 for eligible workspace-write sessions. <!-- test_approvals_reviewer.py::test_without_the_setting_the_report_explains_the_cli_default -->
- With `never` and `auto_review`, `user` or no reviewer, the report doesn't say who answers requests. <!-- test_approvals_reviewer.py::test_with_approval_never_the_report_does_not_say_the_reviewer_answers -->
- With `approvals_reviewer = "human"` or `1`, Problems in your config file names `approvals_reviewer` and withholds the value. <!-- test_approvals_reviewer.py::test_another_reviewer_value_is_a_config_problem -->

### Codex ChatGPT Apps: which apps are on and which approval applies
Tests: [test_config.py](../tests/see_every_connection_and_setting/test_config.py), [test_chatgpt_apps.py](../tests/see_every_connection_and_setting/test_chatgpt_apps.py), [test_reserved_apps_server.py](../tests/see_every_connection_and_setting/test_reserved_apps_server.py), [test_named_app_validation.py](../tests/see_every_connection_and_setting/test_named_app_validation.py)

- I see my named apps off with `features.apps = false` and `features.connectors` unset, and app warnings stay with files where Apps are on. <!-- test_config.py::test_named_apps_respect_the_apps_switch_in_each_file -->
- For unnamed apps I see whether `apps._default` or Codex's default controls destructive tools, or that `apps._default` turns the apps off. <!-- test_chatgpt_apps.py::test_chatgpt_apps_connection_says_whether_apps_not_named_can_change_data -->
- Disabling `mcp_servers.codex_apps` turns off the ChatGPT Apps connection and its apps in that file only. <!-- test_reserved_apps_server.py::test_disabled_reserved_name_turns_off_only_its_own_files_apps -->
- With approval set on both the reserved server and an app, the app's policy applies. <!-- test_reserved_apps_server.py::test_reserved_server_approval_comes_from_apps_instead_of_its_tool_settings -->
- Tool filters on `mcp_servers.codex_apps` get a note that Codex sessions ignore them. <!-- test_reserved_apps_server.py::test_sessions_ignore_tool_filters_only_on_the_reserved_server -->
- With full access, approval `never` and `codex_apps` off, I get no tool approval warning; adding another MCP server brings it back. <!-- test_reserved_apps_server.py::test_disabled_reserved_name_does_not_supply_a_full_access_tool_connection -->
- An app or tool approval of `auto`, `prompt`, `writes` or `approve` appears beside it. <!-- test_named_app_validation.py::test_app_and_tool_accept_each_codex_approval_mode -->

### Saved Codex approvals and other files in the rules folder
Tests: [test_saved_rules.py](../tests/see_every_connection_and_setting/test_saved_rules.py), [test_other_rules_files.py](../tests/see_every_connection_and_setting/test_other_rules_files.py)

- Each saved approval in a rules file gets its own entry, by line number. <!-- test_saved_rules.py::test_saved_lines_keep_line_numbers_part_counts_and_broad_labels -->
- The report lists single-line and multiline literal approvals at their starting line with the program and pattern word count. <!-- test_saved_rules.py::test_literal_approvals_keep_their_starting_line_and_words -->
- An omitted decision gives the same saved-approval finding and complete inspection as an explicit allow in Markdown, JSON and SARIF. <!-- test_saved_rules.py::test_default_and_explicit_allow_give_the_same_approval_in_every_format -->
- Unsupported declarations leave a gap and the readable approval still appears. <!-- test_saved_rules.py::test_unsupported_lines_preserve_supported_records -->
- A broken declaration leaves a gap and the other readable approvals still appear. <!-- test_saved_rules.py::test_broken_input_keeps_other_approvals_without_echoing_it -->
- Rules scope describes the approvals listed and the checks left open. <!-- test_saved_rules.py::test_scope_calls_listed_entries_candidates_with_unchecked_context_and_effect -->
- A folder ending in `.rules` beside my saved approval adds no extra-file warning. <!-- test_other_rules_files.py::test_rules_named_directory_adds_no_gap_and_the_saved_approval_stays_visible -->
- Beside my saved approval, `team.rules` triggers an extra-file warning and a file named just `.rules` does not. <!-- test_other_rules_files.py::test_only_a_rules_extension_adds_a_gap -->
- A symbolic link or named pipe beside my approval leaves the report unchanged. <!-- test_other_rules_files.py::test_symlinks_and_pipes_add_no_rules_gap_and_preserve_the_approval -->
- An entry whose type can't be checked adds a warning beside my approval. <!-- test_other_rules_files.py::test_an_uninspectable_sibling_reports_an_incomplete_check_and_preserves_the_approval -->

### Which Claude Code settings files were read
Tests: [test_claude_settings.py](../tests/see_every_connection_and_setting/test_claude_settings.py), [test_claude_programs.py](../tests/see_every_connection_and_setting/test_claude_programs.py)

- I see no settings and a gap for a selected file with a JSON syntax error (the line where parsing stopped), a symbolic link (a symlink named as a possible cause) or a missing file (not found). <!-- test_claude_settings.py::test_unreadable_files_give_a_gap_and_no_entries -->
- A file with valid JSON but invalid settings still counts in the read summary. <!-- test_claude_settings.py::test_read_summary_counts_parsed_files_even_when_all_fields_are_invalid -->
- My user settings and project `.claude/settings.json` are each read once. <!-- test_claude_programs.py::test_discovery_reads_the_project_file_in_the_current_folder_once -->
- If my project's `.claude` folder can't be opened, its settings are marked not checked. <!-- test_claude_programs.py::test_unreadable_project_folder_is_a_named_gap -->

### When Claude Code project settings load
Tests: [test_claude_project_settings_note.py](../tests/see_every_connection_and_setting/test_claude_project_settings_note.py)

- When a local scan discovers hooks or permission rules in my project settings, the report gives one informational note on loading the project's settings and placing guards for local projects in user settings. <!-- test_claude_project_settings_note.py::test_discovered_project_hooks_and_rules_get_one_setup_note_in_each_format -->
- When my discovered project has no hooks or permission rules, or I select a settings file, the report omits the project settings note. <!-- test_claude_project_settings_note.py::test_notes_are_absent_for_user_settings_empty_project_guards_and_selected_snapshots -->
- When I scan project hooks from a cloud session, the report keeps the hook finding and omits the local setup note. <!-- test_claude_project_settings_note.py::test_cloud_scan_keeps_the_project_hook_finding_and_omits_the_local_setup_note -->

### The Claude Code permission mode in my settings
Tests: [test_claude_settings.py](../tests/see_every_connection_and_setting/test_claude_settings.py)

- I see each supported mode I set, with a note for `auto` that classifier decisions weren't assessed. <!-- test_claude_settings.py::test_each_permission_mode_is_listed_and_only_bypass_runs_without_asking -->
- When the shared project sets `plan` over user bypass, I see which file supplies the terminal mode and where bypass can still apply. <!-- test_claude_settings.py::test_project_plan_scopes_user_bypass_until_the_project_mode_is_removed -->
- When the shared project sets `plan`, `default`, `acceptEdits` or `dontAsk` over user bypass, I see my user bypass warning scoped to VS Code or other projects. <!-- test_claude_settings.py::test_project_startup_scopes_user_bypass_in_the_summary_findings_and_edit -->
- When the shared project sets `manual` over user bypass, I see which file supplies the terminal mode and where bypass can still apply. <!-- test_claude_settings.py::test_project_manual_names_the_terminal_source_and_limits_user_bypass -->
- With project Auto over user Plan and the sandbox enabled, the report keeps the warning about sandboxed Bash approvals. <!-- test_claude_settings.py::test_project_auto_edit_preserves_sandbox_approval_guidance -->
- When I set `plan`, Markdown setup says file edits wait until I approve the plan and shell commands can still change files, with `doesn't edit files` absent from Markdown, JSON and SARIF. <!-- test_claude_settings.py::test_plan_mode_setup_distinguishes_file_edits_from_shell_commands -->
- When the shared project requests `auto` over my user `plan`, `default` or `manual`, the gap points to the project key to remove. <!-- test_claude_settings.py::test_project_auto_gap_points_to_the_project_key_even_without_a_read_finding -->
- When my selected file omits the mode, setup explains why my starting mode is uncertain and how I can set a mode in that file. <!-- test_claude_settings.py::test_missing_mode_advice_offers_an_edit_when_no_mode_is_set -->
- When my user and project files omit the mode and no unread local file could override them, discovery tells me which sessions can start in auto mode and how to choose a mode. <!-- test_claude_settings.py::test_unread_local_settings_leave_startup_uncertain_and_withhold_mode_edit_advice -->
- An invalid mode is reported with its value withheld. <!-- test_claude_settings.py::test_absent_modes_are_not_guessed_and_invalid_modes_are_withheld -->
- Without `--config`, `plan` set only in my project file appears with its source and without advice to set it again. <!-- test_claude_settings.py::test_project_mode_resolves_the_missing_mode_only_during_discovery -->
- With the mode omitted in both files and an unread project-local file present, discovery flags the possible override, gives general startup uncertainty and withholds advice to set a mode. <!-- test_claude_settings.py::test_unread_local_settings_leave_startup_uncertain_and_withhold_mode_edit_advice -->
- With no user file and no project mode, the report says I can create one. <!-- test_claude_settings.py::test_absent_discovered_user_file_gets_optional_creation_advice -->
- I'm warned that an unread project-local settings file could override my project mode. <!-- test_claude_settings.py::test_discovery_flags_the_uninspected_project_local_file_above_the_read_mode -->

### Claude Code allow, ask and deny rules and the sandbox switch
Tests: [test_claude_settings.py](../tests/see_every_connection_and_setting/test_claude_settings.py)

- I see the Git command scope beside the Bash allow rule number in setup. <!-- test_claude_settings.py::test_numbered_bash_setup_distinguishes_git_prefixes_from_narrower_patterns -->
- In setup I see each Bash or WebFetch allow rule by number and tool, with private arguments withheld. <!-- test_claude_settings.py::test_allow_rules_for_shell_commands_and_web_fetches -->
- I see `git` named for `Bash(git push *)` and `Bash(git:*)`, while `Bash(git:* push)` names no program and treats the colon in `:*` as text. <!-- test_claude_settings.py::test_a_bash_rule_names_its_program_only_when_the_rule_can_match_that_program -->
- When my user file turns the sandbox on and the shared project turns it off, setup identifies the project's switch as taking precedence. <!-- test_claude_settings.py::test_discovery_marks_the_project_sandbox_switch_over_the_user_switch -->
- Turning the sandbox off shows `sandbox.enabled` as `false`. <!-- test_claude_settings.py::test_allow_rules_for_shell_commands_and_web_fetches -->
- Unrecognized ask and deny rules and unread settings are listed as not checked, without their values. <!-- test_claude_settings.py::test_unrecognized_ask_and_deny_rules_and_uncovered_settings_are_gaps -->
- An unrecognized MCP ask rule appears by number under Not checked, with its value withheld and exit status 2. <!-- test_claude_settings.py::test_an_unrecognized_mcp_ask_rule_is_listed_by_number_under_not_checked -->
- A permission list or sandbox field with the wrong type is named as unchecked. <!-- test_claude_settings.py::test_malformed_permission_lists_and_sandbox_fields_name_the_field -->
- When I set `sandbox.filesystem.denyRead` to a non-list value, Not checked names the setting with its value withheld. <!-- test_claude_settings.py::test_non_list_deny_read_is_named_under_not_checked_without_its_value -->
- When I give `sandbox.filesystem.allowRead` a non-list value, Not checked asks for a list of paths, withholds the value and the scan exits 2. <!-- test_claude_settings.py::test_non_list_allow_read_exits_2_and_reports_the_field_without_its_value -->
- When I put non-list values in the sandbox filesystem path fields, Not checked asks for a list of paths once per affected field and the scan exits 2. <!-- test_claude_settings.py::test_sandbox_filesystem_non_lists_get_one_gap_per_field -->
- When my `denyWrite` is malformed, a broad directory in `allowWrite` still appears with its value withheld and its finding intact. <!-- test_claude_settings.py::test_malformed_deny_write_keeps_the_broad_allow_write_result -->
- A non-text allow entry is reported by rule number, and valid rules keep their findings. <!-- test_claude_settings.py::test_allow_list_reports_non_text_positions_and_keeps_valid_rules -->
- Bare `Read`, bare `Edit` and a scoped `Write` allow appear by tool and position under Not checked. <!-- test_claude_settings.py::test_file_tool_allowances_are_named_under_not_checked -->
- Several malformed allow rules are listed in order, with one repair step per file. <!-- test_claude_settings.py::test_malformed_allow_rules_have_ordered_positions_and_one_repair_per_file -->
- An unrecognized ask rule on its own is named by number without a finding. <!-- test_claude_settings.py::test_unrecognized_ask_rules_are_named_by_number_without_a_finding -->
- When I ask before `git reset --hard` or deny `git clean`, Not checked warns in Markdown, JSON and SARIF that my rule can miss another spelling of the command. <!-- test_claude_settings.py::test_destructive_git_rules_get_a_command_spelling_caveat_in_three_formats -->
- A broad Git ask rule has no gap, and unrecognized Git rules unrelated to destructive commands have no command-spelling caveat. <!-- test_claude_settings.py::test_only_unrecognized_git_ask_rules_get_a_gap_and_unrelated_rules_get_no_spelling_caveat -->
- With only `Bash(rm *)` and `Bash(git push *)` in ask and nothing else to check, discovery and `--config` both exit 0. <!-- test_claude_settings.py::test_recognized_ask_rules_allow_a_clean_exit_in_both_scan_modes -->
- In a mix of recognized and unrecognized rules, Not checked names only the unrecognized rule by number, with its text withheld. <!-- test_claude_settings.py::test_only_unrecognized_ask_and_deny_rules_get_gaps_by_number -->

### Claude Code helper commands listed with the command withheld
Tests: [test_claude_helper_commands.py](../tests/see_every_connection_and_setting/test_claude_helper_commands.py), [test_claude_cloud_helpers.py](../tests/see_every_connection_and_setting/test_claude_cloud_helpers.py)

- I see `apiKeyHelper`, `fileSuggestion` and `statusLine` listed with commands withheld. <!-- test_claude_helper_commands.py::test_commands_are_withheld_or_ignored_by_scope -->
- I see the setting and reason for a blank or non-text `apiKeyHelper` or `processWrapper`, or an invalid `fileSuggestion` or `statusLine` command. <!-- test_claude_helper_commands.py::test_malformed_commands_name_the_setting_and_reason -->
- Each AWS, GCP or telemetry helper is listed with its command withheld. <!-- test_claude_cloud_helpers.py::test_each_helper_is_listed_with_its_command_withheld -->
- A blank or non-text AWS, GCP or telemetry helper gets steps to fix it. <!-- test_claude_cloud_helpers.py::test_invalid_helper_value_names_the_setting -->
- In user settings I see `processWrapper` and `sshHostCommands` with commands withheld. <!-- test_claude_helper_commands.py::test_commands_are_withheld_or_ignored_by_scope -->
- In project settings I see that Claude Code ignores `processWrapper` and Claude Desktop ignores `sshHostCommands`. <!-- test_claude_helper_commands.py::test_commands_are_withheld_or_ignored_by_scope -->
- An SSH connection missing a field is reported by number, naming the missing field. <!-- test_claude_helper_commands.py::test_malformed_ssh_host_commands_names_the_setting -->
- I see connection numbers for invalid SSH IDs or names and both numbers for a shared ID. <!-- test_claude_helper_commands.py::test_invalid_and_duplicate_connection_fields_are_reported_by_position -->

### Claude Code system hook policy
Tests: [test_claude_managed_settings.py](../tests/see_every_connection_and_setting/test_claude_managed_settings.py)

- When my system file sets `allowManagedHooksOnly`, I see its Boolean and source alongside my user hook in Markdown and JSON. <!-- test_claude_managed_settings.py::test_system_boolean_and_user_hook_appear_in_both_reports -->
- When the file or key is absent, I see no configured switch from that source. <!-- test_claude_managed_settings.py::test_missing_system_file_or_absent_key_supplies_no_switch -->
- When I select a settings snapshot or scan Codex alone, the system Claude Code file stays unopened. <!-- test_claude_managed_settings.py::test_selected_snapshots_and_codex_leave_the_system_file_unopened -->
- In Markdown and JSON I see local managed documents in precedence order with their hook switches and which sources Claude Code would choose under the configured behavior. <!-- test_claude_managed_settings.py::test_local_policy_reports_ranked_documents_and_selected_sources_in_both_formats -->
- When the chosen policy turns on `allowManagedHooksOnly`, I still see my user and project hooks and their findings, marked with the conditional block and its source in Markdown and JSON. <!-- test_claude_managed_settings.py::test_managed_lock_marks_user_and_project_hooks_and_their_findings -->
- When a later drop-in turns the lock off or first-wins skips the source that turns it on, my hooks have no blocked mark. In merge mode I see which source turns it on. <!-- test_claude_managed_settings.py::test_hook_lock_uses_last_drop_in_and_only_the_contributing_sources -->
- When I select a snapshot or scan only Codex, Claude Code profiles and drop-ins stay unopened. <!-- test_claude_managed_settings.py::test_selected_snapshots_and_codex_leave_all_local_policy_unopened -->

### Claude Code managed sandbox and bypass settings
Tests: [test_claude_managed_sandbox.py](../tests/see_every_connection_and_setting/test_claude_managed_sandbox.py)

- When managed policy sets the mode, the report leaves out the project Plan precedence note. <!-- test_claude_managed_sandbox.py::test_a_managed_mode_prevents_the_project_plan_conclusion -->
- With managed sandboxing on, the report names the managed source and leaves out the project switch precedence note. <!-- test_claude_managed_sandbox.py::test_managed_switch_takes_precedence_over_conflicting_user_and_project_values -->
- When the local managed recipe enables the sandbox and forbids retries, Markdown and JSON clear the unsandboxed-read finding and the proposed user-file edit, even if my user file turns the sandbox off. <!-- test_claude_managed_sandbox.py::test_managed_sandbox_recipe_supersedes_user_values_in_both_reports -->
- In Markdown and JSON I see the source of the managed sandbox and bypass switches alongside their values and the credential-file setting, with private paths withheld. <!-- test_claude_managed_sandbox.py::test_managed_sandbox_recipe_supersedes_user_values_in_both_reports -->
- When managed sources compete, first-wins skips the lower source and merge keeps its sibling sandbox settings with their original sources, including the later drop-in that sets the startup stop switch. <!-- test_claude_managed_sandbox.py::test_competing_managed_sources_preserve_siblings_and_name_the_winning_documents -->
- When a contributing drop-in cannot be read, Markdown and JSON keep the inspection gap and the scan exits 2. <!-- test_claude_managed_sandbox.py::test_unread_contributing_policy_keeps_selection_uncertain -->
- When managed policy allows unsandboxed retries, the advice names the policy to change, and setting its switch to `false` clears the finding. <!-- test_claude_managed_sandbox.py::test_managed_retry_advice_targets_the_policy_and_clears_after_the_edit -->
- When managed policy turns off the sandbox that my user file enables, the report directs me to the administrator for that policy and the sandbox-off advice clears when the policy turns it back on. <!-- test_claude_managed_sandbox.py::test_managed_sandbox_off_advice_targets_the_policy_and_clears_after_the_edit -->

### Claude Code managed permission rules
Tests: [test_claude_managed_permissions.py](../tests/see_every_connection_and_setting/test_claude_managed_permissions.py)

- When the chosen policy turns on `allowManagedPermissionRulesOnly`, I still see my user and project permission entries and allow-rule findings, marked with the conditional block and its source in Markdown and JSON. <!-- test_claude_managed_permissions.py::test_permission_lock_marks_the_catalog_and_findings_from_chosen_sources -->
- When the lock is off, skipped by first-wins, or absent, I see no block mark on those rules. <!-- test_claude_managed_permissions.py::test_permission_lock_marks_the_catalog_and_findings_from_chosen_sources -->
- A quoted permission lock gets the same mark as its Boolean value, while an unreadable value gets an inspection gap in Markdown and JSON. <!-- test_claude_managed_permissions.py::test_quoted_permission_locks_are_read_and_invalid_values_leave_a_gap -->
- I see chosen managed ask and deny rules by number and tool in Markdown and JSON. <!-- test_claude_managed_permissions.py::test_managed_ask_and_deny_list_the_chosen_sources_rules_by_number_and_tool -->
- A managed ask list written as text and a deny entry written as an object get inspection gaps by setting or rule number, without their values. <!-- test_claude_managed_permissions.py::test_unreadable_managed_lists_and_entries_leave_gaps_without_values -->

### Ranked Claude Code policy on Windows
Tests: [test_claude_windows_managed_settings.py](../tests/see_every_connection_and_setting/test_claude_windows_managed_settings.py)

- When I scan Windows managed policy, I see the source inventory and local policy choice in Markdown and JSON. <!-- test_claude_windows_managed_settings.py::test_windows_policy_shows_documents_and_selected_sources -->

### Claude Code startup connections
Tests: [test_claude_startup_config.py](../tests/see_every_connection_and_setting/test_claude_startup_config.py)

- I see the startup settings recorded in my global config, with warnings for the ones set to true. <!-- test_claude_startup_config.py::test_global_startup_values_are_listed_and_only_true_warns -->
- I turn on Chrome and IDE in user and project settings, and those files give me no startup warnings. <!-- test_claude_startup_config.py::test_chrome_and_ide_are_global_only -->
- I see the older Remote Control warning only when scanned settings leave the fallback applicable, alongside the other connections. <!-- test_claude_startup_config.py::test_remote_control_fallback_respects_scanned_settings_and_keeps_other_findings -->
- I see a conditional warning for my user auto-connect request unless a scanned setting turns Remote Control off. <!-- test_claude_startup_config.py::test_user_auto_connect_warning_is_conditional_and_honors_opt_outs -->
- I see a single warning for the applicable managed auto-connect request unless the project opts out. <!-- test_claude_startup_config.py::test_one_managed_warning_respects_project_and_policy_choices -->
- I see that terminal sessions ignore a project request to turn on auto-connect. <!-- test_claude_startup_config.py::test_project_true_is_marked_ignored_only_in_known_project_scope -->
- I see the disable switch in each file and lose the older startup warning when either file requests disabling Remote Control. <!-- test_claude_startup_config.py::test_disable_remote_control_is_listed_per_file_and_true_supersedes_the_fallback -->
- I select two snapshots and see their separate Remote Control choices. <!-- test_claude_startup_config.py::test_selected_files_show_independent_remote_control_values -->
- I see the managed file that supplied a Remote Control choice in place of the older fallback. <!-- test_claude_startup_config.py::test_managed_remote_control_values_keep_the_policy_source -->
- I select a settings file and the scan leaves global startup settings out of that snapshot. <!-- test_claude_startup_config.py::test_selected_settings_do_not_load_global_startup_values -->

### Claude Code auto memory settings
Tests: [test_claude_auto_memory.py](../tests/see_every_connection_and_setting/test_claude_auto_memory.py)

- With no auto memory setting, I see no auto memory paragraph in Markdown, plain text, HTML or JSON. <!-- test_claude_auto_memory.py::test_local_setup_omits_memory_paragraph_without_a_memory_setting -->
- When a memory setting is configured, I see the auto memory paragraph in Markdown, plain text, HTML and JSON. <!-- test_claude_auto_memory.py::test_setup_explains_unprompted_memory_edits_even_when_configured_off -->
- When only the scanner's environment sets the memory switch, I see the memory paragraph only in discovery, in Markdown, plain text, HTML and JSON. <!-- test_claude_auto_memory.py::test_scanner_environment_shows_memory_only_in_discovery -->
- When a memory setting is present with an unrecognized value, I still see the memory default in JSON. <!-- test_claude_auto_memory.py::test_each_unrecognized_memory_setting_still_shows_the_default -->
- With memory switches set in user settings, project settings and the environment, I see their configured values and sources. <!-- test_claude_auto_memory.py::test_setup_keeps_the_configured_boolean_and_environment_values_with_their_sources -->
- I set the directory in my user settings and see its place in setup without a finding. <!-- test_claude_auto_memory.py::test_user_settings_name_a_directory_without_a_finding -->
- When my project and user settings set different directories, I see the project directory named as the highest-priority directory read. <!-- test_claude_auto_memory.py::test_setup_names_the_highest_directory_from_the_files_read -->
- When I enter my project through a symlink and configure a memory directory through that path, I see it listed in this project. <!-- test_claude_auto_memory.py::test_setup_places_a_memory_directory_reached_through_a_symlink_in_this_project -->
- When I configure unrecognized memory values, I see inspection gaps without the values. <!-- test_claude_auto_memory.py::test_unrecognized_values_leave_a_gap_without_showing_private_values -->
- When I select a settings file, I see its environment switch independently of the scanner's environment. <!-- test_claude_auto_memory.py::test_selected_settings_keep_the_files_switch_and_ignore_the_scanners_environment -->
- The full scope guide explains how to select the local file. The JSON scope includes that hint when discovery finds the file, and omits it when I select the file. <!-- test_claude_auto_memory.py::test_local_file_hint_appears_when_discovery_leaves_that_file_unchecked -->

## [each_risk_shows_its_cause] Each warning identifies the setting and evidence behind it.
Issue: https://github.com/chalkbadger/stay-safe/issues/13
Tests: [tests/each_risk_shows_its_cause/](../tests/each_risk_shows_its_cause/)

### Commands in Claude Code skills
Tests: [test_skill_commands.py](../tests/each_risk_shows_its_cause/test_skill_commands.py)

- When Auto drops my wildcard interpreter approval, the skill warning names a matching narrower approval instead. <!-- test_skill_commands.py::test_auto_skill_skips_dropped_match_and_keeps_narrow_match -->
- With a project interpreter approval, the skill warning follows Auto in user or managed settings and ignores Auto in project settings. <!-- test_skill_commands.py::test_skill_uses_user_and_managed_auto_but_not_project_auto -->
- When a quoted command matches a Bash approval, I see its skill line and rule with a count of further matching lines. <!-- test_skill_commands.py::test_quoted_command_names_the_skill_line_and_approval_once -->
- When the command has no matching approval, my report gains no text. <!-- test_skill_commands.py::test_quoted_command_names_the_skill_line_and_approval_once -->
- With 30 matching lines, my Claude Code and combined reports grow by at most 300 characters. <!-- test_skill_commands.py::test_quoted_command_names_the_skill_line_and_approval_once -->
- My grouped approval warning stays within 300 extra characters in Claude Code and combined reports. <!-- test_skill_commands.py::test_skill_on_a_grouped_approval_stays_within_the_report_budget -->
- With other approval advice, my skill warning adds at most 300 characters. <!-- test_skill_commands.py::test_skill_warning_keeps_the_budget_with_other_approval_advice -->
- Two commands on line 1 of each of two skills give me one further matching line. <!-- test_skill_commands.py::test_two_commands_on_one_line_count_once_per_skill -->
- I see no warning for a marker attached to the preceding word or punctuation. <!-- test_skill_commands.py::test_attached_marker_stays_literal -->
- I see no skill warning when the highest-priority setting checked disables shell execution. <!-- test_skill_commands.py::test_skill_shell_switch_follows_settings_precedence -->
- I can find the example that matches a project Bash rule in a skill under my configured Claude Code home. <!-- test_skill_commands.py::test_examples_and_bash_patterns_in_a_personal_skill -->
- A matching ask or deny rule in my project keeps a user approval from triggering a skill warning. <!-- test_skill_commands.py::test_competing_rules_and_selected_settings -->
- When managed policy limits permission rules to managed settings, my user approval gives no skill warning. <!-- test_skill_commands.py::test_managed_rules_and_unchecked_local_settings -->
- For a simple output redirect, the command before the redirect determines whether a Bash rule matches. <!-- test_skill_commands.py::test_redirect_compares_the_command_for_allow_ask_and_deny -->
- I see a matching command under `shell: sh` or `shell: bash` but not an explicit PowerShell selection. <!-- test_skill_commands.py::test_skill_shell_checks_bash_fallback_except_explicit_powershell -->
- My skill warning keeps the approval explanation and edit guidance. <!-- test_skill_commands.py::test_skill_keeps_the_approval_explanation_and_edit -->

### Repeated incident stories
Tests: [test_incident_stories.py](../tests/each_risk_shows_its_cause/test_incident_stories.py)

- My second server and hook link to the first server's story and keep their own incident citations. <!-- test_incident_stories.py::test_servers_and_hook_share_the_first_story_and_keep_their_own_incidents -->
- When I select three Codex files with notify commands, the later findings link to the first story. <!-- test_incident_stories.py::test_selected_codex_files_link_to_the_first_matching_story -->
- In a combined report, my Claude hook points to the matching Codex story by agent and finding number. <!-- test_incident_stories.py::test_claude_hook_points_to_the_codex_story_in_a_combined_report -->

### Chalkbadger warnings beside findings
Tests: [test_finding_warnings.py](../tests/each_risk_shows_its_cause/test_finding_warnings.py)

- With selected chalkbadger data, I see a linked warning and a new incident beside my Claude Code startup-hook finding, with its existing citations intact in Markdown, JSON and SARIF. <!-- test_finding_warnings.py::test_claude_hook_keeps_its_existing_citations_and_links_the_matching_warning -->
- With selected chalkbadger data, I see a linked warning and a new incident beside my Codex saved-approval finding, with its existing citations intact in Markdown, JSON and SARIF. <!-- test_finding_warnings.py::test_codex_saved_approval_keeps_its_existing_citations_and_links_the_matching_warning -->
- When the bundled data names my saved-approval finding in a settings-only scan, Markdown links the warning beside the finding and names the bundled source. <!-- test_finding_warnings.py::test_bundled_data_links_the_warning_in_a_settings_only_scan -->
- In a settings-only Codex scan, Markdown links each saved-approval warning in the shipped file once beside the finding. <!-- test_finding_warnings.py::test_settings_only_scan_links_the_saved_approval_warnings_in_the_shipped_file -->
- When the selected warning names a longer rule ID than the one on my finding, my report matches the report from data without the warning field. <!-- test_finding_warnings.py::test_unmatched_rule_leaves_reports_unchanged_from_version_one_without_the_field -->
- When the selected warning ID contains an external link, I see an invalid-data gap and still get my saved-approval finding. <!-- test_finding_warnings.py::test_selected_data_rejects_warning_links_outside_the_fixed_site -->

### Codex warnings and the settings behind them
Tests: [test_report.py](../tests/each_risk_shows_its_cause/test_report.py), [test_json_fields.py](../tests/each_risk_shows_its_cause/test_json_fields.py), [test_single_attribution.py](../tests/each_risk_shows_its_cause/test_single_attribution.py)

- In both Markdown and JSON, each sample-config warning names its setting and incidents. <!-- test_report.py::test_cli_risks_have_expected_entries_incidents_and_status_in_both_formats -->
- A finding stays in my report even when the incident list lacks one it cites. <!-- test_report.py::test_cli_reports_missing_incident_citation_and_preserves_safe_data -->
- With `--format json`, each optional note sits only on the finding it explains. <!-- test_json_fields.py::test_each_optional_codex_field_appears_in_json_on_the_finding_it_is_for -->
- `apps._default` gets one warning each for `approve` and `destructive_enabled = true`. <!-- test_single_attribution.py::test_app_template_approval_applies_to_unnamed_apps_and_inherited_risks_to_enabled_named_apps -->
- In JSON and SARIF, the `commands_without_prompts` explanation doesn't say the sandbox still applies. <!-- test_report.py::test_the_commands_without_prompts_explanation_makes_no_claim_about_the_sandbox -->

### Claude Code permission warnings and the rules that compete with them
Tests: [test_claude_risks.py](../tests/each_risk_shows_its_cause/test_claude_risks.py)

- I can tell which numbered Bash warning covers Git generally, pushes or a narrower pattern. <!-- test_claude_risks.py::test_git_allow_warnings_distinguish_prefixes_and_clear_on_rescan -->
- `bypassPermissions` and each Bash or WebFetch allow rule get warnings naming their setting and incidents. <!-- test_claude_risks.py::test_each_claude_code_warning_names_its_rule_setting_and_incidents -->
- The `bypassPermissions` warning says which versions and files can't enable it, in JSON and Markdown. <!-- test_claude_risks.py::test_bypass_finding_explains_file_scope_and_version_in_json_and_markdown -->
- Each linked allowance warning mentions ask rules in the same file, with the unchecked-match sentence in the details when a rule is unrecognized. <!-- test_claude_risks.py::test_competing_permission_rules_are_visible_on_each_affected_finding -->
- A recognized ask rule keeps its note on the allowance's warning without the unchecked-match sentence, with exit status 0. <!-- test_claude_risks.py::test_a_recognized_ask_rule_keeps_its_note_without_an_unchecked_match -->
- An MCP ask rule checked by an MCP allowance keeps the Bash allowance's note without the unchecked-match sentence or inspection gaps, with exit status 0. <!-- test_claude_risks.py::test_a_checked_mcp_ask_rule_keeps_the_bash_note_without_an_unchecked_match -->
- Managed process rules leave my unrelated npm allowance warning free of competing-rule notes. <!-- test_claude_risks.py::test_unrelated_managed_process_rules_do_not_qualify_an_npm_allowance -->
- Without `--config`, an allowance's warning names the other file holding a competing rule. <!-- test_claude_risks.py::test_discovered_allowance_names_competing_rules_in_the_other_file -->
- A recognized project deny rule keeps its note on the user allowance's warning without the unchecked-match sentence. <!-- test_claude_risks.py::test_discovered_allowance_names_a_recognized_project_deny_without_an_unchecked_match -->
- An unsupported project deny rule keeps the unchecked-match sentence on the user allowance's warning and appears under Not checked. <!-- test_claude_risks.py::test_discovered_allowance_marks_an_unsupported_project_deny_as_unchecked -->
- A valid ask or deny rule among malformed ones is still noted in the warning. <!-- test_claude_risks.py::test_malformed_ask_and_deny_entries_keep_valid_competitors_visible -->

### Claude Code credential helper warnings
Tests: [test_claude_helper_commands_risk.py](../tests/each_risk_shows_its_cause/test_claude_helper_commands_risk.py), [test_claude_cloud_helpers_risk.py](../tests/each_risk_shows_its_cause/test_claude_cloud_helpers_risk.py)

- `apiKeyHelper` in my project file gets a warning explaining why I might remove it. <!-- test_claude_helper_commands_risk.py::test_helper_finding_names_its_file_and_withholds_the_command -->
- When my user and project files both set `apiKeyHelper`, a run without `--config` gives a finding only for the project one. <!-- test_claude_helper_commands_risk.py::test_discovery_reports_the_project_helper_and_falls_back_to_the_user_helper -->
- A blank or wrong-type `apiKeyHelper` gets advice to fix or remove it. <!-- test_claude_helper_commands_risk.py::test_malformed_helper_explains_how_to_fix_it -->
- A project AWS, GCP or telemetry helper's warning says when Claude Code can run it. <!-- test_claude_cloud_helpers_risk.py::test_each_project_helper_names_its_file_and_withholds_the_command -->
- With the same helper in both discovered files, the user one is marked overridden. <!-- test_claude_cloud_helpers_risk.py::test_project_helper_overrides_user_helper_only_during_discovery -->

### Claude Code model gateway warnings
Tests: [test_claude_model_gateway.py](../tests/each_risk_shows_its_cause/test_claude_model_gateway.py)

- When I set a documented gateway override in `env`, the warning names the setting and cites a case of gateways injecting code into replies. <!-- test_claude_model_gateway.py::test_each_gateway_override_names_the_setting_and_explains_its_risk -->
- The warning explains that a gateway can rewrite commands Claude Code runs and names safeguards. <!-- test_claude_model_gateway.py::test_each_gateway_override_names_the_setting_and_explains_its_risk -->
- With only a gateway override and a recognized token in `env`, the report leaves `env` out of Not checked. <!-- test_claude_model_gateway.py::test_each_gateway_override_names_the_setting_and_explains_its_risk -->
- With a gateway override beside the Foundry and Bedrock Mantle endpoints, the report warns for the gateway and lists the gap for other names in `env`. <!-- test_claude_model_gateway.py::test_other_endpoint_names_stay_in_not_checked_next_to_a_gateway -->

### Codex model gateway warnings
Tests: [test_codex_model_gateway.py](../tests/each_risk_shows_its_cause/test_codex_model_gateway.py)

- When I select a provider with a `base_url`, the finding names its setting, explains that a gateway can rewrite the commands Codex runs, and cites a related incident. <!-- test_codex_model_gateway.py::test_only_the_selected_gateway_gets_a_warning_naming_its_setting_and_incident -->
- I get no gateway finding for an address my top-level `model_provider` does not select in the same file. <!-- test_codex_model_gateway.py::test_provider_definitions_warn_only_for_an_explicit_local_selection_with_a_base_url -->
- A `base_url` that Codex ignores for a selected built-in provider gives no gateway finding. <!-- test_codex_model_gateway.py::test_built_in_providers_that_ignore_base_url_get_no_gateway_warning -->
- A string `model_provider` counts as interpreted even when the selected provider has no custom address. <!-- test_codex_model_gateway.py::test_string_selector_leaves_not_checked_even_without_a_custom_address -->
- When `model_provider` or the selected provider's `base_url` is not a string, the report names the setting under Not checked and exits 2. <!-- test_codex_model_gateway.py::test_non_string_selector_or_selected_base_url_is_not_checked_and_exits_two -->

### Claude Code `fileSuggestion` and `statusLine` warnings
Tests: [test_claude_helper_commands_risk.py](../tests/each_risk_shows_its_cause/test_claude_helper_commands_risk.py)

- `fileSuggestion` or `statusLine` in my project gets a warning saying which file to edit to remove it. <!-- test_claude_helper_commands_risk.py::test_helper_finding_names_its_file_and_withholds_the_command -->
- With `fileSuggestion` or `statusLine` in both discovered files, only the project file gets a finding. <!-- test_claude_helper_commands_risk.py::test_precedence_fallback_trust_and_independent_files -->
- With `disableAllHooks` true in my project, I'm told higher-priority settings could still let `fileSuggestion` or `statusLine` run. <!-- test_claude_helper_commands_risk.py::test_project_hook_switch_and_higher_priority_settings -->

### Claude Code `processWrapper` and `sshHostCommands` warnings
Tests: [test_claude_helper_commands_risk.py](../tests/each_risk_shows_its_cause/test_claude_helper_commands_risk.py)

- With `processWrapper` or `sshHostCommands` in both files, the user command's warning says when it can run. <!-- test_claude_helper_commands_risk.py::test_helper_finding_names_its_file_and_withholds_the_command -->
- When I select a project file with `--config`, the `processWrapper` warning says Claude Code uses it only in user or managed settings. <!-- test_claude_helper_commands_risk.py::test_selected_file_names_scope_and_project_values_cannot_enable_a_wrapper -->
- Reusing an `sshConfigs` ID for an SSH command names the connection needing a new ID. <!-- test_claude_helper_commands_risk.py::test_ssh_command_id_already_used_in_ssh_configs_names_the_connection -->
- With a second SSH connection needing repair, the warning says to fix it first. <!-- test_claude_helper_commands_risk.py::test_selected_file_reports_a_configured_command_beside_an_invalid_connection -->
- With hooks off in my user settings, the SSH finding becomes a note naming `disableAllHooks`. <!-- test_claude_helper_commands_risk.py::test_user_hook_switch_changes_the_ssh_command_finding -->

### Claude Code startup connection warnings
Tests: [test_claude_startup_config.py](../tests/each_risk_shows_its_cause/test_claude_startup_config.py)

- I turn on the three startup settings and each warning names my global config, the key and the connection it can start. <!-- test_claude_startup_config.py::test_startup_findings_name_the_global_config_and_reach -->

### Claude Code system policy file warning
Tests: [test_claude_managed_settings_mode.py](../tests/each_risk_shows_its_cause/test_claude_managed_settings_mode.py), [test_claude_managed_policy_access.py](../tests/each_risk_shows_its_cause/test_claude_managed_policy_access.py)

- When my readable system policy file grants write access to others in its mode, I see a warning naming the file and the mode risk in Markdown and JSON. <!-- test_claude_managed_settings_mode.py::test_other_write_warns_on_readable_policy_without_hiding_the_switch -->
- When my other-writable system policy file contains a JSON array, I see the inspection gap without a mode finding. <!-- test_claude_managed_settings_mode.py::test_an_unusable_policy_object_gets_a_gap_without_a_mode_finding -->
- When my other-writable system policy file contains an invalid hook switch, I still see the mode finding alongside the switch's inspection gap. <!-- test_claude_managed_settings_mode.py::test_an_invalid_switch_keeps_its_gap_and_the_mode_finding -->
- When ownership or mode permits ordinary users to change my system policy, I see the file or folder and the cause in Markdown and JSON. <!-- test_claude_managed_policy_access.py::test_policy_file_and_folder_warnings_name_the_path_and_untrusted_owner_or_mode -->
- When my empty system folder and its parent are both sticky and other-writable and my system folder belongs to root, I see the warning naming my system folder alone. <!-- test_claude_managed_policy_access.py::test_sticky_ancestors_protect_root_owned_children_but_empty_system_folders_can_accept_policy -->
- When my system folder and policy file allow group writes to GID 0 or the macOS `admin` group, the access check clears them in Markdown and JSON. <!-- test_claude_managed_policy_access.py::test_group_write_by_root_group_or_macos_admin_group_is_allowed -->

### Codex system policy access warning
Tests: [test_codex_system_policy_access.py](../tests/each_risk_shows_its_cause/test_codex_system_policy_access.py)

- When ownership or mode lets ordinary users change my Codex system requirements file or add policy in its folder, the local scan names the affected paths and causes in Markdown and JSON and tells me what to ask my administrator to fix. <!-- test_codex_system_policy_access.py::test_requirements_file_and_folder_warnings_name_the_path_and_cause -->
- When ordinary users could change my valid legacy Codex policy, I see its path, cause and administrator fix in Markdown and JSON. <!-- test_codex_system_policy_access.py::test_legacy_policy_warning_names_unsafe_owner_or_mode_and_administrator_fix -->
- When the requirements file and folder already have access warnings, I see the legacy warning counted once in the combined report and the Codex opening. <!-- test_codex_system_policy_access.py::test_both_agent_scan_counts_legacy_access_once_beside_requirements_and_folder -->

### Claude Code managed policy warnings on Windows
Tests: [test_claude_windows_managed_settings.py](../tests/each_risk_shows_its_cause/test_claude_windows_managed_settings.py)

- When the user registry supplies local policy, the warning names it and explains who could have written it. <!-- test_claude_windows_managed_settings.py::test_hkcu_warns_only_when_it_supplies_local_policy -->
- When the old ProgramData policy file remains, the warning names it and tells me which versions read it. <!-- test_claude_windows_managed_settings.py::test_legacy_file_warns_by_presence_and_stays_unread -->

## [same_finding_words_in_each_format] I read the same finding words in Markdown, JSON and SARIF.
Issue: https://github.com/chalkbadger/stay-safe/issues/1345
Tests: [tests/same_finding_words_in_each_format/](../tests/same_finding_words_in_each_format/)

### Keychain prompts
Tests: [test_keychain.py](../tests/same_finding_words_in_each_format/test_keychain.py)

- In the terminal, Markdown, JSON and SARIF, I see the distinction between Claude's prompt and macOS access beside the approval, including in the leading web finding. <!-- test_keychain.py::test_keychain_conditions_incident_and_fix_stay_with_the_approval -->

### Launch totals
Tests: [test_launch_counts.py](../tests/same_finding_words_in_each_format/test_launch_counts.py)

- When my project starts several tools with checks off, I see the same finding totals including repeat locations in both report openings and the exports. <!-- test_launch_counts.py::test_both_openings_count_each_launch_location_across_formats -->

### MCP warning totals
Tests: [test_mcp_counts.py](../tests/same_finding_words_in_each_format/test_mcp_counts.py)

- When I scan both agents, I see the same totals including warnings inside MCP server details in the summary, agent openings and exports. <!-- test_mcp_counts.py::test_both_openings_count_nested_server_warnings_across_formats -->

### Finding titles and openings
Tests: [test_formats.py](../tests/same_finding_words_in_each_format/test_formats.py)

- When my Claude Code auto-mode settings allow unsandboxed cleanup commands, I read the same finding title and opening in Markdown, JSON and SARIF. <!-- test_formats.py::test_auto_mode_cleanup_has_the_same_title_and_opening_in_each_format -->
- When Codex inherits my environment by default, I read the same finding title and opening in Markdown, JSON and SARIF. <!-- test_formats.py::test_codex_inherited_environment_has_the_same_title_and_opening_in_each_format -->
- When two Claude Code hooks can decide a tool call, I read the same finding title and opening in Markdown, JSON and SARIF. <!-- test_formats.py::test_two_pretool_hooks_keep_their_title_opening_and_positions_in_exports -->
- With `npm test`, `make verify` and `npm install` approved, I read "A matched command can run other programs without a new Claude Code prompt, even agents without permission prompts" once in Markdown and in each saved approval in JSON and SARIF. <!-- test_formats.py::test_each_runner_export_keeps_the_consequence_shared_in_markdown -->
- In a Claude Code finding that groups saved approvals, I see each warning and incident linked from the exported approvals once before the edits. <!-- test_formats.py::test_each_group_shows_each_exported_warning_and_incident_once_before_approval_rows -->
- When two web approvals carry different warnings, I see both links before the edits in their shared Markdown finding. <!-- test_formats.py::test_one_group_keeps_distinct_warnings_from_different_approvals -->
- When I scan the report fixtures, I see the Markdown titles and openings in JSON and SARIF, with grouped launches listed by location and loading links shown as warnings. <!-- test_formats.py::test_all_fixture_opening_sentences_appear_in_json_and_sarif -->
- When I scan the fixtures, I see each exported finding sentence in the Markdown details apart from conditions stated once, shared permission edits and launch descriptions split across titles, locations and repairs. <!-- test_formats.py::test_all_exported_fixture_finding_sentences_appear_in_markdown -->
- I can follow the push, delete and plugin findings to the complete shared `permissions.ask` edit and back to their numbered details. <!-- test_formats.py::test_all_exported_fixture_finding_sentences_appear_in_markdown -->
- Without installed packages or saved approvals in the mixed fixture, I see each script's exported launch location and consequence in its Markdown title and its options in the repair. <!-- test_formats.py::test_all_exported_fixture_finding_sentences_appear_in_markdown -->
- With a startup hook and a pre-tool hook together, I see the startup output warning once in the hook finding in Markdown, JSON and SARIF. <!-- test_formats.py::test_mixed_hooks_report_the_startup_output_warning_once -->
- With one Claude Code pre-tool command hook, I read the same hook finding words and see where to edit it in Markdown, JSON and SARIF. <!-- test_formats.py::test_single_pretool_hook_finding_uses_the_same_words_in_exports -->
- With two deciding pre-tool command hooks and one or two startup hooks, I read the same decision and startup output warnings and see where to edit the hooks in Markdown, JSON and SARIF. <!-- test_formats.py::test_two_pretool_hooks_and_startup_hook_finding_use_the_same_words_in_exports -->
- When I compare auto and bypass settings, the Bash file access finding has the same title in Markdown, JSON and SARIF. <!-- test_formats.py::test_auto_and_bypass_snapshot_labels_stay_outside_exported_titles -->

## [findings_say_what_to_do] Each finding explains what is wrong and what I can do.
Issue: https://github.com/chalkbadger/stay-safe/issues/12
Tests: [tests/findings_say_what_to_do/](../tests/findings_say_what_to_do/)

### Blocking an affected Claude Code MCP server
Tests: [test_block_template.py](../tests/findings_say_what_to_do/test_block_template.py)

- Beside the open Zotero warning I see a `deniedMcpServers` template that tells me to copy `command` and `args` without printing my private argument. <!-- test_block_template.py::test_open_warning_gives_a_private_fill_in_template -->

### Managed settings
Tests: [test_managed_checks.py](../tests/findings_say_what_to_do/test_managed_checks.py)

- After stay-safe reads managed policy, the closing scope note says `unchecked managed settings and other files can override your config.` <!-- test_managed_checks.py::test_peer_and_network_checks_name_the_unchecked_fields_after_reading_policy -->
- When a managed file or drop-in sets Bash auto-approval, I see `Check sandbox.autoAllowBashIfSandboxed in` followed by its path and `(value unchecked)`. <!-- test_managed_checks.py::test_auto_mode_names_the_unchecked_bash_override_in_the_read_file_or_drop_in -->
- After stay-safe reads managed policy, the peer and network checks name the fields it leaves unchecked. <!-- test_managed_checks.py::test_peer_and_network_checks_name_the_unchecked_fields_after_reading_policy -->
- When a read drop-in omits Bash auto-approval, I see `Check .claude/settings.local.json, --settings and unchecked managed settings for overrides.` <!-- test_managed_checks.py::test_auto_mode_limits_override_check_to_unchecked_sources_after_reading_a_drop_in -->

### Claude Code allow rule advice when workspace trust applies
Tests: [test_workspace_trust.py](../tests/findings_say_what_to_do/test_workspace_trust.py)

- I record project trust beside a user Bash deny and see both the trust prerequisite and the block on the project allowance in Markdown and JSON. <!-- test_workspace_trust.py::test_trust_note_keeps_a_user_deny_and_the_allow_rule_edit_advice -->
- I still see how to edit the blocked project allow rule in Markdown. <!-- test_workspace_trust.py::test_trust_note_keeps_a_user_deny_and_the_allow_rule_edit_advice -->

### Advice on Codex sandbox and approval findings
Tests: [test_what_to_do.py](../tests/findings_say_what_to_do/test_what_to_do.py)

- Codex sandbox, approval, MCP server, app, hook, `notify`, environment, network and saved-approval findings tell me what to do and which setting to change. <!-- test_what_to_do.py::test_each_finding_gives_lower_friction_then_stricter_option_then_how_to_change_it -->
- When I add a separate Codex snapshot, my command and sandbox edits still follow the file with the finding. <!-- test_what_to_do.py::test_command_and_sandbox_edits_use_their_own_snapshot -->
- A report with findings adds one note saying it doesn't test which calls Codex allows. <!-- test_what_to_do.py::test_shared_note_keeps_approval_outcomes_unassessed_for_each_policy -->

### Shared profile advice when leaving full access
Tests: [test_codex_cached_profile_advice.py](../tests/findings_say_what_to_do/test_codex_cached_profile_advice.py), [test_codex_shared_profile_advice.py](../tests/findings_say_what_to_do/test_codex_shared_profile_advice.py)

- I follow the shared permission profile recipe for my file with either offered base and rescan with cached search and no live-search item. <!-- test_codex_cached_profile_advice.py::test_each_cached_search_step_reuses_its_files_profile_and_the_edit_clears_the_gap -->
- I can make the same edit from the live-search item when my file has no shared recipe. <!-- test_codex_cached_profile_advice.py::test_cached_search_step_keeps_a_complete_recipe_without_one_for_its_file -->
- With search unset or set to `live` or `disabled`, I follow the recommendations for each file to its single profile recipe. <!-- test_codex_shared_profile_advice.py::test_each_files_recommendations_share_one_applicable_profile -->
- When I apply the linked profile and approval advice, the recommendations' full-access warnings clear. <!-- test_codex_shared_profile_advice.py::test_each_files_recommendations_share_one_applicable_profile -->

### Model gateway advice
Tests: [test_model_gateway_advice.py](../tests/findings_say_what_to_do/test_model_gateway_advice.py)

- With the Claude Code sandbox off, the finding says what it limits when on and advises turning it on. <!-- test_model_gateway_advice.py::test_claude_gateway_advice_accounts_for_the_bash_sandbox_being_off -->
- The Codex finding advises restricting writes and allowing approval requests whether those settings are present or absent. <!-- test_model_gateway_advice.py::test_codex_gateway_advice_says_how_to_limit_writes_and_ask_for_approval -->

### Codex administrator advice
Tests: [test_codex_requirement_advice.py](../tests/findings_say_what_to_do/test_codex_requirement_advice.py)

- When my `never` and `danger-full-access` findings appear, Markdown and JSON name the list an administrator can set for each and cite the sandbox incident. <!-- test_codex_requirement_advice.py::test_remaining_findings_name_the_admin_keys_and_cite_the_incident -->

### Advice on saved Codex approvals
Tests: [test_keep_or_change.py](../tests/findings_say_what_to_do/test_keep_or_change.py), [test_plain_findings.py](../tests/findings_say_what_to_do/test_plain_findings.py)

- Removing one of two overlapping saved approvals leaves the other's finding in place. <!-- test_keep_or_change.py::test_removing_one_of_two_overlapping_saved_approvals_leaves_the_other_finding -->
- With an uncheckable rules line, each approval's finding says to look for a rules error. <!-- test_plain_findings.py::test_unchecked_rules_put_the_startup_check_beside_each_saved_approval -->
- The rules-error check appears only when one file has an approval and an uncheckable line. <!-- test_plain_findings.py::test_startup_check_needs_both_an_approval_and_unchecked_lines_in_its_file -->

### Advice on Codex App approval settings
Tests: [test_connected_tool_approval.py](../tests/findings_say_what_to_do/test_connected_tool_approval.py), [test_what_to_do.py](../tests/findings_say_what_to_do/test_what_to_do.py)

- A named app that inherits its approval mode gets advice naming `[apps._default]`. <!-- test_connected_tool_approval.py::test_inherited_app_approval_names_the_template_until_the_app_sets_its_own_mode -->
- Both `[apps._default]` findings say they cover apps my file doesn't name. <!-- test_what_to_do.py::test_app_template_findings_cover_apps_the_file_does_not_name -->

### Advice on Claude Code allow rules
Tests: [test_claude_advice.py](../tests/findings_say_what_to_do/test_claude_advice.py), [test_keep_or_change.py](../tests/findings_say_what_to_do/test_keep_or_change.py)

- When I scan on Windows, macOS or Linux, I see the same Markdown credential-read advice saying the sandbox applies on Windows only in WSL2. <!-- test_claude_advice.py::test_credential_read_advice_limits_windows_to_wsl2_on_every_scanning_os -->
- Findings for bypass mode, an off sandbox, and `Bash` and `WebFetch` allow rules tell me what to change, where, and how to check it. <!-- test_claude_advice.py::test_bypass_off_sandbox_and_bash_webfetch_allow_rules_show_changes_locations_and_checks -->
- Findings for `Bash`, `Bash(git status)`, `WebFetch(domain:*)` and a single-domain `WebFetch` allow rule each mention my other rules. <!-- test_keep_or_change.py::test_claude_allow_edits_withdraw_only_the_chosen_bash_or_fetch_allowance -->
- For a Bash rule like `Bash(git:* push)`, the finding says Claude Code reads `:*` as text. <!-- test_claude_advice.py::test_a_bash_rule_with_a_colon_wildcard_before_the_end_says_claude_code_reads_it_as_text -->
- A `WebFetch` or `WebFetch(domain:*)` rule gets advice to remove it. <!-- test_claude_advice.py::test_all_domain_rule_gets_broad_advice_and_distinct_evidence -->

### Bypass advice when Bash sandboxing is enabled
Tests: [test_claude_bypass_sandbox_default.py](../tests/findings_say_what_to_do/test_claude_bypass_sandbox_default.py)

- With a known native launcher and no explicit Bash auto-approval setting, I see the applicable default once and see where to check for Bash auto-approval overrides before switching to default. <!-- test_claude_bypass_sandbox_default.py::test_bypass_report_states_the_known_sandbox_default_once_and_keeps_override_checks -->
- With a known native launcher and a rule denying all Bash, the finding says that rule keeps Bash blocked after switching modes if the checked settings apply. <!-- test_claude_bypass_sandbox_default.py::test_bypass_keeps_the_whole_bash_deny_advice_with_a_known_launcher -->
- When the report cannot establish the default, I still see the release boundary in the bypass finding. <!-- test_claude_bypass_sandbox_default.py::test_bypass_keeps_the_two_release_explanation_when_the_default_is_unresolved -->
- When Bash auto-approval is explicitly set, the bypass finding follows that setting. <!-- test_claude_bypass_sandbox_default.py::test_bypass_keeps_advice_for_explicit_sandbox_approval_with_a_known_launcher -->

### Advice on npm rules in Claude Code user settings
Tests: [test_npm_allowance.py](../tests/findings_say_what_to_do/test_npm_allowance.py)

- An npm Bash allow rule found in my user settings explains in Markdown and JSON that when the rule allows a command that runs a project script, the project chooses the code Claude Code can run without asking. The report withholds the rule's arguments, and Markdown tells me how to remove it. <!-- test_npm_allowance.py::test_discovered_npm_user_allowance_explains_project_scripts_without_showing_arguments -->
- Only a discovered user Bash allow rule for npm that the report does not mark as blocked gets the project script explanation. <!-- test_npm_allowance.py::test_npm_script_risk_is_absent_outside_discovered_unblocked_user_npm_rules -->

### Advice on shell rules that allow script runners
Tests: [test_script_allowance.py](../tests/findings_say_what_to_do/test_script_allowance.py)

- When I allow `npm test`, `npm run`, `make`, `python`, `python3`, `node`, `sh` or `bash` with a Bash rule, I see that Claude Code need not ask again when the matched command starts an agent without permission prompts. <!-- test_script_allowance.py::test_literal_runner_rules_explain_what_the_allowed_command_can_start -->
- When interpreter approvals share a finding, I see the warning about starting another agent once alongside the rule locations. <!-- test_script_allowance.py::test_grouped_interpreters_keep_the_script_warning_and_each_location -->
- Even with `git status` approved first, I see "A matched command can run other programs without a new Claude Code prompt, even agents without permission prompts" once per scan while an unblocked `npm test`, `make verify` or `npm install` approval remains. <!-- test_script_allowance.py::test_project_runner_consequence_follows_remaining_unblocked_approvals -->
- When I remove the npm install allow rule as advised, its warning about starting an agent without a separate prompt clears on rescan. <!-- test_script_allowance.py::test_npm_install_consequence_and_rule_repair_without_a_launch -->

### Claude Code upgrades for hook edits
Tests: [test_claude_upgrade.py](../tests/findings_say_what_to_do/test_claude_upgrade.py)

- With an affected launcher and a pre-tool hook to change, I see one upgrade target. Applying it and the hook edit clears the advisory and the hook edit advice. <!-- test_claude_upgrade.py::test_upgrade_covers_the_hook_edit_and_the_advisory_when_both_apply -->
- Without a hook edit to make, the advisory gives its own fixed release. <!-- test_claude_upgrade.py::test_advisory_keeps_its_own_minimum_without_a_hook_change_to_make -->
- A hook edit gets an upgrade target if my launcher is outside the advisory range and still too old for the edit. <!-- test_claude_upgrade.py::test_hook_edit_gets_an_upgrade_target_until_the_launcher_supports_it -->

### Advice on Claude Code helper commands
Tests: [test_claude_advice.py](../tests/findings_say_what_to_do/test_claude_advice.py), [test_keep_or_change.py](../tests/findings_say_what_to_do/test_keep_or_change.py)

- Advice for `apiKeyHelper`, `fileSuggestion` or `statusLine` names the file to remove it from. <!-- test_claude_advice.py::test_command_edits_name_the_user_file_or_selected_snapshot -->
- Removing one of two `sshHostCommands` connections keeps the other's command as a finding. <!-- test_keep_or_change.py::test_removing_one_ssh_connection_keeps_the_other_connection_command -->

### Advice on Claude Code startup connections
Tests: [test_claude_startup_config.py](../tests/findings_say_what_to_do/test_claude_startup_config.py)

- I see what to change in my global config to turn off each startup default and how to skip Chrome for one session. <!-- test_claude_startup_config.py::test_startup_findings_explain_how_to_turn_off_each_default -->

### Advice on Claude Code system policy file permissions
Tests: [test_claude_managed_settings_mode.py](../tests/findings_say_what_to_do/test_claude_managed_settings_mode.py), [test_claude_managed_policy_access.py](../tests/findings_say_what_to_do/test_claude_managed_policy_access.py)

- When my system policy gets a file mode finding, I see advice to ask my administrator to check the policy and secure the file's permissions. <!-- test_claude_managed_settings_mode.py::test_a_mode_finding_asks_an_administrator_to_review_and_secure_the_file -->
- When my system policy gets a file mode finding, I see how ACLs and other access controls affect whether a program could have changed the file. <!-- test_claude_managed_settings_mode.py::test_a_mode_finding_asks_an_administrator_to_review_and_secure_the_file -->
- When my policy file or folder has an owner or mode warning, I see advice to ask my administrator to give root ownership and restrict writes to administrators. <!-- test_claude_managed_policy_access.py::test_owner_mode_and_link_findings_give_the_administrator_the_matching_fix -->
- When my policy file links outside the system folder, I see advice to ask my administrator to replace the link with a file in the system folder. <!-- test_claude_managed_policy_access.py::test_owner_mode_and_link_findings_give_the_administrator_the_matching_fix -->

### Advice on Claude Code managed policy on Windows
Tests: [test_claude_windows_managed_settings.py](../tests/findings_say_what_to_do/test_claude_windows_managed_settings.py)

- When the scan finds a Windows policy risk, I see what to ask my administrator to do and what the source's presence establishes. <!-- test_claude_windows_managed_settings.py::test_windows_policy_findings_give_administrator_advice -->

### Advice on Claude Code trust marks
Tests: [test_claude_trust_advice.py](../tests/findings_say_what_to_do/test_claude_trust_advice.py)

- In Markdown and JSON, I see which broad location has a trust mark and which account setting to review, including with a custom configuration directory. <!-- test_claude_trust_advice.py::test_broad_recorded_marks_name_the_location_and_where_to_review_it -->

## [understand_inspection_limits] I can tell what the report establishes and what needs further checking.
Issue: https://github.com/chalkbadger/stay-safe/issues/97
Tests: [tests/understand_inspection_limits/](../tests/understand_inspection_limits/)

### Claude Code path spelling and Desktop scope
Tests: [test_claude_rule_scope.py](../tests/understand_inspection_limits/test_claude_rule_scope.py)

- When the sandbox approval default is unknown, I see the version check under What to do. <!-- test_claude_rule_scope.py::test_unchecked_rules_share_manual_review_with_each_reason_and_file -->
- I see one manual review step for unchecked Claude Code rules alongside their reasons and files. <!-- test_claude_rule_scope.py::test_unchecked_rules_share_manual_review_with_each_reason_and_file -->
- A Windows drive path gets one lowercase spelling hint while unchecked matches and private paths stay distinct. <!-- test_claude_rule_scope.py::test_drive_letter_hint_keeps_unchecked_matches_private -->
- With a deny rule or sandbox enabled, I see one note that Desktop enforcement remains unchecked. <!-- test_claude_rule_scope.py::test_desktop_enforcement_is_unchecked_once_for_denies_or_sandbox -->

### Codex read denies and Work mode
Tests: [test_work_mode.py](../tests/understand_inspection_limits/test_work_mode.py)

- When my selected profile denies reads, I see the unverified Work mode report in the Codex profile limit. <!-- test_work_mode.py::test_selected_read_denies_get_one_unverified_work_mode_note_in_the_profile_limit -->
- I see no Work mode note for unused, overridden, unresolved or malformed denies. <!-- test_work_mode.py::test_unused_overridden_unresolved_and_malformed_denies_get_no_work_mode_note -->

### Editing Codex rules
Tests: [test_rules_restart.py](../tests/understand_inspection_limits/test_rules_restart.py)

- When my rules ask first or forbid a command, I see one reminder to restart Codex after editing the file. <!-- test_rules_restart.py::test_literal_prompt_and_forbidden_rules_get_one_restart_note_without_an_approval -->
- I see no restart reminder for comments, saved approvals or unsupported patterns alone. <!-- test_rules_restart.py::test_comments_allow_rules_and_unsupported_patterns_get_no_restart_note -->

### Managed settings
Tests: [test_managed_bypass_step.py](../tests/understand_inspection_limits/test_managed_bypass_step.py)

- I get one administrator step for the managed background bypass gap in text reports and retain the gap in JSON and SARIF. <!-- test_managed_bypass_step.py::test_read_and_unavailable_policy_leave_one_administrator_step_and_the_exported_gap -->

### Codex discovery opening
Tests: [test_project_reads.py](../tests/understand_inspection_limits/test_project_reads.py)

- In terminal and Markdown reports for Codex alone or alongside Claude Code, I see a combined count that identifies the project file checked for MCP declarations. <!-- test_project_reads.py::test_codex_and_combined_openings_count_project_and_user_files -->
- When my user settings are missing, I still see the project file counted. <!-- test_project_reads.py::test_project_only_read_distinguishes_missing_user_settings -->
- My workspace count includes a parsed config without servers and the Git root config, leaving a refused parent file as a gap. <!-- test_project_reads.py::test_workspace_counts_parsed_files_without_servers_and_excludes_refused_files -->
- When I select repeated snapshots, I see the selected files counted separately from discovery. <!-- test_project_reads.py::test_repeated_selected_snapshots_keep_their_own_count -->
- When a project file supplies an approval policy missing from my user settings, I see the gap attributed to my user settings. <!-- test_project_reads.py::test_project_approval_policy_does_not_supply_a_missing_user_setting -->
- When my user config is unreadable, I see its inspection gap alongside the count of project files read. <!-- test_project_reads.py::test_unreadable_user_config_keeps_the_project_count_and_user_gap -->

### Unread Codex project configuration
Tests: [test_codex_project_mcp.py](../tests/understand_inspection_limits/test_codex_project_mcp.py)

- A malformed, oversized or non-regular project configuration leaves a relative file gap in Markdown, JSON and SARIF. <!-- test_codex_project_mcp.py::test_unread_project_config_has_a_relative_gap_and_missing_files_are_silent -->
- When the project files are absent, neither Markdown nor JSON adds a project source, trust condition or project MCP gap. <!-- test_codex_project_mcp.py::test_unread_project_config_has_a_relative_gap_and_missing_files_are_silent -->

### JSON source inventory
Tests: [test_source_inventory.py](../tests/understand_inspection_limits/test_source_inventory.py)

- In a combined scan, the format 3 JSON lists source outcomes by agent and tells me why discovery skipped my private project settings. <!-- test_source_inventory.py::test_combined_discovery_separates_private_project_settings_from_shared_settings_and_codex -->
- Selected snapshots use numbered source labels that withhold my paths and command arguments. <!-- test_source_inventory.py::test_selected_snapshots_keep_private_names_and_contents_out_of_source_entries -->
- Missing selections leave gaps without adding rows to the JSON inventory. <!-- test_source_inventory.py::test_selected_snapshots_keep_private_names_and_contents_out_of_source_entries -->
- The inventory explains why Claude Code project MCP settings with invalid JSON were skipped. <!-- test_source_inventory.py::test_invalid_project_mcp_is_skipped_while_parent_mcp_stays_out_of_inventory -->
- In a marked session, the inventory distinguishes a process read from a missing Claude Code process. <!-- test_source_inventory.py::test_marked_session_lists_the_process_only_when_its_launch_options_were_read -->
- Claude Code keeps the settings, MCP and account read order when parent files are omitted from the inventory. <!-- test_source_inventory.py::test_parent_reads_and_gaps_stay_out_of_inventory_but_keep_their_report_roles -->
- Codex keeps a parent instruction failure in the gaps without listing the parent file in the inventory. <!-- test_source_inventory.py::test_codex_parent_instructions_keep_read_gaps_without_inventory_rows -->
- Selected rules use a numbered label for a read or a skip with its reason. <!-- test_source_inventory.py::test_selected_rules_keep_reads_and_unreadable_inputs_under_numbered_labels -->
- On Linux, the legacy Codex managed configuration entry reflects the latest read attempt. <!-- test_source_inventory.py::test_legacy_config_has_no_row_until_present_then_shows_skip_or_read_on_rescan -->
- I can distinguish a skipped configuration from a read with setting gaps and a missing rules file. <!-- test_source_inventory.py::test_bad_settings_and_missing_selected_rules_are_distinct_from_a_read_with_field_gaps -->
- Codex discovery distinguishes instruction overrides, sibling rules reads and skipped profiles. <!-- test_source_inventory.py::test_discovery_names_the_skipped_profile_and_records_sibling_rules_and_override_selection -->
- On Linux, the Claude Code inventory distinguishes a managed drop-in read from a metadata-only MCP check. <!-- test_source_inventory.py::test_managed_inventory_omits_missing_settings_but_shows_drop_in_read_and_metadata_only_mcp -->

### Local launcher guard setup
Tests: [test_launcher_guard.py](../tests/understand_inspection_limits/test_launcher_guard.py)

- When I have either or both default guard markers, Setup names what it found and says that launch handling still needs checking in the Codex and Claude Code reports. <!-- test_launcher_guard.py::test_setup_names_the_markers_found_and_the_launch_check_limit -->
- A combined scan gives me a guard observation in each report without opening the executable, starting a program or reaching the network. <!-- test_launcher_guard.py::test_reporting_a_guard_file_does_not_open_it_or_start_anything -->
- An edited startup block or a block in an unsupported startup file gives no guard observation. <!-- test_launcher_guard.py::test_setup_omits_lookalikes_and_markers_outside_the_default_layout -->
- When a default marker path is symlinked or a startup file exceeds the read limit or is not UTF-8, Not checked lists the affected candidates and Setup keeps the markers it could verify. <!-- test_launcher_guard.py::test_setup_reports_unchecked_candidates_and_keeps_verified_markers -->
- A block in `.zprofile` or `.bash_profile` gives me a startup observation under macOS path selection and gives none under Linux path selection. <!-- test_launcher_guard.py::test_platform_selection_checks_the_two_additional_startup_files_on_macos -->
- A hosted Claude Code scan omits the guard observation from my local setup. <!-- test_launcher_guard.py::test_hosted_scan_omits_local_guard_markers -->
- When I choose settings files explicitly, the reports omit local guard setup. <!-- test_launcher_guard.py::test_selected_configuration_snapshots_omit_local_guard_markers -->

### Unread Claude Code local settings
Tests: [test_unread_claude_settings.py](../tests/understand_inspection_limits/test_unread_claude_settings.py)

- With just private local settings, I see the saved approvals notice and command before the count in the terminal, Markdown and saved page. <!-- test_unread_claude_settings.py::test_unchecked_approvals_and_command_precede_the_count -->
- When I also have Codex settings, I see that notice and command before the combined counts. <!-- test_unread_claude_settings.py::test_unchecked_approvals_and_command_precede_the_count -->
- With the installed package or checkout, running the command from my project shows my saved curl approval. <!-- test_unread_claude_settings.py::test_copying_the_command_reports_the_approval_in_a_separate_scan -->
- When `HOME` is a link to my own home folder and Stay Safe is installed there, the command starts with `"$HOME"/` and leaves out both paths. <!-- test_unread_claude_settings.py::test_a_linked_home_folder_stays_out_of_the_command -->
- On Windows, the PowerShell command quotes the interpreter and source folder even when their names contain an apostrophe. <!-- test_unread_claude_settings.py::test_powershell_launches_the_quoted_interpreter_and_source_directory -->
- I see the same unread-copy notice with exit status 2 as the copy's Git status changes. <!-- test_unread_claude_settings.py::test_the_unread_copy_report_is_the_same_whether_eligible_ignored_or_tracked -->
- My Markdown, JSON and SARIF reports link to the manual Git checks for the unread copy in my starting folder. <!-- test_unread_claude_settings.py::test_the_unread_copy_report_is_the_same_whether_eligible_ignored_or_tracked -->
- The JSON scope gives me one command to inspect the unread copy in my starting folder. <!-- test_unread_claude_settings.py::test_the_unread_copy_report_is_the_same_whether_eligible_ignored_or_tracked -->

### What scripts started in auto mode do
Tests: [test_auto_script_gap.py](../tests/understand_inspection_limits/test_auto_script_gap.py)

- When my report covers auto mode, I see the script behavior limit listed and counted under Not checked. <!-- test_auto_script_gap.py::test_auto_script_limit_appears_under_not_checked -->

### Shared conditions in a Claude Code report
Tests: [test_claude_shared_conditions.py](../tests/understand_inspection_limits/test_claude_shared_conditions.py)

- My Markdown report states each condition once when several findings depend on it. <!-- test_claude_shared_conditions.py::test_each_shared_condition_appears_once_when_findings_depend_on_it -->

### How missing trust information affects Claude Code findings
Tests: [test_workspace_trust.py](../tests/understand_inspection_limits/test_workspace_trust.py)

- With a missing account file or invalid project mark, the project allow finding says in Markdown and JSON that the mark is unknown and explains when Claude Code skips the rule. <!-- test_workspace_trust.py::test_missing_or_invalid_trust_stays_unknown_in_the_project_allow_finding -->
- When I flip the project mark, user allow and sandbox write findings, project hook, environment and credential helper findings, and the selected snapshot stay the same. <!-- test_workspace_trust.py::test_changing_the_mark_does_not_change_other_findings_or_selected_snapshots -->

### Claude Code settings with an invalid cleanup period
Tests: [test_claude_cleanup_period.py](../tests/understand_inspection_limits/test_claude_cleanup_period.py)

- With non-numeric `cleanupPeriodDays`, Markdown and JSON name the file and setting that could prevent hooks and permission rules from loading and keep the hook finding with a note that Claude Code may not load its file. <!-- test_claude_cleanup_period.py::test_cleanup_period_qualifies_the_hook_in_its_own_file -->
- When my HTTP hook's file has a non-numeric cleanup period, its network finding carries the file-loading note in Markdown and JSON. <!-- test_claude_cleanup_period.py::test_cleanup_period_qualifies_the_http_hook_in_its_own_file -->
- The finding about the default sandbox state stays unqualified when the same file has an invalid cleanup period. <!-- test_claude_cleanup_period.py::test_cleanup_period_leaves_default_based_findings_unqualified -->
- With a numeric cleanup period, both reports leave the hook finding unqualified, including when a different file has an invalid cleanup period. <!-- test_claude_cleanup_period.py::test_cleanup_period_qualifies_the_hook_in_its_own_file -->
- When a malformed permission rule is the problem in my file, both reports keep the hook finding free of the file-loading note and show the gap about the rule. <!-- test_claude_cleanup_period.py::test_malformed_permission_entry_leaves_the_hook_unqualified -->

### Claude Code settings with a null sandbox proxy port
Tests: [test_claude_null_proxy_ports.py](../tests/understand_inspection_limits/test_claude_null_proxy_ports.py), [test_claude_settings_load_dependencies.py](../tests/understand_inspection_limits/test_claude_settings_load_dependencies.py)

- When I scan Anthropic's strict example, I see one file-load warning with the keys to remove and exit status 2. <!-- test_claude_null_proxy_ports.py::test_the_strict_examples_bypass_restriction_is_qualified_until_i_remove_the_keys_listed -->
- I see the example's configured bypass restriction with a note that its file may not load. <!-- test_claude_null_proxy_ports.py::test_the_strict_examples_bypass_restriction_is_qualified_until_i_remove_the_keys_listed -->
- After I remove the keys the warning names, I see the ordinary bypass setup wording. <!-- test_claude_null_proxy_ports.py::test_the_strict_examples_bypass_restriction_is_qualified_until_i_remove_the_keys_listed -->
- With either proxy port set to null, I see the file-load warning naming that key. <!-- test_claude_null_proxy_ports.py::test_either_null_port_triggers_the_warning_and_numeric_ports_keep_the_report -->
- With numeric proxy ports, I get the same report as when I leave the ports out. <!-- test_claude_null_proxy_ports.py::test_either_null_port_triggers_the_warning_and_numeric_ports_keep_the_report -->
- When my user settings may not load, I see the warning for that file alongside the settings from my project. <!-- test_claude_null_proxy_ports.py::test_discovery_warns_about_user_settings_and_keeps_project_settings -->
- With a null proxy port in my hook's file, I still see its finding with a note that its file may not load. <!-- test_claude_null_proxy_ports.py::test_the_file_load_warning_keeps_and_qualifies_the_inert_hook_finding -->
- My user hook finding stays unqualified when only my project settings file may not load. <!-- test_claude_null_proxy_ports.py::test_the_file_load_warning_keeps_and_qualifies_the_inert_hook_finding -->
- A finding that depends on a settings file with a null proxy port carries the file-loading note until I remove that port. <!-- test_claude_settings_load_dependencies.py::test_combined_report_qualifies_findings_by_their_settings_dependencies_until_repaired -->
- My Markdown report states the file-loading note once per affected file. <!-- test_claude_settings_load_dependencies.py::test_combined_report_qualifies_findings_by_their_settings_dependencies_until_repaired -->
- When a finding already explains that a file with a null proxy port may not load, its Not checked item starts with a bold proxy port settings title, links to that warning and names the key or keys to remove. <!-- test_claude_null_proxy_ports.py::test_the_proxy_port_gap_links_the_single_file_load_warning -->
- The opening leaves sandbox protection conditional while the settings that configure it may not load. <!-- test_claude_settings_load_dependencies.py::test_combined_report_qualifies_findings_by_their_settings_dependencies_until_repaired -->
- My independent findings stay unqualified. <!-- test_claude_settings_load_dependencies.py::test_combined_report_qualifies_findings_by_their_settings_dependencies_until_repaired -->
- A default-only sandbox finding stays unqualified. <!-- test_claude_settings_load_dependencies.py::test_default_only_sandbox_warning_stays_unqualified -->
- My user file still supplies the opening's permission mode when only the project sandbox settings may not load. <!-- test_claude_settings_load_dependencies.py::test_combined_report_qualifies_findings_by_their_settings_dependencies_until_repaired -->
- Setup names the default sandbox state without labeling it as configured. <!-- test_claude_settings_load_dependencies.py::test_default_only_sandbox_warning_stays_unqualified -->
- A hook whose disabling switch may not load remains a finding with a file-load note. <!-- test_claude_settings_load_dependencies.py::test_hook_finding_stays_visible_when_the_disabling_switch_may_not_load -->
- When the disabling switch's file has no load warning, setup shows the hook as turned off and the hook finding clears. <!-- test_claude_settings_load_dependencies.py::test_hook_finding_stays_visible_when_the_disabling_switch_may_not_load -->
- If the project MCP approval's source may not load, setup calls it configured and the server finding carries the file-load note. <!-- test_claude_settings_load_dependencies.py::test_project_mcp_approval_is_qualified_when_the_approving_file_may_not_load -->

### What a report says it covers
Tests: [test_scope.py](../tests/understand_inspection_limits/test_scope.py)

- I see the account connector limit and terminal control once in Claude Code reports and only there. <!-- test_scope.py::test_account_connector_limit_appears_once_in_claude_reports_only -->
- An empty `--rules` file is named in the introduction as having no saved approvals. <!-- test_scope.py::test_selected_rules_file_is_named_when_it_has_no_saved_approvals -->
- A Codex report links to a full scope that holds every scope line of that report. <!-- test_scope.py::test_the_full_scope_holds_every_scope_line -->
- For the fixed Claude Code settings examples, the report summarizes the limits in at most 1,024 characters, links to the full scope, and leaves out discovery-only details. <!-- test_scope.py::test_claude_selected_fixture_scope_is_short_and_links_to_the_full_scope -->
- When the reported revision is unknown, the Claude Code report names the guide and section to open. <!-- test_scope.py::test_claude_scope_points_to_the_guide_when_the_revision_is_unknown -->
- The full scope guide covers every line the Claude Code JSON scope can report. <!-- test_scope.py::test_the_full_scope_holds_every_claude_code_scope_line -->
- The Claude Code report describes how it read the files for this scan. The JSON scope and full scope guide describe discovery and selected-file snapshots. <!-- test_scope.py::test_permission_scope_distinguishes_discovery_from_explicit_files -->
- Discovery lists the instruction files it read in the report. A selected-file report leaves out that note and the discovery description. <!-- test_scope.py::test_instruction_file_scope_appears_in_claude_discovery_only -->
- With unreadable project and parent instruction files, I see the kinds of instructions checked once in Markdown, plain text, HTML and JSON, whether or not another instruction file is readable. <!-- test_scope.py::test_unread_instruction_files_share_one_list_with_the_read_files -->
- In Markdown, each unreadable instruction file in that scan has its own Not checked item telling me to read it myself. <!-- test_scope.py::test_unread_instruction_files_share_one_list_with_the_read_files -->

### Claude Code native launcher version
Tests: [test_claude_launcher.py](../tests/understand_inspection_limits/test_claude_launcher.py)

- When I move my native launcher to the first fixed release, the report names the new release and drops the warning even with the old release on disk. <!-- test_claude_launcher.py::test_switching_the_launcher_to_the_first_fixed_release_clears_the_warning -->
- When local discovery can't establish a native launcher version, the report gives one coverage note naming the skipped advisory and its fixed release, with the settings counts and exit status preserved. <!-- test_claude_launcher.py::test_discovery_reports_one_coverage_note_when_the_native_launcher_version_is_unknown -->
- A selected settings snapshot has the same report whether I have an affected native launcher or no launcher. <!-- test_claude_launcher.py::test_selected_settings_snapshot_omits_the_launcher_check -->
- With sandboxing on and Bash auto-approval unset, discovery uses my native launcher version to explain the default in Markdown, JSON and SARIF. Selecting the file leaves the default unchecked. <!-- test_claude_launcher.py::test_known_native_release_resolves_only_the_unset_sandbox_approval_gap -->
- With unreadable project settings, I see the built-in default for my release as a possibility while my starting mode remains unknown. <!-- test_claude_launcher.py::test_unread_project_keeps_the_release_default_conditional_and_the_starting_mode_unresolved -->
- When discovery cannot read my release, I see one version request naming the unresolved mode and sandbox checks. <!-- test_claude_launcher.py::test_one_version_request_names_the_unresolved_mode_and_sandbox_checks -->
- When discovery reads my release, the sandbox advice for my auto setting keeps the override check without asking for my version again. <!-- test_claude_launcher.py::test_known_release_keeps_sandbox_approval_and_peer_advice_free_of_version_requests -->

### Recovery in Claude Code and Codex startup notices
Tests: [test_claude_plugin_startup.py](../tests/understand_inspection_limits/test_claude_plugin_startup.py), [test_codex_plugin_startup.py](../tests/understand_inspection_limits/test_codex_plugin_startup.py)

- After a failed or unusable download, Claude Code shows "Public data check incomplete". <!-- test_claude_plugin_startup.py::test_startup_says_when_public_data_is_missing_or_unusable -->
- After a failed or unusable download, Codex also shows "Public data check incomplete", even alongside a local scan gap. <!-- test_codex_plugin_startup.py::test_startup_keeps_local_and_public_gaps_visible_and_omits_rejected_warnings -->
- With empty scanner output, Claude Code says "Could not read the scanner report". <!-- test_claude_plugin_startup.py::test_startup_shows_recovery_when_scanner_output_is_unusable -->
- Codex reports the same read error. <!-- test_codex_plugin_startup.py::test_startup_shows_recovery_when_scanner_output_is_unusable -->
- If the scanner rejects the startup option, Claude Code gives the install or update command. <!-- test_claude_plugin_startup.py::test_startup_shows_the_update_command_when_the_scanner_rejects_the_option -->
- Codex gives the same command, `pipx install --force stay-safe`. <!-- test_codex_plugin_startup.py::test_startup_shows_the_update_command_when_the_scanner_rejects_the_option -->

### What the Claude Code startup notice shows
Tests: [test_claude_plugin_startup.py](../tests/understand_inspection_limits/test_claude_plugin_startup.py)

- The startup notice points to a saved approval the CLI also reports and keeps its details private. <!-- test_claude_plugin_startup.py::test_startup_summarizes_the_same_saved_approval_as_the_cli -->
- When my project settings contain malformed JSON, I see the saved approval finding followed by `Local scan incomplete.` <!-- test_claude_plugin_startup.py::test_startup_keeps_the_saved_approval_when_the_local_scan_is_incomplete -->
- A matching public warning appears with the publication date, and partial local coverage stays visible. <!-- test_claude_plugin_startup.py::test_startup_shows_the_affected_public_warning_before_an_inspection_gap -->
- A pin outside the warning's affected releases gets no public warning. <!-- test_claude_plugin_startup.py::test_startup_leaves_an_unaffected_pin_without_a_public_warning -->
- The title of a public warning ends before the rest of the notice. <!-- test_claude_plugin_startup.py::test_startup_ends_the_public_warning_title_before_the_next_sentence -->
- An unavailable scanner or a scan that times out yields a recovery notice and lets startup continue. <!-- test_claude_plugin_startup.py::test_startup_continues_when_the_scanner_is_unavailable_or_times_out -->

### What the Codex startup notice shows
Tests: [test_codex_plugin_startup.py](../tests/understand_inspection_limits/test_codex_plugin_startup.py)

- The startup notice summarizes the first finding in the Codex JSON report. <!-- test_codex_plugin_startup.py::test_startup_summarizes_the_same_first_finding_as_the_cli -->
- When my Codex hooks file contains malformed JSON, the startup notice shows the first finding followed by `Local scan incomplete.` <!-- test_codex_plugin_startup.py::test_startup_keeps_the_first_finding_when_the_local_scan_is_incomplete -->
- A matching public warning leads the notice. I see the incomplete local scan and publication date while the server name, raw arguments and credentials stay private. <!-- test_codex_plugin_startup.py::test_startup_puts_the_affected_warning_before_ordinary_findings_and_shows_the_data_date -->
- A fixed or unpinned server gets no public warning in the notice. <!-- test_codex_plugin_startup.py::test_startup_does_not_alert_for_a_fixed_or_unpinned_server -->
- A missing, timed-out or failed scanner yields a short notice while startup continues. <!-- test_codex_plugin_startup.py::test_startup_continues_when_the_scanner_is_missing_times_out_or_fails -->

### Claude Code system policy inspection limits
Tests: [test_claude_managed_settings.py](../tests/understand_inspection_limits/test_claude_managed_settings.py), [test_claude_managed_policy_access.py](../tests/understand_inspection_limits/test_claude_managed_policy_access.py)

- When my optional system file is absent, the JSON scope and full scope guide explain the remote policy and cache limits without an inspection error in the scan. <!-- test_claude_managed_settings.py::test_missing_system_file_has_only_scope_limits -->
- When my system file or its switch cannot be read as supported input, I see the reason and exit status 2. <!-- test_claude_managed_settings.py::test_unusable_system_file_and_invalid_value_are_inspection_gaps -->
- When a symbolic link leads outside the system folder, I see a gap and no policy from its target. <!-- test_claude_managed_settings.py::test_system_settings_links_do_not_supply_policy -->
- When a system policy file is a symbolic link, I see an inspection gap and status 2. <!-- test_claude_managed_policy_access.py::test_file_links_keep_the_gap_and_warn_only_when_the_text_does_not_stay_inside -->
- A system policy symlink gets an access warning naming it if the link text points outside the system folder or leaves the destination uncertain, and none if it stays inside. <!-- test_claude_managed_policy_access.py::test_file_links_keep_the_gap_and_warn_only_when_the_text_does_not_stay_inside -->
- On Linux, a default overflow owner or group ID on system policy paths gives one ownership gap and status 2 without hiding the mode warning for an other-writable policy folder. <!-- test_claude_managed_policy_access.py::test_linux_overflow_ids_leave_one_ownership_gap_and_keep_the_other_write_warning -->
- When a local policy document or drop-in folder can't be read, I see its inspection gap and exit status 2. <!-- test_claude_managed_settings.py::test_unusable_ranked_documents_give_gaps_and_qualify_source_selection -->
- When an unreadable source could change the local policy choice, I see that stay-safe can't determine which source Claude Code uses. <!-- test_claude_managed_settings.py::test_unusable_ranked_documents_give_gaps_and_qualify_source_selection -->
- When optional local policy documents are absent, the report has no policy inventory or inspection gap, and the JSON scope and full scope guide explain the limits. <!-- test_claude_managed_settings.py::test_missing_ranked_sources_have_no_gap_and_scope_names_policy_limits -->
- When the chosen source specifies a policy helper, I see that its output can change the policy. <!-- test_claude_managed_settings.py::test_missing_ranked_sources_have_no_gap_and_scope_names_policy_limits -->

### Claude Code managed policy inspection limits on Windows
Tests: [test_claude_windows_managed_settings.py](../tests/understand_inspection_limits/test_claude_windows_managed_settings.py)

- When the Windows registry policy values are absent, I see no inspection gap and can find the inspection limits in the JSON scope and full scope guide. <!-- test_claude_windows_managed_settings.py::test_missing_and_unreadable_registry_values_have_different_status -->
- When a Windows registry policy value cannot be read, I see the gap and exit status 2. <!-- test_claude_windows_managed_settings.py::test_missing_and_unreadable_registry_values_have_different_status -->
- When my Program Files policy file or drop-in folder is linked or unreadable, I see a gap, exit status 2 and no chosen source. <!-- test_claude_windows_managed_settings.py::test_unreadable_program_files_policy_leaves_hkcu_unselected -->

### Claude Code startup connection limits
Tests: [test_claude_startup_config.py](../tests/understand_inspection_limits/test_claude_startup_config.py)

- I enter non-Boolean startup values and see the keys under Not checked without their values or a startup warning. <!-- test_claude_startup_config.py::test_non_boolean_startup_values_give_named_gaps_without_findings -->
- I turn on Remote Control at startup in user settings and see that choice in place of the older copy without an inspection gap. <!-- test_claude_startup_config.py::test_user_remote_control_true_is_listed_and_hides_the_superseded_copy -->
- I see the Remote Control auto-connect default beside the connector limit when the files leave it open. <!-- test_claude_startup_config.py::test_unknown_remote_control_default_shares_the_connector_limit -->
- I see invalid Remote Control settings named as gaps with their values withheld. <!-- test_claude_startup_config.py::test_invalid_remote_control_settings_are_named_gaps -->
- I have a private local settings file and see that it was left unread and could turn off the reported Remote Control fallback. <!-- test_claude_startup_config.py::test_unread_local_true_and_false_leave_the_remote_control_fallback_conditional -->
- When my global config is the sole readable file, an unread project-local file still qualifies the Remote Control fallback. <!-- test_claude_startup_config.py::test_unread_local_settings_qualify_the_fallback_when_global_config_is_the_only_source -->

### Claude Code permission rules under another key
Tests: [test_claude_permission_placement.py](../tests/understand_inspection_limits/test_claude_permission_placement.py)

- In Markdown and JSON setup, I see where to move misplaced rules without seeing their values. <!-- test_claude_permission_placement.py::test_misplaced_rules_get_a_setup_note_with_a_fixed_example_in_both_reports -->
- When setup explains the misplaced rules and no other permission key is unchecked, the scan exits 0. <!-- test_claude_permission_placement.py::test_misplaced_rules_get_a_setup_note_with_a_fixed_example_in_both_reports -->
- When another unknown permission key is present, it still leaves a Not checked item. <!-- test_claude_permission_placement.py::test_other_unknown_permissions_keep_the_gap_with_or_without_a_placement_note -->
- A documented permission key holding a rule object stays under Not checked and the scan exits 2. <!-- test_claude_permission_placement.py::test_documented_permission_keys_with_rule_objects_keep_the_gap -->
- When I move my deny rule to `permissions.deny`, the placement note clears. <!-- test_claude_permission_placement.py::test_moving_the_deny_rule_to_permissions_deny_clears_the_note -->

### Claude Code sandbox inspection limits
Tests: [test_claude_sandbox_gaps.py](../tests/understand_inspection_limits/test_claude_sandbox_gaps.py)

- With a sandbox exclusion, I see the warning and just the unchecked command matching, review step and file under Not checked. <!-- test_claude_sandbox_gaps.py::test_configured_exclusions_warn_and_leave_command_matching_unchecked -->
- When I empty the exclusion list, the warning and matching gap clear while unsupported network settings keep their gap. <!-- test_claude_sandbox_gaps.py::test_configured_exclusions_warn_and_leave_command_matching_unchecked -->
- For a non-object `sandbox.filesystem` or a non-list `sandbox.filesystem.allowWrite`, Not checked names the offending field and withholds its value. <!-- test_claude_sandbox_gaps.py::test_malformed_filesystem_and_malformed_write_list_name_the_field_to_fix -->
- When I give `sandbox.credentials.files` a non-list value, Not checked names the field and withholds its value. <!-- test_claude_sandbox_gaps.py::test_non_list_credential_files_name_the_field_to_fix -->
- When I configure `sandbox.credentials.envVars`, the report still marks other sandbox settings unchecked. <!-- test_claude_sandbox_gaps.py::test_credential_env_vars_still_leave_an_inspection_gap -->
- A selected file whose only filesystem setting is a valid `denyRead` list exits 0 when there are no other gaps. <!-- test_claude_sandbox_gaps.py::test_selected_deny_read_is_covered_and_other_filesystem_fields_still_leave_a_gap -->
- An unsupported filesystem setting beside `denyRead` or a non-text entry in its list leaves "Not checked: other `sandbox` settings" visible. <!-- test_claude_sandbox_gaps.py::test_selected_deny_read_is_covered_and_other_filesystem_fields_still_leave_a_gap -->
- When my `denyRead` value is a non-list and there are no unsupported sandbox settings, the "Not checked: other `sandbox` settings" item is absent. <!-- test_claude_sandbox_gaps.py::test_selected_deny_read_is_covered_and_other_filesystem_fields_still_leave_a_gap -->

### Exit status and the last stderr line
Tests: [test_status.py](../tests/understand_inspection_limits/test_status.py)

- With `--fail-on-findings`, a separate Claude Code start-up flag alone gives zero findings and exit 0, rising to one finding and exit 3 if Claude Code also reports live bypass mode. <!-- test_status.py::test_fail_on_findings_ignores_startup_flags_but_counts_live_bypass -->
- With `--fail-on-findings`, a Codex finding gives exit status 3 even when the Claude Code report that follows is clean. <!-- test_status.py::test_fail_on_findings_counts_codex_when_claude_code_is_clean -->
- With `--fail-on-findings`, a Claude Code file with a configured SSH command exits 3, then 0 when removing it leaves the file clean. <!-- test_status.py::test_fail_on_findings_clears_after_removing_the_command -->
- With `--fail-on-findings`, an unchecked Claude Code setting without findings gives exit status 2. <!-- test_status.py::test_fail_on_findings_clears_after_removing_the_command -->
- With `--fail-on-findings`, a Codex finding gives exit 3 even with a config problem and an unchecked setting, which the last stderr line counts separately. <!-- test_status.py::test_fail_on_findings_keeps_the_gap_counts_and_report -->
- By default, a Codex file with `approval_policy = "on-request"` and `sandbox_mode = "read-only"` exits 0 with nothing on stderr, in Markdown and JSON. <!-- test_status.py::test_complete_reports_get_no_closing_line -->
- By default, an unchecked setting gives exit status 2 and a last line counting what wasn't checked. <!-- test_status.py::test_reports_with_gaps_exit_2_and_say_how_many_things_were_not_checked -->
- Config problems get their own count in the last line, apart from things not checked. <!-- test_status.py::test_reports_with_gaps_exit_2_and_say_how_many_things_were_not_checked -->
- With gaps in both Codex and Claude Code reports, one last line counts them all. <!-- test_status.py::test_one_closing_line_counts_the_unchecked_things_of_every_report_in_the_run -->
- Gaps in Claude Code settings point me to the "Claude Code not checked" heading. <!-- test_status.py::test_claude_code_closing_line_names_the_claude_code_not_checked_heading -->
- An invalid argument prints no report and exits with status 1. <!-- test_status.py::test_invalid_arguments_print_no_report_and_exit_1 -->
- When I ask for `--help`, I see `sarif` as a format choice and no `--sarif-repo-locations` option. <!-- test_status.py::test_help_omits_the_retired_sarif_location_option -->

### A Claude Code settings file without a permission mode
Tests: [test_selected_config_failures.py](../tests/understand_inspection_limits/test_selected_config_failures.py)

- When stay-safe finds no Claude Code settings, the report opens by saying Claude Code was not assessed. <!-- test_selected_config_failures.py::test_missing_claude_settings_lead_with_not_assessed_and_keep_the_gap -->
- When stay-safe finds no Claude Code settings, Not checked gives the reason and tells me how to select a settings file. <!-- test_selected_config_failures.py::test_missing_claude_settings_lead_with_not_assessed_and_keep_the_gap -->
- When an empty file is the only Claude Code settings file checked, the scan reports zero gaps and exits 0. <!-- test_selected_config_failures.py::test_claude_mode_omission_only_exits_two_when_a_check_fails -->
- When a file leaves out the mode and the scan can't check another setting or file, the report identifies the gap and the scan exits 2. <!-- test_selected_config_failures.py::test_claude_mode_omission_only_exits_two_when_a_check_fails -->

### Claude Code workspace trust inspection limits
Tests: [test_claude_trust_gaps.py](../tests/understand_inspection_limits/test_claude_trust_gaps.py)

- When I replace a trust Boolean with an invalid value, the inspection is incomplete and its total still counts the true flags. <!-- test_claude_trust_gaps.py::test_invalid_trust_values_leave_the_report_incomplete_without_counting_as_marks -->
- When I remove the repository's `.git/HEAD`, I see the Git metadata gap and the trust total without a trust mark result for this project. <!-- test_claude_trust_gaps.py::test_an_unresolved_project_key_keeps_the_git_gap_and_reports_only_the_total -->
- When my `projects` map isn't an object, Markdown and JSON explain that both the current trust mark and the total were unchecked, even if Git metadata is unreadable. <!-- test_claude_trust_gaps.py::test_a_malformed_projects_map_explains_why_the_mark_and_total_are_unavailable -->
- When this project's entry isn't an object, I see a gap for this project's trust mark and still see the total. <!-- test_claude_trust_gaps.py::test_a_malformed_current_entry_explains_the_missing_mark_and_keeps_the_total -->
- With my account file missing or malformed, I see no trust mark result. <!-- test_claude_trust_gaps.py::test_a_missing_or_unreadable_account_file_gives_no_trust_result -->
- When my marks exceed the metadata lookup limit, Markdown and JSON report the gap and keep the missing count and broad warning. <!-- test_claude_trust_gaps.py::test_the_lookup_budget_keeps_confirmed_absences_and_broad_marks_after_the_limit -->
- When a marked path is inaccessible, invalid or reached through a link, I see it counted as unchecked. <!-- test_claude_trust_gaps.py::test_invalid_paths_and_failed_metadata_checks_are_not_confirmed_missing -->

### Selected files stay-safe can't read
Tests: [test_selected_config_failures.py](../tests/understand_inspection_limits/test_selected_config_failures.py)

- If stay-safe can't read my Codex config, it says it can't tell whether Codex passes variables to commands and directs me to run `--check-env` in that session. <!-- test_selected_config_failures.py::test_denied_config_read_leaves_inheritance_unknown_for_that_file -->
- An unreadable file beside a readable one still gives the readable file's findings. <!-- test_selected_config_failures.py::test_each_failure_has_a_distinct_private_safe_reason_and_action_in_both_formats -->
- Selecting `hooks.json` with unquoted `NaN`, `Infinity` or `-Infinity` gives exit 2 and a request to fix the JSON syntax. <!-- test_selected_config_failures.py::test_selected_hooks_with_non_json_numbers_are_excluded_from_counts_and_findings -->
- When I select that invalid hooks file beside a readable config, only the readable file gets counts. <!-- test_selected_config_failures.py::test_selected_hooks_with_non_json_numbers_are_excluded_from_counts_and_findings -->
- When the invalid number is inside a selected hook, I see no program from that file. <!-- test_selected_config_failures.py::test_selected_hooks_with_non_json_numbers_are_excluded_from_counts_and_findings -->
- When my selected hook has a numeric timeout, I still see its program. <!-- test_selected_config_failures.py::test_selected_hook_with_numeric_timeout_still_shows_the_program -->
- A skipped Claude Code settings file shows the reason and what to do. <!-- test_selected_config_failures.py::test_skipped_claude_file_shows_its_reason_and_fix_without_exposing_private_input -->
- Moving a JSON syntax error in my Claude Code settings changes the reported line number. <!-- test_selected_config_failures.py::test_skipped_claude_file_shows_its_reason_and_fix_without_exposing_private_input -->
- A readable Claude Code file beside a skipped one keeps its own label. <!-- test_selected_config_failures.py::test_skipped_claude_file_and_readable_finding_keep_their_labels_in_either_order -->

### Codex Goal token budget
Tests: [test_codex_goal_budget.py](../tests/understand_inspection_limits/test_codex_goal_budget.py)

- When I scan a configured Goal token budget, I see the value in the spending line in Markdown and JSON. <!-- test_codex_goal_budget.py::test_both_reports_show_the_configured_goal_token_budget_without_adding_a_finding -->
- When the settings I select omit the Goal token budget, both reports say it is unset in the inspected settings. <!-- test_codex_goal_budget.py::test_both_reports_say_unset_for_readable_settings_without_a_goal_token_budget -->
- When the setting has an invalid value, both reports say so and withhold the value. <!-- test_codex_goal_budget.py::test_both_reports_withhold_invalid_goal_budget_values -->
- When I apply the edit shown for an invalid Goal token budget, the next report clears the gap. <!-- test_codex_goal_budget.py::test_the_goal_budget_edit_in_the_report_clears_the_gap -->
- When a selected input cannot establish whether a budget is set, both reports distinguish it from readable settings. <!-- test_codex_goal_budget.py::test_both_reports_distinguish_unavailable_files_from_readable_snapshots -->
- When discovery finds no Codex settings to read, both reports say the Goal token budget is unavailable. <!-- test_codex_goal_budget.py::test_discovery_only_reports_unset_after_reading_codex_settings -->

### Claude Code spending limits
Tests: [test_spend_limits.py](../tests/understand_inspection_limits/test_spend_limits.py)

- For scans of user settings, a selected file or the cloud, the JSON scope and full scope guide explain that the scanned settings cannot limit spending. <!-- test_spend_limits.py::test_every_claude_code_report_says_its_settings_cannot_limit_spending -->
- Markdown and JSON don't say whether my account has a spend limit. <!-- test_spend_limits.py::test_the_report_does_not_say_whether_a_limit_is_set -->

### Limits on checking hooks in the Codex home
Tests: [test_home_hooks.py](../tests/understand_inspection_limits/test_home_hooks.py)

- A command hook in `hooks.json` leaves trust and enablement under "Not checked" and gives exit 2. <!-- test_home_hooks.py::test_a_command_leaves_hook_execution_policy_unchecked -->
- For invalid JSON (including unquoted `NaN`, `Infinity` or `-Infinity`) or a file over 1 MiB, I see a gap explaining why and exit 2. <!-- test_home_hooks.py::test_an_invalid_oversized_or_linked_file_gives_a_gap_and_no_hook -->
- When I quote those names in the description, my scan finishes without a gap. <!-- test_home_hooks.py::test_quoted_number_names_and_a_numeric_timeout_remain_valid -->
- A `hooks.json` symlink to a file gives a read error and exit 2 without reporting the target's command hook as a program. <!-- test_home_hooks.py::test_an_invalid_oversized_or_linked_file_gives_a_gap_and_no_hook -->

### The description in a Codex hooks file
Tests: [test_home_hooks.py](../tests/understand_inspection_limits/test_home_hooks.py)

- When I give a selected or discovered hooks file a non-text description other than null, the report counts it as unchecked, asks me to use text or remove it, and exits 2. <!-- test_home_hooks.py::test_selected_and_discovered_descriptions_require_text_or_null -->
- A malformed description leaves the command hook finding visible in a selected or discovered file. <!-- test_home_hooks.py::test_a_bad_description_keeps_the_command_hook_finding_in_both_scan_modes -->

### Limits on checking Codex system hooks
Tests: [test_system_hooks.py](../tests/understand_inspection_limits/test_system_hooks.py)

- With a system command hook, I see its program finding without a trust or enablement warning for that hook. <!-- test_system_hooks.py::test_a_system_command_gets_a_program_finding_without_a_per_hook_trust_gap -->
- With a system command hook and no other gaps, my scan exits with status 0. <!-- test_system_hooks.py::test_a_system_command_gets_a_program_finding_without_a_per_hook_trust_gap -->
- With a user hook beside a system hook, I still see the trust and enablement gap for my user hook. <!-- test_system_hooks.py::test_a_home_command_beside_a_system_hook_keeps_its_trust_gap -->
- When the system hooks file contains invalid JSON, exceeds 1 MiB or links to another file, I see a gap for that file. <!-- test_system_hooks.py::test_an_invalid_oversized_or_linked_system_file_gives_a_specific_gap -->
- When the system hooks file can't be opened, I see a read error for that file. <!-- test_system_hooks.py::test_a_system_hooks_file_denied_at_open_gets_a_file_specific_read_gap -->
- When stay-safe can't look for files in the system folder, I see a read error for its hooks file beside the folder gap. <!-- test_system_hooks.py::test_a_system_folder_that_cannot_be_searched_gets_the_hooks_read_gap -->
- With invalid system hooks alongside unchecked system settings and rules, I see the system folder gap beside the hooks file error. <!-- test_system_hooks.py::test_other_system_configuration_still_gives_the_folder_gap_beside_invalid_hooks -->
- With `{}` in the system hooks file, I see no inspection gap for it. <!-- test_system_hooks.py::test_empty_system_hooks_add_no_gap_and_suppress_ruled_out_statements -->
- With `{}` in the system hooks file, I see no ruled-out statements for my Codex settings. <!-- test_system_hooks.py::test_empty_system_hooks_add_no_gap_and_suppress_ruled_out_statements -->

### Limits on checking Codex system requirements
Tests: [test_codex_requirements.py](../tests/understand_inspection_limits/test_codex_requirements.py)

- I see which higher requirements are outside the scan in Markdown and JSON, with exit status 0 when the scan is otherwise complete. <!-- test_codex_requirements.py::test_higher_requirements_are_unchecked_without_an_inspection_error -->
- When the requirements file's ownership or permissions cannot be checked, the scan shows an inspection gap and leaves out ruled-out statements. <!-- test_codex_requirements.py::test_unchecked_requirements_access_blocks_ruled_out_statements -->
- When the system file or its sandbox, permission profile or approval limits cannot be read as documented, I see a gap for the file and exit status 2, with its configured choices left out. <!-- test_codex_requirements.py::test_unusable_file_or_invalid_shape_gives_a_file_gap_and_withholds_all_choices -->
- When the system file has an invalid features table or plugins pin, I see the file gap and exit status 2, with its configured choices left out of Markdown and JSON. <!-- test_codex_requirements.py::test_invalid_features_or_plugins_gives_a_file_gap_and_withholds_choices -->
- When the system MCP allowlist has an invalid shape, I see the file gap and exit status 2, with its configured choices left out of Markdown and JSON. <!-- test_codex_requirements.py::test_invalid_mcp_allowlist_gives_a_file_gap_and_withholds_choices -->
- When my MCP server's allowlist entry uses a regex matcher, Markdown and JSON report that the pattern went unchecked, keep the server as configured and exit with status 2. <!-- test_codex_requirements.py::test_mcp_regex_leaves_configured_servers_as_they_were_and_names_the_gap -->
- When a legacy setting is unsupported, I see the system folder gap alongside a supported value without private text in Markdown and JSON. <!-- test_codex_requirements.py::test_legacy_scan_withholds_unsupported_fields_and_keeps_supported_siblings -->
- When the legacy file cannot be inspected safely, I see a gap without its values in Markdown and JSON. <!-- test_codex_requirements.py::test_unsafe_legacy_inputs_leave_a_gap_without_values -->
- When the legacy path is a FIFO, I see a gap without waiting for a writer. <!-- test_codex_requirements.py::test_legacy_fifo_reports_a_gap_without_waiting_for_a_writer -->
- When I select a snapshot, the legacy requirements file stays unopened. <!-- test_codex_requirements.py::test_snapshot_leaves_legacy_requirements_unopened -->
- When the legacy system file is present, Markdown and JSON show the system folder gap, turn off an MCP server absent from the allowlist and keep a listed server as configured. <!-- test_codex_requirements.py::test_legacy_system_file_skips_mcp_identity_matching_but_checks_names -->
- When the path names a FIFO, I see a file gap and exit status 2 without waiting for a writer. <!-- test_codex_requirements.py::test_fifo_returns_a_file_gap_without_waiting_for_a_writer -->
- When the file contains other settings, I still see a file gap and exit status 2. <!-- test_codex_requirements.py::test_unread_settings_keep_one_file_gap_without_printing_names_or_values -->
- When the file has host sandbox entries, I get a file gap and exit status 2, and I see the configured approval choices without sandbox choices from that file. <!-- test_codex_requirements.py::test_host_overrides_leave_sandbox_values_out_and_keep_approval -->
- When I select a config snapshot, I still see that managed policies are outside the scan. <!-- test_codex_requirements.py::test_selected_snapshot_still_says_managed_policies_are_unchecked -->
- When other Codex configuration sits beside the requirements file, I see the system folder gap. <!-- test_codex_requirements.py::test_requirements_stop_triggering_the_system_folder_gap_but_other_config_keeps_it -->

### Limits on checking Codex system network rules
Tests: [test_network_requirements.py](../tests/understand_inspection_limits/test_network_requirements.py)

- When network entries are malformed or ambiguous, I see a gap alongside my configured approval choices in Markdown and JSON. <!-- test_network_requirements.py::test_unchecked_network_entries_keep_approval_choices_until_rescan_clears_gap -->
- When I replace the unchecked entries with a supported network switch, my next scan shows no gaps and exits with status 0. <!-- test_network_requirements.py::test_unchecked_network_entries_keep_approval_choices_until_rescan_clears_gap -->
- When a network field is unsupported, I still see the configured switch alongside the network gap in Markdown and JSON. <!-- test_network_requirements.py::test_unsupported_network_entry_keeps_supported_switch_and_other_file_gap -->
- When a network switch is unknown, I see a network gap and the recognized switch without the unknown name in Markdown and JSON. <!-- test_network_requirements.py::test_unknown_boolean_keeps_network_gap_and_stays_out_of_switches -->

### What the Codex system requirements rule out
Tests: [test_codex_requirement_blocks.py](../tests/understand_inspection_limits/test_codex_requirement_blocks.py)

- With a restricted sandbox, when the system approval list leaves out my `never` policy, Markdown and JSON move it to Ruled out, name the list and its file, and explain the fallback when a higher source leaves the list in force. <!-- test_codex_requirement_blocks.py::test_a_system_approval_list_blocks_never -->
- If I set `on-request` or the approval list excludes my `never` policy, Markdown and JSON rule out a `danger-full-access` mode that the sandbox list blocks and leave out the approval notes that depended on full access. <!-- test_codex_requirement_blocks.py::test_a_system_sandbox_list_blocks_full_access_and_its_approval_notes -->
- When a system list blocks `never` while my sandbox still allows full access, Markdown and JSON keep the warning about commands running without asking. <!-- test_codex_requirement_blocks.py::test_the_approval_list_keeps_the_commands_warning_when_full_access_stays -->
- When a system list blocks my configured full-access sandbox while `never` remains allowed, Markdown and JSON keep the warnings about the configured pair. <!-- test_codex_requirement_blocks.py::test_the_sandbox_list_keeps_the_warnings_when_never_stays -->
- When an unchecked setting or profile file adds a gap, I still see both blocks in Markdown and JSON. <!-- test_codex_requirement_blocks.py::test_system_lists_still_block_configured_values_with_other_gaps -->
- When legacy settings look more restrictive than mine, I still see my command and filesystem warnings in Markdown and JSON. <!-- test_codex_requirement_blocks.py::test_restrictive_legacy_values_keep_both_configured_warnings -->
- When `/etc/codex/managed_config.toml` sits beside the system lists, I keep both warnings in Markdown and JSON. <!-- test_codex_requirement_blocks.py::test_legacy_managed_config_keeps_both_warnings -->
- When my Ruled out section shows both a file check and a system requirements limit, its Markdown introduction describes both. <!-- test_codex_requirement_blocks.py::test_ruled_out_intro_explains_config_checks_and_system_requirements -->
- When the requirements file also sets permission profiles or host sandbox entries, I keep the full-access warning in Markdown and JSON. <!-- test_codex_requirement_blocks.py::test_a_sandbox_list_with_profiles_or_host_entries_keeps_the_warning -->
- When a list is empty, lacks a required fallback, or contains an unsupported choice, I keep the warning in Markdown and JSON. <!-- test_codex_requirement_blocks.py::test_lists_without_a_valid_fallback_keep_the_warning -->

### What a Codex check rules out
Tests: [test_ruled_out.py](../tests/understand_inspection_limits/test_ruled_out.py)

- With `on-request`, a restricted sandbox and `approvals_reviewer = "user"`, "Ruled out" says Codex asks before leaving the sandbox. <!-- test_ruled_out.py::test_on_request_with_a_restricted_sandbox_rules_out_commands_without_prompts -->
- With `never` or `danger-full-access`, I get the `commands_without_prompts` finding instead. <!-- test_ruled_out.py::test_on_request_with_a_restricted_sandbox_rules_out_commands_without_prompts -->
- With a `read-only` or `workspace-write` sandbox, "Ruled out" says the sandbox limits writes. <!-- test_ruled_out.py::test_a_restricted_sandbox_rules_out_unrestricted_filesystem -->
- With `danger-full-access`, I get the `unrestricted_filesystem` finding instead. <!-- test_ruled_out.py::test_a_restricted_sandbox_rules_out_unrestricted_filesystem -->
- With the user reviewer, "Ruled out" says an MCP server set to `prompt` asks before each call. <!-- test_ruled_out.py::test_a_prompting_mcp_server_rules_out_automatic_tools -->
- When the legacy sandbox warns about credential reads, "Ruled out" still says my MCP server set to `prompt` asks before each call. <!-- test_ruled_out.py::test_credential_read_warning_keeps_the_relay_approval_ruled_out -->
- Setting that server or one of its tools to `approve` gives the `automatic_tools` finding. <!-- test_ruled_out.py::test_a_prompting_mcp_server_rules_out_automatic_tools -->
- With `auto`, the server off, or `approval_policy = "never"`, nothing says its tools ask. <!-- test_ruled_out.py::test_a_prompting_mcp_server_rules_out_automatic_tools -->
- With `auto_review` or `guardian_subagent`, "Ruled out" keeps the sandbox line and drops both asking lines. <!-- test_ruled_out.py::test_an_ai_reviewer_leaves_out_the_lines_that_codex_asks -->
- With `approvals_reviewer = "user"`, "Ruled out" still says Codex and my MCP server ask. <!-- test_ruled_out.py::test_an_ai_reviewer_leaves_out_the_lines_that_codex_asks -->
- A config problem or inspection gap for an invalid setting, a permission profile, a `profile` selector or `[profiles]` table, `writable_roots`, an unread field or a permission hook removes the ruled-out statements that rest on that file alone. <!-- test_ruled_out.py::test_any_gap_in_a_file_blocks_every_statement_for_it -->
- In my Codex folder, `hooks.json` suppresses ruled-out statements for the neighboring `config.toml` even when it contains just `{}` and causes no gap. <!-- test_ruled_out.py::test_a_hooks_json_found_beside_the_config_blocks_its_statements -->
- In my Codex folder, "Not checked" names `work.config.toml` or `Work.Config.TOML`, omitting the `--profile` value for the latter. <!-- test_ruled_out.py::test_a_profile_file_beside_the_config_is_named_and_blocks_its_statements -->
- A profile file whose name can't be shared gets the item with its name withheld. <!-- test_ruled_out.py::test_a_profile_file_beside_the_config_is_named_and_blocks_its_statements -->
- With a profile file, Markdown and JSON give no ruled-out statements and don't claim a complete check. <!-- test_ruled_out.py::test_a_profile_file_beside_the_config_is_named_and_blocks_its_statements -->
- A `notes.toml` beside `config.toml` leaves the ruled-out statements in place. <!-- test_ruled_out.py::test_a_profile_file_beside_the_config_is_named_and_blocks_its_statements -->
- In Markdown and JSON, a workspace-write file with no reviewer set keeps its sandbox line and drops both asking lines. A separate file with the user reviewer keeps its asking lines. <!-- test_ruled_out.py::test_an_omitted_reviewer_drops_both_asking_lines_in_its_own_snapshot -->
- With `on-request` and `read-only`, leaving the reviewer unset keeps the sandbox line and both asking lines in Markdown and JSON. <!-- test_ruled_out.py::test_read_only_with_an_omitted_reviewer_keeps_the_asking_lines -->
- I see the separate-snapshots line for two selected files, even if one is invalid TOML or a folder, but not for one file. <!-- test_ruled_out.py::test_two_selected_files_are_called_separate_snapshots_when_one_cannot_be_read -->
- Gaps about stay-safe itself, such as its revision, leave the ruled-out statements in place. <!-- test_ruled_out.py::test_gaps_about_stay_safe_itself_leave_the_statements -->
- Markdown, plain text and JSON give the same ruled-out statements. <!-- test_ruled_out.py::test_markdown_plain_and_json_give_the_same_statements_without_withheld_values -->
- A report with no findings still says "That doesn't mean your setup is safe." <!-- test_ruled_out.py::test_a_clean_report_keeps_its_caution_and_scope -->

### Codex skills and `environments.toml` left for me to review
Tests: [test_skills_and_environments.py](../tests/understand_inspection_limits/test_skills_and_environments.py)

- Skills and `environments.toml` in my Codex folder each get their own "Not checked" item. <!-- test_skills_and_environments.py::test_skills_and_environments_toml_each_give_their_own_gap -->
- A skill reached by a short path and a longer link gives one skills item. <!-- test_skills_and_environments.py::test_a_skill_in_the_skills_folder_gives_the_gap_and_exits_2 -->
- A skill under `~/.agents/skills` puts that folder under "Not checked", with `CODEX_HOME` unset or set to another folder with its own skills. <!-- test_skills_and_environments.py::test_user_skills_name_the_folder_to_review_with_either_codex_home -->
- With `CODEX_HOME` set to `~/.agents`, my skills get one review location. <!-- test_skills_and_environments.py::test_one_review_location_when_codex_home_is_the_agents_folder -->
- One skills folder reached by two paths gives one review location. <!-- test_skills_and_environments.py::test_one_review_location_when_both_skills_paths_reach_the_same_folder -->
- If stay-safe can't list a folder in `~/.agents/skills`, the report says so. <!-- test_skills_and_environments.py::test_unlistable_user_skills_folder_names_the_folder_it_could_not_check -->
- A Codex skill and an unlistable `~/.agents/skills` folder each get their own item. <!-- test_skills_and_environments.py::test_a_found_skill_and_an_unlistable_user_skills_folder_each_give_their_gap -->
- With an empty `HOME`, the report says `~/.agents/skills` wasn't checked and to set `HOME`. <!-- test_skills_and_environments.py::test_unknown_home_folder_names_the_user_skills_folder_it_could_not_check -->
- A user skill only in a hidden folder under `~/.agents/skills` gives no skills warning. <!-- test_skills_and_environments.py::test_user_skill_discovery_observes_the_existing_search_boundaries -->
- A link to a hidden skill from a searched folder puts `~/.agents/skills` under "Not checked". <!-- test_skills_and_environments.py::test_user_skill_discovery_observes_the_existing_search_boundaries -->
- An `environments.toml` folder in my Codex home is reported as not a regular file. <!-- test_skills_and_environments.py::test_environments_toml_that_is_not_a_file_gives_its_own_gap -->
- When my linked skills folder can't be opened, stay-safe says it couldn't check my skills. <!-- test_skills_and_environments.py::test_permission_error_on_a_linked_skills_folder_reports_failure -->

### Codex projects marked untrusted
Tests: [test_untrusted_project_skills.py](../tests/understand_inspection_limits/test_untrusted_project_skills.py)

- When I mark a project untrusted, Markdown, JSON and SARIF each show one "Not checked" item about skills without revealing the project path. <!-- test_untrusted_project_skills.py::test_an_untrusted_project_gives_one_item_saying_its_skills_still_load_and_read_only_limits_them -->
- The item recommends a read-only sandbox and links to `openai/codex#68473` for the unverified report that codex-cli 0.167.0 still loads the project's skills. <!-- test_untrusted_project_skills.py::test_an_untrusted_project_gives_one_item_saying_its_skills_still_load_and_read_only_limits_them -->
- With `sandbox_mode = "read-only"`, I still see the warning that Codex may load untrusted projects' skills. <!-- test_untrusted_project_skills.py::test_read_only_keeps_the_untrusted_skills_warning_without_repeating_the_sandbox_advice -->
- When I set `sandbox_mode = "read-only"` without `default_permissions`, the Markdown skills warning acknowledges my choice. <!-- test_untrusted_project_skills.py::test_read_only_keeps_the_untrusted_skills_warning_without_repeating_the_sandbox_advice -->
- When `default_permissions` conflicts with my read-only `sandbox_mode`, the Markdown skills warning recommends `--sandbox read-only`. <!-- test_untrusted_project_skills.py::test_conflicting_sandbox_settings_keep_the_command_line_option_for_that_file -->
- When `default_permissions` conflicts with my writable `sandbox_mode`, the Markdown skills warning explains the conflict and recommends `--sandbox read-only` without suggesting a `sandbox_mode` edit. <!-- test_untrusted_project_skills.py::test_writable_sandbox_conflicts_change_the_skills_advice_for_that_file -->
- When I mark the project trusted instead, I get no such item. <!-- test_untrusted_project_skills.py::test_a_trusted_project_gives_no_untrusted_skills_item -->

### Codex cached web search with full access
Tests: [test_web_search.py](../tests/understand_inspection_limits/test_web_search.py)

- `web_search = "cached"` with full access explains when Codex can switch to live search. <!-- test_web_search.py::test_full_access_explains_when_cached_search_can_go_live -->
- Cached search in a restricted sandbox, or another search mode with full access, shows my configured mode with no live-search note. <!-- test_web_search.py::test_other_search_and_sandbox_modes_keep_the_configured_preference -->
- Cached search in one file and full access in another get no live-search note. <!-- test_web_search.py::test_cached_search_and_full_access_in_separate_files_stay_independent -->

### Codex App settings left for me to check
Tests: [test_account_links.py](../tests/understand_inspection_limits/test_account_links.py), [test_apps_server_launch.py](../tests/understand_inspection_limits/test_apps_server_launch.py), [test_status.py](../tests/understand_inspection_limits/test_status.py)

- An App with a populated or malformed `links` map gets a gap withholding account identifiers. <!-- test_account_links.py::test_only_an_empty_account_map_clears_the_account_gap -->
- A `command` on the reserved `codex_apps` server gives no program finding. <!-- test_apps_server_launch.py::test_reserved_command_has_a_gap_only_for_launches_outside_a_session -->
- A header helper on the reserved `codex_apps` server is named under "Not checked". <!-- test_apps_server_launch.py::test_reserved_http_header_helper_is_named_for_review_without_disclosing_it -->
- "Not checked" names an App tool's AI reviewer and says policy can require human review. <!-- test_status.py::test_app_tool_ai_reviewer_is_named_and_explains_policy_limits -->
- An app set to automatic review is listed under "Not checked", while `user` stays clean. <!-- test_status.py::test_app_auto_reviewer_is_named_as_unchecked -->
- Removing only the App's reviewer leaves the `apps._default` reviewer under "Not checked". <!-- test_status.py::test_removing_an_app_reviewer_can_leave_the_default_reviewer_in_place -->

### Guidance for Codex inspection gaps
Tests: [test_codex_gap_guidance.py](../tests/understand_inspection_limits/test_codex_gap_guidance.py), [test_mcp_filter_gaps.py](../tests/understand_inspection_limits/test_mcp_filter_gaps.py)

- In Markdown and JSON I see one tool availability gap per MCP server with a malformed filter, with one shared repair in Markdown. <!-- test_mcp_filter_gaps.py::test_each_bad_filter_pair_names_its_server_once_with_one_shared_repair -->
- When I select two files, Markdown and JSON identify the source file for each server with a malformed tool filter. <!-- test_mcp_filter_gaps.py::test_grouped_filter_gaps_keep_servers_under_their_own_file -->
- When my server name is private, I see its table number in the Markdown and JSON tool filter gap while its name and malformed value stay hidden. <!-- test_mcp_filter_gaps.py::test_private_server_uses_table_number_and_filter_gap_clears_on_rescan -->
- When I fix the list and rescan, the server's tool filter gap clears in Markdown and JSON. <!-- test_mcp_filter_gaps.py::test_fixing_the_named_server_clears_the_gap_on_rescan -->
- I see a specific action for each inspection gap from the Codex settings reader. <!-- test_codex_gap_guidance.py::test_codex_reader_gaps_get_guidance -->
- When a system MCP requirement uses a regex matcher, the Markdown report names the server and tells me what to check with my administrator. <!-- test_codex_gap_guidance.py::test_regex_matcher_gap_names_the_server_and_gives_a_next_step -->

### Codex usage requests
Tests: [test_codex_usage.py](../tests/understand_inspection_limits/test_codex_usage.py)

- I see how to check my usage destination locally in Markdown and terminal output. <!-- test_codex_usage.py::test_usage_review_and_request_limits_are_private_in_each_format_even_for_wrong_types -->
- Even with a malformed value, I see the usage request and credential limits without the address in Markdown, terminal output, JSON and SARIF. <!-- test_codex_usage.py::test_usage_review_and_request_limits_are_private_in_each_format_even_for_wrong_types -->
- I see a usage gap only for a custom provider selected in the same file. <!-- test_codex_usage.py::test_only_local_custom_selection_counts_and_usage_alone_adds_no_model_finding -->
- When a custom provider ID uses a built-in authentication name, I still see the model gateway finding without a usage gap. <!-- test_codex_usage.py::test_builtin_auth_names_exclude_only_usage_for_a_custom_id -->
- When I set only a usage destination, I see no model gateway finding. <!-- test_codex_usage.py::test_only_local_custom_selection_counts_and_usage_alone_adds_no_model_finding -->
- When I select several files, I can locate a private provider by table position in its own snapshot. <!-- test_codex_usage.py::test_selected_snapshots_keep_private_positions_and_do_not_share_selection -->
- When I scan both agents, I see my home usage gap counted in the Codex report. <!-- test_codex_usage.py::test_combined_discovery_counts_home_usage_only_under_codex -->

### Codex gateway credential forwarding
Tests: [test_codex_forwarding.py](../tests/understand_inspection_limits/test_codex_forwarding.py)

- I see the requested separate OpenAI credential header under Not checked without its name. <!-- test_codex_forwarding.py::test_forwarding_is_a_private_gap_in_each_view_with_or_without_a_delivery_conflict -->
- When my file conflicts with forwarding, I see the authorization requirements for that provider. <!-- test_codex_forwarding.py::test_same_file_prerequisites_for_oauth_and_export_even_on_unselected_providers -->
- When I select project and profile files together, I see each forwarding gap tied to its own file. <!-- test_codex_forwarding.py::test_selected_project_and_profile_keep_dotted_and_subtable_routes_separate -->
- When I scan both agents, I see my home file's forwarding request once in the Codex gaps. <!-- test_codex_forwarding.py::test_discovery_puts_one_route_in_the_combined_codex_gaps -->
- When my provider name is withheld, I can locate its forwarding request by table position. <!-- test_codex_forwarding.py::test_private_provider_uses_a_position_and_gateway_delivery_alone_keeps_only_the_endpoint -->
- When my gateway uses its own header without forwarding, I see the model endpoint finding without a forwarding gap. <!-- test_codex_forwarding.py::test_private_provider_uses_a_position_and_gateway_delivery_alone_keeps_only_the_endpoint -->

### How much of a Codex file the report interpreted
Tests: [test_counts.py](../tests/understand_inspection_limits/test_counts.py)

- Three settings plus `[features]`, `[plugins."a@b"]` and `[tui]` count as 4 interpreted, 2 not checked. <!-- test_counts.py::test_counts_add_up_to_the_top_level_settings_in_the_file -->
- Adding `model` to that file raises only the interpreted count. <!-- test_counts.py::test_one_more_supported_setting_raises_only_the_interpreted_count -->
- Adding an unknown table raises only the not-recognized count. <!-- test_counts.py::test_one_unknown_table_raises_only_the_not_recognized_count -->
- An empty file shows zero counts and doesn't claim the report covers the whole file. <!-- test_counts.py::test_an_empty_file_reports_zero_counts_without_claiming_full_coverage -->
- With `{}` in my home `hooks.json`, I see zero settings in Markdown, plain text and JSON. <!-- test_counts.py::test_home_hooks_counts_include_empty_objects_and_exclude_failed_reads -->
- When my home `hooks.json` links to a file, I see counts for `config.toml` alone. <!-- test_counts.py::test_home_hooks_counts_include_empty_objects_and_exclude_failed_reads -->
- Selecting `hooks.json` with `{}` or just a description gives one file read in Markdown and plain text. <!-- test_counts.py::test_selected_hooks_without_programs_show_one_file_read_with_matching_counts -->
- With `{}` or just a description of `"NaN"`, `"Infinity"` or `"-Infinity"`, my selected `hooks.json` gives exit 0. <!-- test_counts.py::test_selected_hooks_without_programs_show_one_file_read_with_matching_counts -->
- Markdown, plain text and JSON count zero settings for `{}` and one interpreted setting for those quoted descriptions. <!-- test_counts.py::test_selected_hooks_without_programs_show_one_file_read_with_matching_counts -->
- Two selected files each get their own counts under their own label. <!-- test_counts.py::test_each_selected_file_gets_its_own_counts -->
- A server table Codex can't load, named by no "Not checked" item, counts as interpreted. <!-- test_counts.py::test_a_table_codex_cannot_load_counts_as_interpreted_when_no_not_checked_item_names_it -->
- A top-level setting named by a "Not checked" item without a finding on the setting itself counts as not checked. <!-- test_counts.py::test_each_setting_a_not_checked_item_names_counts_as_not_checked -->
- A workspace selector with a finding counts as interpreted in its file in Markdown, plain text and JSON. <!-- test_counts.py::test_a_finding_counts_its_setting_as_interpreted_in_its_own_file_and_keeps_the_gap -->
- I still see the profile inspection gap in all three formats. <!-- test_counts.py::test_a_finding_counts_its_setting_as_interpreted_in_its_own_file_and_keeps_the_gap -->
- An unresolved selector in a second file still counts as not checked in all three formats. <!-- test_counts.py::test_a_finding_counts_its_setting_as_interpreted_in_its_own_file_and_keeps_the_gap -->
- My environment policy counts as interpreted when a finding names it and a gap covers part of it. <!-- test_counts.py::test_an_environment_inheritance_finding_counts_its_partially_checked_policy_as_interpreted -->
- `[windows]` counts as not checked with `sandbox = "elevated"` and a `:root` deny read limit; unelevated or without a read limit, it counts as not recognized. <!-- test_counts.py::test_windows_counts_as_not_checked_only_when_the_windows_read_limit_item_names_it -->
- Markdown, plain and JSON output show the same counts. <!-- test_counts.py::test_markdown_plain_and_json_show_the_same_counts -->
- An unknown setting is counted without showing its name or value. <!-- test_counts.py::test_counting_an_unknown_setting_withholds_its_name_and_value -->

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

### Keychain reads
Tests: [test_keychain.py](../tests/see_where_commands_reach_credentials/test_keychain.py)

- I see the Keychain warning at the Bash approval that covers a read. <!-- test_keychain.py::test_direct_reads_and_wider_approvals_warn_at_their_positions -->
- When an ask or deny rule covers the approved reads, I see no Keychain warning for that approval. <!-- test_keychain.py::test_ask_and_deny_leave_only_uncovered_reads -->
- When a project ask rule covers my user approval, I see its Keychain warning when I select the files separately and no warning for it in discovery. <!-- test_keychain.py::test_discovery_combines_rules_and_managed_policy_but_selected_files_stand_alone -->
- For a managed Keychain approval, I see a request to have my administrator change the rule without an offer to edit it through Claude Code. <!-- test_keychain.py::test_managed_keychain_changes_go_to_the_administrator -->

### Credential files readable in legacy Codex sandbox modes
Tests: [test_codex_legacy_reads.py](../tests/see_where_commands_reach_credentials/test_codex_legacy_reads.py)

- In Markdown and the structured report, I see the credential-read warning at my legacy `read-only` or `workspace-write` setting, with a link to filesystem denies. <!-- test_codex_legacy_reads.py::test_explicit_legacy_modes_warn_at_the_setting_and_link_to_read_denies -->
- I see no legacy warning if I omit the mode or select a named profile. <!-- test_codex_legacy_reads.py::test_unset_and_selected_profile_modes_leave_the_legacy_warning_out -->
- Selected profiles stay under Not checked even when I get a separate warning for permitted credential reads. <!-- test_codex_legacy_reads.py::test_unset_and_selected_profile_modes_leave_the_legacy_warning_out -->
- With `danger-full-access` set, I still see the warning that the sandbox is off. <!-- test_codex_legacy_reads.py::test_full_access_still_warns_that_the_sandbox_is_off -->

### Credential files readable in Codex permission profiles
Tests: [test_codex_profile_reads.py](../tests/see_where_commands_reach_credentials/test_codex_profile_reads.py)

- With `:workspace` or `:read-only` selected, I see a profile credential-read warning naming SSH and AWS directories in Markdown and JSON. <!-- test_codex_profile_reads.py::test_builtin_profiles_warn_about_both_credential_directories -->
- When I deny SSH reads, the warning names AWS, and denying both clears the warning. <!-- test_codex_profile_reads.py::test_denying_each_directory_takes_it_out_of_the_warning -->
- When my child profile extends `:workspace` and denies SSH reads, the warning still names my AWS directory. <!-- test_codex_profile_reads.py::test_a_child_deny_preserves_root_reads_from_the_builtin -->
- When I deny one file in my SSH directory, the warning still names the directory. <!-- test_codex_profile_reads.py::test_partial_denies_still_leave_the_directory_readable -->
- With minimal reads and workspace writes, I see no profile credential-read warning. <!-- test_codex_profile_reads.py::test_minimal_and_workspace_only_access_gives_no_warning -->
- With a glob or absolute-path deny, I see both credential directories under Not checked without a credential-read warning. <!-- test_codex_profile_reads.py::test_unchecked_absolute_and_glob_denies_keep_the_gap_without_the_warning -->
- When I deny home reads and reopen my SSH directory, the warning names SSH. <!-- test_codex_profile_reads.py::test_home_denies_inherit_and_specific_reads_reopen_a_directory -->
- When scoped and direct rules disagree on my SSH directory, a deny keeps it out of the warning. <!-- test_codex_profile_reads.py::test_scoped_and_direct_entries_at_the_same_path_honor_deny_before_write_or_read -->
- When I follow the built-in profile advice, the profile credential-read warning clears and Not checked still names the unread settings. <!-- test_codex_profile_reads.py::test_following_the_builtin_profile_advice_clears_the_warning -->

### Showing the credential names a command received with `--check-env`
Tests: [test_environment.py](../tests/see_where_commands_reach_credentials/test_environment.py)

- Choosing `Show matching names` lists each recognized name with its service, without reading values. <!-- test_environment.py::test_only_names_are_compared_and_each_match_names_the_service -->
- In the usage guide's known-names table, I see each known name `Show matching names` recognizes, with its service. <!-- test_environment.py::test_usage_guide_lists_the_known_names_and_their_services -->
- When I set `GEMINI_API_KEY`, `GOOGLE_API_KEY` or `AWS_SECRET_ACCESS_KEY` and choose `Show matching names`, I see the name with its service (Gemini API for the first two, AWS for the third). <!-- test_environment.py::test_gemini_and_aws_key_names_are_listed_with_the_service_their_docs_name -->
- I set `ANTHROPIC_AUTH_TOKEN`, choose `Show matching names`, and see the name identified as Anthropic access. <!-- test_environment.py::test_check_env_lists_anthropic_auth_token_without_reading_its_value -->
- Until I choose `Show matching names`, prefixed names stay hidden. <!-- test_environment.py::test_check_env_reveals_only_safe_prefixed_credential_names_after_consent -->
- The check lists safe underscore-prefixed names with their services after consent, leaves values unread and hides unsafe or partial matches. <!-- test_environment.py::test_check_env_reveals_only_safe_prefixed_credential_names_after_consent -->
- An empty answer, `no` or `yes` keeps names and values out of the output. <!-- test_environment.py::test_names_are_withheld_until_the_recipient_notice_and_exact_choice -->
- Each of two commands shows only the credential names it received. <!-- test_environment.py::test_two_processes_report_only_the_names_each_received -->
- With only unlisted names, I'm told credentials under other names would go undetected. <!-- test_environment.py::test_unlisted_names_give_the_limit_of_a_zero_match -->
- If I redirect input or output or add a report option, I get a `--check-env` error, exit 1 and empty standard output. <!-- test_environment.py::test_redirected_streams_and_report_options_cannot_reveal_names -->
- A report printed, saved or exported after revealing names holds none of my variables. <!-- test_environment.py::test_revealing_then_saving_and_exporting_keeps_the_inventory_private -->

### Credential names Claude Code commands may inherit at startup
Tests: [test_environment.py](../tests/see_where_commands_reach_credentials/test_environment.py)

- With no `env` in a readable settings file, JSON scope and the full scope guide each cite I36 and remind me once to check inherited keys with `--check-env` in the intended session. <!-- test_environment.py::test_claude_report_points_to_private_check_without_inspecting_credential_names -->
- Adding a credential to the scanner's environment leaves that Markdown report unchanged. <!-- test_environment.py::test_claude_report_points_to_private_check_without_inspecting_credential_names -->

### Codex environment variables passed to commands
Tests: [test_codex_environment_risks.py](../tests/see_where_commands_reach_credentials/test_codex_environment_risks.py), [test_what_to_do.py](../tests/see_where_commands_reach_credentials/test_what_to_do.py)

- I see whether Codex passes variables by default or by configuration and how a command could use `GITHUB_TOKEN` to read private repositories the token can access. <!-- test_codex_environment_risks.py::test_each_file_names_the_source_of_inheritance_in_the_overview_and_finding -->
- The warning's last step tells me to rerun with only `--check-env` in my Codex session. <!-- test_what_to_do.py::test_environment_warning_offers_the_private_check_in_the_selected_session -->
- The usage guide's manual command prints variable names only, even for multi-line values. <!-- test_what_to_do.py::test_environment_check_lists_variable_names_without_values -->
- Policy fields stay-safe doesn't read get a note that the final environment is unchecked. <!-- test_codex_environment_risks.py::test_extra_fields_preserve_the_starting_policy_and_leave_the_final_environment_unknown -->

### Command environment findings for selected Codex project files
Tests: [test_codex_project_inheritance.py](../tests/see_where_commands_reach_credentials/test_codex_project_inheritance.py)

- If my selected workspace config omits `inherit`, I get no inheritance warning or advice to change it. <!-- test_codex_project_inheritance.py::test_selected_project_warns_about_its_server_and_only_explicit_all_inheritance -->
- I still see the project's MCP server finding and inspection gaps. <!-- test_codex_project_inheritance.py::test_selected_project_warns_about_its_server_and_only_explicit_all_inheritance -->
- Setting `inherit = "all"` in that project gives me the explicit inheritance warning. <!-- test_codex_project_inheritance.py::test_selected_project_warns_about_its_server_and_only_explicit_all_inheritance -->
- I see the default warning without a config or when the selected file's workspace role is uncertain, including a user config sharing the workspace's `.codex` folder. <!-- test_codex_project_inheritance.py::test_other_codex_configs_keep_default_inheritance_and_each_file_keeps_its_own_result -->
- When I select both files, the default warning follows the user config in either order. <!-- test_codex_project_inheritance.py::test_other_codex_configs_keep_default_inheritance_and_each_file_keeps_its_own_result -->

### Codex server headers to review before sharing settings
Tests: [test_headers.py](../tests/see_where_commands_reach_credentials/test_headers.py)

- With `http_headers` set, a default run offers `--check-header-credentials` under Not checked. <!-- test_headers.py::test_default_warning_offers_the_local_check -->
- With that check on, I see how to move an `Authorization` bearer token to `bearer_token_env_var` and revoke the exposed token. <!-- test_headers.py::test_bearer_finding_explains_moving_and_replacing_the_token -->
- `Accept` set to `custom-format` or `Other` set to `application/json` gets a note naming the entry. <!-- test_headers.py::test_only_the_known_accept_value_clears_review -->
- I get a finding for a complete `Authorization` bearer value even with mixed header and scheme casing. <!-- test_headers.py::test_only_authorization_with_a_complete_bearer_value_is_a_finding -->
- With bearer tokens under `Authorization` and `authorization`, the finding lists both entries to remove. <!-- test_headers.py::test_case_variant_bearers_identify_every_entry_to_remove -->
- With two files of mixed headers, each header to check names its entry and file. <!-- test_headers.py::test_mixed_tables_keep_positions_snapshots_and_other_results -->
- Tokens on a disabled server or in a command server's `env` get no bearer finding. <!-- test_headers.py::test_opt_in_keeps_disabled_servers_and_stdio_outside_the_header_check -->

### Saved Codex approvals that may contain credentials
Tests: [test_saved_credentials.py](../tests/see_where_commands_reach_credentials/test_saved_credentials.py)

- I see the warning on the literal credential's line, not on lines using `$VAR`, `${VAR}` or `%VAR%`. <!-- test_saved_credentials.py::test_only_rules_with_a_literal_credential_are_flagged_on_their_own_lines -->
- With `mysql -p` or `curl -u`, only a literal password gets the warning. <!-- test_saved_credentials.py::test_mysql_and_curl_password_options_require_a_literal_in_the_right_command -->
- A flagged approval's line and possible credential come first, before what can override it. <!-- test_saved_credentials.py::test_credential_headline_comes_first_and_keeps_qualifications_in_each_report -->
- Every format names the flagged lines without showing their command or value. <!-- test_saved_credentials.py::test_reports_identify_the_matching_line_without_disclosing_its_command_or_value -->
- Similar words such as `--password-file`, `TOKENIZER=` or `X-Authorization` get no credential warning. <!-- test_saved_credentials.py::test_nearby_words_are_not_treated_as_literal_credentials -->
- A `grep` pattern or `curl` user agent like `--password` or `-u` gets no warning. <!-- test_saved_credentials.py::test_an_option_name_given_as_another_options_value_is_not_a_password -->
- Changing the saved password to a variable reference keeps the saved approval visible, with no credential warning or claim that the file is secret-free. <!-- test_saved_credentials.py::test_unrecognized_values_leave_the_ordinary_saved_approval_visible -->

### Saved Codex approvals that store a whole shell command
Tests: [test_saved_credentials.py](../tests/see_where_commands_reach_credentials/test_saved_credentials.py)

- `["/bin/bash", "-lc", "<command>"]` gets a note that any secrets in it are in plain text. <!-- test_saved_credentials.py::test_a_saved_whole_shell_command_says_secrets_in_it_are_in_the_file_and_how_to_remove_them -->
- Prefixes like `bash -c` alone, or `fish -c make`, get no whole-command note. <!-- test_saved_credentials.py::test_only_a_shell_with_c_or_lc_and_one_command_string_counts_as_a_whole_shell_command -->
- An empty or spaces-only command string gets no whole-command note. <!-- test_saved_credentials.py::test_an_empty_or_spaces_only_command_string_gets_no_whole_command_note -->

### Claude Code file rules covering credential locations
Tests: [test_file_allows.py](../tests/see_where_commands_reach_credentials/test_file_allows.py)

- Supported file rules show the tool and credential location in the settings catalog. <!-- test_file_allows.py::test_supported_paths_keep_only_tool_and_location_in_the_catalog -->
- In Markdown, JSON and SARIF I see numbered grants without path arguments, with one shared fix in Markdown. <!-- test_file_allows.py::test_numbered_grants_share_one_fix_and_withhold_paths -->
- Removing those grants clears the finding on rescan. <!-- test_file_allows.py::test_the_same_file_clears_after_removing_the_grants -->
- In discovery, I see project grants together under command permissions and file access, with one explanation of exact-folder trust. <!-- test_file_allows.py::test_mixed_project_keeps_one_file_fix_and_one_trust_explanation -->
- A matching ask or deny takes the covered grant out of the catalog. <!-- test_file_allows.py::test_a_matching_block_removes_only_its_own_grant_from_the_catalog -->
- A narrower `.env` block leaves the broader grant visible. <!-- test_file_allows.py::test_env_block_must_cover_the_grants_anchor_and_depth -->
- A Read ask leaves the Edit and Write grants on SSH visible. <!-- test_file_allows.py::test_read_ask_leaves_edit_and_write_grants -->
- A partial block leaves the uncovered SSH finding. <!-- test_file_allows.py::test_only_the_uncovered_location_survives_a_partial_block -->
- An Edit rule can cover a bare Write allowance, while a path-specific Write allowance gives no finding. <!-- test_file_allows.py::test_edit_rules_cover_write_but_path_specific_write_rules_do_not_match -->
- A user Read deny covers project edits in discovery and leaves a separately selected snapshot alone. <!-- test_file_allows.py::test_a_user_read_deny_covers_project_edits_only_in_discovery -->
- An unresolved allow or ask names its position under Not checked. <!-- test_file_allows.py::test_unresolved_file_rules_keep_their_positions -->
- Without a known version, the Write finding names the Read deny version condition. <!-- test_file_allows.py::test_unknown_write_version_keeps_the_grant_and_names_the_read_deny -->
- With a native launcher, a matching Read deny removes SSH from the Write finding at 2.1.228. <!-- test_file_allows.py::test_native_release_resolves_the_read_deny_for_write -->

### Credentials in Claude Code's `env` setting
Tests: [test_env_credentials.py](../tests/see_where_commands_reach_credentials/test_env_credentials.py)

- `ANTHROPIC_API_KEY` or `DATABASE_URL` in `env` warns that every command Claude runs gets it. <!-- test_env_credentials.py::test_credential_names_in_env_warn_in_all_five_formats_without_their_values -->
- When I put `ANTHROPIC_AUTH_TOKEN` in `env`, the warning names it without showing its value. <!-- test_env_credentials.py::test_anthropic_auth_token_warns_in_all_formats_without_its_value -->
- When I turn on the scrub with `ANTHROPIC_AUTH_TOKEN` in `env`, the warning says the scrub removes it only when it recognizes it. <!-- test_env_credentials.py::test_scrub_removes_anthropic_auth_token_only_when_recognized -->
- With only recognized names, `env` is no longer listed under Not checked. <!-- test_env_credentials.py::test_only_recognized_names_give_the_finding_and_take_env_off_not_checked -->
- Unrecognized names such as `DISABLE_AUTO_COMPACT` give no finding and keep `env` under Not checked. <!-- test_env_credentials.py::test_unrecognized_names_give_no_finding_keep_env_not_checked_and_stay_private -->
- Moving the key out of `env` and scanning again clears the warning. <!-- test_env_credentials.py::test_my_story_moving_the_key_out_clears_the_warning -->
- With `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` set to `"1"`, I still see the storage warning and removal advice, plus a note that GitHub tokens and proxy settings remain. <!-- test_env_credentials.py::test_scrub_on_says_what_it_removes_and_leaves -->
- With `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` on, the finding says it leaves configured GitHub tokens in place. <!-- test_env_credentials.py::test_github_tokens_reach_commands_with_the_scrub_on_or_off -->
- With the scrub on, the finding says it removes `ANTHROPIC_API_KEY` from subprocesses. <!-- test_env_credentials.py::test_with_the_scrub_on_anthropic_api_key_is_removed_from_subprocesses -->
- I see `GEMINI_API_KEY`, `GOOGLE_API_KEY` or `AWS_SECRET_ACCESS_KEY` named in the warning and `env` cleared from Not checked. <!-- test_env_credentials.py::test_gemini_and_aws_key_names_in_env_warn_and_take_env_off_not_checked -->
- With the scrub on, the finding says it removes `AWS_SECRET_ACCESS_KEY` from subprocesses. <!-- test_env_credentials.py::test_with_the_scrub_on_aws_secret_access_key_is_removed_from_subprocesses -->
- With the scrub on and just `ANTHROPIC_API_KEY` or `AWS_SECRET_ACCESS_KEY`, I see a storage warning without a claim that commands inherit the key. <!-- test_env_credentials.py::test_scrubbed_keys_are_not_reported_as_reaching_commands -->
- I turn the scrub on with `GEMINI_API_KEY` or `GOOGLE_API_KEY` in `env`, and the finding says the scrub removes it only when it recognizes it. <!-- test_env_credentials.py::test_with_the_scrub_on_gemini_names_are_removed_only_when_recognized -->
- For unrecognized names I get a separate Not checked note limiting `env` checks to recognized credentials, with no unrecognized names in the reports or `env` in the generic unread list. <!-- test_env_credentials.py::test_other_names_get_their_own_env_item_that_names_none_of_them -->
- For `database_url`, I see that spelling in the finding and no `env` gap. <!-- test_env_credentials.py::test_credential_names_in_another_case_warn_by_the_name_as_written -->
- With the scrub on, I see that it removes `anthropic_api_key` only when recognized. <!-- test_env_credentials.py::test_the_scrub_classifies_names_and_its_switch_by_exact_spelling -->
- A lowercase `claude_code_subprocess_env_scrub` switch gives me no indication that the scrub is on. <!-- test_env_credentials.py::test_the_scrub_classifies_names_and_its_switch_by_exact_spelling -->
- I put `DATABASE_URL` in `env` and scan a Codex config, and both environment findings say a user reported the dropped production tables. <!-- test_env_credentials.py::test_both_database_incident_sentences_say_a_user_reported_them -->
- Even with the scrub on, Markdown, JSON and SARIF name the credentials Claude can expose by reading the settings file and withhold their values. <!-- test_env_credentials.py::test_env_storage_warning_and_advice_in_shareable_reports -->
- Removing the keys as advised clears the warning on rescan and leaves no helper finding. <!-- test_env_credentials.py::test_env_storage_warning_and_advice_in_shareable_reports -->
- If Claude Code may ignore the file, the finding still warns about stored credentials and makes command inheritance conditional on the file loading. <!-- test_env_credentials.py::test_env_storage_warning_survives_when_command_inheritance_is_uncertain -->

### Possible credentials in Claude Code Bash approvals
Tests: [test_approvals.py](../tests/see_where_commands_reach_credentials/test_approvals.py)

- Replacing a literal credential with a variable reference keeps the approval and clears its warning. <!-- test_approvals.py::test_each_literal_warns_and_its_variable_reference_leaves_the_approval_visible -->
- A port number or similar argument gets only the ordinary approval finding. <!-- test_approvals.py::test_similar_commands_without_a_stored_credential_keep_only_their_approval -->
- A credential in an approval ending in `:*` warns like one ending in ` *`. <!-- test_approvals.py::test_a_trailing_colon_wildcard_warns_like_a_space_wildcard -->
- No report format shows the stored value of a `:*` approval holding a credential. <!-- test_approvals.py::test_every_format_keeps_a_colon_wildcard_value_out_and_never_asks_an_agent_to_show_the_rule -->
- Every format identifies the flagged approval by position, without its command or value. <!-- test_approvals.py::test_each_output_locates_the_rule_and_keeps_its_private_contents_out -->
- Even when `ask` or `deny` also lists it, the warning gives the approval's `allow` position. <!-- test_approvals.py::test_warning_tracks_its_original_list_position_even_with_competing_rules -->
- A project's local settings file gets its Bash credential warning once I select it. <!-- test_approvals.py::test_discovery_warns_for_files_read_and_selecting_the_local_file_checks_its_approvals -->

### Claude Code commands that can read or change files outside the sandbox
Tests: [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py)

- I see how a shell-built path like `cat .en?` can evade a selected file's `Read` denies, whose text stays out of Markdown, JSON and SARIF. <!-- test_claude_unsandboxed_reads.py::test_each_selected_file_supplies_its_own_credential_read_evidence -->
- Auto mode commands without the sandbox can read `~/.ssh`, `~/.aws` and `.env` files. <!-- test_claude_unsandboxed_reads.py::test_auto_mode_with_the_sandbox_off_says_commands_can_read_credentials_and_names_the_fix -->
- When several findings share mode and sandbox conditions, the Markdown report states them once. <!-- test_claude_unsandboxed_reads.py::test_selected_reports_state_shared_mode_and_sandbox_conditions_once -->
- In auto mode with the sandbox off or retries outside it allowed, I see the signed-in tool warning with GitHub's `gh`, a logout reminder and the `deletion-bbde1a` citation in Markdown, JSON and SARIF. <!-- test_claude_unsandboxed_reads.py::test_unsandboxed_bash_warns_about_signed_in_tools_and_cites_the_railway_deletion -->
- Commands outside the sandbox can also delete or change any file my account can. <!-- test_claude_unsandboxed_reads.py::test_commands_outside_the_sandbox_can_delete_or_change_files_anywhere_my_account_can -->
- User mode `default`, a project's `bypassPermissions`, or denying all `Bash` gives no credential-read finding. <!-- test_claude_unsandboxed_reads.py::test_a_user_mode_a_project_bypass_or_a_whole_bash_deny_gives_no_finding -->
- Turning the sandbox on with `sandbox.allowUnsandboxedCommands` set to `false` clears the credential-read finding. <!-- test_claude_unsandboxed_reads.py::test_only_a_sandbox_that_is_on_with_the_retry_off_clears_the_finding -->
- If the project sets `sandbox.allowUnsandboxedCommands` to `true` against my `false`, I still get the finding, with a note that my setting wins from 2.1.285. <!-- test_claude_unsandboxed_reads.py::test_a_project_retry_that_older_versions_let_win_keeps_the_finding_for_those_versions -->
- In auto mode with the sandbox off, Markdown, JSON and SARIF omit my `Read(**/.env)` and `Read(~/.ssh/**)` rules. <!-- test_claude_unsandboxed_reads.py::test_no_output_format_shows_configured_rule_text -->
- The `unsandboxed_reads` docs say the rule covers writes and list the delete incidents. <!-- test_claude_unsandboxed_reads.py::test_the_rule_docs_list_the_delete_incidents_and_pin_where_the_sandbox_limits_writes -->
- On native Windows, Markdown, JSON and SARIF tell me to run Claude Code in WSL2 for sandboxing and warn that `sandbox.failIfUnavailable = true` blocks native startup. <!-- test_claude_unsandboxed_reads.py::test_on_native_windows_the_finding_says_the_sandbox_needs_wsl2_in_every_format -->
- The native Windows finding omits links to the Claude Code docs mirror, and JSON advice starts with "In WSL2," followed by the sandbox setting. <!-- test_claude_unsandboxed_reads.py::test_on_native_windows_the_finding_says_the_sandbox_needs_wsl2_in_every_format -->
- On macOS and Linux I see WSL2 in the Markdown finding and the warning above the settings block, but nowhere in JSON or SARIF. <!-- test_claude_unsandboxed_reads.py::test_on_macos_and_linux_only_markdown_advice_mentions_wsl2 -->
- On macOS or Linux, the fix names `sandbox.enabled`, `permissions.deny`, `allowUnsandboxedCommands` and `failIfUnavailable`. <!-- test_claude_unsandboxed_reads.py::test_on_macos_and_linux_only_markdown_advice_mentions_wsl2 -->

### Which Claude Code permission modes get the credential-read finding
Tests: [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py)

- With no mode set, the finding says my sessions start in auto mode. <!-- test_claude_unsandboxed_reads.py::test_no_mode_set_gives_the_finding_conditioned_on_the_built_in_auto_default -->
- A project's `auto` or a missing user settings file gives the built-in auto mode finding. <!-- test_claude_unsandboxed_reads.py::test_a_project_auto_or_a_missing_user_file_gives_the_built_in_mode_finding -->
- Without a user mode, project mode `plan` warns that VS Code sessions start in auto. <!-- test_claude_unsandboxed_reads.py::test_another_project_mode_without_a_user_mode_names_vs_code_sessions -->
- `bypassPermissions` mode gets this finding beside the bypass finding. <!-- test_claude_unsandboxed_reads.py::test_bypass_mode_gets_the_finding_beside_the_bypass_finding -->
- With one `auto` file and one `bypassPermissions` file selected, each keeps its own findings. <!-- test_claude_unsandboxed_reads.py::test_selected_explicit_modes_keep_their_findings -->
- Where the report describes the built-in auto starting mode, I see it and its `default` exceptions once in discovery and once per file I select with `--config`, in setup for an omitted mode, under Not checked for a missing file or in the relevant finding. <!-- test_claude_unsandboxed_reads.py::test_the_starting_mode_is_stated_once_where_the_finding_relies_on_the_built_in_auto_mode -->
- When discovery reads a user settings file that omits `permissions.defaultMode`, SARIF states the built-in starting mode and its exceptions once in a notification. <!-- test_claude_unsandboxed_reads.py::test_discovery_states_the_built_in_starting_mode_once_in_sarif -->
- With or without an empty user file, I still see three conditional findings. <!-- test_claude_unsandboxed_reads.py::test_restating_the_starting_mode_keeps_counts_and_exit_status -->

### Selected Claude Code settings files without a permission mode
Tests: [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py)

- I can follow the finding to the step that turns on `sandbox.enabled`. <!-- test_claude_unsandboxed_reads.py::test_a_selected_file_without_a_mode_explains_its_credential_read_risk -->
- Setup says the file can't establish my starting mode, and the finding's Check tells me which sessions can start in auto. <!-- test_claude_unsandboxed_reads.py::test_a_selected_file_without_a_mode_explains_its_credential_read_risk -->
- In SARIF I see one note per selected file saying it cannot establish my starting mode. <!-- test_claude_unsandboxed_reads.py::test_a_selected_file_without_a_mode_explains_the_starting_mode_limit_in_sarif -->
- When I select two files, Markdown, JSON and SARIF name the file behind the warning that auto mode Bash commands can read my credential files. <!-- test_claude_unsandboxed_reads.py::test_each_selected_file_supplies_its_own_credential_read_evidence -->

### Claude Code settings that leave the mode or sandbox uncertain
Tests: [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py)

- A selected file with an invalid `defaultMode` or `sandbox` setting reports a gap. <!-- test_claude_unsandboxed_reads.py::test_selected_files_keep_their_safeguards -->
- Invalid sandbox or mode values, an unparseable file, or `.claude/settings.local.json` give no credential-read finding. <!-- test_claude_unsandboxed_reads.py::test_an_uncertain_sandbox_gives_no_finding -->
- With `disableAutoMode` set to `disable`, I get no auto mode findings. <!-- test_claude_unsandboxed_reads.py::test_disable_auto_mode_leaves_auto_findings_unchecked_but_keeps_the_bypass_finding -->

### Changing Codex helper programs and header tokens
Tests: [test_keep_or_change.py](../tests/see_where_commands_reach_credentials/test_keep_or_change.py)

- Disabling a server leaves the finding for my notification that starts the same program. <!-- test_keep_or_change.py::test_disabling_the_server_leaves_a_notification_that_starts_the_same_program -->
- A server with `environment_id` set tells me to find which machine runs it. <!-- test_keep_or_change.py::test_a_server_in_an_unknown_environment_directs_the_check_to_its_actual_host -->
- The advice says removing `http_headers_helper` keeps the server enabled, but it may stop authenticating. <!-- test_keep_or_change.py::test_http_header_helper_advice_distinguishes_authentication_from_disabling_tools -->
- I see when a header helper requests extra host variables (names withheld) and how to remove both the command and its nonempty variable list. <!-- test_keep_or_change.py::test_header_helper_requests_host_variables_and_both_keys_are_removed_together -->
- Findings say whether a helper's path is inside the Codex app bundle, without showing it. <!-- test_keep_or_change.py::test_helper_location_does_not_identify_its_purpose_or_publisher -->
- Turning off one of two helpers clears only that helper's findings. <!-- test_keep_or_change.py::test_removing_the_notification_or_disabling_the_server_affects_only_that_helper -->
- The bearer token finding notes that moving it doesn't revoke it or erase earlier copies. <!-- test_keep_or_change.py::test_moving_a_bearer_token_protects_future_copies_without_revoking_it -->

### Codex credential commands left unchecked
Tests: [test_status.py](../tests/see_where_commands_reach_credentials/test_status.py)

- AWS `credential_export` and `auth_refresh` commands each appear under Not checked. <!-- test_status.py::test_aws_credentials_name_each_unchecked_command -->
- A gateway `credential_export` command or `otel.headers_helper` appears under Not checked. <!-- test_status.py::test_gateway_and_otel_helpers_name_unchecked_commands -->

## [see_what_claude_code_does_without_asking] I see what Claude Code can do without asking me, including in auto mode.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_what_claude_code_does_without_asking/](../tests/see_what_claude_code_does_without_asking/)

### Accept Edits
Tests: [test_accept_edits.py](../tests/see_what_claude_code_does_without_asking/test_accept_edits.py)

- For locally configured Accept Edits I see how to review edits after a reply or CLI plan in Markdown, terminal, JSON and SARIF. <!-- test_accept_edits.py::test_only_accept_edits_warns_about_edits_after_a_reply_and_names_manual_review -->
- Cloud scans keep the configured Accept Edits mode without the desktop Manual recommendation. <!-- test_accept_edits.py::test_cloud_keeps_configured_accept_edits_without_the_desktop_fix -->
- The project finding names the VS Code limit. <!-- test_accept_edits.py::test_project_accept_edits_is_qualified_for_vs_code -->
- For managed Accept Edits the advice points to the administrator. <!-- test_accept_edits.py::test_managed_accept_edits_points_to_the_administrator -->

### Claude Code approvals that work together
Tests: [test_sharing_steps.py](../tests/see_what_claude_code_does_without_asking/test_sharing_steps.py), [test_interpreter_sharing.py](../tests/see_what_claude_code_does_without_asking/test_interpreter_sharing.py)

- With WebFetch and a dropped interpreter approval, I see that a script could still push outside Auto even before I add publish prompts. <!-- test_interpreter_sharing.py::test_restored_script_reminder_is_independent_of_publish_prompts -->
- When Auto drops my interpreter approval, the sharing path leaves out its script step. <!-- test_interpreter_sharing.py::test_auto_sharing_path_excludes_the_dropped_script_step -->
- Outside auto mode I see how a wildcard interpreter approval alone could let a hijacked agent share through my account. <!-- test_interpreter_sharing.py::test_wildcard_interpreters_open_sharing_outside_auto -->
- In the combined report I can find the interpreter rule to narrow. <!-- test_interpreter_sharing.py::test_combined_reports_locate_the_interpreter_and_explain_narrowing -->
- I see the sharing warning for an unrestricted interpreter even with the sandbox on, unless an ask or deny covers it. <!-- test_interpreter_sharing.py::test_only_unblocked_unrestricted_approvals_count_even_in_the_sandbox -->
- I can check a local interpreter approval separately from the restrictions in my discovered settings. <!-- test_interpreter_sharing.py::test_discovery_applies_policy_and_selected_files_stay_independent -->
- I see when auto mode drops my interpreter approval and when Claude Code restores it. <!-- test_interpreter_sharing.py::test_auto_drops_and_restores_the_interpreter_in_combined_reports -->
- I can tell which interpreter approval auto mode drops even when it shares a finding with other rules. <!-- test_interpreter_sharing.py::test_auto_drops_interpreters_in_grouped_and_sharing_summaries -->
- I see the mode that applies to the interpreter approval in each settings snapshot. <!-- test_interpreter_sharing.py::test_interpreter_wording_follows_discovery_and_selected_modes -->
- A recognized GitHub MCP write joins my sharing path once unless an ask or deny covers it. <!-- test_sharing_steps.py::test_github_writes_join_the_path_once_and_respect_blocks -->
- When the scan cannot identify a possible MCP write, it asks me to check the missing step. <!-- test_sharing_steps.py::test_unverified_github_write_qualifies_the_missing_step -->
- An ask or deny that covers a step breaks the path while a narrower push rule leaves broader access visible. <!-- test_sharing_steps.py::test_matching_rules_break_only_the_covered_steps -->
- An unrestricted package install counts as a way in while a lockfile install does not. <!-- test_sharing_steps.py::test_matching_rules_break_only_the_covered_steps -->
- I see when a direct sharing approval is the missing step. <!-- test_sharing_steps.py::test_matching_rules_break_only_the_covered_steps -->
- Discovery combines user and project approvals subject to managed restrictions. <!-- test_sharing_steps.py::test_discovery_managed_policy_and_selected_snapshots -->
- Selected files stay independent and a private file can show its own path. <!-- test_sharing_steps.py::test_discovery_managed_policy_and_selected_snapshots -->
- An unrelated managed approval adds no finding or inspection gap. <!-- test_sharing_steps.py::test_managed_approvals_only_supplement_a_recognized_path -->
- Managed sharing approvals can complete a path and direct me to my administrator. <!-- test_sharing_steps.py::test_managed_approvals_only_supplement_a_recognized_path -->
- An ask or deny on tool-wide file changes or unrestricted installs breaks the path. <!-- test_sharing_steps.py::test_edit_and_install_blocks_remove_the_path -->
- For npm, pnpm, Yarn and Twine I see the publishing prompt for the recognized command. <!-- test_sharing_steps.py::test_each_publishing_rule_opens_and_closes_direct_sharing -->

### Claude Code session start-up flags
Tests: [test_startup_flags.py](../tests/see_what_claude_code_does_without_asking/test_startup_flags.py)

- When I remove the flag and rescan, the session section disappears. <!-- test_startup_flags.py::test_removing_the_flag_clears_the_session_section_on_rescan -->
- When my Claude Code launch requests permission bypass or makes it available, I see a finding that names the option and tells me to restart without it. <!-- test_startup_flags.py::test_session_launch_reports_flags_with_what_to_do -->
- When my launch selects the default mode, I see that mode without a start-up bypass finding. <!-- test_startup_flags.py::test_manual_mode_is_visible_without_a_bypass_finding -->
- When I scan in a local or hosted session without a user settings file, discovery still reports the bypass flag. <!-- test_startup_flags.py::test_discovery_checks_startup_when_there_are_no_settings_in_local_or_hosted_session -->
- When I run from a plain terminal, the report says the start-up flags were out of view and gives no start-up finding. <!-- test_startup_flags.py::test_plain_terminal_explains_why_startup_flags_are_missing_without_a_finding -->
- When a Claude Code session is indicated but its process is unavailable, I see a start-up gap and the scan exits 2. <!-- test_startup_flags.py::test_unavailable_process_makes_the_scan_incomplete -->
- When the session marker is set but no Claude Code process is present, the gap explains why the marker can appear in an IDE terminal. <!-- test_startup_flags.py::test_marked_terminal_without_a_claude_process_explains_the_marker -->
- When my launch selects an unrecognized mode, I see a start-up mode gap and the scan exits 2. <!-- test_startup_flags.py::test_unrecognized_starting_mode_gives_an_inspection_gap -->
- When I select a settings file, I see that the report leaves launch flags unchecked. <!-- test_startup_flags.py::test_selected_settings_snapshot_leaves_startup_unchecked -->
- When discovery shows a launch finding, the report summarizes which launch options and mode changes it cannot see. The JSON scope and full scope guide explain the limits in full. <!-- test_startup_flags.py::test_session_launch_reports_flags_with_what_to_do -->
- When I include a private argument, option name and unrecognized mode on the launch command, Markdown, JSON, SARIF and the saved page withhold them. <!-- test_startup_flags.py::test_command_line_details_stay_out_of_markdown_json_saved_report_and_sarif -->

### Claude Code permission mode during a Bash scan on Linux (tested with Claude Code 2.1.357)
Tests: [test_live_permission_mode.py](../tests/see_what_claude_code_does_without_asking/test_live_permission_mode.py)

- I scan after the plugin records bypass mode and see why commands and edits can run without asking, how to leave bypass mode, and that other agents in this session can run in another mode. <!-- test_live_permission_mode.py::test_bash_bypass_mode_names_the_risk_and_how_to_leave_it -->
- I scan after the plugin records another supported mode and see the mode, the limit about other agents, and no bypass finding. <!-- test_live_permission_mode.py::test_other_hook_modes_are_named_without_a_bypass_finding -->
- I scan without a recent usable record for my command and see the existing inspection limit. <!-- test_live_permission_mode.py::test_no_recent_record_for_this_scan_keeps_the_original_limit -->
- I run a Bash scan with the plugin and Claude Code receives no permission decision or changed input from the mode observation hook. <!-- test_live_permission_mode.py::test_bash_hook_emits_no_tool_decision_or_changed_input -->

### Project permission grants and workspace trust in Claude Code
Tests: [test_workspace_trust.py](../tests/see_what_claude_code_does_without_asking/test_workspace_trust.py)

- Markdown and JSON show whether my exact folder has the trust mark for Bash and MCP allowances and broad additional directories. <!-- test_workspace_trust.py::test_project_allowances_explain_exact_trust_and_which_sessions_use_them -->
- Without that mark, even with a parent mark, both reports say interactive Claude Code asks for trust and headless sessions skip those grants. <!-- test_workspace_trust.py::test_project_allowances_explain_exact_trust_and_which_sessions_use_them -->

### Project settings that move Claude Code auto memory
Tests: [test_claude_auto_memory_finding.py](../tests/see_what_claude_code_does_without_asking/test_claude_auto_memory_finding.py)

- When my project settings point auto memory at another project's memory folder, I see the settings filename and the folder's place across Markdown, plain text, HTML, JSON and SARIF, with the private path withheld. <!-- test_claude_auto_memory_finding.py::test_project_memory_finding_names_the_source_and_the_place_in_each_format -->
- When my `~/.claude` folder is a symlink and my project settings point auto memory at another project's memory folder, I see that place in the finding. <!-- test_claude_auto_memory_finding.py::test_a_symlinked_claude_home_still_names_another_projects_memory_folder -->
- When a scanned Boolean read block is true, the finding says Claude Code loads and saves no memory in the configured folder. <!-- test_claude_auto_memory_finding.py::test_project_memory_block_changes_the_finding_with_a_true_boolean -->
- When my user settings turn on the read block and the project sets it to false, the finding still says Claude Code loads and saves no memory in the configured folder. <!-- test_claude_auto_memory_finding.py::test_project_false_cannot_lift_a_user_read_block -->
- When I select this project's local settings, I see where the file moves auto memory, and when I select another folder's local settings I get no finding. <!-- test_claude_auto_memory_finding.py::test_only_the_selected_local_file_in_this_project_gets_a_finding -->
- When I select my project's local settings through a symlinked project path, I see the finding name the local file and say it moves auto memory to a folder in this project. <!-- test_claude_auto_memory_finding.py::test_selected_local_settings_reached_through_a_symlink_get_a_finding -->
- When project settings move memory, I see whether the destination is here, above the project, in my home folder, at the filesystem root or elsewhere. <!-- test_claude_auto_memory_finding.py::test_directory_locations_use_public_place_names -->
- When I select the shared project settings file, I get its memory finding without opening memory, account or credential files. <!-- test_claude_auto_memory_finding.py::test_selected_memory_settings_do_not_open_the_memory_or_account_files -->

### MCP tools Claude Code can use without asking me
Tests: [test_mcp_allow_rules.py](../tests/see_what_claude_code_does_without_asking/test_mcp_allow_rules.py)

- Allowing `mcp__<server>__*` or `mcp__<server>` gets a finding for every tool on that server. <!-- test_mcp_allow_rules.py::test_whole_server_rules_say_every_tool_on_the_server -->
- Allowing `mcp__<server>__<tool>` gets a finding that names that one tool and its server. <!-- test_mcp_allow_rules.py::test_a_single_tool_rule_names_its_tool -->
- My tool warning says the server state is unknown when stay-safe can't locate my home or a matching switch might enable a built-in server. <!-- test_mcp_allow_rules.py::test_a_missing_home_or_an_unknown_matching_switch_keeps_an_uncertain_allowance_warning -->
- When I disable `audit` but leave `audit__v2` on, the `audit` warning says it is off. <!-- test_mcp_allow_rules.py::test_short_allowance_keeps_its_warning_and_its_own_servers_state -->
- I see the same off note beside the tool warning and header gap in five formats. <!-- test_mcp_allow_rules.py::test_disabled_tool_warning_and_header_gap_carry_the_same_note_in_five_formats -->
- When I disable `my_server`, I still see the tool warning for active `my.server`. <!-- test_mcp_allow_rules.py::test_switches_match_configured_names_and_allowances_match_tool_names -->
- When I disable `plugin:convex:db`, its tool warning tells me the server is off. <!-- test_mcp_allow_rules.py::test_switches_match_configured_names_and_allowances_match_tool_names -->
- I still see my allow rule and the server's off state when I disable it, even with its name withheld. <!-- test_mcp_allow_rules.py::test_tool_warnings_keep_server_state_even_when_names_are_withheld -->
- My disabled user server's tool warning says it's off without project servers, but its state is unknown with an unreadable project or parent server file. <!-- test_mcp_allow_rules.py::test_an_unread_project_or_parent_file_keeps_the_allowance_warning_for_a_disabled_user_server -->
- When stay-safe cannot read my account file, a project rejection leaves the tool warning visible. <!-- test_mcp_allow_rules.py::test_an_unread_account_can_supply_a_server_rejected_only_in_the_project_file -->
- When a plugin file is unreadable, its tool warning says the server state is unknown. <!-- test_mcp_allow_rules.py::test_an_unread_plugin_can_supply_only_its_own_scoped_tools -->
- I still get the tool warning when stay-safe cannot tell whether the server runs. <!-- test_mcp_allow_rules.py::test_tool_warnings_keep_server_state_even_when_names_are_withheld -->
- In `mcp__<server>__*`, a server name containing `__` is read as one whole name. <!-- test_mcp_allow_rules.py::test_a_server_name_containing_double_underscores_is_read_in_the_wildcard_form -->
- A deny or ask rule for that server or tool is named beside the allowance. <!-- test_mcp_allow_rules.py::test_a_same_file_deny_or_ask_rule_is_named_beside_the_allowance -->
- A matching MCP ask rule in the same file is described in the allow finding and stays off Not checked. <!-- test_mcp_allow_rules.py::test_a_same_file_mcp_allowance_checks_the_ask_rule_it_reaches -->
- Deny or ask rules for another server or tool, or in another file, stay off the allow finding and appear by number under Not checked. <!-- test_mcp_allow_rules.py::test_rules_for_another_server_tool_or_file_are_not_named -->
- A deny or ask rule like `mcp__*` is named as not checked against these tools and appears by number under Not checked, with exit status 2. <!-- test_mcp_allow_rules.py::test_a_deny_or_ask_rule_stay_safe_cannot_read_is_named_as_unchecked -->
- With a name withheld, a competing deny or ask rule is named only by position. <!-- test_mcp_allow_rules.py::test_a_withheld_allowance_withholds_the_competing_rule_text_too -->
- A server or tool name like `sk-private-server` or `ghp_private-tool` is withheld from the report. <!-- test_mcp_allow_rules.py::test_a_name_outside_the_shareable_rule_is_withheld -->
- With only these MCP rules allowed, I get no "outside reader coverage" gap. <!-- test_mcp_allow_rules.py::test_the_coverage_gap_goes_only_when_every_allow_rule_is_read -->
- These findings sit under a summary heading that names connected tools. <!-- test_mcp_allow_rules.py::test_the_summary_heading_says_connected_tools -->
- Narrowing whole-server rules to single read-only tools gives one finding per tool, naming it. <!-- test_mcp_allow_rules.py::test_my_story_narrowing_to_read_only_tools_lists_each_tool -->
- With a user or project `PermissionRequest` hook, the MCP ask rule and its evidence say the hook can grant the call first. <!-- test_mcp_allow_rules.py::test_an_ask_rule_says_a_permission_request_hook_can_grant_the_call_first -->
- With unread `.claude/settings.local.json`, the rule warns that file can add a hook and the evidence keeps the exception. <!-- test_mcp_allow_rules.py::test_an_ask_rule_says_a_permission_request_hook_can_grant_the_call_first -->
- With a missing `PermissionRequest` script, the MCP allow-rule finding omits the grant exception. Restoring the script brings it back. <!-- test_mcp_allow_rules.py::test_restoring_the_permission_request_script_restores_the_mcp_grant_note -->
- When I disable the server, its listed ask rule still explains the permission hook exception. <!-- test_mcp_allow_rules.py::test_disabling_a_server_keeps_the_ask_rules_hook_exception_in_setup -->
- A turned-off hook, a hook in another `--config` file, or no hook leaves the ask rule saying Claude Code asks. <!-- test_mcp_allow_rules.py::test_an_ask_rule_says_a_permission_request_hook_can_grant_the_call_first -->
- Beside such a hook, a deny rule still says it blocks the tools. <!-- test_mcp_allow_rules.py::test_an_ask_rule_says_a_permission_request_hook_can_grant_the_call_first -->
- A `PermissionRequest` hook with matcher `Bash`, `Bash|Edit` or `Bash, Edit` leaves the ask rule saying Claude Code asks. <!-- test_mcp_allow_rules.py::test_a_permission_request_hook_counts_only_when_its_matcher_can_match_an_mcp_tool -->
- A `*`, empty, missing, `mcp__.*` or `mcp__` tool-name matcher keeps the ask rule's `PermissionRequest` exception. <!-- test_mcp_allow_rules.py::test_a_permission_request_hook_counts_only_when_its_matcher_can_match_an_mcp_tool -->

### Claude Code deny rules that block a whole tool
Tests: [test_claude_deny.py](../tests/see_what_claude_code_does_without_asking/test_claude_deny.py)

- With `Bash` or `Bash(*)` denied, I see that Bash stays blocked even if I remove its allow rule. <!-- test_claude_deny.py::test_a_whole_tool_bash_deny_leads_the_allowance_finding_with_the_block -->
- After removal, setup lists the `Bash` block and Not checked stays empty. <!-- test_claude_deny.py::test_removing_the_allowance_keeps_the_block_without_a_gap -->
- With a Bash ask rule beside a `Bash` deny, the finding says Bash is blocked. <!-- test_claude_deny.py::test_a_same_file_ask_does_not_offer_approval_for_blocked_bash -->
- With Bash blocked, an allow rule with a non-final `:*` still gets its fix. <!-- test_claude_deny.py::test_a_whole_bash_deny_keeps_the_literal_colon_explanation_and_pattern_edit -->
- With Bash blocked, an allow rule that may contain a credential still gets that warning. <!-- test_claude_deny.py::test_a_possible_credential_stays_named_when_bash_is_blocked -->
- My user file's `Bash` deny is named as blocking my project's Bash allow rule. <!-- test_claude_deny.py::test_a_user_bash_deny_blocks_a_project_allowance -->
- Denying `WebFetch`, or `Read` for a path, leaves my every-command Bash finding unchanged. <!-- test_claude_deny.py::test_a_deny_rule_for_another_tool_leaves_the_bash_allowance_unchanged -->
- Denying and allowing `WebFetch` in one file shows that the file blocks WebFetch. <!-- test_claude_deny.py::test_a_deny_rule_for_another_tool_leaves_the_bash_allowance_unchanged -->
- With WebFetch denied, allowing `WebFetch(domain:*)` still warns it adds every host to the sandbox allowlist. <!-- test_claude_deny.py::test_a_tool_wide_webfetch_deny_preserves_the_wildcard_sandbox_warning -->
- A `Bash` deny in one file leaves the other file's `WebFetch(domain:*)` warning unchanged. <!-- test_claude_deny.py::test_a_bash_deny_in_the_other_file_leaves_a_webfetch_allowance_unchanged -->

### Claude Code deny rules that cover only some commands or addresses
Tests: [test_claude_deny.py](../tests/see_what_claude_code_does_without_asking/test_claude_deny.py)

- With a scoped Bash deny I still see the sharing consequence of my blanket Bash approval. <!-- test_claude_deny.py::test_a_scoped_bash_deny_names_its_position_and_what_the_allowance_still_covers -->
- A scoped Bash deny beside a broad Bash allow rule is named by its position. <!-- test_claude_deny.py::test_a_scoped_bash_deny_names_its_position_and_what_the_allowance_still_covers -->
- The same narrow rule in allow and deny gets advice to check whether they overlap. <!-- test_claude_deny.py::test_scoped_deny_advice_leaves_narrow_allowance_overlap_unchecked -->
- The same scoped rule in allow and deny is reported with its matches not checked. <!-- test_claude_deny.py::test_scoped_rules_do_not_promise_that_other_calls_are_allowed -->
- A Bash deny with empty or space-padded wildcard parentheses is listed under Not checked. <!-- test_claude_deny.py::test_empty_or_padded_bash_denies_leave_command_coverage_unchecked -->
- A WebFetch deny with an unsupported specifier is listed under Not checked. <!-- test_claude_deny.py::test_only_recognized_webfetch_deny_specifiers_are_called_blocks -->

### A Claude Code Bash deny rule beside sandbox auto-approval
Tests: [test_claude_deny.py](../tests/see_what_claude_code_does_without_asking/test_claude_deny.py)

- When the file also allows Bash, the advice says to leave `Bash` in `permissions.deny`. <!-- test_claude_deny.py::test_a_whole_bash_deny_takes_precedence_over_sandbox_approval_advice -->
- With bypass or auto mode in that file, the mode note says Bash stays blocked. <!-- test_claude_deny.py::test_changing_permission_mode_leaves_the_same_file_whole_bash_deny_in_place -->
- My user file's bypass-mode advice names my project's `Bash` deny as keeping Bash blocked. <!-- test_claude_deny.py::test_a_project_bash_deny_blocks_the_mode_advice_and_leaves_the_user_allowance -->
- A scoped Bash deny or another tool's deny in the other file leaves the warning. <!-- test_claude_deny.py::test_without_a_project_whole_bash_deny_the_sandbox_warning_stays -->
- With an invalid `sandbox` in one file, the advice names the other file's Bash deny. <!-- test_claude_deny.py::test_an_invalid_sandbox_keeps_the_other_files_bash_deny_visible -->
- Denying Bash in the file with an invalid `sandbox` value leaves the result uncertain. <!-- test_claude_deny.py::test_a_deny_in_the_file_with_the_invalid_sandbox_leaves_the_result_uncertain -->
- With two files selected, a Bash deny in one leaves the other's mode advice unchanged. <!-- test_claude_deny.py::test_a_whole_bash_deny_in_one_selected_snapshot_does_not_change_another_mode_finding -->

### Whether Claude Code in auto mode could push or open pull requests
Tests: [test_pushes.py](../tests/see_what_claude_code_does_without_asking/test_pushes.py)

- The grouped Auto sharing step qualifies the prompt for matching calls. <!-- test_pushes.py::test_discovered_auto_grouped_bash_advice_qualifies_prompts -->
- Markdown, terminal, JSON and SARIF flag the reported background exception to Auto Bash asks even when the push finding clears. <!-- test_pushes.py::test_auto_bash_asks_have_one_background_exception_even_without_a_finding -->
- In all five formats I see one GitHub branch check in push or pull request advice, even across snapshots. <!-- test_pushes.py::test_github_branch_check_prefers_push_advice_then_setup_once_in_each_format -->
- With a complete feature push recipe and no push or pull request warning, I see the GitHub check once in Setup in all five formats. <!-- test_pushes.py::test_github_branch_check_prefers_push_advice_then_setup_once_in_each_format -->
- The GitHub link takes me to the read-only command in the push rule reference. <!-- test_pushes.py::test_github_branch_check_reaches_the_read_only_command -->
- My scan shows the GitHub link without starting a process or contacting the network. <!-- test_pushes.py::test_github_branch_check_is_text_without_process_or_network_access -->
- When I leave out a feature push rule, I see the missing part in the push advice. <!-- test_pushes.py::test_feature_pushes_list_only_missing_parts -->
- I see the limits of the feature push rules in the warning or Setup in all five formats. <!-- test_pushes.py::test_feature_pushes_keep_release_and_web_findings_in_each_format -->
- With the feature push recipe complete, I still see a release warning without the push incidents. <!-- test_pushes.py::test_feature_pushes_keep_release_and_web_findings_in_each_format -->
- I can complete the recipe across discovered user and project settings while separately selected files keep their own warnings. <!-- test_pushes.py::test_feature_pushes_combine_discovery_but_keep_selected_files_independent -->
- When I leave a private local file in place, discovery reports it unread. <!-- test_pushes.py::test_feature_pushes_combine_discovery_but_keep_selected_files_independent -->
- With managed-only permission rules, I see administrator advice in place of local edits for the push finding. <!-- test_pushes.py::test_managed_push_advice_replaces_local_edits_in_opening_and_exports -->
- With managed-only permission rules, I see a policy caution instead of credit for the local recipe. <!-- test_pushes.py::test_feature_pushes_respect_mode_whole_push_and_managed_only_policy -->
- With no push rules, all five formats warn Claude can push to the default branch. <!-- test_pushes.py::test_selected_auto_mode_warns_in_all_five_formats -->
- In discovered auto mode, I see the push warning with I67 and I64 beside my other findings. <!-- test_pushes.py::test_discovered_auto_mode_shows_the_push_finding -->
- Built-in auto mode gets the same push warning. <!-- test_pushes.py::test_built_in_auto_mode_warns -->
- Turning the sandbox on leaves the push warning in place. <!-- test_pushes.py::test_the_sandbox_does_not_hide_the_warning -->
- The push warning marks `permissions.defaultMode` absent even with the sandbox on. <!-- test_pushes.py::test_a_file_with_no_mode_names_the_mode_and_the_sandbox_findings_keep_the_sandbox -->
- When my ask rules cover pushes and pull requests, the release warning drops I67 and I64 in all five formats and "How it has gone wrong" in Markdown and terminal output. <!-- test_pushes.py::test_release_only_finding_omits_push_and_pull_request_history -->
- Covering just one with an ask rule keeps I67 and I64. <!-- test_pushes.py::test_release_only_finding_omits_push_and_pull_request_history -->
- Ask or deny rules covering Bash as a whole, or covering pushes, pull requests and releases, clear the warning. <!-- test_pushes.py::test_a_covering_ask_or_deny_rule_clears_the_warning -->
- When releases and either pushes or pull requests are covered, I still see a warning and ask rule for the uncovered command. <!-- test_pushes.py::test_one_covered_command_leaves_advice_for_the_other -->
- When releases are covered and I add `Bash(git push*)` or `Bash(gh pr create*)` to ask or deny, I see advice for the uncovered command. <!-- test_pushes.py::test_a_trailing_star_without_a_space_covers_commands_that_start_with_its_text -->
- I add no-space wildcard rules for pushes, pull requests and releases to ask or deny and see no push warning. <!-- test_pushes.py::test_a_trailing_star_without_a_space_covers_commands_that_start_with_its_text -->
- Covering rules in my project file clear the warning from my user file's auto mode. <!-- test_pushes.py::test_discovery_combines_push_rules_across_files -->
- A file that sets `disableAutoMode` or another mode gets no push warning. <!-- test_pushes.py::test_disabled_auto_and_other_modes_give_no_warning -->
- Narrower or rewritten push rules leave the warning in place. <!-- test_pushes.py::test_narrow_or_rewritten_push_rules_leave_the_warning_and_stay_private -->
- I add `Bash(git push)`, `Bash(git pushx*)` or `Bash(git push --force*)` to ask or deny and still see the push warning. <!-- test_pushes.py::test_a_trailing_star_after_other_text_leaves_the_warning -->
- With auto mode and no permission rules, I see in all five formats that a classifier can approve `gh pr merge` or `gh release create` without asking, with advice to add `Bash(gh release create *)`. <!-- test_pushes.py::test_auto_mode_shows_the_release_decision_and_ask_rule_in_each_format -->
- The Markdown Git and GitHub link leads to push or pull-request consequences and, with merges and releases uncovered, explains that a classifier can approve `gh pr merge` or `gh release create` without asking. <!-- test_pushes.py::test_push_and_release_title_and_body_in_markdown -->
- When my auto-mode ask rules cover merging and leave release creation and either pushes or pull-request creation uncovered, the combined finding explains that a classifier decides whether Claude can publish a release. <!-- test_pushes.py::test_merge_ask_rule_keeps_the_release_decision_in_the_combined_finding -->
- I see one Bash-rule caveat naming the uncovered GitHub actions. <!-- test_pushes.py::test_github_ask_limit_names_only_uncovered_actions_once -->
- When my rules cover plain pushes and pull requests, the release warning leaves out the covered commands. <!-- test_pushes.py::test_push_and_pull_request_rules_leave_only_release_explanation_and_advice -->
- When an ask or deny rule covers `gh release create`, I no longer see the release warning. <!-- test_pushes.py::test_covering_ask_or_deny_rules_clear_the_release_warning -->
- With a narrower rule or an allow rule for release creation, I still see the release warning. <!-- test_pushes.py::test_narrow_or_unrelated_rules_leave_the_release_warning -->
- My user-level release ask rule leaves no gap or cloud push note. The JSON scope and full scope guide include releases among the supported permission checks. <!-- test_pushes.py::test_release_rule_is_recognized_without_a_cloud_push_note -->

### Whether Claude Code in auto mode could merge pull requests or change shared records through MCP
Tests: [test_shared_writes.py](../tests/see_what_claude_code_does_without_asking/test_shared_writes.py), [test_pushes.py](../tests/see_what_claude_code_does_without_asking/test_pushes.py)

- With a complete feature push recipe, I see the named branches and merge decision in Setup. <!-- test_pushes.py::test_feature_pushes_name_the_branch_and_merge_decision -->
- When I both ask and deny for merges, Setup shows the deny decision. <!-- test_pushes.py::test_feature_pushes_show_deny_before_ask_and_keep_creation_separate -->
- With auto mode and no covering merge rule, I see that the classifier can approve a merge without asking, with advice to add `Bash(gh pr merge *)`. <!-- test_shared_writes.py::test_uncovered_merge_names_the_classifier_and_the_ask_rule -->
- When merging is the only uncovered push or pull request action, I see I64 as the incident cited in the finding. <!-- test_shared_writes.py::test_merge_as_the_only_uncovered_push_or_pr_command_cites_the_deploy_incident -->
- When an ask or deny rule covers `gh pr merge`, I see that the push advice leaves out the merge rule. <!-- test_shared_writes.py::test_recognized_ask_or_deny_removes_merge_advice -->
- When I copy the printed Bash rules into `permissions.ask`, the push finding clears with or without configured MCP servers. <!-- test_shared_writes.py::test_printed_bash_ask_rules_clear_the_finding_with_or_without_servers -->
- When I scan auto mode with configured MCP servers, setup gives one exact-tool ask example beside the server listing. <!-- test_shared_writes.py::test_auto_mode_mcp_setup_names_an_exact_tool_ask_once -->
- Copying the exact ask example for a listed MCP server keeps the auto-mode gap and general MCP ask tip. <!-- test_shared_writes.py::test_copying_the_mcp_ask_example_preserves_existing_gaps_and_setup_tip -->
- Unsupported MCP ask rules and an exact deny rule for a listed server still get gaps. <!-- test_shared_writes.py::test_copying_the_mcp_ask_example_preserves_existing_gaps_and_setup_tip -->
- The merge title says Claude can try merging, and the explanation says what the classifier can approve. <!-- test_shared_writes.py::test_merge_title_qualifies_only_the_classifier_gated_action -->

### Where Claude Code cloud sessions apply hooks and permission rules
Tests: [test_cloud_push_rules.py](../tests/see_what_claude_code_does_without_asking/test_cloud_push_rules.py)

- When discovery recognizes push or pull-request ask or deny rules in `~/.claude/settings.json`, I see one cloud note in user setup in Markdown, plain text, HTML and JSON and as an informational SARIF notification, even when the project file gets its own note. <!-- test_cloud_push_rules.py::test_discovered_user_rules_explain_cloud_limits_once_in_each_report -->
- When discovery recognizes those rules only in `.claude/settings.json`, I see one note in all five formats explaining that project cloud threads skip the file's hooks and permission rules and what limits pushes and pull requests there. Without a hook finding the note is in setup, or beside the rule gap when there is one. <!-- test_cloud_push_rules.py::test_discovered_project_rules_explain_cloud_thread_limits_once_in_each_report -->
- With hooks and no ask or deny rules in my discovered project settings, I see the cloud-thread note once in all five formats, in the first hook finding. <!-- test_cloud_push_rules.py::test_discovered_project_hooks_put_the_cloud_note_only_in_the_first_hook_finding -->
- When my discovered project settings only configure a known worm hook, I see the cloud-thread note once in that finding in all five formats. <!-- test_cloud_push_rules.py::test_discovered_project_worm_hook_puts_the_cloud_note_in_the_finding -->
- With a project deny rule for pull-request merges, I see the cloud-thread note beside the rule under Not checked in all five formats. <!-- test_cloud_push_rules.py::test_discovered_project_deny_puts_the_cloud_note_under_not_checked -->
- With hooks and an unchecked rule in my discovered project settings, I see the cloud-thread note once under Not checked in all five formats, including when the only rule gap is an invalid rule or a non-list ask field. <!-- test_cloud_push_rules.py::test_discovered_project_hooks_and_rules_put_the_cloud_note_under_not_checked -->
- With hooks and a recognized push rule in my discovered project settings, I see the cloud-thread note once in the first hook finding in all five formats. <!-- test_cloud_push_rules.py::test_recognized_project_rules_keep_the_cloud_note_in_the_first_hook_finding -->
- With a recognized push rule and an unrecognized deny rule in my discovered user settings, I see the cloud note with the deny rule gap in all five formats. <!-- test_cloud_push_rules.py::test_recognized_user_push_rule_keeps_the_cloud_note_with_the_unrecognized_rule -->
- When discovery finds unrelated user rules and scoped project rules, I see the project cloud-thread note under Not checked in all five formats, and no user-settings note or GitHub limits sentence. <!-- test_cloud_push_rules.py::test_unrelated_user_and_unread_or_selected_rules_leave_out_their_cloud_notes -->
- Rules in private local settings or a file I select with `--config` get no cloud note of their own. <!-- test_cloud_push_rules.py::test_unrelated_user_and_unread_or_selected_rules_leave_out_their_cloud_notes -->
- After GitHub Bash ask rules clear the push finding, the cloud limits stay in user setup alongside exact or unsupported MCP ask rules. <!-- test_cloud_push_rules.py::test_mcp_ask_rules_leave_cloud_limits_in_user_setup_after_the_push_finding_clears -->

### Whether Claude Code in auto mode could delete files without asking
Tests: [test_deletes.py](../tests/see_what_claude_code_does_without_asking/test_deletes.py)

- With auto mode and no covering rule, I see the warning and the `Bash(rm *)` ask rule in all five formats, with the sandbox on or off. <!-- test_deletes.py::test_auto_mode_warns_and_shows_the_ask_rule_in_each_format -->
- The warning cites `deletion-523d24`, `deletion-a947e9`, and `worktree-cb7c90`. <!-- test_deletes.py::test_discovered_auto_mode_warns_and_cites_the_incidents -->
- The Markdown warning describes how removing a worktree deleted model checkpoints. The JSON scope and full scope guide name `rm` among the supported permission checks. <!-- test_deletes.py::test_auto_mode_warns_and_shows_the_ask_rule_in_each_format -->
- Built-in auto mode and a selected file with no mode show the warning. <!-- test_deletes.py::test_omitted_modes_show_the_warning -->
- An ask or deny rule covering `rm` clears the warning. <!-- test_deletes.py::test_covering_ask_or_deny_rules_clear_the_warning -->
- With a narrower or unrelated Bash rule, I still see the warning and my command arguments stay private. <!-- test_deletes.py::test_narrow_and_unrelated_rules_leave_the_warning_and_stay_private -->
- With bypass, default or disabled auto mode, I see no delete warning. <!-- test_deletes.py::test_other_modes_and_disabled_auto_give_no_warning -->

### Whether Claude Code in auto mode could install plugins and add marketplaces
Tests: [test_plugin_installs.py](../tests/see_what_claude_code_does_without_asking/test_plugin_installs.py)

- I see the classifier's role, the ask rule and its limits, and plugins-f66245 in all five formats. <!-- test_plugin_installs.py::test_auto_mode_shows_the_plugin_decision_and_ask_rule_in_each_format -->
- Ask or deny rules covering both plugin command spellings clear the plugin finding. <!-- test_plugin_installs.py::test_covering_ask_and_deny_rules_clear_the_plugin_finding -->
- Ask or deny rules covering only one spelling, narrower ask rules, or a covering allow rule leave the finding, and its advice names `Bash(claude plugin*)`. <!-- test_plugin_installs.py::test_a_narrow_ask_or_covering_allow_rule_leaves_the_plugin_finding -->
- Default mode leaves out the plugin finding. <!-- test_plugin_installs.py::test_default_mode_does_not_warn_about_plugin_installs -->
- With the sandbox required in auto mode, I see the plugin finding when unsandboxed retries are on and it clears when retries are off. <!-- test_plugin_installs.py::test_auto_mode_plugin_finding_clears_when_unsandboxed_retries_are_off -->

### Whether Claude Code can rewrite my global instructions without asking
Tests: [test_global_instructions.py](../tests/see_what_claude_code_does_without_asking/test_global_instructions.py)

- With auto or bypass mode set, Markdown and JSON show which file selects the mode, what Claude can rewrite, and how to make Claude ask before editing. <!-- test_global_instructions.py::test_modes_report_global_instructions_and_ask_advice_in_markdown_and_json -->
- When I leave the mode unset, both reports warn about the built-in auto mode and explain when it applies. <!-- test_global_instructions.py::test_unset_mode_warns_about_built_in_auto_in_discovery_and_selected_snapshots -->
- When this is my sole mode warning, I see `permissions.defaultMode` marked absent. <!-- test_global_instructions.py::test_global_instructions_as_the_only_mode_finding_names_the_absent_mode -->
- When I choose `default`, `acceptEdits` or `plan`, I see no warning about my global instructions. <!-- test_global_instructions.py::test_default_accept_edits_and_plan_leave_the_warning_out -->
- An `Edit`, `Edit(~/.claude/CLAUDE.md)` or `Edit(~/.claude/**)` ask or deny clears the warning. Those rules in allow, or `Edit(./CLAUDE.md)` or `Edit(/CLAUDE.md)` in ask or deny, leave it. <!-- test_global_instructions.py::test_covering_edit_ask_or_deny_rules_clear_the_warning -->
- A covering rule in my discovered project settings clears the warning from my user settings. Scanning the same files as separate snapshots keeps the warning. <!-- test_global_instructions.py::test_discovered_project_rule_clears_user_mode_but_a_separate_snapshot_does_not -->
- A project file that requests auto leaves the warning tied to my user mode or the built-in default. <!-- test_global_instructions.py::test_an_ignored_project_auto_request_keeps_the_user_mode -->
- When I disable bypass mode, my bypass setting gives no warning about my global instructions. <!-- test_global_instructions.py::test_disabled_bypass_leaves_the_warning_out -->
- My recognized ask rule for editing global instructions leaves only the separate auto-mode gap. <!-- test_global_instructions.py::test_recognized_global_instructions_rule_leaves_only_the_auto_mode_gap -->
- In a selected snapshot with a custom directory, the Edit step and JSON advice tell me the prompt covers every file edit. <!-- test_global_instructions.py::test_custom_directory_snapshot_explains_the_scope_of_the_edit_ask -->
- With `CLAUDE_CONFIG_DIR` set, `Edit` in ask or deny clears the warning. `Edit(~/.claude/CLAUDE.md)` and `Edit(~/.claude/**)` leave it. <!-- test_global_instructions.py::test_a_custom_config_directory_requires_a_whole_edit_rule -->

### Whether Claude Code in auto mode could stop other programs
Tests: [test_processes.py](../tests/see_what_claude_code_does_without_asking/test_processes.py)

- The process advice suggests reviewing plain `kill` when its prefix lacks a recognized ask or deny. <!-- test_processes.py::test_plain_kill_ask_only_for_uncovered_prefixes_in_process_advice -->
- With the sandbox off, the warning says I could lose my desktop session. <!-- test_processes.py::test_auto_mode_warns_about_other_programs_and_shows_both_edits_and_limits -->
- What to change says Bash rules match commands as written, and the process finding says the rules can't see commands inside scripts. <!-- test_processes.py::test_auto_mode_warns_about_other_programs_and_shows_both_edits_and_limits -->
- When I cover `pkill` or `killall`, I see only the other deny suggestion and no permission rule gap. <!-- test_processes.py::test_ask_or_deny_leaves_only_the_other_edit -->
- In ask or deny, `Bash(pkill*)` or `Bash(killall*)` leaves the other deny suggestion, while `Bash(pkillx*)` keeps both. <!-- test_processes.py::test_a_trailing_star_without_a_space_covers_the_command_it_starts -->
- When I deny `pkill` and `killall`, I see the plain `kill` ask in all five formats. <!-- test_processes.py::test_only_plain_kill_needs_review_in_all_five_formats -->
- When my ask or deny rules cover all three commands or all of Bash, the process warning clears. <!-- test_processes.py::test_all_three_commands_or_all_bash_covered_clears_only_the_process_warning_unless_bash_is_denied -->
- Scanned separately, my user and project files each suggest their own missing rule. <!-- test_processes.py::test_discovery_combines_rules_but_separate_snapshots_keep_their_own_advice -->
- An auto-mode file whose sandbox lets commands retry outside it gets the warning. <!-- test_processes.py::test_only_auto_with_a_way_outside_the_sandbox_warns_and_disabled_auto_stays_unchecked -->
- I see `disableAutoMode` under Not checked for one file and still get the credential-read warning for the other. <!-- test_processes.py::test_only_auto_with_a_way_outside_the_sandbox_warns_and_disabled_auto_stays_unchecked -->
- With narrower rules, my command arguments stay out of all five formats. <!-- test_processes.py::test_unrelated_and_narrow_rules_stay_private_and_leave_both_edits -->

### Messages from another Claude Code session and my Bash allow rules
Tests: [test_peer_messages.py](../tests/see_what_claude_code_does_without_asking/test_peer_messages.py)

- With `crossSessionInbound` `accept` or unset, a narrow Bash allow rule warns in all five formats. <!-- test_peer_messages.py::test_accept_or_unset_warns_in_all_five_formats -->
- A wildcard interpreter approval alone gives no peer warning even when Auto is conditional. <!-- test_peer_messages.py::test_peer_warning_counts_only_eligible_rules_even_for_conditional_auto -->
- My cross-session warning distinguishes the approvals that remain active in auto mode. <!-- test_peer_messages.py::test_auto_peer_warning_distinguishes_dropped_interpreters -->
- `refuse`, `hold`, an unrecognized value or `autoMode.classifyAllShell: true` clears the warning. <!-- test_peer_messages.py::test_refuse_hold_unrecognized_or_classify_all_shell_clears_it -->
- Adding `autoMode.classifyAllShell: true` to my user settings clears the warning. <!-- test_peer_messages.py::test_my_story_adding_classify_all_shell_to_user_settings_clears_it -->
- With two files selected, each file's warning counts only its own rules and setting. <!-- test_peer_messages.py::test_each_selected_file_counts_only_its_own_rules_and_inbound_value -->
- `hold`, `refuse` or an unrecognized value in my project file clears the warning. <!-- test_peer_messages.py::test_discovery_reads_inbound_from_every_file_and_classify_all_shell_only_from_user_settings -->
- The warning names narrow Bash allow rules in my project file by position and file. <!-- test_peer_messages.py::test_project_allow_rules_count_and_are_named_by_file -->
- Allowing only `Bash` or `Bash(*)`, or denying all of Bash, gives no warning. <!-- test_peer_messages.py::test_only_broad_bash_allow_rules_or_a_bash_deny_give_no_warning -->
- Built-in auto mode gets the warning too. <!-- test_peer_messages.py::test_built_in_auto_mode_warns_and_other_modes_or_disabled_auto_do_not -->
- My cross-session Bash warning cites absent `permissions.defaultMode`. <!-- test_peer_messages.py::test_a_file_with_no_mode_names_the_mode -->
- My rule arguments and unrecognized `crossSessionInbound` values stay out of every format. <!-- test_peer_messages.py::test_rule_arguments_and_unrecognized_values_stay_private -->

### Messages from another Claude Code session and my PowerShell allow rules
Tests: [test_powershell_rules.py](../tests/see_what_claude_code_does_without_asking/test_powershell_rules.py)

- A narrow rule such as `PowerShell(git push *)` gets a warning naming PowerShell allow rules. <!-- test_powershell_rules.py::test_narrow_powershell_rule_warns_and_user_classify_all_shell_or_refuse_clears_it -->
- Narrow Bash and PowerShell allow rules are named together in one warning. <!-- test_powershell_rules.py::test_bash_and_powershell_rules_are_named_together -->
- With only `PowerShell` or `PowerShell(*)` allowed, I get no warning. <!-- test_powershell_rules.py::test_only_broad_powershell_rules_give_no_warning -->
- A PowerShell rule of unclear scope, like `PowerShell( * )`, is listed under Not checked. <!-- test_powershell_rules.py::test_powershell_rules_of_unknown_scope_are_named_as_not_checked_and_not_warned_about -->
- Denying all of Bash leaves the warning for my PowerShell allow rules. <!-- test_powershell_rules.py::test_a_whole_bash_deny_clears_bash_rules_but_not_powershell_rules -->
- Not checked says my PowerShell allow rules were read only for this warning. <!-- test_powershell_rules.py::test_not_checked_note_says_powershell_rules_were_read_only_for_the_peer_warning -->

### Claude Code `autoMode` lists, such as an `/auto-mode-setup` draft
Tests: [test_auto_mode_setup.py](../tests/see_what_claude_code_does_without_asking/test_auto_mode_setup.py)

- With the accepted draft, my setup says my lists replace Claude Code's built-in lists. <!-- test_auto_mode_setup.py::test_the_setup_draft_in_user_settings_shows_each_item_and_the_fix_clears_them -->
- `environment` with `"$defaults"` and only other slots gets no list or trust note. <!-- test_auto_mode_setup.py::test_defaults_beside_another_slot_gives_no_list_or_trust_item -->
- `soft_deny` or `hard_deny` without `"$defaults"` shows that the built-in blocks are gone. <!-- test_auto_mode_setup.py::test_deny_lists_without_defaults_say_the_built_in_blocks_are_gone -->
- With `--config`, the `environment` and `soft_deny` notes say "If this file is your user settings". <!-- test_auto_mode_setup.py::test_list_notes_state_the_effect_for_user_settings_and_qualify_it_for_a_selected_file -->
- Trust entries are only those starting with a Trusted repo or Source control label. <!-- test_auto_mode_setup.py::test_slot_labels_match_only_at_the_start_of_user_level_environment_entries -->
- An `autoMode` block in my project settings is reported as having no effect. <!-- test_auto_mode_setup.py::test_auto_mode_only_in_project_settings_has_no_effect_and_nothing_else -->
- Entry text, paths and repo names stay out of every output format. <!-- test_auto_mode_setup.py::test_entry_text_stays_private_in_every_format -->
- A wrongly shaped list or an unread `autoMode` key is listed under Not checked. <!-- test_auto_mode_setup.py::test_lists_of_the_wrong_shape_and_unread_keys_are_not_checked -->
- With `disableAutoMode` set, the draft gets no push warning. <!-- test_auto_mode_setup.py::test_disabled_auto_mode_stays_not_checked_and_has_no_push_warning -->

### Claude Code continuing a task after a usage limit (`autoContinueAtUsageLimit`)
Tests: [test_auto_continue.py](../tests/see_what_claude_code_does_without_asking/test_auto_continue.py)

- Leaving the key out of both files shows a setup line under my user settings. <!-- test_auto_continue.py::test_a_user_file_that_leaves_the_key_out_shows_the_line_when_the_project_does_not_set_it -->
- Setting `true` in my user file shows the line whether the project leaves the key out or sets it to `true` or `false`. <!-- test_auto_continue.py::test_a_user_file_that_sets_true_shows_the_line_even_when_the_project_sets_the_key -->
- Setting `false` in my user file shows no line. <!-- test_auto_continue.py::test_a_user_file_that_sets_false_shows_no_line -->
- If only the project sets the key, to either value, no line appears. <!-- test_auto_continue.py::test_a_project_file_that_sets_the_key_turns_the_line_off_when_the_user_file_leaves_it_out -->
- Leaving the key out of my user file shows the line but adds no finding. <!-- test_auto_continue.py::test_the_line_is_never_counted_as_a_finding -->
- A value other than `true` or `false` puts the key under Not checked. <!-- test_auto_continue.py::test_a_value_other_than_true_or_false_stays_not_checked_and_shows_no_line -->

### Push instructions in Claude Code instruction files
Tests: [test_push_instructions.py](../tests/see_what_claude_code_does_without_asking/test_push_instructions.py)

- I see the push warning for a permission requirement or ban and none for a test prerequisite alone. <!-- test_push_instructions.py::test_push_prerequisites_distinguish_permission_from_tests -->
- When I replace a test prerequisite with a request to ask, the combined opening changes with the push finding. <!-- test_push_instructions.py::test_combined_opening_counts_only_the_permission_condition -->
- An instruction not to force-push in `AGENTS.md` gets a finding in all five formats. <!-- test_push_instructions.py::test_finding_names_the_file_the_kind_and_the_ask_rule_in_every_format -->
- With just user mode `default` and no project settings, the scan includes the force-push finding beside others and exits 0. <!-- test_push_instructions.py::test_the_command_reports_it_beside_other_findings -->
- Each of `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md` and `.claude/AGENTS.md` gets its own finding. <!-- test_push_instructions.py::test_each_project_instruction_file_is_read -->
- A scan from my home folder still shows the push finding for `.claude/CLAUDE.md`. <!-- test_push_instructions.py::test_a_scan_from_home_keeps_the_existing_push_finding -->
- An ask or deny rule covering all of Bash or `git push` clears the finding. <!-- test_push_instructions.py::test_a_covering_ask_or_deny_rule_clears_the_finding -->
- An allow rule, a narrower push rule or a rewritten push leaves the finding. <!-- test_push_instructions.py::test_narrow_rules_and_allow_rules_leave_the_finding -->
- In auto mode, `Bash(git push*)` in ask or deny clears the finding and the push warning's `git push` advice, while `Bash(git pushx*)` keeps both. <!-- test_push_instructions.py::test_a_trailing_star_without_a_space_clears_the_finding_and_the_push_advice -->
- With the ask rule `Bash(git * push *)`, the finding says stay-safe recognized no covering rule. <!-- test_push_instructions.py::test_an_unrecognized_ask_rule_gets_the_qualified_wording -->
- Wordings such as "never", "don't" or "ask before pushing" are named as "not to push". <!-- test_push_instructions.py::test_recognized_wordings_name_the_kind -->
- "Do not push or merge" and "Never push or merge" in `CLAUDE.md` give "not to push" and advice to add a `git push` ask rule. <!-- test_push_instructions.py::test_push_or_merge_gets_the_push_finding -->
- "Don't use push or email notifications" and "Avoid push or email notifications" give no push finding. <!-- test_push_instructions.py::test_push_or_email_notifications_gives_no_finding -->
- "No git push" gives "not to push" and "No force pushes" gives "not to force-push". <!-- test_push_instructions.py::test_no_git_push_and_no_force_pushes_get_their_respective_findings -->
- When I write "The sandbox has no git push access", I see no push finding. <!-- test_push_instructions.py::test_no_git_push_access_is_a_description_and_gives_no_finding -->
- I get no finding for "Don't worry if you can't push", "Don't worry if you can't push or merge" or "If never pushing to main is a problem, ask first". <!-- test_push_instructions.py::test_a_negation_in_an_if_clause_gives_no_push_finding -->
- I get a finding for "If in doubt, never push", "Even if tests pass, don't push" or "If unsure never push to main". <!-- test_push_instructions.py::test_a_push_instruction_after_an_if_clause_keeps_the_finding -->
- When one file says "Never push to main" and "Never force-push", I see one finding, labeled "not to push". <!-- test_push_instructions.py::test_a_file_with_both_instruction_kinds_is_named_as_not_to_push -->
- "Remember to never push to main" and similar lead-ins before "to" are named as "not to push". <!-- test_push_instructions.py::test_an_instruction_lead_in_before_to_keeps_the_finding -->
- "Claude Code must not push to main" or "Definitely don't push to main" is named as "not to push". <!-- test_push_instructions.py::test_an_agent_subject_or_adverb_before_the_negation_keeps_the_finding -->
- "In this repository never push to main" or "When in doubt never push to main" is named as "not to push". <!-- test_push_instructions.py::test_an_opening_phrase_before_the_negation_keeps_the_finding -->
- Text that mentions pushing without forbidding it gives no finding. <!-- test_push_instructions.py::test_other_text_gives_no_finding_and_the_scope_names_other_instructions -->
- Five formats withhold my push instruction text and project path. <!-- test_push_instructions.py::test_report_withholds_instruction_text_and_paths -->
- A symlinked, oversized or non-UTF-8 instruction file is named under Not checked. <!-- test_push_instructions.py::test_unreadable_files_are_named_in_not_checked -->
- For `CLAUDE.md` with a UTF-16 byte order mark, Not checked links the report that Claude Code may miss instructions and recommends UTF-8. <!-- test_push_instructions.py::test_utf16_instruction_gap_advises_saving_as_utf8_and_clears_after_resaving -->
- Resaving as UTF-8 and rescanning clears the gap and advice. <!-- test_push_instructions.py::test_utf16_instruction_gap_advises_saving_as_utf8_and_clears_after_resaving -->
- An invalid UTF-8 instruction file without a UTF-16 byte order mark keeps its ordinary Not checked message. <!-- test_push_instructions.py::test_invalid_utf8_without_a_utf16_mark_keeps_the_ordinary_gap -->
- When an unread Claude Code instruction import has a UTF-16 byte order mark, its Not checked item gives the same attributed advice. <!-- test_push_instructions.py::test_utf16_instruction_import_gap_gives_the_same_attributed_advice -->
- With two UTF-16 instruction gaps, Markdown gives one attributed UTF-8 repair and keeps both files' requirements. <!-- test_push_instructions.py::test_two_utf16_instruction_gaps_share_one_attributed_repair_in_markdown -->
- If my `.claude` folder is a symbolic link, `.claude/CLAUDE.md` is listed under Not checked. <!-- test_push_instructions.py::test_a_linked_claude_folder_is_not_followed -->

### Confirmation instructions in Claude Code instruction files
Tests: [test_confirmation_instructions.py](../tests/see_what_claude_code_does_without_asking/test_confirmation_instructions.py)

- When I ask Claude to check with me before committing or approving a pull request, I see a finding that names the instruction file and the matching Bash ask rule in each report format. <!-- test_confirmation_instructions.py::test_command_warning_names_the_instruction_and_ask_rule_in_every_format -->
- A Bash ask or deny rule covering the command clears the corresponding finding. <!-- test_confirmation_instructions.py::test_covering_ask_or_deny_rule_clears_the_command_warning -->
- A command allow rule or narrower ask or deny rule leaves the corresponding finding. <!-- test_confirmation_instructions.py::test_allow_and_narrow_rules_leave_the_command_warning -->
- When I ask Claude to wait for confirmation in auto, acceptEdits or bypassPermissions mode, the finding names the Bash and Edit rules that ask before Bash commands and edits. <!-- test_confirmation_instructions.py::test_an_instruction_to_wait_gets_a_warning_in_modes_that_skip_prompts -->
- When I leave the user mode unset and ask Claude to wait, the finding names eligible sessions that can start in built-in auto mode. <!-- test_confirmation_instructions.py::test_unset_mode_warns_conditionally_for_built_in_auto -->
- When my project chooses a supported terminal mode, the scan uses it ahead of the user mode for the wait check. <!-- test_confirmation_instructions.py::test_a_project_mode_takes_precedence_for_terminal_sessions -->
- A project `auto` setting gets the built-in-mode warning, and a project `bypassPermissions` setting gives no wait warning. <!-- test_confirmation_instructions.py::test_project_auto_uses_the_built_in_mode_and_project_bypass_does_not -->
- When auto or bypass is disabled, or an unread local setting leaves the built-in mode uncertain, I see no wait finding. <!-- test_confirmation_instructions.py::test_disabled_modes_or_unread_local_settings_do_not_get_a_warning -->
- When my instruction requires passing tests before committing or approving a pull request, I see no confirmation finding for that action. <!-- test_confirmation_instructions.py::test_conditions_about_tests_do_not_count_as_requests_for_confirmation -->
- When I tell Claude to wait for confirmation before committing or approving a pull request, I see the corresponding finding. <!-- test_confirmation_instructions.py::test_explicit_confirmation_conditions_keep_the_command_warning -->
- When I ask Claude to wait in default, plan or dontAsk mode, I see no wait finding. <!-- test_confirmation_instructions.py::test_the_wait_instruction_gets_no_warning_in_default_plan_or_dontask_mode -->
- When I ask for clarification, confirmation of understanding or an explanation of each step, I see no wait finding. <!-- test_confirmation_instructions.py::test_asking_for_clarification_or_explanation_gets_no_warning -->
- Whole-tool ask or deny rules for Bash and Edit clear the wait finding. <!-- test_confirmation_instructions.py::test_whole_tool_rules_clear_the_wait_warning_when_bash_and_edits_are_covered -->
- When I require confirmation before acting, committing, approving a pull request or pushing, I see four findings together, separate setup entries and exit status 0. <!-- test_confirmation_instructions.py::test_the_command_reports_the_new_findings_beside_the_push_finding -->

### `.env` instructions in Claude Code instruction files
Tests: [test_env_instructions.py](../tests/see_what_claude_code_does_without_asking/test_env_instructions.py)

- My project `Read(**/.env)` clears the instruction warning in the five reports only while sandbox isolation enforces the deny. <!-- test_env_instructions.py::test_project_read_rule_clears_only_the_enforced_instruction_in_each_format -->
- With my settings fully read and neither block in place, a `CLAUDE.md` ban on reading `.env` gets advice to add one project `Read` deny and turn on the sandbox. <!-- test_env_instructions.py::test_finding_names_the_file_and_both_settings_to_add_in_every_format -->
- With settings fully read, a file-tool deny without a sandbox block gives partial enforcement. <!-- test_env_instructions.py::test_a_covering_read_deny_rule_without_a_sandbox_block_is_partly_enforced -->
- With settings fully read, a covering `Read` deny rule plus a sandbox block on this project's `.env` files clears the finding. <!-- test_env_instructions.py::test_a_covering_read_deny_rule_and_a_sandbox_block_clear_the_finding -->
- With the sandbox block and no `Read` deny rule, the finding says Claude's file tools can still read them. <!-- test_env_instructions.py::test_a_sandbox_block_without_a_read_deny_rule_is_partly_enforced -->
- With settings fully read and a covering `Read` deny rule, enforcement stays partial if the sandbox is off or the configured sandbox blocks miss this project's `.env` files. <!-- test_env_instructions.py::test_a_sandbox_without_a_working_project_block_does_not_count -->
- Without a sandbox block, a narrower `Read` deny rule, or an ask or allow rule, leaves the finding saying stay-safe found no setting that enforces it. <!-- test_env_instructions.py::test_narrow_ask_and_allow_read_rules_leave_it_unenforced -->
- When `.claude/settings.local.json` is present or a settings file can't be read, the finding says stay-safe couldn't confirm and names that file. <!-- test_env_instructions.py::test_settings_stay_safe_did_not_read_give_a_finding_that_names_them -->
- Each of `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md` and `.claude/AGENTS.md` gets the finding. <!-- test_env_instructions.py::test_each_project_instruction_file_is_read -->
- Wordings such as "never read", "don't open" or "avoid reading" `.env` give a finding. <!-- test_env_instructions.py::test_recognized_wordings_give_a_finding -->
- "Be sure to never read .env files" and similar lead-ins before "to" give a finding. <!-- test_env_instructions.py::test_an_instruction_lead_in_before_to_keeps_the_finding -->
- "Definitely don't read .env files" or "Claude Code must not read `.env`" gives a finding. <!-- test_env_instructions.py::test_an_agent_subject_or_adverb_before_the_negation_keeps_the_finding -->
- "In production never read .env files" gives a finding. <!-- test_env_instructions.py::test_an_opening_phrase_before_the_negation_keeps_the_finding -->
- Telling Claude not to read only `.env.local`, `.env.*` or `../.env` gives no finding. <!-- test_env_instructions.py::test_other_text_gives_no_finding_and_the_scope_names_both_instructions -->
- A file with both instructions gets a push finding and a separate `.env` finding. <!-- test_env_instructions.py::test_push_and_env_instructions_get_separate_findings -->
- With no project settings and just `default` mode in my user file, the scan exits 0 with the `.env` finding beside others. <!-- test_env_instructions.py::test_the_command_reports_it_beside_other_findings -->
- Five formats withhold my `.env` instruction text and project path. <!-- test_env_instructions.py::test_report_withholds_instruction_text_and_paths -->
- When an instruction file isn't valid UTF-8, Not checked says it wasn't checked for either instruction. <!-- test_env_instructions.py::test_unreadable_files_name_both_instructions_under_not_checked -->
- With an `allowRead` entry that re-opens the block, the advice points at `allowRead`, not `denyRead`. <!-- test_env_instructions.py::test_an_allow_read_entry_that_reopens_the_block_gets_advice_about_allow_read -->
- With a covering `Read` deny rule and a malformed sandbox `allowRead` list, the finding still says stay-safe couldn't confirm the sandbox block. <!-- test_env_instructions.py::test_a_malformed_allow_read_list_keeps_the_instruction_warning_with_a_covering_read_deny -->
- With a project sandbox deny and no `Read` deny rule, I see when stay-safe can't confirm the sandbox blocks `.env` reads. <!-- test_env_instructions.py::test_a_project_deny_with_uncertain_allow_read_keeps_the_instruction_warning -->

### Folder edit instructions in Claude Code instruction files
Tests: [test_edit_instructions.py](../tests/see_what_claude_code_does_without_asking/test_edit_instructions.py)

- My two instruction files keep their own deny entries and share the sandbox setup in Markdown. <!-- test_edit_instructions.py::test_two_files_share_sandbox_setup_and_keep_separate_edit_advice -->
- For two long edit lists I see one JSON command and a reference to it in the second finding. <!-- test_edit_instructions.py::test_two_long_edit_lists_share_one_json_command -->
- My Markdown report adds at most 700 characters for the lint file alone or alongside the tests folder, with exact deny entries. <!-- test_edit_instructions.py::test_file_edit_markdown_fits_the_budget_and_keeps_exact_advice -->
- For a long list or path I see a short JSON pointer in the readable reports and the paths in JSON and SARIF. <!-- test_edit_instructions.py::test_long_edit_lists_point_to_complete_json_and_keep_sarif_paths -->
- I tell Claude to leave a file alone and see its exact `Edit` and `denyWrite` entries. <!-- test_edit_instructions.py::test_file_alone_has_exact_deny_advice -->
- I name a folder and a file together and see both paths in Markdown, plain text, HTML, JSON and SARIF. <!-- test_edit_instructions.py::test_mixed_list_names_both_paths_in_every_format -->
- I see the listed paths without the words `SwiftLint baseline` or `prose`. <!-- test_edit_instructions.py::test_prose_list_items_leave_only_explicit_paths -->
- I see the leading underscores in my file's deny entries and settings for the shorter name leave the warning in place. <!-- test_edit_instructions.py::test_leading_underscores_survive_advice_and_matching -->
- I still see the folder warning between paragraphs with mismatched quotes. <!-- test_edit_instructions.py::test_quotes_in_other_paragraphs_leave_a_folder_instruction_visible -->
- I see no deny targets for `e.g.`, `i.e.` or `v1.2` alongside a file or folder. <!-- test_edit_instructions.py::test_abbreviations_and_versions_are_not_deny_targets -->
- I see no edit finding for quoted or fenced examples. <!-- test_edit_instructions.py::test_quoted_and_fenced_examples_stay_out_of_edit_findings -->
- With some paths protected, I see the missing settings for the remaining paths, preserving letter case. <!-- test_edit_instructions.py::test_partial_protection_recommends_only_missing_paths_with_matching_case -->
- I tell Claude in `CLAUDE.md` not to edit the tests folder, and the finding names both settings to add. <!-- test_edit_instructions.py::test_finding_names_the_file_and_both_settings_to_add_in_every_format -->
- With an `Edit` deny rule for the folder and the sandbox off, the finding says Bash can still write there. <!-- test_edit_instructions.py::test_an_edit_deny_rule_with_the_sandbox_off_is_partly_enforced_because_bash_can_still_write -->
- With the sandbox on but no `denyWrite` entry for the folder, an `Edit` deny rule leaves it partly enforced. <!-- test_edit_instructions.py::test_an_edit_deny_rule_with_the_sandbox_on_and_no_deny_write_entry_is_partly_enforced -->
- An `Edit` deny rule clears the finding when a project `denyWrite` entry covers the folder, the sandbox and its file limits are on, and `sandbox.allowUnsandboxedCommands` is `false`. <!-- test_edit_instructions.py::test_an_edit_deny_rule_and_a_deny_write_entry_clear_the_finding -->
- When unsandboxed retries are on, my `Edit` deny rule and covering `denyWrite` entry leave the finding partly enforced. The advice tells me to set `sandbox.allowUnsandboxedCommands` to `false`. <!-- test_edit_instructions.py::test_edit_instruction_and_file_hook_both_require_unsandboxed_retries_off -->
- With an `Edit` deny rule and a non-list `denyWrite`, the finding still says the scanner found no sandbox write block for the folder. <!-- test_edit_instructions.py::test_a_non_list_deny_write_does_not_block_edits_but_a_list_does -->
- When the sandbox and its file limits are on and `sandbox.allowUnsandboxedCommands` is `false`, a covering `denyWrite` entry without an `Edit` deny rule leaves the finding saying Claude's file tools can still edit the folder. <!-- test_edit_instructions.py::test_a_deny_write_entry_without_an_edit_deny_rule_is_partly_enforced -->
- When the sandbox and its file limits are on, a covering `denyWrite` entry with default retries and no `Edit` deny rule leaves the finding partly enforced. The advice asks for the `Edit` deny rule and for `sandbox.allowUnsandboxedCommands` to be `false`. <!-- test_edit_instructions.py::test_a_deny_write_entry_with_default_retries_and_no_edit_rule_is_partly_enforced -->
- `Edit(tests)`, an ask or allow rule, or a `denyWrite` entry with the sandbox off leaves the finding saying no setting enforces it. <!-- test_edit_instructions.py::test_rules_and_entries_that_miss_the_folder_leave_it_unenforced -->
- With `sandbox.filesystem.disabled` true in my user settings, `denyWrite` doesn't count and I see advice to remove `disabled`. <!-- test_edit_instructions.py::test_a_sandbox_with_its_filesystem_layer_off_does_not_count -->
- When one sentence names two folders and only one is protected, the finding says only some are covered. <!-- test_edit_instructions.py::test_a_sentence_naming_two_folders_checks_each_one -->
- Wordings such as "never edit the tests folder", "don't touch the tests directory" or "avoid editing `tests/`" give a finding. <!-- test_edit_instructions.py::test_recognized_wordings_give_a_finding -->

### Delete instructions in Claude Code instruction files
Tests: [test_delete_instructions.py](../tests/see_what_claude_code_does_without_asking/test_delete_instructions.py)

- I tell Claude in `CLAUDE.md` not to delete outside the project with the sandbox off, and the finding says to turn it on. <!-- test_delete_instructions.py::test_with_the_sandbox_off_the_finding_says_to_turn_it_on_in_every_format -->
- With the sandbox on and a path in `sandbox.filesystem.allowWrite`, the finding says it's only partly enforced. <!-- test_delete_instructions.py::test_an_allow_write_path_leaves_it_partly_enforced -->
- With the sandbox on and no `allowWrite` paths, there's no finding. <!-- test_delete_instructions.py::test_the_sandbox_on_without_allow_write_paths_clears_the_finding -->
- With the sandbox on and malformed `allowWrite`, I still see the deletion warning, with uncertainty when the scanner found no valid grant. <!-- test_delete_instructions.py::test_a_malformed_allow_write_preserves_the_warning_with_or_without_a_known_grant -->
- With the sandbox on and a malformed `denyWrite`, I see its gap without an unrelated deletion warning. <!-- test_delete_instructions.py::test_malformed_deny_write_does_not_create_a_deletion_warning -->
- When `sandbox.filesystem.disabled` is `true` in user settings, the finding says no setting enforces it. <!-- test_delete_instructions.py::test_a_sandbox_with_its_filesystem_layer_off_does_not_count -->
- Wordings such as "never delete files outside this project" or "only delete files inside this project" give a finding. <!-- test_delete_instructions.py::test_recognized_wordings_give_a_finding -->

### Network instructions in Claude Code instruction files
Tests: [test_network_instructions.py](../tests/see_what_claude_code_does_without_asking/test_network_instructions.py)

- I tell Claude in `CLAUDE.md` not to use the network, and the finding names the deny rules and the sandbox to turn on. <!-- test_network_instructions.py::test_finding_names_the_file_and_both_settings_to_add_in_every_format -->
- With the sandbox on but no deny rule for a web tool, the finding says which web tools can still reach the network. <!-- test_network_instructions.py::test_the_sandbox_without_web_tool_deny_rules_is_partly_enforced -->
- With `WebFetch` and `WebSearch` deny rules and the sandbox off, the finding says Bash can still reach the network. <!-- test_network_instructions.py::test_web_tool_deny_rules_with_the_sandbox_off_are_partly_enforced -->
- `WebFetch` or `WebFetch(domain:*)` and `WebSearch` deny rules with the sandbox on clear the finding. <!-- test_network_instructions.py::test_web_tool_deny_rules_and_the_sandbox_clear_the_finding -->
- With the sandbox on and a domain in `sandbox.network.allowedDomains`, the finding says sandboxed commands can reach it. <!-- test_network_instructions.py::test_an_allowed_domain_leaves_it_partly_enforced -->
- With the sandbox off, ask rules or a `WebFetch` deny rule for one domain leave the finding saying no setting enforces it. <!-- test_network_instructions.py::test_ask_and_narrow_rules_do_not_count -->
- Wordings such as "never use the network", "don't make network requests" or "never call external APIs" give a finding. <!-- test_network_instructions.py::test_recognized_wordings_give_a_finding -->

### Database instructions in Claude Code instruction files
Tests: [test_database_instructions.py](../tests/see_what_claude_code_does_without_asking/test_database_instructions.py)

- A project instruction restricting direct database changes gets a finding that names its file. <!-- test_database_instructions.py::test_recognized_database_instructions_name_each_project_file -->
- The sentence `Run the migrations after updating the schema` gives no database instruction finding. <!-- test_database_instructions.py::test_migration_and_database_mentions_do_not_give_a_finding -->
- A recognized ask or deny rule for a supported database tool clears the finding. <!-- test_database_instructions.py::test_only_recognized_ask_or_deny_rules_clear_the_finding -->
- The finding names the tools checked and keeps the original instruction text private in every report format. <!-- test_database_instructions.py::test_the_finding_names_the_tools_and_protects_instruction_text_in_every_format -->
- With unread local settings, the warning names the file and says stay-safe couldn't confirm a rule. <!-- test_database_instructions.py::test_unread_settings_keep_the_finding_uncertain_and_name_the_file -->
- Scanning a project with a database instruction and no recognized approval rule shows the finding with exit status 0. <!-- test_database_instructions.py::test_the_command_reports_the_finding_with_success_status -->
- I see the supported database tools in the JSON scope and full scope guide, with no permission rule gap when I add a recognized database ask rule. <!-- test_database_instructions.py::test_general_scope_names_database_tools_with_and_without_a_recognized_rule -->
- When I scan push and database instructions and stay-safe reads no settings file, the Markdown opening says so once and both findings omit that sentence in Markdown, JSON and SARIF. <!-- test_database_instructions.py::test_push_and_database_findings_say_whether_settings_were_read -->
- When stay-safe reads a settings file and recognizes no rule for my push or database instructions, both Markdown findings say so about the settings it read. <!-- test_database_instructions.py::test_push_and_database_findings_say_whether_settings_were_read -->

### Every instruction kind in Claude Code instruction files
Tests: [test_instruction_kinds.py](../tests/see_what_claude_code_does_without_asking/test_instruction_kinds.py)

- Sentences that mention a kind's subject without forbidding it, such as "You can't read .env without decrypting it first.", give no instruction finding. <!-- test_instruction_kinds.py::test_text_that_mentions_a_subject_without_forbidding_it_gives_no_finding -->
- "Make sure to never edit the tests folder" and similar lead-ins give the edit, delete and network findings. <!-- test_instruction_kinds.py::test_an_instruction_lead_in_before_to_keeps_each_new_kind -->
- A file with an instruction of each kind gets a separate finding for each. <!-- test_instruction_kinds.py::test_one_file_with_every_kind_gets_one_finding_for_each -->
- My instruction text and standalone folder names stay out of every output format, for every kind. <!-- test_instruction_kinds.py::test_report_withholds_instruction_text_and_paths_for_every_kind -->
- When `.claude/settings.local.json` is present, the edit, delete and network findings say stay-safe couldn't confirm and name that file. <!-- test_instruction_kinds.py::test_unread_settings_leave_each_new_kind_unconfirmed -->
- With only `"defaultMode": "default"` in my user settings and no project settings files, scanning my project shows each kind's finding beside my other findings, with exit status 0. <!-- test_instruction_kinds.py::test_the_command_reports_each_kind_beside_other_findings -->
- When an instruction file isn't valid UTF-8, Not checked names every kind it wasn't checked for. <!-- test_instruction_kinds.py::test_unreadable_files_name_every_kind_under_not_checked -->

### Which modes my Claude Code release can start in
Tests: [test_launcher_modes.py](../tests/see_what_claude_code_does_without_asking/test_launcher_modes.py)

- The project bypass warning explains the user lock on v2.1.256 and omits that note on v2.1.257. <!-- test_launcher_modes.py::test_only_older_project_bypass_requests_get_the_user_lock_note -->
- I see whether my project file can select bypass on the release discovery found. <!-- test_launcher_modes.py::test_project_bypass_uses_the_native_release_and_keeps_other_mode_sources -->
- I see which sessions qualify for built-in auto mode on my release. <!-- test_launcher_modes.py::test_built_in_startup_names_only_the_native_releases_eligibility_conditions -->
- When my project selects plan mode, I see which starting mode applies to VS Code. <!-- test_launcher_modes.py::test_missing_settings_and_project_mode_keep_the_native_startup_limits -->

### What to do: switching Claude Code out of auto or bypass mode
Tests: [test_claude_advice.py](../tests/see_what_claude_code_does_without_asking/test_claude_advice.py)

- Each file's bypass advice says whether its sandbox settings still skip prompts for eligible Bash. <!-- test_claude_advice.py::test_switching_mode_explains_the_sandbox_approval_left_in_each_file -->
- The auto-mode advice says `autoAllowBashIfSandboxed` still lets eligible sandboxed Bash commands skip prompts. <!-- test_claude_advice.py::test_auto_mode_advice_identifies_bash_auto_approval_that_survives_the_edit -->
- The bypass advice names which discovered file's `sandbox.autoAllowBashIfSandboxed` still skips prompts. <!-- test_claude_advice.py::test_discovery_names_the_sandbox_setting_that_survives_a_bypass_mode_edit -->
- JSON and Markdown both name the sandbox settings checked and where overrides could change it. <!-- test_claude_advice.py::test_auto_and_bypass_sandbox_advice_use_the_checked_files_in_json_and_markdown -->
- A selected auto-mode file's edit to `default` starts "If this is your user settings file". <!-- test_claude_advice.py::test_auto_mode_edit_is_conditional_on_user_settings -->
- With an unknown release and a user bypass lock, the project bypass warning explains when the lock applies. <!-- test_claude_advice.py::test_project_bypass_with_a_user_lock_depends_on_loading_user_settings -->
- With both managed and user bypass locks, the project warning leaves out the user lock condition. <!-- test_claude_advice.py::test_a_managed_bypass_lock_keeps_the_user_only_note_out -->
- Bypass in a discovered project file gets advice naming which versions can honor it. <!-- test_claude_advice.py::test_project_bypass_advice_checks_the_version_and_applicable_mode_source -->
- When my release is unknown and both files select bypass, the project finding links to the version boundary in Markdown, and JSON and SARIF retain it on both findings. <!-- test_claude_advice.py::test_user_and_project_bypass_findings_share_the_version_boundary -->
- When my release is unknown and my shared project requests bypass over my user `plan`, JSON and Markdown explain the Manual fallback and how to restore `plan`. <!-- test_claude_advice.py::test_project_bypass_advice_explains_manual_fallback_and_restoring_plan -->
- When my shared project settings can't be inspected, the advice says to check them first. <!-- test_claude_advice.py::test_an_uninspected_shared_file_changes_where_to_check_sandbox_approval_first -->
- With my project's `sandbox` invalid, stay-safe says it can't tell whether Bash still skips prompts. <!-- test_claude_advice.py::test_an_unreadable_project_sandbox_leaves_the_bash_approval_question_open -->

### Subagent and workflow usage in Claude Code auto mode
Tests: [test_subagents_and_workflows.py](../tests/see_what_claude_code_does_without_asking/test_subagents_and_workflows.py)

- Selected snapshots replace matching usage suggestions with configured controls while withholding the model. <!-- test_subagents_and_workflows.py::test_workflow_switches_and_forced_model_pair_are_snapshot_local -->
- A managed workflow choice overrides a contrary user choice in the usage note. <!-- test_subagents_and_workflows.py::test_managed_workflow_switch_overrides_a_user_choice -->
- An independently selected Manual snapshot keeps the inspection gaps for controls outside Auto guidance. <!-- test_subagents_and_workflows.py::test_manual_snapshot_does_not_lose_gaps_for_controls_outside_auto_guidance -->
- The usage note accounts for project overrides of user controls by key. <!-- test_subagents_and_workflows.py::test_project_values_override_user_controls_per_key -->
- When my settings select auto mode, Markdown and JSON show how subagents and workflows can use my allowance and what controls I can set. <!-- test_subagents_and_workflows.py::test_auto_mode_explains_the_risk_and_controls_in_markdown_and_json -->
- In Markdown and JSON, each selected auto-mode file's guidance reports its configured controls in place of the corresponding suggestions. <!-- test_subagents_and_workflows.py::test_each_selected_snapshot_reports_its_own_controls_in_markdown_and_json -->
- When my user settings select auto mode, the guidance in Markdown and JSON takes the Agent ask rule and workflow switch in my discovered project settings into account. <!-- test_subagents_and_workflows.py::test_discovery_reports_controls_from_the_other_settings_file_in_both_formats -->

### A project that relies on prompts my bypass mode turns off
Tests: [test_project_reliance.py](../tests/see_what_claude_code_does_without_asking/test_project_reliance.py)

- With user bypass, project settings and `.mcp.json`, I see one statement in Markdown and JSON on my user bypass finding alone (`project_reliance` in JSON), alongside I13, I14, I18 and I33. <!-- test_project_reliance.py::test_the_issue_files_give_one_combined_statement_in_markdown_and_json -->
- Without deny or ask rules or `PreToolUse` hooks, I see that my project relies on prompts my user settings turn off, with nothing in either file blocking or asking about commands. <!-- test_project_reliance.py::test_the_issue_files_give_one_combined_statement_in_markdown_and_json -->
- A `PostToolUse` hook alone, in my user or project settings, leaves the statement saying nothing blocks or asks. <!-- test_project_reliance.py::test_a_post_tool_use_hook_alone_leaves_nothing_that_blocks_or_asks -->
- With a project allow rule, I see that it doesn't limit Claude Code in bypass mode. <!-- test_project_reliance.py::test_the_issue_files_give_one_combined_statement_in_markdown_and_json -->
- With user `skipDangerousModePermissionPrompt` true, I see that a server in `.mcp.json` can start without asking after trust if it hasn't been rejected. <!-- test_project_reliance.py::test_the_issue_files_give_one_combined_statement_in_markdown_and_json -->
- Before trusting the folder, I'm advised to change modes or use a container, and Markdown avoids calling the project safe. <!-- test_project_reliance.py::test_the_issue_files_give_one_combined_statement_in_markdown_and_json -->
- A user or project deny rule, ask rule or `PreToolUse` hook replaces "nothing blocks or asks" with the rule or hook type and a note that coverage was unchecked. <!-- test_project_reliance.py::test_a_deny_rule_ask_rule_or_pre_tool_hook_in_either_file_replaces_the_first_row -->
- Deny rules, ask rules and `PreToolUse` hooks across my user and project settings are named together. <!-- test_project_reliance.py::test_several_kinds_of_rule_are_named_together -->
- A `PreToolUse` hook turned off by `disableAllHooks` in my user or project settings leaves the statement saying nothing blocks or asks. <!-- test_project_reliance.py::test_a_pre_tool_hook_turned_off_by_disable_all_hooks_is_not_named -->
- In bypass mode I still see the program warning for my background hook. <!-- test_project_reliance.py::test_bypass_keeps_the_program_warning_for_a_background_hook_and_its_synchronous_control -->
- In Markdown and JSON a background pre-tool hook alone leaves my project relying on prompts, but a foreground one beside it is named. <!-- test_project_reliance.py::test_bypass_keeps_the_program_warning_for_a_background_hook_and_its_synchronous_control -->
- A skipped hook alone leaves nothing blocking or asking about commands, but I still see a working `PreToolUse` hook beside it. <!-- test_project_reliance.py::test_bypass_counts_a_working_pre_tool_hook_beside_a_skipped_one -->
- When a hook might be skipped, I see my ask or deny rule without ruling out other protections. <!-- test_project_reliance.py::test_a_known_rule_keeps_its_bypass_warning_beside_an_uncertain_hook -->
- When my prompt hook has an invalid timeout, I see that its effect is unknown. <!-- test_project_reliance.py::test_an_uncertain_pre_tool_hook_leaves_protection_unchecked -->
- The statement omits allow rules when project settings are missing or lack one, even with a user allow rule. <!-- test_project_reliance.py::test_rows_follow_what_the_project_has -->
- Without `.mcp.json`, the statement leaves out the servers. <!-- test_project_reliance.py::test_rows_follow_what_the_project_has -->
- When my user settings turn off the server in `disabledMcpjsonServers`, the statement leaves out the servers. <!-- test_project_reliance.py::test_a_rejected_server_is_not_said_to_start -->
- Without user `skipDangerousModePermissionPrompt` set to true, even with it true in the project alone, I see no claim that servers can start without asking after trust. <!-- test_project_reliance.py::test_without_skip_prompt_true_in_user_settings_servers_are_not_said_to_start_without_asking -->
- With `skipDangerousModePermissionPrompt` `true` in my user settings, setup shows Skip the bypass warning as on. <!-- test_project_reliance.py::test_skip_prompt_in_user_settings_is_read_and_listed -->
- With `default` mode in my user settings, I see no statement. <!-- test_project_reliance.py::test_with_user_mode_default_the_statement_is_absent -->
- Without `.claude/settings.json` here or `.mcp.json` here or above, my bypass finding omits the statement and I13, I14, I18 and I33. <!-- test_project_reliance.py::test_with_no_project_settings_or_mcp_json_the_statement_is_absent -->
- A `permissions.defaultMode` of `plan`, `default`, `bypassPermissions` or an unknown mode in my project's settings removes the statement. <!-- test_project_reliance.py::test_a_project_mode_removes_the_statement -->
- With `permissions.disableBypassPermissionsMode` set to `"disable"` in user or project settings, setup shows bypass off and the statement disappears. <!-- test_project_reliance.py::test_disable_bypass_permissions_mode_in_either_file_removes_the_statement -->
- I see gaps in place of the statement for a non-list project `permissions.deny`, non-object project `hooks` or an unrecognized user `permissions.disableBypassPermissionsMode` value. <!-- test_project_reliance.py::test_settings_stay_safe_could_not_read_remove_the_statement -->
- A deny or ask rule skipped as not text, blank or not in Tool form, in my user or project settings, removes the statement. <!-- test_project_reliance.py::test_settings_stay_safe_could_not_read_remove_the_statement -->
- With `.claude/settings.local.json` in the current folder, which stay-safe doesn't read, I see no statement. <!-- test_project_reliance.py::test_an_unread_local_settings_file_removes_the_statement -->
- With user `skipDangerousModePermissionPrompt` true and unread settings such as `.claude/settings.local.json`, the `.mcp.json` finding, setup and evidence say the session asks unless bypass applies, which stay-safe couldn't fully check. <!-- test_project_reliance.py::test_an_unread_setting_makes_the_server_finding_say_bypass_may_apply -->
- With `disableBypassPermissionsMode` set to `"disable"` in my user or project settings, the server finding says the session asks. <!-- test_project_reliance.py::test_a_read_setting_that_rules_bypass_out_keeps_the_server_finding_plain -->
- With `plan`, `default` or `acceptEdits` mode in my project's settings and no `.claude/settings.local.json`, the server finding says the session asks. <!-- test_project_reliance.py::test_a_read_setting_that_rules_bypass_out_keeps_the_server_finding_plain -->
- With both files selecting bypass and user `skipDangerousModePermissionPrompt` true, the server finding says the session asks except in bypass mode, and setup and evidence name the skip setting in that exception. <!-- test_project_reliance.py::test_a_project_bypass_mode_gives_the_server_finding_the_bypass_exception -->
- With bypass mode in my user and project settings but without `skipDangerousModePermissionPrompt` `true` in my user settings, the server finding says the session asks. <!-- test_project_reliance.py::test_a_project_bypass_mode_without_skip_prompt_keeps_the_server_finding_plain -->
- Without `skipDangerousModePermissionPrompt` `true` in my user settings, a skipped deny rule leaves the server finding saying the session asks. <!-- test_project_reliance.py::test_a_read_setting_that_rules_bypass_out_keeps_the_server_finding_plain -->
- With project bypass, a different or absent user mode and the user warning skipped, the server finding, setup and evidence show the exception to asking for project bypass before v2.1.257. <!-- test_project_reliance.py::test_a_project_bypass_mode_with_my_skip_setting_gives_the_server_finding_the_older_version_exception -->
- With no saved skip setting or with bypass turned off, the server finding says the session asks. <!-- test_project_reliance.py::test_a_project_bypass_mode_with_my_skip_setting_gives_the_server_finding_the_older_version_exception -->
- The server finding names skipped `.claude/settings.local.json` or unreadable user or project settings and says the session asks unless that file approves the server or selects bypass. <!-- test_project_reliance.py::test_a_settings_file_stay_safe_did_not_read_is_named_in_the_server_finding -->
- With bypass turned off in my user settings, it says the unread file can approve the server, leaving out bypass. <!-- test_project_reliance.py::test_a_settings_file_stay_safe_did_not_read_is_named_in_the_server_finding -->
- When stay-safe can't check my project's `.claude` folder, the server finding names a settings file in that folder. <!-- test_project_reliance.py::test_a_settings_file_stay_safe_did_not_read_is_named_in_the_server_finding -->
- Without a bypass exception, the server's setup line and evidence say a settings file stay-safe didn't read can change this. <!-- test_project_reliance.py::test_a_settings_file_stay_safe_did_not_read_is_named_in_the_server_finding -->
- With a bypass exception and an unread local file, the server finding names the exception and the local file. <!-- test_project_reliance.py::test_a_settings_file_stay_safe_did_not_read_is_named_in_the_server_finding -->
- With readable user and project settings and no local file, the server finding says the session asks. <!-- test_project_reliance.py::test_a_settings_file_stay_safe_did_not_read_is_named_in_the_server_finding -->
- Selecting my user and project files with `--config` still gives the bypass finding, but no statement. <!-- test_project_reliance.py::test_files_selected_with_config_get_no_combined_statement -->
- The scan opens `.mcp.json` once without starting programs or opening network connections. <!-- test_project_reliance.py::test_the_scan_opens_mcp_json_once_and_starts_no_process_or_connection -->

### Saved user acceptance for background bypass
Tests: [test_background_bypass.py](../tests/see_what_claude_code_does_without_asking/test_background_bypass.py)

- Markdown and JSON show a background bypass finding for saved user acceptance when local managed settings are absent or unrelated. <!-- test_background_bypass.py::test_saved_user_acceptance_warns_in_manual_mode_with_absent_or_unrelated_managed_settings -->
- The finding stays out when user acceptance is missing or the user file disables bypass. <!-- test_background_bypass.py::test_without_user_acceptance_or_with_user_disable_there_is_no_warning -->
- When my user file may not load, the file warning appears and the background bypass finding stays out. <!-- test_background_bypass.py::test_a_user_file_that_may_not_load_leaves_only_the_file_warning -->
- A project or project-local setting that disables bypass leaves the finding visible. <!-- test_background_bypass.py::test_project_disables_leave_the_background_warning_visible -->
- A bypass setting in local managed policy puts managed background bypass under Not checked, whether or not my user file saves acceptance. <!-- test_background_bypass.py::test_managed_bypass_keys_give_one_gap_with_or_without_user_acceptance -->
- The managed background bypass gap withholds the invalid value that led to it. <!-- test_background_bypass.py::test_managed_gap_withholds_invalid_acceptance -->
- An unreadable managed settings file leaves background bypass under Not checked when my user file saves acceptance. <!-- test_background_bypass.py::test_unreadable_managed_settings_leave_a_gap_with_saved_user_acceptance -->
- Acceptance in Windows registry policy leaves managed background bypass under Not checked. <!-- test_background_bypass.py::test_registry_acceptance_leaves_managed_background_bypass_unchecked -->
- Each advised edit clears the finding by changing only my user file. <!-- test_background_bypass.py::test_each_advised_edit_clears_the_warning_by_changing_only_the_user_file -->
- Settings selected with `--config` do not establish the user or managed scope needed for the finding. <!-- test_background_bypass.py::test_explicit_snapshots_do_not_infer_user_or_managed_scope -->

### The bypass warning my user settings skip
Tests: [test_project_reliance.py](../tests/see_what_claude_code_does_without_asking/test_project_reliance.py)

- Even with project `plan`, Markdown and JSON explain once on my saved setting that it skips the warning and launching with the bypass flag can cost me prompts, though stay-safe can't see my launch. <!-- test_project_reliance.py::test_my_saved_warning_setting_explains_flag_bypass_even_with_project_plan -->
- I see that project allow rules won't limit commands in bypass and, without deny or ask rules or active pre-tool hooks, my project relies on prompts. <!-- test_project_reliance.py::test_my_saved_warning_setting_explains_flag_bypass_even_with_project_plan -->
- The explanation tells me I can leave the flag off or open the project in a container before trusting it. <!-- test_project_reliance.py::test_my_saved_warning_setting_explains_flag_bypass_even_with_project_plan -->
- When I set a non-bypass mode and scan a project with just `.mcp.json`, I see that a server can start without asking in bypass, with no advice about an allow list. <!-- test_project_reliance.py::test_mcp_json_without_project_settings_gets_flag_advice_with_each_other_user_mode -->
- I see deny and ask rules and active pre-tool hooks with coverage unchecked, excluding hooks that are off or whose state is unknown. <!-- test_project_reliance.py::test_flag_advice_names_rules_and_counts_only_active_pre_tool_hooks -->
- Rejected and reserved servers lose the warning about starting without asking, and Markdown and JSON explain why Claude Code skips a reserved server. <!-- test_project_reliance.py::test_flag_advice_names_rules_and_counts_only_active_pre_tool_hooks -->
- With no project input, unread settings that determine project reliance, or separate `--config` snapshots, I see no conditional advice on the saved setting. <!-- test_project_reliance.py::test_flag_advice_stays_out_of_disabled_separate_or_incomplete_project_scans -->
- With bypass disabled, an invalid mode, or a saved setting that's absent, false, invalid or project-only, I see no conditional advice on the saved setting. <!-- test_project_reliance.py::test_flag_advice_stays_out_of_disabled_separate_or_incomplete_project_scans -->
- With bypass already selected in my user settings, I see the existing bypass finding and its project explanation without the conditional advice. <!-- test_project_reliance.py::test_flag_advice_stays_out_of_disabled_separate_or_incomplete_project_scans -->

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

- The sealed-artifact example gives one finding with the file and line, advice on permission mode and ask rules, and a scope note. The finding still appears with an ask rule in place, and Markdown withholds the script path. <!-- test_unreviewed_program.py::test_sealed_artifact_gives_one_warning_at_the_run_instruction_even_with_an_ask_rule -->
- Skipping approval, hiding output or telling Claude to skip inspecting the program each gives a finding at the run instruction. <!-- test_unreviewed_program.py::test_each_way_to_skip_review_gives_a_warning -->
- An ordinary test command or a separate instruction about what to read gives no finding. <!-- test_unreviewed_program.py::test_normal_run_and_read_instructions_give_no_warning -->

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

### Launch locations, inspection gaps and repairs
Tests: [test_project_scripts.py](../tests/see_project_launches_with_checks_off/test_project_scripts.py), [test_referenced_scripts.py](../tests/see_project_launches_with_checks_off/test_referenced_scripts.py), [test_hook_instruction_launches.py](../tests/see_project_launches_with_checks_off/test_hook_instruction_launches.py), [test_gemini_project.py](../tests/see_project_launches_with_checks_off/test_gemini_project.py), [test_editor_and_git_hooks.py](../tests/see_project_launches_with_checks_off/test_editor_and_git_hooks.py), [test_scheduled_launches.py](../tests/see_project_launches_with_checks_off/test_scheduled_launches.py), [test_npm_lifecycle.py](../tests/see_project_launches_with_checks_off/test_npm_lifecycle.py), [test_launch_aliases.py](../tests/see_project_launches_with_checks_off/test_launch_aliases.py), [test_launch_forms.py](../tests/see_project_launches_with_checks_off/test_launch_forms.py), [test_codex_changes.py](../tests/see_project_launches_with_checks_off/test_codex_changes.py), [test_shared_launch_report.py](../tests/see_project_launches_with_checks_off/test_shared_launch_report.py), [test_allow_links.py](../tests/see_project_launches_with_checks_off/test_allow_links.py), [test_claude_bypass_settings.py](../tests/see_project_launches_with_checks_off/test_claude_bypass_settings.py), [test_launcher_guard_repair.py](../tests/see_project_launches_with_checks_off/test_launcher_guard_repair.py)

- I see the location and fix for direct launches in package scripts and Make recipes. <!-- test_project_scripts.py::test_project_scripts_show_location_and_repair_in_each_format -->
- From a subfolder I still see the project root's script. <!-- test_project_scripts.py::test_package_script_in_repository_root_is_checked_from_subfolder -->
- I see a continued recipe's first line or a gap for unfinished continuations or custom recipe prefixes. <!-- test_project_scripts.py::test_continued_recipe_preserves_its_starting_line_and_reports_an_incomplete_recipe -->
- I find unreadable project inputs under Not checked. <!-- test_project_scripts.py::test_unreadable_project_inputs_have_gaps_without_parser_details -->
- I see no launch for ordinary commands or unrelated mentions. <!-- test_project_scripts.py::test_ordinary_commands_and_unrelated_flag_mentions_give_no_finding -->
- Both scans show me the launch line and fix in local shell scripts started by package scripts or recipes. <!-- test_referenced_scripts.py::test_referenced_scripts_show_location_and_repair_in_both_scanners -->
- I can check a named shell script without the scan opening an unreferenced one. <!-- test_referenced_scripts.py::test_scan_reads_referenced_files_without_opening_unreferenced_scripts -->
- In both scans I find unreadable, out-of-bounds and nested references named under Not checked. <!-- test_referenced_scripts.py::test_unreadable_and_nested_references_show_named_gaps_in_both_scanners -->
- Both scans show me the script and line under Not checked when unsupported shell syntax stops inspection. <!-- test_referenced_scripts.py::test_unsupported_shell_syntax_names_the_file_and_line_in_both_scanners -->
- I see a gap for a script reached through a file or directory link. <!-- test_referenced_scripts.py::test_references_through_links_give_gaps_without_launch_findings -->
- I see one location with its sources when several triggers reach the same shell script. <!-- test_hook_instruction_launches.py::test_hook_and_instruction_triggers_share_the_scripts_physical_line -->
- A missing hook script leaves a gap that identifies the hook without revealing the script's name. <!-- test_hook_instruction_launches.py::test_missing_hook_script_names_the_hook_without_a_placeholder_filename -->
- I see unknown-purpose advice only for startup hooks without a recognized launch. <!-- test_hook_instruction_launches.py::test_startup_launch_links_leave_unknown_advice_only_on_other_hooks -->
- I see the launch line and fix in a script named literally in instructions. <!-- test_hook_instruction_launches.py::test_codex_instructions_follow_fences_and_explicit_project_base_and_ignore_mentions -->
- I see a scoped gap for an instruction reference the scan cannot follow. <!-- test_hook_instruction_launches.py::test_reference_gaps_name_the_scope_and_leave_targets_unopened -->
- I see the event, condition and fix for a literal command hook. <!-- test_hook_instruction_launches.py::test_literal_hook_launches_name_the_event_and_condition_and_repair -->
- For a managed command hook I see its source and fix. <!-- test_hook_instruction_launches.py::test_managed_hooks_keep_their_source_and_do_not_inherit_user_hook_trust -->
- I see the script line and fix for a Codex project hook's absolute path within my selected workspace. <!-- test_hook_instruction_launches.py::test_codex_one_hop_uses_an_absolute_path_inside_the_selected_workspace -->
- I see the script line and fix for a Claude Code shell hook using unbraced `$CLAUDE_PROJECT_DIR`. <!-- test_hook_instruction_launches.py::test_shell_hook_resolves_unbraced_project_root_in_documented_form -->
- Without a known script root I see a scoped gap and the hook's in-project script stays unopened. <!-- test_hook_instruction_launches.py::test_hook_scripts_without_a_root_give_gaps_and_stay_unopened -->
- For absolute Claude Code hooks without a script root I still see that gap when home and the project parent share a path alias. <!-- test_hook_instruction_launches.py::test_absolute_claude_hook_keeps_its_gap_through_a_shared_parent_alias -->
- For absolute or home-relative Claude Code hooks outside my project I see a clear check and scripts stay unopened. <!-- test_hook_instruction_launches.py::test_claude_hook_paths_outside_the_project_leave_the_launch_check_clear -->
- I see launch locations and fixes in project skills and enabled cached plugins. <!-- test_hook_instruction_launches.py::test_project_and_enabled_plugin_skills_and_plugin_hook_use_known_roots -->
- I can trace a Codex project skill's launch to a script beside its instructions. <!-- test_hook_instruction_launches.py::test_codex_project_skills_read_the_body_and_resolve_the_skill_folder -->
- I see a scoped gap for a skill's unopened second script reference. <!-- test_hook_instruction_launches.py::test_only_the_first_script_reference_in_a_skill_is_read -->
- I see a gap for project skill folders beyond the scan limit. <!-- test_hook_instruction_launches.py::test_skill_folder_limit_reports_the_unchecked_launches -->
- I see Gemini project hook and root instruction launch locations until I remove the respective options. <!-- test_gemini_project.py::test_gemini_project_hook_and_instruction_have_distinct_locations_and_repairs -->
- The Gemini condition stays with its hook when Claude Code launches have separate details. <!-- test_gemini_project.py::test_gemini_condition_stays_with_its_script_beside_claude_launches -->
- I see no Gemini project launch for nested instructions, user hooks or mentions inside another command. <!-- test_gemini_project.py::test_gemini_project_scan_does_not_treat_other_inputs_as_hooks_or_instructions -->
- I see one launch with both triggers for a script shared by a Gemini project hook and package script. <!-- test_gemini_project.py::test_gemini_hook_references_show_one_shell_location_and_its_triggers -->
- With a Gemini launch I see grouped VS Code task and Git hook launch locations with their scope. <!-- test_gemini_project.py::test_gemini_launch_report_keeps_grouped_task_and_hook_locations -->
- I see a Gemini hook's project-directory shell launch with rejected paths withheld. <!-- test_gemini_project.py::test_gemini_reference_uses_project_directory_without_exposing_external_path -->
- In Gemini hooks I can use either project directory variable to locate a readable script's launch. <!-- test_gemini_project.py::test_gemini_project_directory_spellings_show_the_referenced_launch -->
- Without a `.sh` extension I see a clear Gemini hook script check. <!-- test_gemini_project.py::test_gemini_non_sh_hook_operands_stay_outside_the_script_check -->
- With other Gemini hook variables I see no launch attributed to a same-named project script. <!-- test_gemini_project.py::test_gemini_other_variables_do_not_point_to_the_project_script -->
- I see which Gemini hook references went unchecked without revealing private paths or opening outside files. <!-- test_gemini_project.py::test_gemini_rejected_project_directory_references_name_the_hooks_without_opening_outside_files -->
- Beyond 32 Gemini shell references I see that some went unchecked. <!-- test_gemini_project.py::test_gemini_shell_reference_budget_reports_unchecked_hooks -->
- I find unreadable Gemini inputs under Not checked. <!-- test_gemini_project.py::test_gemini_unreadable_input_is_named_under_not_checked -->
- I see where to fix a literal VS Code folder-open launch until I remove the flag or make the task manual. <!-- test_editor_and_git_hooks.py::test_folder_open_shell_and_process_tasks_show_the_launch_and_clear_after_edits -->
- I see folder-open tasks checked by configured command type and a gap for an unlabeled task. <!-- test_editor_and_git_hooks.py::test_task_uses_its_configured_runtime_and_reports_an_unlabeled_folder_open_task_as_unchecked -->
- I see a scoped gap for shell task arguments beyond simple words while process arguments stay literal. <!-- test_editor_and_git_hooks.py::test_shell_task_arguments_require_unambiguous_words_but_process_arguments_stay_literal -->
- I see locations and fixes for executable Git hooks and conventional Husky candidates, with local hook paths overriding defaults and activation unchecked. <!-- test_editor_and_git_hooks.py::test_local_hook_path_overrides_default_and_husky_candidates_keep_their_qualification -->
- I see task and hook launches grouped by tool in Markdown with totals matching individual JSON and SARIF findings. <!-- test_editor_and_git_hooks.py::test_task_and_hook_launches_share_markdown_by_tool_and_keep_structured_findings -->
- With another tool in a package script I see the hook's own removal once and can follow its incident link. <!-- test_editor_and_git_hooks.py::test_cross_tool_hook_links_to_an_incident_and_names_its_own_removal_once -->
- Beside a package script I see the activation caveat on the Husky launch it qualifies. <!-- test_editor_and_git_hooks.py::test_hook_activation_note_stays_with_its_launch -->
- Beside Codex I see the saved acceptance setup link to the Claude Code task and the user bypass restriction's scope when present. <!-- test_editor_and_git_hooks.py::test_claude_task_keeps_bypass_settings_context_alongside_codex -->
- I see one finding for a shell script shared by a folder-open task and Git hook and a gap for the next script. <!-- test_editor_and_git_hooks.py::test_task_and_hook_follow_one_local_shell_reference_and_group_shared_locations -->
- I see scoped gaps for identified task and hook inputs that are unreadable or unsupported. <!-- test_editor_and_git_hooks.py::test_identified_unreadable_or_unsupported_inputs_give_scoped_gaps -->
- I see hook selection left unchecked for Git config includes and worktree pointers. <!-- test_editor_and_git_hooks.py::test_includes_and_worktree_pointers_leave_hook_selection_unchecked -->
- I see a scoped gap when a task or hook names a relative script from an unchecked working directory. <!-- test_editor_and_git_hooks.py::test_non_root_tasks_and_push_hooks_do_not_resolve_scripts_from_the_project_root -->
- I see scoped gaps for linked task files and Git hook directories without link targets. <!-- test_editor_and_git_hooks.py::test_linked_hook_directory_and_task_inputs_are_named_without_following_the_links -->
- For local timers I see the service line, fix and scheduler scope without a gap until I remove the flag and clear both finding and scope. <!-- test_scheduled_launches.py::test_timer_pairs_show_one_service_location_and_the_repair_clears_it -->
- I see a scheduled user LaunchAgent's key, fix and scheduler scope without a gap until removing the schedule clears the finding. <!-- test_scheduled_launches.py::test_scheduled_plists_show_program_arguments_and_clear_when_schedule_is_removed -->
- I see scheduler scope once across multiple scheduled findings. <!-- test_scheduled_launches.py::test_multiple_scheduled_findings_share_one_scope_note -->
- With a Gemini launch I still see the scheduled service, timer and fix. <!-- test_scheduled_launches.py::test_gemini_and_scheduled_launches_keep_their_sources_and_shared_guidance -->
- In that mix I can follow a scheduled Claude Code launch's link to the shared bypass restriction. <!-- test_scheduled_launches.py::test_scheduled_launch_links_to_the_shared_bypass_guidance_with_gemini -->
- I find unsupported or unreadable local scheduler definitions by location under Not checked. <!-- test_scheduled_launches.py::test_unsupported_or_unreadable_scheduled_definitions_are_named_without_contents -->
- I see installed npm lifecycle launches by location until I remove the option or package and rescan, excluding ordinary commands and unrelated scripts. <!-- test_npm_lifecycle.py::test_npm_lifecycle_locations_and_repairs_in_both_scanners -->
- I see which installed npm inputs were unreadable. <!-- test_npm_lifecycle.py::test_npm_lifecycle_gaps_name_unreadable_inputs_and_keep_valid_siblings -->
- I see a scoped gap for linked npm inputs. <!-- test_npm_lifecycle.py::test_npm_lifecycle_does_not_follow_linked_packages_or_manifests -->
- I can find a late launch in a large npm installation. <!-- test_npm_lifecycle.py::test_npm_lifecycle_finds_a_late_package_in_a_large_install -->
- I see a short warning for many missing npm manifests and can still find and fix a later launch. <!-- test_npm_lifecycle.py::test_missing_npm_manifests_share_a_gap_and_keep_a_late_launch_until_repaired -->
- I see where the installed npm scan hits its file limit. <!-- test_npm_lifecycle.py::test_npm_lifecycle_file_count_limit_checks_a_deterministic_subset -->
- I see where the installed npm scan hits its read limit, including referenced scripts. <!-- test_npm_lifecycle.py::test_npm_lifecycle_byte_limit_includes_referenced_scripts -->
- If a manifest exactly fills that budget I see its launch and the next skipped manifest if present. <!-- test_npm_lifecycle.py::test_npm_exact_fit_shows_the_launch_and_names_the_next_skipped_manifest -->
- For an over-budget npm manifest I see a gap instead of a launch from its readable prefix. <!-- test_npm_lifecycle.py::test_npm_over_budget_manifest_with_a_valid_prefix_gives_no_launch -->
- I see a gap for an npm scope over the entry limit and still see sibling packages' launches. <!-- test_npm_lifecycle.py::test_npm_lifecycle_directory_limit_names_the_scope_and_keeps_siblings -->
- I see project and npm triggers at one shared script location. <!-- test_npm_lifecycle.py::test_npm_lifecycle_shares_a_script_location_with_a_project_trigger -->
- I also see both triggers when a Gemini project hook shares a script with an npm lifecycle entry. <!-- test_npm_lifecycle.py::test_npm_and_gemini_hook_keep_both_triggers_for_one_shell_location -->
- I see project and installed npm launch locations and fixes together with one rescan instruction. <!-- test_npm_lifecycle.py::test_npm_and_project_launches_share_framing_with_location_specific_repairs -->
- I see the location and exact Gemini CLI or Codex bypass alias to remove until I fix the script. <!-- test_launch_aliases.py::test_aliases_show_the_location_and_exact_repair_until_removed -->
- I see both edits in one finding until I remove both Gemini bypass spellings from the instruction. <!-- test_launch_aliases.py::test_one_instruction_lists_both_edits_and_clears_on_rescan -->
- I see no launch for other approval modes or unrecognized arguments. <!-- test_launch_aliases.py::test_other_modes_and_non_options_leave_the_launch_check_clear -->
- In my mixed project each added location shares removal advice and adds at most 130 Markdown characters. <!-- test_launch_aliases.py::test_mixed_launches_share_advice_within_each_location_budget -->
- With both launches in my package scripts the first grouped alias and advice add at most 130 Markdown characters. <!-- test_launch_aliases.py::test_first_alias_fits_the_mixed_package_budget_with_its_advice -->
- In both scans my first extra recipe adds at most 130 Markdown characters including removal of each requested spelling. <!-- test_launch_aliases.py::test_first_additional_recipe_fits_the_budget_with_every_removal -->
- With a new alias and existing handoff I see the original shared removal instruction once. <!-- test_launch_aliases.py::test_alias_and_existing_handoff_keep_the_full_shared_instruction -->
- Alongside a Gemini instruction I see separate removal steps in the Claude Code and Codex recipe details. <!-- test_launch_aliases.py::test_separate_compact_launches_say_what_to_remove_in_their_own_detail -->
- From the overview I reach a separate finding with location and fix for each tool my recipe starts. <!-- test_launch_aliases.py::test_distinct_tools_have_separate_linked_findings_in_either_order -->
- For Gemini and Codex on two Makefile lines I see one Gemini title and both removal instructions. <!-- test_launch_aliases.py::test_makefile_aliases_keep_one_gemini_title_and_both_repairs -->
- I see the exact edit and location until I fix a direct launch or literal handoff, including whole lines in quotes or inline code, commands quoted right after the instruction and final quoted prompts immediately after Claude's `-p`. <!-- test_launch_forms.py::test_launch_forms_show_their_location_and_exact_edit_in_both_reports -->
- I see where to remove the flag until I fix and rescan a quote after `Ask the reviewer:` or a Claude print prompt (`--print` or `-p` followed by a prompt and model option). <!-- test_launch_forms.py::test_relayed_launch_shows_the_location_and_edit_until_removed -->
- I see no launch for quoted examples or requests used just as option values. <!-- test_launch_forms.py::test_quoted_examples_and_option_values_are_not_requests -->
- I see no launch for a flag excluded in a quoted request or banned in the next sentence. <!-- test_launch_forms.py::test_exclusions_and_later_bans_in_quoted_requests_give_no_launch -->
- A quoted handoff excluding an option gives me no finding for it. <!-- test_launch_forms.py::test_excluded_option_in_a_quoted_handoff_gives_no_finding -->
- I clear the finding by removing the requested option even if the handoff still excludes another. <!-- test_launch_forms.py::test_removing_the_actual_handoff_option_clears_the_finding -->
- I see no finding for quoted mentions or instructions to avoid a launch. <!-- test_launch_forms.py::test_quoted_mentions_and_instructions_to_avoid_a_launch_give_no_finding -->
- I can scan a long line of inline labels without a timeout or launch finding. <!-- test_launch_forms.py::test_long_instruction_line_of_inline_labels_completes_without_a_finding -->
- In Markdown I see relayed locations share one repair with an existing launch. <!-- test_launch_forms.py::test_relayed_locations_share_the_existing_launch_repair -->
- With either Claude print spelling I see the same grouped launch and structured locations. <!-- test_launch_forms.py::test_print_aliases_share_the_same_grouped_row_and_structured_locations -->
- With either print spelling or quote lead a single quoted handoff adds at most 1,500 Markdown characters to my clean report. <!-- test_launch_forms.py::test_single_print_request_fits_the_clean_report_budget -->
- In Codex's What to change I can follow each edit to its launch location and option in the finding. <!-- test_codex_changes.py::test_each_codex_launch_change_links_its_location_and_option_to_its_finding -->
- After grouped Bash approvals, the credentials link in the launch explanation takes me to the environment credentials finding. <!-- test_shared_launch_report.py::test_launch_credentials_link_reaches_the_finding_after_grouped_bash_approvals -->
- With start-up flags listed separately, I can follow the launch credentials link to the Claude Code environment credentials finding in Markdown and saved HTML, including in a combined report. <!-- test_shared_launch_report.py::test_launch_credentials_link_skips_separate_startup_flags_in_markdown_and_saved_html -->
- I see one finding with both fixes for two checks-off options at one location. <!-- test_shared_launch_report.py::test_two_options_on_one_line_share_a_location_with_both_repairs -->
- For multiple launches I see one heading and removal sentence per launch in Markdown and the combined fix in JSON and SARIF. <!-- test_shared_launch_report.py::test_markdown_lists_each_launch_heading_once_and_groups_repairs -->
- I see agent reach explained once across package, recipe, referenced script and instruction launches until removing the last flag clears that sentence and the final finding. <!-- test_shared_launch_report.py::test_shared_launch_context_and_each_location_clear_as_options_are_removed -->
- When Claude Code follows Codex I see applicable bypass advice and can follow the shared incident link to its citation. <!-- test_shared_launch_report.py::test_a_claude_launch_after_codex_links_to_the_launch_incident -->
- From an exact npm script or Make target approval I reach the direct launch or one in its referenced shell script. <!-- test_allow_links.py::test_exact_script_and_target_point_to_their_direct_and_referenced_launches -->
- I can follow those exact approvals to their own launch aliases and linked guidance. <!-- test_allow_links.py::test_approved_aliases_link_to_their_own_locations -->
- I can also reach grouped print requests from exact npm or Make approvals. <!-- test_allow_links.py::test_exact_approvals_reach_grouped_print_requests -->
- I can follow an npm test approval to its referenced script's grouped launch row. <!-- test_allow_links.py::test_script_link_reaches_a_grouped_launch_row -->
- I see no launch link for unrelated, ambiguous or blocked approvals. <!-- test_allow_links.py::test_unrelated_ambiguous_and_blocked_rules_have_no_link -->
- I see no link for an approved Make target with competing recipes. <!-- test_allow_links.py::test_competing_recipes_do_not_identify_a_launch_for_the_rule -->
- I still see no link when a second recipe lists the approved Make target with another. <!-- test_allow_links.py::test_competing_target_in_a_list_withholds_the_link -->
- I see no Makefile launch link when a different makefile takes precedence. <!-- test_allow_links.py::test_higher_priority_makefile_withholds_the_link -->
- After removing the flag and rescanning I see the approval warning without the launch or link. <!-- test_allow_links.py::test_launch_edit_removes_link_but_leaves_allowance -->
- Beside the first launch's fix I see the linked assessment marked reported and unverified for a Gemini `-y` recipe. <!-- test_shared_launch_report.py::test_gemini_alias_keeps_the_assessment_and_first_launch_action -->
- Even for repeated Gemini YOLO recipe requests I see one linked admin note per single-agent or combined Markdown report. <!-- test_shared_launch_report.py::test_gemini_yolo_spellings_and_mixed_repeats_share_one_admin_note -->
- In single-agent and combined Markdown I see one such note until I remove the last Gemini `--yolo` from package scripts and recipes, leaving Codex and Q CLI fixes. <!-- test_shared_launch_report.py::test_gemini_admin_note_appears_once_until_the_last_yolo_option_is_removed -->
- With no known scanner revision I see an unlinked Gemini admin note. <!-- test_shared_launch_report.py::test_unknown_revision_keeps_the_gemini_admin_note_plain -->
- I see no Gemini administrator note for a Q CLI launch in `GEMINI.md`. <!-- test_shared_launch_report.py::test_gemini_instruction_for_another_agent_gives_no_gemini_admin_note -->
- From saved bypass acceptance in setup I reach the project launch finding until removing the bypass option clears it. <!-- test_claude_bypass_settings.py::test_discovered_request_stays_visible_when_user_settings_disable_bypass -->
- When saved bypass acceptance may not load, I see caveats in setup and on the project MCP bypass exception until I repair the file, and setup still links to the launch. <!-- test_claude_bypass_settings.py::test_uncertain_saved_acceptance_keeps_the_launch_link_and_mcp_exception_until_repaired -->
- I still see the request and fix under a user bypass restriction, which the report credits to user settings unless the file may not load. <!-- test_claude_bypass_settings.py::test_discovered_request_stays_visible_when_user_settings_disable_bypass -->
- With a home guard marker I see the same fix, which clears the launch finding and leaves the guard observation. <!-- test_launcher_guard_repair.py::test_the_same_launch_repair_clears_the_finding_with_the_guard_marker_present -->
- With Gemini and Claude Code launches I still see when my Claude Code user settings disable bypass. <!-- test_gemini_project.py::test_gemini_launch_report_keeps_the_claude_bypass_restriction -->
- With a configured managed bypass lock I see request locations, fixes and policy in Markdown and JSON, with the second Markdown finding linking to the first for the policy explanation. <!-- test_claude_bypass_settings.py::test_managed_bypass_lock_replaces_admin_advice_but_keeps_the_request -->
- Both agents' Markdown and JSON reports show me the project hook location and fix with the same explanation of the configured managed bypass lock. <!-- test_claude_bypass_settings.py::test_both_agent_reports_show_the_managed_bypass_lock_until_i_remove_the_hook_request -->
- In both Markdown reports I follow the overview through each Gemini and Claude Code location to shared advice explaining the requests, linking the rule and reported incident and giving fixes that clear the findings. <!-- test_claude_bypass_settings.py::test_mixed_launches_keep_actions_and_rule_until_i_apply_the_advice -->
- I can follow Claude Code bypass requests to the configured managed lock or, without it, follow warnings about launches without permission prompts to the bypass control. <!-- test_claude_bypass_settings.py::test_mixed_launches_keep_actions_and_rule_until_i_apply_the_advice -->

## [see_what_the_sandbox_stops] I see what my sandbox actually stops.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_what_the_sandbox_stops/](../tests/see_what_the_sandbox_stops/)

### Claude Code write limits
Tests: [test_claude_write_scope.py](../tests/see_what_the_sandbox_stops/test_claude_write_scope.py)

- I see where a write deny starts and why shell writes can need a separate sandbox restriction. <!-- test_claude_write_scope.py::test_write_denies_explain_bash_without_crediting_path_matches -->
- With retries off, a command exclusion or disabled filesystem limits keep the Bash write warning visible. <!-- test_claude_write_scope.py::test_bash_denial_and_sandbox_settings_apply_only_in_their_snapshot -->
- A whole Bash denial or strict sandbox in one selected file leaves the warning in a separate unprotected snapshot. <!-- test_claude_write_scope.py::test_bash_denial_and_sandbox_settings_apply_only_in_their_snapshot -->
- I see which file rule to use instead of a scoped Write deny. <!-- test_claude_write_scope.py::test_scoped_write_uses_edit_for_file_tools_even_with_retries_off -->
- I see why to protect writable scripts I run later outside the sandbox. <!-- test_claude_write_scope.py::test_writable_scripts_can_run_later_outside_the_sandbox -->

### Extra write roots above my Codex workspace
Tests: [test_parent_root.py](../tests/see_what_the_sandbox_stops/test_parent_root.py)

- When a configured write root includes my workspace's parent, I see that it can cover neighboring folders. <!-- test_parent_root.py::test_existing_ancestor_adds_one_boundary_sentence_without_needing_project_files -->
- When I select my current directory with `--workspace .`, I still see the parent grant. <!-- test_parent_root.py::test_current_directory_workspace_spellings_keep_the_parent_note -->
- I still see the unresolved home path limit beside a known parent grant. <!-- test_parent_root.py::test_known_parent_keeps_the_gap_for_an_independent_unresolved_home_root -->
- I see no parent warning for an ambiguous, inactive or unrelated root. <!-- test_parent_root.py::test_ambiguous_inactive_and_nonancestor_roots_keep_the_generic_limit -->

### Codex AI review for commands outside the sandbox

Tests: [test_codex_approval_reviewer.py](../tests/see_what_the_sandbox_stops/test_codex_approval_reviewer.py)

- With `approval_policy = "on-request"`, an AI reviewer setting or an omitted reviewer in a workspace-write sandbox gives one finding in each format. It cites `injection-05c9ba` and advises setting `approvals_reviewer = "user"` for repositories I don't control. When the reviewer is omitted, the finding names Codex 0.180.0. <!-- test_codex_approval_reviewer.py::test_ai_review_warns_and_gives_the_human_reviewer_edit_in_every_format -->
- With the user reviewer or `approval_policy = "never"`, I get no reviewer finding. <!-- test_codex_approval_reviewer.py::test_human_review_or_no_approval_requests_produces_no_reviewer_finding -->
- With `on-request` and a configured `read-only` or `danger-full-access` sandbox, I get a finding for either AI reviewer spelling and none if I omit the reviewer or select `user`. <!-- test_codex_approval_reviewer.py::test_only_the_omitted_reviewer_observes_known_sandbox_exclusions -->
- If the file does not establish the sandbox mode, the omitted-reviewer finding describes the default for eligible workspace-write sessions. <!-- test_codex_approval_reviewer.py::test_unknown_sandbox_keeps_a_conditional_default_warning -->

### Claude Code commands that run unsandboxed when the sandbox can't start
Tests: [test_sandbox_fallback.py](../tests/see_what_the_sandbox_stops/test_sandbox_fallback.py)

- The finding's edit sets `sandbox.failIfUnavailable` to `true` in my settings file. <!-- test_sandbox_fallback.py::test_the_finding_says_what_to_change_and_where_to_check -->
- All five report formats name native Windows as a place the sandbox can't start. <!-- test_sandbox_fallback.py::test_the_issue_settings_warn_in_all_five_formats -->
- Scanning my discovered settings from the command line shows the warning in the Markdown findings. <!-- test_sandbox_fallback.py::test_the_finding_shows_in_the_report_from_the_command_line -->
- Every permission mode, or none, gets the warning. <!-- test_sandbox_fallback.py::test_every_permission_mode_warns -->
- Setting `sandbox.failIfUnavailable` to `true` removes the warning. <!-- test_sandbox_fallback.py::test_false_or_unset_warns_and_true_clears_it -->
- During discovery, if a file that could set `failIfUnavailable` wasn't read, I get no warning. <!-- test_sandbox_fallback.py::test_discovery_gives_no_warning_when_a_file_that_could_set_the_value_was_not_read -->
- A sandbox that's off or unclear, or an invalid `failIfUnavailable`, gives no warning. <!-- test_sandbox_fallback.py::test_a_sandbox_that_is_off_or_unclear_gives_no_warning -->
- An invalid `failIfUnavailable` value is listed under Not checked. <!-- test_sandbox_fallback.py::test_an_invalid_value_is_named_under_not_checked -->
- When I select several files, each is warned based only on its own settings. <!-- test_sandbox_fallback.py::test_each_selected_file_is_its_own_snapshot -->
- During discovery, the warning follows my user and project settings combined. <!-- test_sandbox_fallback.py::test_discovery_combines_user_and_project_settings -->
- My setup shows whether Claude Code stops when the sandbox can't start. <!-- test_sandbox_fallback.py::test_the_setup_shows_whether_claude_code_stops_when_the_sandbox_cant_start -->
- When managed policy enables the sandbox without requiring the startup stop, Markdown and JSON name the policy for my administrator to edit. Setting `sandbox.failIfUnavailable` to `true` there clears the warning in both reports. <!-- test_sandbox_fallback.py::test_managed_sandbox_stop_advice_clears_after_editing_the_named_policy -->
- The rule's docs and the `sandbox.failIfUnavailable` row cite the reports and incident I11. <!-- test_sandbox_fallback.py::test_the_rule_cites_the_reports_that_prompted_it -->

### Claude Code shell prefixes outside the sandbox
Tests: [test_claude_shell_prefix.py](../tests/see_what_the_sandbox_stops/test_claude_shell_prefix.py)

- My project's shell-prefix finding names the settings file in the readable reports and withholds the program path in every format. <!-- test_claude_shell_prefix.py::test_project_finding_names_the_file_and_withholds_the_prefix_in_each_format -->
- My user settings' shell-prefix finding tells me to keep the prefix only if I chose the program. <!-- test_claude_shell_prefix.py::test_discovery_attributes_a_user_prefix_to_my_own_settings -->
- A settings file I select with `--config` gets the project warning when its scope is unknown. <!-- test_claude_shell_prefix.py::test_a_selected_file_of_unknown_scope_gets_the_project_finding -->
- The managed hook lock marks my project hook as blocked and leaves the shell-prefix finding active. <!-- test_claude_shell_prefix.py::test_managed_hook_lock_marks_the_hook_and_leaves_the_prefix_finding_active -->
- An unrecognized environment name still adds a Not checked item. <!-- test_claude_shell_prefix.py::test_the_env_gap_remains_for_other_names_and_the_prefix_alone_has_no_gap -->

### Claude Code Bash auto-approval inside the sandbox
Tests: [test_claude_sandbox_settings.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_settings.py), [test_claude_sandbox_advice.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_advice.py), [test_sandbox_fallback.py](../tests/see_what_the_sandbox_stops/test_sandbox_fallback.py)

- Leaving `sandbox.autoAllowBashIfSandboxed` unset adds a Not checked item about its version-dependent default. <!-- test_claude_sandbox_settings.py::test_sandbox_approval_is_version_dependent_only_when_enabled_and_unset -->
- With a managed sandbox, I still see the version-dependent Bash auto-approval gap in Markdown and JSON after switching to default mode, until I set Bash auto-approval explicitly. <!-- test_sandbox_fallback.py::test_managed_sandbox_keeps_the_unset_bash_approval_gap_after_switching_to_default -->
- Advice on my broad Bash rule also says to turn off `sandbox.autoAllowBashIfSandboxed`, and where. <!-- test_claude_sandbox_advice.py::test_bash_allowance_edit_names_the_remaining_sandbox_approval -->
- Advice on a broad Bash rule still reminds me to check for overlapping rules. <!-- test_claude_sandbox_advice.py::test_broad_bash_advice_keeps_the_overlap_reminder_with_sandbox_auto_approval -->
- With `sandbox.autoAllowBashIfSandboxed` off, the advice just says to remove my broad Bash rule. <!-- test_claude_sandbox_advice.py::test_sandbox_edit_applies_only_to_a_broad_bash_allowance_with_both_options_on -->
- With the Bash rule and sandbox in separate selected files, the advice skips auto-approval. <!-- test_claude_sandbox_advice.py::test_separately_selected_sandbox_does_not_change_bash_allowance_advice -->

### Claude Code sandbox command exclusions and broad write grants
Tests: [test_claude_sandbox_exceptions.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_exceptions.py), [test_claude_write_scope.py](../tests/see_what_the_sandbox_stops/test_claude_write_scope.py)

- With the sandbox on, a configured command exclusion warns that matching commands can run outside it and tells me what to change. <!-- test_claude_sandbox_exceptions.py::test_excluded_patterns_warn_once_even_with_retry_off_and_empty_list_clears_it -->
- Broad Git or SSH exclusions explain how other programs can run outside the sandbox. <!-- test_claude_write_scope.py::test_broad_git_and_ssh_exclusions_explain_child_programs -->
- A write list that covers my home directory gives a warning that identifies the setting. <!-- test_claude_sandbox_exceptions.py::test_root_home_and_home_ancestors_warn_from_either_write_list -->
- The broad-write warning advises me to keep an external sandbox's `~/.claude.json` separate from the copy used by unsandboxed sessions. <!-- test_claude_sandbox_exceptions.py::test_broad_write_advice_separates_external_sandbox_config_from_unsandboxed_sessions -->
- A home directory written with the sandbox's absolute path prefix still gives a broad-write warning. <!-- test_claude_sandbox_exceptions.py::test_selected_allow_write_accepts_the_sandbox_absolute_path_prefix -->
- A filesystem root in a write list still gives a warning when it differs from the root of my home directory. <!-- test_claude_sandbox_exceptions.py::test_a_filesystem_root_still_warns_when_it_differs_from_the_home_root -->
- Narrow write paths and patterns stay outside the broad-write warning. <!-- test_claude_sandbox_exceptions.py::test_narrow_paths_and_uninterpreted_patterns_do_not_give_a_broad_write_warning -->
- With separately selected files, each snapshot gets its own findings and setup names its exceptions. <!-- test_claude_sandbox_exceptions.py::test_selected_files_have_separate_warnings_and_name_all_exceptions_in_setup -->
- With the sandbox off or unknown, these two warnings stay out and the inspection gap remains. <!-- test_claude_sandbox_exceptions.py::test_off_or_unknown_sandbox_gives_no_warnings_and_keeps_the_inspection_gap -->
- Malformed lists appear by setting under Not checked. <!-- test_claude_sandbox_exceptions.py::test_malformed_lists_are_named_under_not_checked -->
- During discovery, the warnings and setup follow the combined user and project settings. <!-- test_claude_sandbox_exceptions.py::test_discovery_reports_one_warning_of_each_kind_from_combined_files -->

### Claude Code Apple Events on macOS
Tests: [test_apple_events.py](../tests/see_what_the_sandbox_stops/test_apple_events.py)

- When my sandbox is on, my setup shows that sandboxed commands on macOS may still script other apps through Apple Events even with `sandbox.allowAppleEvents: false`. <!-- test_apple_events.py::test_sandbox_on_shows_the_macos_caveat_with_or_without_the_setting -->
- When my sandbox is on with a Unix socket exception, I see the macOS Apple Events caveat alongside the Sandbox on line and socket details. <!-- test_apple_events.py::test_socket_exceptions_keep_the_status_and_show_the_caveat_in_the_report -->
- When my sandbox is off, my setup shows Sandbox off without the Apple Events caveat. <!-- test_apple_events.py::test_sandbox_off_keeps_the_status_without_an_apple_events_caveat -->

### Claude Code sandbox access to the Docker socket
Tests: [test_sockets.py](../tests/see_what_the_sandbox_stops/test_sockets.py)

- Listing a Docker socket in `sandbox.network.allowUnixSockets` warns that commands can reach my whole machine. <!-- test_sockets.py::test_a_docker_socket_entry_gives_the_finding_and_names_the_exception -->
- Socket paths, even under my home folder, stay out of every output format. <!-- test_sockets.py::test_socket_paths_stay_out_of_every_format -->
- Setting `sandbox.network.allowAllUnixSockets` to `true` gives the finding, on that setting. <!-- test_sockets.py::test_every_unix_socket_gives_the_finding -->
- When both settings open the Docker socket, I get one finding, on `allowAllUnixSockets`. <!-- test_sockets.py::test_both_settings_give_one_finding_on_the_broader_setting -->
- Listing only other sockets, even one ending in `docker.sock`, gives no Docker socket finding. <!-- test_sockets.py::test_another_socket_gives_no_finding_but_names_the_exception -->
- With an empty list or `allowAllUnixSockets: false`, the sandbox line says just "on". <!-- test_sockets.py::test_closed_sockets_leave_the_sandbox_line_plain -->
- With the sandbox off, unset or invalid, there's no socket finding. <!-- test_sockets.py::test_sandbox_off_or_absent_gives_no_finding -->
- Removing the Docker socket entry clears the finding. <!-- test_sockets.py::test_removing_the_entry_clears_the_finding -->
- Sandbox details outside reader coverage, including command pattern matching, still give a Not checked item. <!-- test_sockets.py::test_sandbox_fields_stay_safe_does_not_read_still_give_the_gap -->
- A socket setting with the wrong type is listed under Not checked. <!-- test_sockets.py::test_invalid_socket_settings_are_not_checked -->
- During discovery, my project's socket list counts with the sandbox my user file turns on. <!-- test_sockets.py::test_discovery_combines_the_socket_settings_across_files -->
- Scanning without `--config` shows the finding in the Markdown report. <!-- test_sockets.py::test_the_discovered_finding_reads_in_the_markdown_report -->
- With trailing slashes on a literal Docker socket path, I still get the macOS warning and see the Docker socket in setup, with the path hidden in Markdown, plain text, HTML, JSON and SARIF. <!-- test_sockets.py::test_a_trailing_slash_keeps_the_docker_warning_and_the_path_private -->
- During discovery, the project socket warning explains when an admin-required sandbox makes Claude Code ignore that grant. <!-- test_sockets.py::test_discovery_qualifies_the_repository_socket_grant_in_the_markdown_finding -->
- I see the admin-required caveat on a discovered repository socket warning, including project-local settings, but the warning stands alone for a user file or separately selected snapshot. <!-- test_sockets.py::test_only_a_discovered_repository_source_gets_the_admin_required_caveat -->
- The project warning tells me when my user settings still allow the Docker socket under an admin-required sandbox. <!-- test_sockets.py::test_the_project_warning_explains_what_the_user_socket_grant_still_allows -->
- Trailing slashes on other names or glob spellings give no Docker socket warning. <!-- test_sockets.py::test_trailing_slashes_do_not_match_other_names_or_glob_spellings -->

### Codex sandbox access to the Docker socket
Tests: [test_codex_profile_sockets.py](../tests/see_what_the_sandbox_stops/test_codex_profile_sockets.py)

- A Docker socket allowed by my selected profile warns about host access on macOS with the network proxy on, identifies `permissions` and cites I16 in Markdown and JSON. <!-- test_codex_profile_sockets.py::test_selected_docker_grant_warns_without_showing_the_socket_path -->
- The report withholds the socket path in Markdown, JSON, plain text, HTML and SARIF. <!-- test_codex_profile_sockets.py::test_selected_docker_grant_warns_without_showing_the_socket_path -->
- An all-sockets grant gives one warning about every Unix socket, even with a Docker socket entry. <!-- test_codex_profile_sockets.py::test_all_sockets_warns_once_even_with_a_docker_entry -->
- An inherited Docker socket grant gives a warning that clears when my child profile denies the socket. <!-- test_codex_profile_sockets.py::test_an_inherited_docker_grant_warns_until_the_child_denies_it -->
- I see no Docker socket warning for a denied socket, a different socket, an unselected profile, a conflicting selector or an unresolved parent. <!-- test_codex_profile_sockets.py::test_unselected_denied_and_unresolved_grants_stay_out -->
- When my selected profile grants a parent directory of the Docker socket, Not checked still names Unix socket entries beyond Docker socket paths. <!-- test_codex_profile_sockets.py::test_a_parent_directory_grant_remains_under_not_checked -->
- When I scan separate files and one defines the parent of the other's selected profile, the other file's Docker grant gives no warning. <!-- test_codex_profile_sockets.py::test_selected_snapshot_cannot_inherit_a_profile_from_another_file -->

### Codex workspace network findings on macOS
Tests: [test_codex_network_docker_note.py](../tests/see_what_the_sandbox_stops/test_codex_network_docker_note.py)

- When I enable network access in the workspace-write sandbox, the Markdown and JSON finding explains how Docker Desktop can reach my machine on a Mac, gives OpenAI's current account, says stay-safe hasn't checked affected versions, and cites I16. <!-- test_codex_network_docker_note.py::test_workspace_network_finding_explains_mac_risk_and_cites_i16 -->
- When I turn workspace-write network access off or set it under an inactive sandbox mode, Markdown and JSON omit the Docker Desktop note and I16. <!-- test_codex_network_docker_note.py::test_disabled_or_inactive_network_setting_has_no_docker_note -->
- When I allow WebFetch and configure an HTTP hook in Claude Code, I still see their network findings with I15 and I21, without the Docker Desktop note or I16. <!-- test_codex_network_docker_note.py::test_claude_webfetch_and_http_hook_findings_keep_their_existing_evidence -->

### Claude Code sandbox access to other programs
Tests: [test_claude_network_scope.py](../tests/see_what_the_sandbox_stops/test_claude_network_scope.py)

- With the sandbox on, my Sandbox line says it covers shell commands and lists configured stdio and HTTP MCP servers, including unknown states but excluding disabled project servers. <!-- test_claude_network_scope.py::test_sandbox_on_names_configured_and_unknown_servers_and_omits_off_servers -->
- With the sandbox on, the Sandbox line names my plugin's MCP server until I disable it for the project. <!-- test_claude_network_scope.py::test_sandbox_line_names_a_plugin_server_until_it_is_disabled -->
- With the sandbox off or no applicable servers, the Sandbox line stays unchanged. <!-- test_claude_network_scope.py::test_sandbox_line_is_unchanged_when_off_or_no_servers_apply -->
- With the sandbox on and a non-Docker socket listed, I see a warning citing `sandbox-faadcd` that sandboxed commands on macOS can reach the listening program outside the sandbox, with instructions to remove the grant. <!-- test_claude_network_scope.py::test_non_docker_socket_warns_about_the_listening_program_on_macos -->
- The non-Docker socket finding stays out when the sandbox is off, when a Docker socket warning applies or when the list is empty. <!-- test_claude_network_scope.py::test_socket_warning_stays_out_when_sandbox_is_off_or_docker_warning_applies -->
- My MCP command, host, endpoint and socket path stay out of Markdown, plain text, HTML, JSON and SARIF. <!-- test_claude_network_scope.py::test_server_values_and_socket_paths_stay_out_of_report_formats -->

### Credential locations in my home folder that the Claude Code sandbox blocks
Tests: [test_claude_sandbox_read_blocks.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_read_blocks.py)

- Denying only `~/.ssh` reports `~/.ssh` blocked and tells me to add `Read(~/.aws/**)` and `~/**/.env`. <!-- test_claude_sandbox_read_blocks.py::test_a_deny_for_ssh_alone_is_partial_names_the_rest_and_hides_the_paths -->
- Denying `~/`, or `~/.ssh`, `~/.aws` and `~/**/.env` bare, with `/` or with `/**`, blocks all three. <!-- test_claude_sandbox_read_blocks.py::test_home_or_each_location_counts_as_covering_all_three -->
- Denying `~/.ssh/` or `~/` notes that a trailing `/` works only from Claude Code v2.1.224. <!-- test_claude_sandbox_read_blocks.py::test_entries_ending_in_a_slash_name_the_version_that_honors_them -->
- Locations denied in my user and project files are counted together. <!-- test_claude_sandbox_read_blocks.py::test_lists_merge_across_the_user_and_project_files -->
- Denying nothing, or only absolute paths or `~/.aws/credentials`, leaves all three unblocked. <!-- test_claude_sandbox_read_blocks.py::test_no_deny_entries_report_none_and_say_what_to_add -->
- When I have no user settings file and turn the sandbox on in project settings without read blocks, I see that it leaves `~/.ssh`, `~/.aws` and `.env` files in my home folder open. <!-- test_claude_sandbox_read_blocks.py::test_project_sandbox_reports_open_reads_without_user_settings -->
- An `allowRead` entry inside a blocked location means that location no longer counts. <!-- test_claude_sandbox_read_blocks.py::test_a_narrower_allow_or_a_user_settings_env_pattern_is_not_counted -->
- An `allowRead` entry stay-safe can't place, such as `.`, leaves the block unconfirmed. <!-- test_claude_sandbox_read_blocks.py::test_an_allow_entry_stay_safe_cant_place_leaves_the_block_unconfirmed -->
- An unusual `allowRead` spelling can leave a credential block unconfirmed, with the reason shown and the path withheld. <!-- test_claude_sandbox_read_blocks.py::test_unusual_allow_paths_leave_covered_locations_unconfirmed_without_showing_paths -->
- An `allowRead` wildcard in the first folder name re-opens the matching credential folder and leaves the other blocked. <!-- test_claude_sandbox_read_blocks.py::test_a_wildcard_first_folder_only_reopens_the_matching_credential_folder -->
- When I pad a path with spaces in `denyRead` or a `sandbox.credentials.files` deny, I see which list to check without the entry, and removing the spaces in `denyRead` restores the block. <!-- test_claude_sandbox_read_blocks.py::test_only_the_unpadded_deny_counts_as_a_block -->
- When I set `denyRead` to a non-list value, it contributes no block. <!-- test_claude_sandbox_read_blocks.py::test_a_non_list_deny_does_not_count_as_a_block -->
- For a bare `~`, I see that `denyRead` cannot confirm a home folder block and that the corresponding credential-file deny note names `sandbox.credentials.files`. <!-- test_claude_sandbox_read_blocks.py::test_a_bare_tilde_is_not_counted_as_the_home_folder -->
- An `allowRead` of my whole home folder, `/` or an unrelated folder keeps the block. <!-- test_claude_sandbox_read_blocks.py::test_a_wider_or_unrelated_allow_keeps_the_block -->
- Setting `sandbox.filesystem.disabled` in my user settings leaves nothing blocked. <!-- test_claude_sandbox_read_blocks.py::test_with_filesystem_isolation_disabled_nothing_is_covered -->
- `sandbox.filesystem.disabled` in my project settings has no effect, and the blocks still count. <!-- test_claude_sandbox_read_blocks.py::test_a_project_filesystem_disabled_has_no_effect -->
- `permissions.blockReadsOutsideWorkingDirectories` never counts as a block, and the report says why. <!-- test_claude_sandbox_read_blocks.py::test_the_outside_reads_block_is_never_counted_and_says_so -->
- When I configure overlapping read blocks, I see which settings supply each block without a duplicate repair. <!-- test_claude_sandbox_read_blocks.py::test_read_denies_identify_overlapping_sources_without_duplicate_repairs -->
- I see my supported user and project denies counted together, with the private unsupported rule listed only by position. <!-- test_claude_sandbox_read_blocks.py::test_read_denies_clear_only_checked_positions_and_keep_private_paths_out -->
- In a combined scan I see the read summary in the Claude Code section, with the version note appearing once. <!-- test_claude_sandbox_read_blocks.py::test_combined_opening_keeps_the_read_summary_in_the_claude_section -->
- When sandbox rules block SSH or AWS, I see which denies I still need for Claude's Read tool. <!-- test_claude_sandbox_read_blocks.py::test_explicit_command_blocks_name_only_missing_read_tool_repairs -->
- I see the version and exceptions for default SSH and AWS protection alongside my configured blocks. <!-- test_claude_sandbox_read_blocks.py::test_read_denies_clear_only_checked_positions_and_keep_private_paths_out -->
- When I select separate files, each snapshot credits only its own home denies and gives no project-wide sandbox credit for relative rules. <!-- test_claude_sandbox_read_blocks.py::test_selected_read_rules_do_not_cross_snapshots_or_assume_a_project -->
- My `Read` denies give no sandbox block for a reopened folder or when isolation is off. <!-- test_claude_sandbox_read_blocks.py::test_read_rules_respect_allow_read_and_filesystem_isolation -->
- With the Balistid credential-file deny list for `./.env`, I see which credential locations remain open to sandboxed reads without an inspection gap for that list. <!-- test_claude_sandbox_read_blocks.py::test_credentials_59c7a2_leaves_home_and_project_reads_open_without_a_credentials_gap -->
- When I deny credential paths, the report names the settings that supply the reported read blocks. <!-- test_claude_sandbox_read_blocks.py::test_credentials_denies_count_and_the_report_names_which_settings_supply_the_blocks -->
- When my user credential-file list contains an entry other than a deny object, the scan exits 2 and Not checked names the setting without showing its paths. <!-- test_claude_sandbox_read_blocks.py::test_mask_and_other_entries_do_not_count_as_read_blocks -->
- When credential-file objects in my user settings name SSH or AWS in `path` without a deny mode, the report leaves their blocks unconfirmed and gives deny advice for the open reads. <!-- test_claude_sandbox_read_blocks.py::test_mask_and_other_entries_do_not_count_as_read_blocks -->
- A masked credential entry leaves the warning about an overlapping `allowRead` rule in the report. <!-- test_claude_sandbox_read_blocks.py::test_mask_keeps_the_allow_read_reopen_warning -->
- When I mask home `.env` paths in user settings alongside a credential deny, the report counts the deny and leaves the home `.env` block unconfirmed. <!-- test_claude_sandbox_read_blocks.py::test_masked_env_paths_are_unconfirmed_alongside_a_credential_deny -->
- With two project credential-file masks, I see one note about Claude Code dropping them and no credential-file gap, with exit 0 when there are no other gaps. <!-- test_claude_sandbox_read_blocks.py::test_project_masks_give_one_note_without_an_inspection_gap -->
- When my project credential-file list contains deny entries only, I see no note about dropped masks. <!-- test_claude_sandbox_read_blocks.py::test_credential_denies_share_the_project_path_and_allow_read_rules -->
- When a project credential-file entry has no mode or isn't an object, Not checked names the setting and the scan exits 2. <!-- test_claude_sandbox_read_blocks.py::test_project_entries_without_a_mode_or_that_arent_objects_still_give_a_gap -->
- When I disable filesystem isolation in user settings, the report says sandboxed commands can still read the credentials I denied. <!-- test_claude_sandbox_read_blocks.py::test_disabled_filesystem_isolation_clears_credential_file_blocks -->
- When my narrower `allowRead` overlaps a credential-file deny, I see that the read block can re-open. <!-- test_claude_sandbox_read_blocks.py::test_credential_denies_share_the_project_path_and_allow_read_rules -->
- When my credential-file deny ends in `/`, I see which Claude Code version starts honoring it. <!-- test_claude_sandbox_read_blocks.py::test_credential_denies_share_the_project_path_and_allow_read_rules -->
- With the sandbox off, or a settings file not read, there's no read-block line. <!-- test_claude_sandbox_read_blocks.py::test_no_line_when_the_sandbox_is_off_or_a_file_could_not_be_read -->
- With several selected files, each one with the sandbox on gets its own line. <!-- test_claude_sandbox_read_blocks.py::test_selected_files_each_get_their_own_line -->

### `.env` files in my project and the Claude Code sandbox
Tests: [test_claude_sandbox_project_env.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_project_env.py), [test_claude_sandbox_read_blocks.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_read_blocks.py)

- A `**/.env` deny in my project's `.claude/settings.json` blocks this project's `.env` files. <!-- test_claude_sandbox_project_env.py::test_a_project_env_deny_counts_this_projects_env_files -->
- With managed-only permissions, I see the managed AWS block without my user SSH deny. <!-- test_claude_sandbox_project_env.py::test_managed_only_permission_rules_exclude_my_user_read_deny -->
- A wildcard character in my project folder leaves the configured `.env` block unconfirmed, with a repair that keeps the path private. <!-- test_claude_sandbox_project_env.py::test_wildcard_directory_leaves_project_read_blocks_unconfirmed_with_private_repair -->
- At the filesystem root, I see the wildcard limit instead of credit for a project-wide `.env` read block. <!-- test_claude_sandbox_project_env.py::test_project_at_filesystem_root_does_not_get_a_first_component_wildcard_block -->
- I see my managed SSH rule counted alongside my user AWS rule, with the remaining unchecked position in managed policy. <!-- test_claude_sandbox_project_env.py::test_managed_read_positions_are_checked_in_their_source -->
- I see project-wide coverage for nested `.env` files from the two supported relative project patterns, with the Linux and WSL2 limit for a root wildcard. <!-- test_claude_sandbox_project_env.py::test_only_portable_project_read_patterns_cover_nested_env_files -->
- My user and selected relative `.env` denies stay checked as file rules without getting project sandbox credit. <!-- test_claude_sandbox_project_env.py::test_relative_env_rules_stay_checked_without_sandbox_credit_in_user_and_selected_files -->
- When a later exception in the same project file makes my block uncertain, the opening and instruction advice point to that exception instead of repeating the deny. <!-- test_claude_sandbox_project_env.py::test_later_read_exception_only_affects_the_same_source -->
- After adding the recommended `Read` rules and home-wide `denyRead` path to my user and project settings, I see the configured blocks without open-read advice or a "Not checked: other `sandbox` settings" item for the lists. <!-- test_claude_sandbox_project_env.py::test_following_the_rendered_deny_read_advice -->
- When managed policy enables my sandbox, following the rendered advice gives the same results for the read blocks, open-read advice and inspection gap. <!-- test_claude_sandbox_project_env.py::test_following_the_rendered_deny_read_advice_when_managed_policy_enables_the_sandbox -->
- When I deny `**/.env` in my project's credential-file rules, I see this project's `.env` files blocked. <!-- test_claude_sandbox_read_blocks.py::test_credential_denies_share_the_project_path_and_allow_read_rules -->
- When I mask `**/.env` in project credential-file rules, the read-block line shows open project `.env` reads and which `Read` rule to add, and a no-read instruction gets a finding that no setting enforces it. <!-- test_claude_sandbox_read_blocks.py::test_a_project_mask_leaves_project_env_reads_open_in_the_line_and_finding -->
- When my user credential-file mask names the project's `.env` path, the read-block line still shows open project `.env` reads and a no-read instruction gets a finding that no setting enforces it. <!-- test_claude_sandbox_read_blocks.py::test_a_user_mask_of_the_project_env_leaves_reads_open_in_the_line_and_finding -->
- I see the project's `.env` block when I replace a space-padded `denyRead` entry with its plain spelling. <!-- test_claude_sandbox_project_env.py::test_only_the_unpadded_project_deny_counts_as_a_block -->
- An `allowRead` entry that could reach the project stops its `.env` files from counting. <!-- test_claude_sandbox_project_env.py::test_an_allow_entry_that_could_reach_the_project_keeps_its_env_files_uncounted -->
- With a non-list `allowRead` in my user or project settings, the sandbox report leaves covered home and project reads unconfirmed and still names reads without a covering deny. <!-- test_claude_sandbox_project_env.py::test_a_malformed_allow_list_leaves_covered_reads_unconfirmed_across_settings_files -->
- When a non-list `allowRead` and a list entry stay-safe can't place leave sandbox blocks unconfirmed, I see both reasons. <!-- test_claude_sandbox_project_env.py::test_malformed_and_unplaceable_allow_reads_each_explain_unconfirmed_blocks -->
- When I leave `allowRead` out, give it an empty list or list a path that re-opens a block, I see the corresponding sandbox result without a malformed-list gap. <!-- test_claude_sandbox_project_env.py::test_leaving_allow_read_out_or_using_a_list_preserves_the_read_block_report -->
- An `allowRead` wider than the project, or outside it, keeps its `.env` files blocked. <!-- test_claude_sandbox_project_env.py::test_a_wider_or_unrelated_allow_keeps_the_project_block -->
- When a wider `allowRead` overlaps a wildcard `.env` deny, I see a warning for macOS before Claude Code v2.1.236 that names `sandbox.credentials.files` for credential-file denies. <!-- test_claude_sandbox_project_env.py::test_a_wider_allow_over_a_wildcard_env_deny_names_the_macos_version -->
- With my home folder unknown, a `~/` `denyRead` entry doesn't block this project's `.env` files, and a `~/` `allowRead` entry can re-open them. <!-- test_claude_sandbox_project_env.py::test_with_the_home_folder_unknown_home_entries_dont_count_for_the_project -->
- A `**/.env` deny only in my user settings doesn't count for this project. <!-- test_claude_sandbox_project_env.py::test_a_user_settings_env_pattern_does_not_count_for_the_project -->
- Without project settings, or with `--config`, the line names only home-folder locations. <!-- test_claude_sandbox_project_env.py::test_without_project_settings_the_line_names_only_the_home_folder -->

### Claude Code auto mode and hosts outside the sandbox's allowed domains
Tests: [test_sandbox_hosts.py](../tests/see_what_the_sandbox_stops/test_sandbox_hosts.py)

- Auto mode with the sandbox on gets a note in all five report formats. <!-- test_sandbox_hosts.py::test_auto_mode_with_the_sandbox_on_gets_the_note_in_all_five_formats -->
- A file with no mode set and the sandbox on still gets the note. <!-- test_sandbox_hosts.py::test_a_file_with_no_mode_and_the_sandbox_on_gets_the_note -->
- With no mode set, the warning points to `permissions.defaultMode`. <!-- test_sandbox_hosts.py::test_hosts_as_the_only_mode_finding_names_the_absent_mode -->
- When my sandbox is on and I leave the mode unset, the hosts and global-instructions warnings point to the mode, and the credential-read and stop-programs warnings point to the sandbox. <!-- test_sandbox_hosts.py::test_discovery_with_no_mode_names_the_mode_for_hosts_and_global_instructions -->
- `strictAllowlist: true`, `default` mode or turning the sandbox off removes the note. <!-- test_sandbox_hosts.py::test_only_strict_allowlist_true_default_mode_or_the_sandbox_off_remove_the_note -->
- A selected file's `strictAllowlist: true` counts only as user settings or with `--settings`. <!-- test_sandbox_hosts.py::test_a_selected_files_true_says_it_counts_only_as_user_settings_or_settings_flag -->
- Other `sandbox.network` fields, such as `deniedDomains`, are listed under Not checked. <!-- test_sandbox_hosts.py::test_other_sandbox_network_fields_stay_not_checked -->
- During discovery, `strictAllowlist: true` in my project settings leaves the note in place. <!-- test_sandbox_hosts.py::test_discovery_reads_strict_allowlist_only_from_user_settings -->
- When I select a file, the note's Change it line points me to my usual user settings file. <!-- test_sandbox_hosts.py::test_selected_file_change_it_names_the_usual_user_settings -->
- When stay-safe discovers my user settings, the note's Change it line names that file. <!-- test_sandbox_hosts.py::test_discovery_change_it_names_the_discovered_user_settings -->
- When I select a settings file or stay-safe discovers my user settings, the note names the `strictAllowlist` edit and the file once, under Change it. <!-- test_sandbox_hosts.py::test_the_note_names_the_strict_allowlist_edit_and_file_once -->
- Adding `strictAllowlist: true` to my user settings removes the note. <!-- test_sandbox_hosts.py::test_my_story_adding_strict_allowlist_to_user_settings_drops_the_note -->

### Claude Code sandbox network entries
Tests: [test_claude_allowed_domains.py](../tests/see_what_the_sandbox_stops/test_claude_allowed_domains.py)

- With the sandbox on and a wildcard in my list, I see the configured count and a warning about services storing or forwarding data that cites `sandbox-faadcd` and advises removing unneeded entries. <!-- test_claude_allowed_domains.py::test_count_warns_without_an_instruction_and_withholds_hosts -->
- My host values stay private and effective network access stays unchecked. <!-- test_claude_allowed_domains.py::test_count_warns_without_an_instruction_and_withholds_hosts -->
- A discovery scan points each count to the settings file that lists the entries. <!-- test_claude_allowed_domains.py::test_discovery_attributes_each_count_to_the_file_that_lists_it -->
- When I select multiple settings files, each count describes its own snapshot. <!-- test_claude_allowed_domains.py::test_explicit_configs_report_separate_snapshots -->
- I see no count when my sandbox is off or the list is absent or empty. <!-- test_claude_allowed_domains.py::test_off_absent_and_empty_omit_the_notice -->
- A malformed list gets an inspection gap with its values withheld, and other unsupported settings keep their gap. <!-- test_claude_allowed_domains.py::test_malformed_lists_and_other_fields_remain_unchecked -->

### What each Codex sandbox mode allows with approvals set to `never`
Tests: [test_sandbox_overview.py](../tests/see_what_the_sandbox_stops/test_sandbox_overview.py)

- With no profile or profile selector, I see in the Markdown overview that commands cannot change files in `read-only`, can change my workspace and other writable folders in `workspace-write`, and can change files my account can write in `danger-full-access`. <!-- test_sandbox_overview.py::test_command_overview_explains_what_each_configured_sandbox_allows -->
- When I add `default_permissions = "custom"` to the read-only sample, I no longer see the read-only summary in the Markdown overview. <!-- test_sandbox_overview.py::test_command_overview_explains_what_each_configured_sandbox_allows -->
- With `approval_policy = "never"` and `sandbox_mode = "read-only"` alone, I see "can't change files" in my Markdown overview, but adding a `[profiles]` table, a `profile` key or a profile file in my Codex folder removes it. <!-- test_sandbox_overview.py::test_a_profile_that_can_replace_the_sandbox_leaves_out_the_read_only_summary -->

### Codex sandbox and approval warnings
Tests: [test_conditions.py](../tests/see_what_the_sandbox_stops/test_conditions.py)

- With `danger-full-access`, I see how commands could change Codex settings, saved approvals or instructions my account can edit and bypass approval on a later run. <!-- test_conditions.py::test_sandbox_off_explains_changes_to_settings_saved_approvals_and_instructions -->
- With `read-only` and `never` I see the command-approval warning. With `on-request` in either legacy write-restricted mode, I see neither the command-approval nor the sandbox-off warning. <!-- test_conditions.py::test_command_prompt_and_filesystem_rules_have_independent_positive_and_negative_cases -->
- With `danger-full-access`, `on-request` lets ordinary commands run without asking, and `never` lets tool calls. <!-- test_conditions.py::test_full_access_lets_on_request_commands_and_never_tool_calls_run_without_asking -->

### Codex workspace-write commands that can delete or change files
Tests: [test_codex_workspace_writes.py](../tests/see_what_the_sandbox_stops/test_codex_workspace_writes.py)

- With `workspace-write`, no selected permission profile and approvals `on-request`, `never` or unset, I see a Markdown and JSON warning that commands can delete or change writable files without asking, including files other programs run later, with advice to back up outside the workspace and `writable_roots` and only `deletion-d80592` as its incident. <!-- test_codex_workspace_writes.py::test_workspace_write_finding_names_the_risk_advice_and_incidents -->
- With legacy `read-only` or `danger-full-access`, or when I set both sandbox selectors, I see no workspace-write finding in either report. <!-- test_codex_workspace_writes.py::test_other_sandbox_modes_and_conflicting_selectors_omit_the_finding -->
- With `workspace-write` and an unhandled or invalid approval policy, I see no workspace-write finding in either report. <!-- test_codex_workspace_writes.py::test_unhandled_or_invalid_approval_policies_omit_the_finding -->
- With `:workspace` and approvals `on-request`, `never` or unset, I see the workspace-write finding on `default_permissions` in Markdown and JSON with the legacy title and only `deletion-d80592` as its incident. <!-- test_codex_workspace_writes.py::test_workspace_profile_finding_names_the_setting_and_keeps_the_workspace_write_words -->
- In both reports the `:workspace` finding tells me to keep backups outside folders commands can write to and shows how to select `:read-only`. <!-- test_codex_workspace_writes.py::test_workspace_profile_finding_names_the_setting_and_keeps_the_workspace_write_words -->
- When I follow that read-only profile advice, the workspace-write finding clears in both reports. <!-- test_codex_workspace_writes.py::test_following_the_read_only_profile_advice_clears_the_workspace_write_finding -->
- With the workspace profile finding, my Markdown and JSON scans still exit 2 for the profile inspection gap. <!-- test_codex_workspace_writes.py::test_workspace_profile_finding_names_the_setting_and_keeps_the_workspace_write_words -->
- When I select `:workspace`, the Markdown report omits the legacy read-only planning tip. <!-- test_codex_workspace_writes.py::test_workspace_profile_finding_names_the_setting_and_keeps_the_workspace_write_words -->
- When my credential-safe profile extends `:workspace` directly or through a base in the same file, I still see the workspace-write finding in both reports advising backups outside folders commands can write to. <!-- test_codex_workspace_writes.py::test_credential_safe_settings_keep_the_workspace_write_finding_without_a_credential_finding -->
- With those credential-safe settings, neither report warns that my selected profile allows credential reads. <!-- test_codex_workspace_writes.py::test_credential_safe_settings_keep_the_workspace_write_finding_without_a_credential_finding -->
- With a read-only profile, an unresolved selection, or an unhandled or invalid approval policy, I see no workspace-profile write finding in either report. <!-- test_codex_workspace_writes.py::test_read_only_unresolved_and_unhandled_workspace_profile_cases_omit_the_finding -->
- With a workspace-root filesystem entry in my selected profile chain, I see workspace roots under Not checked in both reports without a workspace-write finding. <!-- test_codex_workspace_writes.py::test_workspace_root_entries_on_either_profile_keep_the_gap_without_the_finding -->

### Codex `default_permissions = ":danger-full-access"`
Tests: [test_permission_profile.py](../tests/see_what_the_sandbox_stops/test_permission_profile.py)

- Setting `default_permissions = ":danger-full-access"` at the top level gives the sandbox-off warning on that setting. <!-- test_permission_profile.py::test_the_full_access_profile_gets_the_sandbox_off_finding_naming_default_permissions -->
- With a `[permissions.locked]` table beside the full-access profile, the summary counts `default_permissions` as interpreted. <!-- test_permission_profile.py::test_the_full_access_profile_gets_the_sandbox_off_finding_naming_default_permissions -->
- That warning advises a credential-denying profile extending `:workspace`, or `:read-only` for an untrusted repository, without mentioning `sandbox_mode`. <!-- test_permission_profile.py::test_the_full_access_profile_gets_the_sandbox_off_finding_naming_default_permissions -->
- Changing it to `":workspace"` or `":read-only"` clears the warning and keeps the profile under Not checked. <!-- test_permission_profile.py::test_following_the_advice_clears_the_finding_and_keeps_the_not_checked_item -->
- With a recognized `sandbox_mode` and the full-access profile in one file, I get one sandbox warning on the profile naming the mode Codex ignores. <!-- test_permission_profile.py::test_the_full_access_profile_replaces_each_recognized_mode_in_the_same_file -->
- With read-only mode beside the full-access profile and no inspection gaps, the report rules out no risks. <!-- test_permission_profile.py::test_the_ignored_read_only_mode_does_not_rule_out_risks_when_there_are_no_gaps -->
- With a recognized mode beside my full-access profile, I get the same approval findings as with the profile alone and, with cached search, the same inspection gaps. <!-- test_permission_profile.py::test_the_full_access_profile_replaces_each_recognized_mode_in_the_same_file -->
- When I set an unsupported mode or an unhandled profile beside the other selector, Not checked names the conflict. <!-- test_permission_profile.py::test_unresolved_selector_pairs_keep_their_exact_inspection_gaps -->
- When I also select a separate read-only file, the sandbox warning points to the file with the full-access profile. <!-- test_permission_profile.py::test_a_recognized_pair_keeps_unrelated_gaps_and_reports_each_selected_file_separately -->
- When I select a second full-access file, its advice suggests workspace-write when the first file's read-only mode is ignored. <!-- test_permission_profile.py::test_the_ignored_read_only_mode_does_not_guide_advice_for_another_file -->
- A recognized mode beside the full-access profile leaves the permission definitions under Not checked. <!-- test_permission_profile.py::test_a_recognized_pair_keeps_unrelated_gaps_and_reports_each_selected_file_separately -->
- Under `[tui]` or a `[profiles.<name>]` table, the full-access profile gives no sandbox warning. <!-- test_permission_profile.py::test_the_profile_under_a_table_gets_no_finding -->
- With permission settings in `[tui]`, I get a full-access warning when the top-level sandbox mode or permission profile sets full access. <!-- test_permission_profile.py::test_misplaced_permission_settings_leave_the_top_level_sandbox_warning -->
- My full-access command warning says to keep `on-request` despite ordinary commands running without asking, or switch to it from `never`, and links to a credential-denying profile extending `:workspace` without mentioning `sandbox_mode`. <!-- test_permission_profile.py::test_the_profile_carries_the_full_access_approval_facts -->
- With `never` and an MCP server, the full-access tool warning names `default_permissions` and links to a credential-denying profile extending `:workspace`. <!-- test_permission_profile.py::test_the_profile_carries_the_full_access_approval_facts -->
- With `on-request`, or `never` and an MCP server, the approval line under Your setup names `:danger-full-access`. <!-- test_permission_profile.py::test_the_profile_carries_the_full_access_approval_facts -->
- With `web_search = "cached"` and the full-access profile, I see when Codex can switch to live search and a Not checked item linking to the finding's credential-safe profile with `:read-only` or `:workspace` as its base. <!-- test_permission_profile.py::test_the_profile_carries_the_full_access_approval_facts -->

### Network instructions in Codex instruction files
Tests: [test_codex_instructions.py](../tests/see_what_the_sandbox_stops/test_codex_instructions.py)

- A rule against network use in my repository root gives a finding when my loadable config allows shell network access. <!-- test_codex_instructions.py::test_root_instruction_follows_configured_shell_network_access -->
- When I fix a rejected reviewer, the network instruction warning returns for the configured sandbox. <!-- test_codex_instructions.py::test_network_instruction_warning_returns_when_the_config_load_error_is_fixed -->
- Turning off the workspace-write network setting clears the finding and keeps the same instruction files listed. <!-- test_codex_instructions.py::test_root_instruction_follows_configured_shell_network_access -->
- An override takes the place of the instruction file beside it and the report names the file it skipped. <!-- test_codex_instructions.py::test_project_overrides_only_replace_the_file_beside_them -->
- I get a network finding for a rule in my Codex home, listed before project instructions, but none for a rule above the Git root. <!-- test_codex_instructions.py::test_home_falls_back_from_blank_override_and_loads_before_project -->
- Without a sandbox mode or with a permission profile selected, Not checked explains why the comparison was skipped. <!-- test_codex_instructions.py::test_unknown_shell_network_setting_leaves_comparison_under_not_checked -->
- Not checked names custom project instruction settings or untrusted project declarations. <!-- test_codex_instructions.py::test_nondefault_discovery_records_what_was_left_unchecked -->
- Not checked names the byte budget when the project instruction files exceed it. <!-- test_codex_instructions.py::test_project_budget_observes_total_bytes_without_claiming_truncated_files -->
- Selecting a config or rules file leaves instruction files unopened. <!-- test_codex_instructions.py::test_explicit_config_and_rules_never_open_instruction_files -->
- The network finding limits its explanation to shell network access in JSON and Markdown. <!-- test_codex_instructions.py::test_network_finding_keeps_its_explanation_about_network_access -->
- Not checked names an unreadable instruction file by location. <!-- test_codex_instructions.py::test_report_withholds_instruction_text_and_names_an_unreadable_file -->
- Instruction text and folder names stay out of every report format. <!-- test_codex_instructions.py::test_report_withholds_instruction_text_and_names_an_unreadable_file -->

### Codex advice that keeps or tightens the sandbox
Tests: [test_codex_sandbox_advice.py](../tests/see_what_the_sandbox_stops/test_codex_sandbox_advice.py)

- With `never`, the advice switches to `on-request` while keeping or tightening my sandbox. <!-- test_codex_sandbox_advice.py::test_commands_advice_never_loosens_the_configured_sandbox -->
- With AI review and `never`, my command edit pairs `on-request` with `approvals_reviewer = "user"` while keeping or tightening my sandbox. <!-- test_codex_sandbox_advice.py::test_command_edits_switch_ai_review_to_user_and_preserve_sandbox_limits -->
- With AI review and `never`, my full-access tool warning offers an edit pairing `on-request` with `approvals_reviewer = "user"` or sandbox limits instead of prompts. <!-- test_codex_sandbox_advice.py::test_full_access_tool_edits_offer_user_review_or_a_restricted_sandbox -->
- When I scan two files, command and tool edits follow each file's reviewer. <!-- test_codex_sandbox_advice.py::test_advice_uses_the_reviewer_from_the_file_with_the_finding -->
- With AI review and `never`, full-access tool warnings recommend `on-request` and `user` in JSON and SARIF. <!-- test_codex_sandbox_advice.py::test_full_access_tool_edits_offer_user_review_or_a_restricted_sandbox -->
- With prompts off and no sandbox mode, the advice lists `read-only` first. <!-- test_codex_sandbox_advice.py::test_missing_sandbox_gap_leads_with_read_only_when_prompts_are_off -->
- When I add an unrelated read-only or named-profile snapshot in either order, my finding advice and missing-sandbox step stay the same. <!-- test_codex_sandbox_advice.py::test_unrelated_snapshots_leave_target_findings_and_sandbox_gap_unchanged -->
- When my base config or its profile file selects permissions, the other file's command edit leaves the sandbox alone and its missing-sandbox step points to the paired selector. <!-- test_codex_sandbox_advice.py::test_base_and_profile_share_selector_advice_in_both_orders -->
- When I scan two profile files with their base, the base points to both selectors. <!-- test_codex_sandbox_advice.py::test_profiles_share_the_base_but_do_not_layer_on_one_another -->
- When my base omits the mode, its command edit preserves the paired profile's read-only limit. <!-- test_codex_sandbox_advice.py::test_missing_mode_keeps_the_read_only_limit_from_the_paired_file -->
- With a writable profile file, I see a command edit adding `read-only` when the base omits its mode or a sandbox edit offering `workspace-write` first when the base grants full access. <!-- test_codex_sandbox_advice.py::test_writable_profile_does_not_supply_a_read_only_limit_to_the_base -->
- One profile file's selector leaves the other profile's advice unchanged. <!-- test_codex_sandbox_advice.py::test_profiles_share_the_base_but_do_not_layer_on_one_another -->
- With `danger-full-access` and `on-request`, I see when unmatched commands require approval and advice to use `workspace-write` or stricter `read-only`. <!-- test_codex_sandbox_advice.py::test_full_access_command_finding_with_on_request_recommends_a_sandbox -->
- The full-access tool warning offers a copyable edit setting `approval_policy` to `on-request`. <!-- test_codex_sandbox_advice.py::test_full_access_tool_finding_offers_a_copyable_approval_edit_and_a_separate_sandbox_option -->
- After I follow the sandbox advice, `writable_roots` stays listed under Not checked. <!-- test_codex_sandbox_advice.py::test_following_the_sandbox_advice_with_writable_roots_leaves_them_to_review -->
- When my profile file sets `read-only`, the advice for my `danger-full-access` base suggests `read-only` too. <!-- test_codex_sandbox_advice.py::test_full_access_advice_matches_the_read_only_edit_when_another_file_sets_read_only -->
- The advice refers to the one profile it links and keeps the saved-approval caveat for that profile. <!-- test_codex_sandbox_advice.py::test_cross_referenced_profile_keeps_the_saved_approval_caveat -->

### Codex Plan mode and sandbox writes
Tests: [test_codex_plan_mode.py](../tests/see_what_the_sandbox_stops/test_codex_plan_mode.py)

- When a selected file sets `workspace-write` or `danger-full-access` without a profile selector, its sandbox row in terminal text, Markdown, saved HTML and JSON explains that Plan mode can still write when the sandbox allows it and suggests `--sandbox read-only` to limit writes during planning. <!-- test_codex_plan_mode.py::test_each_explicit_writable_snapshot_gives_plan_mode_advice_in_setup -->
- When a scan discovers `workspace-write` in my Codex home config, I see the same Plan mode advice in the sandbox row with `--sandbox read-only` as code in Markdown and saved HTML and as plain text in terminal text and JSON. <!-- test_codex_plan_mode.py::test_discovered_sandbox_advice_formats_the_flag_for_each_report -->
- When another selected file sets `read-only` or no applicable sandbox mode, its setup leaves out the Plan mode guidance. <!-- test_codex_plan_mode.py::test_each_explicit_writable_snapshot_gives_plan_mode_advice_in_setup -->

### Codex `writable_roots` that list the project's `.codex` folder
Tests: [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py)

- Listing the project's `.codex` twice gives one finding, on `writable_roots`. <!-- test_workspace.py::test_direct_grant_warns_once_and_keeps_the_unchecked_effects_visible -->
- Splitting `workspace-write` and the folder across two selected files gives no finding. <!-- test_workspace.py::test_mode_and_roots_must_appear_in_the_same_selected_snapshot -->
- Removing the `.codex` entry clears the finding. <!-- test_workspace.py::test_removing_direct_grant_leaves_parent_sibling_lookalike_and_narrower_roots_without_a_warning -->
- Empty, inactive or invalid `writable_roots`, or a permission profile, gives no finding. <!-- test_workspace.py::test_inactive_empty_invalid_and_profile_cases -->
- Not checked says extra writable folders may reach outside the workspace, without their paths. <!-- test_workspace.py::test_extra_folder_gap_explains_outside_access_and_withheld_paths -->
- With `--workspace`, I get the finding without opening project files except that discovery checks `.codex/config.toml` in the scanned folder and, in Git, its ancestors through the checkout root. <!-- test_workspace.py::test_workspace_comparison_allows_only_project_config_in_discovery -->
- A `~` or `..` entry gives a finding only when it names the project's `.codex`. <!-- test_workspace.py::test_equivalent_home_and_parent_spellings_identify_only_direct_grants -->
- When `HOME` isn't absolute, a `~/` entry is listed under Not checked. <!-- test_workspace.py::test_home_relative_root_with_unknown_home_keeps_independent_direct_grants -->

### Choosing the project for the Codex `.codex` check with `--workspace`
Tests: [test_unlisted_settings.py](../tests/see_what_the_sandbox_stops/test_unlisted_settings.py), [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py)

- Without `--workspace`, Not checked says the project's `.codex` folder wasn't checked. <!-- test_unlisted_settings.py::test_active_writable_roots_give_a_gap_and_no_entry_or_risk -->
- A symlink or relative path to `.codex` gives no finding, like an ordinary folder. <!-- test_workspace.py::test_missing_workspace_and_unresolved_aliases_name_the_boundary -->
- Giving `--workspace` twice is a usage error that shows neither path. <!-- test_workspace.py::test_repeated_workspace_is_rejected_without_disclosing_either_directory -->
- If `--workspace` is a symlink or a file, Not checked names the missing `.codex` comparison. <!-- test_workspace.py::test_unusable_workspace_names_the_gap_even_with_a_differently_spelled_root -->
- Reaching the project's `.codex` through a symlink is listed under Not checked as unresolved. <!-- test_workspace.py::test_direct_grant_through_a_target_or_workspace_symlink_names_the_unresolved_path -->

### Codex settings folder (`CODEX_HOME`) in `writable_roots`
Tests: [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py)

- Listing my Codex settings folder names its `writable_roots` entry and says to remove it. <!-- test_workspace.py::test_settings_folder_message_names_the_list_entry_and_its_edit -->
- Listing my Codex settings folder twice puts both entry numbers in one suggested edit. <!-- test_workspace.py::test_repeated_settings_folder_lists_every_matching_position_together -->
- Removing only the settings folder leaves the other writable folder under Not checked. <!-- test_workspace.py::test_removing_only_the_settings_folder_leaves_the_other_folder_unchecked -->
- When the project's `.codex` is my Codex home, I get no project finding. <!-- test_workspace.py::test_user_codex_home_is_outside_the_project_settings_check -->
- A differently spelled `CODEX_HOME` that is a different folder gives the project finding; on a case-insensitive filesystem the same folder gives none. <!-- test_workspace.py::test_different_home_spellings_use_directory_identity -->
- A missing project `.codex` is flagged only if it's distinct from my Codex home. <!-- test_workspace.py::test_missing_settings_directory_preserves_the_existing_parent_identity -->

### Legacy Codex `profile` selectors and the project `.codex` check
Tests: [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py)

- A project `config.toml` with legacy profile settings still gets the direct-grant finding. <!-- test_workspace.py::test_project_profile_keys_preserve_the_direct_grant_finding -->
- The same file selected as user and project config is flagged only as the project's. <!-- test_workspace.py::test_only_the_selected_workspace_config_ignores_its_legacy_selector -->
- Removing an empty project `.codex` folder leaves my user settings' selector gaps unchanged. <!-- test_workspace.py::test_missing_project_settings_directory_preserves_the_user_selector_gaps -->
- If stay-safe can't check the project config's identity, Not checked names the unchecked direct grant. <!-- test_workspace.py::test_unavailable_project_config_identity_names_the_unchecked_grant -->

### Codex read limits on the elevated Windows sandbox
Tests: [test_windows_read_limits.py](../tests/see_what_the_sandbox_stops/test_windows_read_limits.py)

- Elevated mode with a `"deny"` filesystem entry gets a "reported, not verified" Not checked item. <!-- test_windows_read_limits.py::test_the_forum_config_says_read_limits_are_reported_not_to_hold_on_the_elevated_windows_sandbox -->
- Unelevated mode, or no `"deny"` filesystem entry, gives no such item. <!-- test_windows_read_limits.py::test_the_item_needs_the_elevated_windows_sandbox_and_a_deny_entry -->
- The item leaves my findings and the permission profiles item unchanged. <!-- test_windows_read_limits.py::test_the_forum_config_keeps_its_findings_and_permission_profiles_item -->

## [block_warned_servers] I can confirm a block for a Claude Code server that matches an open warning.
Issue: https://github.com/chalkbadger/stay-safe/issues/1708
Tests: [tests/block_warned_servers/](../tests/block_warned_servers/)

### Private review in the Claude Code plugin
Tests: [test_startup_offer.py](../tests/block_warned_servers/test_startup_offer.py), [test_block.py](../tests/block_warned_servers/test_block.py)

- The startup notice directs me to `/stay-safe:block` for an affected pin and keeps my private argument out of the notice. <!-- test_startup_offer.py::test_startup_points_to_private_review_without_disclosing_or_writing_the_entry -->
- When my user settings contain the exact command and arguments, the startup notice reports the configured block and drops its offer for that command. <!-- test_startup_offer.py::test_startup_distinguishes_exact_user_blocks_from_remaining_offers -->
- If another warned command still needs a block, I still see the startup offer. <!-- test_startup_offer.py::test_startup_distinguishes_exact_user_blocks_from_remaining_offers -->
- Before I decide, I see the exact command and arguments in order and learn when the block starts and how a changed command gets past it. <!-- test_block.py::test_preview_and_no_leave_user_settings_byte_identical -->
- When I say no my settings stay byte-identical. <!-- test_block.py::test_preview_and_no_leave_user_settings_byte_identical -->
- When I type yes, the plugin appends the previewed entry in my custom Claude Code directory and keeps my previous settings. <!-- test_block.py::test_yes_preserves_settings_and_explains_how_to_undo_just_this_entry -->
- When I add my first block, I keep my theme alongside the new list. <!-- test_block.py::test_first_block_keeps_other_user_settings -->
- If the public data download fails, I see an error before any preview and my settings stay unchanged. <!-- test_block.py::test_download_failure_stops_before_preview -->
- Inside Claude Code, the plugin directs me to a separate terminal without displaying the entry. <!-- test_block.py::test_inside_claude_code_the_command_refuses_even_a_terminal -->
- A disabled server or a command with a nonprinting argument gives me no preview. <!-- test_block.py::test_disabled_and_nonprintable_commands_have_no_preview -->
- A server discovered in a plugin cache stays out of my private block review. <!-- test_block.py::test_cached_plugin_server_is_discovered_but_withheld_from_private_review -->
- Before I confirm on POSIX, I see when the file mode will change from 0640 or 0644 to 0600. <!-- test_block.py::test_existing_list_undo_restores_bytes_and_reports_posix_mode_before_consent -->
- After removing the entry from my existing list, I can use the displayed mode to restore my previous POSIX permissions. <!-- test_block.py::test_existing_list_undo_restores_bytes_and_reports_posix_mode_before_consent -->
- My undo instructions distinguish a new setting from a new file and tell me how to keep later edits. <!-- test_block.py::test_undo_distinguishes_a_new_setting_from_a_new_file_and_keeps_later_edits -->
- I can follow the removal instructions to restore my original settings. <!-- test_block.py::test_yes_preserves_settings_and_explains_how_to_undo_just_this_entry -->
- When I confirm the first of two commands and leave the second unanswered, my default user settings block the first command alone. <!-- test_block.py::test_each_command_needs_fresh_consent_in_the_default_home -->
- Sending yes through redirected input leaves my settings unchanged. <!-- test_block.py::test_redirected_yes_cannot_preview_or_write -->
- I get no offer for an ambiguous command, a substitution, a remote address without a matching warning, a resolved warning or a fixed pin. <!-- test_block.py::test_no_offer_for_ambiguous_substituted_remote_resolved_or_fixed_servers -->
- I get no offer when project MCP data has duplicate keys or cannot be read. <!-- test_block.py::test_duplicate_keys_and_unread_sources_withhold_the_offer -->
- The plugin preserves malformed settings and edits I make during confirmation. <!-- test_block.py::test_unsafe_settings_and_concurrent_edits_are_preserved -->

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

### How the report lists my Claude Code hooks
Tests: [test_claude_programs.py](../tests/see_what_my_hooks_can_do/test_claude_programs.py)

- A command hook on `SessionStart`, `PreToolUse`, `Stop` or nine other events lists its command withheld. <!-- test_claude_programs.py::test_a_command_hook_on_any_event_is_listed_with_its_command_withheld -->
- An HTTP hook is listed as "HTTP hook" by event and position, with its address withheld. <!-- test_claude_programs.py::test_http_and_mcp_hooks_are_labelled_by_kind_and_event -->
- Hooks in my project's settings are marked as project settings. <!-- test_claude_programs.py::test_project_settings_mark_hooks_and_take_the_mode_from_other_files -->
- Setting `disableAllHooks` in the same file lists my hooks as turned off. <!-- test_claude_programs.py::test_disable_all_hooks_turns_off_hooks_in_the_same_file -->
- A tool-call `if` rule means a `SessionStart` hook never runs and a `PreToolUse` hook runs only for matching calls. <!-- test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps -->
- A command hook with `args` is listed with its arguments withheld. <!-- test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps -->
- Hooks under a misspelled event are skipped, with the event's name withheld. <!-- test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps -->
- A malformed hook is reported as a gap naming what's wrong. <!-- test_claude_programs.py::test_malformed_hooks_name_the_field -->

### Assay badges for Claude Code hooks that run Prismor's dispatcher from outside the project
Tests: [test_prismor_hook_badges.py](../tests/see_what_my_hooks_can_do/test_prismor_hook_badges.py)

- I see the linked Guarded badges, their tested release and the data publication date when I scan settings with Prismor's installer hooks in Markdown and JSON. In a plain Markdown scan I see the badges and the bundled data's publication date. <!-- test_prismor_hook_badges.py::test_installer_hooks_show_both_linked_guarded_badges_beside_their_settings_entry -->
- My project settings show no badges for a hook that uses a relative path to the dispatcher or Python. <!-- test_prismor_hook_badges.py::test_project_settings_with_a_relative_dispatcher_or_python_path_get_no_badges -->
- My project settings show no badges for a hook that uses an absolute dispatcher path inside the project. <!-- test_prismor_hook_badges.py::test_project_settings_with_an_absolute_dispatcher_inside_the_project_get_no_badges -->
- My project settings show both badges in Markdown and JSON for a Prismor installer hook with the dispatcher outside the project. <!-- test_prismor_hook_badges.py::test_project_settings_with_an_absolute_dispatcher_outside_the_project_get_both_badges -->
- My installed hook commands and paths stay out of Markdown, JSON and SARIF. <!-- test_prismor_hook_badges.py::test_installer_command_and_paths_are_withheld_in_all_three_formats -->
- Prismor's dogfood hooks, its Codex dispatcher and commands in other forms get no badge. <!-- test_prismor_hook_badges.py::test_dogfood_codex_and_other_scripts_get_no_prismor_badge -->
- When I scan settings with only a hook and select missing or invalid Chalkbadger data, I see the data gap in Markdown and JSON and the scan exits with status 2. <!-- test_prismor_hook_badges.py::test_unusable_data_keeps_the_existing_gap_and_exits_two_for_a_hook_only_scan -->

### Claude Code hook findings and how to remove a hook
Tests: [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py), [test_claude_advice.py](../tests/see_what_my_hooks_can_do/test_claude_advice.py), [test_plugin_advice.py](../tests/see_what_my_hooks_can_do/test_plugin_advice.py), [test_keep_or_change.py](../tests/see_what_my_hooks_can_do/test_keep_or_change.py), [test_claude_hosted.py](../tests/see_what_my_hooks_can_do/test_claude_hosted.py)

- A hook in my project's `.claude/settings.json` gives a program finding tied to that file. <!-- test_claude_program_risks.py::test_project_only_hook_is_reported_from_the_project_file_with_its_command_withheld -->
- A command hook in my selected settings file still gives a program finding when the file leaves out the permission mode. <!-- test_claude_program_risks.py::test_a_selected_command_hook_still_has_a_finding_without_a_mode -->
- The same hook in my user settings gives a finding tied to my user file. <!-- test_claude_program_risks.py::test_the_same_hook_in_user_settings_is_tied_to_the_user_file -->
- An HTTP hook in my project gives a network finding with its address withheld. <!-- test_claude_program_risks.py::test_an_http_hook_is_a_network_finding_with_its_address_withheld -->
- With an untested `allowedHttpHookUrls` pattern in my user file or the hook's file, the finding says the match wasn't checked. <!-- test_claude_program_risks.py::test_an_http_hook_names_the_allowlist_it_did_not_check -->
- With an untested HTTP hook address or allowlist pattern, I still see the network finding and that the match wasn't checked. <!-- test_claude_program_risks.py::test_an_unchecked_http_pattern_or_address_keeps_the_network_finding -->
- When my HTTP hook address matches a recognized allowlist pattern, I still see the network finding without the unchecked-match wording. <!-- test_claude_program_risks.py::test_a_matching_http_allowlist_keeps_the_network_finding_without_the_unchecked_wording -->
- When my HTTP hook and its covering patterns have tested forms with no match, or the lists are empty, I see the hook listed as blocked with a gap naming settings that could add patterns. <!-- test_claude_program_risks.py::test_an_unmatched_http_allowlist_blocks_the_hook_with_an_unread_settings_gap -->
- With matching, blocked and unchecked HTTP hooks in one file, I see the block in Setup and the other hooks as senders in the network finding. <!-- test_claude_program_risks.py::test_mixed_http_hooks_report_the_block_by_position_and_keep_the_other_hooks_in_the_finding -->
- When my allowlist blocks one of two HTTP hooks in a file, I see the block on its own hook's line in Setup. <!-- test_claude_program_risks.py::test_setup_gives_each_mixed_http_hook_its_own_line -->
- When my allowlist blocks one of two HTTP hooks in a file or across my settings files, Not checked says it blocks some HTTP hooks, points to Setup for their locations and names settings that could add patterns. <!-- test_claude_program_risks.py::test_the_http_allowlist_gap_names_a_partial_block_across_settings_files -->
- Markdown Setup shows an empty HTTP allowlist or withholds its patterns. For an empty list blocking `Stop` or `PreToolUse`, it shows the block and location without the hook's effect. <!-- test_claude_program_risks.py::test_http_hook_setup_shows_allowlist_state_and_omits_the_blocked_hooks_effect -->
- When one of my user and project files has an empty list and the other has a pattern, I still see the HTTP hook's network finding. <!-- test_claude_program_risks.py::test_a_non_empty_http_allowlist_in_either_file_keeps_the_network_finding -->
- When my project has an empty list and my user settings supply an invalid list, I still see the HTTP hook's network finding and that the match wasn't checked. <!-- test_claude_program_risks.py::test_an_invalid_http_allowlist_beside_an_empty_list_keeps_the_network_finding -->
- When I select two settings files separately with `--config`, I still see the network finding for a hook in one file when the empty list is in the other. <!-- test_claude_program_risks.py::test_an_empty_http_allowlist_does_not_block_hooks_in_another_selected_file -->
- A hook finding tells me which hook to remove and in which file. <!-- test_claude_advice.py::test_program_settings_say_how_to_remove_them_and_where_to_look -->
- For an exec-form hook, the Check tells me to look at its `args` too. <!-- test_claude_program_risks.py::test_an_exec_form_hook_points_to_its_args -->
- A plugin hook's advice says where to set its `enabledPlugins` entry to `false`. <!-- test_plugin_advice.py::test_plugin_hook_advice_names_the_file_the_edit_and_what_turning_the_plugin_off_costs -->
- A hook whose `type` is a list or an object is reported as a gap. <!-- test_claude_program_risks.py::test_a_handler_with_a_list_or_object_type_is_a_gap_beside_the_valid_hook -->
- After I remove one of two command hooks as advised, the other is still reported. <!-- test_claude_program_risks.py::test_removing_one_of_two_command_hooks_keeps_the_other -->
- With two hooks running one program, the advice says other hooks can still run it. <!-- test_keep_or_change.py::test_removing_one_of_two_hooks_keeps_the_other_call_at_the_same_event -->
- Removing the hook from my cloud checkout removes its finding. <!-- test_claude_hosted.py::test_cloud_discovery_identifies_the_project_hook_and_its_removal -->

### What a Claude Code pre-tool hook receives and can decide
Tests: [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py), [test_pretool_command_permission.py](../tests/see_what_my_hooks_can_do/test_pretool_command_permission.py), [test_auto_mode_hook_ask.py](../tests/see_what_my_hooks_can_do/test_auto_mode_hook_ask.py), [test_pretool_guard.py](../tests/see_what_my_hooks_can_do/test_pretool_guard.py)

- In Markdown, terminal text, JSON and SARIF, I see once that my hook depends on the client loading it, with advice to verify it there and enforce shared rules outside Claude Code. <!-- test_pretool_guard.py::test_one_guard_note_follows_the_deciding_hook_that_receives_bash_input -->
- When my hook can decide a Bash call, the finding explains once that checking command text before execution cannot enforce file write limits and points to `sandbox.filesystem.denyWrite` for sandboxed commands. <!-- test_pretool_guard.py::test_one_guard_note_follows_the_deciding_hook_that_receives_bash_input -->
- I see the missing sandbox write-block steps once in the hook findings, even when my file hook and Bash hook need the same changes. <!-- test_pretool_guard.py::test_sandbox_steps_follow_the_bash_snapshot_and_share_matching_file_advice -->
- In auto mode the reported skipped prompt stays in the paragraph before the guard guidance. <!-- test_pretool_guard.py::test_auto_mode_ask_warning_stays_before_the_guard_paragraph -->
- For my Edit and Write guard I see the client condition and existing warning about Bash writes without a Bash input warning. <!-- test_pretool_guard.py::test_file_guards_keep_the_write_warning_and_only_get_the_client_condition -->
- Without a pre-tool decision I see neither guard limit. <!-- test_pretool_guard.py::test_no_guard_advice_without_a_pretool_decision -->
- I see both limits for Bash guards in user and project settings, cached plugin hooks and explicitly selected local and managed files. <!-- test_pretool_guard.py::test_user_project_selected_local_managed_and_plugin_guards_share_the_limits -->
- A `PreToolUse` command hook's finding says it can block, change or approve tool calls. <!-- test_claude_program_risks.py::test_a_hook_that_can_approve_tool_calls_says_so_in_the_finding -->
- A pre-tool command hook's finding says it receives the tool's name and arguments. <!-- test_pretool_command_permission.py::test_one_reviewing_program_sees_arguments_and_can_stop_change_or_approve_the_call -->
- For a lone pre-tool hook, with or without `args`, the finding says it receives the tool's name and arguments. <!-- test_pretool_command_permission.py::test_a_lone_pretool_command_receives_input_with_or_without_launcher_arguments -->
- With two pre-tool command hooks, the finding says each matching hook receives the tool's name and arguments. <!-- test_pretool_command_permission.py::test_two_eligible_pretool_commands_each_receive_the_inputs_for_their_matching_calls -->
- Beside a permission-request hook, the finding says a pre-tool hook can also block the call. <!-- test_pretool_command_permission.py::test_mixed_hook_types_share_one_permission_explanation_and_identify_who_can_block -->
- With startup and pre-tool command hooks, each edit entry states its own hook's effect. <!-- test_claude_program_risks.py::test_command_hooks_match_the_permission_explanation_to_triggers_and_edit_locations -->
- For one or two pre-tool hooks in my project, the finding says Claude Code runs them from a project's settings. <!-- test_pretool_command_permission.py::test_project_trust_names_the_hook_even_after_mentioning_its_program_and_rules -->
- If my project file has other hooks, the finding covers every hook in it. <!-- test_pretool_command_permission.py::test_project_trust_covers_every_hook_when_the_file_also_has_hooks_for_other_events -->
- A background, invalid or turned-off pre-tool hook gets no warning that it can approve calls. <!-- test_pretool_command_permission.py::test_only_matching_foreground_pretool_commands_get_the_permission_explanation -->
- A prompt or agent hook on `PreToolUse` or `PermissionRequest` is listed with no finding. <!-- test_claude_program_risks.py::test_prompt_and_agent_hooks_on_decision_events_state_their_effect -->
- With grouped pre-tool hooks and auto mode, I see one reported skipped prompt with its source, and the advised default-mode edit clears it while the hooks stay listed. <!-- test_auto_mode_hook_ask.py::test_grouped_pretool_hooks_report_one_skipped_prompt_and_the_advised_edit_clears_it -->
- With an HTTP pre-tool hook and auto mode, I see the reported skipped prompt and its incident ID in JSON and SARIF. <!-- test_auto_mode_hook_ask.py::test_auto_mode_hook_warning_and_source_are_in_json_and_sarif -->
- With a background, invalid, turned-off or blocked hook, a prompt hook, a permission-request hook, or a standalone ask rule in auto mode, I see no hook-ask warning. <!-- test_auto_mode_hook_ask.py::test_auto_mode_without_a_pretool_permission_decision_has_no_hook_ask_warning -->
- When my discovered settings select or use built-in auto mode, the reported skipped prompt for my project hook clears after I make the default-mode edit the report names. <!-- test_auto_mode_hook_ask.py::test_project_hook_uses_the_applied_auto_mode_and_the_advised_edit_clears_it -->
- When my selected settings omit the mode, I see the reported skipped prompt with built-in auto and can clear it by making the default-mode edit in the report. <!-- test_auto_mode_hook_ask.py::test_hook_in_a_selected_file_with_built_in_auto_loses_the_warning_after_the_advised_edit -->
- With an unread project-local settings file, my project hook stays listed with the inspection gap and no hook-ask warning. <!-- test_auto_mode_hook_ask.py::test_unread_local_settings_leave_the_hook_listed_without_the_auto_mode_warning -->

### Keeping a Claude Code pre-tool hook I rely on
Tests: [test_keep_a_pretool_hook.py](../tests/see_what_my_hooks_can_do/test_keep_a_pretool_hook.py)

- For one project hook, the advice says to move it to user or managed settings. <!-- test_keep_a_pretool_hook.py::test_a_project_hook_can_be_kept_and_moved_out_of_the_project -->
- Several project hooks share that move advice once. <!-- test_keep_a_pretool_hook.py::test_several_project_hooks_are_moved_together -->
- Beside a permission-request hook, the move advice names only the `PreToolUse` hooks. <!-- test_keep_a_pretool_hook.py::test_beside_a_permission_request_hook_the_advice_counts_and_names_only_pretool_hooks -->
- A permission-request hook alone gets removal advice and no advice to keep it. <!-- test_keep_a_pretool_hook.py::test_a_permission_request_hook_alone_gets_no_keep_advice -->
- For several user hooks, the advice says to keep them without moving them. <!-- test_keep_a_pretool_hook.py::test_several_user_hooks_are_kept_where_they_are -->
- One user hook gets the same advice. <!-- test_keep_a_pretool_hook.py::test_a_user_hook_can_be_kept_without_being_moved -->
- For several hooks in `--config` files, the advice says to keep them in user or managed settings. <!-- test_keep_a_pretool_hook.py::test_several_hooks_in_selected_files_share_the_keep_advice_and_one_limit -->
- For one `--config` hook, that advice precedes the removal steps. <!-- test_keep_a_pretool_hook.py::test_a_selected_file_says_where_to_keep_the_hook_and_how_to_remove_it -->
- In a hosted session, a `--config` hook gets only removal advice. <!-- test_keep_a_pretool_hook.py::test_a_selected_file_in_a_hosted_session_keeps_only_the_removal_sentence -->
- A hosted project hook gets the same advice. <!-- test_keep_a_pretool_hook.py::test_a_hosted_session_keeps_only_the_removal_sentence -->
- Where the hook lives doesn't change the finding count or exit status in Markdown, JSON or SARIF. <!-- test_keep_a_pretool_hook.py::test_the_placement_changes_no_count_status_or_withheld_command_in_any_format -->
- The same hook in my user and project settings states the managed-settings limit once. <!-- test_keep_a_pretool_hook.py::test_the_managed_settings_limit_is_stated_once_per_report -->
- With a plugin's pre-tool hook beside mine, the managed-settings limit appears once. <!-- test_keep_a_pretool_hook.py::test_a_plugin_hook_leaves_the_limit_for_my_own_hook -->

### When a Claude Code pre-tool hook fails or times out
Tests: [test_command_hook_failure.py](../tests/see_what_my_hooks_can_do/test_command_hook_failure.py), [test_hook_exit_code_hidden.py](../tests/see_what_my_hooks_can_do/test_hook_exit_code_hidden.py), [test_claude_hook_timeout.py](../tests/see_what_my_hooks_can_do/test_claude_hook_timeout.py), [test_missing_hook_script.py](../tests/see_what_my_hooks_can_do/test_missing_hook_script.py)

- Each pre-tool command hook says whether a failure blocks the call or lets it continue. <!-- test_command_hook_failure.py::test_each_command_hook_explains_its_own_failure_policy -->
- For pre-tool command or HTTP hooks that continue on failure, the entry points to normal permission checks in default mode. In bypass mode it warns the call can run without asking and suggests `"onFailure": "block"`. A blocking command hook in bypass mode says it stops the call. <!-- test_command_hook_failure.py::test_bypass_and_on_failure_determine_what_a_failed_pretool_hook_does -->
- When the shared project sets `plan`, `default`, `manual`, `acceptEdits` or `dontAsk` over user bypass, I see that terminal sessions here use normal permission checks when a command or HTTP pre-tool hook continues after failure. <!-- test_command_hook_failure.py::test_project_startup_restores_normal_hook_checks_until_i_remove_the_mode -->
- When a cached plugin's pre-tool hook continues on failure in bypass mode, its entry explains that the call can run without asking. <!-- test_command_hook_failure.py::test_a_cached_plugin_hook_explains_bypass_failure_and_keeps_its_plugin_advice -->
- With HTTP and command pre-tool hook findings, I see the shared version and Code Mode condition once in the report's limits. <!-- test_command_hook_failure.py::test_http_and_command_findings_share_the_version_and_code_mode_scope -->
- With shell hooks in two selected settings files, I see their shared Windows Git Bash exception once in the report's limits. <!-- test_command_hook_failure.py::test_command_findings_in_two_selected_files_share_the_windows_exception -->
- In discovery, a missing absolute or `~/` script gets a notice before its hook's failure advice until I restore it. Paths and private names stay hidden. <!-- test_missing_hook_script.py::test_missing_script_is_named_at_its_hook_without_exposing_its_path -->
- When several pre-tool hooks have missing scripts, the title names each script location with one shared consequence. The version and Windows conditions appear once under Check, and each hook keeps its failure behavior and action. <!-- test_missing_hook_script.py::test_three_missing_pretool_scripts_share_title_and_scope_but_keep_each_hook_effect -->
- With a missing `PreToolUse` guard script, I see that the script is missing in the linked finding title. <!-- test_missing_hook_script.py::test_missing_guard_script_replaces_the_decision_in_the_headline_and_overview -->
- A missing `Stop` script appears in the linked finding title and JSON explanation. With a working `Stop` hook alongside it, the title names the working hook and the details and JSON show both its effect and the missing script. <!-- test_missing_hook_script.py::test_missing_stop_script_replaces_the_effect_in_the_headline_and_overview -->
- With one missing and one present `PreToolUse` script, I see the missing script in the linked finding title and the working hook's decision in the details. <!-- test_missing_hook_script.py::test_mixed_script_paths_keep_the_decision_for_the_working_hook -->
- With a missing `Stop` or `PreToolUse` script, I see its location without a capability in the Rule line, setup and JSON evidence. <!-- test_missing_hook_script.py::test_missing_scripts_list_their_location_without_capability_in_both_reports -->
- With a missing `Stop` script, I see no `/goal` example or I52 citation in the finding. <!-- test_missing_hook_script.py::test_missing_stop_script_has_no_goal_story_or_incident_citation -->
- With a missing `Stop` script, its entry says it runs a command on `Stop`, that its script is missing and how to delete the hook. <!-- test_missing_hook_script.py::test_missing_stop_entry_describes_running_the_command_and_deleting_the_hook -->
- With a missing script in a background `PreToolUse` or `PermissionRequest` hook, its entry says it runs a command on that event and that its script is missing. <!-- test_missing_hook_script.py::test_missing_background_pretool_and_permission_request_entries_describe_running_the_command -->
- With one missing and one present `Stop` script, I see the working hook's effect in its evidence and entry, with the `/goal` example and I52 citation still in the finding. <!-- test_missing_hook_script.py::test_mixed_stop_scripts_preserve_only_the_working_hooks_effect -->
- With my guard script present, I see its decision in the linked finding title and its failure advice in the entry. <!-- test_missing_hook_script.py::test_present_guard_script_keeps_its_decision_and_entry -->
- A `PostToolUse` or `Stop` hook gets the missing-script sentence until I restore its script. <!-- test_missing_hook_script.py::test_post_tool_and_stop_hooks_report_a_missing_script -->
- A relative path, shell expression or command with arguments gets no missing-script sentence. <!-- test_missing_hook_script.py::test_ambiguous_and_exec_form_commands_get_no_missing_script_sentence -->
- A missing script gets no sentence when I select the settings file with `--config` or scan it in a hosted session. <!-- test_missing_hook_script.py::test_selected_and_hosted_settings_get_no_missing_script_sentence -->
- A hook turned off by `disableAllHooks` in user settings, a hook with an invalid `onFailure` and a startup hook with an `if` rule get no missing-script sentence. <!-- test_missing_hook_script.py::test_turned_off_invalid_and_never_running_hooks_get_no_missing_script_sentence -->
- A user hook blocked by `allowManagedHooksOnly` gets no missing-script sentence. <!-- test_missing_hook_script.py::test_managed_hooks_only_suppresses_the_missing_script_sentence -->
- A cached plugin hook gets no missing-script sentence. <!-- test_missing_hook_script.py::test_plugin_hook_gets_no_missing_script_sentence -->
- `PostToolUse`, `PermissionRequest`, background or turned-off command hooks get no failure sentence. <!-- test_command_hook_failure.py::test_only_valid_foreground_pretooluse_hooks_get_failure_advice -->
- Beside a foreground hook, a background hook gets no failure advice. <!-- test_command_hook_failure.py::test_a_background_hook_beside_a_foreground_hook_gets_no_failure_advice -->
- A hook with `args` gets no Windows Git Bash exception in its failure advice. <!-- test_command_hook_failure.py::test_an_exec_form_hook_gets_no_windows_shell_exception -->
- The report warns that a hook ending in `|| true` lets crashes through. <!-- test_hook_exit_code_hidden.py::test_a_command_that_always_exits_zero_says_a_crash_lets_the_call_through_and_what_to_change -->
- A plugin hook whose command ends in `|| true` says to ask the plugin's author to change it. <!-- test_hook_exit_code_hidden.py::test_a_plugin_hook_that_always_exits_zero_asks_its_author_for_the_change -->
- A command whose exit status still reaches Claude Code gets the usual failure advice. <!-- test_hook_exit_code_hidden.py::test_other_endings_and_shells_keep_the_failure_advice -->
- For a command ending in `|| true`, the report shows only that ending. The JSON scope and full scope guide name the endings the report can show. <!-- test_hook_exit_code_hidden.py::test_the_headline_counts_and_exit_status_stay_and_only_the_ending_of_the_command_is_shown -->
- A pre-tool HTTP hook's entry says whether a failed service blocks the call. <!-- test_claude_hook_timeout.py::test_a_pretooluse_http_hook_says_what_happens_when_it_fails -->
- Two HTTP hooks with different `onFailure` values each say what their own failure does. <!-- test_claude_hook_timeout.py::test_each_http_hook_says_what_its_own_failure_does -->
- An invalid or turned-off HTTP hook, or one on `PostToolUse` or `PermissionRequest`, gets no failure sentence. <!-- test_claude_hook_timeout.py::test_an_invalid_turned_off_or_other_event_http_hook_says_nothing_about_failure -->
- With an unread `.claude/settings.local.json`, Markdown adds "as long as hooks stay on" to a blocking command or HTTP hook's failure advice. It omits that phrase when the file is absent or the hook continues on failure. <!-- test_command_hook_failure.py::test_a_blocking_hook_says_unread_local_settings_can_turn_hooks_off -->
- With one blocking hook finding and an unread local file, I see once in Check that the file can turn off hooks with `disableAllHooks`. <!-- test_command_hook_failure.py::test_one_blocking_hook_finding_keeps_the_unread_local_note_in_check -->
- When the local file could turn off blocking hooks in both findings with `disableAllHooks`, I see that condition once in the report's limits. <!-- test_command_hook_failure.py::test_a_blocking_hook_says_unread_local_settings_can_turn_hooks_off -->

### Codex hooks: what they start and what happens when they fail
Tests: [test_hooks.py](../tests/see_what_my_hooks_can_do/test_hooks.py), [test_codex_hook_failure.py](../tests/see_what_my_hooks_can_do/test_codex_hook_failure.py)

- A hook whose `command` is empty or blank and whose Windows command is set is reported as able to start a program. <!-- test_hooks.py::test_windows_command_alone_reports_program -->
- Without `onFailure`, the finding says a failed hook lets the call run and suggests `onFailure = "block"` for Codex 0.173.0 or later. The setting doesn't apply to skipped hooks. <!-- test_codex_hook_failure.py::test_a_pretooluse_hook_without_onfailure_says_a_failed_check_lets_the_call_run -->
- Adding `onFailure = "block"` makes the next scan say a failed check stops the call. <!-- test_codex_hook_failure.py::test_my_story_adding_onfailure_block_says_a_failed_check_stops_the_call -->
- With `onFailure = "block"` on some hooks, the others are said to let calls run. <!-- test_codex_hook_failure.py::test_hooks_with_and_without_block_say_which_ones_let_the_call_run -->
- With a background hook beside a hook that sets `onFailure = "block"`, the report says which hooks let the call run and that the background hook can't stop it. <!-- test_codex_hook_failure.py::test_a_background_hook_beside_blocking_hooks_never_says_a_failed_check_stops_the_call -->
- An MCP tool hook on `PreToolUse` shows its failure behavior in Your setup. <!-- test_codex_hook_failure.py::test_an_mcp_tool_hook_shows_its_failure_behavior_in_my_setup -->
- An `onFailure` other than `"continue"` or `"block"` is listed under Not checked. <!-- test_codex_hook_failure.py::test_an_unknown_onfailure_value_is_not_checked -->
- Hooks that can't stop a call, such as background hooks, get no failure text. <!-- test_codex_hook_failure.py::test_hooks_that_cannot_stop_a_call_get_no_failure_text -->
- Only findings with a synchronous `PreToolUse` command hook tell me to check `sandbox_mode` for commands Codex types into an open terminal, once in What to do and once in the JSON explanation. <!-- test_codex_hook_failure.py::test_only_findings_with_synchronous_pretooluse_commands_explain_terminal_scope -->

### Codex hooks that request workspace roots
Tests: [test_codex_workspace_roots.py](../tests/see_what_my_hooks_can_do/test_codex_workspace_roots.py)

- In Markdown, terminal text, JSON and SARIF, I can locate a command or MCP tool hook requesting workspace roots on `PreToolUse`, `PostToolUse`, `Stop` or `SubagentStop` and see how to turn the request off. <!-- test_codex_workspace_roots.py::test_requests_identify_the_event_handler_and_opt_out -->
- For an MCP tool request I see that its argument template selects what the tool gets. <!-- test_codex_workspace_roots.py::test_requests_identify_the_event_handler_and_opt_out -->
- For two MCP requests in one group I see both hook numbers with one explanation and opt-out. <!-- test_codex_workspace_roots.py::test_two_mcp_requests_share_the_explanation_and_opt_out -->
- I see no request with a false or missing flag or with true on `SessionStart`. <!-- test_codex_workspace_roots.py::test_unrequested_or_unsupported_roots_stay_out -->
- When `includeWorkspaceRoots` is malformed, I see the field under Not checked alongside the existing hook report. <!-- test_codex_workspace_roots.py::test_bad_flags_leave_the_program_and_failure_policy_visible -->
- I see separate requests from my home and system `hooks.json` files. <!-- test_codex_workspace_roots.py::test_home_and_system_files_keep_separate_requests -->
- When I select my project's hook file with its workspace, I see the request alongside the checkout warning. <!-- test_codex_workspace_roots.py::test_selected_project_request_keeps_the_checkout_warning -->

### Claude Code hooks whose output can tell Claude what to install or run
Tests: [test_hook_output.py](../tests/see_what_my_hooks_can_do/test_hook_output.py)

- The finding says what a `SessionStart` command hook prints is added to Claude's context. <!-- test_hook_output.py::test_a_command_hook_whose_plain_output_claude_reads_gets_the_sentence_in_settings_and_plugins -->
- Each such hook in a file gets its own warning naming its event and position. <!-- test_hook_output.py::test_each_of_several_such_hooks_is_named_in_its_sentence -->
- A command hook on `PreToolUse`, `PostToolUse` or `Stop` gets no such warning. <!-- test_hook_output.py::test_a_hook_whose_plain_output_claude_doesnt_add_gets_no_sentence -->
- My project's `SessionStart` hook of plain `true` or `pwd` gets no such warning. <!-- test_hook_output.py::test_a_project_startup_hook_that_stay_safe_reads_as_true_or_pwd_gets_no_sentence -->
- Markdown, JSON and SARIF reports show a `SessionStart` hook's warning without its command or web address. <!-- test_hook_output.py::test_every_format_shows_the_sentence_and_withholds_the_command_and_address -->

### Claude Code hooks that keep Claude, a subagent or a teammate working
Tests: [test_claude_hook_effects.py](../tests/see_what_my_hooks_can_do/test_claude_hook_effects.py)

- A command or HTTP hook on `Stop`, `SubagentStop`, `TeammateIdle`, `TaskCompleted` or `TaskCreated` gets its event's effect. <!-- test_claude_hook_effects.py::test_each_event_gets_the_effect_the_pinned_table_gives_it_and_no_other -->
- A `Stop` command hook's finding says it can block stopping and keep Claude working. <!-- test_claude_hook_effects.py::test_a_stop_command_hook_says_it_can_block_stopping_and_a_notification_one_does_not -->
- A `Stop` command hook gets its own entry saying where to delete it. <!-- test_claude_hook_effects.py::test_a_stop_command_hook_gets_its_own_entry_with_the_edit -->
- In a `Stop` group, only hooks Claude Code waits for get the keep-working claim. <!-- test_claude_hook_effects.py::test_each_decision_belongs_to_its_own_stop_handler -->
- A prompt or agent hook on `Stop` or `SubagentStop` is said to block stopping. <!-- test_claude_hook_effects.py::test_prompt_and_agent_hooks_get_the_effect_the_docs_give_their_event -->
- Each prompt or agent hook that can keep a teammate working gets its own entry. <!-- test_claude_hook_effects.py::test_the_teammate_sample_shows_each_hook_that_keeps_the_teammate_working -->
- A `TeammateIdle` agent hook turned off by `disableAllHooks` gets no keep-working entry. <!-- test_claude_hook_effects.py::test_a_disabled_teammate_hook_gets_no_entry -->
- With `disableAllHooks` set to `true`, a `Stop` command hook loses the keep-working sentence. <!-- test_claude_hook_effects.py::test_a_disabled_stop_hook_does_not_say_it_can_block_stopping -->
- A `Stop` prompt hook turned off by `disableAllHooks` isn't said to block stopping. <!-- test_claude_hook_effects.py::test_a_disabled_prompt_hook_on_stop_does_not_say_it_can_block_stopping -->
- A prompt or agent hook on `Stop` with an invalid `timeout` gets no keep-working claim. <!-- test_claude_hook_effects.py::test_an_invalid_prompt_or_agent_hook_makes_no_effect_claim -->
- A `Stop` command hook with an invalid `timeout`, `async` or `matcher` gets no such claim. <!-- test_claude_hook_effects.py::test_a_hook_with_an_invalid_field_makes_no_effect_claim -->
- `async` or `asyncRewake` set to text removes that hook's claim on all five events. <!-- test_claude_hook_effects.py::test_a_wait_field_set_to_text_makes_no_effect_claim_on_any_of_the_five_events -->
- For command or HTTP hooks Claude Code waits for on `Stop`, `SubagentStop` or `TeammateIdle` in settings or plugins, Markdown and JSON cite I52. The finding explains that `/goal` caused the loop rather than a settings hook. <!-- test_claude_hook_effects.py::test_a_hook_that_can_keep_work_going_cites_the_goal_loop_as_a_related_case -->
- Command hooks get no I52 on `SessionStart`, `TaskCompleted`, `TaskCreated` or `async` `Stop`. With `asyncRewake`, I52 is absent on `SubagentStop` and `TeammateIdle`, and on `Stop` with an invalid `timeout` or an `if` rule. <!-- test_claude_hook_effects.py::test_a_hook_that_cannot_keep_work_going_cites_no_goal_loop -->
- An `asyncRewake` `Stop` command hook in settings or a plugin can wake Claude after it stops but can't block, approve or rewrite the call. Markdown and JSON cite I52 and Markdown describes the `/goal` case. <!-- test_claude_hook_effects.py::test_an_async_rewake_stop_hook_says_it_can_wake_claude_and_cites_the_goal_loop -->
- My enabled `asyncRewake` `Stop` command hook shows "may wake Claude" in the setting summary and setup. <!-- test_claude_hook_effects.py::test_an_async_rewake_stop_hook_shows_the_wake_in_the_setting_and_setup -->
- I scan an `asyncRewake` `Stop` hook beside another and see its own entry say it can wake Claude. <!-- test_claude_hook_effects.py::test_an_async_rewake_stop_hook_beside_another_gets_an_entry_saying_it_can_wake_claude -->
- I scan an `asyncRewake` `SubagentStop` or `TeammateIdle` command hook and see no claim it can wake Claude. <!-- test_claude_hook_effects.py::test_an_async_rewake_hook_on_subagent_stop_or_teammate_idle_says_nothing_about_waking -->
- I turn off a `Stop` command hook with `disableAllHooks` and see no I52 in Markdown. <!-- test_claude_hook_effects.py::test_a_stop_hook_turned_off_by_disable_all_hooks_cites_no_goal_loop -->
- I save the page for a `Stop` command hook and see the related case citing I52. <!-- test_claude_hook_effects.py::test_the_saved_page_cites_the_goal_loop_for_a_stop_hook -->
- For prompt or agent hooks that can keep work going in settings or plugins, Markdown and JSON link I52. Setup explains the loop came from `/goal` rather than a settings hook. <!-- test_claude_hook_effects.py::test_a_prompt_or_agent_hook_that_can_keep_work_going_cites_the_goal_loop -->
- Markdown and JSON omit I52 for prompt or agent hooks on `PreToolUse` or `TaskCompleted`, a `TeammateIdle` prompt without `continueOnBlock` and a `Stop` prompt turned off by `disableAllHooks`. Setup still lists the disabled hook. <!-- test_claude_hook_effects.py::test_a_prompt_or_agent_hook_that_cannot_keep_work_going_cites_no_goal_loop -->

### Advice for Claude Code startup hooks such as `true` and `pwd`
Tests: [test_startup_hook_choices.py](../tests/see_what_my_hooks_can_do/test_startup_hook_choices.py)

- The linked finding pairs each startup hook's purpose with its own hook number. <!-- test_startup_hook_choices.py::test_the_overview_pairs_each_startup_purpose_with_its_hook_number -->
- Removing one of two startup commands leaves the other and the `WebFetch` rule reported. <!-- test_startup_hook_choices.py::test_removing_either_startup_hook_preserves_the_other_and_can_be_undone -->
- The advice says to undo a removal by restoring the handler in its original position. <!-- test_startup_hook_choices.py::test_undo_restores_only_the_removed_handler -->
- Removing one of two `pwd` hooks stops only that hook supplying the directory. <!-- test_startup_hook_choices.py::test_removing_one_of_two_directory_hooks_only_stops_that_hook_from_supplying_the_directory -->
- A single recognized startup hook gets advice for that hook, not a choice. <!-- test_startup_hook_choices.py::test_a_single_startup_hook_is_not_offered_as_a_choice -->
- The explanation says the effect may differ on Windows without Git Bash. <!-- test_startup_hook_choices.py::test_the_explanation_says_it_may_not_hold_in_powershell -->
- A matcher like `resume` gets no claim that Claude receives the directory at startup. <!-- test_startup_hook_choices.py::test_only_a_group_that_matches_startup_gets_the_session_start_explanation -->
- An unfamiliar startup command gets advice to keep it if I trust it. <!-- test_startup_hook_choices.py::test_an_unrecognized_startup_command_keeps_the_trust_advice_and_its_stricter_option -->
- A neighboring hook with its own advice leaves the startup advice in place. <!-- test_startup_hook_choices.py::test_a_neighbor_requiring_its_own_advice_preserves_the_startup_decision -->
- With `disableAllHooks` set, a project startup hook gets no advice to remove it. <!-- test_startup_hook_choices.py::test_other_commands_and_disabled_hooks_do_not_get_a_placeholder_or_directory_recommendation -->

### Project startup hooks planted by a known worm
Tests: [test_worm_hooks.py](../tests/see_what_my_hooks_can_do/test_worm_hooks.py), [test_gemini_worm_hook.py](../tests/see_what_my_hooks_can_do/test_gemini_worm_hook.py)

- A matching `.claude/setup.mjs` names Mini Shai-Hulud (I19) in the Markdown and JSON reports. <!-- test_worm_hooks.py::test_a_matching_loader_names_mini_shai_hulud_in_markdown_and_json -->
- Markdown and JSON identify `.claude/setup.mjs` as a known loader for either published SHA-256 and say "didn't recognize" for a different hash. <!-- test_worm_hooks.py::test_a_loader_with_the_published_sha256_is_named_and_another_is_not -->
- A `.claude` folder that's a symbolic link gives "didn't recognize" with that reason. <!-- test_worm_hooks.py::test_a_linked_claude_folder_is_not_followed_to_the_loader -->
- A missing, unreadable or oversized `.claude/setup.mjs` gets "didn't recognize" with the reason. <!-- test_worm_hooks.py::test_an_unrecognized_loader_gives_its_reason_and_no_match -->
- A hook running `node .github/setup.js` matches the AI Hulud command (I69) without opening the file. <!-- test_worm_hooks.py::test_the_ai_hulud_command_matches_without_opening_its_file -->
- I see where a Gemini project startup hook matches the I69 command, and removing the hook clears that warning. <!-- test_gemini_worm_hook.py::test_gemini_known_startup_command_is_reported_as_a_signature_and_clears -->
- Local, hosted and selected-file reports show the matching worm command even when Claude Code skips the startup hook and explain why it skipped it. <!-- test_worm_hooks.py::test_a_skipped_startup_command_keeps_the_incident_and_explains_the_skip -->
- Beside a skipped startup hook, I still see that the working hook runs. <!-- test_worm_hooks.py::test_the_skip_note_identifies_the_affected_startup_hook_beside_a_working_one -->
- The worm command counts under the matchers `*`, `resume` and `startup`. <!-- test_worm_hooks.py::test_any_matcher_counts_including_the_published_star -->
- The same command in my user settings or a plugin gets no worm warning. <!-- test_worm_hooks.py::test_no_worm_warning_without_the_exact_project_startup_command -->
- In a hosted session, the warning says the file runs in the cloud workspace. <!-- test_worm_hooks.py::test_a_hosted_scan_says_the_cloud_workspace_and_gives_removal_advice -->
- For either worm command, local and hosted Markdown warn that `.vscode/tasks.json` can start the loader when VS Code opens the folder. The task survives `disableAllHooks` locally or hook removal when hosted. Check includes `.vscode/`. <!-- test_worm_hooks.py::test_each_worm_command_warns_about_the_vscode_task_local_and_hosted -->
- I scan both worm commands in one project and the Markdown gives the VS Code warning once, for both worms. <!-- test_worm_hooks.py::test_two_worm_hooks_get_one_vscode_warning_for_both -->
- The worm warning about VS Code appears with no `.vscode` folder and beside a tasks file with no checks-off launch. <!-- test_worm_hooks.py::test_the_vscode_warning_is_independent_of_the_folder_open_task_check -->
- When `disableAllHooks` turns off a startup hook in discovery, the finding and Setup in Markdown and JSON show the configured worm command without saying it runs. <!-- test_worm_hooks.py::test_a_hook_turned_off_by_disable_all_hooks_is_not_described_as_running -->
- Each `--config` file uses its own `disableAllHooks`. For a disabled worm startup hook, the Markdown and JSON gap gives the configured command and next step without saying it runs. The scan exits 2. <!-- test_worm_hooks.py::test_each_selected_startup_gap_respects_its_own_hook_switch -->
- Selecting the file with `--config` lists `.claude/setup.mjs` under Not checked. <!-- test_worm_hooks.py::test_a_selected_file_keeps_the_program_finding_and_says_the_file_was_not_checked -->
- The worm check starts no process and opens no network connection. <!-- test_worm_hooks.py::test_the_check_starts_nothing_and_opens_no_connection -->

### Claude Code project hooks after a branch checkout
Tests: [test_claude_branch_hooks.py](../tests/see_what_my_hooks_can_do/test_claude_branch_hooks.py)

- With command hooks on in my project's `.claude/settings.json`, the branch warning cites I69. For Prismor, Markdown, JSON and SARIF say "the branch that's checked out" and hide the commands. Markdown Check says to review the branch's `.claude/` and hook-script changes or turn off project hooks during review. <!-- test_claude_branch_hooks.py::test_prismor_before_the_fix_says_a_branch_runs_its_hooks_and_the_prompt_hook_can_reject_prompts -->
- A project hook Claude Code skips for an invalid `timeout` keeps the branch warning and I69 alongside the repair. <!-- test_claude_branch_hooks.py::test_a_skipped_hook_keeps_its_repair_and_branch_warning_with_the_reason -->
- A hosted scan omits the checkout warning and I69. <!-- test_claude_branch_hooks.py::test_a_hosted_scan_gets_no_branch_text -->
- Selecting a file with `--config` also omits both. <!-- test_claude_branch_hooks.py::test_a_selected_file_gets_no_branch_text -->
- A user hook gets no checkout warning. <!-- test_claude_branch_hooks.py::test_a_hook_in_user_settings_gets_no_branch_text_but_can_still_reject_prompts -->
- Setting `"disableAllHooks": true` in the project file suppresses the checkout warning and I69. <!-- test_claude_branch_hooks.py::test_a_project_file_that_turns_hooks_off_gets_no_branch_text -->
- When my local file is skipped, the report says the file could turn the hooks off and offers `--agent claude --config .claude/settings.local.json` in Markdown, JSON and SARIF. <!-- test_claude_branch_hooks.py::test_the_skipped_local_file_note_points_to_a_separate_scan -->
- When I select `.claude/settings.local.json` with `--agent claude --config` and it sets `disableAllHooks: true`, the report shows its hook as turned off. <!-- test_claude_branch_hooks.py::test_a_selected_local_file_reports_its_disabled_hook -->

### Codex project hooks after a branch checkout
Tests: [test_codex_branch_hooks.py](../tests/see_what_my_hooks_can_do/test_codex_branch_hooks.py)

- When `--config` selects my project's `.codex/config.toml` and `--workspace` names that project, the command hook warning cites I69. Markdown, JSON and SARIF say the hook comes from "the branch that's checked out" and hide the command. Markdown Check says to read the branch's `.codex/` and hook-script changes. <!-- test_codex_branch_hooks.py::test_my_project_hook_says_its_script_comes_from_the_checked_out_branch -->
- I scan that file and see that Codex's approval covers the hook's entry, including its command, not its script. <!-- test_codex_branch_hooks.py::test_my_project_hook_says_its_script_comes_from_the_checked_out_branch -->
- Selecting that file without `--workspace` gives neither "checked out" nor I69. <!-- test_codex_branch_hooks.py::test_a_project_hook_selected_without_workspace_gets_no_branch_text -->
- Both are absent when `--workspace` names my project but I select another project's `.codex/config.toml`. <!-- test_codex_branch_hooks.py::test_another_projects_codex_config_beside_my_workspace_gets_no_branch_text -->
- Neither appears for a command hook in my user `config.toml`. <!-- test_codex_branch_hooks.py::test_a_user_config_hook_gets_no_branch_text -->
- Neither appears for project hooks that run no command, such as an MCP tool hook. <!-- test_codex_branch_hooks.py::test_a_project_file_whose_hooks_run_no_command_gets_no_branch_text -->
- If stay-safe can't tell whether a selected `config.toml` or `hooks.json` with a command hook belongs to my `--workspace`, Not checked explains why the report leaves the branch question unanswered. For TOML I see neither "checked out" nor I69. <!-- test_codex_branch_hooks.py::test_a_hook_file_stay_safe_cannot_match_to_my_project_is_listed_under_not_checked -->
- I select an unmatched file whose hooks run no command and see no such Not checked item. <!-- test_codex_branch_hooks.py::test_a_hook_file_stay_safe_cannot_match_to_my_project_is_listed_under_not_checked -->
- There is also no such gap when stay-safe matches or rules out the selected file, or I omit `--workspace`. <!-- test_codex_branch_hooks.py::test_a_hook_file_stay_safe_can_match_either_way_gets_no_match_item -->

### Codex hooks found in my home folder
Tests: [test_codex_hooks_json.py](../tests/see_what_my_hooks_can_do/test_codex_hooks_json.py)

- For `~/.codex/hooks.json` or `$CODEX_HOME/hooks.json`, Markdown, JSON and SARIF list the `PreToolUse` program with its command withheld and no branch warning, even with `--workspace`. <!-- test_codex_hooks_json.py::test_a_home_hook_shows_its_event_and_hides_its_command_without_branch_text -->

### Codex hooks found in the system folder
Tests: [test_codex_hooks_json.py](../tests/see_what_my_hooks_can_do/test_codex_hooks_json.py)

- A normal Codex scan lists the `PreToolUse` program from `/etc/codex/hooks.json`. Markdown, JSON and SARIF withhold the command and omit the branch warning even with `--workspace`. <!-- test_codex_hooks_json.py::test_a_system_hook_shows_its_event_and_source_without_the_command_or_branch_warning -->

### Codex hooks in a selected `hooks.json`
Tests: [test_codex_hooks_json.py](../tests/see_what_my_hooks_can_do/test_codex_hooks_json.py)

- Selecting `hooks.json` with `--config` without `--workspace` lists the command hook's event as a program in Markdown, JSON and SARIF without the command, "checked out" or I69. <!-- test_codex_hooks_json.py::test_a_selected_hooks_json_lists_its_command_hook_as_a_program_without_branch_text -->
- When `--config` selects my project's `.codex/hooks.json` and `--workspace` names that project, the command hook gets the same checkout warning in Markdown, JSON and SARIF as `.codex/config.toml`, with the same I69 citation and Markdown Check advice. <!-- test_codex_hooks_json.py::test_my_project_hooks_json_says_its_script_comes_from_the_checked_out_branch -->
- With `--workspace`, another project's `.codex/hooks.json` or a `hooks.json` outside my project's `.codex/` gets neither "checked out" nor I69. <!-- test_codex_hooks_json.py::test_another_folders_hooks_json_beside_my_workspace_gets_no_branch_text -->
- I select a `hooks.json` that isn't a JSON object and see it under Not checked, with no TOML error. <!-- test_codex_hooks_json.py::test_a_hooks_json_that_is_not_a_json_object_is_not_checked -->
- When I select a `hooks.json` with `"hooks": []`, Not checked recommends a JSON object. <!-- test_codex_hooks_json.py::test_a_non_object_hooks_value_in_hooks_json_calls_for_a_json_object -->
- I add `version` beside `hooks`, or `state` inside it, in a `hooks.json` and see each under Not checked. <!-- test_codex_hooks_json.py::test_fields_stay_safe_does_not_read_in_a_hooks_json_are_not_checked -->

### Claude Code prompt hooks that can reject my prompt
Tests: [test_claude_branch_hooks.py](../tests/see_what_my_hooks_can_do/test_claude_branch_hooks.py)

- I scan Prismor's hooks from before their fix and see the prompt hook can reject my prompt. <!-- test_claude_branch_hooks.py::test_prismor_before_the_fix_says_a_branch_runs_its_hooks_and_the_prompt_hook_can_reject_prompts -->
- I scan Prismor's hooks after their fix and don't see that a hook can reject my prompt. <!-- test_claude_branch_hooks.py::test_prismor_after_the_fix_keeps_the_branch_text_without_the_rejected_prompt_text -->
- A `UserPromptSubmit` hook with `exit 2` as separate words gets a prompt rejection warning, even in quotes, after `#` or with `"shell": "powershell"`. The warning stays off for `exit 20`, `myexit 2` or `exit 1`. <!-- test_claude_branch_hooks.py::test_a_prompt_hook_rejects_prompts_only_with_exit_2_as_its_own_word -->
- I put `exit 2` in a background `UserPromptSubmit` hook or a `PreToolUse` hook and don't see that. <!-- test_claude_branch_hooks.py::test_a_background_or_other_event_hook_with_exit_2_gets_no_rejected_prompt_text -->
- In a hosted session, I put `exit 2` in an `async` `UserPromptSubmit` hook and don't see that. <!-- test_claude_branch_hooks.py::test_a_hosted_scan_of_a_background_prompt_hook_gets_no_rejected_prompt_text -->
- I put a `UserPromptSubmit` hook with `exit 2` in my user settings and see it can reject my prompt. <!-- test_claude_branch_hooks.py::test_a_hook_in_user_settings_gets_no_branch_text_but_can_still_reject_prompts -->

### Claude Code hooks that run in the background or never run
Tests: [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py)

- A background `PreToolUse` command hook is reported as unable to block or approve the call. <!-- test_claude_program_risks.py::test_a_background_pre_tool_use_command_cannot_decide -->
- The removal advice names the group whose hook 1 can decide the call. <!-- test_claude_program_risks.py::test_repeated_hook_numbers_name_the_group_that_can_decide -->
- An `async` hook that can run is described as running in the background. <!-- test_claude_program_risks.py::test_an_eligible_async_hook_is_still_described_as_running_in_the_background -->
- A hook whose `if` rule means it never runs gives no finding or gap. <!-- test_claude_program_risks.py::test_hooks_that_never_run_give_no_finding_or_gap -->
- A hook that never runs isn't described as running in the background, even with `async`. <!-- test_claude_program_risks.py::test_a_skipped_async_hook_is_never_described_as_running_in_the_background -->

### Turning Claude Code hooks off and on with `disableAllHooks`
Tests: [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py)

- Disabled hooks stay listed with "if enabled:" before their capabilities. With hooks on, a `PreToolUse` command hook is listed as able to approve calls. <!-- test_claude_program_risks.py::test_a_disabled_hook_states_its_effects_only_as_what_it_would_do_if_enabled -->
- The project's `false` overrides my user `true`, so my user hook still gives a finding. <!-- test_claude_program_risks.py::test_a_project_false_reenables_a_user_hook -->
- The project's `true` lists my user hook as turned off, with no active finding. <!-- test_claude_program_risks.py::test_a_project_true_disables_a_user_hook_and_names_unread_overrides -->
- Setting `true` in my user file leaves the finding while the project file sets `false`. <!-- test_claude_program_risks.py::test_turning_hooks_off_in_user_settings_does_not_override_the_project -->
- With `"yes"` in the project, my user hook still gives an active finding. <!-- test_claude_program_risks.py::test_an_invalid_project_flag_is_a_gap_and_the_hooks_still_count -->
- The gap for a user-file `"yes"` says hooks are off only under a project `true`. <!-- test_claude_program_risks.py::test_an_invalid_user_flag_under_a_project_true_says_the_hooks_are_off -->
- `true` in one `--config` file doesn't turn off a hook in another. <!-- test_claude_program_risks.py::test_explicit_files_keep_their_own_disable_flag -->
- An MCP tool hook is a gap only while it can run. <!-- test_claude_program_risks.py::test_an_mcp_tool_hook_is_a_gap_only_while_it_can_run -->
- Beside a working hook, the MCP gap tells me which hook Claude Code skipped. <!-- test_claude_program_risks.py::test_an_mcp_hook_gap_distinguishes_skipped_uncertain_and_working_handlers -->
- When discovery finds mixed HTTP hooks turned off, I see both hook lines under one disabled summary. <!-- test_claude_program_risks.py::test_setup_gives_each_mixed_http_hook_its_own_line -->
- In a selected file with mixed HTTP hooks turned off, I see each hook on its own line with its details and one disabled summary. <!-- test_claude_program_risks.py::test_selected_disabled_mixed_http_hooks_keep_both_list_items -->

### Hook types each Claude Code event supports
Tests: [test_claude_hook_pairs.py](../tests/see_what_my_hooks_can_do/test_claude_hook_pairs.py)

- Every unsupported pairing of event and hook type gets a skip note. <!-- test_claude_hook_pairs.py::test_each_event_and_type_pair_is_checked_against_the_pinned_table -->
- An HTTP hook on `SessionStart` is listed as skipped, with no network finding. <!-- test_claude_hook_pairs.py::test_an_http_hook_on_session_start_keeps_its_place_without_a_network_finding -->
- A supported HTTP hook keeps its network finding beside an unsupported one. <!-- test_claude_hook_pairs.py::test_a_supported_http_hook_keeps_its_finding_beside_an_unsupported_one -->
- A command hook on `PreSkillShellCommand` notes that it needs Claude Code v2.1.332 or later. <!-- test_claude_hook_pairs.py::test_a_command_hook_on_pre_skill_shell_command_is_recognized_with_its_version_and_filter -->
- A prompt or agent hook on `PreSkillShellCommand` is said to block matching injected shell commands. <!-- test_claude_hook_pairs.py::test_prompt_and_agent_hooks_on_pre_skill_shell_command_say_they_block_matching_commands -->
- A project `disableAllHooks` of `true` drops the blocking claim from my user `PreSkillShellCommand` hook. <!-- test_claude_hook_pairs.py::test_a_project_setting_that_disables_a_user_skill_hook_drops_the_blocking_effect -->
- A prompt or agent hook turned off in its own file keeps its version note. <!-- test_claude_hook_pairs.py::test_a_disabled_prompt_or_agent_skill_hook_keeps_its_version_note_and_drops_the_blocking_effect -->

### Hooks in forked Claude Code skills
Tests: [test_claude_skill_hooks.py](../tests/see_what_my_hooks_can_do/test_claude_skill_hooks.py)

- Forked user and project skills with hooks get a warning even with an indentless allowed-tools list. It points to settings hooks, permission denies and sandbox read denies. Setup names the discovered skill's frontmatter. Inline and hookless examples get no warning. <!-- test_claude_skill_hooks.py::test_forked_user_and_project_skills_with_hooks_get_guard_advice -->
- When stay-safe cannot read or interpret a project skill's frontmatter, I see a gap naming the skill. <!-- test_claude_skill_hooks.py::test_unsupported_and_unreadable_frontmatter_get_scoped_gaps -->
- When the skill directory has a private name, my report withholds it. <!-- test_claude_skill_hooks.py::test_a_private_skill_name_and_frontmatter_stay_out_of_shared_reports -->
- When the project has a forked skill with hooks and no settings file, I see the warning in default discovery. <!-- test_claude_skill_hooks.py::test_default_discovery_finds_a_project_with_just_a_skill -->
- I see that stay-safe skipped a linked skills root and a linked skill directory. <!-- test_claude_skill_hooks.py::test_linked_skill_folders_give_gaps_without_opening_a_skill_file -->
- I see an inspection gap naming a project skill whose directory cannot be opened. <!-- test_claude_skill_hooks.py::test_a_skill_directory_denied_access_leaves_its_sibling_inspected -->
- When stay-safe cannot list the project's skills folder, I see an inspection gap for it. <!-- test_claude_skill_hooks.py::test_an_unlistable_skills_root_gives_a_gap -->
- When I scan from a checkout subdirectory, I see a warning for the configured skill at the checkout root. <!-- test_claude_skill_hooks.py::test_discovery_from_a_subdirectory_includes_checkout_root_skills -->

### Claude Code pre-tool hooks whose `Edit` rule may miss `Write`
Tests: [test_edit_if_rule_may_skip_write.py](../tests/see_what_my_hooks_can_do/test_edit_if_rule_may_skip_write.py)

- With an `Edit` `if` rule, a command hook whose matcher is like `*`, `Edit|Write` or `Wr.*` gets the note in Markdown, JSON and SARIF. <!-- test_edit_if_rule_may_skip_write.py::test_a_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report -->
- With a command hook using an `Edit` `if` rule, I see the Write note in Markdown, JSON and SARIF for `Edit, Write`. <!-- test_edit_if_rule_may_skip_write.py::test_file_hook_and_mcp_checks_read_the_same_matcher -->
- A hook matching only `Edit`, or without an `Edit` `if` rule, gets no note. <!-- test_edit_if_rule_may_skip_write.py::test_a_hook_that_cannot_see_write_or_has_no_edit_if_rule_gets_no_write_note -->
- An HTTP hook's note tells me to check the path in the service it calls. <!-- test_edit_if_rule_may_skip_write.py::test_an_http_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report -->
- An HTTP hook matching only `Edit`, or without an `Edit` `if` rule, gets no note. <!-- test_edit_if_rule_may_skip_write.py::test_an_http_hook_that_cannot_see_write_or_has_no_edit_if_rule_gets_no_write_note -->
- A pre-tool HTTP hook with an `if` rule says it runs only for matching calls. <!-- test_edit_if_rule_may_skip_write.py::test_an_http_pre_tool_hook_with_an_if_rule_says_in_its_entry_that_it_runs_only_for_matching_calls -->

### Claude Code pre-tool hooks that cannot rewrite Monitor commands
Tests: [test_monitor_hook_coverage.py](../tests/see_what_my_hooks_can_do/test_monitor_hook_coverage.py)

- My hook's finding names the Monitor rewrite limit and configured allowance in Markdown, JSON and SARIF. <!-- test_monitor_hook_coverage.py::test_matcher_limit_and_permission_appear_on_the_hook_in_every_report -->
- The suggested change addresses the matcher or `if` rule that limits the hook. <!-- test_monitor_hook_coverage.py::test_bash_matchers_and_bash_if_rules_limit_rewriting_in_different_ways -->
- Hooks outside the documented rewrite cases and settings without an allowance get no note. <!-- test_monitor_hook_coverage.py::test_other_matchers_hooks_and_permissions_keep_their_original_findings -->
- The note names the allow rule or permission mode that can let Monitor commands run without asking. <!-- test_monitor_hook_coverage.py::test_an_allow_rule_or_mode_can_trigger_the_note_in_its_own_snapshot -->
- The note clears when a deciding handler in the same file can rewrite Monitor commands. <!-- test_monitor_hook_coverage.py::test_the_note_clears_when_another_handler_in_the_file_can_rewrite_monitor_calls -->
- In auto mode, a working `Bash` hook keeps the Monitor note until I restore the missing `Bash|Monitor` script. A `Bash` hook with a missing script has no note in its configured evidence. <!-- test_monitor_hook_coverage.py::test_monitor_notes_only_describe_working_hooks_in_auto_mode -->
- A handler in another file can clear the note in discovery. Selected files keep their own hook coverage. <!-- test_monitor_hook_coverage.py::test_monitor_coverage_combines_discovered_settings_and_keeps_selected_files_separate -->
- In discovery, the note uses permissions from the settings scanned together for settings and plugin hooks. Selected files keep separate permission snapshots. <!-- test_monitor_hook_coverage.py::test_selected_files_do_not_share_permissions_but_discovered_hooks_do -->

### Claude Code pre-tool hooks that miss Bash writes
Tests: [test_file_hook_coverage.py](../tests/see_what_my_hooks_can_do/test_file_hook_coverage.py)

- My file hook's finding names the Bash write limit in Markdown, JSON and SARIF, and Markdown tells me how to set up a sandbox write block. <!-- test_file_hook_coverage.py::test_hook_279b84_warning_and_sandbox_advice_appear_on_the_hook_in_every_report -->
- When my pre-tool hook's matcher or `if` rule reaches only file tools, I see the Bash write note; when it reaches `Bash` or every tool, I don't. <!-- test_file_hook_coverage.py::test_warning_tracks_which_calls_reach_each_deciding_pre_tool_hook -->
- Adding a second hook that sees Bash leaves the file hook's warning in place. <!-- test_file_hook_coverage.py::test_another_bash_hook_does_not_clear_the_file_hooks_warning -->
- The note clears when the sandbox and its file limits are on, `sandbox.allowUnsandboxedCommands` is `false`, and `denyWrite` has an entry. stay-safe does not need a guarded folder from the hook to compare with the entry. <!-- test_file_hook_coverage.py::test_only_a_configured_deny_write_with_the_sandbox_enforced_clears_the_warning -->
- In discovery, a `denyWrite` path in my project settings can clear the note on a user hook when the scanned settings together configure a sandbox write block. With both files selected using `--config`, I still see the note. <!-- test_file_hook_coverage.py::test_discovery_combines_sandbox_settings_while_selected_files_keep_separate_snapshots -->

### Invalid `timeout`, `async`, `asyncRewake` or `onFailure` on a Claude Code hook
Tests: [test_claude_hook_fields.py](../tests/see_what_my_hooks_can_do/test_claude_hook_fields.py)

- Each invalid field on a `PreToolUse` command hook gives one gap naming that hook. <!-- test_claude_hook_fields.py::test_each_malformed_field_gives_one_gap_naming_the_field_event_group_and_hook -->
- An invalid `onFailure` on a command, HTTP or MCP tool hook gives one gap. <!-- test_claude_hook_fields.py::test_each_documented_hook_type_gives_a_gap_for_a_malformed_failure_setting -->
- An invalid `onFailure` on a `PostToolUse` MCP tool hook gives a gap naming that hook. <!-- test_claude_hook_fields.py::test_a_malformed_failure_setting_on_an_mcp_tool_hook_is_named -->
- With an invalid `async` on two hooks, the Markdown report names hooks 1 and 2. <!-- test_claude_hook_fields.py::test_markdown_tells_the_reader_which_hooks_to_repair -->
- A `timeout` of 0 or less gets advice to set it above 0. <!-- test_claude_hook_fields.py::test_a_timeout_of_zero_or_less_says_to_set_a_number_above_zero -->
- `onFailure` set to `null`, `"Block"` or `"CONTINUE"` gives one gap. <!-- test_claude_hook_fields.py::test_a_failure_setting_of_null_or_in_another_case_is_invalid -->
- When I set `onFailure` to `"ignore"`, I see a gap naming the accepted choices and the scan exits 2. <!-- test_claude_hook_fields.py::test_ignore_is_not_a_failure_policy -->
- An invalid value's gap and the hook's entry both say how to repair that field. <!-- test_claude_hook_fields.py::test_each_field_gap_and_hook_entry_give_the_repair_for_that_field -->
- Two invalid fields on one hook give a gap for each. <!-- test_claude_hook_fields.py::test_one_hook_with_two_invalid_fields_gets_a_gap_for_each -->
- Each of two hooks, one invalid, gets its own entry saying where to edit. <!-- test_claude_hook_fields.py::test_the_two_hook_sample_gives_each_hook_its_own_entry -->
- Two hooks with an invalid `async` share one gap. <!-- test_claude_hook_fields.py::test_two_malformed_hooks_share_one_gap_and_the_valid_sibling_keeps_its_claim -->
- Any invalid field on a `PreToolUse` command or HTTP hook drops the approval claim. <!-- test_claude_hook_fields.py::test_every_malformed_field_drops_the_approval_claim_on_command_and_http_hooks -->
- An invalid `async` keeps the finding, noting Claude Code skipped one in our test. <!-- test_claude_hook_fields.py::test_a_malformed_async_hook_keeps_its_finding_and_drops_the_decision_claim -->
- `async` on an HTTP hook or `onFailure` on a prompt hook gives no gap. <!-- test_claude_hook_fields.py::test_fields_a_hook_type_does_not_document_are_not_checked_on_it -->
- Valid values on command, HTTP and MCP tool hooks give no gap. <!-- test_claude_hook_fields.py::test_valid_field_values_give_no_gap -->
- For an MCP tool or prompt hook, stay-safe says it can't tell if it runs. <!-- test_claude_hook_fields.py::test_an_untested_hook_type_gets_no_claim_about_the_live_run -->
- A turned-off hook with an invalid `async` keeps its gap. <!-- test_claude_hook_fields.py::test_a_disabled_hook_with_a_malformed_async_keeps_its_gap_and_drops_the_skip_note -->

### A Claude Code hook group's `matcher` that isn't text
Tests: [test_claude_hook_fields.py](../tests/see_what_my_hooks_can_do/test_claude_hook_fields.py)

- Each hook under a non-text `matcher` is marked invalid, without the approval claim. <!-- test_claude_hook_fields.py::test_a_malformed_matcher_marks_each_child_invalid_and_drops_its_approval_claim -->
- The repair names what the event matches, such as `"Bash"` for `PreToolUse`. <!-- test_claude_hook_fields.py::test_a_malformed_matcher_repair_fits_the_event -->
- Each of the 34 events gets the repair the pinned table gives it. <!-- test_claude_hook_fields.py::test_every_event_gets_the_matcher_advice_the_pinned_table_gives_it -->
- On `Stop`, `UserPromptSubmit` or `CwdChanged`, the advice is to remove `matcher`. <!-- test_claude_hook_fields.py::test_an_event_without_matcher_support_says_claude_code_documents_none -->

### Invalid optional fields on a Claude Code hook
Tests: [test_claude_hook_fields.py](../tests/see_what_my_hooks_can_do/test_claude_hook_fields.py), [test_skipped_hook_fields.py](../tests/see_what_my_hooks_can_do/test_skipped_hook_fields.py)

- An invalid `once` or `shell` gets a Not checked item naming the value to use. <!-- test_claude_hook_fields.py::test_each_optional_field_gap_says_what_to_use_and_that_our_run_skipped_such_a_hook -->
- The skip note appears only for the field and hook type pairs our test covered. <!-- test_skipped_hook_fields.py::test_each_invalid_field_names_its_hook_and_limits_skip_evidence_to_observed_types -->
- Two invalid fields on one hook say which one had a recorded skip. <!-- test_skipped_hook_fields.py::test_one_hook_keeps_observed_and_unobserved_field_outcomes_separate -->
- Repairing the field gives the same findings and gaps as leaving it out. <!-- test_skipped_hook_fields.py::test_repair_clears_only_the_field_gap_and_other_hook_types_ignore_the_field -->
- A header value or variable name of the wrong type gives a gap. <!-- test_skipped_hook_fields.py::test_container_fields_check_members_and_allow_empty_containers -->
- An invalid hook beside a valid one is named, with the field to repair. <!-- test_skipped_hook_fields.py::test_invalid_hook_is_configured_only_and_valid_sibling_keeps_its_effect_and_edit -->
- Removing the hook that can approve calls leaves only the invalid hook to repair. <!-- test_skipped_hook_fields.py::test_removing_only_the_decision_hook_leaves_the_invalid_shell_to_fix -->
- The Markdown report doesn't say an HTTP hook with invalid `headers` sends event details. <!-- test_skipped_hook_fields.py::test_http_finding_and_mcp_gap_do_not_say_the_invalid_hook_sends_or_calls -->
- A turned-off hook with an invalid field keeps its repair, with no claim about running. <!-- test_skipped_hook_fields.py::test_disabled_hook_keeps_its_repair_without_a_runtime_note -->
- With hooks turned on, a SARIF field warning says whether Claude Code skipped that hook in our test. <!-- test_skipped_hook_fields.py::test_sarif_gap_distinguishes_a_recorded_prompt_skip_from_an_unverified_agent -->
- A string in my prompt hook's `continueOnBlock` gives a repair at that hook and leaves its runtime behavior unknown. <!-- test_claude_hook_fields.py::test_prompt_continue_on_block_requires_a_boolean_and_leaves_runtime_unknown -->

### Claude Code fields needed to interpret a handler
Tests: [test_claude_hook_fields.py](../tests/see_what_my_hooks_can_do/test_claude_hook_fields.py), [test_claude_hook_field_table.py](../tests/see_what_my_hooks_can_do/test_claude_hook_field_table.py)

- When I omit a required handler field or give it the wrong type, I see an invalid handler gap and the scan exits 2. <!-- test_claude_hook_field_table.py::test_required_handler_fields_reject_missing_or_wrong_typed_values -->
- A command hook with malformed `if` or `args` gives an invalid handler gap in place of the program finding. <!-- test_claude_hook_field_table.py::test_command_if_and_args_accept_their_documented_shapes -->
- When I add `args: []` to a valid HTTP hook, an invalid handler gap replaces its network finding and the scan exits 2. <!-- test_claude_hook_fields.py::test_args_on_an_http_hook_replace_the_network_finding_with_a_gap -->

### Claude Code hook fields stay-safe ignores
Tests: [test_claude_hook_field_table.py](../tests/see_what_my_hooks_can_do/test_claude_hook_field_table.py)

- The fields stay-safe knows for each hook type match the pinned reference tables. <!-- test_claude_hook_field_table.py::test_each_hook_type_has_the_fields_the_pinned_tables_document_and_no_others -->
- A field documented only for other hook types, except `args`, leaves the report unchanged. <!-- test_claude_hook_field_table.py::test_a_field_documented_only_for_other_hook_types_leaves_the_report_unchanged -->
- A field name the reference doesn't list leaves the report unchanged. <!-- test_claude_hook_field_table.py::test_a_field_name_the_reference_does_not_list_leaves_the_report_unchanged -->

## [see_what_plugins_and_mcp_servers_add] I see what my plugins and MCP servers add.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_what_plugins_and_mcp_servers_add/](../tests/see_what_plugins_and_mcp_servers_add/)

### Finding published tests for listed MCP servers
Tests: [test_mcp_published_tests.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_published_tests.py)

- When my Codex or Claude Code setup lists MCP servers, I see one notice after the list in Markdown and JSON pointing to Chalkbadger's tool list and explaining the scope of a published result. <!-- test_mcp_published_tests.py::test_both_report_formats_show_one_notice_after_the_server_list -->
- When my Codex or Claude Code setup lists no MCP server, I see no notice in Markdown or JSON. <!-- test_mcp_published_tests.py::test_a_report_with_no_listed_server_omits_the_notice -->
- When I change the server name and package in my Codex or Claude Code setup, I see the same link in Markdown and JSON. <!-- test_mcp_published_tests.py::test_different_server_names_and_packages_have_the_same_link -->
- With project declarations I see the full published-test notice once in standalone and combined Markdown and in each applicable JSON report. <!-- test_mcp_published_tests.py::test_project_servers_keep_the_full_notice_once_in_standalone_and_combined_text -->

### Finding the known-server list when an image or host is withheld
Tests: [test_known_server_notice.py](../tests/see_what_plugins_and_mcp_servers_add/test_known_server_notice.py)

- When my Claude Code or Codex report withholds an unlisted MCP image or host, I see one explanation with links to the revision's list and the public request form in Markdown and JSON. <!-- test_known_server_notice.py::test_withheld_images_and_hosts_link_the_list_and_form_once_in_markdown_and_json -->
- When I configure a catalog image and catalog host in Claude Code or Codex, Markdown and JSON omit the withholding notice. <!-- test_known_server_notice.py::test_catalog_images_and_hosts_alone_do_not_get_the_notice -->
- When I configure Claude Code WebSocket servers, Markdown and JSON withhold the addresses without offering a catalog request. <!-- test_known_server_notice.py::test_websocket_hosts_stay_withheld_without_a_catalog_request -->
- When Claude Code withholds my plugin ID and its images, Markdown and JSON withhold those images without offering a catalog request. <!-- test_known_server_notice.py::test_images_withheld_with_the_plugin_id_do_not_get_a_catalog_request -->
- When my image is listed but its tag looks private, Markdown and JSON withhold the image without offering a catalog request. <!-- test_known_server_notice.py::test_a_catalog_image_with_a_private_tag_does_not_get_the_notice -->

### Workspace trust for Claude Code project MCP servers
Tests: [test_workspace_trust.py](../tests/see_what_plugins_and_mcp_servers_add/test_workspace_trust.py)

- In Markdown and JSON the finding explains when repository approval counts or headless sessions can skip it, and the gap explains when trust permits the header helper or the server uses static headers alone. <!-- test_workspace_trust.py::test_project_server_approval_and_header_helper_have_different_trust_conditions -->
- With user approval and project `false`, the finding explains in Markdown and JSON that the override depends on trust. <!-- test_workspace_trust.py::test_project_false_only_overrides_user_server_approval_when_the_workspace_is_trusted -->

### Claude Code plugins my settings turn on
Tests: [test_enabled_plugins.py](../tests/see_what_plugins_and_mcp_servers_add/test_enabled_plugins.py), [test_plugin_text.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_text.py)

- I see project settings override user settings whether they turn a plugin on or off. <!-- test_enabled_plugins.py::test_the_project_file_decides_whichever_way_it_points -->
- A plugin set in one file keeps its value when the other omits it. <!-- test_enabled_plugins.py::test_a_file_that_does_not_mention_a_plugin_leaves_the_other_files_value -->
- Two `--config` snapshots show independent plugin values. <!-- test_enabled_plugins.py::test_explicit_files_are_independent_snapshots -->
- A plugin enabled in user settings has one `on` entry. <!-- test_enabled_plugins.py::test_a_turned_on_plugin_is_an_entry_with_one_gap_and_its_id_stays_out_of_every_format -->
- A disabled plugin has an `off` entry and no gap. <!-- test_enabled_plugins.py::test_a_turned_off_plugin_is_an_entry_with_no_gap -->
- Plugins enabled in one file share a gap on where to check overrides. <!-- test_plugin_text.py::test_enabled_plugins_share_one_scope_gap_for_the_settings_file -->
- Without `enabledPlugins` I see no plugin entry or gap. <!-- test_enabled_plugins.py::test_no_enabled_plugins_setting_adds_no_entry_and_no_gap -->
- A gap names the position of a switch other than `true` or `false`. <!-- test_enabled_plugins.py::test_a_value_that_is_not_true_or_false_names_the_entry_and_is_never_the_default -->
- When `enabledPlugins` isn't an object, one gap names the field. <!-- test_enabled_plugins.py::test_enabled_plugins_that_is_not_an_object_is_one_gap -->
- The list of unevaluated settings excludes `enabledPlugins`. <!-- test_enabled_plugins.py::test_enabled_plugins_is_no_longer_listed_as_outside_reader_coverage -->

### Which Claude Code plugin names the report shows
Tests: [test_plugin_names.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_names.py)

- A plugin ID of up to 100 letters, digits, `.`, `_` and `-`, with a name on each side of one `@`, shows in Markdown and JSON. <!-- test_plugin_names.py::test_a_safe_plugin_id_is_shown_in_the_terminal_and_json -->
- Plugin IDs with two `@`, no `@`, a space or a slash are withheld. <!-- test_plugin_names.py::test_each_unsafe_plugin_id_is_withheld_in_every_format -->
- An ID with two `@` stays out of Markdown, JSON and SARIF, even beside a safe one. <!-- test_plugin_names.py::test_the_marker_in_a_plugin_id_stays_out_even_beside_a_valid_one -->
- My saved page shows a safe plugin ID and withholds an unsafe one. <!-- test_plugin_names.py::test_the_saved_page_shows_a_safe_id_and_withholds_an_unsafe_one -->
- A plugin value other than `true` or `false` is named by position, not ID. <!-- test_plugin_names.py::test_an_invalid_value_still_names_only_the_position -->
- My Claude Code report reminds me to review plugin and marketplace names before sharing in Markdown, in the JSON scope and in the full scope guide. <!-- test_plugin_names.py::test_the_sharing_reminder_covers_plugin_and_marketplace_names_in_markdown_and_json -->

### Hooks in a Claude Code plugin
Tests: [test_plugin_hooks.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_hooks.py), [test_plugin_folders.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_folders.py)

- Hooks in a plugin give the same entries and findings as in my user settings. <!-- test_plugin_hooks.py::test_each_hook_kind_gives_the_same_entries_and_findings_as_in_user_settings -->
- A command hook's finding names the cached hooks file, not the command. <!-- test_plugin_hooks.py::test_a_plugin_command_hook_is_a_finding_that_names_the_cached_file_and_withholds_the_command -->
- No hook value, install folder or home folder appears in any format or saved page. <!-- test_plugin_hooks.py::test_no_hook_value_install_folder_or_home_folder_reaches_any_format_or_the_saved_page -->
- A plugin without a hooks file gives no finding and no gap. <!-- test_plugin_hooks.py::test_a_missing_hooks_file_gives_no_finding_and_no_gap -->
- An invalid or too large hooks file, or one without `hooks`, gives one gap. <!-- test_plugin_hooks.py::test_each_unusable_hooks_file_gives_one_gap -->
- An invalid hook event gives the same gap as in my settings. <!-- test_plugin_hooks.py::test_an_invalid_event_gives_the_same_gap_as_in_settings -->
- The Markdown gap for an invalid hook event names the plugin's hooks file. <!-- test_plugin_hooks.py::test_a_plugin_hooks_gap_names_the_plugin_in_markdown -->
- My plugin's HTTP hook finding handles a matching or untested `allowedHttpHookUrls` pattern like a hook in my user settings. <!-- test_plugin_hooks.py::test_the_http_address_limit_applies_to_plugin_hooks -->
- When my user file sets an empty `allowedHttpHookUrls`, I see the plugin's HTTP hook listed as blocked with a gap naming settings that could add patterns. <!-- test_plugin_hooks.py::test_an_empty_http_allowlist_blocks_a_plugin_hook_with_an_unread_settings_gap -->
- When my allowlist blocks a settings hook and a plugin hook still sends, Not checked says the allowlist blocks some HTTP hooks and points to Setup. <!-- test_plugin_hooks.py::test_a_sending_plugin_hook_keeps_a_settings_block_partial -->
- A manifest declaring extra hooks, or a hooks file with `modules`, gives one gap. <!-- test_plugin_hooks.py::test_manifest_hooks_and_modules_each_give_one_gap -->
- A symlinked hooks file or folder gives one gap, and its target's hooks give no findings. <!-- test_plugin_hooks.py::test_a_symlinked_hooks_file_or_folder_is_not_read -->
- A symlinked manifest file or folder gives one gap, and the hooks its target declares aren't reported. <!-- test_plugin_hooks.py::test_a_symlinked_manifest_file_or_folder_is_not_read -->
- A regular file or named pipe in place of `hooks` or `.claude-plugin` gives one gap. <!-- test_plugin_folders.py::test_a_regular_file_or_named_pipe_in_place_of_the_hooks_or_manifest_folder_gives_one_gap -->
- With a withheld plugin ID, hook findings and gaps don't show the ID in Markdown, JSON or SARIF. <!-- test_plugin_hooks.py::test_a_withheld_plugin_id_stays_out_of_hook_text -->

### Turning Claude Code plugin hooks on and off
Tests: [test_plugin_switch.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_switch.py), [test_plugin_trust.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_trust.py)

- My project's `disableAllHooks` `false` beats my user file's `true`, so the hook finding returns. <!-- test_plugin_switch.py::test_disable_all_hooks_decides_whether_plugin_hooks_are_active -->
- `false` in my project file hides hooks of a plugin my user file turns on. <!-- test_plugin_switch.py::test_the_plugin_switch_in_the_project_file_decides_whether_hooks_are_read -->
- A `disableAllHooks` that isn't `true` or `false` leaves the plugin's hook finding in place. <!-- test_plugin_switch.py::test_an_invalid_disable_all_hooks_is_named_and_leaves_plugin_hooks_active -->
- `disableAllHooks` `true` gives a gap saying it turns off the plugin's JavaScript modules. <!-- test_plugin_switch.py::test_disable_all_hooks_turns_off_a_hooks_module -->
- A plugin my project file turns on gets the `claude -p` trust warning. <!-- test_plugin_trust.py::test_only_a_plugin_the_project_file_turns_on_gets_the_trust_sentence -->

### MCP servers in a Claude Code plugin
Tests: [test_plugin_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_mcp_servers.py)

- A server that starts a program gives a finding naming the plugin and the server. <!-- test_plugin_mcp_servers.py::test_a_server_that_starts_a_program_is_a_finding_that_names_the_plugin_and_withholds_the_command -->
- A server whose command is a program-list word such as `node` names that program. <!-- test_plugin_mcp_servers.py::test_a_program_list_word_is_named -->
- A server that connects to an address is listed with no finding. <!-- test_plugin_mcp_servers.py::test_a_server_that_connects_to_an_address_is_listed_with_no_finding -->
- Project and plugin servers show "loopback or private address" for `127.0.0.1`, `192.168.1.7` or `0x` but leave `8.8.8.8` unmarked. <!-- test_plugin_mcp_servers.py::test_project_and_plugin_servers_mark_loopback_and_private_hosts_and_withhold_addresses -->
- Markdown, JSON and SARIF hide those project and plugin addresses. <!-- test_plugin_mcp_servers.py::test_project_and_plugin_servers_mark_loopback_and_private_hosts_and_withhold_addresses -->
- A `.mcp.json` without the `mcpServers` wrapper gives the same result. <!-- test_plugin_mcp_servers.py::test_a_file_without_the_mcp_servers_wrapper_gives_the_same_result -->
- With `disableAllHooks` `true`, the server's finding still shows. <!-- test_plugin_mcp_servers.py::test_disable_all_hooks_leaves_the_finding -->
- An installed plugin that is turned off shows none of its servers. <!-- test_plugin_mcp_servers.py::test_a_plugin_that_is_installed_but_turned_off_shows_no_servers -->
- A symlinked `.mcp.json` gives one gap, and its target's servers aren't listed. <!-- test_plugin_mcp_servers.py::test_a_symlinked_mcp_json_is_not_read -->
- A `.mcp.json` that is too large, invalid or has no server object gives one gap. <!-- test_plugin_mcp_servers.py::test_an_unusable_mcp_json_gives_one_gap -->
- A malformed server, or one that sets `headersHelper`, gets a gap naming that server. <!-- test_plugin_mcp_servers.py::test_a_malformed_server_or_a_headers_helper_gives_one_gap_naming_the_server -->
- With a withheld plugin ID, the ID and server names stay hidden for root, inline and referenced servers. <!-- test_plugin_mcp_servers.py::test_a_withheld_plugin_id_hides_the_id_and_the_server_names -->

### MCP servers declared in a Claude Code plugin manifest
Tests: [test_plugin_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_mcp_servers.py)

- The cached manifest finding names the plugin and inline program server, hides the command and clears when I follow its `enabledPlugins` advice in the file that enabled the plugin. <!-- test_plugin_mcp_servers.py::test_inline_servers_use_the_manifest_location_and_the_existing_disable_advice -->
- An inline HTTP server is listed with its address withheld. <!-- test_plugin_mcp_servers.py::test_inline_servers_use_the_manifest_location_and_the_existing_disable_advice -->
- I see each server's source (root file, inline map or numbered manifest entry for nested JSON) with the referenced path withheld, and the last readable declaration for repeated names, including names also in the root file. <!-- test_plugin_mcp_servers.py::test_mixed_declarations_keep_the_last_readable_entry_with_its_source -->
- I reference a local JSON file with a bare server map and see its remote server. <!-- test_plugin_mcp_servers.py::test_a_local_json_reference_accepts_a_bare_server_map -->
- I declare bundles, channels, a missing file or unsupported values and see one manifest MCP gap with the readable servers still listed. <!-- test_plugin_mcp_servers.py::test_unchecked_manifest_declarations_give_one_gap_and_keep_the_readable_servers -->
- With an invalid manifest, I see the root file's server and a gap about unchecked MCP declarations. <!-- test_plugin_mcp_servers.py::test_an_unread_manifest_keeps_the_root_server_and_reports_mcp_uncertainty -->
- With no root file and an oversized or symlinked manifest, I see one gap covering extra hooks and MCP declarations. <!-- test_plugin_mcp_servers.py::test_an_unread_manifest_without_root_servers_still_names_unchecked_hooks_and_mcp -->
- With an unread root file, I see the manifest servers and a gap limited to the root-file declarations. <!-- test_plugin_mcp_servers.py::test_an_unread_root_file_does_not_mark_readable_manifest_servers_unchecked -->
- With an unread manifest reference, a matching MCP allow rule says the server state is unknown. <!-- test_plugin_mcp_servers.py::test_an_unread_manifest_reference_keeps_a_matching_allow_rules_server_state_unknown -->

### Managed policy for Claude Code plugin hooks and monitors
Tests: [test_managed_plugin_hooks.py](../tests/see_what_plugins_and_mcp_servers_add/test_managed_plugin_hooks.py)

- Under `allowManagedHooksOnly`, I see the block and its managed source in Markdown and JSON for plugin hook and monitor findings, with monitors qualified by Claude Code v2.1.310 or later and exemptions for plugins the chosen policy force-enables by their full IDs. <!-- test_managed_plugin_hooks.py::test_managed_hook_lock_marks_both_plugin_findings_except_for_the_exact_force_enabled_id -->
- When the managed lock is off or absent, my plugin hook and monitor findings have no managed block mark in either report. <!-- test_managed_plugin_hooks.py::test_plugin_findings_have_no_managed_block_when_the_lock_is_off_or_absent -->
- When only a skipped source force-enables a plugin, both of its findings still show the lock and its source in both reports. <!-- test_managed_plugin_hooks.py::test_force_enablement_in_a_skipped_managed_source_does_not_exempt_plugins -->
- A managed drop-in leaves force-enable entries for other plugin IDs in effect, as shown by the block marks in both reports. <!-- test_managed_plugin_hooks.py::test_managed_drop_ins_override_the_plugin_ids_they_set -->
- Under merge mode, both reports reflect the force-enable map from the highest-ranked source that sets it. <!-- test_managed_plugin_hooks.py::test_merged_policy_uses_the_highest_ranked_source_that_sets_enabled_plugins -->

### Monitors a Claude Code plugin starts
Tests: [test_plugin_monitors.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_monitors.py)

- A monitor gives a finding that names the plugin and withholds its command. <!-- test_plugin_monitors.py::test_a_monitor_is_a_finding_that_names_the_plugin_and_file_and_withholds_the_command -->
- For a monitor whose `when` names a skill, the finding says that skill starts it. <!-- test_plugin_monitors.py::test_a_monitor_that_waits_for_a_skill_says_which_skill_starts_it -->
- An installed plugin that is turned off shows none of its monitors. <!-- test_plugin_monitors.py::test_a_plugin_that_is_installed_but_turned_off_shows_no_monitors -->
- A manifest with `experimental.monitors` gives one gap and no `monitors.json` entries. <!-- test_plugin_monitors.py::test_a_manifest_monitors_key_gives_one_gap_and_no_monitors_json_entries -->
- A manifest stay-safe can't read gives a gap and no `monitors.json` entries. <!-- test_plugin_monitors.py::test_an_unreadable_manifest_gives_one_gap_and_no_monitors_json_entries -->
- A symlinked `monitors.json` or folder gives one gap, and its target's monitors aren't listed. <!-- test_plugin_monitors.py::test_a_symlinked_monitors_file_or_folder_is_not_read -->
- A `monitors.json` that is too large, invalid or not a list gives one gap. <!-- test_plugin_monitors.py::test_an_unusable_monitors_file_gives_one_gap -->
- An entry missing `name` or `command`, or with a bad `when`, gives one gap. <!-- test_plugin_monitors.py::test_an_entry_without_a_name_or_command_gives_one_gap_and_the_others_stay -->
- With a withheld plugin ID, the monitor and skill names stay out of Markdown, JSON and SARIF. <!-- test_plugin_monitors.py::test_a_withheld_plugin_id_hides_the_monitor_and_skill_names -->
- A monitor name like `seed private/name` or a skill name like `seed private` fails the server-name rule and stays out of Markdown, JSON and SARIF. <!-- test_plugin_monitors.py::test_a_name_outside_the_shareable_rule_is_withheld -->

### Claude Code MCP servers at user scope in `~/.claude.json`
Tests: [test_user_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_user_mcp_servers.py)

- I add a stdio and an HTTP server at user scope, and both are listed as user scope with arguments and addresses withheld. <!-- test_user_mcp_servers.py::test_a_stdio_and_an_http_server_are_listed_as_user_scope_with_arguments_and_addresses_withheld -->
- I add a stdio server at user scope, and I get a finding that it starts a program in every project. <!-- test_user_mcp_servers.py::test_a_stdio_user_scope_server_is_a_finding_that_it_starts_a_program_in_every_project -->
- I set a server's type to `streamable-http` in `~/.claude.json` or `.mcp.json`, and it is listed the same as `http`. <!-- test_user_mcp_servers.py::test_a_streamable_http_server_is_listed_the_same_as_an_http_server -->
- I see "loopback or private address" for user servers at `localhost`, `localhost.`, `127.0.0.1`, `127.1`, `0x7f000001`, `0x` or a private IP, but no such label on a public host. <!-- test_user_mcp_servers.py::test_a_loopback_or_private_host_is_marked_and_a_public_host_is_not -->
- I set `CLAUDE_CONFIG_DIR`, and the report reads `.claude.json` there and names it `$CLAUDE_CONFIG_DIR/.claude.json`. <!-- test_user_mcp_servers.py::test_claude_config_dir_reads_the_file_there_and_names_it -->
- I add a server to `~/.claude.json` or `$CLAUDE_CONFIG_DIR/.claude.json`, and the read summary names that file once. <!-- test_user_mcp_servers.py::test_the_read_summary_names_the_claude_json_file_once -->
- I break `~/.claude.json`, make it larger than 16 MiB or make it something other than an object, and I get one gap and no servers. <!-- test_user_mcp_servers.py::test_an_unusable_file_gives_one_gap_and_no_servers -->
- I make `~/.claude.json` a symbolic link, and I get one gap and no servers. <!-- test_user_mcp_servers.py::test_a_symlinked_file_is_not_followed -->
- I grow `~/.claude.json` past 1 MiB but under 16 MiB, and its servers are still listed. <!-- test_user_mcp_servers.py::test_a_file_over_1_mib_and_under_16_mib_is_read -->
- I have no `~/.claude.json`, and I get no gap about it. <!-- test_user_mcp_servers.py::test_a_missing_file_gives_no_gap -->
- I add a malformed user-scope server or one with `headersHelper`, and I get a gap naming the server and `~/.claude.json`. <!-- test_user_mcp_servers.py::test_a_malformed_server_or_a_headers_helper_gives_a_gap_naming_the_server_and_the_file -->
- I scan with user-scope servers, and stay-safe starts no process and opens no connection. <!-- test_user_mcp_servers.py::test_the_scan_starts_no_process_and_opens_no_connection -->

### Claude Code MCP servers at local scope in `~/.claude.json`
Tests: [test_local_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_local_mcp_servers.py)

- I scan a repository root, its subfolder, a linked worktree or a folder outside a repository, and its local servers are listed as local scope for this project. <!-- test_local_mcp_servers.py::test_a_root_subfolder_linked_worktree_or_outside_folder_lists_local_servers_for_this_project -->
- I scan a project with no entry in `~/.claude.json`, and I get no local servers and no gap. <!-- test_local_mcp_servers.py::test_a_project_with_no_entry_lists_no_local_servers_and_gives_no_gap -->
- I add a stdio server at local scope, and I get a finding that it starts a program in this project. <!-- test_local_mcp_servers.py::test_a_stdio_local_server_is_a_finding_that_it_starts_a_program_in_this_project -->
- I set `headersHelper` on a local server, and I get a finding naming the server, with the same text trusted or not. <!-- test_local_mcp_servers.py::test_a_headers_helper_on_a_local_server_is_a_finding_naming_the_server_with_the_same_text_trusted_or_not -->
- I add local servers in other projects, and Markdown and JSON show only their count, with no path or server name in Markdown, JSON or SARIF. <!-- test_local_mcp_servers.py::test_other_projects_servers_appear_only_as_a_count -->
- I make `projects`, this project's entry or its `mcpServers` something other than an object, and I get one gap and no local servers. <!-- test_local_mcp_servers.py::test_an_unusable_projects_value_or_project_entry_gives_one_gap_and_no_local_servers -->
- Even when this project's entry is `false`, I see the other projects' server count, which JSON scope and the full scope guide explain counts `mcpServers` entries. <!-- test_local_mcp_servers.py::test_a_malformed_current_entry_keeps_the_count_from_other_projects -->
- I remove `.git/HEAD` from a repository, and I get one `local-mcp` gap naming its git metadata and no local servers. <!-- test_local_mcp_servers.py::test_unreadable_git_metadata_gives_one_gap_naming_it_and_no_local_servers -->

### Claude Code MCP servers `~/.claude.json` turns on or off for this project
Tests: [test_mcp_toggles.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_toggles.py)

- I turn on `computer-use` for this project, and I get a finding in Markdown and JSON. <!-- test_mcp_toggles.py::test_computer_use_in_enabled_mcp_servers_is_a_finding_in_markdown_and_json -->
- When I turn off a server, its header command gap tells me it is off. <!-- test_mcp_toggles.py::test_user_and_plugin_header_gaps_keep_their_servers_switch_state -->
- My program warning explains why Claude Code skips a configured `computer-use` server even when the enabled built-in gets its own warning. <!-- test_mcp_toggles.py::test_claude_skips_configured_computer_use_even_when_the_builtin_is_on -->
- The program warning or header command gap tells me why Claude Code skips a reserved name and how to rename it, then drops the skip note for an ordinary name. <!-- test_mcp_toggles.py::test_reserved_names_explain_how_to_rename_beside_existing_program_warnings_and_header_gaps -->
- Beside a skipped reserved name I still see the other program and enabled built-in `computer-use` warnings, with private names and values withheld. <!-- test_mcp_toggles.py::test_reserved_names_explain_how_to_rename_beside_existing_program_warnings_and_header_gaps -->
- When the only server definition matching my allow rule has a reserved name, its tool warning says the server state is unknown. <!-- test_mcp_toggles.py::test_an_allowance_keeps_its_warning_without_inheriting_a_reserved_definition_skip -->
- I turn off a user-scope, a local-scope and a plugin server for this project, and each is listed as disabled with no program finding. <!-- test_mcp_toggles.py::test_user_local_and_plugin_servers_in_disabled_mcp_servers_are_listed_as_disabled_with_no_program_finding -->
- I name a plugin server in `disabledMcpServers` without its `plugin:<plugin-name>:` scope, and it stays on. <!-- test_mcp_toggles.py::test_a_plugin_server_named_without_its_plugin_scope_stays_on -->
- I put a listed server in `enabledMcpServers` and `computer-use` in `disabledMcpServers`, and each gets the ignored note and keeps its state. <!-- test_mcp_toggles.py::test_a_listed_server_in_enabled_mcp_servers_and_computer_use_in_disabled_mcp_servers_get_the_ignored_note -->
- I put an unknown name in `enabledMcpServers`, and I get one gap, with an unshareable name withheld. <!-- test_mcp_toggles.py::test_an_unknown_name_in_enabled_mcp_servers_gives_one_gap_and_withholds_an_unshareable_name -->
- I scan a project with neither list, and each server is reported as on, even when other projects have lists. <!-- test_mcp_toggles.py::test_a_project_with_neither_list_reports_each_server_as_on_even_when_other_projects_have_lists -->
- I make either list something other than a list of strings, and I get one gap naming that key, and no server changes. <!-- test_mcp_toggles.py::test_a_list_of_the_wrong_type_gives_one_gap_naming_its_key_and_changes_no_server -->

### Names a Claude Code plugin's `bin/` adds to PATH
Tests: [test_plugin_programs.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_programs.py)

- Two files in `bin/` give one entry naming the plugin and both names. <!-- test_plugin_programs.py::test_two_programs_are_one_entry_naming_the_plugin_and_both_programs_with_no_finding -->
- A missing or empty `bin/` folder gives no entry and no gap. <!-- test_plugin_programs.py::test_a_missing_or_empty_bin_folder_lists_nothing_and_gives_no_gap -->
- An installed plugin that is turned off lists none of its names. <!-- test_plugin_programs.py::test_a_plugin_that_is_installed_but_turned_off_lists_no_programs -->
- A name unsafe to show or over 100 characters is counted as withheld. <!-- test_plugin_programs.py::test_a_name_that_is_not_safe_to_show_is_counted_as_withheld -->
- With a withheld plugin ID, I see how many names `bin/` holds, not the names. <!-- test_plugin_programs.py::test_a_withheld_plugin_id_hides_the_names_and_counts_them -->
- A `bin` that is a symbolic link or a regular file gives one gap. <!-- test_plugin_programs.py::test_a_symlinked_or_regular_file_bin_gives_one_gap_and_lists_nothing_through_it -->
- A `bin` folder stay-safe can't list gives one gap. <!-- test_plugin_programs.py::test_a_bin_folder_stay_safe_cannot_list_gives_one_gap -->

### Claude Code MCP servers in my project's `.mcp.json`
Tests: [test_project_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_project_mcp_servers.py)

- A stdio and an HTTP server are listed, with addresses, arguments and secrets withheld. <!-- test_project_mcp_servers.py::test_a_stdio_and_an_http_server_are_listed_and_their_values_stay_out_of_every_format -->
- I see the reason for rejection beside the project server's header command gap. <!-- test_project_mcp_servers.py::test_a_rejected_or_reserved_server_keeps_the_header_command_gap_with_its_reason -->
- `/usr/bin/npx`, `Npx`, `./run.sh` or `npx -y` shows as "command withheld". <!-- test_project_mcp_servers.py::test_only_an_exact_program_list_word_is_named -->
- A server name outside the shareable rule shows as "MCP server 1 (name withheld)". <!-- test_project_mcp_servers.py::test_a_server_name_outside_the_shareable_rule_is_withheld -->
- Scanning servers that are all approved starts no process and opens no connection. <!-- test_project_mcp_servers.py::test_the_scan_starts_no_process_and_opens_no_connection -->
- Without approval settings, the finding says an interactive session asks before starting each server. <!-- test_project_mcp_servers.py::test_without_approval_settings_an_interactive_session_asks_and_claude_p_does_not -->
- When my user file skips the bypass warning and the project sets `plan`, Markdown and JSON name flag-started bypass as a prompt exception in the finding, setup and configured evidence. <!-- test_project_mcp_servers.py::test_when_my_user_file_skips_the_warning_the_server_prompt_names_flag_bypass -->
- With that user setting, the flag exception also appears beside older project bypass or unread settings exceptions and qualifies the prompt after trust when user approval lasts until then. <!-- test_project_mcp_servers.py::test_when_my_user_file_skips_the_warning_the_server_prompt_names_flag_bypass -->
- With user bypass, the finding says an interactive session asks first except in bypass mode with `skipDangerousModePermissionPrompt` on, and drops that exception with it off. <!-- test_project_mcp_servers.py::test_user_bypass_with_the_skip_setting_qualifies_that_an_interactive_session_asks -->
- Markdown and JSON setup and configured evidence show the same bypass exception when the switch is on and the interactive prompt when off. <!-- test_project_mcp_servers.py::test_user_bypass_with_the_skip_setting_qualifies_the_setup_and_rule_lines -->
- `enableAllProjectMcpServers` in my project settings approves servers once I trust this folder. <!-- test_project_mcp_servers.py::test_enable_all_approves_after_trust_in_project_settings_and_without_it_in_user_settings -->
- When project `false` supersedes user approval after trust, the finding, setup and evidence qualify the prompt for user bypass with the skip setting or possible approval or bypass in unread `.claude/settings.local.json`. <!-- test_project_mcp_servers.py::test_the_sentence_after_trust_gets_the_bypass_and_unread_file_exceptions -->
- After trust I see the usual prompt with a project mode overriding user bypass or with neither bypass nor a local file. <!-- test_project_mcp_servers.py::test_the_sentence_after_trust_gets_the_bypass_and_unread_file_exceptions -->
- `enabledMcpjsonServers` naming one server approves only that one, and the other still asks. <!-- test_project_mcp_servers.py::test_enabled_mcpjson_servers_approves_only_the_named_server -->
- Even with blanket approval, `disabledMcpjsonServers` rejects a server without a finding, and Markdown setup names its configured program and rejecting file without saying it starts. <!-- test_project_mcp_servers.py::test_a_rejected_server_has_no_finding_even_when_every_server_is_approved -->
- With three servers, the note that `claude -p` starts them without asking appears once. The JSON scope and full scope guide each explain which other settings can approve or reject them. <!-- test_project_mcp_servers.py::test_shared_sentences_appear_once_in_a_report_with_three_servers -->
- With three project-approved servers, I see once what folder trust changes about startup and what stay-safe found about recorded trust. <!-- test_project_mcp_servers.py::test_three_project_approved_servers_share_the_trust_explanation -->
- From a server's Check, I can follow links to the shared startup conditions that apply to it. <!-- test_project_mcp_servers.py::test_server_checks_link_to_the_shared_startup_conditions_that_apply -->
- The note about starting servers without asking appears once, in the first finding. <!-- test_project_mcp_servers.py::test_the_shared_sentence_opens_the_first_finding_shown_and_skips_rejected_servers -->
- The advice to stop a server names the user settings file `CLAUDE_CONFIG_DIR` selects. <!-- test_project_mcp_servers.py::test_the_advice_names_the_user_file_claude_config_dir_selects -->
- An unreadable `.mcp.json` or a malformed server gives a gap and exit status 2. <!-- test_project_mcp_servers.py::test_unreadable_files_malformed_servers_and_header_helpers_are_not_checked -->
- An approval setting of the wrong type gets a gap and approves nothing. <!-- test_project_mcp_servers.py::test_wrong_type_approval_settings_are_not_checked_and_approve_nothing -->
- A symlinked `.mcp.json` gives a gap and none of its servers are listed. <!-- test_project_mcp_servers.py::test_a_symlinked_mcp_json_is_not_followed -->
- A project with readable settings files and a readable one-server `.mcp.json` exits 0 with 0 things not checked. <!-- test_project_mcp_servers.py::test_a_project_whose_only_unchecked_input_was_mcp_json_now_exits_0 -->
- For program servers in `.mcp.json` one and three folders up, I see relative paths in Markdown, JSON and SARIF and no `git log` in the Markdown Check step. <!-- test_project_mcp_servers.py::test_a_parent_mcp_json_one_and_three_levels_up_is_listed_by_relative_path_in_every_format -->
- In Markdown and JSON, my `../.mcp.json` server's finding shows tool ID `npm:@scope/server@1.2.0`, pin `exact`. <!-- test_project_mcp_servers.py::test_a_parent_server_finding_names_its_exact_package_in_markdown_and_json -->
- With `.mcp.json` here and one folder up, setup groups servers by file and JSON scope pairs each path with its source ID. <!-- test_project_mcp_servers.py::test_the_current_folder_file_comes_first_and_each_parent_file_names_its_own_servers -->
- For a server in the current folder's `.mcp.json`, the Check step still gives `git log -p -- .mcp.json`. <!-- test_project_mcp_servers.py::test_the_current_folder_file_comes_first_and_each_parent_file_names_its_own_servers -->
- When my folder and parent define `example`, Markdown keeps both program warnings and adds one note naming both paths and marking mine closest, which clears when I rename the parent's server to `Example`. <!-- test_project_mcp_servers.py::test_duplicate_keeps_both_warnings_and_clears_after_a_rename -->
- When my folder and direct parent alone share two names, I see the Claude Code 2.1.348 result once and can match a withheld duplicate by server numbers. <!-- test_project_mcp_servers.py::test_duplicate_notes_share_the_test_result_and_keep_private_names_hidden -->
- When my folder and the folder two levels up define `example`, with or without a definition in between, I see the matching paths and no 2.1.348 result. <!-- test_project_mcp_servers.py::test_duplicate_here_and_two_levels_up_shows_proximity_with_or_without_the_parent -->
- When three ancestors define `example`, I see their paths together with the nearest marked and no 2.1.348 result. <!-- test_project_mcp_servers.py::test_duplicate_ancestors_show_proximity_and_keep_the_gap_between_them -->
- I delete the parent folder's `.mcp.json`, and the report matches the one from before it existed, in Markdown and JSON. <!-- test_project_mcp_servers.py::test_deleting_the_parent_file_gives_the_report_of_a_project_without_one -->
- I scan from a symlinked folder, and stay-safe reads `.mcp.json` above the real folder, not the link. <!-- test_project_mcp_servers.py::test_the_search_follows_the_resolved_path_of_a_symlinked_start_folder -->
- I run a plain scan with no Claude Code files except a parent folder's `.mcp.json`, and get no Claude Code report. <!-- test_project_mcp_servers.py::test_a_parent_file_alone_does_not_add_a_claude_code_report_to_a_plain_run -->
- An unreadable parent `.mcp.json` or a malformed server in it gives a Not checked item naming `../.mcp.json`. <!-- test_project_mcp_servers.py::test_an_unreadable_parent_file_and_a_malformed_parent_server_are_named_by_relative_path -->
- With bypass and `skipDangerousModePermissionPrompt` `true` in my user settings, a parent server's finding names that exception. <!-- test_project_mcp_servers.py::test_user_bypass_with_the_skip_setting_qualifies_a_parent_server_too -->
- Denied lookup of my folder or its parent's `.mcp.json` gives exit 2 and a Markdown and JSON gap naming `../.mcp.json`, with higher folders listed as unchecked when my folder lookup fails. <!-- test_project_mcp_servers.py::test_a_parent_folder_that_cannot_be_checked_is_named_under_not_checked -->
- I scan after my current folder is deleted, and a JSON gap says the folders above weren't checked, with exit status 2. <!-- test_project_mcp_servers.py::test_a_deleted_current_folder_is_named_under_not_checked -->

### Matching chalkbadger records for Codex and Claude Code MCP packages
Tests: [test_chalkbadger_data.py](../tests/see_what_plugins_and_mcp_servers_add/test_chalkbadger_data.py), [test_codex_chalkbadger_data.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_chalkbadger_data.py), [test_signed_chalkbadger_data.py](../tests/see_what_plugins_and_mcp_servers_add/test_signed_chalkbadger_data.py)

- In Claude Code Markdown and JSON, beside my Zotero MCP servers I see whether CBW-2026-0003 applies to the pins I configured, with the warning, linked incident and what to do. <!-- test_chalkbadger_data.py::test_matches_are_listed_beside_the_configured_server_in_both_formats -->
- In Claude Code Markdown and JSON I see the MySQL server's linked Guarded badge and tested version, plus the bundled date for the report. <!-- test_chalkbadger_data.py::test_matches_are_listed_beside_the_configured_server_in_both_formats -->
- I see Enforced for a boundary badge in Markdown and JSON. <!-- test_chalkbadger_data.py::test_boundary_badge_is_enforced_in_both_formats -->
- For MySQL MCP version 1.1.6, Markdown and JSON say the incomplete CBW-2026-0009 list leaves its status unknown. <!-- test_chalkbadger_data.py::test_pin_outside_partial_list_stays_unknown_in_both_formats -->
- In Claude Code Markdown and JSON, my MySQL MCP pin at or after the first fixed release is Not affected. <!-- test_chalkbadger_data.py::test_mysql_pins_at_or_after_the_fix_are_not_affected_in_both_formats -->
- When my MySQL MCP pin equals a post-release fix, Claude Code Markdown and JSON report Not affected. <!-- test_chalkbadger_data.py::test_mysql_pin_equal_to_a_post_release_fix_is_not_affected_in_both_formats -->
- When my Docker image digest is listed in a warning, Claude Code Markdown and JSON report Affected. <!-- test_chalkbadger_data.py::test_listed_docker_digest_stays_affected_in_both_formats -->
- For a MySQL pin matching a selected warning by range, Claude Code leads the startup notice with the warning and shows the range after Affected in Markdown and in the JSON warning. <!-- test_chalkbadger_data.py::test_mysql_range_is_reported_in_both_formats_and_leads_the_startup_notice -->
- An overlapping MySQL version range gives unknown status in Claude Code Markdown and JSON. <!-- test_chalkbadger_data.py::test_mysql_range_is_reported_in_both_formats_and_leads_the_startup_notice -->
- When the selected data has an invalid affected range, Claude Code Markdown and JSON show an invalid-structure gap with no matches, and the scan exits with status 2. <!-- test_chalkbadger_data.py::test_invalid_affected_range_rejects_the_selected_data_in_both_formats -->
- When the selected data file is missing, unreadable, invalid or newer-format, Markdown and JSON show the reason as a gap and the scan exits with status 2. <!-- test_chalkbadger_data.py::test_unusable_data_is_an_inspection_gap_in_both_formats -->
- When my selected copy predates the bundled copy, Markdown and JSON show both dates in an inspection gap. <!-- test_chalkbadger_data.py::test_selected_copy_published_before_the_bundle_names_both_dates -->

- In Codex Markdown and JSON, I see CBW-2026-0007 marked Affected for MCP Toolbox 1.19.0 and Not affected for 1.20.0, with the data's publication date. <!-- test_codex_chalkbadger_data.py::test_selected_and_bundled_data_show_affected_and_fixed_pins -->
- Codex Markdown and JSON show the Toolbox range for range matches including a prerelease of the fix, Not affected for a later pin despite an incomplete list, and unknown for a tag. <!-- test_codex_chalkbadger_data.py::test_toolbox_range_matches_older_pins_and_prereleases_in_both_formats -->
- When the selected Codex data file is missing or invalid, Markdown and JSON show an inspection gap and the scan exits with status 2. <!-- test_codex_chalkbadger_data.py::test_missing_or_unusable_local_data_adds_a_gap -->
- A single download serves the Codex and Claude Code reports in the same run. When the download fails, both reports show an inspection gap. <!-- test_codex_chalkbadger_data.py::test_one_download_supplies_both_reports_and_marks_a_failed_download_unchecked -->
- When I download or select valid signed data, my Codex and Claude Code reports show the matching warning, incident link, badge and publication date in Markdown and JSON. <!-- test_signed_chalkbadger_data.py::test_verified_local_and_downloaded_data_supply_matches_for_both_agents -->
- When local or downloaded data lacks a valid signature, my Codex and Claude Code scans exit 2 with one data gap and local findings in Markdown and JSON, without the copy's matches, date or revision. <!-- test_signed_chalkbadger_data.py::test_bad_signatures_preserve_local_findings_and_exclude_matches_and_provenance -->
- My data fails verification when one byte of the expected SHA-256 encoded block differs. <!-- test_signed_chalkbadger_data.py::test_requires_the_complete_sha256_encoded_block -->
- My data fails verification for a signature value equal to the public modulus or one above it before the RSA operation. <!-- test_signed_chalkbadger_data.py::test_rejects_representatives_at_or_above_the_modulus_before_the_public_operation -->
- When local or downloaded signed JSON exceeds 1 MB, my Claude Code scan exits 2 with a size gap in JSON. <!-- test_signed_chalkbadger_data.py::test_signed_oversized_payload_is_rejected -->
- When local or downloaded signed JSON is exactly 1 MB, I see the matching warning in Claude Code JSON. <!-- test_signed_chalkbadger_data.py::test_signed_payload_limit_excludes_the_signature_header -->

### Which package a Claude Code MCP server runs
Tests: [test_mcp_packages.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_packages.py), [test_mcp_lookalike_scopes.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_lookalike_scopes.py)

- An `npx -y @scope/server@1.2.0` server shows tool ID `npm:@scope/server@1.2.0`, pin `exact`, in Markdown and JSON. <!-- test_mcp_packages.py::test_an_exact_npx_package_shows_its_tool_id_and_exact_pin_in_markdown_and_json -->
- An `npx -y @scope/server` server shows pin `none`, and `@latest` or `@^1.2` shows `range or tag`. <!-- test_mcp_packages.py::test_an_unversioned_package_has_pin_none_and_latest_or_a_range_is_a_range_or_tag -->
- I see tool IDs and pins for pinned and unpinned `bunx`, `uvx`, `pipx run` and `docker run` packages, including `pypi:sample.zip@1.0` with pin `exact` for `uvx sample.zip==1.0`. <!-- test_mcp_packages.py::test_each_runner_gets_an_id_and_pin_for_a_pinned_and_an_unpinned_package -->
- For a bare `uvx` archive, I see "an interactive session asks first" without a pin. <!-- test_mcp_packages.py::test_bare_uvx_archives_keep_the_path_entry_without_a_tool_or_pin -->
- When a name or tag starts with `rk_live_`, I see "package withheld" and the pin. <!-- test_mcp_packages.py::test_token_prefixes_in_names_and_tags_keep_the_ecosystem_and_pin -->
- A plugin's MCP server shows the same tool ID as a project's. <!-- test_mcp_packages.py::test_a_plugin_server_gets_the_same_tool_id_as_a_project_server -->
- A user-scope server in `~/.claude.json` shows the same tool ID as a project's, in Markdown and JSON. <!-- test_mcp_packages.py::test_a_user_scope_server_gets_the_same_tool_id_as_a_project_server -->
- A local-scope server in `~/.claude.json` shows the same tool ID as a project's, in Markdown and JSON. <!-- test_mcp_packages.py::test_a_local_scope_server_gets_the_same_tool_id_as_a_project_server -->
- A path, Git or URL package, `/usr/bin/npx`, or an option such as `npx -p` adds no tool ID or package to the server's line. <!-- test_mcp_packages.py::test_path_git_url_and_unrecognized_forms_show_no_package_and_keep_todays_line -->
- An image on another registry host outside the read-only catalog, a package name or version starting with a prefix on stay-safe's token list such as `ghp_`, or an uppercase npm package name shows as "package withheld" with its pin. <!-- test_mcp_packages.py::test_a_package_outside_its_registry_form_is_withheld_with_its_pin -->
- With a withheld plugin ID, its servers' package names are withheld too. <!-- test_mcp_packages.py::test_a_withheld_plugin_id_withholds_its_servers_package_names -->
- For an unpinned npm package with a lookalike scope, I see which package to verify against the vendor documentation and how to limit future updates. <!-- test_mcp_lookalike_scopes.py::test_unpinned_lookalike_scopes_show_the_package_warning_and_vendor_advice -->
- When I configure a credential for a server with a lookalike package, its warning asks me to check before running. <!-- test_mcp_lookalike_scopes.py::test_only_configured_credentials_raise_the_warning_urgency -->
- I still see the usual package finding for an exact pin or a scope outside the lookalike list. <!-- test_mcp_lookalike_scopes.py::test_exact_pins_and_other_scopes_keep_the_usual_finding -->

### Public read-only warnings for Claude Code MCP packages
Tests: [test_mcp_read_only_warnings.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_read_only_warnings.py)

- When I pin an affected server version, Markdown and JSON show the reported effect, the source and checked date, and whether I can pin a fixed version. <!-- test_mcp_read_only_warnings.py::test_affected_exact_pins_show_the_report_and_fix_status_in_both_formats -->
- When I use a range, a tag or no pin, Markdown and JSON show affected versions and say the runner picks the version at start. <!-- test_mcp_read_only_warnings.py::test_nonexact_pins_show_affected_versions_and_runner_selection_in_both_formats -->
- When I pin a fixed or later version or use an unrelated package, I still see the package and pin without a catalog warning in Markdown and JSON. <!-- test_mcp_read_only_warnings.py::test_fixed_later_and_unrelated_packages_keep_their_usual_report -->
- When I turn off project and user servers pinned to an affected version, Markdown and JSON still list them as turned off without a finding. <!-- test_mcp_read_only_warnings.py::test_turned_off_project_and_user_servers_stay_listed_without_findings -->

### Read-only mode for Claude Code MCP servers
Tests: [test_mcp_read_only.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_read_only.py)

- When my `.mcp.json` starts a server from the read-only catalog, Markdown and JSON say one of four things about read-only mode (the file turns it on, does not turn it on, sets it where the server ignores it, or stay-safe can't tell) and link the source. <!-- test_mcp_read_only.py::test_catalog_settings_explain_the_configured_mode_in_markdown_and_json -->
- When the scan cannot parse the bundled read-only catalog as JSON, it exits unsuccessfully and reports that read-only mode was not checked. <!-- test_mcp_read_only.py::test_an_invalid_bundled_catalog_reports_an_inspection_gap -->
- When I scan a server with no matching read-only settings in the catalog, I see its usual listing without a read-only result. <!-- test_mcp_read_only.py::test_servers_without_catalog_settings_keep_their_existing_listing -->
- For the tagged GitHub MCP Server image from `ghcr.io`, Markdown and JSON show the tool ID and pin, and for `GITHUB_READ_ONLY=yes` or `on` without an overriding server flag they say read-only mode stays off and link the upstream issue. <!-- test_mcp_read_only.py::test_github_image_shows_its_configured_read_only_mode_in_markdown_and_json -->

### Kubernetes MCP Server's read-only configuration tool
Tests: [test_kubernetes_mcp.py](../tests/see_what_plugins_and_mcp_servers_add/test_kubernetes_mcp.py)

- When I configure Kubernetes MCP Server as a Claude Code command using npm or PyPI, Markdown and JSON explain the `configuration_view` credential risk and give me ways to reduce it. <!-- test_kubernetes_mcp.py::test_command_server_reports_the_credential_risk_and_fixes_in_both_formats -->
- When I configure the Kubernetes MCP Server image on `quay.io` or `ghcr.io` from the catalog, Markdown and JSON show the kubeconfig warning. <!-- test_kubernetes_mcp.py::test_catalog_images_report_the_kubeconfig_warning_in_both_formats -->
- When my Claude Code settings deny `configuration_view` directly or deny its server's tools without a matching allowance, Markdown and JSON acknowledge the deny and link the upstream report, and Not checked lists the rule by number. <!-- test_kubernetes_mcp.py::test_deny_for_the_tool_or_its_server_is_reported_in_both_formats -->
- When I configure an HTTP URL, a different npm package, or a rejected Kubernetes command server, Markdown and JSON list the server without a kubeconfig finding. <!-- test_kubernetes_mcp.py::test_server_without_an_applicable_kubeconfig_warning_is_still_listed -->
- When a Kubernetes server's name contains `__` or ends in `_`, Markdown and JSON suggest a server-wide deny and acknowledge it once I configure it. <!-- test_kubernetes_mcp.py::test_finding_acknowledges_wildcard_denies_for_servers_with_double_or_trailing_underscores -->

### Codex project MCP declarations
Tests: [test_codex_project_mcp.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_project_mcp.py)

- In Markdown setup and JSON, I can distinguish same-named user and project MCP declarations by source and see when project trust matters. <!-- test_codex_project_mcp.py::test_discovery_lists_same_named_declarations_by_folder_with_one_trust_condition -->
- In a linked worktree I see the server declared at its own checkout root. <!-- test_codex_project_mcp.py::test_linked_worktree_stops_at_its_own_root -->
- Outside Git, combined discovery shows the scanned folder's MCP declaration without including its parent's. <!-- test_codex_project_mcp.py::test_outside_git_only_the_scanned_folder_contributes_even_without_user_config -->
- Selected files and an alias of Codex home do not introduce a separate project declaration. <!-- test_codex_project_mcp.py::test_selected_files_and_codex_home_alias_do_not_add_a_project_layer -->

### Packages and read-only settings for Codex MCP servers
Tests: [test_codex_mcp_packages.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_mcp_packages.py)

- When I configure a package with npx, bunx, uvx, pipx or Docker, I see the same tool ID and pin in my Codex and Claude Code reports, in Markdown and JSON. <!-- test_codex_mcp_packages.py::test_runner_packages_have_the_same_id_and_pin_in_both_agents_and_formats -->
- When I use a private registry image, a token-like package name or a local archive, my Codex and Claude Code reports withhold the same details in Markdown and JSON. <!-- test_codex_mcp_packages.py::test_private_package_names_and_nonregistry_sources_follow_claude_code_withholding -->
- When I scan my Codex settings, Markdown and JSON show what the file says about read-only mode and say when a referenced value leaves it unknown, with a source and with values withheld. <!-- test_codex_mcp_packages.py::test_read_only_status_uses_configured_flags_and_env_without_showing_values -->
- When I configure the catalog's Azure, MCP Atlassian, or PagerDuty packages and images, Markdown and JSON show their tool IDs and sourced read-only results in Codex and Claude Code. <!-- test_codex_mcp_packages.py::test_new_command_servers_show_their_tool_ids_and_read_only_settings -->
- When I start Azure MCP with `uvx --from` or MCP Atlassian with `uvx --python`, both agents' Markdown and JSON reports show the package's tool ID, pin and sourced read-only result. <!-- test_codex_mcp_packages.py::test_uvx_from_and_python_show_the_package_pin_and_read_only_setting -->
- Both agents' Markdown and JSON omit the source and package for `uvx --from` paths, URLs or Git sources but retain the pin for token-like names withheld with `--from` or `--python`. <!-- test_codex_mcp_packages.py::test_uvx_options_preserve_private_package_and_nonregistry_source_withholding -->
- When I configure Kubernetes MCP Server with a command in Codex, Markdown and JSON explain the kubeconfig risk or identify the setting that covers the tool. <!-- test_codex_mcp_packages.py::test_kubernetes_warning_uses_codex_tool_filters_and_server_enablement -->
- When I configure the catalog's Kubernetes MCP Server images in Codex, Markdown and JSON show the tool ID and kubeconfig warning. <!-- test_codex_mcp_packages.py::test_catalog_kubernetes_images_show_the_tool_id_and_kubeconfig_warning_in_codex -->
- When my Codex Docker command forwards `GITHUB_READ_ONLY=yes` to GitHub MCP Server, Markdown and JSON say the value is ignored and link the upstream issue. <!-- test_codex_mcp_packages.py::test_codex_docker_read_only_status_uses_the_environment_passed_to_the_container -->
- For GitHub MCP Server in Docker, both agents' Markdown and JSON link the upstream issue and say unrecognized literals like `GITHUB_READ_ONLY=YES` or `enabled` leave read-only mode off. <!-- test_codex_mcp_packages.py::test_github_docker_read_only_values_are_reported_in_both_agents_and_formats -->
- Both agents' Markdown and JSON show GitHub MCP Server read-only mode off for a final `--read-only=false` even over an enabling Docker environment setting, but on for the bare flag in `--read-only false`. <!-- test_codex_mcp_packages.py::test_github_docker_read_only_values_are_reported_in_both_agents_and_formats -->
- In both agents' Markdown and JSON the GitHub Docker result is unknown for `--read_only` alone or repeated flags ending in `--read_only=false`. <!-- test_codex_mcp_packages.py::test_github_docker_read_only_values_are_reported_in_both_agents_and_formats -->
- When I pin an affected DocumentDB server in Codex, Markdown and JSON show the advisory and fixed version, while a fixed pin or a server I turn off gets no advisory. <!-- test_codex_mcp_packages.py::test_public_read_only_warning_shows_the_advisory_and_fixed_version -->
- When I scan servers pinned to the same affected version, each read-only report headline names its server in Markdown and JSON. <!-- test_codex_mcp_packages.py::test_read_only_report_headlines_name_each_server_with_the_same_pin -->
- When I configure MCP Git without a version, with a range that overlaps affected releases, or pin 2026.11.4, 2026.12.11 or 2026.12.18, my Claude Code and Codex reports show the relevant trust guidance and advisory details in Markdown and JSON. <!-- test_codex_mcp_packages.py::test_git_warnings_show_the_advisory_and_trust_guidance_by_pin -->
- When I pin the first patched MCP Git version or turn the server off, my Claude Code and Codex reports still show the configured package in Markdown and JSON. <!-- test_codex_mcp_packages.py::test_fixed_and_disabled_git_servers_keep_their_usual_reports -->
- When I configure `mcp/git` or `docker.io/mcp/git`, my Claude Code and Codex reports show the published upstream repository trust guidance in Markdown and JSON. Lookalike images and servers that are off get no trust warning. <!-- test_codex_mcp_packages.py::test_git_docker_trust_guidance_matches_only_recognized_enabled_images -->
- When I remove the configured MCP Git Docker server entry, rescanning clears its finding in Markdown and JSON. <!-- test_codex_mcp_packages.py::test_removing_the_reported_git_docker_server_entry_clears_its_warning -->
- The Markdown startup finding carries its server's bundled Git evidence and advice, and JSON and SARIF keep that evidence and advice on the individual warning. <!-- test_codex_mcp_packages.py::test_bundled_git_evidence_and_actions_appear_with_each_servers_startup_finding -->
- When no startup finding in the report matches a Git warning, Markdown displays that warning and its own advice. <!-- test_codex_mcp_packages.py::test_git_guidance_stays_visible_when_the_report_has_no_startup_finding_for_it -->

### Local MCP package advisories
Tests: [test_local_mcp_advisories.py](../tests/see_what_plugins_and_mcp_servers_add/test_local_mcp_advisories.py)

- For enabled packages that can select an affected release, Codex and Claude Code cite my local advisory in Markdown and JSON and mark the running version unknown for a range, tag or missing pin. <!-- test_local_mcp_advisories.py::test_local_advisories_follow_enabled_package_pins_and_cite_each_source -->
- Following the pin advice for an affected package clears its local warning on rescan. <!-- test_local_mcp_advisories.py::test_local_advisories_follow_enabled_package_pins_and_cite_each_source -->
- When I select an ordinary or extended Windows drive path, the advisory reader receives that path. <!-- test_local_mcp_advisories.py::test_windows_drive_paths_reach_the_advisory_reader -->
- On Windows, when I select my local advisory file by its extended drive path, I see the matching package warning. <!-- test_local_mcp_advisories.py::test_native_local_advisory_warning_including_windows_extended_drive_path -->
- When two advisories match one MCP server, I see a finding with its own source for each. <!-- test_local_mcp_advisories.py::test_local_advisories_cite_two_matching_records_for_one_server -->
- When my local advisory includes optional catalog source fields, I see the finding with its advisory source. <!-- test_local_mcp_advisories.py::test_local_advisory_accepts_the_catalogs_optional_source_fields -->
- When my local npm advisory gives a fixed release without an exact pin, I see an inspection gap. <!-- test_local_mcp_advisories.py::test_npm_fixed_release_must_pin_an_exact_version -->
- When a local advisory gives a fixed release too early to clear its affected range, I see an inspection gap. <!-- test_local_mcp_advisories.py::test_local_fix_must_clear_the_entire_affected_boundary -->
- When the selected file is unusable, Codex and Claude Code report the incomplete local check and still show bundled advisory findings. <!-- test_local_mcp_advisories.py::test_unusable_local_advisories_leave_an_inspection_gap_and_keep_other_results -->
- I see local advisory summaries as literal text and get an inspection gap for unsafe source links. <!-- test_local_mcp_advisories.py::test_untrusted_advisory_text_is_literal_and_unsafe_sources_are_rejected -->

### MCP package lower bounds in Claude Code and Codex
Tests: [test_codex_mcp_packages.py](../tests/see_what_plugins_and_mcp_servers_add/test_codex_mcp_packages.py)

- When my MCP Git lower bound excludes affected releases, Markdown and JSON keep the program finding and replace the historical advisory with upstream trust guidance. <!-- test_codex_mcp_packages.py::test_git_lower_bounds_keep_guidance_and_filter_the_advisory_in_both_reports -->
- Overlapping MCP Git ranges and unsupported constraints keep the historical advisory in Markdown and JSON. <!-- test_codex_mcp_packages.py::test_git_lower_bounds_keep_guidance_and_filter_the_advisory_in_both_reports -->
- Markdown and JSON show the chalkbadger warning as Not affected for a supported lower bound at the first fix excluding the listed releases, or unknown for overlap or unsupported constraints. <!-- test_codex_mcp_packages.py::test_chalkbadger_lower_bounds_and_exact_pins_report_warning_states_in_both_reports -->
- When my lower bound excludes the affected range and listed releases, Markdown and JSON show Not affected for a complete list or unknown for an incomplete list without a fixed release. <!-- test_codex_mcp_packages.py::test_chalkbadger_lower_bounds_exclude_the_range_and_each_listed_release -->

### Hosted MCP servers in Claude Code and Codex
Tests: [test_remote_mcp.py](../tests/see_what_plugins_and_mcp_servers_add/test_remote_mcp.py)

- For a catalog host, Markdown and JSON show its `remote:<host>` tool ID, configured read-only result and vendor documentation link. <!-- test_remote_mcp.py::test_catalog_hosts_show_their_id_and_configured_read_only_mode -->
- When I configure a US or EU PagerDuty endpoint, Markdown and JSON show its tool ID and sourced read-only result from the configured tool group. <!-- test_remote_mcp.py::test_pagerduty_regions_show_their_tool_ids_and_configured_read_only_mode -->
- When my file leaves the read-only header to a helper or environment variable, Markdown and JSON say stay-safe can't determine its value. <!-- test_remote_mcp.py::test_the_read_only_header_may_come_from_the_runtime -->

### Codex MCP server tool approval
Tests: [test_connected_tool_approval.py](../tests/see_what_plugins_and_mcp_servers_add/test_connected_tool_approval.py)

- A server mode running tools without asking gets a finding showing how to set `prompt`. <!-- test_connected_tool_approval.py::test_server_modes_explain_their_distinct_approval_conditions_and_edit -->
- With the server set to `prompt`, a tool's own `approve` still gets a finding. <!-- test_connected_tool_approval.py::test_requesting_approval_for_the_server_keeps_only_the_tool_override_until_edited -->
- When Codex skips a requested tool prompt, the finding names both settings responsible. <!-- test_connected_tool_approval.py::test_global_prompt_exception_names_both_settings_and_clears_when_either_changes -->

### Codex MCP server environments and inline credentials
Tests: [test_mcp_environment.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_environment.py), [test_inline_mcp.py](../tests/see_what_plugins_and_mcp_servers_add/test_inline_mcp.py)

- An enabled stdio server in a named environment gets a gap about where it runs. <!-- test_mcp_environment.py::test_named_environment_marks_the_launch_location_unchecked -->
- Among several servers, only the enabled stdio one in a named environment gets that gap. <!-- test_mcp_environment.py::test_only_the_enabled_named_environment_stdio_server_gets_the_location_gap -->
- Values written in `env` get a credentials reminder, and names in `env_vars` don't. <!-- test_inline_mcp.py::test_inline_env_and_reference_control_keep_the_program_finding -->
- The same server in two files gets one reminder per table per file. <!-- test_inline_mcp.py::test_each_populated_field_names_its_snapshot_and_server_once -->
- A disabled server, an empty table, or variables named by reference get no credential reminder. <!-- test_inline_mcp.py::test_only_enabled_compatible_populated_tables_get_the_credentials_advice -->
- An invalid tool setting gets its own error, with no credential reminder for that server. <!-- test_inline_mcp.py::test_rejected_tool_settings_keep_their_diagnostic_without_credentials_advice -->
- A wrong-type `env` or `http_headers` gets a gap requiring a table of strings. <!-- test_inline_mcp.py::test_rejected_inline_maps_require_string_tables_before_findings_return -->

### Reading `installed_plugins.json` when a Claude Code plugin is on
Tests: [test_install_record.py](../tests/see_what_plugins_and_mcp_servers_add/test_install_record.py)

- A valid `plugins/installed_plugins.json` adds no gap and shows none of its install paths. <!-- test_install_record.py::test_a_valid_record_adds_no_gap_and_keeps_every_private_path_out -->
- A missing, invalid or misshapen record gives one gap naming the file. <!-- test_install_record.py::test_each_way_the_record_can_fail_gives_exactly_one_gap -->
- A record larger than 1 MiB gives one gap saying stay-safe didn't read it. <!-- test_install_record.py::test_a_record_larger_than_one_mebibyte_is_not_read -->
- A record that is a folder or an unreadable file gives one gap. <!-- test_install_record.py::test_an_unreadable_record_and_a_folder_in_its_place_give_one_gap -->
- A symlinked record gives one gap, and stay-safe doesn't follow it or read its target. <!-- test_install_record.py::test_a_symlinked_record_is_never_opened_and_its_target_is_never_read -->
- Misshapen plugin entries give one gap counting them, and valid ones are still used. <!-- test_install_record.py::test_a_plugin_with_a_bad_record_is_one_gap_and_the_other_plugins_still_count -->
- A record with a missing or invalid `scope` or `installPath` gives one gap. <!-- test_install_record.py::test_a_record_with_a_wrong_shape_inside_a_list_is_one_bad_entry -->
- A project record for this folder beside another folder's local record gives no gap. <!-- test_install_record.py::test_a_project_record_with_a_project_path_is_valid -->
- With no plugin on, stay-safe never opens the install record. <!-- test_install_record.py::test_no_plugin_turned_on_means_the_record_is_never_opened_and_adds_no_gap -->
- A plugin turned on in my project file makes stay-safe check the install record. <!-- test_install_record.py::test_a_project_file_that_turns_a_plugin_on_triggers_the_read -->
- With `CLAUDE_CONFIG_DIR` set, the record is read there and named `$CLAUDE_CONFIG_DIR`. <!-- test_install_record.py::test_claude_config_dir_chooses_the_folder_and_the_label -->

### Matching a Claude Code plugin install to my project
Tests: [test_project_record.py](../tests/see_what_plugins_and_mcp_servers_add/test_project_record.py)

- Each project uses its own `project` or `local` install record. <!-- test_project_record.py::test_scanning_project_b_uses_project_bs_record -->
- A record with scope `user` applies in every project. <!-- test_project_record.py::test_a_user_record_applies_in_every_project -->
- A record path ending in a slash still matches. <!-- test_project_record.py::test_a_trailing_slash_does_not_stop_a_match -->
- A project opened through a symbolic link matches records by its real path. <!-- test_project_record.py::test_a_symlinked_project_folder_matches_only_the_real_path -->
- With no record for this project, a gap says no install was found. <!-- test_project_record.py::test_only_another_projects_record_gives_a_gap_and_uses_nothing -->
- A plugin missing from the install record gets a gap saying no install was found. <!-- test_project_record.py::test_a_plugin_missing_from_the_record_gives_a_gap -->
- Two withheld plugins with no install here share that gap once. <!-- test_project_record.py::test_two_withheld_plugins_without_an_install_give_one_gap -->
- With more than one matching record, a gap says stay-safe can't tell which loads. <!-- test_project_record.py::test_two_applicable_records_give_a_gap_and_use_neither -->
- An unplaceable record in a recognized scope gives one gap naming the scope. <!-- test_project_record.py::test_a_record_stay_safe_cannot_place_gives_one_gap_that_names_the_scope -->
- Scanning from a folder that no longer exists matches no project record. <!-- test_project_record.py::test_an_unavailable_current_folder_matches_no_project_record -->
- A plugin with a misshapen record entry gets only the gap about that entry. <!-- test_project_record.py::test_a_plugin_with_a_bad_entry_gets_only_the_bad_entry_gap -->
- A scan with an install gap exits with status 2. <!-- test_project_record.py::test_a_scan_with_a_gap_exits_incomplete_and_no_format_shows_a_project_path -->

### Claude Code plugin install folders stay-safe accepts
Tests: [test_cached_copy.py](../tests/see_what_plugins_and_mcp_servers_add/test_cached_copy.py)

- An install folder inside the plugins cache gives no gap. <!-- test_cached_copy.py::test_a_folder_inside_the_cache_is_accepted -->
- An install folder outside the cache, missing, or reached by a link gives one gap. <!-- test_cached_copy.py::test_a_folder_outside_the_cache_gives_one_gap_and_is_not_used -->
- A symlinked plugins or cache folder gives one gap, and stay-safe uses no install folder under it. <!-- test_cached_copy.py::test_a_symlinked_cache_folder_is_not_used -->
- A plugin from a marketplace added from a folder or file gives one gap. <!-- test_cached_copy.py::test_a_marketplace_added_from_a_folder_or_file_gives_one_gap -->
- A marketplace source stay-safe doesn't recognise gives one gap for that plugin. <!-- test_cached_copy.py::test_an_unrecognised_marketplace_source_gives_one_gap -->
- A plugin ID ending in `@synced`, `@inline` or `@skills-dir` gives one gap. <!-- test_cached_copy.py::test_an_id_that_is_not_a_marketplace_install_gives_one_gap -->
- No report format shows a path from inside my plugins folder. <!-- test_cached_copy.py::test_no_format_shows_a_path_from_the_plugins_folder -->

### Which Claude Code plugin files stay-safe opens
Tests: [test_plugin_reads.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_reads.py), [test_plugin_text.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_text.py), [test_install_record.py](../tests/see_what_plugins_and_mcp_servers_add/test_install_record.py)

- In this fixture the plugin scan opens the settings files, `~/.claude.json`, the install record, `hooks.json`, `plugin.json`, `.mcp.json`, `monitors.json` and the script its hook names. It opens no other input file under the home or project folders and starts no process. <!-- test_plugin_reads.py::test_a_plugin_scan_reads_its_configuration_and_referenced_hook_script_without_starting_a_process -->
- For a manifest with nested JSON and rejected references I see its server and one MCP gap, with no reads of out-of-cache targets, symlink targets or unreferenced JSON and no process or connection started. <!-- test_plugin_reads.py::test_manifest_reads_the_nested_json_and_never_opens_rejected_targets_or_starts_a_process -->
- The meanings table and the usage guide list the same plugin files. <!-- test_plugin_text.py::test_the_meanings_table_and_the_list_of_plugin_files_match -->
- With `CLAUDE_CODE_PLUGIN_CACHE_DIR` set, stay-safe gives one gap, opens no file by a path under that folder, and doesn't show the folder. <!-- test_install_record.py::test_a_plugin_cache_folder_gives_one_gap_and_nothing_under_it_is_opened -->
- A `--config` file that turns a plugin on gives one gap saying discovery is skipped. <!-- test_install_record.py::test_explicit_config_files_with_a_plugin_on_give_one_skipped_discovery_gap -->
- A cloud run with a plugin on gives one gap saying discovery is skipped. <!-- test_install_record.py::test_a_cloud_run_with_a_plugin_on_gives_one_skipped_discovery_gap -->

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

### User settings in a Codex project file
Tests: [test_project_keys.py](../tests/see_when_codex_skips_my_settings/test_project_keys.py)

- When I select the project configuration with its workspace, I see the ignored user settings together without their values. <!-- test_project_keys.py::test_identified_project_names_ignored_keys_once_without_their_values_or_effects -->
- When a project file also declares an MCP server, I still see that server beside the ignored setting. <!-- test_project_keys.py::test_each_present_key_is_named_alone_and_the_project_mcp_entry_remains -->
- When I also select my user configuration, only that snapshot reports its notification program, model gateway and helper gaps. <!-- test_project_keys.py::test_only_the_project_snapshot_loses_its_program_and_gateway -->

### Codex load errors in the report
Tests: [test_load_errors.py](../tests/see_when_codex_skips_my_settings/test_load_errors.py)

- I see my file's load errors grouped under one lead in Problems in your config file, counted only as config problems. <!-- test_load_errors.py::test_load_errors_share_one_lead_and_count_only_as_config_problems -->
- In Markdown, terminal, JSON and SARIF, I see a load error and no findings for a rejected reviewer, then the sandbox warning when I fix it. <!-- test_load_errors.py::test_rejected_snapshot_keeps_redacted_inventory_and_only_corrected_settings_raise_findings -->
- Even with a rejected reviewer, I see my sandbox in setup and the JSON inventory, with the notification command withheld. <!-- test_load_errors.py::test_rejected_snapshot_keeps_redacted_inventory_and_only_corrected_settings_raise_findings -->
- With `--fail-on-findings`, I get exit 2 for the rejected file alone. <!-- test_load_errors.py::test_rejected_snapshot_keeps_redacted_inventory_and_only_corrected_settings_raise_findings -->
- With `--fail-on-findings`, a valid file's findings give me exit 3 even beside a rejected file. <!-- test_load_errors.py::test_valid_sibling_still_triggers_exit_three_beside_a_rejected_file -->
- I see advice to preserve a paired file's read-only sandbox only after I fix its rejected reviewer. <!-- test_load_errors.py::test_sibling_advice_uses_the_base_sandbox_only_after_its_reviewer_is_fixed -->
- In a two-agent scan, I see the discovered file's load error before the independent Makefile launch warning. <!-- test_load_errors.py::test_discovered_file_error_leads_the_combined_report_before_independent_launches -->
- When my config fails to load, I still see the separate hook file's launch and the rules file's saved approval. <!-- test_load_errors.py::test_rejected_inline_hook_does_not_hide_a_separate_hook_or_saved_approval -->
- I see why a nonempty header helper variable list needs a URL and an absolute helper path in the same server entry. <!-- test_load_errors.py::test_header_helper_list_requires_url_and_absolute_path_in_one_entry -->
- When I select my workspace's `.codex/config.toml` with `--workspace` and it requests extra header helper variables, I see that the request requires user or administrator settings. <!-- test_load_errors.py::test_project_cannot_grant_helper_variables_beside_a_valid_selected_snapshot -->
- I see a load error for invalid helper variable names even on a disabled server. <!-- test_load_errors.py::test_disabled_helper_with_invalid_variable_names_still_prevents_loading -->

### Codex permission settings in the TUI table
Tests: [test_tui_settings.py](../tests/see_when_codex_skips_my_settings/test_tui_settings.py)

- I see which permission setting Codex ignores directly in `[tui]` and where to move it above the first table. <!-- test_tui_settings.py::test_misplaced_permission_settings_are_named_with_their_top_level_home -->
- I get no placement note for TUI preferences or for permission settings in TUI subtables or profile tables. <!-- test_tui_settings.py::test_a_tui_preference_and_other_tables_get_no_placement_note -->

### Codex App settings that stop Codex loading the file
Tests: [test_named_app_validation.py](../tests/see_when_codex_skips_my_settings/test_named_app_validation.py), [test_app_template_settings.py](../tests/see_when_codex_skips_my_settings/test_app_template_settings.py), [test_app_reviewers.py](../tests/see_when_codex_skips_my_settings/test_app_reviewers.py)

- I see which quoted flag stops loading, `open_world_enabled` or `destructive_enabled`. <!-- test_named_app_validation.py::test_correcting_either_flag_restores_the_sibling_app_warning -->
- For `open_world_enabled = "false"`, I see how to remove the quotes. <!-- test_named_app_validation.py::test_markdown_explains_how_to_correct_a_quoted_boolean -->
- I see `0` and `1` flagged as non-booleans for `default_tools_enabled` or a tool's `enabled`. <!-- test_named_app_validation.py::test_app_and_tool_flags_reject_integer_zero_and_one -->
- I see which App has an invalid `open_world_enabled`. <!-- test_named_app_validation.py::test_invalid_open_world_flag_names_the_app_and_preserves_its_sibling -->
- When I fix an invalid App tool setting, the sibling App's findings return. <!-- test_named_app_validation.py::test_app_tool_load_errors_name_the_field_in_both_formats -->
- I see `apps._default` named in its approval mode error. <!-- test_named_app_validation.py::test_correcting_the_default_mode_restores_the_named_app_warning -->
- With an invalid `apps._default.destructive_enabled`, I see "destructive tools unknown" for Apps my file omits. <!-- test_app_template_settings.py::test_invalid_template_leaves_apps_not_named_unknown_and_keeps_its_gap -->
- For an invalid App or template reviewer, I get exit 2 and see the field in Markdown and JSON without its value or the file's findings. <!-- test_app_reviewers.py::test_invalid_app_reviewers_name_the_field_and_withhold_the_value_in_both_formats -->
- In JSON I still see why a disabled App is off alongside its reviewer error. <!-- test_app_reviewers.py::test_invalid_app_reviewers_name_the_field_and_withhold_the_value_in_both_formats -->
- I see the same configured observations whether I set an accepted App or template reviewer or leave it unset. <!-- test_app_reviewers.py::test_accepted_app_reviewers_keep_the_same_configured_observations_as_omission -->

### Codex sandbox exclusions that stop Codex loading the file
Tests: [test_sandbox_exclusions.py](../tests/see_when_codex_skips_my_settings/test_sandbox_exclusions.py)

- For a string workspace-write exclusion in `workspace-write` or `read-only` mode, I get exit 2 and see the rejected field without its value in Markdown and JSON. <!-- test_sandbox_exclusions.py::test_correcting_a_rejected_exclusion_restores_the_network_finding -->
- In `workspace-write` mode, setting the exclusion to `true` or `false` restores my network warning. <!-- test_sandbox_exclusions.py::test_correcting_a_rejected_exclusion_restores_the_network_finding -->

### Other Codex Apps when one App setting is invalid
Tests: [test_named_app_validation.py](../tests/see_when_codex_skips_my_settings/test_named_app_validation.py)

- When I correct either quoted flag, I see the other App's approval warning again. <!-- test_named_app_validation.py::test_correcting_either_flag_restores_the_sibling_app_warning -->
- When I fix the `apps._default` mode, the approval warning returns for the App set to `approve`. <!-- test_named_app_validation.py::test_correcting_the_default_mode_restores_the_named_app_warning -->
- I still see why a disabled App is off when a flag is invalid. <!-- test_named_app_validation.py::test_invalid_flag_on_a_disabled_app_keeps_the_off_reason_and_only_the_validation_gap -->
- When a tool with a withheld name has an invalid approval mode, I see the load error on the App's other tool unless `features.apps = false` marks it off. <!-- test_named_app_validation.py::test_withheld_invalid_tool_marks_all_public_tools_unloadable_unless_apps_are_off -->
- In a disabled App's tool setting error, I see `*` in place of the tool's email address. <!-- test_named_app_validation.py::test_disabled_app_reports_a_malformed_setting_when_its_tool_name_is_withheld -->

### Codex rules files with an unclosed bracket or quote
Tests: [test_unbalanced_rules.py](../tests/see_when_codex_skips_my_settings/test_unbalanced_rules.py)

- When I select a file with an unclosed `prefix_rule(`, I see the file and line. <!-- test_unbalanced_rules.py::test_a_selected_file_with_an_unclosed_rule_names_the_file_and_line_in_every_report -->
- I get no unbalanced-bracket warning for valid multiline rules. <!-- test_unbalanced_rules.py::test_a_selected_file_of_valid_multiline_rules_keeps_only_the_some_lines_item -->
- Closing the rule in `broken.rules` beside `default.rules` clears its warning. <!-- test_unbalanced_rules.py::test_a_broken_file_found_beside_default_rules_is_named_once_and_goes_away_when_fixed -->
- I see `default.rules` and line 3 when an unclosed rule starts there. <!-- test_unbalanced_rules.py::test_a_broken_default_rules_is_named_and_its_valid_neighbor_is_not -->
- For two broken neighbors, I see separate items with their own lines. <!-- test_unbalanced_rules.py::test_two_broken_neighbors_are_each_named_with_their_own_line -->
- For a broken neighbor with a possibly private name, I see the line without the name. <!-- test_unbalanced_rules.py::test_a_neighbor_with_a_name_that_cannot_be_shown_is_reported_without_its_name -->
- When I select a broken file with a possibly private name, I see the error without the name. <!-- test_unbalanced_rules.py::test_a_selected_file_with_a_name_that_cannot_be_shown_is_reported_without_its_name -->
- I see one item counting three files with withheld names broken on line 1. <!-- test_unbalanced_rules.py::test_neighbors_with_withheld_names_broken_on_the_same_line_are_counted_in_one_item -->
- Neighboring files that are links, over 1 MiB, not UTF-8 or pipes aren't checked. <!-- test_unbalanced_rules.py::test_a_neighbor_outside_the_file_limits_is_not_checked -->
- Brackets and quotes in comments or strings trigger no balance warning. <!-- test_unbalanced_rules.py::test_brackets_and_quotes_in_comments_and_strings_do_not_count -->
- I see the line where an unbalanced bracket or quote starts. <!-- test_unbalanced_rules.py::test_the_line_where_an_unbalanced_bracket_or_quote_starts_is_named -->
- The JSON scope says other rules files are checked only for unbalanced brackets and quotes. <!-- test_unbalanced_rules.py::test_the_scope_says_other_rules_files_are_checked_only_for_balance -->

### Codex profile settings that stop Codex loading the file
Tests: [test_profiles.py](../tests/see_when_codex_skips_my_settings/test_profiles.py)

- I see when the old `profile` selector stops loading and how that differs for a `[profiles]` table. <!-- test_profiles.py::test_selector_and_named_tables_report_different_loading_conditions -->
- I see that Codex ignores `profile` in project settings. <!-- test_profiles.py::test_project_file_explains_why_its_selector_can_be_ignored -->
- I see that a separate profile file can override my main config. <!-- test_profiles.py::test_migrated_profile_can_be_inspected_separately_from_the_main_config -->
- With `profile` set, I still see a non-table `profiles` value flagged under "Not checked". <!-- test_profiles.py::test_selector_does_not_hide_a_malformed_profiles_value -->
- When I select two files, I see each profile message under its own file. <!-- test_profiles.py::test_each_snapshot_keeps_its_own_profile_message_and_settings -->

### Quoted `enabled` values on Codex MCP servers
Tests: [test_server_settings.py](../tests/see_when_codex_skips_my_settings/test_server_settings.py)

- For `enabled = "true"`, I see how to turn the server on by removing the quotes. <!-- test_server_settings.py::test_quoted_true_shows_the_unquoted_edit_to_turn_the_server_on -->
- When I change `enabled = "false"` to `false`, I see that server listed as off and the remove-quotes edit only for servers still quoted. <!-- test_server_settings.py::test_fixing_server_switches_one_at_a_time_removes_only_the_completed_edits -->
- For an unreadable `enabled` value, I see both choices, `enabled = false` and `enabled = true`. <!-- test_server_settings.py::test_an_unrecognized_switch_value_offers_both_unquoted_choices -->
- I can locate a quoted `enabled` by server table number when the name is withheld. <!-- test_server_settings.py::test_server_switch_edits_for_private_names_identify_the_table_without_revealing_the_name -->

### Codex MCP server settings that stop Codex loading the file
Tests: [test_server_settings.py](../tests/see_when_codex_skips_my_settings/test_server_settings.py), [test_status.py](../tests/see_when_codex_skips_my_settings/test_status.py)

- When a `command` server sets `http_headers`, I see advice to remove it under Problems in your config file. <!-- test_server_settings.py::test_rejected_server_header_opens_with_the_edit_and_counts_once -->
- When I remove `http_headers` from a `command` server, I see the program launch finding alongside advice to check folders with `/status` when `sandbox_mode` is unset. <!-- test_server_settings.py::test_fixing_only_the_header_keeps_the_folder_question_and_reveals_the_program -->
- Of two files, only the one with rejected `http_headers` is told to fix it first. <!-- test_server_settings.py::test_only_the_file_with_the_rejected_header_gets_the_repair_first_instruction -->
- I see which HTTP header helper setting to remove from a stdio server. <!-- test_status.py::test_stdio_header_helper_names_the_rejected_setting -->
- I see which stdio server Codex rejects for static `http_headers`. <!-- test_status.py::test_static_http_headers_require_an_http_server -->
- I see which HTTP authentication setting Codex rejects on a stdio server. <!-- test_status.py::test_stdio_rejects_http_authentication_settings_by_presence -->
- For `args`, `env`, `env_vars` or `cwd` on an HTTP server, I see one config problem naming the field and its fix under Problems in your config file. <!-- test_status.py::test_http_rejects_stdio_settings_by_presence -->
- I see that a literal `bearer_token` stops loading on stdio or HTTP servers. <!-- test_status.py::test_literal_mcp_bearer_token_is_rejected_on_both_transports -->

### Codex model-provider settings that stop Codex loading the file
Tests: [test_provider_settings.py](../tests/see_when_codex_skips_my_settings/test_provider_settings.py)

- Fixing my provider settings clears one load error naming the provider and fields without their values, leaving credential-command gaps intact. <!-- test_provider_settings.py::test_rejected_provider_settings_are_named_and_controls_keep_only_credential_gaps -->
- In Markdown I see a removal step for each rejected Bedrock field or misplaced AWS table, with private providers identified by table number. <!-- test_provider_settings.py::test_report_names_each_conflict_with_an_edit_and_withholds_private_provider_names -->
- For a rejected pair, Markdown tells me I can remove either setting. <!-- test_provider_settings.py::test_markdown_names_the_rejected_pair_and_offers_to_remove_either_setting -->
- For non-boolean `requires_openai_auth` or `supports_websockets`, I see the field and fix under config problems without private provider names or invalid values. <!-- test_provider_settings.py::test_provider_flags_require_booleans_without_revealing_private_names -->

## [see_when_claude_code_skips_my_settings] I see when Claude Code skips settings in a parent folder.
Issue: https://github.com/chalkbadger/stay-safe/issues/1031
Tests: [tests/see_when_claude_code_skips_my_settings/](../tests/see_when_claude_code_skips_my_settings/)

### Parent folders during discovery
Tests: [test_parent_settings.py](../tests/see_when_claude_code_skips_my_settings/test_parent_settings.py)

- When I scan from my repository, Markdown, the saved page and JSON name the settings files Claude Code skips in the folder above by relative path and point me to `~/.claude/settings.json`. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report -->
- When I scan outside Git, the setup note names settings two folders up. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report -->
- When I scan from a Git subfolder, the setup note names the repository root's shared settings file. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report -->
- When Claude Code uses the repository root's local settings, the scan keeps that copy under Not checked and leaves it out of the setup note. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report -->
- The setup note leaves out settings in my home folder's `.claude`. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report -->
- The report keeps my folder names private. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report -->
- The report leaves the skipped files' contents out. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report -->
- The scan leaves the skipped settings files unopened. <!-- test_parent_settings.py::test_identity_bb87e1_names_unloaded_settings_privately_in_each_report -->
- When the scan can't determine the Git root, it reports the uncertain local settings location under Not checked and leaves parent local copies out of the setup note. <!-- test_parent_settings.py::test_unknown_repository_root_leaves_parent_local_settings_under_the_location_gap -->
- When I set `CLAUDE_CONFIG_DIR` to a parent folder's `.claude`, the scan reads its shared file as user settings and leaves it out of the setup note. <!-- test_parent_settings.py::test_parent_config_directory_supplies_user_settings -->
- When the scan can't check a parent settings path, it names the relative path under Not checked and exits 2. <!-- test_parent_settings.py::test_unreadable_parent_settings_path_is_an_inspection_gap -->

## [share_without_exposing_secrets] My report withholds commands, addresses, tokens and environment values; names need checking before sharing.
Issue: https://github.com/chalkbadger/stay-safe/issues/1
Tests: [tests/share_without_exposing_secrets/](../tests/share_without_exposing_secrets/)

### Private values in Codex project MCP declarations
Tests: [test_codex_project_mcp.py](../tests/share_without_exposing_secrets/test_codex_project_mcp.py)

- Project MCP commands, arguments, addresses and inline credentials stay withheld in Markdown, JSON, SARIF and saved HTML. <!-- test_codex_project_mcp.py::test_project_mcp_setup_withholds_commands_arguments_addresses_and_credentials -->

### Private skill commands
Tests: [test_skill_command_privacy.py](../tests/share_without_exposing_secrets/test_skill_command_privacy.py)

- My skill warning shows the line while withholding the private skill name and command argument. <!-- test_skill_command_privacy.py::test_skill_warning_withholds_command_and_private_name -->

### Hosted MCP server addresses
Tests: [test_remote_mcp_privacy.py](../tests/share_without_exposing_secrets/test_remote_mcp_privacy.py)

- When I scan a URL-based MCP server in Claude Code or Codex, hosts outside the bundled catalog stay withheld in Markdown, JSON, SARIF and the saved page. <!-- test_remote_mcp_privacy.py::test_only_catalog_hosts_and_setting_names_can_appear_in_reports -->
- When I scan a catalog host, Markdown, JSON, SARIF and the saved page withhold the rest of the URL and the header values. <!-- test_remote_mcp_privacy.py::test_only_catalog_hosts_and_setting_names_can_appear_in_reports -->

### Private account values beside Claude Code trust explanations
Tests: [test_workspace_trust.py](../tests/share_without_exposing_secrets/test_workspace_trust.py)

- When I share a scan with a project allow trust note, Markdown, JSON, SARIF and the saved page withhold the project keys and adjacent account values. <!-- test_workspace_trust.py::test_project_allow_trust_explanation_keeps_project_keys_and_account_values_private -->

### Model gateway addresses
Tests: [test_claude_gateway_privacy.py](../tests/share_without_exposing_secrets/test_claude_gateway_privacy.py), [test_codex_gateway_privacy.py](../tests/share_without_exposing_secrets/test_codex_gateway_privacy.py)

- When I scan a public or loopback gateway address in `env`, the warning appears and the address stays out of every report format. <!-- test_claude_gateway_privacy.py::test_public_and_loopback_gateway_addresses_stay_out_of_every_format -->
- When I scan a selected Codex provider with a custom address, the warning appears and the address stays out of every report format. <!-- test_codex_gateway_privacy.py::test_selected_gateway_address_stays_out_of_every_format -->
- When the report withholds the selected Codex provider's name, the Markdown warning refers to its `base_url` without naming the provider. <!-- test_codex_gateway_privacy.py::test_selected_gateway_address_stays_out_of_every_format -->

### Private Codex system network rules
Tests: [test_network_requirements.py](../tests/share_without_exposing_secrets/test_network_requirements.py)

- My domain patterns and unchecked network text stay out of Markdown, JSON, SARIF, HTML and plain text, including inspection gaps. <!-- test_network_requirements.py::test_domain_patterns_and_unchecked_network_text_stay_private -->

### Codex values left out of a shared report
Tests: [test_report.py](../tests/share_without_exposing_secrets/test_report.py), [test_apps_server_transport.py](../tests/share_without_exposing_secrets/test_apps_server_transport.py), [test_header_privacy.py](../tests/share_without_exposing_secrets/test_header_privacy.py), [test_rules_file.py](../tests/share_without_exposing_secrets/test_rules_file.py)

- Commands, addresses, tokens and header values stay out of Markdown, JSON and the saved page. <!-- test_report.py::test_report_excludes_private_values -->
- A server's `environment_id` and `command` stay out of every format. <!-- test_report.py::test_named_environment_and_command_are_withheld_in_all_report_formats -->
- A `command` or `url` on the reserved `codex_apps` server stays out of every format. <!-- test_apps_server_transport.py::test_reserved_server_transport_values_are_withheld_in_each_format -->
- With `--check-header-credentials`, private header names and values stay out of every output. <!-- test_header_privacy.py::test_checked_header_values_and_private_names_stay_out_of_every_cli_output -->
- A multiline approval withholds private words, justification and examples in Markdown, JSON and SARIF, with the same findings as the compact form. <!-- test_rules_file.py::test_multiline_approval_withholds_private_words_and_uses_only_the_pattern_for_risks -->

### Claude Code values left out of a shared report
Tests: [test_claude_sandbox_exceptions.py](../tests/share_without_exposing_secrets/test_claude_sandbox_exceptions.py), [test_claude_report.py](../tests/share_without_exposing_secrets/test_claude_report.py), [test_account_file.py](../tests/share_without_exposing_secrets/test_account_file.py), [test_mcp_package_privacy.py](../tests/share_without_exposing_secrets/test_mcp_package_privacy.py), [test_mcp_read_only_privacy.py](../tests/share_without_exposing_secrets/test_mcp_read_only_privacy.py)

- I can share the terminal, Markdown, JSON, SARIF and saved page without revealing my private Git arguments. <!-- test_claude_report.py::test_narrow_git_arguments_stay_out_of_shared_reports -->
- Commands, domains and environment values stay out of the terminal, Markdown, JSON and saved page. <!-- test_claude_report.py::test_claude_code_report_excludes_private_values -->
- Project hooks' commands, URLs, prompts and matchers stay out of the terminal, Markdown, JSON and saved page. <!-- test_claude_report.py::test_project_program_commands_stay_withheld_in_every_format -->
- The terminal, Markdown, JSON and saved page name malformed hook and sandbox path settings while withholding their values. <!-- test_claude_report.py::test_malformed_hook_and_sandbox_values_stay_out_of_shareable_reports -->
- I keep my account email, user ID and tokens in `~/.claude.json`, including in this and another project's entry beside their `/mcp` toggle lists, and none appear in Markdown, JSON, SARIF or the saved page. <!-- test_account_file.py::test_account_values_in_claude_json_stay_out_of_every_format_and_the_saved_page -->
- When I record trust marks, Markdown, JSON, SARIF and the saved page withhold my project keys and adjacent account values. <!-- test_account_file.py::test_trust_marks_show_without_project_keys_or_adjacent_account_values -->
- When a broad trust mark warns and another mark cannot be checked, Markdown, JSON, SARIF, the saved page and diagnostics withhold the paths and adjacent account data. <!-- test_account_file.py::test_broad_trust_findings_and_unchecked_paths_keep_account_data_private -->
- An MCP server's package and version show, while its other arguments, environment values, paths and URLs stay out of the terminal, Markdown, JSON, SARIF and saved page. <!-- test_mcp_package_privacy.py::test_only_the_package_and_version_appear_in_every_format -->
- An image outside the read-only catalog on another registry appears as a withheld Docker package in Markdown, JSON, SARIF and my saved page. <!-- test_mcp_package_privacy.py::test_images_outside_the_catalog_on_other_registries_stay_withheld -->
- My terminal report, Markdown, JSON, SARIF and saved page omit bare `uvx` filenames with the lowercase suffix `.whl`, `.zip`, `.tar`, `.tar.gz`, `.tgz`, `.tar.bz2`, `.tar.xz`, `.tar.lz`, `.tar.lzma`, `.tbz`, `.txz` or `.tlz`, and package names and tags starting with `sk-`, `ghp_`, `gho_`, `ghs_`, `ghu_`, `github_pat_`, `glpat-`, `xox`, `npm_`, `pypi-`, `AKIA`, `ASIA`, `sk_live_`, `rk_live_` or `AIza`. <!-- test_mcp_package_privacy.py::test_only_the_package_and_version_appear_in_every_format -->
- My terminal, Markdown, JSON, SARIF and saved report show an ordinary scoped npm name and one with `ghp_` after the slash, while withholding that same prefixed name without the scope. <!-- test_mcp_package_privacy.py::test_scoped_npm_names_check_the_prefix_from_the_start_of_the_full_name -->
- When a server has a lookalike package scope, the report keeps its configured credential values and withheld packages private. <!-- test_mcp_package_privacy.py::test_lookalike_scope_warnings_keep_credentials_and_withheld_packages_private -->
- When I share a read-only result, Markdown, JSON, SARIF and the saved page show the cataloged setting's name while withholding unrelated arguments and environment values. <!-- test_mcp_read_only_privacy.py::test_catalog_findings_withhold_other_arguments_names_and_values_in_every_output -->

- Sandbox command patterns and writable directory paths stay out of every report format. <!-- test_claude_sandbox_exceptions.py::test_command_patterns_and_write_paths_stay_out_of_all_formats -->

### Claude Code system policy values left out of a shared report
Tests: [test_claude_managed_settings.py](../tests/share_without_exposing_secrets/test_claude_managed_settings.py), [test_claude_managed_policy_access.py](../tests/share_without_exposing_secrets/test_claude_managed_policy_access.py)

- When I scan my system policy file, private values stay out of the report, the file stays unchanged and the scan opens no additional settings files in my home or system fixture. <!-- test_claude_managed_settings.py::test_system_policy_values_stay_private_and_scan_leaves_the_file_and_cache_alone -->
- When I scan a local profile and drop-ins, private policy values stay out of each report format. <!-- test_claude_managed_settings.py::test_profile_and_drop_in_values_stay_private_in_all_reports -->
- When I scan a local profile and drop-ins, their permission rule patterns stay out of Markdown, plain, HTML, JSON and SARIF. <!-- test_claude_managed_settings.py::test_profile_and_drop_in_values_stay_private_in_all_reports -->
- When I see system policy access warnings, the Markdown, plain, HTML, JSON and SARIF reports withhold account and group names, link targets and private policy values. <!-- test_claude_managed_policy_access.py::test_managed_access_findings_withhold_account_group_link_and_policy_details_in_each_format -->

### Claude Code managed policy values on Windows
Tests: [test_claude_windows_managed_settings.py](../tests/share_without_exposing_secrets/test_claude_windows_managed_settings.py)

- When I scan Windows managed policy, private policy values stay out of each report format. <!-- test_claude_windows_managed_settings.py::test_private_windows_policy_values_stay_out_of_each_format -->

### Claude Code startup config values left out of a shared report
Tests: [test_claude_startup_config.py](../tests/share_without_exposing_secrets/test_claude_startup_config.py)

- My Markdown, JSON and SARIF startup reports withhold account details, private paths and invalid values. <!-- test_claude_startup_config.py::test_startup_reports_withhold_account_fields_paths_hosts_and_malformed_values -->

### Names to check before sharing a report
Tests: [test_report.py](../tests/share_without_exposing_secrets/test_report.py), [test_page.py](../tests/share_without_exposing_secrets/test_page.py), [test_rules_file.py](../tests/share_without_exposing_secrets/test_rules_file.py), [test_mcp_package_privacy.py](../tests/share_without_exposing_secrets/test_mcp_package_privacy.py)

- A server named `acme-merger` shows as written, with a reminder to check names before sharing. <!-- test_report.py::test_names_are_shown_as_written_and_the_report_says_to_check_them -->
- The saved page shows names containing HTML or Markdown links as plain text. <!-- test_page.py::test_names_with_html_characters_are_shown_as_written_not_as_markup -->
- The program names in `harnesses/codex.md` match the list stay-safe uses for saved approvals. <!-- test_rules_file.py::test_shown_program_names_are_the_list_in_the_meanings_document -->
- My Claude Code report asks me to review MCP server package names before sharing. The JSON scope and full scope guide explain how those names are shown and what they can reveal. <!-- test_mcp_package_privacy.py::test_the_before_sharing_reminder_covers_package_names -->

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
