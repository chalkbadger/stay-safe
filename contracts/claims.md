# stay-safe claims

## Contents

### Run a scan

[1](#runs_without_a_coding_agent-i-can-run-stay-safe-without-an-agent-and-get-guidance-if-my-python-is-too-old). Run without an agent and find a compatible Python\
[2](#check_every_installed_agent-i-can-check-my-codex-and-claude-code-settings-in-one-run-or-choose-one-agent-with---agent). Scan Codex and Claude Code together or choose one with `--agent`\
[3](#nothing_in_my_setup_changes-stay-safe-leaves-my-settings-unchanged-it-writes-the-report-to-a-file-only-when-i-use---save). See what changes when you scan or save a report

### Read the report

[1](#overview_lists_findings_first-i-can-scan-the-report-and-reach-each-findings-details). Jump from the overview to a finding\
[2](#see_every_connection_and_setting-i-see-supported-settings-and-saved-approvals-from-my-files-with-defaults-identified). Identify configured settings, saved approvals and defaults\
[3](#each_risk_shows_its_cause-each-warning-identifies-the-setting-and-evidence-behind-it). Find the setting that triggered a warning\
[4](#follow_rule_evidence-i-can-follow-a-finding-to-its-rules-evidence-and-challenges). Follow a rule to its evidence and challenges\
[5](#count_top_level_settings-i-see-how-many-of-each-codex-files-top-level-settings-the-report-interpreted-listed-under-not-checked-or-didnt-recognize). See how much of a Codex file the report interpreted

### Check specific settings

[1](#hooks_that_keep_work_going-i-can-see-which-hooks-can-keep-claude-a-subagent-or-a-teammate-working-and-how-to-remove-each-one). Find and remove hooks that keep Claude, a subagent or a teammate working\
[2](#check_workspace_settings-i-name-my-codex-workspace-and-see-when-my-settings-grant-commands-write-access-to-its-project-settings-directory). Check whether Codex settings let commands write to the project settings directory\
[3](#check_credential_names-i-can-choose-whether-to-reveal-the-common-credential-names-my-command-received). Choose whether to show credential names a command received\
[4](#check_header_credentials-before-i-share-my-codex-settings-i-can-check-which-server-headers-need-my-attention). Review server headers before sharing Codex settings\
[5](#keep_local_settings_local-i-can-tell-whether-git-can-pick-up-my-local-claude-code-settings). Keep local Claude Code settings out of commits\
[6](#check_saved_credentials-i-can-find-a-saved-codex-approval-that-may-contain-a-credential-without-revealing-its-value). Find saved Codex approvals that may contain credentials\
[7](#deny_rules_say_what_they_block-when-a-claude-code-deny-rule-covers-an-allowed-tool-i-see-what-it-blocks-and-which-rule-to-keep). See what a Claude Code deny rule blocks\
[8](#see_which_plugins_my_settings_turn_on-when-i-turn-on-a-plugin-in-my-user-or-project-settings-i-see-which-plugins-are-on-and-which-file-decides). See which Claude Code plugins your settings turn on\
[9](#name_a_plugin_only_when_its_id_is_safe-when-my-settings-turn-on-a-plugin-i-see-its-id-if-it-is-safe-to-show-and-see-that-stay-safe-withheld-it-if-not). Check which plugin names stay-safe shows\
[10](#find_where_my_plugins_are_installed-when-my-settings-turn-on-a-plugin-i-see-whether-stay-safe-found-where-claude-code-installed-it). Check whether stay-safe found where Claude Code installed a plugin\
[11](#use_only_this_projects_plugin_install-when-i-scan-a-project-i-see-stay-safe-use-only-the-plugin-install-that-applies-to-it). Check which plugin install stay-safe uses for a project\
[12](#read_only_the_cached_plugin_copy-when-my-settings-turn-on-a-plugin-i-see-stay-safe-accept-only-an-install-folder-inside-the-claude-code-plugins-cache). Check which plugin install folder stay-safe accepts\
[13](#see_the_hooks_a_plugin_adds-when-my-settings-turn-on-a-plugin-i-see-the-hooks-its-cached-hooks-file-adds). See the hooks a plugin adds\
[14](#unprompted_commands_can_read_credentials-when-claude-code-can-run-shell-commands-without-asking-me-and-the-sandbox-doesnt-contain-them-i-see-that-those-commands-can-read-my-credential-files-and-delete-or-change-files-anywhere-my-account-can-and-which-sandbox-settings-stop-that). See what Claude Code commands can read or change without asking\
[15](#see_which_project_mcp_servers_start-when-my-project-has-mcpjson-i-see-which-mcp-servers-it-sets-up-and-whether-claude-code-asks-before-starting-them). See which MCP servers a project starts and whether Claude Code asks first\
[16](#see_the_mcp_servers_a_plugin_adds-when-my-settings-turn-on-a-plugin-i-see-the-mcp-servers-its-cached-mcpjson-adds). See the MCP servers a plugin adds\
[17](#see_the_monitors_a_plugin_starts-when-my-settings-turn-on-a-plugin-i-see-the-monitors-its-cached-monitors-file-starts). See the monitors a plugin starts\
[18](#see_the_programs_a_plugin_adds-when-my-settings-turn-on-a-plugin-i-see-the-names-in-the-bin-folder-it-adds-to-the-shell-path). See the names a plugin adds to the shell PATH\
[19](#auto_mode_can_stop_programs-i-see-when-claude-code-could-stop-my-other-programs-without-asking-in-auto-mode-and-how-to-block-the-commands). Check whether Claude Code could stop other programs\
[20](#see_when_a_rules_file_cannot_parse-when-a-codex-rules-file-has-an-unbalanced-bracket-or-quote-i-see-which-file-and-line-and-that-codex-may-ignore-every-rules-file). See when a Codex rules file can't parse\
[21](#auto_mode_can_push-i-see-when-auto-mode-lets-claude-code-push-to-my-repository-or-open-pull-requests-without-asking-and-which-ask-rules-bring-the-prompt-back). Check whether Claude Code could push or open pull requests without asking\
[22](#peer_messages_can_run_allow_rules-i-see-when-a-message-from-another-of-my-sessions-can-run-my-bash-or-powershell-allow-rules-without-the-auto-mode-classifier-and-how-to-stop-it). Check whether another session's message can run your allow rules\
[23](#see_what_auto_mode_setup_changed-i-see-where-my-automode-settings-drop-claude-codes-built-in-entries-trust-one-projects-repos-in-every-project-or-have-no-effect). See what your auto mode setup changed\
[24](#settings_pass_credentials_to_commands-when-my-claude-code-settings-put-a-credential-in-env-i-see-that-every-command-claude-runs-gets-it-and-its-value-stays-private). Check whether your Claude Code settings pass credentials to every command\
[25](#auto_mode_can_reach_other_hosts-i-see-when-auto-mode-can-let-a-sandboxed-command-reach-hosts-outside-my-allowed-domains-and-which-setting-stops-it). Check whether auto mode can open hosts outside your sandbox's allowed domains\
[26](#continue_after_usage_limit-i-see-when-claude-code-continues-a-task-on-its-own-after-a-usage-limit-and-how-to-turn-it-off). See when Claude Code continues a task after a usage limit\
[27](#see_which_mcp_tools_run_without_asking-when-my-claude-code-settings-allow-mcp-tools-i-see-which-servers-and-tools-claude-code-can-use-without-asking). See which MCP tools Claude Code can use without asking\
[28](#sandbox_opens_docker_socket-i-see-when-my-sandbox-settings-let-sandboxed-commands-reach-the-docker-socket-and-which-setting-to-change). Check whether sandboxed commands can reach the Docker socket\
[29](#spot_known_worm_hooks-when-my-projects-startup-hook-runs-a-known-worms-command-i-see-which-worm-and-whether-stay-safe-recognized-its-file). Spot a startup hook planted by a known worm
[30](#see_when_the_sandbox_may_not_run-when-i-turn-on-the-claude-code-sandbox-i-see-that-commands-run-unsandboxed-on-a-machine-where-it-cant-start-and-which-setting-makes-claude-code-stop-instead). See whether your commands run unsandboxed where the sandbox can't start
[31](#see_when_hook_output_reaches_claude-when-claude-code-adds-a-command-hooks-output-to-claudes-context-i-see-that-the-hook-can-tell-claude-to-install-or-run-something). See which hooks can tell Claude what to install or run
[32](#push_instructions_need_a_rule-when-my-projects-instruction-files-tell-claude-not-to-push-i-see-that-stay-safe-found-no-setting-that-enforces-it-and-which-ask-rule-would). Check whether a push instruction is enforced
[33](#see_which_credentials_the_sandbox_blocks-when-the-claude-code-sandbox-is-on-i-see-whether-it-keeps-commands-from-reading-ssh-aws-and-env-files-in-my-home-folder-and-when-i-run-stay-safe-in-my-project-env-files-in-this-project-without-the-report-showing-my-paths). See which credential locations the Claude Code sandbox blocks

### Decide what to do next

[1](#findings_say_what_to_do-each-finding-explains-what-is-wrong-and-what-i-can-do). Find the suggested fix for a finding\
[2](#understand_inspection_limits-i-can-tell-what-the-report-establishes-and-what-needs-further-checking). See what still needs checking\
[3](#explain_profile_settings-i-can-tell-when-a-profile-setting-in-my-file-would-stop-codex-from-loading-it-and-when-that-depends-on-how-i-start-codex). Check when a profile setting prevents Codex from loading your file\
[4](#invalid_hook_settings_say_what_to_fix-when-a-hook-setting-is-invalid-i-see-which-field-to-fix-and-no-claim-about-what-that-hook-can-do). Locate the field to fix in an invalid hook\
[5](#fix_codex_server_settings-when-stay-safe-flags-a-codex-servers-enabled-or-http_headers-setting-i-see-what-to-edit). Fix Codex server settings\
[6](#hook_fields_follow_the_docs-when-i-add-an-unknown-field-or-one-meant-for-another-hook-type-i-see-the-same-hook-findings-and-inspection-gaps-except-for-args). Check which hook fields stay-safe ignores\
[7](#find_claude_saved_credentials-i-can-find-the-claude-code-bash-approval-that-may-contain-a-credential-without-revealing-its-value). Locate a possible credential in a Claude Code Bash approval

### Share and verify a report

[1](#share_without_exposing_secrets-my-report-withholds-commands-addresses-tokens-and-environment-values-names-need-checking-before-sharing). See what stays private and which names to review before sharing\
[2](#export_private_sarif-i-can-share-findings-and-inspection-gaps-in-sarif-configuration-names-can-appear-in-the-export-private-input-paths-and-command-details-are-withheld). Export findings and inspection gaps to SARIF\
[3](#anyone_can_recheck_a_report-i-can-identify-the-code-that-made-a-report-and-reproduce-it-from-the-same-files). Reproduce a report from the same code and files\
[4](#find_feedback-i-can-report-a-problem-suggest-an-idea-or-challenge-a-finding-without-sharing-private-files). Report a problem, suggest an idea or challenge a finding

### Follow agent releases

[1](#track_codex_releases-i-can-see-which-new-codex-releases-changed-the-sources-or-configuration-fields-behind-the-report). Find Codex releases that changed the settings or sources behind the report\
[2](#read_codex_release_review-i-can-follow-a-release-review-to-see-which-changes-affect-my-report-and-which-settings-stay-safe-leaves-unchecked). See how a Codex release affects your report and what remains unchecked

### Check open reports

[1](#check_open_cases-i-can-check-which-open-codex-reporting-bugs-still-reproduce). Run the open cases and their controls

### Contribute incidents

[1](#independent_incidents-i-can-add-an-incident-and-cite-it-without-renumbering-when-another-incident-merges-first). Add independent incident reports

## [runs_without_a_coding_agent] I can run stay-safe without an agent and get guidance if my Python is too old.
Issue: https://github.com/chalkbadger/stay-safe/issues/3
Tests: [tests/runs_without_a_coding_agent/](../tests/runs_without_a_coding_agent/)

- When I use the Claude Code Cloud quickstart and it cannot find my checkout or fetch the scanner, I see the message "No scan ran." `test_readme.py::test_cloud_quickstart_distinguishes_stopped_setup_from_scanner_status`
- When I set `permissions.allow` to a number and use the Claude Code Cloud quickstart, I see "It isn't a list" in the report. `test_readme.py::test_cloud_quickstart_distinguishes_stopped_setup_from_scanner_status`
- When I run the Git or ZIP quickstart from my project with Apple's Python 3.9, I see my project's `SessionStart` hook in the report. `test_readme.py::test_git_and_zip_quickstarts_report_the_hook_in_my_project`
- When I run the Git or ZIP quickstart with Apple's Python 3.9, I find no new files in my home folder after the scan. `test_readme.py::test_git_and_zip_quickstarts_report_the_hook_in_my_project`
- When I scan a valid or malformed Codex file on Python 3.9 or 3.10, I get the same JSON report and exit status as on Python 3.11. `test_python_compatibility.py::test_supported_python_reports_valid_and_malformed_codex_files`
- When I start stay-safe with an unsupported Python and `python3.12` is the newest command it recognizes on my path, I see how to rerun my command with `python3.12`. `test_python_entry.py::test_too_old_python_names_the_newest_python_on_the_path_and_exits_1`
- When I start stay-safe with an unsupported Python and it cannot find a command to recommend, I get a link to instructions for selecting or installing a supported Python. `test_python_entry.py::test_too_old_python_without_a_recognized_command_links_setup_and_exits_1`
- When I start stay-safe with an unsupported Python, I get no report and stay-safe exits 1. `test_python_entry.py::test_too_old_python_without_a_recognized_command_links_setup_and_exits_1`
- When I ask pip to install the package for Python 3.8, I see the two error lines the usage guide quotes. `test_package.py::test_pip_prints_the_quoted_error_for_a_python_older_than_the_package_supports`
- When I run the installed package and the checkout on the same Codex settings file, I see the same terminal report. `test_package.py::test_wheel_and_sdist_keep_report_resources_revision_and_safe_current_directory_save`
- When I use `--save` with the installed package, I find `stay-safe-report.html` in the directory where I ran the command. `test_package.py::test_wheel_and_sdist_keep_report_resources_revision_and_safe_current_directory_save`
- When I install the package with the virtual-environment commands in the usage guide, I see my project's `SessionStart` hook in the report. `test_package.py::test_usage_guide_virtual_environment_commands_run_the_installed_scanner`
- When I run the usage guide's full-path command after a pip `--user` install, in a project with its own `stay_safe` folder, I see the installed scanner's report. `test_package.py::test_usage_guide_full_path_command_runs_the_user_install_not_project_code`

## [check_every_installed_agent] I can check my Codex and Claude Code settings in one run or choose one agent with `--agent`.
Issue: https://github.com/chalkbadger/stay-safe/issues/163
Tests: [tests/check_every_installed_agent/](../tests/check_every_installed_agent/)

- When I use the report's example command to check a Claude Code file that sets `apiKeyHelper`, I see that Claude Code can run the configured helper. `test_select_claude_settings.py::test_report_command_finds_the_selected_files_credential_helper`
- When I run `--help`, I see that `--config` reads Codex settings by default and that `--agent claude` selects Claude Code settings. `test_select_claude_settings.py::test_help_explains_agent_selection_and_independent_files`
- When I look up `--config` in the command help, I see that repeating it checks each file independently. `test_select_claude_settings.py::test_help_explains_agent_selection_and_independent_files`
- With only a Claude Code home, an invalid UTF-8 `CODEX_HOME` leaves the default report on Claude Code. `test_codex_home_selection.py::test_non_unicode_override_does_not_select_codex_in_a_claude_only_home`
- I have no Claude Code or Codex folder and a plain run shows one Claude Code report with the project's hook, no gaps and exit 0. `test_project_agent_selection.py::test_a_project_hook_is_reported_without_a_claude_home`
- When I run stay-safe with no agent folders or project settings, I get the default Codex report. `test_project_agent_selection.py::test_without_agent_homes_or_a_project_file_the_codex_fallback_still_runs`
- When I run stay-safe with Codex settings in my home folder and Claude Code settings in my project, I get both reports. `test_project_agent_selection.py::test_without_agent_homes_or_a_project_file_the_codex_fallback_still_runs`
- When I use `--workspace` without `--agent` and have Claude Code settings but no Codex folder, I see the Codex report, which says no Codex config file was found, followed by the Claude Code report, and the command exits 2. `test_project_agent_selection.py::test_workspace_keeps_the_codex_report_beside_claude_code_settings`
- When I set `CODEX_HOME` on Unix to a missing folder with an invalid UTF-8 name, I see findings from the settings and rules files labeled `~/.codex`. `test_codex_home_selection.py::test_non_unicode_override_reads_and_labels_the_default_codex_files`
- When I set `CODEX_HOME` on Unix to an existing folder with an invalid UTF-8 name, I see findings from the settings and rules files labeled `~/.codex`. `test_codex_home_selection.py::test_existing_non_unicode_folder_reads_and_labels_the_default_codex_files`
- A valid UTF-8 override selects the original Unix directory even when Python uses an ASCII filesystem codec. `test_codex_home_selection.py::test_valid_utf8_override_keeps_its_original_filesystem_path`
- Given Windows environment strings, the home lookup selects the default for an unpaired surrogate and the named directory for a valid pair. `test_codex_home_selection.py::test_windows_home_lookup_accepts_paired_surrogates_and_ignores_unpaired_ones`
- When I let stay-safe choose the agent in a project whose only agent settings file is `.claude/settings.local.json`, I get a Claude Code report saying that file was not inspected. `test_agents.py::test_default_run_names_a_project_local_only_file_without_opening_it`
- When I let stay-safe choose the agent in a project whose only agent settings file is `.mcp.json`, I get a Claude Code report that lists the file's server. `test_mcp_json.py::test_default_run_lists_the_server_of_an_mcp_json_only_project`
- When I scan from a Git subfolder on macOS or Linux and both it and the repository root contain `.claude/settings.local.json`, I see both copies listed as unread. `test_local_settings.py::test_subfolder_discovery_names_both_root_and_starting_copies`
- When I scan a linked Git worktree on macOS or Linux and its main checkout contains `.claude/settings.local.json`, I see that the file was left unread. `test_local_settings.py::test_worktree_discovery_reports_the_unread_main_checkout_file_privately`
- When I view the warning about the main checkout in the terminal, Markdown, JSON, SARIF or the saved report, I see "main checkout" in place of my private folder names. `test_local_settings.py::test_worktree_discovery_reports_the_unread_main_checkout_file_privately`
- When I check Claude Code from a Git subfolder on macOS or Linux and the repository's `.git` file points to a missing directory, I see that stay-safe could not check where `.claude/settings.local.json` belongs. `test_local_settings.py::test_uncertain_location_keeps_the_starting_copy_visible`
- When I have `.claude/settings.local.json` in my starting folder on macOS or Linux and Git points to a missing directory, I see my copy listed as unread beside the location warning. `test_local_settings.py::test_uncertain_location_keeps_the_starting_copy_visible`
- When I scan a Git subfolder on macOS or Linux with no agent settings and a `.git` file pointing to a missing directory, I get the default Codex report. `test_local_settings.py::test_an_unresolved_git_marker_alone_keeps_the_default_codex_report`
- When I scan outside Git on macOS or Linux, I see no warning about `.claude/settings.local.json` found only in a parent folder. `test_local_settings.py::test_outside_git_and_home_root_ignore_a_parent_copy`
- When I scan a subfolder on macOS or Linux and my home folder is the Git root, I see no warning about `.claude/settings.local.json` found only above my starting folder. `test_local_settings.py::test_outside_git_and_home_root_ignore_a_parent_copy`
- When I have both Codex and Claude Code settings and run stay-safe without choosing an agent, I see the Codex report followed by the Claude Code report. `test_agents.py::test_default_run_reports_every_installed_agent`
- When I run stay-safe on macOS or Linux with `HOME` unset, with or without `--agent codex --agent claude`, I see the same Codex and Claude Code reports, including the Claude Code bypass finding from my account's home folder, as when `HOME` names that folder. `test_account_home.py::test_an_unset_home_finds_the_claude_settings_in_the_account_home`
- When I set `HOME` to an empty value, I see no Claude Code findings from the settings in my account's home folder. `test_account_home.py::test_an_empty_home_does_not_use_the_account_home`
- When I have Claude Code settings, an account file and plugins but no Codex folder, I get only the Claude Code report. `test_agents.py::test_claude_only_home_keeps_just_its_report_even_with_account_and_extensions`
- When I have Codex settings and point `CLAUDE_CONFIG_DIR` to a missing folder or a file, I see my Codex findings alongside a warning about `$CLAUDE_CONFIG_DIR`. `test_agents.py::test_bad_configured_claude_home_keeps_codex_findings_and_reports_gap`
- When I have Codex settings and stay-safe cannot check `~/.claude`, I see my Codex findings alongside the warning about the Claude Code folder. `test_agents.py::test_inaccessible_claude_directory_keeps_the_other_report`
- When I have no agent folders or project settings, I get the same report with or without `--agent codex`. `test_agents.py::test_neither_home_keeps_codex_defaults_and_any_explicit_claude_gap`
- When I select `.claude.json` or `.credentials.json` with `--config` or `--rules`, I see that stay-safe excluded the account file without opening it. `test_agents.py::test_selected_account_file_never_reaches_the_opener`
- When I run from my home folder with a `.codex` folder, no `.claude` folder and no overrides, I get the same report with or without `--agent codex`. `test_agents.py::test_without_a_claude_folder_the_default_run_is_the_codex_report`
- When I have both agents' settings and choose `--agent claude`, I get only the Claude Code report. `test_agents.py::test_agent_claude_reports_only_claude_code`
- When I set `CLAUDE_CONFIG_DIR` and run `--agent claude`, I see the permission mode from that folder's `settings.json`. `test_agents.py::test_claude_config_dir_selects_the_claude_folder`
- When I choose `--agent claude` with neither a Claude Code home folder nor a project `.claude/settings.json`, I see that no Claude Code files were inspected. `test_agents.py::test_agent_claude_without_its_folder_says_nothing_was_inspected`
- When I select both agents and pass a file with `--config`, I see a message asking me to choose `codex` or `claude`. `test_agents.py::test_selected_files_need_exactly_one_agent_and_rules_need_codex`
- When I use `--rules` with `--agent claude`, I see that `--rules` reads Codex files only. `test_agents.py::test_selected_files_need_exactly_one_agent_and_rules_need_codex`

## [nothing_in_my_setup_changes] stay-safe leaves my settings unchanged. It writes the report to a file only when I use `--save`.
Issue: https://github.com/chalkbadger/stay-safe/issues/1
Tests: [tests/nothing_in_my_setup_changes/](../tests/nothing_in_my_setup_changes/)

- When I scan a Codex settings or rules file with or without `--save`, I find its contents, permissions and modification time unchanged. `test_inspected_setup.py::test_inspection_leaves_inspected_files_unchanged_and_adds_no_files`
- When I run `python3 -B -m stay_safe` without `--save` before saving my first report, I find no files added or changed by the scan. `test_save.py::test_without_save_nothing_is_written_and_with_save_only_the_report_is_added_or_replaced`
- When I scan without `--save` after saving a report, I find my saved `stay-safe-report.html` unchanged. `test_save.py::test_plain_scan_preserves_an_existing_saved_report`
- When I run the checkout with `--save`, I find just one new or replaced file, `stay-safe-report.html` in the checkout folder. `test_save.py::test_without_save_nothing_is_written_and_with_save_only_the_report_is_added_or_replaced`
- When I use `--save` and `stay-safe-report.html` is a symbolic link, I find the report in place of the link and the file it pointed to unchanged. `test_save.py::test_without_save_nothing_is_written_and_with_save_only_the_report_is_added_or_replaced`
- When I use `--save` and stay-safe cannot write the report file, I see "Could not save stay-safe-report.html" and the full report, with no command to open it. `test_save.py::test_when_the_report_cannot_be_written_one_line_says_so_then_the_markdown_report_follows`
- When I read the saved report's HTML, I find no scripts or external resources for my browser to load automatically. `test_page.py::test_saved_page_has_no_script_and_loads_nothing_from_outside_the_file`

## [overview_lists_findings_first] I can scan the report and reach each finding's details.
Issue: https://github.com/chalkbadger/stay-safe/issues/82
Tests: [tests/overview_lists_findings_first/](../tests/overview_lists_findings_first/)

### Claude Code findings

- When my user settings leave `sandbox.enabled` unset or `false` and no project setting turns it on, I see right after the finding count that the Bash sandbox is off, that it won't limit which files a command can change, and that I can set `sandbox.enabled` to `true`, with the same finding count and exit status. `test_claude_sandbox_summary.py::test_count_is_followed_by_the_sandbox_consequence_and_edit`
- When my project turns the sandbox on, gives `sandbox.enabled` an invalid value, can't be read, has a `settings.local.json`, or is my only file and leaves the setting unset, I still get the report and see no sandbox-off sentence. `test_claude_sandbox_summary.py::test_an_override_unknown_or_project_only_omission_does_not_report_sandbox_off`
- When I select several files with `--config`, I see the sandbox-off sentence only with the label of each file that sets `sandbox.enabled` to `false`. `test_claude_sandbox_summary.py::test_selected_files_identify_only_the_snapshot_with_sandbox_explicitly_off`
- When I read Claude Code findings in Markdown or on the saved page, I see the numbering continue from one group to the next. `test_overview.py::test_claude_finding_groups_keep_numbered_lists_in_markdown_and_html`
- When I read the terminal or saved Claude Code report, I see how many hooks can change or approve a matching tool call. `test_terminal.py::test_command_hook_overviews_count_only_hooks_that_can_decide`
- When I scan local Claude Code settings for a credential helper, file suggestions or a status line, I see which settings supply each command and when Claude Code can run it. `test_overview.py::test_claude_command_titles_name_the_source_and_trigger`

### Reading Codex findings

- When I read the Codex Markdown overview, I see each finding listed once in the order explained in the report guide. `test_overview.py::test_every_finding_appears_once_in_policy_order_with_matching_details`
- When I look up a finding number from the Codex terminal overview, I find its details under the same number. `test_overview.py::test_every_finding_appears_once_in_policy_order_with_matching_details`
- When I have Codex findings about network access, credentials or connected tools, I see how many belong to that group. `test_overview.py::test_network_credentials_and_tools_group_uses_topic_and_count`
- When I see the same finding title for different Codex files in Markdown, I see each file's label beside the link to its numbered finding. `test_overview.py::test_two_files_with_the_same_title_keep_their_labels_and_each_link_reaches_its_own_finding`
- When I click a finding's title in the saved Codex overview, I reach the details for the file I chose even if another finding has the same title. `test_overview.py::test_two_files_with_the_same_title_keep_their_labels_and_each_link_reaches_its_own_finding`
- When I get no Codex findings, I see a reminder that a scan with no matches can still miss risks. `test_overview.py::test_no_findings_does_not_imply_safety_or_hide_incomplete_checks`
- When I get no Codex findings but a setting could not be checked, I still see the reason under "Not checked". `test_overview.py::test_no_findings_does_not_imply_safety_or_hide_incomplete_checks`
- When I read the default Codex report in my terminal, I see plain text with the source URLs written out. `test_terminal.py::test_terminal_default_is_plain_with_links_and_private_values_withheld`

### Saved reports for both agents

- When I follow a finding title in a saved report for Codex and Claude Code, I reach the named setting in the section for that agent. `test_overview.py::test_saved_overview_links_reach_each_agents_own_finding_details`

## [see_every_connection_and_setting] I see supported settings and saved approvals from my files, with defaults identified.
Issue: https://github.com/chalkbadger/stay-safe/issues/13
Tests: [tests/see_every_connection_and_setting/](../tests/see_every_connection_and_setting/)

### Codex: Files and defaults

- When I configure a Codex notification command, I see `notify` in the catalog with the command withheld. `test_config.py::test_known_configuration_has_exact_named_catalog_and_risks`
- When I configure a Codex notification command, I see a finding that `notify` can start a program. `test_config.py::test_known_configuration_has_exact_named_catalog_and_risks`
- When I scan two files with different approval policies, I see each policy under its file's label. `test_config.py::test_files_remain_independent_and_identity_preserves_dotted_name`
- When I scan a file with a period in an MCP server's name, I see the whole name quoted in its JSON entry ID. `test_config.py::test_files_remain_independent_and_identity_preserves_dotted_name`
- When I run the saved-scan example, I see the tool-description flag for `team.api` beside its `approve` policy from the second file. `test_saved_scan_example.py::test_published_example_pairs_the_flag_with_the_selected_snapshot`
- When I have no default Codex config file, I see the report open by saying it checked the defaults. `test_defaults.py::test_absent_config_opens_with_the_defaults_even_when_saved_approvals_are_read`
- When I have no default Codex config file, I see which defaults stay-safe checked for command environments and ChatGPT Apps. `test_defaults.py::test_both_formats_report_cited_defaults_and_retained_gaps`
- When I have no default Codex config file, I see that stay-safe could not determine my approval policy or sandbox mode. `test_defaults.py::test_both_formats_report_cited_defaults_and_retained_gaps`
- When I leave approval unset in my file, I see how to keep the inherited policy and when choosing on-request could reduce prompts. `test_plain_gaps.py::test_an_omitted_approval_policy_offers_inheritance_before_the_on_request_edit`
- When I run discovery with no Codex config, I see that I can leave approval and sandbox settings unset or choose read-only before allowing workspace writes. `test_plain_gaps.py::test_absent_settings_say_there_is_no_config_file_when_none_was_found`

### Codex: Apps

- When I set `features.apps = false` and leave `features.connectors` unset, I see my named apps marked off. `test_config.py::test_named_apps_respect_the_apps_switch_in_each_file`
- When I turn Apps off in only one of two files, I still see the app warnings from the file where Apps are on. `test_config.py::test_named_apps_respect_the_apps_switch_in_each_file`
- When I turn apps off in `apps._default`, I see that apps my file doesn't name are off. `test_chatgpt_apps.py::test_chatgpt_apps_connection_says_whether_apps_not_named_can_change_data`
- When I leave unnamed apps enabled, I see whether their access to destructive tools comes from `apps._default` or the Codex default. `test_chatgpt_apps.py::test_chatgpt_apps_connection_says_whether_apps_not_named_can_change_data`
- When I disable `mcp_servers.codex_apps`, I see the ChatGPT Apps connection and its apps marked off in that file. `test_reserved_apps_server.py::test_disabled_reserved_name_turns_off_only_its_own_files_apps`
- When I set approval on the reserved server and on an app, I see the app's policy govern app calls. `test_reserved_apps_server.py::test_reserved_server_approval_comes_from_apps_instead_of_its_tool_settings`
- When I set tool filters on `mcp_servers.codex_apps`, I see a note that Codex sessions ignore that server's filters. `test_reserved_apps_server.py::test_sessions_ignore_tool_filters_only_on_the_reserved_server`
- When I disable `codex_apps` with full access and approval set to `never`, I see a tool approval warning only if another MCP server is enabled. `test_reserved_apps_server.py::test_disabled_reserved_name_does_not_supply_a_full_access_tool_connection`
- When I set an app or tool's approval to `auto`, `prompt`, `writes` or `approve`, I see that mode beside the app or tool. `test_named_app_validation.py::test_app_and_tool_accept_each_codex_approval_mode`

### Codex: Invalid App settings

- I see which named App has an invalid `open_world_enabled` boolean, and I can still review the other App's configured tools. `test_named_app_validation.py::test_invalid_open_world_flag_names_the_app_and_preserves_its_sibling`
- When I write `open_world_enabled = "false"` for an app, I see instructions to remove the quotes in both the error and the fix. `test_named_app_validation.py::test_markdown_explains_how_to_correct_a_quoted_boolean`
- When I quote `open_world_enabled` or `destructive_enabled` on an app or in `apps._default`, I see which setting prevents Codex from loading the file. `test_named_app_validation.py::test_both_flags_reject_the_file_and_preserve_independent_app_settings`
- When I give one app an invalid tool flag, I still see the approval warning for another app with its own policy. `test_named_app_validation.py::test_both_flags_reject_the_file_and_preserve_independent_app_settings`
- When I give a disabled app an invalid tool flag, I see both the error and the reason the app is off. `test_named_app_validation.py::test_invalid_flag_on_a_disabled_app_keeps_the_off_reason_and_only_the_validation_gap`
- I give a named App an invalid tool setting, and both reports name the field and drop the affected App's tool risks while preserving a valid sibling App's configured findings. `test_named_app_validation.py::test_app_tool_load_errors_name_the_field_in_both_formats`
- When I use `0` or `1` to enable an app's tools or an individual tool, I see that Codex can't load the file because the setting isn't a boolean. `test_named_app_validation.py::test_app_and_tool_flags_reject_integer_zero_and_one`
- When I give a tool whose name is withheld an invalid approval mode, I see the load error on the app's other tool. `test_named_app_validation.py::test_withheld_invalid_tool_marks_all_public_tools_unloadable_unless_apps_are_off`
- When I turn Apps off and an app has an invalid tool approval mode, I see its other tool marked off by `features.apps = false`. `test_named_app_validation.py::test_withheld_invalid_tool_marks_all_public_tools_unloadable_unless_apps_are_off`
- When I give `apps._default` an invalid approval mode, I see the error on `apps._default`. `test_named_app_validation.py::test_invalid_default_mode_is_attributed_to_its_declaration_and_an_independent_app_can_override_it`
- When I set a named app's approval to `approve` despite an invalid default, I still see the approval warning for that app. `test_named_app_validation.py::test_invalid_default_mode_is_attributed_to_its_declaration_and_an_independent_app_can_override_it`
- When I give a disabled app's tool an email address as its name and an invalid setting, I see `*` in place of the address in the error. `test_named_app_validation.py::test_disabled_app_reports_a_malformed_setting_when_its_tool_name_is_withheld`
- When I give `apps._default.destructive_enabled` an invalid value, I see the error and a note that access to destructive tools is unknown for unnamed apps. `test_chatgpt_apps.py::test_invalid_template_leaves_apps_not_named_unknown_and_keeps_its_gap`

### Codex: Saved approvals

- When I scan a rules file with several saved approvals, I see a separate entry for each one, identified by its line number. `test_saved_rules.py::test_saved_lines_keep_line_numbers_part_counts_and_broad_labels`
- When I put a folder ending in `.rules` beside my saved approval, I see the approval without an extra-file warning. `test_other_rules_files.py::test_rules_named_directory_adds_no_gap_and_the_saved_approval_stays_visible`
- When I put a file named `.rules` beside my saved approval, I see the approval without an extra-file warning. `test_other_rules_files.py::test_only_a_rules_extension_adds_a_gap`
- When I put `team.rules` beside my saved approval, I see the approval and an extra-file warning. `test_other_rules_files.py::test_only_a_rules_extension_adds_a_gap`
- When I put a symbolic link or a named pipe beside my saved approval, I see the same report as before. `test_other_rules_files.py::test_symlinks_and_pipes_add_no_rules_gap_and_preserve_the_approval`
- When I scan a saved approval and stay-safe can't tell whether a neighboring entry is a file, I see that warning alongside my approval. `test_other_rules_files.py::test_an_uninspectable_sibling_reports_an_incomplete_check_and_preserves_the_approval`

### Codex: Writable folders

- When I configure extra writable folders without passing `--workspace`, I see that the project's `.codex` folder wasn't checked, with the extra folder paths withheld. `test_unlisted_settings.py::test_active_writable_roots_give_a_gap_and_no_entry_or_risk`

### Claude Code: Settings files

- When I select a Claude Code settings file with a JSON syntax error, I see the line where the parser stopped. `test_claude_settings.py::test_unreadable_files_give_a_gap_and_no_entries`
- When I select a symbolic link as my Claude Code settings file, I see that stay-safe couldn't read the settings. `test_claude_settings.py::test_unreadable_files_give_a_gap_and_no_entries`
- When I select a Claude Code settings file that doesn't exist, I see that stay-safe couldn't find it. `test_claude_settings.py::test_unreadable_files_give_a_gap_and_no_entries`
- When I scan a Claude Code file with valid JSON but invalid settings, I still see its file label in the read summary. `test_claude_settings.py::test_read_summary_counts_parsed_files_even_when_all_fields_are_invalid`
- When I scan a project with user settings and `.claude/settings.json`, I see each file counted once. `test_claude_programs.py::test_discovery_reads_the_project_file_in_the_current_folder_once`
- When I scan a project whose `.claude` folder can't be opened, I see that its settings weren't checked. `test_claude_programs.py::test_unreadable_project_folder_is_a_named_gap`

### Claude Code: Permission mode

- When I set a supported Claude Code permission mode, I see the mode I set. `test_claude_settings.py::test_each_permission_mode_is_listed_and_only_bypass_runs_without_asking`
- When I set the permission mode to `auto`, I see that stay-safe didn't assess the classifier's decisions. `test_claude_settings.py::test_each_permission_mode_is_listed_and_only_bypass_runs_without_asking`
- When I omit the Claude Code permission mode, I see why stay-safe can't tell which mode Claude Code will start in. `test_claude_settings.py::test_absent_and_invalid_modes_are_gaps_not_guesses`
- When I set an invalid Claude Code permission mode, I see that the value was withheld. `test_claude_settings.py::test_absent_and_invalid_modes_are_gaps_not_guesses`
- When I set plan mode only in my shared project settings, I see that mode in discovery without a missing-mode warning. `test_claude_settings.py::test_project_mode_resolves_the_missing_mode_only_during_discovery`
- When I leave the permission mode unset in my Claude settings, I see how to set it. `test_claude_settings.py::test_missing_mode_advice_offers_an_edit_when_no_mode_is_set`
- When I run discovery without a user settings file or a project override, I see why the startup mode is unknown and that I can create the user file if I want one. `test_claude_settings.py::test_absent_discovered_user_file_gets_optional_creation_advice`
- When I set a shared project mode and have a project-local settings file, I see the configured mode and a warning that the unread file could override it. `test_claude_settings.py::test_discovery_flags_the_uninspected_project_local_file_above_the_read_mode`

### Claude Code: Permission rules and sandbox

- When I allow Bash commands or web fetches in Claude Code, I see each supported rule by number with its tool name and without the full rule text. `test_claude_settings.py::test_allow_rules_for_shell_commands_and_web_fetches`
- When I write a Bash allow rule with `:*` before the end, such as `Bash(git:* push)`, I see the rule listed without a program name and with a note that Claude Code reads its `:*` as text. `test_claude_settings.py::test_a_bash_rule_names_its_program_only_when_the_rule_can_match_that_program`
- When I write a Bash allow rule that starts with a program name followed by a space or a final `:*`, such as `Bash(git push *)` or `Bash(git:*)`, I see that the rule starts with that program. `test_claude_settings.py::test_a_bash_rule_names_its_program_only_when_the_rule_can_match_that_program`
- When I turn off the sandbox in my Claude Code settings, I see `sandbox.enabled` listed as `false`. `test_claude_settings.py::test_allow_rules_for_shell_commands_and_web_fetches`
- I add Claude Code ask or deny rules and settings stay-safe doesn't read, and see them under "Not checked" without their values. `test_claude_settings.py::test_ask_and_deny_rules_and_uncovered_settings_are_gaps`
- When I give a Claude Code permission list or sandbox setting the wrong type of value, I see which field couldn't be checked. `test_claude_settings.py::test_malformed_permission_lists_and_sandbox_fields_name_the_field`
- When I put a non-text value in a Claude allow list, I see its rule number and the findings for valid rules. `test_claude_settings.py::test_allow_list_reports_non_text_positions_and_keeps_valid_rules`
- When I allow `Read`, `Write` or `Edit` in Claude Code, I see those tools named as examples under "Not checked". `test_claude_settings.py::test_file_tool_allowances_are_named_under_not_checked`
- When I have several malformed rules in a Claude allow list, I see their positions in order and one repair step per affected file. `test_claude_settings.py::test_malformed_allow_rules_have_ordered_positions_and_one_repair_per_file`
- When I turn on sandboxing, I see whether the file sets automatic Bash approval or leaves it to a version-dependent default. `test_claude_settings.py::test_sandbox_approval_is_version_dependent_only_when_enabled_and_unset`
- When I configure only a Claude Code ask rule, I see that its matches weren't checked. `test_claude_settings.py::test_ask_only_rules_name_the_unchecked_list_without_a_finding`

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

- When I set `apiKeyHelper`, I see it in the catalog with the command withheld. `test_claude_api_key_helper.py::test_api_key_helper_is_listed_with_its_command_withheld`
- When I leave `apiKeyHelper` blank or give it a value other than text, I see why stay-safe flagged it. `test_claude_api_key_helper.py::test_malformed_api_key_helper_names_the_setting`
- When I set an AWS, GCP or telemetry helper command, I see the setting in the catalog with the command withheld. `test_claude_cloud_helpers.py::test_each_helper_is_listed_with_its_command_withheld`
- When I leave a helper blank or give it a value other than text, I see which setting needs attention and how to fix it. `test_claude_cloud_helpers.py::test_invalid_helper_value_names_the_setting`
- When I set `fileSuggestion`, I see it in the catalog with the command withheld. `test_claude_file_suggestion.py::test_file_suggestion_is_listed_with_its_command_withheld`
- When I give `fileSuggestion` an invalid command, I see which setting needs attention. `test_claude_file_suggestion.py::test_malformed_file_suggestion_names_the_setting`
- When I set `processWrapper` in my user settings, I see the launcher listed with the command withheld. `test_claude_process_wrapper.py::test_process_wrapper_is_listed_with_its_command_withheld`
- When I set `processWrapper` in my project settings, I see that Claude Code ignores it. `test_claude_process_wrapper.py::test_process_wrapper_is_listed_with_its_command_withheld`
- When I give `processWrapper` a blank command or a value other than text, I see why it needs attention. `test_claude_process_wrapper.py::test_malformed_process_wrapper_names_the_setting`
- When I set `sshHostCommands` in my user settings, I see it listed with the command withheld. `test_claude_ssh_host_commands.py::test_ssh_host_commands_is_listed_with_its_command_withheld`
- When I set `sshHostCommands` in my project settings, I see that Claude Desktop ignores it. `test_claude_ssh_host_commands.py::test_ssh_host_commands_is_listed_with_its_command_withheld`
- When a connection in `sshHostCommands` is missing a required field, I see the connection number and the field to fix. `test_claude_ssh_host_commands.py::test_malformed_ssh_host_commands_names_the_setting`
- When I give two SSH connections the same ID, I see both connection numbers in the warnings. `test_claude_ssh_host_commands.py::test_invalid_and_duplicate_connection_fields_are_reported_by_position`
- When I give an SSH connection an invalid ID or display name, I see its connection number and the field to fix. `test_claude_ssh_host_commands.py::test_invalid_and_duplicate_connection_fields_are_reported_by_position`
- When I set `statusLine`, I see it in the catalog with the command withheld. `test_claude_status_line.py::test_status_line_is_listed_with_its_command_withheld`
- When I give `statusLine` an invalid command, I see which setting needs attention. `test_claude_status_line.py::test_malformed_status_line_names_the_setting`

## [each_risk_shows_its_cause] Each warning identifies the setting and evidence behind it.
Issue: https://github.com/chalkbadger/stay-safe/issues/13
Tests: [tests/each_risk_shows_its_cause/](../tests/each_risk_shows_its_cause/)

### Codex: Rules and incidents

- I see the expected warnings tied to their settings and reported incidents. `test_report.py::test_cli_risks_have_expected_entries_incidents_and_status_in_both_formats`
- I lose an incident citation and see the gap while the findings remain. `test_report.py::test_cli_reports_missing_incident_citation_and_preserves_safe_data`
- In `--format json`, I see `credential_warning` on a saved approval that may hold a credential, `whole_command_note` on one that stores a whole shell command, and `scope_note` on the environment finding when `shell_environment_policy` has fields stay-safe doesn't read, each repeating a sentence of that finding's explanation, as the report guide lists them. `test_json_fields.py::test_each_optional_codex_field_appears_in_json_on_the_finding_it_is_for`

### Codex: Sandbox and approval

- I turn the sandbox off and see that commands could change Codex's own configuration, saved approvals and instructions. `test_conditions.py::test_sandbox_off_explains_changes_to_settings_saved_approvals_and_instructions`
- I change command or sandbox settings and get warnings only when their conditions apply. `test_conditions.py::test_command_prompt_and_filesystem_rules_have_independent_positive_and_negative_cases`
- I combine `danger-full-access` with `on-request` or `never` and see that ordinary commands, or MCP and app tool calls, can run without asking. `test_conditions.py::test_full_access_lets_on_request_commands_and_never_tool_calls_run_without_asking`

### Codex sandbox modes with approvals set to `never` and no permission profile

- When I use `read-only`, I see that sandboxed commands cannot change files. `test_sandbox_overview.py::test_command_overview_explains_what_each_configured_sandbox_allows`
- When I use `workspace-write`, I see that sandboxed commands can change files in my workspace and other writable folders. `test_sandbox_overview.py::test_command_overview_explains_what_each_configured_sandbox_allows`
- When I use `danger-full-access`, I see that ordinary commands can run without asking me and can change files my account can write. `test_sandbox_overview.py::test_command_overview_explains_what_each_configured_sandbox_allows`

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
- When I add ask rules to a file that has an allowance, I see them beside the allowance in the overview, details and JSON. `test_claude_risks.py::test_competing_permission_rules_are_visible_on_each_affected_finding`
- When I use discovery and another Claude settings file has a competing rule, I see that file named beside the allowance it could affect. `test_claude_risks.py::test_discovered_allowance_names_competing_rules_in_the_other_file`
- When I mix valid and malformed entries in an ask or deny list, I still see that a valid rule could override an allowance. `test_claude_risks.py::test_malformed_ask_and_deny_entries_keep_valid_competitors_visible`

### Claude Code: Hooks

- When I remove the reported hook from my cloud checkout, I see its finding disappear while the other project settings and the cloud permission-mode explanation remain. `test_claude_hosted.py::test_cloud_discovery_identifies_the_project_hook_and_its_removal`
- A project's `.claude/settings.json` holds a hook and I see a program finding tied to that file, with the command withheld. `test_claude_program_risks.py::test_project_only_hook_is_reported_from_the_project_file_with_its_command_withheld`
- The same hook in my user settings gives the finding tied to my user file. `test_claude_program_risks.py::test_the_same_hook_in_user_settings_is_tied_to_the_user_file`
- I add a hook on `PreToolUse` and the finding says it can block or change a matching tool call, or approve it. `test_claude_program_risks.py::test_a_hook_that_can_approve_tool_calls_says_so_in_the_finding`
- A project's HTTP hook gives a network finding with advice and its address withheld. `test_claude_program_risks.py::test_an_http_hook_is_a_network_finding_with_its_address_withheld`
- A hook whose `type` is a list or an object is a named gap, and the valid hook beside it is still reported. `test_claude_program_risks.py::test_a_handler_with_a_list_or_object_type_is_a_gap_beside_the_valid_hook`
- A `PreToolUse` command hook with `async` or `asyncRewake` set to `true` gives one program finding that says it runs in the background and can't block, approve or rewrite the call, with no gaps and exit 0. A synchronous one says it can block, change or approve a matching tool call. `test_claude_program_risks.py::test_a_background_pre_tool_use_command_cannot_decide`
- A prompt or agent hook on `PreToolUse` or `PermissionRequest` gives one Claude Code report with no program or network finding, no gaps and exit 0, and the catalog names its kind, event and effect. `test_claude_program_risks.py::test_prompt_and_agent_hooks_on_decision_events_state_their_effect`
- An HTTP hook's finding says when `allowedHttpHookUrls` is set and its match wasn't checked. `test_claude_program_risks.py::test_an_http_hook_names_the_allowlist_it_did_not_check`
- When I have hook 1 in two groups and only the second can decide the call, I see the second group named in the removal instruction. `test_claude_program_risks.py::test_repeated_hook_numbers_name_the_group_that_can_decide`
- With startup and pre-tool command hooks together, I can match the permission explained in the finding to the pre-tool entries by their triggers and edit locations. `test_claude_program_risks.py::test_command_hooks_match_the_permission_explanation_to_triggers_and_edit_locations`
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
- When I set `async` or `asyncRewake` on a hook that never runs, I see only the reason the hook is skipped, with no mention of either field and no claim that it runs in the background. `test_claude_program_risks.py::test_a_skipped_async_hook_is_never_described_as_running_in_the_background`
- When I set `async` on a hook that can run, including one whose `if` rule filters tool calls, I see that it runs in the background. `test_claude_program_risks.py::test_an_eligible_async_hook_is_still_described_as_running_in_the_background`

### Claude Code: Turning hooks on or off

- My user settings define a command hook and set `disableAllHooks` to `true`, and the project sets it to `false`. I see one Claude Code report with one program finding from my user file, no gaps, exit 0 and empty stderr. My user file's `disableAllHooks` is listed as overridden by the project file. `test_claude_program_risks.py::test_a_project_false_reenables_a_user_hook`
- When I define a command hook in my user settings and the project sets `disableAllHooks` to `true`, I see the hook still listed from my user file, marked as turned off by the project file, with no active finding. One gap says `.claude/settings.local.json`, managed settings and `--settings` weren't read and could turn it back on. Exit 2, and stderr has only the closing line `1 thing not checked. See inspection_gaps in the report.` `test_claude_program_risks.py::test_a_project_true_disables_a_user_hook_and_names_unread_overrides`
- The project sets `disableAllHooks` to `"yes"` and my user file sets `true` with a command hook. I see one Claude Code report with the user hook as an active finding from my user file. The only gap is the invalid project value, exit 2. `test_claude_program_risks.py::test_an_invalid_project_flag_is_a_gap_and_the_hooks_still_count`
- When I set `disableAllHooks` to `"yes"` in one of my two settings files and my user file has a command hook, I see that file's invalid-value gap say my hooks are off, naming the project file, only when the project's `true` turned the hook off. `test_claude_program_risks.py::test_an_invalid_user_flag_under_a_project_true_says_the_hooks_are_off`
- Files passed with `--config` keep their own `disableAllHooks`. `test_claude_program_risks.py::test_explicit_files_keep_their_own_disable_flag`
- An MCP tool hook is a gap only while it can run; one that `disableAllHooks` turns off is listed as off. `test_claude_program_risks.py::test_an_mcp_tool_hook_is_a_gap_only_while_it_can_run`
- My user settings turn hooks off and the project turns them back on. Setting `disableAllHooks` to `true` again in my user file leaves the finding in place, because the project file still wins. Changing the project file removes it. `test_claude_program_risks.py::test_turning_hooks_off_in_user_settings_does_not_override_the_project`
- When `disableAllHooks` turns my hooks off, in the hook's own file or from the project file over my user hook, I see each hook still listed with the capabilities shown for it introduced once by "if enabled:", and no hook finding. `test_claude_program_risks.py::test_a_disabled_hook_states_its_effects_only_as_what_it_would_do_if_enabled`
- When hooks are on, I see a synchronous `PreToolUse` command or HTTP hook listed as able to block, change or approve tool calls, matching its finding. `test_claude_program_risks.py::test_a_disabled_hook_states_its_effects_only_as_what_it_would_do_if_enabled`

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

## [follow_rule_evidence] I can follow a finding to its rule's evidence and challenges.
Issue: https://github.com/chalkbadger/stay-safe/issues/100
Tests: [tests/follow_rule_evidence/](../tests/follow_rule_evidence/)

- I find each rule's section with matching setting rows and incident references and valid local targets and GitHub search and form URLs. `test_index.py::test_index_matches_rules_incidents_and_resolvable_links`
- I follow the saved-approval finding and its rule index to the Codex approval and Claude Code credential reports. `test_index.py::test_saved_approval_links_to_both_incident_entries_in_the_report_and_index`
- I see each readable finding's rule linked at the report revision, or plain text when that revision is unknown, and Sources has no separate link to the rule code. `test_index.py::test_readable_rule_links_follow_revision_and_unknown_stays_plain`
- I find the index's search label configured on the challenge form, with the rule ID directed to its required finding field. `test_index.py::test_index_matches_rules_incidents_and_resolvable_links`
- I read what the `network_access` and `commands_without_prompts` citations support, with links to the incidents, rule, and sources the note names. `test_index.py::test_index_matches_rules_incidents_and_resolvable_links`

## [count_top_level_settings] I see how many of each Codex file's top-level settings the report interpreted, listed under Not checked or didn't recognize.
Issue: https://github.com/chalkbadger/stay-safe/issues/313
Tests: [tests/count_top_level_settings/](../tests/count_top_level_settings/)

- When I scan a file with three supported settings and `[features]`, `[plugins."a@b"]` and `[tui]` tables, I see 4 interpreted, 2 under Not checked and 0 not recognized, out of 6 top-level settings. `test_counts.py::test_counts_add_up_to_the_top_level_settings_in_the_file`
- When I add `model` to that file, I see the interpreted count rise by one and the other counts stay the same. `test_counts.py::test_one_more_supported_setting_raises_only_the_interpreted_count`
- When I add an unknown table to that file, I see only the not-recognized count rise by one. `test_counts.py::test_one_unknown_table_raises_only_the_not_recognized_count`
- When I scan an empty file, I see zero counts and no claim that the report covers the whole file. `test_counts.py::test_an_empty_file_reports_zero_counts_without_claiming_full_coverage`
- When I select two files, I see each file's counts under its own label. `test_counts.py::test_each_selected_file_gets_its_own_counts`
- When I give a server table a setting that stops Codex loading my file and no Not checked item names that table, I see it counted as interpreted. `test_counts.py::test_a_table_codex_cannot_load_counts_as_interpreted_when_no_not_checked_item_names_it`
- When I configure a top-level setting that a Not checked item names, such as `projects`, `profile`, `profiles`, `permissions`, `windows`, `otel`, `hooks` or `mcp_servers`, I see it counted under Not checked and not as interpreted or not recognized. `test_counts.py::test_each_setting_a_not_checked_item_names_counts_as_not_checked`
- When the Windows read-limit item names my `[windows]` table, I see `windows` counted under Not checked, with any other `windows` field listed there too. When the item doesn't appear, I see `windows` counted as not recognized. `test_counts.py::test_windows_counts_as_not_checked_only_when_the_windows_read_limit_item_names_it`
- When I choose Markdown, plain or JSON output, I see the same counts, and JSON gives them as numbers. `test_counts.py::test_markdown_plain_and_json_show_the_same_counts`
- When I add an unknown top-level setting with a private name and value, I see it counted without its name or value in Markdown, plain or JSON output. `test_counts.py::test_counting_an_unknown_setting_withholds_its_name_and_value`

## [hooks_that_keep_work_going] I can see which hooks can keep Claude, a subagent or a teammate working, and how to remove each one.
Issue: https://github.com/chalkbadger/stay-safe/issues/292
Tests: [tests/hooks_that_keep_work_going/](../tests/hooks_that_keep_work_going/)

- When I configure a command or HTTP hook on `Stop`, `SubagentStop`, `TeammateIdle`, `TaskCompleted` or `TaskCreated`, I see what it can do on that event, and a `Notification` hook gets no such sentence. `test_claude_hook_effects.py::test_each_event_gets_the_effect_the_pinned_table_gives_it_and_no_other`, `test_claude_hook_effects.py::test_a_stop_command_hook_says_it_can_block_stopping_and_a_notification_one_does_not`
- When I put several command hooks in one `Stop` group, I see the sentence only on the hooks Claude Code waits for, not on `async` or `asyncRewake` hooks. `test_claude_hook_effects.py::test_each_decision_belongs_to_its_own_stop_handler`
- When I configure a prompt or agent hook, I see the sentence on `Stop` and `SubagentStop`, and on `TeammateIdle` for an agent hook or a prompt hook with `continueOnBlock` set to `true`. `test_claude_hook_effects.py::test_prompt_and_agent_hooks_get_the_effect_the_docs_give_their_event`
- When I turn hooks off with `disableAllHooks`, I see no such sentence. `test_claude_hook_effects.py::test_a_disabled_stop_hook_does_not_say_it_can_block_stopping`, `test_claude_hook_effects.py::test_a_disabled_prompt_hook_on_stop_does_not_say_it_can_block_stopping`, `test_claude_hook_effects.py::test_a_disabled_teammate_hook_gets_no_entry`
- When I give such a hook an invalid field, I see no such sentence. `test_claude_hook_effects.py::test_a_hook_with_an_invalid_field_makes_no_effect_claim`, `test_claude_hook_effects.py::test_an_invalid_prompt_or_agent_hook_makes_no_effect_claim`
- When I set `async` or `asyncRewake` to text on one command hook in a group on any of those five events, I see the sentence only on the valid hook beside it. `test_claude_hook_effects.py::test_a_wait_field_set_to_text_makes_no_effect_claim_on_any_of_the_five_events`
- When I configure a `Stop` command hook, I see an entry saying it can keep Claude working and where to delete it. `test_claude_hook_effects.py::test_a_stop_command_hook_gets_its_own_entry_with_the_edit`
- When I configure a prompt or agent hook that can keep a teammate working, I see an entry under its setup line saying so and where to delete it. `test_claude_hook_effects.py::test_the_teammate_sample_shows_each_hook_that_keeps_the_teammate_working`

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

## [check_credential_names] I can choose whether to reveal the common credential names my command received.
Issue: https://github.com/chalkbadger/stay-safe/issues/58
Tests: [tests/check_credential_names/](../tests/check_credential_names/)

- When I reveal matches, I see each recognized name with its service and an action, even if its value cannot be read. `test_environment.py::test_only_names_are_compared_and_each_match_names_the_service`
- When I stop at the recipient notice, I keep the names out of the terminal and conversation. `test_environment.py::test_names_are_withheld_until_the_recipient_notice_and_exact_choice`
- When I check two commands with different variables, I see only the matches each command received. `test_environment.py::test_two_processes_report_only_the_names_each_received`
- When I check an environment with only unlisted names, I see why a zero-match result can miss credentials. `test_environment.py::test_unlisted_names_give_the_limit_of_a_zero_match`
- When I redirect the private check or combine it with report options, I see how to run it separately. `test_environment.py::test_redirected_streams_and_report_options_cannot_reveal_names`
- When I redirect the private check or combine it with report options, I get no report and stay-safe exits 1. `test_environment.py::test_redirected_streams_and_report_options_cannot_reveal_names`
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

## [keep_local_settings_local] I can tell whether Git can pick up my local Claude Code settings.
Issue: https://github.com/chalkbadger/stay-safe/issues/80
Tests: [tests/keep_local_settings_local/](../tests/keep_local_settings_local/)

- When I stage my local settings and then ignore them, I see how to stop tracking the file and keep my copy. `test_git_status.py::test_ignore_before_staging_and_ignore_after_staging`
- When I add an effective ignore rule before staging my local settings, I see that no further change is needed. `test_git_status.py::test_ignore_before_staging_and_ignore_after_staging`
- When I override a global ignore rule in my repository, I see the result of the rule Git applies. `test_git_status.py::test_global_repository_and_nearer_rules_follow_git`
- When I keep different copies in the starting folder and repository root, I see the Git status of each copy. `test_git_status.py::test_separate_starting_folder_and_repository_root`
- When I stage my local settings in a linked worktree, I see that only the linked copy is tracked. `test_git_status.py::test_linked_and_main_checkouts_have_separate_indexes`
- When I scan with an unreadable index or ignore file, I see which local Git check answers the remaining question. `test_git_status.py::test_unknown_index_and_ignore_information_give_read_only_checks`
- When I follow the suggested ignore edit after a nearer rule allowed the file, I see that Git now ignores my copy. `test_git_status.py::test_recommended_rule_wins_over_an_existing_nearer_negation`
- When I set Git's ignore file to the local settings themselves, I see a local Git check without exposing or changing my settings. `test_git_status.py::test_ordinary_reports_leave_settings_unopened_and_the_repository_unchanged`
- When I ignore `**/.claude/settings.local.json`, I see that the rule covers both root and nested copies. `test_git_status.py::test_leading_globstar_covers_root_and_nested_files_until_a_nearer_rule_wins`
- When I keep an ignore file only in the index with the skip-worktree flag, I see a Git check for the ignore rule. `test_git_status.py::test_absent_skip_worktree_ignore_file_leaves_the_ignore_result_unknown`
- When I scan with an invalid Git configuration, I see that stay-safe could not check how Git handles my file. `test_git_status.py::test_malformed_unrelated_git_setting_withholds_both_assurances_until_repaired`
- When I use a Git setting value that stay-safe cannot interpret, I see that my Git configuration needs checking. `test_git_status.py::test_worktree_config_and_invalid_core_options_do_not_promise_the_wrong_git_status`
- When I follow the suggested Git checks, I can check this copy without starting my configured filesystem monitor. `test_git_status.py::test_printed_status_checks_run_with_the_configured_filesystem_monitor_disabled`

## [check_saved_credentials] I can find a saved Codex approval that may contain a credential without revealing its value.
Issue: https://github.com/chalkbadger/stay-safe/issues/79
Tests: [tests/check_saved_credentials/](../tests/check_saved_credentials/)

- When I read a flagged approval in a complete or incomplete rules file, I see its line and possible credential first, followed by what can override the approval. `test_saved_credentials.py::test_credential_headline_comes_first_and_keeps_qualifications_in_each_report`
- When I scan saved approvals containing literal credentials beside variable references and an unchecked line, I see the credential warning on the literal value's line. `test_saved_credentials.py::test_only_rules_with_a_literal_credential_are_flagged_on_their_own_lines`
- When I save a MySQL or curl password option, I see the warning on the line that carries the password value. `test_saved_credentials.py::test_mysql_and_curl_password_options_require_a_literal_in_the_right_command`
- When I scan similarly named options, assignments and headers, I see the saved approvals without a credential warning. `test_saved_credentials.py::test_nearby_words_are_not_treated_as_literal_credentials`
- When I select a rules file or let stay-safe find it, I see the flagged line in each report without its private command or value. `test_saved_credentials.py::test_reports_identify_the_matching_line_without_disclosing_its_command_or_value`
- When I save a `git grep` or `grep` search pattern, or a `curl` user agent, that is an option name such as `--password` or `-u`, I see no credential warning for that line. `test_saved_credentials.py::test_an_option_name_given_as_another_options_value_is_not_a_password`
- When I change the saved password to a variable reference, I still see the ordinary approval with no credential warning or assurance that the file is secret-free. `test_saved_credentials.py::test_unrecognized_values_leave_the_ordinary_saved_approval_visible`
- When I scan a saved approval that stores a whole shell command in a complete or incomplete rules file, such as `["/bin/bash", "-lc", "<command>"]`, I see that any token or password typed in it is in the file in plain text, and a step to delete that line and rotate the secret; a prefix approval such as `["git", "status"]` gets neither, and the command's words stay out of every report. `test_saved_credentials.py::test_a_saved_whole_shell_command_says_secrets_in_it_are_in_the_file_and_how_to_remove_them`
- When my saved approval is exactly `bash`, `sh` or `zsh` (with or without a path), then `-c` or `-lc`, then one non-blank command string, I see the whole-command note; other shells, flags or word counts get no note, and a whole command holding a recognized credential gets only the credential warning. `test_saved_credentials.py::test_only_a_shell_with_c_or_lc_and_one_command_string_counts_as_a_whole_shell_command`
- When my saved whole shell command's string is empty or only spaces, such as `["bash", "-c", ""]`, I see the ordinary saved approval with no whole-command note or step to delete the line and rotate a secret, in Markdown or JSON. `test_saved_credentials.py::test_an_empty_or_spaces_only_command_string_gets_no_whole_command_note`

## [deny_rules_say_what_they_block] When a Claude Code deny rule covers an allowed tool, I see what it blocks and which rule to keep.
Issue: https://github.com/chalkbadger/stay-safe/issues/387
Tests: [tests/deny_rules_say_what_they_block/](../tests/deny_rules_say_what_they_block/)

### Claude Code: Deny rules

- When I deny `Bash` or `Bash(*)` in a file that allows Bash commands, I see that the file blocks Claude Code from using Bash. `test_claude_deny.py::test_a_whole_tool_bash_deny_leads_the_allowance_finding_with_the_block`
- When I deny `Bash` or `Bash(*)` in a file that allows Bash commands, I see that I can remove the allow rule without lifting the block. `test_claude_deny.py::test_a_whole_tool_bash_deny_leads_the_allowance_finding_with_the_block`
- When I also have an ask rule for Bash, I see that a whole-tool deny blocks Bash before it can ask for approval. `test_claude_deny.py::test_a_same_file_ask_does_not_offer_approval_for_blocked_bash`
- When I block Bash and my allowance has a non-final `:*`, I still see how to correct the literal pattern. `test_claude_deny.py::test_a_whole_bash_deny_keeps_the_literal_colon_explanation_and_pattern_edit`
- When I deny WebFetch with an unsupported specifier, I see that stay-safe could not check that rule. `test_claude_deny.py::test_only_recognized_webfetch_deny_specifiers_are_called_blocks`
- When I remove the allow rule and keep the `Bash` deny rule, I still see that the file blocks Claude Code from using Bash. `test_claude_deny.py::test_removing_the_allowance_keeps_the_block_without_a_gap`
- When I remove the allow rule and keep the `Bash` deny rule, I see nothing under "Not checked". `test_claude_deny.py::test_removing_the_allowance_keeps_the_block_without_a_gap`
- When I deny some commands beside a broad Bash allowance, I see which deny rule limits that allowance. `test_claude_deny.py::test_a_scoped_bash_deny_names_its_position_and_what_the_allowance_still_covers`
- When I deny Bash with empty or space-padded wildcard parentheses, I see that the deny rule's scope could not be determined. `test_claude_deny.py::test_empty_or_padded_bash_denies_leave_command_coverage_unchecked`
- When I put the same narrow Bash or WebFetch rule in both lists, I see which deny rule to check before relying on the allowance. `test_claude_deny.py::test_scoped_deny_advice_leaves_narrow_allowance_overlap_unchecked`
- When I put the same scoped rule in both lists, I see that its matches were not checked. `test_claude_deny.py::test_scoped_rules_do_not_promise_that_other_calls_are_allowed`
- When I block WebFetch and allow its domain wildcard, I still see that from v2.1.186 the wildcard adds every host to the sandbox network allowlist. `test_claude_deny.py::test_a_tool_wide_webfetch_deny_preserves_the_wildcard_sandbox_warning`
- When I change permission mode in a file that denies Bash, I see that the whole-tool deny still blocks sandboxed commands. `test_claude_deny.py::test_changing_permission_mode_leaves_the_same_file_whole_bash_deny_in_place`
- When my project file denies `Bash` or `Bash(*)` as its second rule and my user file selects bypass mode with sandbox auto-approval, the mode-change advice names rule 2 in `.claude/settings.json` and does not say sandboxed Bash commands can still run without a prompt. My user file's Bash allowance keeps its own finding, which still applies outside this project. `test_claude_deny.py::test_a_project_bash_deny_blocks_the_mode_advice_and_leaves_the_user_allowance`
- When I allow Bash in a project file and deny it in my user file, I see the user rule that blocks it and that it is the rule to keep. `test_claude_deny.py::test_a_user_bash_deny_blocks_a_project_allowance`
- When I deny only some Bash commands or another tool in the other file, I still see the sandbox auto-approval warning. `test_claude_deny.py::test_without_a_project_whole_bash_deny_the_sandbox_warning_stays`
- When one of my discovered files denies `Bash` and the other allows every WebFetch domain, I still see that the wildcard adds every host to the sandbox network allowlist. `test_claude_deny.py::test_a_bash_deny_in_the_other_file_leaves_a_webfetch_allowance_unchanged`
- When I have an invalid `sandbox` setting in one discovered file and a whole-tool Bash deny in the other, I see which field to correct and that the deny rule keeps Bash blocked if it applies. `test_claude_deny.py::test_an_invalid_sandbox_keeps_the_other_files_bash_deny_visible`
- When I deny Bash in a file whose `sandbox` or `sandbox.enabled` value is invalid, I see the result left uncertain, even when the other file's value is also invalid. `test_claude_deny.py::test_a_deny_in_the_file_with_the_invalid_sandbox_leaves_the_result_uncertain`
- When I select two files separately, I see that a Bash deny in one file leaves the other's mode-change advice unchanged. `test_claude_deny.py::test_a_whole_bash_deny_in_one_selected_snapshot_does_not_change_another_mode_finding`
- When I block Bash in a file that requests sandbox auto-approval, I see the same edit to keep the block in Markdown and JSON. `test_claude_deny.py::test_a_whole_bash_deny_takes_precedence_over_sandbox_approval_advice`
- When I deny `WebFetch` or another tool in a file that allows every Bash command, I see the Bash finding without a deny note. `test_claude_deny.py::test_a_deny_rule_for_another_tool_leaves_the_bash_allowance_unchanged`
- When I deny `WebFetch` in a file that allows WebFetch, I see that the file blocks Claude Code from using WebFetch. `test_claude_deny.py::test_a_deny_rule_for_another_tool_leaves_the_bash_allowance_unchanged`
- When I deny `Bash` in a file whose Bash allow rule may contain a credential, I still see the credential warning on that rule. `test_claude_deny.py::test_a_possible_credential_stays_named_when_bash_is_blocked`

## [see_which_plugins_my_settings_turn_on] When I turn on a plugin in my user or project settings, I see which plugins are on and which file decides.
Issue: https://github.com/chalkbadger/stay-safe/issues/541
Tests: [tests/see_which_plugins_my_settings_turn_on/](../tests/see_which_plugins_my_settings_turn_on/)

### Claude Code: enabled plugins

- When I turn on a plugin in my user settings, I see one catalog entry marked `on`. `test_enabled_plugins.py::test_a_turned_on_plugin_is_an_entry_with_one_gap_and_its_id_stays_out_of_every_format`
- When I turn a plugin off, I see one entry for it and no gap. `test_enabled_plugins.py::test_a_turned_off_plugin_is_an_entry_with_no_gap`
- When I set a plugin in both my project settings and my user settings, I see the project value decide, whichever way it points, and the user entry marked as overridden. `test_enabled_plugins.py::test_the_project_file_decides_whichever_way_it_points`
- When I set a plugin in one file and the other file doesn't mention it, I see each file's own value. `test_enabled_plugins.py::test_a_file_that_does_not_mention_a_plugin_leaves_the_other_files_value`
- When I select two settings files with `--config`, I see each file's plugin value on its own, with no override. `test_enabled_plugins.py::test_explicit_files_are_independent_snapshots`
- When I set a plugin to a value that isn't `true` or `false`, I see an inspection gap that names its position and how to fix it, and stay-safe doesn't treat the value as the default. `test_enabled_plugins.py::test_a_value_that_is_not_true_or_false_names_the_entry_and_is_never_the_default`
- When I set `enabledPlugins` to something that isn't an object, I see one inspection gap that names the field. `test_enabled_plugins.py::test_enabled_plugins_that_is_not_an_object_is_one_gap`
- When I set `enabledPlugins`, I don't see it listed among the settings stay-safe didn't evaluate. `test_enabled_plugins.py::test_enabled_plugins_is_no_longer_listed_as_outside_reader_coverage`
- When I don't set `enabledPlugins`, I see no plugin entry and no plugin gap. `test_enabled_plugins.py::test_no_enabled_plugins_setting_adds_no_entry_and_no_gap`

## [name_a_plugin_only_when_its_id_is_safe] When my settings turn on a plugin, I see its ID if it is safe to show and see that stay-safe withheld it if not.
Issue: https://github.com/chalkbadger/stay-safe/issues/546
Tests: [tests/name_a_plugin_only_when_its_id_is_safe/](../tests/name_a_plugin_only_when_its_id_is_safe/)

### Claude Code: plugin names

- When I turn on a plugin whose ID has one `@` and only letters, digits, `.`, `_` and `-` (up to 100 characters), I see the ID in the terminal report and the JSON catalog. `test_plugin_names.py::test_a_safe_plugin_id_is_shown_in_the_terminal_and_json`
- When I turn on a plugin whose ID breaks that rule, I see "a plugin whose name stay-safe withholds" and none of the ID in the terminal report, JSON or SARIF. `test_plugin_names.py::test_each_unsafe_plugin_id_is_withheld_in_every_format`
- When I save the report as a page, I see a safe ID and no part of an unsafe one. `test_plugin_names.py::test_the_saved_page_shows_a_safe_id_and_withholds_an_unsafe_one`
- When I turn on a safe plugin beside an unsafe one, I see only the safe ID in every format. `test_plugin_names.py::test_the_marker_in_a_plugin_id_stays_out_even_beside_a_valid_one`
- When I set a plugin to a value that isn't `true` or `false`, I see its position and no part of its ID. `test_plugin_names.py::test_an_invalid_value_still_names_only_the_position`
- When I read the Claude Code report, I see a reminder to review plugin and marketplace names before I share it. `test_plugin_names.py::test_the_sharing_reminder_covers_plugin_and_marketplace_names_in_markdown_and_json`

## [find_where_my_plugins_are_installed] When my settings turn on a plugin, I see whether stay-safe found where Claude Code installed it.
Issue: https://github.com/chalkbadger/stay-safe/issues/542
Tests: [tests/find_where_my_plugins_are_installed/](../tests/find_where_my_plugins_are_installed/)

### Claude Code: plugin install record

- When I turn on a plugin and `plugins/installed_plugins.json` is a valid install record whose install folder is inside the plugins cache, I see no new gap and none of its install paths. `test_install_record.py::test_a_valid_record_adds_no_gap_and_keeps_every_private_path_out`
- When I turn on a plugin and the install record is missing, not valid JSON, or doesn't have the expected shape, I see one gap that names the file, says the plugins' hooks stay unchecked and says how to repair it. `test_install_record.py::test_each_way_the_record_can_fail_gives_exactly_one_gap`
- When I turn on a plugin and the install record is larger than 1 MiB, I see one gap and stay-safe doesn't read the file. `test_install_record.py::test_a_record_larger_than_one_mebibyte_is_not_read`
- When I turn on a plugin and the install record is a folder or a file my user can't read, I see one gap that says stay-safe couldn't read it. `test_install_record.py::test_an_unreadable_record_and_a_folder_in_its_place_give_one_gap`
- When I turn on a plugin and the install record is a symbolic link, I see one gap and stay-safe never opens the link or reads its target. `test_install_record.py::test_a_symlinked_record_is_never_opened_and_its_target_is_never_read`
- When I turn on plugins and some entries in the install record have the wrong shape, I see one gap that counts them, and stay-safe keeps the plugins with valid records. `test_install_record.py::test_a_plugin_with_a_bad_record_is_one_gap_and_the_other_plugins_still_count`
- When I turn on a plugin and a record in its list is missing `scope` or `installPath`, I see one gap for that entry. `test_install_record.py::test_a_record_with_a_wrong_shape_inside_a_list_is_one_bad_entry`
- When I turn on a plugin whose records include a project record for this folder, with its install folder inside the plugins cache, and a local record for another, I see no gap. `test_install_record.py::test_a_project_record_with_a_project_path_is_valid`
- When I turn on no plugin, or a project file turns every plugin off, I see no install record gap and stay-safe never opens the file. `test_install_record.py::test_no_plugin_turned_on_means_the_record_is_never_opened_and_adds_no_gap`
- When I turn on a plugin in a project file, I see the install record checked. `test_install_record.py::test_a_project_file_that_turns_a_plugin_on_triggers_the_read`
- When I set `CLAUDE_CONFIG_DIR`, I see stay-safe read the install record in that folder and name it as `$CLAUDE_CONFIG_DIR`. `test_install_record.py::test_claude_config_dir_chooses_the_folder_and_the_label`
- When I set `CLAUDE_CODE_PLUGIN_CACHE_DIR`, I see one gap, and stay-safe opens nothing under that folder. `test_install_record.py::test_a_plugin_cache_folder_gives_one_gap_and_nothing_under_it_is_opened`
- When I select a settings file with `--config`, or scan a cloud checkout, whose settings turn a plugin on, I see one gap that says stay-safe skips plugin file discovery in this run. `test_install_record.py::test_a_cloud_run_with_a_plugin_on_gives_one_skipped_discovery_gap`, `test_install_record.py::test_explicit_config_files_with_a_plugin_on_give_one_skipped_discovery_gap`

## [use_only_this_projects_plugin_install] When I scan a project, I see stay-safe use only the plugin install that applies to it.
Issue: https://github.com/chalkbadger/stay-safe/issues/543
Tests: [tests/use_only_this_projects_plugin_install/](../tests/use_only_this_projects_plugin_install/)

### Claude Code: plugin install for this project

- When I scan one of two projects that each have a project or local install record, I see stay-safe use that project's record. `test_project_record.py::test_scanning_project_b_uses_project_bs_record`
- When I scan a project and no record applies to it, I see a gap saying stay-safe found no install for this project. `test_project_record.py::test_only_another_projects_record_gives_a_gap_and_uses_nothing`
- When I turn on a plugin that the install record doesn't list, I see a gap saying stay-safe found no install for this project. `test_project_record.py::test_a_plugin_missing_from_the_record_gives_a_gap`
- When I turn on two plugins with withheld names and neither has an install here, I see that gap once. `test_project_record.py::test_two_withheld_plugins_without_an_install_give_one_gap`
- When I install a plugin with scope `user`, I see stay-safe use that record in every project. `test_project_record.py::test_a_user_record_applies_in_every_project`
- When I scan a project that more than one record applies to, I see a gap saying stay-safe can't tell which copy Claude Code loads. `test_project_record.py::test_two_applicable_records_give_a_gap_and_use_neither`
- When I scan a project whose record path ends in a slash, I see stay-safe use that record. `test_project_record.py::test_a_trailing_slash_does_not_stop_a_match`
- When I scan a project through a symbolic link, I see stay-safe match records against the real folder path and follow no link in a record. `test_project_record.py::test_a_symlinked_project_folder_matches_only_the_real_path`
- When I have a record with a scope stay-safe can't match to a project, I see one gap that describes the scope, and stay-safe uses none of that plugin's records. `test_project_record.py::test_a_record_stay_safe_cannot_place_gives_one_gap_that_names_the_scope`
- When I scan from a folder that no longer exists, I see no project record matched to it. `test_project_record.py::test_an_unavailable_current_folder_matches_no_project_record`
- When I turn on a plugin whose install record entry has the wrong shape, I see only the gap about that entry. `test_project_record.py::test_a_plugin_with_a_bad_entry_gets_only_the_bad_entry_gap`
- When I scan a project that has an install gap, I see exit status 2 and no project path or install path in any report format. `test_project_record.py::test_a_scan_with_a_gap_exits_incomplete_and_no_format_shows_a_project_path`

## [read_only_the_cached_plugin_copy] When my settings turn on a plugin, I see stay-safe accept only an install folder inside the Claude Code plugins cache.
Issue: https://github.com/chalkbadger/stay-safe/issues/544
Tests: [tests/read_only_the_cached_plugin_copy/](../tests/read_only_the_cached_plugin_copy/)

### Claude Code: cached plugin copy

- When I turn on a plugin installed inside the plugins cache, I see no gap about its folder. `test_cached_copy.py::test_a_folder_inside_the_cache_is_accepted`
- When I turn on a plugin whose install folder is outside the cache, missing, not a folder or reached through `..` or a symbolic link, I see one gap and stay-safe uses nothing from it. `test_cached_copy.py::test_a_folder_outside_the_cache_gives_one_gap_and_is_not_used`
- When I turn on a plugin and the plugins folder or the cache folder itself is a symbolic link, I see one gap and stay-safe uses nothing from it. `test_cached_copy.py::test_a_symlinked_cache_folder_is_not_used`
- When I turn on a plugin from a marketplace that my user or project settings add from a folder or file, I see one gap that says Claude Code may load it from there, even when the other settings file doesn't mention that marketplace. `test_cached_copy.py::test_a_marketplace_added_from_a_folder_or_file_gives_one_gap`
- When I turn on a plugin whose marketplace my settings add with a source stay-safe doesn't recognise, or in another shape, I see one gap for that plugin and stay-safe uses nothing from its folder. `test_cached_copy.py::test_an_unrecognised_marketplace_source_gives_one_gap`
- When I turn on a plugin whose ID ends in `@synced`, `@inline` or `@skills-dir`, I see one gap that says stay-safe didn't read it. `test_cached_copy.py::test_an_id_that_is_not_a_marketplace_install_gives_one_gap`
- When I view any report format, I see no path from inside my plugins folder. `test_cached_copy.py::test_no_format_shows_a_path_from_the_plugins_folder`

## [see_the_hooks_a_plugin_adds] When my settings turn on a plugin, I see the hooks its cached hooks file adds.
Issue: https://github.com/chalkbadger/stay-safe/issues/545
Tests: [tests/see_the_hooks_a_plugin_adds/](../tests/see_the_hooks_a_plugin_adds/)

### Claude Code: plugin hooks file

- When I put the same hooks in a plugin and in my user settings, I see the same entries, and each finding has the same rule, setting and evidence. `test_plugin_hooks.py::test_each_hook_kind_gives_the_same_entries_and_findings_as_in_user_settings`
- When I turn on a plugin with a command hook, I see a finding that names the cached hooks file and not the command. `test_plugin_hooks.py::test_a_plugin_command_hook_is_a_finding_that_names_the_cached_file_and_withholds_the_command`
- When I turn on a plugin whose hooks file has a command, a matcher, a web address and prompts, I see its cached hooks file named in the terminal report, Markdown, JSON, SARIF and the saved page, and none of those values, its install folder or my home folder, which holds my user name. `test_plugin_hooks.py::test_no_hook_value_install_folder_or_home_folder_reaches_any_format_or_the_saved_page`
- When I turn on a plugin with no hooks file, I see no finding and no gap for it. `test_plugin_hooks.py::test_a_missing_hooks_file_gives_no_finding_and_no_gap`
- When I turn on a plugin whose hooks file is invalid, too large or has no `hooks` key, I see one gap that says so. `test_plugin_hooks.py::test_each_unusable_hooks_file_gives_one_gap`
- When I turn on a plugin whose hooks file or folder is a symbolic link, I see one gap and stay-safe reads nothing through the link. `test_plugin_hooks.py::test_a_symlinked_hooks_file_or_folder_is_not_read`
- When I turn on a plugin whose `hooks` or `.claude-plugin` is a regular file or a named pipe, I see one gap, stay-safe reads nothing from it, and the scan finishes. `test_plugin_folders.py::test_a_regular_file_or_named_pipe_in_place_of_the_hooks_or_manifest_folder_gives_one_gap`
- When I turn on a plugin whose manifest file or folder is a symbolic link, I see one gap and stay-safe reads nothing through the link. `test_plugin_hooks.py::test_a_symlinked_manifest_file_or_folder_is_not_read`
- When I turn on a plugin whose manifest declares hooks or whose hooks file has `modules`, I see a gap for what stay-safe didn't read. A manifest `hooks` value of exactly `./hooks/hooks.json` names the file stay-safe already read and gives no gap. `test_plugin_hooks.py::test_manifest_hooks_and_modules_each_give_one_gap`
- When I turn on a plugin with an invalid hook event, I see the same gap as for that event in my settings. `test_plugin_hooks.py::test_an_invalid_event_gives_the_same_gap_as_in_settings`
- When my settings limit HTTP hook addresses and a plugin has an HTTP hook, its finding says the address match wasn't checked, as for a settings hook. `test_plugin_hooks.py::test_the_http_address_limit_applies_to_plugin_hooks`
- When a plugin's hooks file has an invalid event, the Markdown gap names that plugin's hooks file. `test_plugin_hooks.py::test_a_plugin_hooks_gap_names_the_plugin_in_markdown`
- When a plugin's ID is withheld, its hook finding, gaps and setup label say "a plugin whose name stay-safe withholds" and never show the ID. `test_plugin_hooks.py::test_a_withheld_plugin_id_stays_out_of_hook_text`
- When my project sets `disableAllHooks` to `false` over my user setting of `true`, I see the plugin hook's finding return. `test_plugin_switch.py::test_disable_all_hooks_decides_whether_plugin_hooks_are_active`
- When my user file turns a plugin on and my project file sets it to `false`, I see none of its hooks; when my user file sets it to `false` and my project file to `true`, I see its hook finding, in both JSON and Markdown. `test_plugin_switch.py::test_the_plugin_switch_in_the_project_file_decides_whether_hooks_are_read`
- When I set `disableAllHooks` to a value that isn't `true` or `false`, I see a gap naming `disableAllHooks` in that file and the plugin's hook finding still shown. `test_plugin_switch.py::test_an_invalid_disable_all_hooks_is_named_and_leaves_plugin_hooks_active`
- When `disableAllHooks` turns off a plugin's JavaScript modules, I see where to check for overrides. `test_plugin_switch.py::test_disable_all_hooks_turns_off_a_hooks_module`
- When my project's `.claude/settings.json` turns a plugin on, I see that Claude Code can run its hooks in a `claude -p` run without asking me to trust the folder. When only my user file turns it on, I don't see that sentence, even if my project file exists. `test_plugin_trust.py::test_only_a_plugin_the_project_file_turns_on_gets_the_trust_sentence`
- When one settings file turns on several plugins, one inspection gap tells me where to check for overrides. `test_plugin_text.py::test_enabled_plugins_share_one_scope_gap_for_the_settings_file`
- When I look up the plugin files stay-safe opens, I see the same files in the meanings table and in the usage guide's list. `test_plugin_text.py::test_the_meanings_table_and_the_list_of_plugin_files_match`
- When I scan a setup with plugins, stay-safe opens only my settings files, the install record and the plugin's hooks file, manifest, `.mcp.json` and `monitors/monitors.json`, lists the names in the plugin's `bin/` folder without opening any file in it, reads nothing through a symlinked install folder, and starts no process. `test_plugin_reads.py::test_a_plugin_scan_opens_only_the_five_plugin_files_and_starts_no_process`

## [unprompted_commands_can_read_credentials] When Claude Code can run shell commands without asking me and the sandbox doesn't contain them, I see that those commands can read my credential files and delete or change files anywhere my account can, and which sandbox settings stop that.
Issue: https://github.com/chalkbadger/stay-safe/issues/621
Tests: [tests/unprompted_commands_can_read_credentials/](../tests/unprompted_commands_can_read_credentials/)

- I see that those commands can read my credential files and which sandbox settings stop the reads. In Markdown, JSON and SARIF I see that a path the shell builds, such as a glob in `cat .en?`, or a program that opens files itself can get past my `Read` deny rules, and that the sandbox applies those rules to the files commands open. `test_claude_unsandboxed_reads.py::test_auto_mode_with_the_sandbox_off_says_commands_can_read_credentials_and_names_the_fix`, `test_claude_unsandboxed_reads.py::test_each_selected_file_supplies_its_own_credential_read_evidence`
- I see it wherever the permission mode comes from, and which sessions it applies to. `test_claude_unsandboxed_reads.py::test_bypass_mode_gets_the_finding_beside_the_bypass_finding`, `test_claude_unsandboxed_reads.py::test_selected_explicit_modes_keep_their_findings`, `test_claude_unsandboxed_reads.py::test_no_mode_set_gives_the_finding_conditioned_on_the_built_in_auto_default`, `test_claude_unsandboxed_reads.py::test_a_project_auto_or_a_missing_user_file_gives_the_built_in_mode_finding`, `test_claude_unsandboxed_reads.py::test_another_project_mode_without_a_user_mode_names_vs_code_sessions`
- Once the sandbox contains them, or every Bash command is denied, I see no finding; while a project setting can still let commands out, I keep seeing it. `test_claude_unsandboxed_reads.py::test_only_a_sandbox_that_is_on_with_the_retry_off_clears_the_finding`, `test_claude_unsandboxed_reads.py::test_a_project_retry_that_older_versions_let_win_keeps_the_finding_for_those_versions`, `test_claude_unsandboxed_reads.py::test_a_user_mode_a_project_bypass_or_a_whole_bash_deny_gives_no_finding`
- When an unchecked setting could change the mode or the sandbox, I see what stay-safe could not check and no credential-read finding. `test_claude_unsandboxed_reads.py::test_an_uncertain_sandbox_gives_no_finding`, `test_claude_unsandboxed_reads.py::test_disable_auto_mode_leaves_auto_findings_unchecked_but_keeps_the_bypass_finding`, `test_claude_unsandboxed_reads.py::test_selected_files_keep_their_safeguards`
- When discovery relies on the built-in auto mode, I read once, under Not checked, which sessions start in auto mode, and the finding and Not checked counts and exit status stay the same. `test_claude_unsandboxed_reads.py::test_the_starting_mode_is_stated_once_where_the_finding_relies_on_the_built_in_auto_mode`, `test_claude_unsandboxed_reads.py::test_restating_the_starting_mode_keeps_counts_and_exit_status`
- When I select a file that omits the starting mode and leaves Bash able to run outside its sandbox, I see how those commands could read my credential files in auto mode and which sandbox settings to change. `test_claude_unsandboxed_reads.py::test_a_selected_file_without_a_mode_explains_its_credential_read_risk`
- In that finding, I can read which sessions can start in auto mode under Check. `test_claude_unsandboxed_reads.py::test_a_selected_file_without_a_mode_explains_its_credential_read_risk`
- When I scan that file, I see under Not checked that the starting mode could not be established, and the scan exits 2. `test_claude_unsandboxed_reads.py::test_a_selected_file_without_a_mode_explains_its_credential_read_risk`
- When I select two files, I see the credential-read finding attributed to the settings file that warrants it. `test_claude_unsandboxed_reads.py::test_each_selected_file_supplies_its_own_credential_read_evidence`
- In each output format I use, I see that the finding for an omitted starting mode describes the risk in auto mode. `test_claude_unsandboxed_reads.py::test_each_selected_file_supplies_its_own_credential_read_evidence`
- With the sandbox off, or a command retried outside it, I see in Markdown, JSON and SARIF that those commands can also delete or change any file my account can, including my home directory, and the finding cites I34, I35, I55 and I57 beside I59. `test_claude_unsandboxed_reads.py::test_commands_outside_the_sandbox_can_delete_or_change_files_anywhere_my_account_can`
- The rule's docs say it covers writes too, list those incidents, and link the Claude Code docs that say where the sandbox limits writes. `test_claude_unsandboxed_reads.py::test_the_rule_docs_list_the_delete_incidents_and_pin_where_the_sandbox_limits_writes`
- My deny rules stay withheld in every format. `test_claude_unsandboxed_reads.py::test_no_output_format_shows_configured_rule_text`, `test_claude_unsandboxed_reads.py::test_each_selected_file_supplies_its_own_credential_read_evidence`

## [see_which_project_mcp_servers_start] When my project has `.mcp.json`, I see which MCP servers it sets up and whether Claude Code asks before starting them.
Issue: https://github.com/chalkbadger/stay-safe/issues/632
Tests: [tests/see_which_project_mcp_servers_start/](../tests/see_which_project_mcp_servers_start/)

### Claude Code: project MCP servers

- When my project has `.mcp.json`, I see each of its servers and whether it starts a program, with commands, addresses and secrets withheld; the scan starts and contacts nothing. `test_project_mcp_servers.py::test_a_stdio_and_an_http_server_are_listed_and_their_values_stay_out_of_every_format` `test_project_mcp_servers.py::test_only_an_exact_program_list_word_is_named` `test_project_mcp_servers.py::test_a_server_name_outside_the_shareable_rule_is_withheld` `test_project_mcp_servers.py::test_the_scan_starts_no_process_and_opens_no_connection`
- I see whether an interactive session asks before starting each server, or which setting approves or rejects it, and whether that waits until I trust this folder. `test_project_mcp_servers.py::test_without_approval_settings_an_interactive_session_asks_and_claude_p_does_not` `test_project_mcp_servers.py::test_enable_all_approves_after_trust_in_project_settings_and_without_it_in_user_settings` `test_project_mcp_servers.py::test_enabled_mcpjson_servers_approves_only_the_named_server` `test_project_mcp_servers.py::test_a_rejected_server_has_no_finding_even_when_every_server_is_approved`
- I see once in the report that `claude -p`, the Agent SDK and cloud sessions start these servers without asking, and once which files stay-safe didn't read can approve or reject them. `test_project_mcp_servers.py::test_shared_sentences_appear_once_in_a_report_with_three_servers` `test_project_mcp_servers.py::test_the_shared_sentence_opens_the_first_finding_shown_and_skips_rejected_servers`
- For a server that starts a program, I see how to stop it in every kind of session, in the user settings file Claude Code reads. `test_project_mcp_servers.py::test_the_advice_names_the_user_file_claude_config_dir_selects`
- When stay-safe can't read the file, a server or an approval setting, I see what it skipped; when it reads them all, `.mcp.json` leaves nothing unchecked. `test_project_mcp_servers.py::test_unreadable_files_malformed_servers_and_header_helpers_are_not_checked` `test_project_mcp_servers.py::test_wrong_type_approval_settings_are_not_checked_and_approve_nothing` `test_project_mcp_servers.py::test_a_symlinked_mcp_json_is_not_followed` `test_project_mcp_servers.py::test_a_project_whose_only_unchecked_input_was_mcp_json_now_exits_0`

## [see_the_mcp_servers_a_plugin_adds] When my settings turn on a plugin, I see the MCP servers its cached `.mcp.json` adds.
Issue: https://github.com/chalkbadger/stay-safe/issues/468
Tests: [tests/see_the_mcp_servers_a_plugin_adds/](../tests/see_the_mcp_servers_a_plugin_adds/)

### Claude Code: plugin MCP servers

- When I turn on a plugin whose cached `.mcp.json` has a server that starts a program, I see a finding naming the plugin and the server, with its command withheld, and advice to turn the plugin off in the file that turns it on. `test_plugin_mcp_servers.py::test_a_server_that_starts_a_program_is_a_finding_that_names_the_plugin_and_withholds_the_command` `test_plugin_mcp_servers.py::test_a_program_list_word_is_named`
- When the server connects to an address instead, I see it listed with the address withheld and no finding. `test_plugin_mcp_servers.py::test_a_server_that_connects_to_an_address_is_listed_with_no_finding`
- When the plugin's `.mcp.json` leaves out the `mcpServers` wrapper, I see the same result. `test_plugin_mcp_servers.py::test_a_file_without_the_mcp_servers_wrapper_gives_the_same_result`
- When `disableAllHooks` is `true`, I still see the server's finding. `test_plugin_mcp_servers.py::test_disable_all_hooks_leaves_the_finding`
- When the plugin is installed but turned off, I see none of its servers. `test_plugin_mcp_servers.py::test_a_plugin_that_is_installed_but_turned_off_shows_no_servers`
- When the plugin's manifest has an `mcpServers` or `channels` key, I see one gap for that plugin. `test_plugin_mcp_servers.py::test_a_manifest_mcp_servers_or_channels_key_gives_one_gap`
- When the plugin's `.mcp.json` is a symbolic link, too large or invalid, I see one gap and stay-safe reads nothing through the link. `test_plugin_mcp_servers.py::test_an_unusable_mcp_json_gives_one_gap` `test_plugin_mcp_servers.py::test_a_symlinked_mcp_json_is_not_read`
- When a server in the plugin's `.mcp.json` is malformed or sets `headersHelper`, I see one gap that names the server and the plugin's cached file. `test_plugin_mcp_servers.py::test_a_malformed_server_or_a_headers_helper_gives_one_gap_naming_the_server`
- When a plugin's ID is withheld, its server finding and setup lines never show the ID or the server names. `test_plugin_mcp_servers.py::test_a_withheld_plugin_id_hides_the_id_and_the_server_names`

## [see_the_monitors_a_plugin_starts] When my settings turn on a plugin, I see the monitors its cached monitors file starts.
Issue: https://github.com/chalkbadger/stay-safe/issues/469
Tests: [tests/see_the_monitors_a_plugin_starts/](../tests/see_the_monitors_a_plugin_starts/)

### Claude Code: plugin monitors

- When I turn on a plugin whose cached `monitors/monitors.json` has a monitor, I see a finding naming the plugin and the cached file, with the command withheld, that says the monitor starts at session start and runs outside the sandbox. `test_plugin_monitors.py::test_a_monitor_is_a_finding_that_names_the_plugin_and_file_and_withholds_the_command`
- When the monitor's `when` names a skill, I see that it starts the first time that skill runs. `test_plugin_monitors.py::test_a_monitor_that_waits_for_a_skill_says_which_skill_starts_it`
- When the plugin's manifest has `experimental.monitors`, or stay-safe can't read the manifest, I see one gap and none of the `monitors.json` entries. `test_plugin_monitors.py::test_a_manifest_monitors_key_gives_one_gap_and_no_monitors_json_entries` `test_plugin_monitors.py::test_an_unreadable_manifest_gives_one_gap_and_no_monitors_json_entries`
- When the plugin is installed but turned off, I see none of its monitors. `test_plugin_monitors.py::test_a_plugin_that_is_installed_but_turned_off_shows_no_monitors`
- When `monitors.json` is a symbolic link, too large or invalid, or an entry lacks `name` or `command` or has a `when` other than `always` or `on-skill-invoke:` followed by a skill name, I see one gap and stay-safe reads nothing through the link. `test_plugin_monitors.py::test_an_unusable_monitors_file_gives_one_gap` `test_plugin_monitors.py::test_an_entry_without_a_name_or_command_gives_one_gap_and_the_others_stay` `test_plugin_monitors.py::test_a_symlinked_monitors_file_or_folder_is_not_read`
- When a plugin's ID is withheld, or a monitor or skill name fails the rule for server names, the report never shows that ID or name. `test_plugin_monitors.py::test_a_withheld_plugin_id_hides_the_monitor_and_skill_names` `test_plugin_monitors.py::test_a_name_outside_the_shareable_rule_is_withheld`

## [see_the_programs_a_plugin_adds] When my settings turn on a plugin, I see the names in the `bin/` folder it adds to the shell PATH.
Issue: https://github.com/chalkbadger/stay-safe/issues/470
Tests: [tests/see_the_programs_a_plugin_adds/](../tests/see_the_programs_a_plugin_adds/)

### Claude Code: plugin programs

- When I turn on a plugin with two files in `bin/`, I see one entry naming the plugin and both names, and no finding. `test_plugin_programs.py::test_two_programs_are_one_entry_naming_the_plugin_and_both_programs_with_no_finding`
- When a name isn't safe to show or is longer than 100 characters, I see it counted as withheld and never see the name. `test_plugin_programs.py::test_a_name_that_is_not_safe_to_show_is_counted_as_withheld`
- When the plugin is installed but turned off, I see none of its names. `test_plugin_programs.py::test_a_plugin_that_is_installed_but_turned_off_lists_no_programs`
- When the plugin has no `bin/` folder or an empty one, I see no entry and no gap. `test_plugin_programs.py::test_a_missing_or_empty_bin_folder_lists_nothing_and_gives_no_gap`
- When `bin` is a symbolic link or a regular file, I see one gap and stay-safe lists nothing through it. `test_plugin_programs.py::test_a_symlinked_or_regular_file_bin_gives_one_gap_and_lists_nothing_through_it`
- When stay-safe can't list `bin`, I see one gap. `test_plugin_programs.py::test_a_bin_folder_stay_safe_cannot_list_gives_one_gap`
- When a plugin's ID is withheld, I see how many names its `bin/` holds and none of the names. `test_plugin_programs.py::test_a_withheld_plugin_id_hides_the_names_and_counts_them`

## [auto_mode_can_stop_programs] I see when Claude Code could stop my other programs without asking in auto mode and how to block the commands.
Issue: https://github.com/chalkbadger/stay-safe/issues/682
Tests: [tests/auto_mode_can_stop_programs/](../tests/auto_mode_can_stop_programs/)

- When I select auto mode with the sandbox off, I see how I could lose my desktop session, the reported incident and which two deny rules to add. `test_processes.py::test_auto_mode_warns_about_other_programs_and_shows_both_edits_and_limits`
- I see why rules matching commands as written cannot stop the same action inside a script. `test_processes.py::test_auto_mode_warns_about_other_programs_and_shows_both_edits_and_limits`
- When my file leaves the mode unset and asks about or denies one command, I see the edit for the other command only. `test_processes.py::test_ask_or_deny_leaves_only_the_other_edit`
- I can tell that stay-safe still did not check how my rules match other commands. `test_processes.py::test_ask_or_deny_leaves_only_the_other_edit`
- When my rules cover both commands, I see only the credential-read warning unless I deny Bash entirely, and the classifier stays unchecked. `test_processes.py::test_both_commands_or_all_bash_covered_leaves_the_read_warning_unless_bash_is_denied`
- With the built-in auto mode, I see the warning clear when a project rule covers the remaining command, but separate scans of those files each suggest their own missing rule. `test_processes.py::test_discovery_combines_rules_but_separate_snapshots_keep_their_own_advice`
- When I select two files, I see a process warning only for the one where auto mode can apply and Bash can run outside the sandbox. `test_processes.py::test_only_auto_with_a_way_outside_the_sandbox_warns_and_disabled_auto_stays_unchecked`
- I see `disableAutoMode` under Not checked for the file that sets it. `test_processes.py::test_only_auto_with_a_way_outside_the_sandbox_warns_and_disabled_auto_stays_unchecked`
- I still see the credential-read warning for the other snapshot when one file sets `disableAutoMode`. `test_processes.py::test_only_auto_with_a_way_outside_the_sandbox_warns_and_disabled_auto_stays_unchecked`
- My narrower rules leave the warning in all five output formats without revealing my command arguments. `test_processes.py::test_unrelated_and_narrow_rules_stay_private_and_leave_both_edits`

## [see_when_a_rules_file_cannot_parse] When a Codex rules file has an unbalanced bracket or quote, I see which file and line, and that Codex may ignore every rules file.
Issue: https://github.com/chalkbadger/stay-safe/issues/665
Tests: [tests/see_when_a_rules_file_cannot_parse/](../tests/see_when_a_rules_file_cannot_parse/)

- When I select a rules file whose `prefix_rule(` never closes, I see an item naming the file and line 1 and saying Codex may ignore every rules file, in the Markdown, JSON and SARIF reports. `test_unbalanced_rules.py::test_a_selected_file_with_an_unclosed_rule_names_the_file_and_line_in_every_report`
- When I select a file of valid multiline rules, I see the existing "some lines" item and no unbalanced item. `test_unbalanced_rules.py::test_a_selected_file_of_valid_multiline_rules_keeps_only_the_some_lines_item`
- When stay-safe finds `broken.rules` with an unclosed rule beside a valid `default.rules`, I see the item once, naming `broken.rules` and line 1, and after I close the rule the item is gone. `test_unbalanced_rules.py::test_a_broken_file_found_beside_default_rules_is_named_once_and_goes_away_when_fixed`
- When stay-safe finds an unclosed rule on line 3 of `default.rules` beside a valid `team.rules`, I see the item naming `default.rules` and line 3. `test_unbalanced_rules.py::test_a_broken_default_rules_is_named_and_its_valid_neighbor_is_not`
- When the broken file's name could be private, such as `.private-team.rules`, I see the item with its line but without its name. `test_unbalanced_rules.py::test_a_neighbor_with_a_name_that_cannot_be_shown_is_reported_without_its_name`
- When I select a broken rules file whose name could be private, such as `.acme-client.rules`, I see the item with its line but without its name in the Markdown, JSON and SARIF reports. `test_unbalanced_rules.py::test_a_selected_file_with_a_name_that_cannot_be_shown_is_reported_without_its_name`
- When stay-safe finds two broken rules files beside `default.rules`, I see one item for each, naming each file and its own line. `test_unbalanced_rules.py::test_two_broken_neighbors_are_each_named_with_their_own_line`
- When stay-safe finds three broken rules files with withheld names beside `default.rules`, all broken on line 1, I see one item that says `3 rules files whose names were withheld` and line 1, without any of their names. `test_unbalanced_rules.py::test_neighbors_with_withheld_names_broken_on_the_same_line_are_counted_in_one_item`
- When a broken neighboring rules file is a link, larger than 1 MiB, not UTF-8 or a named pipe, I see only the existing other-rules-files item. `test_unbalanced_rules.py::test_a_neighbor_outside_the_file_limits_is_not_checked`
- When brackets or quotes appear only inside comments or inside single, double, triple-quoted, raw or escaped strings, I see no unbalanced item. `test_unbalanced_rules.py::test_brackets_and_quotes_in_comments_and_strings_do_not_count`
- When a bracket never closes, a closing bracket has no match or the wrong match, or a string never ends, I see the line where the problem starts: the outermost open bracket, the opener a closer fails to match, and lines inside multiline strings counted. `test_unbalanced_rules.py::test_the_line_where_an_unbalanced_bracket_or_quote_starts_is_named`
- In the JSON report's scope, I read that other rules files in the Codex folder are checked only for unbalanced brackets and quotes. `test_unbalanced_rules.py::test_the_scope_says_other_rules_files_are_checked_only_for_balance`

## [auto_mode_can_push] I see when auto mode lets Claude Code push to my repository or open pull requests without asking, and which ask rules bring the prompt back.
Issue: https://github.com/chalkbadger/stay-safe/issues/678
Tests: [tests/auto_mode_can_push/](../tests/auto_mode_can_push/)

- When my file selects auto mode and no rule covers `git push` or `gh pr create`, I see in all five output formats that Claude can push to any branch, including the default branch, and open pull requests without asking. Every format except SARIF also shows the `Bash(git push *)` and `Bash(gh pr create *)` ask rules to add and that they match the command as written; SARIF links the rule's documentation. `test_pushes.py::test_selected_auto_mode_warns_in_all_five_formats`
- I see the push warning beside my other findings when stay-safe discovers my settings. `test_pushes.py::test_discovered_auto_mode_shows_the_push_finding`
- When auto mode is the built-in mode, I see the same warning. `test_pushes.py::test_built_in_auto_mode_warns`
- When my file sets no mode, the warning's setting names `permissions.defaultMode`, even with the sandbox on, and the credential-read and stop-programs findings still name `sandbox.enabled`. `test_pushes.py::test_a_file_with_no_mode_names_the_mode_and_the_sandbox_findings_keep_the_sandbox`
- With the sandbox on in auto mode, I still see it. `test_pushes.py::test_the_sandbox_does_not_hide_the_warning`
- The warning cites I67 and I64. `test_pushes.py::test_discovered_auto_mode_shows_the_push_finding`
- When ask or deny rules cover all of Bash, or both `git push` (through `git` or `git push`) and `gh pr create` (through `gh`, `gh pr` or `gh pr create`), I don't see it. `test_pushes.py::test_a_covering_ask_or_deny_rule_clears_the_warning`
- When a rule covers only one of the two commands, the warning names only the other command and the ask rule for it. `test_pushes.py::test_one_covered_command_leaves_advice_for_the_other`
- During discovery, a covering rule in my project file clears the warning that my user file's auto mode raises. `test_pushes.py::test_discovery_combines_push_rules_across_files`
- When a file sets `disableAutoMode` or selects another mode, I don't see it for that file. `test_pushes.py::test_disabled_auto_and_other_modes_give_no_warning`
- Narrower push and pull request rules and commands written another way leave the warning, and my rule arguments stay private. `test_pushes.py::test_narrow_or_rewritten_push_rules_leave_the_warning_and_stay_private`

## [peer_messages_can_run_allow_rules] I see when a message from another of my sessions can run my Bash or PowerShell allow rules without the auto-mode classifier, and how to stop it.
Issue: https://github.com/chalkbadger/stay-safe/issues/699
Tests: [tests/peer_messages_can_run_allow_rules/](../tests/peer_messages_can_run_allow_rules/)

- When auto mode can apply, a narrow Bash allow rule is in effect and `crossSessionInbound` is `accept` or unset, I see in all five output formats that a message from another of my sessions can start a turn that runs my allow-rule commands without the classifier. Every format except SARIF also suggests `autoMode.classifyAllShell` and says this applies to Claude Code v2.1.224 or later; SARIF links the rule's documentation. The finding names the rules and also suggests `crossSessionInbound: "refuse"`. `test_peer_messages.py::test_accept_or_unset_warns_in_all_five_formats`
- `refuse`, `hold`, a value Claude Code doesn't recognize, or `autoMode.classifyAllShell: true` clears the warning. The report says an unrecognized value holds messages only from Claude Code v2.1.248, and that a selected file's `classifyAllShell: true` counts only when that file is my user settings or passed with `--settings`. `test_peer_messages.py::test_refuse_hold_unrecognized_or_classify_all_shell_clears_it`
- When I select two files, each file's warning counts only that file's allow rules and `crossSessionInbound`. `test_peer_messages.py::test_each_selected_file_counts_only_its_own_rules_and_inbound_value`
- During discovery, a `hold`, `refuse` or unrecognized value in my project file clears the warning, and `autoMode.classifyAllShell: true` there doesn't, because Claude Code reads it only from user settings. `test_peer_messages.py::test_discovery_reads_inbound_from_every_file_and_classify_all_shell_only_from_user_settings`
- When I add `autoMode.classifyAllShell: true` to my user settings, the warning goes away. `test_peer_messages.py::test_my_story_adding_classify_all_shell_to_user_settings_clears_it`
- Narrow Bash allow rules in my project file count too, and the warning names them by position and file. `test_peer_messages.py::test_project_allow_rules_count_and_are_named_by_file`
- When my only Bash allow rules are `Bash` or `Bash(*)`, which auto mode drops, or a deny rule blocks all of Bash, I don't see it. `test_peer_messages.py::test_only_broad_bash_allow_rules_or_a_bash_deny_give_no_warning`
- I see it when auto mode is the built-in mode, and not when a file sets `disableAutoMode` or selects another mode. `test_peer_messages.py::test_built_in_auto_mode_warns_and_other_modes_or_disabled_auto_do_not`
- When my file sets no mode, the warning's setting names `permissions.defaultMode`. `test_peer_messages.py::test_a_file_with_no_mode_names_the_mode`
- My rule arguments, my other `autoMode` entries and an unrecognized `crossSessionInbound` value stay private. `test_peer_messages.py::test_rule_arguments_and_unrecognized_values_stay_private`
- When auto mode can apply and I allow a narrow PowerShell rule such as `PowerShell(git push *)`, I see the warning, which names the rule and says PowerShell allow rules; `autoMode.classifyAllShell: true` in my user settings or `crossSessionInbound: "refuse"` clears it. `test_powershell_rules.py::test_narrow_powershell_rule_warns_and_user_classify_all_shell_or_refuse_clears_it`
- When I allow both narrow Bash and narrow PowerShell rules, one warning names them together. `test_powershell_rules.py::test_bash_and_powershell_rules_are_named_together`
- When my only PowerShell allow rules are `PowerShell` or `PowerShell(*)`, which auto mode drops, I don't see it. `test_powershell_rules.py::test_only_broad_powershell_rules_give_no_warning`
- When stay-safe can't tell a PowerShell rule's scope, such as `PowerShell( * )`, the report says so for that rule, and the warning doesn't name it. `test_powershell_rules.py::test_powershell_rules_of_unknown_scope_are_named_as_not_checked_and_not_warned_about`
- A deny rule that blocks all of Bash doesn't clear the warning for my PowerShell allow rules. `test_powershell_rules.py::test_a_whole_bash_deny_clears_bash_rules_but_not_powershell_rules`
- The report's not-checked note says stay-safe read my PowerShell allow rules only for this warning, and keeps their arguments private. `test_powershell_rules.py::test_not_checked_note_says_powershell_rules_were_read_only_for_the_peer_warning`

## [see_what_auto_mode_setup_changed] I see where my `autoMode` settings drop Claude Code's built-in entries, trust one project's repos in every project, or have no effect.
Issue: https://github.com/chalkbadger/stay-safe/issues/656
Tests: [tests/see_what_auto_mode_setup_changed/](../tests/see_what_auto_mode_setup_changed/)

- When I scan an accepted `/auto-mode-setup` draft as my user settings or a selected file, I see that my `environment` and `allow` lists without `"$defaults"` replace Claude Code's built-in lists and miss later updates, that the Trusted repo and Source control entries, named by position, apply in every project ("In your user settings" when discovered, "If this file is your user settings" when selected), and the push warning with both ask rules; adding `"$defaults"`, removing those entries and adding both ask rules clears all of it. `test_auto_mode_setup.py::test_the_setup_draft_in_user_settings_shows_each_item_and_the_fix_clears_them`
- An `environment` list with `"$defaults"` and only other slots gives no list or trust item and nothing under Not checked. `test_auto_mode_setup.py::test_defaults_beside_another_slot_gives_no_list_or_trust_item`
- A `soft_deny` or `hard_deny` list without `"$defaults"` says the built-in blocks are gone. `test_auto_mode_setup.py::test_deny_lists_without_defaults_say_the_built_in_blocks_are_gone`
- When I pass a file with `--config`, each list note starts with "If this file is your user settings or passed with `--settings`", and the same lists in my discovered user settings state the effect without it. `test_auto_mode_setup.py::test_list_notes_state_the_effect_for_user_settings_and_qualify_it_for_a_selected_file`
- Only entries that start with the Trusted repo or Source control slot label, in any letter case, count as trust entries, and each is named with its own label. `test_auto_mode_setup.py::test_slot_labels_match_only_at_the_start_of_user_level_environment_entries`
- An `autoMode` block in my project settings shows that Claude Code ignores it there, so it has no effect, and nothing else about its lists or entries. `test_auto_mode_setup.py::test_auto_mode_only_in_project_settings_has_no_effect_and_nothing_else`
- No entry's text, path or repo name appears in any output format. `test_auto_mode_setup.py::test_entry_text_stays_private_in_every_format`
- A list that isn't a list, or an `autoMode` key stay-safe doesn't read, appears under Not checked. `test_auto_mode_setup.py::test_lists_of_the_wrong_shape_and_unread_keys_are_not_checked`
- With `disableAutoMode` set, I still see its Not checked item and no push warning. `test_auto_mode_setup.py::test_disabled_auto_mode_stays_not_checked_and_has_no_push_warning`

## [settings_pass_credentials_to_commands] When my Claude Code settings put a credential in `env`, I see that every command Claude runs gets it, and its value stays private.
Issue: https://github.com/chalkbadger/stay-safe/issues/726
Tests: [tests/settings_pass_credentials_to_commands/](../tests/settings_pass_credentials_to_commands/)

- When `env` sets `ANTHROPIC_API_KEY`, `DATABASE_URL` or both, I see in all five output formats that every command Claude runs and every program it starts gets them, with the advice to remove them from `env` or set `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` to `1`. Every format except SARIF cites I36 and I23; SARIF links the rule's documentation. No format shows the values. `test_env_credentials.py::test_credential_names_in_env_warn_in_all_five_formats_without_their_values`
- When `env` sets only `DISABLE_AUTO_COMPACT`, I see no finding and `env` stays under Not checked. A name stay-safe doesn't recognize keeps `env` under Not checked beside the finding, and appears in no format. `test_env_credentials.py::test_unrecognized_names_give_no_finding_keep_env_not_checked_and_stay_private`
- When every name in `env` is one stay-safe recognizes, I see the finding and `env` no longer appears under Not checked. `test_env_credentials.py::test_only_recognized_names_give_the_finding_and_take_env_off_not_checked`
- When the same `env` sets `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` to `"1"`, the finding says the scrub is on, that it removes credentials it recognizes by name or value, and that it leaves GitHub tokens and proxy settings in place. `test_env_credentials.py::test_scrub_on_says_what_it_removes_and_leaves`
- `GH_TOKEN` and `GITHUB_TOKEN` reach commands whether the scrub is on or off: the finding says so, and offers the scrub only when `env` also holds a name it can remove. `test_env_credentials.py::test_github_tokens_reach_commands_with_the_scrub_on_or_off`
- With the scrub on, the finding leaves out `ANTHROPIC_API_KEY`, which Claude Code's docs list as removed, and I see no finding when it is the only match; `OPENAI_API_KEY` and `DATABASE_URL` stay, removed only when the scrub recognizes them. `test_env_credentials.py::test_with_the_scrub_on_anthropic_api_key_is_left_out`
- When I move the key out of `env` and scan again, the warning is gone. `test_env_credentials.py::test_my_story_moving_the_key_out_clears_the_warning`

## [auto_mode_can_reach_other_hosts] I see when auto mode can let a sandboxed command reach hosts outside my allowed domains, and which setting stops it.
Issue: https://github.com/chalkbadger/stay-safe/issues/708
Tests: [tests/auto_mode_can_reach_other_hosts/](../tests/auto_mode_can_reach_other_hosts/)

- When my file selects auto mode with the sandbox on, I see in all five output formats that the classifier can let a sandboxed command reach hosts outside my allowed domains. Every format except SARIF also names `sandbox.network.strictAllowlist` and links Claude Code's settings reference; SARIF links the rule's documentation. `test_sandbox_hosts.py::test_auto_mode_with_the_sandbox_on_gets_the_note_in_all_five_formats`
- When my file sets no mode and turns the sandbox on, I see the note, because auto can be the built-in mode. `test_sandbox_hosts.py::test_a_file_with_no_mode_and_the_sandbox_on_gets_the_note`
- When my file sets `strictAllowlist: true`, selects `default` mode or turns the sandbox off, I don't see the note; `false`, `null` or any other value keeps it. `test_sandbox_hosts.py::test_only_strict_allowlist_true_default_mode_or_the_sandbox_off_remove_the_note`
- When my selected file sets `strictAllowlist: true`, its setup line says it counts only when this file is my user settings or passed with `--settings`. `test_sandbox_hosts.py::test_a_selected_files_true_says_it_counts_only_as_user_settings_or_settings_flag`
- When my file has `allowedDomains` or another `sandbox.network` field besides `strictAllowlist`, I see "Not checked: other `sandbox` settings", and the domains stay out of the report. `test_sandbox_hosts.py::test_other_sandbox_network_fields_stay_not_checked`
- During discovery, `strictAllowlist: true` in my project's `.claude/settings.json` doesn't remove the note, because Claude Code reads it only from user settings. `test_sandbox_hosts.py::test_discovery_reads_strict_allowlist_only_from_user_settings`
- When I add `strictAllowlist: true` to my user settings, the note goes away. `test_sandbox_hosts.py::test_my_story_adding_strict_allowlist_to_user_settings_drops_the_note`

## [continue_after_usage_limit] I see when Claude Code continues a task on its own after a usage limit, and how to turn it off.
Issue: https://github.com/chalkbadger/stay-safe/issues/731
Tests: [tests/continue_after_usage_limit/](../tests/continue_after_usage_limit/)

- When my user settings file leaves out `autoContinueAtUsageLimit` and the project's `.claude/settings.json` doesn't set it, I see the setup line under my user settings file, citing I73, in Markdown and JSON. `test_auto_continue.py::test_a_user_file_that_leaves_the_key_out_shows_the_line_when_the_project_does_not_set_it`
- When my user settings file sets it to `true`, I see the same line, also when the project's `.claude/settings.json` sets the key. `test_auto_continue.py::test_a_user_file_that_sets_true_shows_the_line_even_when_the_project_sets_the_key`
- When my user settings file sets it to `false`, I see no such line. `test_auto_continue.py::test_a_user_file_that_sets_false_shows_no_line`
- When my user settings file leaves it out and the project's `.claude/settings.json` sets it, to either value, I see no such line. `test_auto_continue.py::test_a_project_file_that_sets_the_key_turns_the_line_off_when_the_user_file_leaves_it_out`
- The line is never counted as a finding. `test_auto_continue.py::test_the_line_is_never_counted_as_a_finding`
- When my user settings file, or my project's `.claude/settings.json` while the user file leaves the key out, sets it to something other than `true` or `false`, I see the key under Not checked and no such line. `test_auto_continue.py::test_a_value_other_than_true_or_false_stays_not_checked_and_shows_no_line`

## [see_which_mcp_tools_run_without_asking] When my Claude Code settings allow MCP tools, I see which servers and tools Claude Code can use without asking.
Issue: https://github.com/chalkbadger/stay-safe/issues/727
Tests: [tests/see_which_mcp_tools_run_without_asking/](../tests/see_which_mcp_tools_run_without_asking/)

- When `permissions.allow` has `mcp__<server>__*` or `mcp__<server>`, I see a finding that Claude Code can use every tool on that server without asking, citing I7, I8 and I15, with advice to move tools that can write or delete data to `permissions.ask`. `test_mcp_allow_rules.py::test_whole_server_rules_say_every_tool_on_the_server`
- When it has `mcp__<server>__<tool>`, I see a finding naming that one tool and its server. `test_mcp_allow_rules.py::test_a_single_tool_rule_names_its_tool`
- When a server or tool name fails the rule for `.mcp.json` server names, I see the finding with that name withheld in every format, and a deny or ask rule beside it is named only by its position. `test_mcp_allow_rules.py::test_a_name_outside_the_shareable_rule_is_withheld` `test_mcp_allow_rules.py::test_a_withheld_allowance_withholds_the_competing_rule_text_too`
- When a server's name contains `__`, `mcp__<server>__*` gets the same finding, and a deny rule such as `mcp__reports` that Claude Code applies to that server is named beside it. `test_mcp_allow_rules.py::test_a_server_name_containing_double_underscores_is_read_in_the_wildcard_form`
- When the same file has a deny or ask rule for the same server or tool, I see that rule named beside the allowance, and whether it blocks or asks before all of the allowed tools or some of them. `test_mcp_allow_rules.py::test_a_same_file_deny_or_ask_rule_is_named_beside_the_allowance`
- Deny and ask rules for another server, including one whose name starts the allowed server's name (`mcp__git` beside `mcp__github`), another tool or in another selected file are not named. `test_mcp_allow_rules.py::test_rules_for_another_server_tool_or_file_are_not_named`
- When the same file has an MCP deny or ask rule in another form, such as `mcp__*`, I see that stay-safe didn't check whether it matches. `test_mcp_allow_rules.py::test_a_deny_or_ask_rule_stay_safe_cannot_read_is_named_as_unchecked`
- When the allow list has only these MCP rules, the "outside reader coverage" gap doesn't appear; other tools and other `mcp__` forms, such as `mcp__*` or a partial wildcard, still produce it. `test_mcp_allow_rules.py::test_the_coverage_gap_goes_only_when_every_allow_rule_is_read`
- In the summary, these findings are listed under a heading that names connected tools. `test_mcp_allow_rules.py::test_the_summary_heading_says_connected_tools`
- When I narrow whole-server rules to single read-only tools and scan again, I see only those single-tool rules, each naming its tool. `test_mcp_allow_rules.py::test_my_story_narrowing_to_read_only_tools_lists_each_tool`

## [sandbox_opens_docker_socket] I see when my sandbox settings let sandboxed commands reach the Docker socket, and which setting to change.
Issue: https://github.com/chalkbadger/stay-safe/issues/728
Tests: [tests/sandbox_opens_docker_socket/](../tests/sandbox_opens_docker_socket/)

- When my sandbox is on and `sandbox.network.allowUnixSockets` lists a Docker socket, I see that sandboxed commands can control the Docker daemon and reach my whole machine on macOS, citing I16. When one file both turns the sandbox on and lists the socket, its sandbox line says "on, with exceptions" and names the setting. `test_sockets.py::test_a_docker_socket_entry_gives_the_finding_and_names_the_exception`
- No output format shows my socket paths, including one under my home folder. `test_sockets.py::test_socket_paths_stay_out_of_every_format`
- When `sandbox.network.allowAllUnixSockets` is `true` with the sandbox on, I see the finding on that setting. `test_sockets.py::test_every_unix_socket_gives_the_finding`
- When both settings open the Docker socket, I see one finding, on `allowAllUnixSockets`. `test_sockets.py::test_both_settings_give_one_finding_on_the_broader_setting`
- When the list holds only other sockets, including a name that merely ends in `docker.sock`, I see no finding, and the sandbox line still names the exception. `test_sockets.py::test_another_socket_gives_no_finding_but_names_the_exception`
- An empty list or `allowAllUnixSockets: false` leaves the sandbox line as "on". `test_sockets.py::test_closed_sockets_leave_the_sandbox_line_plain`
- With the sandbox off, absent or invalid, I see no socket finding. `test_sockets.py::test_sandbox_off_or_absent_gives_no_finding`
- When I remove the Docker socket entry, the finding goes away. `test_sockets.py::test_removing_the_entry_clears_the_finding`
- `sandbox` fields stay-safe doesn't read, such as `excludedCommands`, still show as not checked. `test_sockets.py::test_sandbox_fields_stay_safe_does_not_read_still_give_the_gap`
- When a socket setting has the wrong type, I see it under Not checked and no finding. `test_sockets.py::test_invalid_socket_settings_are_not_checked`
- During discovery, a socket list in either my user or my project file counts with my user file's sandbox, and a later `allowAllUnixSockets: false` or `enabled: false` clears the finding. `test_sockets.py::test_discovery_combines_the_socket_settings_across_files`
- I see the finding in the Markdown report when stay-safe discovers my settings. `test_sockets.py::test_the_discovered_finding_reads_in_the_markdown_report`

## [spot_known_worm_hooks] When my project's startup hook runs a known worm's command, I see which worm and whether stay-safe recognized its file.
Issue: https://github.com/chalkbadger/stay-safe/issues/497
Tests: [tests/spot_known_worm_hooks/](../tests/spot_known_worm_hooks/)

- When my project's `SessionStart` hook runs `node .claude/setup.mjs` and `.claude/setup.mjs` matches the known loader, the Markdown and JSON reports name Mini Shai-Hulud (I19), say how to keep project hooks off, list `.claude/setup.mjs` in the scope, and leave the file's contents out. `test_worm_hooks.py::test_a_matching_loader_names_mini_shai_hulud_in_markdown_and_json`
- When I scan a project whose startup hook runs `node .claude/setup.mjs` and whose `.claude/setup.mjs` has SHA-256 `2be36c46d3f421bbd89bcb94997afb85020a672d82b64114637741411d7fc919`, the loader listed in the issue's file comparison and node9's scanner, the report names Mini Shai-Hulud (I19); a file with any other hash gets "didn't recognize". `test_worm_hooks.py::test_a_loader_with_the_published_sha256_is_named_and_another_is_not`
- When `.claude/setup.mjs` differs, is missing, can't be read, isn't a regular file, is reached through a symbolic link or is over 1 MiB, I see that stay-safe didn't recognize it, with the reason, and never that it matches. `test_worm_hooks.py::test_an_unrecognized_loader_gives_its_reason_and_no_match` `test_worm_hooks.py::test_a_linked_claude_folder_is_not_followed_to_the_loader`
- When the hook runs `node .github/setup.js`, I see under Known worm commands that it matches the command the AI Hulud worm planted (I69) and that stay-safe can't confirm the file, and stay-safe doesn't open `.github/setup.js`. `test_worm_hooks.py::test_the_ai_hulud_command_matches_without_opening_its_file`
- A `setup.mjs` no hook names, a different command or event, a hook with `args`, the same command in my user settings, and the same command in a plugin's hooks get no worm warning or Not checked item. `test_worm_hooks.py::test_no_worm_warning_without_the_exact_project_startup_command`
- A known worm command counts under any matcher, including `*`, `resume` and `startup`. `test_worm_hooks.py::test_any_matcher_counts_including_the_published_star`
- In a hosted session, the warning says the file runs in the cloud workspace and tells me to remove the hook, with no local-machine advice. `test_worm_hooks.py::test_a_hosted_scan_says_the_cloud_workspace_and_gives_removal_advice`
- When `disableAllHooks` turns the hook off, the warning says so and doesn't say Claude Code runs it. `test_worm_hooks.py::test_a_hook_turned_off_by_disable_all_hooks_is_not_described_as_running`
- When I select the settings file with `--config`, I keep the program finding, see under Not checked that stay-safe couldn't check `.claude/setup.mjs`, and the scan exits with status 2. `test_worm_hooks.py::test_a_selected_file_keeps_the_program_finding_and_says_the_file_was_not_checked`
- The check starts no process and opens no network connection. `test_worm_hooks.py::test_the_check_starts_nothing_and_opens_no_connection`

## [see_when_the_sandbox_may_not_run] When I turn on the Claude Code sandbox, I see that commands run unsandboxed on a machine where it can't start, and which setting makes Claude Code stop instead.
Issue: https://github.com/chalkbadger/stay-safe/issues/679
Tests: [tests/see_when_the_sandbox_may_not_run/](../tests/see_when_the_sandbox_may_not_run/)

- When my file turns the sandbox on and `sandbox.failIfUnavailable` isn't `true`, I see in all five output formats that on a machine where the sandbox can't start, such as native Windows, Claude Code runs my commands unsandboxed. Every format except SARIF also suggests setting `sandbox.failIfUnavailable` to `true` where every machine using these settings supports the sandbox; SARIF links the rule's documentation. `test_sandbox_fallback.py::test_the_issue_settings_warn_in_all_five_formats`, `test_sandbox_fallback.py::test_the_finding_shows_in_the_report_from_the_command_line`, `test_sandbox_fallback.py::test_the_finding_says_what_to_change_and_where_to_check`
- I see it whatever permission mode my file selects, and when it selects none. `test_sandbox_fallback.py::test_every_permission_mode_warns`
- When `sandbox.failIfUnavailable` is `false` or unset, I see it; when it is `true`, I don't. `test_sandbox_fallback.py::test_false_or_unset_warns_and_true_clears_it`
- When the sandbox is off, or stay-safe can't tell whether it is on or what `failIfUnavailable` is set to, I don't see it, and an invalid `failIfUnavailable` is listed under Not checked. `test_sandbox_fallback.py::test_a_sandbox_that_is_off_or_unclear_gives_no_warning`, `test_sandbox_fallback.py::test_an_invalid_value_is_named_under_not_checked`, `test_sandbox_fallback.py::test_discovery_gives_no_warning_when_a_file_that_could_set_the_value_was_not_read`
- When I select several files, each file gets the warning from its own sandbox settings. `test_sandbox_fallback.py::test_each_selected_file_is_its_own_snapshot`
- During discovery, the warning follows the values my user and project settings leave in effect together, and names the file that turns the sandbox on. `test_sandbox_fallback.py::test_discovery_combines_user_and_project_settings`
- My setup lists whether Claude Code stops when the sandbox can't start. `test_sandbox_fallback.py::test_the_setup_shows_whether_claude_code_stops_when_the_sandbox_cant_start`
- I can follow the rule back to the reports that prompted it: the rule's entry and the `sandbox.failIfUnavailable` meanings row cite `anthropics/claude-code#117158` and `#117221` and incident I11. `test_sandbox_fallback.py::test_the_rule_cites_the_reports_that_prompted_it`

## [see_when_hook_output_reaches_claude] When Claude Code adds a command hook's output to Claude's context, I see that the hook can tell Claude to install or run something.
Issue: https://github.com/chalkbadger/stay-safe/issues/625
Tests: [tests/see_when_hook_output_reaches_claude/](../tests/see_when_hook_output_reaches_claude/)

- When my settings file or a plugin's cached hooks file has a command hook on `UserPromptSubmit`, `UserPromptExpansion`, `SessionStart` or `PostModelSwitch`, its finding says that when the hook exits with code 0, what it prints as plain text is added to Claude's context, so it can tell Claude to install or run something, and Claude may follow it without asking me, depending on my permission settings. `test_hook_output.py::test_a_command_hook_whose_plain_output_claude_reads_gets_the_sentence_in_settings_and_plugins`
- When one file has a `SessionStart` hook, a `UserPromptSubmit` hook and a `PreToolUse` hook, I see that sentence twice, each naming its hook's event, matcher group and position. `test_hook_output.py::test_each_of_several_such_hooks_is_named_in_its_sentence`
- When a command hook is on `PreToolUse`, `PostToolUse`, `Stop`, `Notification` or `PreCompact`, runs in the background on `SessionStart`, has an invalid `timeout` on `SessionStart`, or has an `if` rule on `SessionStart` so it never runs, or when an HTTP hook is on `UserPromptSubmit`, no hook finding has that sentence. `test_hook_output.py::test_a_hook_whose_plain_output_claude_doesnt_add_gets_no_sentence`
- When my project's `SessionStart` hook is plain `true` or `pwd`, which the report already describes, its finding leaves that sentence out. `test_hook_output.py::test_a_project_startup_hook_that_stay_safe_reads_as_true_or_pwd_gets_no_sentence`
- When a `SessionStart` hook would print an install command with a web address, I see the sentence in the terminal report, Markdown, JSON and SARIF, and none of them shows the command, the address or the program's name. `test_hook_output.py::test_every_format_shows_the_sentence_and_withholds_the_command_and_address`

## [push_instructions_need_a_rule] When my project's instruction files tell Claude not to push, I see that stay-safe found no setting that enforces it and which ask rule would.
Issue: https://github.com/chalkbadger/stay-safe/issues/622
Tests: [tests/push_instructions_need_a_rule/](../tests/push_instructions_need_a_rule/)

- When my `AGENTS.md` says not to force-push and no ask or deny rule covers `git push`, I see in all five output formats a finding that names the file and the kind of instruction and says stay-safe found no setting that enforces it; every format except SARIF also shows the `Bash(git push *)` ask rule to add and cites I67, and the text formats say the instruction is context, not an enforced rule, that the finding applies when Claude Code loads this file, and label it an instruction file rather than a setting. `test_push_instructions.py::test_finding_names_the_file_the_kind_and_the_ask_rule_in_every_format`
- When I scan my project, I see the finding beside my other findings with exit status 0, and adding `Bash(git push *)` to `permissions.ask` in my user settings removes it. `test_push_instructions.py::test_the_command_reports_it_beside_other_findings`
- I see the same finding for `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md` and `.claude/AGENTS.md`, one for each file that holds the instruction. `test_push_instructions.py::test_each_project_instruction_file_is_read`
- When an ask or deny rule in my user or project settings covers all of Bash or `git push` (through `git` or `git push`, with a space or `:*`), I don't see it. `test_push_instructions.py::test_a_covering_ask_or_deny_rule_clears_the_finding`
- An allow rule, a narrower push rule or a push written another way leaves the finding. `test_push_instructions.py::test_narrow_rules_and_allow_rules_leave_the_finding`
- When my ask rule is `Bash(git push*)`, a form stay-safe doesn't recognize, I still see the finding, and it says stay-safe recognized no rule covering `git push` rather than that none exists. `test_push_instructions.py::test_an_unrecognized_ask_rule_gets_the_qualified_wording`
- When an instruction says never, don't, do not, must not, shouldn't or no before a push, or says to ask before pushing, I see "not to push", or "not to force-push" for a force push alone. `test_push_instructions.py::test_recognized_wordings_name_the_kind`
- Text that mentions pushing without telling Claude not to push, including a negation in another clause such as "Never commit secrets, and always push to a branch", or has no push instruction, gives no finding and nothing under Not checked; the report's scope section names each instruction file read and says its other instructions weren't checked, and with no instruction file it doesn't. `test_push_instructions.py::test_other_text_gives_no_finding_and_the_scope_names_other_instructions`
- I see no instruction text and no path to my project in any format. `test_push_instructions.py::test_report_withholds_instruction_text_and_paths`
- When an instruction file is a symbolic link, larger than 1 MiB or not UTF-8, I see it named under Not checked and no finding from it. `test_push_instructions.py::test_unreadable_files_are_named_in_not_checked`
- When my `.claude` folder is a symbolic link, I see `.claude/CLAUDE.md` named under Not checked with exit status 2, and no finding from it. `test_push_instructions.py::test_a_linked_claude_folder_is_not_followed`

## [see_which_credentials_the_sandbox_blocks] When the Claude Code sandbox is on, I see whether it keeps commands from reading `~/.ssh`, `~/.aws` and `.env` files in my home folder and, when I run stay-safe in my project, `.env` files in this project, without the report showing my paths.
Issue: https://github.com/chalkbadger/stay-safe/issues/633
Tests: [tests/see_which_credentials_the_sandbox_blocks/](../tests/see_which_credentials_the_sandbox_blocks/)

- When my `denyRead` covers `~/.ssh` alone, I see that it blocks `~/.ssh` but not `~/.aws` or `.env` files in my home folder, what to add, and none of my configured paths in Markdown. `test_claude_sandbox_read_blocks.py::test_a_deny_for_ssh_alone_is_partial_names_the_rest_and_hides_the_paths`
- When I deny `~/`, or `~/.ssh`, `~/.aws` and `~/**/.env` in any trailing form, I see all three blocked. `test_claude_sandbox_read_blocks.py::test_home_or_each_location_counts_as_covering_all_three`
- When a counted entry ends in `/`, I see that it blocks reads only from Claude Code v2.1.224 and which locations stay readable before that; without the slash I see no version note. `test_claude_sandbox_read_blocks.py::test_entries_ending_in_a_slash_name_the_version_that_honors_them`
- When my user and project files each deny one location, I see both counted. `test_claude_sandbox_read_blocks.py::test_lists_merge_across_the_user_and_project_files`
- When I deny nothing, or only absolute paths, `/**/.env` or `~/.aws/credentials`, I see that none of the three is blocked and what to add. `test_claude_sandbox_read_blocks.py::test_no_deny_entries_report_none_and_say_what_to_add`
- When an `allowRead` entry lies inside a blocked location, or my user settings deny `**/.env`, which means `~/.claude`, I don't see that location counted, and I see which one `allowRead` can re-open. `test_claude_sandbox_read_blocks.py::test_a_narrower_allow_or_a_user_settings_env_pattern_is_not_counted`
- When `allowRead` has an entry stay-safe can't place, such as the docs' `.` beside `~/`, I see that stay-safe couldn't confirm the block and what kind of entry it is, not that `denyRead` doesn't block it. `test_claude_sandbox_read_blocks.py::test_an_allow_entry_stay_safe_cant_place_leaves_the_block_unconfirmed`
- When I deny a bare `~`, I don't see it counted; I see that stay-safe couldn't confirm the block and that `~/` means my home folder. `test_claude_sandbox_read_blocks.py::test_a_bare_tilde_is_not_counted_as_the_home_folder`
- When `allowRead` is my whole home folder, the root or a folder outside these locations, I still see them blocked. `test_claude_sandbox_read_blocks.py::test_a_wider_or_unrelated_allow_keeps_the_block`
- When my user settings set `sandbox.filesystem.disabled`, I see no location blocked. `test_claude_sandbox_read_blocks.py::test_with_filesystem_isolation_disabled_nothing_is_covered`
- When only my project settings set `sandbox.filesystem.disabled`, I see the blocks still counted and that it has no effect there. `test_claude_sandbox_read_blocks.py::test_a_project_filesystem_disabled_has_no_effect`
- When `permissions.blockReadsOutsideWorkingDirectories` is set, I see that stay-safe didn't count it and why, and the result is the same as without it. `test_claude_sandbox_read_blocks.py::test_the_outside_reads_block_is_never_counted_and_says_so`
- When a location isn't blocked and I have `Read` deny rules or `sandbox.credentials`, I see that stay-safe didn't check whether they block it. `test_claude_sandbox_read_blocks.py::test_read_deny_rules_and_credentials_are_named_as_unchecked`
- When the sandbox is off or a settings file wasn't inspected, I see no such line. `test_claude_sandbox_read_blocks.py::test_no_line_when_the_sandbox_is_off_or_a_file_could_not_be_read`
- When I select several files, each file with the sandbox on gets its own line. `test_claude_sandbox_read_blocks.py::test_selected_files_each_get_their_own_line`
- When my project's `.claude/settings.json` denies `**/.env` or `./**/.env`, any of my settings files denies `/`, or one denies `~/**/.env` or `~/` and the project lies in my home folder, I see `.env` files in this project counted as blocked, what to add for the rest, and none of my paths. `test_claude_sandbox_project_env.py::test_a_project_env_deny_counts_this_projects_env_files`
- When an `allowRead` entry could reach into the project (a project-relative path, a path inside the project or a wildcard that could match it), I don't see `.env` files in this project counted, and I see that `allowRead` can re-open them; for an absolute path stay-safe can't place, I see that it couldn't confirm the block. `test_claude_sandbox_project_env.py::test_an_allow_entry_that_could_reach_the_project_keeps_its_env_files_uncounted`
- When `allowRead` is wider than the project or lies outside it, I still see `.env` files in this project blocked. `test_claude_sandbox_project_env.py::test_a_wider_or_unrelated_allow_keeps_the_project_block`
- When an `allowRead` entry wider than a `**/.env`, `./**/.env` or `~/**/.env` deny covers this project's or my home folder's `.env` files, I see them blocked and that on macOS before Claude Code v2.1.236 sandboxed commands can still read them. `test_claude_sandbox_project_env.py::test_a_wider_allow_over_a_wildcard_env_deny_names_the_macos_version`
- When stay-safe can't determine my home folder, I don't see `~/` entries counted for this project, and I see that a `~/` `allowRead` entry can re-open its `.env` files. `test_claude_sandbox_project_env.py::test_with_the_home_folder_unknown_home_entries_dont_count_for_the_project`
- When only my user settings deny `**/.env`, which means `~/.claude`, or `~/**/.env` is denied but the project lies outside my home folder, I don't see this project's `.env` files counted, and I see that I can add `**/.env` to the project's `.claude/settings.json` to block them. `test_claude_sandbox_project_env.py::test_a_user_settings_env_pattern_does_not_count_for_the_project`
- When no project settings file was inspected, or I select files with `--config`, the line names only the home-folder locations. `test_claude_sandbox_project_env.py::test_without_project_settings_the_line_names_only_the_home_folder`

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

### Codex: Helpers and shared credentials

- When I disable a server that starts the same program as my notifications, I see that the notification can still call it. `test_keep_or_change.py::test_disabling_the_server_leaves_a_notification_that_starts_the_same_program`
- When I give a server a named environment, I see which machine to identify before checking the program. `test_keep_or_change.py::test_a_server_in_an_unknown_environment_directs_the_check_to_its_actual_host`
- When I remove only an HTTP server's header helper, I see that the server stays enabled and may lose its authentication. `test_keep_or_change.py::test_http_header_helper_advice_distinguishes_authentication_from_disabling_tools`
- When I give two programs the same server name, I can see which configured path points inside the Codex app bundle without exposing either program or guessing its purpose. `test_keep_or_change.py::test_helper_location_does_not_identify_its_purpose_or_publisher`
- When I turn off one of two helpers, I see which capability I give up and which helper still has findings. `test_keep_or_change.py::test_removing_the_notification_or_disabling_the_server_affects_only_that_helper`
- When I move the token out of my settings file, I see that moving it does not revoke it or erase earlier copies. `test_keep_or_change.py::test_moving_a_bearer_token_protects_future_copies_without_revoking_it`

### Codex: Saved approvals

- When I remove one saved approval, I see that another rule can still allow the command. `test_keep_or_change.py::test_removing_one_of_two_overlapping_saved_approvals_leaves_the_other_finding`
- I see how to check whether Codex used each saved approval when stay-safe skips a line in its file. `test_plain_findings.py::test_unchecked_rules_put_the_startup_check_beside_each_saved_approval`
- I get this startup check only when the same file contains a saved approval and an unchecked line. `test_plain_findings.py::test_startup_check_needs_both_an_approval_and_unchecked_lines_in_its_file`

### Codex: Apps

- When I leave a named app to inherit its approval mode, I see which template supplied it. `test_connected_tool_approval.py::test_inherited_app_approval_names_the_template_until_the_app_sets_its_own_mode`
- I get a finding from `apps._default` and its advice says it covers apps my file doesn't name. `test_what_to_do.py::test_app_template_findings_cover_apps_the_file_does_not_name`

### Codex: Environment

- When I run the manual command in the local usage guide, I see variable names even when their values span several lines. `test_what_to_do.py::test_environment_check_lists_variable_names_without_values`
- When I read the environment warning, I see how to check a command in the Codex session I want to inspect. `test_what_to_do.py::test_environment_warning_offers_the_private_check_in_the_selected_session`

### Codex: Hooks that fail

- When a Codex `PreToolUse` command hook sets no `onFailure` or sets `"continue"`, the hook's finding says that when the hook fails to start, errors, times out or answers in a form Codex doesn't accept, Codex runs the tool call anyway. `test_codex_hook_failure.py::test_a_pretooluse_hook_without_onfailure_says_a_failed_check_lets_the_call_run`
- That finding suggests `onFailure = "block"` for Codex 0.173.0 or later. `test_codex_hook_failure.py::test_a_pretooluse_hook_without_onfailure_says_a_failed_check_lets_the_call_run`
- That finding says a hook Codex skips, such as an untrusted project hook, doesn't run at all. `test_codex_hook_failure.py::test_a_pretooluse_hook_without_onfailure_says_a_failed_check_lets_the_call_run`
- When I add `onFailure = "block"` to that hook, the next scan says a failed check stops the call, and the hook keeps its finding. `test_codex_hook_failure.py::test_my_story_adding_onfailure_block_says_a_failed_check_stops_the_call`
- When some of my `PreToolUse` hooks set `onFailure = "block"` and others don't, in one group or in separate groups, I see that the others let the call run. `test_codex_hook_failure.py::test_hooks_with_and_without_block_say_which_ones_let_the_call_run`
- When a background (`async = true`) command hook sits beside hooks that set `onFailure = "block"`, the report never says a failed check stops the call; it says the background hook can't stop the call. `test_codex_hook_failure.py::test_a_background_hook_beside_blocking_hooks_never_says_a_failed_check_stops_the_call`
- An MCP tool hook on `PreToolUse` gets the same failure behavior in Your setup. `test_codex_hook_failure.py::test_an_mcp_tool_hook_shows_its_failure_behavior_in_my_setup`
- When a `PreToolUse` hook's `onFailure` is anything other than `"continue"` or `"block"`, I see it under Not checked, and the report gives no failure text for my `PreToolUse` hooks. `test_codex_hook_failure.py::test_an_unknown_onfailure_value_is_not_checked`
- Background command hooks on their own, hooks on other events, prompt and agent handlers, empty commands, and MCP tool hooks with an empty `server` or `tool` get no failure text. `test_codex_hook_failure.py::test_hooks_that_cannot_stop_a_call_get_no_failure_text`

### Claude Code: Permissions

- When I review a broad Bash allowance, I see where to turn off the sandbox approval that could still let eligible commands run without asking after I remove the rule. `test_claude_advice.py::test_bash_allowance_edit_names_the_remaining_sandbox_approval`
- When I have both sandbox auto-approval and a narrower Bash rule, I see a reminder to check for overlapping rules in the broad allowance advice. `test_claude_advice.py::test_broad_bash_advice_keeps_the_overlap_reminder_with_sandbox_auto_approval`
- When I set sandboxed Bash commands to use regular permission checks, I see how to remove my broad Bash allowance without an unnecessary sandbox edit. `test_claude_advice.py::test_sandbox_edit_applies_only_to_a_broad_bash_allowance_with_both_options_on`
- When I select my Bash allowance and sandbox settings as separate files, I see advice for the allowance based only on its own file. `test_claude_advice.py::test_separately_selected_sandbox_does_not_change_bash_allowance_advice`
- When I remove a Bash or WebFetch allow rule, I see that other rules can still allow the action. `test_keep_or_change.py::test_claude_allow_edits_withdraw_only_the_chosen_bash_or_fetch_allowance`
- I get advice for each Claude Code finding, naming the setting to change and how to check it. `test_claude_advice.py::test_each_claude_code_finding_says_what_to_change_where_and_how_to_check`
- When I write a Bash allow rule with `:*` before the end, such as `Bash(git:* push)`, I see that Claude Code reads that `:*` as text and how to write the rule if I meant a wildcard, with the rest of the rule withheld. `test_claude_advice.py::test_a_bash_rule_with_a_colon_wildcard_before_the_end_says_claude_code_reads_it_as_text`
- I see how to remove broad WebFetch access without adding sandbox hosts, with the versions that honor a domain wildcard. `test_claude_advice.py::test_all_domain_rule_gets_broad_advice_and_distinct_evidence`
- I see that the auto-mode edit applies to user settings when I select a Claude Code settings file. `test_claude_advice.py::test_auto_mode_edit_is_conditional_on_user_settings`

### Claude Code: Switching out of auto or bypass mode

- When I leave bypass mode in a Claude Code settings file, I see whether its sandbox settings can still let eligible Bash commands run without a prompt. `test_claude_advice.py::test_switching_mode_explains_the_sandbox_approval_left_in_each_file`
- When I discover sandbox auto-approval in another settings file, I see which setting can still let eligible Bash commands run without a prompt after I leave bypass mode. `test_claude_advice.py::test_discovery_names_the_sandbox_setting_that_survives_a_bypass_mode_edit`
- When I read the advice for leaving auto mode, I see whether eligible sandboxed Bash commands can still run without a prompt. `test_claude_advice.py::test_auto_mode_advice_identifies_bash_auto_approval_that_survives_the_edit`
- When I leave auto or bypass mode, I can tell from either JSON or Markdown which sandbox settings were checked and where an override could change the result. `test_claude_advice.py::test_auto_and_bypass_sandbox_advice_use_the_checked_files_in_json_and_markdown`
- When I switch my user settings out of bypass mode and my project's `sandbox` or `sandbox.enabled` has an invalid value, and no other discovered file denies all of Bash, I see that stay-safe can't tell whether eligible sandboxed Bash commands could still run without a prompt, and which file and setting to correct before I run it again. `test_claude_advice.py::test_an_unreadable_project_sandbox_leaves_the_bash_approval_question_open`
- When I leave auto or bypass mode and stay-safe cannot inspect the shared project settings, I know to check that file before choosing where to change sandbox approval. `test_claude_advice.py::test_an_uninspected_shared_file_changes_where_to_check_sandbox_approval_first`
- When I discover a project file that requests bypass, I see which versions can honor it and where to check what selects the session mode. `test_claude_advice.py::test_project_bypass_advice_checks_the_version_and_applicable_mode_source`

### Claude Code: Hooks

- When I have a `true` and a `pwd` startup hook side by side, I see each purpose beside its own matcher group and hook number in the overview. `test_startup_hook_choices.py::test_the_overview_pairs_each_startup_purpose_with_its_hook_number`
- When I remove one of two standard startup commands, I see the other command and WebFetch remain in the report. `test_startup_hook_choices.py::test_removing_either_startup_hook_preserves_the_other_and_can_be_undone`
- When I read how to undo removing a startup hook, I see `To undo, restore that handler in its original position.` between the instruction to remove only that handler and the instruction to rerun stay-safe. `test_startup_hook_choices.py::test_undo_restores_only_the_removed_handler`
- When I remove one of two directory hooks, I see that only the selected hook stops supplying the directory. `test_startup_hook_choices.py::test_removing_one_of_two_directory_hooks_only_stops_that_hook_from_supplying_the_directory`
- When I turn off a project startup hook, I see no recommendation to remove it. `test_startup_hook_choices.py::test_other_commands_and_disabled_hooks_do_not_get_a_placeholder_or_directory_recommendation`
- When I scan a startup hook alongside a hook that needs a separate decision or repair, I still see what removing the startup command would change. `test_startup_hook_choices.py::test_a_neighbor_requiring_its_own_advice_preserves_the_startup_decision`
- When I scan an unfamiliar startup command, I see how to stop that entry if I do not trust it. `test_startup_hook_choices.py::test_an_unrecognized_startup_command_keeps_the_trust_advice_and_its_stricter_option`
- When I have only one recognized startup hook, I see advice for that hook alone. `test_startup_hook_choices.py::test_a_single_startup_hook_is_not_offered_as_a_choice`
- When I use a matcher for a different session trigger, I see no claim that Claude receives the directory at fresh startup. `test_startup_hook_choices.py::test_only_a_group_that_matches_startup_gets_the_session_start_explanation`
- When I see a standard startup command explained, I see when the shell on Windows can change its effect. `test_startup_hook_choices.py::test_the_explanation_says_it_may_not_hold_in_powershell`
- When I remove one of two hooks for the same program, I see that the other hook can still call it. `test_keep_or_change.py::test_removing_one_of_two_hooks_keeps_the_other_call_at_the_same_event`
- When I see a plugin hook finding, the advice shows where to set that plugin's `enabledPlugins` entry to `false`. `test_plugin_advice.py::test_plugin_hook_advice_names_the_file_the_edit_and_what_turning_the_plugin_off_costs`
- I get advice for a Claude Code hook finding, naming the setting to remove and, for a project file, how to see who changed it. `test_claude_advice.py::test_program_settings_say_how_to_remove_them_and_where_to_look`
- I see what a pre-tool command hook receives and can do before deciding whether to remove its entry. `test_pretool_command_permission.py::test_one_reviewing_program_sees_arguments_and_can_stop_change_or_approve_the_call`
- A lone pre-tool command receives the matching tool's arguments even when no launcher arguments are configured. `test_pretool_command_permission.py::test_a_lone_pretool_command_receives_input_with_or_without_launcher_arguments`
- When two pre-tool command hooks can decide calls, I see which inputs each one receives. `test_pretool_command_permission.py::test_two_eligible_pretool_commands_each_receive_the_inputs_for_their_matching_calls`
- With pre-tool and permission-request hooks together, I see their shared permission once and which hooks can also block the call. `test_pretool_command_permission.py::test_mixed_hook_types_share_one_permission_explanation_and_identify_who_can_block`
- After I read about a hook and its rules in my project, I see when Claude Code runs that hook. `test_pretool_command_permission.py::test_project_trust_names_the_hook_even_after_mentioning_its_program_and_rules`
- When my project file also has hooks for other events, I see that Claude Code runs every hook in that file and which hooks receive the tool inputs. `test_pretool_command_permission.py::test_project_trust_covers_every_hook_when_the_file_also_has_hooks_for_other_events`
- I see that explanation only for a matching foreground pre-tool command hook. `test_pretool_command_permission.py::test_only_matching_foreground_pretool_commands_get_the_permission_explanation`
- When a pre-tool command hook in a settings file I select can block calls, its matcher can match `Write` or `NotebookEdit` (missing, empty, `*`, or a `|` list of tool names), and it has an `if` rule for `Edit`, I see in the Markdown, JSON and SARIF reports that Claude Code 2.1.346 was reported to skip such a hook for `Write`, and to check the path in its program; the `if` rule's path stays withheld. `test_edit_if_rule_may_skip_write.py::test_a_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report`
- When the matcher is `Edit` alone or a regular expression, the hook has no `if` rule, its `if` rule names another tool, or the hook is not on `PreToolUse`, I see no such note. `test_edit_if_rule_may_skip_write.py::test_a_hook_that_cannot_see_write_or_has_no_edit_if_rule_gets_no_write_note`
- When a pre-tool HTTP hook meets the same conditions, I see the same note once in the Markdown, JSON and SARIF reports, telling me to check the path in the service it calls; the `if` rule's path stays withheld. `test_edit_if_rule_may_skip_write.py::test_an_http_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report`
- When a pre-tool HTTP hook doesn't meet those conditions, I see no such note. `test_edit_if_rule_may_skip_write.py::test_an_http_hook_that_cannot_see_write_or_has_no_edit_if_rule_gets_no_write_note`
- When a pre-tool HTTP hook has an `if` rule, its entry tells me it runs only for tool calls that match that rule. `test_edit_if_rule_may_skip_write.py::test_an_http_pre_tool_hook_with_an_if_rule_says_in_its_entry_that_it_runs_only_for_matching_calls`
- When I rely on a pre-tool hook in my project's settings, I see how to keep it where this repository can't change it, then how to remove it. `test_keep_a_pretool_hook.py::test_a_project_hook_can_be_kept_and_moved_out_of_the_project`, `test_keep_a_pretool_hook.py::test_several_project_hooks_are_moved_together`, `test_keep_a_pretool_hook.py::test_beside_a_permission_request_hook_the_advice_counts_and_names_only_pretool_hooks`, `test_keep_a_pretool_hook.py::test_a_permission_request_hook_alone_gets_no_keep_advice`
- When it's already in my user settings, I see that I can keep it. `test_keep_a_pretool_hook.py::test_a_user_hook_can_be_kept_without_being_moved`, `test_keep_a_pretool_hook.py::test_several_user_hooks_are_kept_where_they_are`
- When stay-safe can't tell where the file lives, I see where to keep it and how to remove it. `test_keep_a_pretool_hook.py::test_a_selected_file_says_where_to_keep_the_hook_and_how_to_remove_it`, `test_keep_a_pretool_hook.py::test_several_hooks_in_selected_files_share_the_keep_advice_and_one_limit`
- When I scan in a hosted session, I see only how to remove it. `test_keep_a_pretool_hook.py::test_a_hosted_session_keeps_only_the_removal_sentence`, `test_keep_a_pretool_hook.py::test_a_selected_file_in_a_hosted_session_keeps_only_the_removal_sentence`
- The report states the managed-settings limit once, and the finding count, exit status and withheld commands stay the same. `test_keep_a_pretool_hook.py::test_the_managed_settings_limit_is_stated_once_per_report`, `test_keep_a_pretool_hook.py::test_a_plugin_hook_leaves_the_limit_for_my_own_hook`, `test_keep_a_pretool_hook.py::test_the_placement_changes_no_count_status_or_withheld_command_in_any_format`
- When my pre-tool command hook fails or times out, I see under that hook whether the call is blocked or goes ahead, and how to block it. `test_command_hook_failure.py::test_each_command_hook_explains_its_own_failure_policy`
- When a command hook is on `PostToolUse` or `PermissionRequest`, runs in the background, has an invalid `onFailure`, or is turned off by `disableAllHooks`, the scan still lists the hook and I see no sentence about what happens if it fails or times out. `test_command_hook_failure.py::test_only_valid_foreground_pretooluse_hooks_get_failure_advice`
- When a background `PreToolUse` command hook sits beside a foreground one, the scan lists both and I see failure advice only under the foreground hook. `test_command_hook_failure.py::test_a_background_hook_beside_a_foreground_hook_gets_no_failure_advice`
- When a `PreToolUse` command hook sets `args` and no `onFailure`, I see that a failure usually continues, without the Windows Git Bash exception. `test_command_hook_failure.py::test_an_exec_form_hook_gets_no_windows_shell_exception`
- When my pre-tool hook's command always succeeds, I see under that hook that a crash or an exit meant to block lets the call through, and what to change, or whom to ask. `test_hook_exit_code_hidden.py::test_a_command_that_always_exits_zero_says_a_crash_lets_the_call_through_and_what_to_change`, `test_hook_exit_code_hidden.py::test_a_plugin_hook_that_always_exits_zero_asks_its_author_for_the_change`
- When my hook's exit status can still reach Claude Code, I keep seeing the usual failure advice. `test_hook_exit_code_hidden.py::test_other_endings_and_shells_keep_the_failure_advice`
- I see only the ending of that command, and the same overview, finding count and exit status. `test_hook_exit_code_hidden.py::test_the_headline_counts_and_exit_status_stay_and_only_the_ending_of_the_command_is_shown`
- When my pre-tool HTTP hook's service fails, I see whether the call is blocked or goes ahead, and when it goes ahead, how to block it instead. `test_claude_hook_timeout.py::test_a_pretooluse_http_hook_says_what_happens_when_it_fails`, `test_claude_hook_timeout.py::test_each_http_hook_says_what_its_own_failure_does`
- Only pre-tool HTTP hooks that are valid and turned on get a failure explanation. `test_claude_hook_timeout.py::test_an_invalid_turned_off_or_other_event_http_hook_says_nothing_about_failure`

### Claude Code: Helper commands

- When I remove one SSH connection, I see that the other connection keeps its configured command. `test_keep_or_change.py::test_removing_one_ssh_connection_keeps_the_other_connection_command`
- When I open a credential helper, file suggestion or status line finding, I see the setting to remove from my user settings or the file I selected. `test_claude_advice.py::test_command_edits_name_the_user_file_or_selected_snapshot`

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
- When I select a file with a setting stay-safe can't check, I get exit status 2 and a last stderr line saying how many things were not checked and where in the report to read them. `test_status.py::test_reports_with_gaps_exit_2_and_say_how_many_things_were_not_checked`
- When I select a Codex file whose only items are config problems, I see a last stderr line that gives the config-problem count, not a count of things not checked, in Markdown, JSON and SARIF. When the file also has things not checked, the line counts each separately. `test_status.py::test_reports_with_gaps_exit_2_and_say_how_many_things_were_not_checked`
- When I run stay-safe on Codex and Claude Code settings together and each report has things it didn't check, I see one last stderr line whose count is the total of both reports and that names both reports' Not checked headings. `test_status.py::test_one_closing_line_counts_the_unchecked_things_of_every_report_in_the_run`
- When I select a Claude Code settings file with settings stay-safe can't check, I see a last stderr line that points to the report's "Claude Code not checked" heading. `test_status.py::test_claude_code_closing_line_names_the_claude_code_not_checked_heading`
- When I select a file whose settings stay-safe all supports, I get exit status 0 and nothing on stderr. `test_status.py::test_complete_reports_get_no_closing_line`
- When I pass an invalid argument, I get no report and stay-safe exits 1. `test_status.py::test_invalid_arguments_print_no_report_and_exit_1`
- When I check Claude permissions, I see that discovery checks user and project settings together and `--config` checks each file separately. `test_scope.py::test_permission_scope_distinguishes_discovery_from_explicit_files`

### Claude Code: Spending

- Whatever Claude Code settings I scan, including a cloud scan, I see one item under "What the Claude Code report can't see" and in the JSON `scope` list that says no setting read limits spending, links where each way of paying sets a limit, and says stay-safe doesn't read `claude -p` flags. `test_spend_limits.py::test_every_claude_code_report_says_its_settings_cannot_limit_spending`
- The report doesn't say whether my account has a spend limit. `test_spend_limits.py::test_the_report_does_not_say_whether_a_limit_is_set`

### Codex: What a check ruled out

- When I set `approval_policy = "on-request"` with a `read-only` or `workspace-write` sandbox, I see under "Ruled out" that Codex asks before a command runs outside the sandbox. `test_ruled_out.py::test_on_request_with_a_restricted_sandbox_rules_out_commands_without_prompts`
- When I change that file to `approval_policy = "never"` or `sandbox_mode = "danger-full-access"`, I see the `commands_without_prompts` finding and no statement that Codex asks. `test_ruled_out.py::test_on_request_with_a_restricted_sandbox_rules_out_commands_without_prompts`
- When I set `sandbox_mode` to `read-only` or `workspace-write`, I see under "Ruled out" that the sandbox limits what commands can write. `test_ruled_out.py::test_a_restricted_sandbox_rules_out_unrestricted_filesystem`
- When I change `sandbox_mode` to `danger-full-access`, I see the `unrestricted_filesystem` finding and no statement that the sandbox limits writes. `test_ruled_out.py::test_a_restricted_sandbox_rules_out_unrestricted_filesystem`
- When I give an enabled MCP server `default_tools_approval_mode = "prompt"` under `approval_policy = "on-request"`, I see under "Ruled out" that the server's tools ask before each call. `test_ruled_out.py::test_a_prompting_mcp_server_rules_out_automatic_tools`
- When I change that server, or one of its tools, to `approve`, I see the `automatic_tools` finding and no statement that its tools ask. `test_ruled_out.py::test_a_prompting_mcp_server_rules_out_automatic_tools`
- When I set that server to `auto`, disable it, or set `approval_policy = "never"`, I see no statement that its tools ask. `test_ruled_out.py::test_a_prompting_mcp_server_rules_out_automatic_tools`
- When I select a file with anything listed under "Not checked", such as an invalid setting, a hook, a `permissions` or `profiles` table, a profile selector, extra writable folders or a `features` field stay-safe doesn't read, I see that gap and no ruled-out statement for that file. `test_ruled_out.py::test_any_gap_in_a_file_blocks_every_statement_for_it`
- When I keep a `hooks.json` in the Codex folder stay-safe reads, I see that gap and no ruled-out statement for that folder's `config.toml`. `test_ruled_out.py::test_a_hooks_json_found_beside_the_config_blocks_its_statements`
- When I run a check whose only gaps are about stay-safe itself, such as its revision or one of its own files, I still see the ruled-out statements. `test_ruled_out.py::test_gaps_about_stay_safe_itself_leave_the_statements`
- When I read the same report as Markdown, plain text or JSON, I see the same ruled-out statements, and the server's address stays withheld. `test_ruled_out.py::test_markdown_plain_and_json_give_the_same_statements_without_withheld_values`
- When I scan a file that no rule matches, I still see "That doesn't mean your setup is safe" and the link to the report's full scope alongside the ruled-out statements. `test_ruled_out.py::test_a_clean_report_keeps_its_caution_and_scope`

### Codex: Skills and environments

- When I keep both skills and `environments.toml` in my Codex folder, I see both listed under "Not checked" with their contents withheld. `test_skills_and_environments.py::test_skills_and_environments_toml_each_give_their_own_gap`
- When I keep a skill under `~/.agents/skills`, I see that folder under "Not checked" even if I move my Codex home or also keep skills in `$CODEX_HOME/skills`. `test_skills_and_environments.py::test_user_skills_name_the_folder_to_review_with_either_codex_home`
- When I set `CODEX_HOME` to `~/.agents`, I see one review location for my skills. `test_skills_and_environments.py::test_one_review_location_when_codex_home_is_the_agents_folder`
- When I reach one skills folder both as my Codex skills folder and as `~/.agents/skills`, through `..`, a link or different letter case, I see one review location for my skills. `test_skills_and_environments.py::test_one_review_location_when_both_skills_paths_reach_the_same_folder`
- When I have a user skill directory the scan cannot list, I see which user skills folder it could not check. `test_skills_and_environments.py::test_unlistable_user_skills_folder_names_the_folder_it_could_not_check`
- When I keep a skill in my Codex skills folder and stay-safe can't list a folder under `~/.agents/skills`, I see both the skills gap and the folder it could not check. `test_skills_and_environments.py::test_a_found_skill_and_an_unlistable_user_skills_folder_each_give_their_gap`
- When I run stay-safe with an empty `HOME` or a home folder it cannot look up, I see that it could not check `~/.agents/skills` and how to fix that. `test_skills_and_environments.py::test_unknown_home_folder_names_the_user_skills_folder_it_could_not_check`
- When I keep my only user skill in a hidden folder under `~/.agents/skills`, I see no warning about uninspected skills. `test_skills_and_environments.py::test_user_skill_discovery_observes_the_existing_search_boundaries`
- When I link to a hidden user skill from a folder that stay-safe searches, I see `~/.agents/skills` listed under "Not checked". `test_skills_and_environments.py::test_user_skill_discovery_observes_the_existing_search_boundaries`
- When I have a short path and a longer link to the same skill in my Codex skills folder, I see the skills listed under "Not checked". `test_skills_and_environments.py::test_a_skill_in_the_skills_folder_gives_the_gap_and_exits_2`
- When I make `environments.toml` a folder in my Codex home, I see that stay-safe couldn't check it because it isn't a regular file. `test_skills_and_environments.py::test_environments_toml_that_is_not_a_file_gives_its_own_gap`
- When I link my Codex skills folder to a folder I can't open, I see that stay-safe could not check my skills. `test_skills_and_environments.py::test_permission_error_on_a_linked_skills_folder_reports_failure`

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

### Codex: Read limits on Windows

- When a Codex config file I select sets `[windows] sandbox = "elevated"`, or leaves `[windows] sandbox` unset and sets the older `elevated_windows_sandbox = true` under `[features]`, and any permission profile in it has a `"deny"` filesystem entry (or its older spelling `"none"`), I see one Not checked item saying users report that Codex can still read files outside the folders a profile allows on that sandbox, with links to `openai/codex#61669` and our reply there, marked reported, not verified, and a dummy-file check I can run. The JSON and SARIF reports carry the same links. `test_windows_read_limits.py::test_the_forum_config_says_read_limits_are_reported_not_to_hold_on_the_elevated_windows_sandbox`
- When that file has neither elevated setting, sets `[windows] sandbox = "unelevated"` (even beside the older setting), or has no `"deny"` or `"none"` filesystem entry in any profile, I see no such item. A `"deny"` outside `filesystem`, such as a network rule, doesn't count. `test_windows_read_limits.py::test_the_item_needs_the_elevated_windows_sandbox_and_a_deny_entry`
- When the item appears, I see the same findings and the same "your permission profiles" item as for that file without the `[windows]` setting. `test_windows_read_limits.py::test_the_forum_config_keeps_its_findings_and_permission_profiles_item`

## [explain_profile_settings] I can tell when a profile setting in my file would stop Codex from loading it and when that depends on how I start Codex.
Issue: https://github.com/chalkbadger/stay-safe/issues/21
Tests: [tests/explain_profile_settings/](../tests/explain_profile_settings/)

- I see why the old selector stops loading or when a named table conflicts with startup selection. `test_profiles.py::test_selector_and_named_tables_report_different_loading_conditions`
- I inspect a project file with the old selector and see how Codex treats project configuration. `test_profiles.py::test_project_file_explains_why_its_selector_can_be_ignored`
- I can check a separate profile file for settings that could override my main config. `test_profiles.py::test_migrated_profile_can_be_inspected_separately_from_the_main_config`
- When my file sets `profile` and a `profiles` value that isn't a table, I see both under "Not checked". `test_profiles.py::test_selector_does_not_hide_a_malformed_profiles_value`
- I inspect two files and see each profile message and finding attached to its own file. `test_profiles.py::test_each_snapshot_keeps_its_own_profile_message_and_settings`

## [invalid_hook_settings_say_what_to_fix] When a hook setting is invalid, I see which field to fix and no claim about what that hook can do.
Issue: https://github.com/chalkbadger/stay-safe/issues/263
Tests: [tests/invalid_hook_settings_say_what_to_fix/](../tests/invalid_hook_settings_say_what_to_fix/)

- When I give `timeout`, `async`, `asyncRewake` or `onFailure` an invalid value, I see one gap naming the field, the event, the group and each hook position, and the hook's program or network finding stays. `test_claude_hook_fields.py::test_each_malformed_field_gives_one_gap_naming_the_field_event_group_and_hook`, `test_claude_hook_fields.py::test_each_documented_hook_type_gives_a_gap_for_a_malformed_failure_setting`, `test_claude_hook_fields.py::test_a_malformed_failure_setting_on_an_mcp_tool_hook_is_named`, `test_claude_hook_fields.py::test_markdown_tells_the_reader_which_hooks_to_repair`, `test_claude_hook_fields.py::test_a_timeout_of_zero_or_less_says_to_set_a_number_above_zero`, `test_claude_hook_fields.py::test_a_failure_setting_of_null_or_in_another_case_is_invalid`
- When I give one hook two invalid fields, I see a gap for each. `test_claude_hook_fields.py::test_one_hook_with_two_invalid_fields_gets_a_gap_for_each`
- When I give `timeout`, `async`, `asyncRewake` or `onFailure` an invalid value, I see how to repair that field in its gap and in the hook's entry. `test_claude_hook_fields.py::test_each_field_gap_and_hook_entry_give_the_repair_for_that_field`
- When I set a group's `matcher` to something other than text, I see one gap naming the group, each of its hooks marked invalid, and a repair that fits the event or says the event has no matcher. `test_claude_hook_fields.py::test_a_malformed_matcher_marks_each_child_invalid_and_drops_its_approval_claim`, `test_claude_hook_fields.py::test_a_malformed_matcher_repair_fits_the_event`, `test_claude_hook_fields.py::test_every_event_gets_the_matcher_advice_the_pinned_table_gives_it`, `test_claude_hook_fields.py::test_an_event_without_matcher_support_says_claude_code_documents_none`
- When I give a hook an invalid field, I see no claim that it can approve tool calls, and a valid hook beside it keeps its claim. `test_claude_hook_fields.py::test_every_malformed_field_drops_the_approval_claim_on_command_and_http_hooks`, `test_claude_hook_fields.py::test_a_malformed_async_hook_keeps_its_finding_and_drops_the_decision_claim`, `test_claude_hook_fields.py::test_two_malformed_hooks_share_one_gap_and_the_valid_sibling_keeps_its_claim`
- When I give an invalid field to a hook type our Claude Code run covered, I see that Claude Code skipped such a hook in our test; for other hook types, I see that stay-safe can't tell whether it runs. `test_claude_hook_fields.py::test_an_untested_hook_type_gets_no_claim_about_the_live_run`
- When I turn that hook off with `disableAllHooks`, I still see the gap and no note about running. `test_claude_hook_fields.py::test_a_disabled_hook_with_a_malformed_async_keeps_its_gap_and_drops_the_skip_note`
- When I use `timeout`, `async`, `asyncRewake`, or `onFailure`, I see a gap for that field only if the hook type uses it and its value is invalid. `test_claude_hook_fields.py::test_valid_field_values_give_no_gap`, `test_claude_hook_fields.py::test_fields_a_hook_type_does_not_document_are_not_checked_on_it`
- When I configure several hooks, or a hook with an invalid field, I see one entry per hook with its edit and where to make it. `test_claude_hook_fields.py::test_the_two_hook_sample_gives_each_hook_its_own_entry`
- When I give a hook an invalid optional field, I see which entry to repair and whether a matching hook was skipped in our test. `test_skipped_hook_fields.py::test_each_invalid_field_names_its_hook_and_limits_skip_evidence_to_observed_types`, `test_claude_hook_fields.py::test_each_optional_field_gap_says_what_to_use_and_that_our_run_skipped_such_a_hook`
- When I repair a field, I see the same independent findings and gaps as when I omit it. `test_skipped_hook_fields.py::test_repair_clears_only_the_field_gap_and_other_hook_types_ignore_the_field`
- When I give an HTTP hook a header value or a variable name of the wrong type, I see which field to repair. `test_skipped_hook_fields.py::test_container_fields_check_members_and_allow_empty_containers`
- When I remove the hook named in the decision warning, I see only the invalid sibling left to repair in that finding. `test_skipped_hook_fields.py::test_removing_only_the_decision_hook_leaves_the_invalid_shell_to_fix`
- When I configure an invalid hook beside a valid one, I see which hook to repair and what the valid hook can do. `test_skipped_hook_fields.py::test_invalid_hook_is_configured_only_and_valid_sibling_keeps_its_effect_and_edit`
- When I configure an invalid network or MCP tool hook, I see its configured destination remains subject to review. `test_skipped_hook_fields.py::test_http_finding_and_mcp_gap_do_not_say_the_invalid_hook_sends_or_calls`
- When I disable a hook with an invalid field, I see its repair without a claim about running it. `test_skipped_hook_fields.py::test_disabled_hook_keeps_its_repair_without_a_runtime_note`
- When I configure two invalid fields on one hook, I see which field has a recorded skip and which has an unknown outcome. `test_skipped_hook_fields.py::test_one_hook_keeps_observed_and_unobserved_field_outcomes_separate`
- When I export a field warning to SARIF, I see whether the affected hook was skipped in our test. `test_skipped_hook_fields.py::test_sarif_gap_distinguishes_a_recorded_prompt_skip_from_an_unverified_agent`

## [fix_codex_server_settings] When stay-safe flags a Codex server's `enabled` or `http_headers` setting, I see what to edit.
Issue: https://github.com/chalkbadger/stay-safe/issues/347
Tests: [tests/fix_codex_server_settings/](../tests/fix_codex_server_settings/)

- When I remove the quotes from `enabled = "false"` for one Codex server, I see the same edit suggested only for servers that still need it. `test_server_settings.py::test_fixing_server_switches_one_at_a_time_removes_only_the_completed_edits`
- When I change a Codex server's `enabled` setting from `"false"` to `false`, I see that server listed as off. `test_server_settings.py::test_fixing_server_switches_one_at_a_time_removes_only_the_completed_edits`
- When I set `enabled = "true"` for a Codex server, I see how to turn it on by removing the quotes. `test_server_settings.py::test_quoted_true_shows_the_unquoted_edit_to_turn_the_server_on`
- When I give a Codex server an `enabled` value the report cannot interpret as on or off, I see how to turn it off with `enabled = false` or on with `enabled = true`. `test_server_settings.py::test_an_unrecognized_switch_value_offers_both_unquoted_choices`
- When I put quotes around a Codex server's `enabled` value and the report withholds its name, I see the server table number in the suggested edit. `test_server_settings.py::test_server_switch_edits_for_private_names_identify_the_table_without_revealing_the_name`
- When I add `http_headers` to a Codex server that uses `command`, I see the instruction to remove `http_headers` under "Problems in your config file" before the findings. `test_server_settings.py::test_rejected_server_header_opens_with_the_edit_and_counts_once`
- When I remove `http_headers` from an enabled Codex server that uses `command`, I see the finding that the server can start a program. `test_server_settings.py::test_fixing_only_the_header_keeps_the_folder_question_and_reveals_the_program`
- When I remove the rejected `http_headers` setting but leave `sandbox_mode` unset, I still see how to check writable folders with `/status`. `test_server_settings.py::test_fixing_only_the_header_keeps_the_folder_question_and_reveals_the_program`
- When I compare writable-folder advice for Codex files with `sandbox_mode` unset, I see the instruction to fix the file first only for the file with rejected `http_headers`. `test_server_settings.py::test_only_the_file_with_the_rejected_header_gets_the_repair_first_instruction`

## [hook_fields_follow_the_docs] When I add an unknown field or one meant for another hook type, I see the same hook findings and inspection gaps, except for `args`.
Issue: https://github.com/chalkbadger/stay-safe/issues/297
Tests: [tests/hook_fields_follow_the_docs/](../tests/hook_fields_follow_the_docs/)

- When I compare the fields stay-safe knows for each hook type with the pinned reference tables, I see the same fields, including `continueOnBlock` for prompt hooks only. `test_claude_hook_field_table.py::test_each_hook_type_has_the_fields_the_pinned_tables_document_and_no_others`
- When I give a hook a field the reference documents only for other hook types, other than `args`, I see the same hook findings and inspection gaps as without it. `test_claude_hook_field_table.py::test_a_field_documented_only_for_other_hook_types_leaves_the_report_unchanged`
- When I give a hook a field name the reference doesn't list, I see the same hook findings and inspection gaps as without it. `test_claude_hook_field_table.py::test_a_field_name_the_reference_does_not_list_leaves_the_report_unchanged`

## [find_claude_saved_credentials] I can find the Claude Code Bash approval that may contain a credential without revealing its value.
Issue: https://github.com/chalkbadger/stay-safe/issues/430
Tests: [tests/find_claude_saved_credentials/](../tests/find_claude_saved_credentials/)

- When I replace a literal password, bearer value or token or secret assignment in a supported Bash command with a variable reference, I still see the approval and its credential warning clears. `test_approvals.py::test_each_literal_warns_and_its_variable_reference_leaves_the_approval_visible`
- When I save a credential in a Bash approval that ends in `:*`, I see the same warning as for the form that ends in ` *`, also when a deny rule blocks Bash. `test_approvals.py::test_a_trailing_colon_wildcard_warns_like_a_space_wildcard`
- When I view a report about a `:*` approval that holds a credential, I see no stored value and no suggestion to have an agent show the rule. `test_approvals.py::test_every_format_keeps_a_colon_wildcard_value_out_and_never_asks_an_agent_to_show_the_rule`
- When I save an approval with a port number or another argument outside the literal check, I see the ordinary approval finding. `test_approvals.py::test_similar_commands_without_a_stored_credential_keep_only_their_approval`
- When I move an approval in a file with an ask or deny rule, I see the credential warning move to that file's new rule position. `test_approvals.py::test_warning_tracks_its_original_list_position_even_with_competing_rules`
- When I view the warning in the terminal, Markdown, JSON, SARIF or the saved page, I see the affected approval identified without its private command or value. `test_approvals.py::test_each_output_locates_the_rule_and_keeps_its_private_contents_out`
- When I scan a project with a local settings file, I see its Bash credential warning only after I select the file for inspection. `test_approvals.py::test_discovery_warns_for_files_read_and_selecting_the_local_file_checks_its_approvals`

## [share_without_exposing_secrets] My report withholds commands, addresses, tokens and environment values; names need checking before sharing.
Issue: https://github.com/chalkbadger/stay-safe/issues/1
Tests: [tests/share_without_exposing_secrets/](../tests/share_without_exposing_secrets/)

- When I check headers locally, I can share any report format without exposing private header names or values. `test_header_privacy.py::test_checked_header_values_and_private_names_stay_out_of_every_cli_output`

- When I share a report for a server in a named environment, I see the server name while the environment ID and command stay private in every report format. `test_report.py::test_named_environment_and_command_are_withheld_in_all_report_formats`
- When I share a report about a command or URL on the reserved Apps server, I see neither private value in any format. `test_apps_server_transport.py::test_reserved_server_transport_values_are_withheld_in_each_format`
- I inspect files containing private values and none appear in the report. `test_report.py::test_report_excludes_private_values`
- I see names as written, with a reminder to check them before sharing. `test_report.py::test_names_are_shown_as_written_and_the_report_says_to_check_them`
- I use names containing markup and the saved page shows text, not executable content or unintended links. `test_page.py::test_names_with_html_characters_are_shown_as_written_not_as_markup`
- I inspect Claude Code settings containing commands, domains and environment values, and none appear in the report. `test_claude_report.py::test_claude_code_report_excludes_private_values`
- The program names my report may show from a saved approval are exactly the list in the Codex meanings document. `test_rules_file.py::test_shown_program_names_are_the_list_in_the_meanings_document`
- A project's Claude Code settings hold hooks of every kind, an allowlist and an undocumented event, and none of their commands, URLs, prompts, matchers, `if` rules, `args` or event names appear in the terminal, Markdown, saved page or JSON; the JSON has no internal facts. `test_claude_report.py::test_project_program_commands_stay_withheld_in_every_format`

## [export_private_sarif] I can share findings and inspection gaps in SARIF. Configuration names can appear in the export. Private input paths and command details are withheld.
Issue: https://github.com/chalkbadger/stay-safe/issues/204
Tests: [tests/export_private_sarif/](../tests/export_private_sarif/)

- When the inspection is complete and finds nothing, I get a SARIF 2.1.0 report with no results or warnings, and stay-safe exits 0. If my selected rules file is missing, I still get a report with no results. It warns me about the missing file, and stay-safe exits 2. `test_sarif.py::test_complete_and_gaps_only_reports_distinguish_an_empty_result_from_incomplete_inspection`
- Each finding includes its rule ID, explanation and logical entry ID. When stay-safe knows its source revision, it links to the rule at that revision. If the revision is unknown, the finding appears without a link. `test_sarif.py::test_each_risk_keeps_its_rule_explanation_and_logical_entry_and_each_gap_is_a_warning`
- Each agent's run contains only its own findings and unchecked items. `test_sarif.py::test_two_agents_keep_their_own_results_and_notifications`
- The export withholds private input paths, commands, arguments, addresses and environment and header values. `test_sarif.py::test_private_inputs_stay_withheld_throughout_the_document`
- When I opt in and select a config whose path and contents match the index and HEAD, I see the repository-relative path and line for an explicit setting in SARIF. `test_repo_locations.py::test_only_an_opted_in_tracked_selected_config_shows_its_relative_uri_and_setting_line`
- When I select a newly staged file or a staged edit, I see its findings with logical IDs until I commit it. An unrelated staged change keeps my committed file's verified line. `test_repo_locations.py::test_head_verification_is_per_path_and_rejects_staged_additions_and_edits`
- When only some of my findings have verified lines, I see how many lack locations. The SARIF warning identifies those findings by rule and logical entry ID. `test_repo_locations.py::test_one_of_two_findings_without_a_line_is_identified_in_the_warning`
- When my file differs from its staged contents, I see the finding with its logical ID. If none of my findings has a verified line, I see a warning without a filename. `test_repo_locations.py::test_dirty_content_warns_without_a_path_and_reverting_restores_the_line`
- When I discover a config automatically or select a file outside the checkout or outside the index, I see no physical path for it. `test_repo_locations.py::test_discovery_and_selected_files_outside_the_index_or_checkout_keep_paths_private`
- When I run `--format sarif --save`, I see only a message that the options cannot be used together, no HTML page is created, and stay-safe exits 1. `test_sarif.py::test_save_rejects_sarif_before_writing_any_report`

## [anyone_can_recheck_a_report] I can identify the code that made a report and reproduce it from the same files.
Issue: https://github.com/chalkbadger/stay-safe/issues/4
Tests: [tests/anyone_can_recheck_a_report/](../tests/anyone_can_recheck_a_report/)

- I see the source revision, with evidence links fixed to that revision. `test_revision.py::test_reports_show_expected_commit_hashes_and_evidence_in_both_formats`
- From an unzipped release, I can follow numbered and separate incident links to the archived commit in both JSON and Markdown. `test_release_archive.py::test_unzipped_archive_links_numbered_and_separate_incidents_in_one_finding`
- I rerun the same code on the same files and get the same report. `test_repeatable.py::test_report_is_deterministic`
- I edit source files and their fingerprints change without claiming a new commit. `test_revision.py::test_local_edits_change_hashes_but_never_claim_a_clean_checkout`
- I run without an identifiable revision and see that gap instead of unverified source links. `test_revision.py::test_unknown_revision_cli_withholds_links_and_preserves_findings`
- I add or remove a cited incident while a Codex or Claude Code report runs, and the report's fingerprint, links and gaps all describe the same catalog; the next report shows the change. `test_catalog_snapshot.py::test_a_catalog_change_during_a_report_matches_one_control_and_the_next_report_sees_it`
- I run a report and stay-safe opens each incident file once for both the fingerprint and the links; I edit any incident, cited or not, and the next report's fingerprint changes. `test_catalog_snapshot.py::test_one_report_reads_each_catalog_file_once_and_the_next_report_sees_changes`
- From a checkout or an installed wheel, I can follow numbered and separate incident links at the reported commit, see a gap for missing or unreadable evidence, and recalculate the fingerprint from the files. `test_catalog_snapshot.py::test_checkout_and_installed_wheel_keep_links_gaps_and_an_inventory_digest`, `test_catalog_snapshot.py::test_a_separate_incident_file_i_cannot_open_gives_a_gap_in_checkout_and_wheel`

## [find_feedback] I can report a problem, suggest an idea or challenge a finding without sharing private files.
Issue: https://github.com/chalkbadger/stay-safe/issues/53
Tests: [tests/find_feedback/](../tests/find_feedback/)

- I find feedback links in readable reports while JSON stays machine-readable. `test_feedback.py::test_reports_link_once_and_json_stays_a_document`
- I get an argument error and can find feedback without exposing private arguments. `test_feedback.py::test_argument_errors_link_once_without_echoing_private_arguments`
- I can provide the context for a problem, idea or challenge without attaching a report. `test_forms.py::test_forms_collect_context_without_requiring_a_report`
- I see how to share a warning containing a private name in the field that asks for the finding. `test_forms.py::test_finding_field_explains_how_to_share_a_warning_with_private_names`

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

## [check_open_cases] I can check which open Codex reporting bugs still reproduce.
Issue: https://github.com/chalkbadger/stay-safe/issues/316
Tests: [tests/check_open_cases/](../tests/check_open_cases/)

- When I run the open cases, I see a result for each probe and control twice in each report format. `test_command.py::test_command_reports_every_probe_and_control_twice_in_each_format`
- When I fix a probe that checks a setting or a rule declaration, I see that its recorded bug no longer reproduces. `test_verdicts.py::test_fix_is_named_only_for_the_issue_specific_result`
- When I get a different wrong answer for a setting or rule declaration, I see it identified separately. `test_verdicts.py::test_fix_is_named_only_for_the_issue_specific_result`
- When I get an extra warning on a clean control, I see which finding changed its result. `test_verdicts.py::test_controls_reject_spurious_and_missing_findings_even_at_exit_zero`
- When I lose the saved-approval finding for a compact rule, I see the control fail. `test_verdicts.py::test_controls_reject_spurious_and_missing_findings_even_at_exit_zero`
- When I cannot obtain a report, I see whether the scanner crashed, the input was skipped or the report was unreadable. `test_verdicts.py::test_missing_pair_crash_and_unreadable_report_have_separate_failing_results`
- When I run a case twice, I get a fresh home and working directory for each scan. `test_verdicts.py::test_scanner_cannot_inherit_settings_contact_services_or_start_a_child`
- When I run a scanner that tries to start a program or use the network, I see it stopped. `test_verdicts.py::test_scanner_cannot_inherit_settings_contact_services_or_start_a_child`
- When I run the corpus, I can see that each scanner input contains the setting from its issue. `test_inputs.py::test_scanner_receives_the_six_issue_inputs_and_their_one_setting_controls`
- When I replace a probe with its clean control, I see the identical inputs reported as an error. `test_verdicts.py::test_copying_a_clean_control_over_its_probe_fails_the_run`
- When I change the saved-approval explanation tracked by issue 252, I see the change flagged for review in that issue. `test_verdicts.py::test_a_changed_saved_approval_explanation_points_to_252_without_judging_the_wording`
- When I get a load error that repeats the malformed value, I see that the probe still gives a wrong answer. `test_verdicts.py::test_load_error_with_the_supplied_invalid_value_is_still_wrong`
- When I replace a boolean control with the integer zero, I see the input rejected. `test_inputs.py::test_a_numeric_zero_is_rejected_in_either_boolean_control`
- When I get a different result on the second scan, I see which run changed. `test_verdicts.py::test_an_early_failure_on_the_second_scan_survives_all_later_passes`
- When I get a failing result followed by passing scans, I still get a failing exit status. `test_verdicts.py::test_an_early_failure_on_the_second_scan_survives_all_later_passes`
- When I add a pair outside the run inventory, I see its issue named and the check fails. `test_verdicts.py::test_pairs_outside_the_required_inventory_are_named_and_fail_the_check`
- When I get the required Calendar reviewer load error alongside its configured findings, I see that the reviewer bug no longer reproduces. `test_verdicts.py::test_invalid_calendar_reviewer_can_keep_both_calendar_findings`
- When I mistype the corpus option, I see the unknown argument and a usage error. `test_command.py::test_unknown_option_names_the_typo_without_running_any_tests`
- When I get a changed explanation for the identifiable saved approval alongside another report change, I still see the wording change flagged. `test_verdicts.py::test_identifiable_approval_wording_changes_are_reported_alongside_other_changes`

## [independent_incidents] I can add an incident and cite it without renumbering when another incident merges first.
Issue: https://github.com/chalkbadger/stay-safe/issues/681
Tests: [tests/independent_incidents/](../tests/independent_incidents/)

- I merge two additions on the same topic in either order and both files pass the catalog check with their original IDs and text. `test_incidents.py::test_parallel_additions_keep_both_ids_and_text_in_either_order`
- I can reach the folder for new reports from the numbered catalog. `test_incidents.py::test_catalog_points_to_the_incident_directory`
- I see the check name the offending incident when its heading, title length or source is invalid. `test_incidents.py::test_invalid_separate_entries_fail_the_catalog_check`
- When I include a placeholder filename or an unrelated file alongside a valid addition, the check rejects the change and names the file. `test_incidents.py::test_valid_addition_does_not_hide_a_placeholder_or_unrelated_file`
- I can extend a published description. `test_incidents.py::test_published_field_accepts_a_body_extension_but_keeps_its_label`
- When I change a published field label, the check rejects the edit and names the incident. `test_incidents.py::test_published_field_accepts_a_body_extension_but_keeps_its_label`
- I can add another source to a published file but the check rejects replacing its title or removing the file. `test_incidents.py::test_existing_file_accepts_an_extra_source_but_rejects_replacement_and_removal`
- I can mix numbered and separate additions up to three in one change and see the fourth rejected. `test_incidents.py::test_one_limit_covers_numbered_and_separate_entries`
- I follow both kinds of incident link at the reported revision in Markdown and JSON from Codex and Claude Code, using either source or a wheel. `test_incidents.py::test_checkout_and_wheel_link_both_kinds_and_fingerprint_new_evidence`
- When I edit a separate incident in either copy, the report fingerprint changes. `test_incidents.py::test_checkout_and_wheel_link_both_kinds_and_fingerprint_new_evidence`
- When I remove that incident, I see a citation gap and the numbered link remains. `test_incidents.py::test_checkout_and_wheel_link_both_kinds_and_fingerprint_new_evidence`
- When I switch revisions and rebuild a wheel in place, its report fingerprint matches the checkout I just built. `test_incidents.py::test_rebuilt_wheel_matches_the_current_checkout`
