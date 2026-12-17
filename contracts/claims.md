# stay-safe claims

## Contents

### Run a scan

- [Run without an agent and find a compatible Python](#runs_without_a_coding_agent-i-can-run-stay-safe-without-an-agent-and-get-guidance-if-my-python-is-too-old)
- [Scan Codex and Claude Code together or choose one with `--agent`](#check_every_installed_agent-i-can-check-my-codex-and-claude-code-settings-in-one-run-or-choose-one-agent-with---agent)
- [See what changes when you scan or save a report](#nothing_in_my_setup_changes-stay-safe-leaves-my-settings-unchanged-it-writes-the-report-to-a-file-only-when-i-use---save)

### Read the report

- [Jump from the overview to a finding](#overview_lists_findings_first-i-can-scan-the-report-and-reach-each-findings-details)
- [Identify configured settings, saved approvals and defaults](#see_every_connection_and_setting-i-see-supported-settings-and-saved-approvals-from-my-files-with-defaults-identified)
- [Find the setting that triggered a warning](#each_risk_shows_its_cause-each-warning-identifies-the-setting-and-evidence-behind-it)
- [Find the suggested fix for a finding](#findings_say_what_to_do-each-finding-explains-what-is-wrong-and-what-i-can-do)
- [See what still needs checking](#understand_inspection_limits-i-can-tell-what-the-report-establishes-and-what-needs-further-checking)
- [Follow a rule to its evidence and challenges](#follow_rule_evidence-i-can-follow-a-finding-to-its-rules-evidence-and-challenges)

### Check specific settings

- [Find where commands can reach your credentials](#see_where_commands_reach_credentials-i-see-where-commands-can-reach-my-credentials-without-the-report-showing-them)
- [See what Claude Code can do without asking](#see_what_claude_code_does_without_asking-i-see-what-claude-code-can-do-without-asking-me-including-in-auto-mode)
- [See what your sandbox actually stops](#see_what_the_sandbox_stops-i-see-what-my-sandbox-actually-stops)
- [See what your hooks can do](#see_what_my_hooks_can_do-i-see-what-my-hooks-can-do)
- [See what plugins and MCP servers add](#see_what_plugins_and_mcp_servers_add-i-see-what-my-plugins-and-mcp-servers-add)
- [See when Codex won't load your settings](#see_when_codex_skips_my_settings-i-see-when-codex-wont-load-my-settings)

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

- Git or ZIP quickstart from my project: my project's `SessionStart` hook in the report. ([#339](https://github.com/chalkbadger/stay-safe/issues/339)) <!-- test_readme.py::test_git_and_zip_quickstarts_report_the_hook_in_my_project -->
- Git or ZIP quickstart: no new files in my home folder after the scan. ([#339](https://github.com/chalkbadger/stay-safe/issues/339)) <!-- test_readme.py::test_git_and_zip_quickstarts_report_the_hook_in_my_project -->
- Claude Code Cloud quickstart, checkout not found or scanner not fetched: "No scan ran." ([#300](https://github.com/chalkbadger/stay-safe/issues/300)) <!-- test_readme.py::test_cloud_quickstart_distinguishes_stopped_setup_from_scanner_status -->
- Claude Code Cloud quickstart with `permissions.allow` set to a number: "It isn't a list" in the report. ([#300](https://github.com/chalkbadger/stay-safe/issues/300)) <!-- test_readme.py::test_cloud_quickstart_distinguishes_stopped_setup_from_scanner_status -->

### Installing and running the stay-safe package
Tests: [test_package.py](../tests/runs_without_a_coding_agent/test_package.py)

- Virtual-environment commands from the usage guide: my project's `SessionStart` hook in the report. ([#517](https://github.com/chalkbadger/stay-safe/issues/517)) <!-- test_package.py::test_usage_guide_virtual_environment_commands_run_the_installed_scanner -->
- Full-path command after a pip `--user` install, in a project with its own `stay_safe` folder: the installed scanner's report. ([#518](https://github.com/chalkbadger/stay-safe/issues/518)) <!-- test_package.py::test_usage_guide_full_path_command_runs_the_user_install_not_project_code -->
- Installed package and checkout on the same Codex settings file: the same terminal report. <!-- test_package.py::test_wheel_and_sdist_keep_report_resources_revision_and_safe_current_directory_save -->
- `--save` with the installed package: `stay-safe-report.html` in the folder where I ran the command. <!-- test_package.py::test_wheel_and_sdist_keep_report_resources_revision_and_safe_current_directory_save -->
- pip install for Python 3.8: the two error lines the usage guide quotes. ([#519](https://github.com/chalkbadger/stay-safe/issues/519)) <!-- test_package.py::test_pip_prints_the_quoted_error_for_a_python_older_than_the_package_supports -->

### Supported and unsupported Python versions
Tests: [test_python_compatibility.py](../tests/runs_without_a_coding_agent/test_python_compatibility.py), [test_python_entry.py](../tests/runs_without_a_coding_agent/test_python_entry.py)

- Valid or malformed Codex file on Python 3.9 or 3.10: the same JSON report and exit status as on Python 3.11. ([#339](https://github.com/chalkbadger/stay-safe/issues/339)) <!-- test_python_compatibility.py::test_supported_python_reports_valid_and_malformed_codex_files -->
- Unsupported Python, `python3.12` the newest recognized command on my path: how to rerun my command with `python3.12`. ([#350](https://github.com/chalkbadger/stay-safe/issues/350)) <!-- test_python_entry.py::test_too_old_python_names_the_newest_python_on_the_path_and_exits_1 -->
- Unsupported Python, no command to recommend: a link to instructions for selecting or installing a supported Python. ([#350](https://github.com/chalkbadger/stay-safe/issues/350)) <!-- test_python_entry.py::test_too_old_python_without_a_recognized_command_links_setup_and_exits_1 -->
- Unsupported Python: no report, exit status 1. ([#350](https://github.com/chalkbadger/stay-safe/issues/350)) <!-- test_python_entry.py::test_too_old_python_without_a_recognized_command_links_setup_and_exits_1 -->

## [check_every_installed_agent] I can check my Codex and Claude Code settings in one run or choose one agent with `--agent`.
Issue: https://github.com/chalkbadger/stay-safe/issues/163
Tests: [tests/check_every_installed_agent/](../tests/check_every_installed_agent/)

### Which agents a plain run checks
Tests: [test_agents.py](../tests/check_every_installed_agent/test_agents.py), [test_project_agent_selection.py](../tests/check_every_installed_agent/test_project_agent_selection.py), [test_mcp_json.py](../tests/check_every_installed_agent/test_mcp_json.py)

- Codex and Claude Code settings: the Codex report, then the Claude Code report. <!-- test_agents.py::test_default_run_reports_every_installed_agent -->
- Codex at home, Claude Code in my project: both reports. <!-- test_project_agent_selection.py::test_without_agent_homes_or_a_project_file_the_codex_fallback_still_runs -->
- Claude Code settings, an account file and plugins, no Codex folder: only the Claude Code report. <!-- test_agents.py::test_claude_only_home_keeps_just_its_report_even_with_account_and_extensions -->
- Run from my home folder with a `.codex` folder, no `.claude` folder and no overrides: the same report as with `--agent codex`. <!-- test_agents.py::test_without_a_claude_folder_the_default_run_is_the_codex_report -->
- No Claude Code or Codex folder, a hook in my project: one Claude Code report with the hook, no gaps, exit 0. <!-- test_project_agent_selection.py::test_a_project_hook_is_reported_without_a_claude_home -->
- My project's only agent settings file is `.claude/settings.local.json`: a Claude Code report saying that file was not inspected. ([#273](https://github.com/chalkbadger/stay-safe/issues/273)) <!-- test_agents.py::test_default_run_names_a_project_local_only_file_without_opening_it -->
- My project's only agent settings file is `.mcp.json`: a Claude Code report listing the file's server. <!-- test_mcp_json.py::test_default_run_lists_the_server_of_an_mcp_json_only_project -->
- No agent folders or project settings: the default Codex report. <!-- test_project_agent_selection.py::test_without_agent_homes_or_a_project_file_the_codex_fallback_still_runs -->
- No agent folders or project settings: the same report with or without `--agent codex`. <!-- test_agents.py::test_neither_home_keeps_codex_defaults_and_any_explicit_claude_gap -->
- `--workspace` without `--agent`, Claude Code settings, no Codex folder: the Codex report saying no Codex config file was found, then the Claude Code report, exit 2. ([#512](https://github.com/chalkbadger/stay-safe/issues/512)) <!-- test_project_agent_selection.py::test_workspace_keeps_the_codex_report_beside_claude_code_settings -->

### Choosing one agent or file on the command line
Tests: [test_agents.py](../tests/check_every_installed_agent/test_agents.py), [test_select_claude_settings.py](../tests/check_every_installed_agent/test_select_claude_settings.py)

- Both agents' settings, `--agent claude`: only the Claude Code report. <!-- test_agents.py::test_agent_claude_reports_only_claude_code -->
- `CLAUDE_CONFIG_DIR` set, `--agent claude`: the permission mode from that folder's `settings.json`. <!-- test_agents.py::test_claude_config_dir_selects_the_claude_folder -->
- `--agent claude` with neither a Claude Code home folder nor a project `.claude/settings.json`: no Claude Code files were inspected. <!-- test_agents.py::test_agent_claude_without_its_folder_says_nothing_was_inspected -->
- Both agents selected, a file passed with `--config`: a message asking me to choose `codex` or `claude`. <!-- test_agents.py::test_selected_files_need_exactly_one_agent_and_rules_need_codex -->
- `--rules` with `--agent claude`: `--rules` reads Codex files only. <!-- test_agents.py::test_selected_files_need_exactly_one_agent_and_rules_need_codex -->
- `.claude.json` or `.credentials.json` passed to `--config` or `--rules`: the account file excluded without being opened. <!-- test_agents.py::test_selected_account_file_never_reaches_the_opener -->
- The report's example command on a Claude Code file that sets `apiKeyHelper`: Claude Code can run the configured helper. ([#356](https://github.com/chalkbadger/stay-safe/issues/356)) <!-- test_select_claude_settings.py::test_report_command_finds_the_selected_files_credential_helper -->
- `--help`: `--config` reads Codex settings by default, and `--agent claude` selects Claude Code settings. ([#356](https://github.com/chalkbadger/stay-safe/issues/356)) <!-- test_select_claude_settings.py::test_help_explains_agent_selection_and_independent_files -->
- `--config` in the command help: repeating it checks each file independently. ([#356](https://github.com/chalkbadger/stay-safe/issues/356)) <!-- test_select_claude_settings.py::test_help_explains_agent_selection_and_independent_files -->

### Unusual `HOME` and Claude Code folder settings
Tests: [test_agents.py](../tests/check_every_installed_agent/test_agents.py), [test_account_home.py](../tests/check_every_installed_agent/test_account_home.py)

- Codex settings, `CLAUDE_CONFIG_DIR` pointing to a missing folder or a file: my Codex findings, plus a warning about `$CLAUDE_CONFIG_DIR`. <!-- test_agents.py::test_bad_configured_claude_home_keeps_codex_findings_and_reports_gap -->
- Codex settings, `~/.claude` can't be checked: my Codex findings, plus a warning about the Claude Code folder. <!-- test_agents.py::test_inaccessible_claude_directory_keeps_the_other_report -->
- `HOME` unset on macOS or Linux, with or without `--agent codex --agent claude`: the same Codex and Claude Code reports as when `HOME` names my account's home folder, including the Claude Code `bypassPermissions` findings. ([#560](https://github.com/chalkbadger/stay-safe/issues/560)) <!-- test_account_home.py::test_an_unset_home_finds_the_claude_settings_in_the_account_home -->
- `HOME` set to an empty value: no Claude Code findings from the settings in my account's home folder. ([#560](https://github.com/chalkbadger/stay-safe/issues/560)) <!-- test_account_home.py::test_an_empty_home_does_not_use_the_account_home -->

### Codex: unusual `CODEX_HOME` folder names
Tests: [test_codex_home_selection.py](../tests/check_every_installed_agent/test_codex_home_selection.py)

- Unix, a missing folder with an invalid UTF-8 name: findings from the settings and rules files labeled `~/.codex`. ([#411](https://github.com/chalkbadger/stay-safe/issues/411)) <!-- test_codex_home_selection.py::test_non_unicode_override_reads_and_labels_the_default_codex_files -->
- Unix, an existing folder with an invalid UTF-8 name: findings from the settings and rules files labeled `~/.codex`. ([#411](https://github.com/chalkbadger/stay-safe/issues/411)) <!-- test_codex_home_selection.py::test_existing_non_unicode_folder_reads_and_labels_the_default_codex_files -->
- Only a Claude Code home, an invalid UTF-8 name: the default report stays on Claude Code. ([#174](https://github.com/chalkbadger/stay-safe/issues/174)) <!-- test_codex_home_selection.py::test_non_unicode_override_does_not_select_codex_in_a_claude_only_home -->
- Unix, a valid UTF-8 name while Python uses an ASCII filesystem codec: findings from the named folder. ([#174](https://github.com/chalkbadger/stay-safe/issues/174)) <!-- test_codex_home_selection.py::test_valid_utf8_override_keeps_its_original_filesystem_path -->
- Windows, a name with an unpaired surrogate: the default folder. With a valid surrogate pair: the named folder. ([#174](https://github.com/chalkbadger/stay-safe/issues/174)) <!-- test_codex_home_selection.py::test_windows_home_lookup_accepts_paired_surrogates_and_ignores_unpaired_ones -->

### Claude Code: unread `.claude/settings.local.json` in Git folders on macOS and Linux
Tests: [test_local_settings.py](../tests/check_every_installed_agent/test_local_settings.py)

- A copy in a Git subfolder and one at the repository root: both listed as unread. ([#331](https://github.com/chalkbadger/stay-safe/issues/331)) <!-- test_local_settings.py::test_subfolder_discovery_names_both_root_and_starting_copies -->
- A linked worktree whose main checkout has the file: the file listed as unread. ([#331](https://github.com/chalkbadger/stay-safe/issues/331)) <!-- test_local_settings.py::test_worktree_discovery_reports_the_unread_main_checkout_file_privately -->
- The main checkout warning in the terminal, Markdown, JSON, SARIF or saved report: "main checkout" in place of my private folder names. ([#331](https://github.com/chalkbadger/stay-safe/issues/331)) <!-- test_local_settings.py::test_worktree_discovery_reports_the_unread_main_checkout_file_privately -->
- A subfolder whose repository `.git` file points to a missing directory: a warning that stay-safe could not check where the file belongs. ([#331](https://github.com/chalkbadger/stay-safe/issues/331)) <!-- test_local_settings.py::test_uncertain_location_keeps_the_starting_copy_visible -->
- The file in my starting folder when `.git` points to a missing directory: my copy listed as unread beside the location warning. ([#331](https://github.com/chalkbadger/stay-safe/issues/331)) <!-- test_local_settings.py::test_uncertain_location_keeps_the_starting_copy_visible -->
- A subfolder with no agent settings when its `.git` file points to a missing directory: the default Codex report. ([#331](https://github.com/chalkbadger/stay-safe/issues/331)) <!-- test_local_settings.py::test_an_unresolved_git_marker_alone_keeps_the_default_codex_report -->
- Outside Git, the file only in a parent folder: no warning about it. ([#331](https://github.com/chalkbadger/stay-safe/issues/331)) <!-- test_local_settings.py::test_outside_git_and_home_root_ignore_a_parent_copy -->
- My home folder as the Git root, the file only above my starting folder: no warning about it. ([#331](https://github.com/chalkbadger/stay-safe/issues/331)) <!-- test_local_settings.py::test_outside_git_and_home_root_ignore_a_parent_copy -->

## [nothing_in_my_setup_changes] stay-safe leaves my settings unchanged. It writes the report to a file only when I use `--save`.
Issue: https://github.com/chalkbadger/stay-safe/issues/1
Tests: [tests/nothing_in_my_setup_changes/](../tests/nothing_in_my_setup_changes/)

### What a scan leaves untouched
Tests: [test_inspected_setup.py](../tests/nothing_in_my_setup_changes/test_inspected_setup.py), [test_save.py](../tests/nothing_in_my_setup_changes/test_save.py)

- A Codex settings or rules file scanned with or without `--save`: same contents, permissions and modification time. <!-- test_inspected_setup.py::test_inspection_leaves_inspected_files_unchanged_and_adds_no_files -->
- `python3 -B -m stay_safe` without `--save`, before my first saved report: no files added or changed. <!-- test_save.py::test_without_save_nothing_is_written_and_with_save_only_the_report_is_added_or_replaced -->
- A scan without `--save` after saving a report: my saved `stay-safe-report.html` unchanged. ([#432](https://github.com/chalkbadger/stay-safe/issues/432)) <!-- test_save.py::test_plain_scan_preserves_an_existing_saved_report -->

### Saving the report with `--save`
Tests: [test_save.py](../tests/nothing_in_my_setup_changes/test_save.py), [test_page.py](../tests/nothing_in_my_setup_changes/test_page.py)

- The checkout run with `--save`: one new or replaced file, `stay-safe-report.html` in the checkout folder. <!-- test_save.py::test_without_save_nothing_is_written_and_with_save_only_the_report_is_added_or_replaced -->
- `stay-safe-report.html` is a symbolic link: the report replaces the link, and the file it pointed to stays unchanged. <!-- test_save.py::test_without_save_nothing_is_written_and_with_save_only_the_report_is_added_or_replaced -->
- The report file can't be written: "Could not save stay-safe-report.html" and the full report, with no command to open it. ([#52](https://github.com/chalkbadger/stay-safe/issues/52)) <!-- test_save.py::test_when_the_report_cannot_be_written_one_line_says_so_then_the_markdown_report_follows -->
- The saved report's HTML: no scripts or external resources for my browser to load automatically. <!-- test_page.py::test_saved_page_has_no_script_and_loads_nothing_from_outside_the_file -->

## [overview_lists_findings_first] I can scan the report and reach each finding's details.
Issue: https://github.com/chalkbadger/stay-safe/issues/82
Tests: [tests/overview_lists_findings_first/](../tests/overview_lists_findings_first/)

### Codex report overview
Tests: [test_terminal.py](../tests/overview_lists_findings_first/test_terminal.py), [test_overview.py](../tests/overview_lists_findings_first/test_overview.py)

- Default terminal report: plain text with the source URLs written out. ([#52](https://github.com/chalkbadger/stay-safe/issues/52)) <!-- test_terminal.py::test_terminal_default_is_plain_with_links_and_private_values_withheld -->
- Markdown overview: each finding listed once, in a fixed order by group. <!-- test_overview.py::test_every_finding_appears_once_in_policy_order_with_matching_details -->
- A finding number from the terminal overview: its details under the same number. <!-- test_overview.py::test_every_finding_appears_once_in_policy_order_with_matching_details -->
- Findings about network access, credentials or connected tools: how many belong to that group. ([#153](https://github.com/chalkbadger/stay-safe/issues/153)) <!-- test_overview.py::test_network_credentials_and_tools_group_uses_topic_and_count -->
- No findings: a reminder that a scan with no matches can still miss risks. <!-- test_overview.py::test_no_findings_does_not_imply_safety_or_hide_incomplete_checks -->
- No findings but a setting not checked: the reason under "Not checked". <!-- test_overview.py::test_no_findings_does_not_imply_safety_or_hide_incomplete_checks -->

### Links from overview titles to finding details
Tests: [test_overview.py](../tests/overview_lists_findings_first/test_overview.py)

- The same Codex finding title for two files, in Markdown: each file's label beside the link to its numbered finding. <!-- test_overview.py::test_two_files_with_the_same_title_keep_their_labels_and_each_link_reaches_its_own_finding -->
- The same Codex finding title for two files, on the saved page: each title leads to the details for its own file. <!-- test_overview.py::test_two_files_with_the_same_title_keep_their_labels_and_each_link_reaches_its_own_finding -->
- A saved report for Codex and Claude Code: each finding title leads to the named setting in that agent's section. ([#432](https://github.com/chalkbadger/stay-safe/issues/432)) <!-- test_overview.py::test_saved_overview_links_reach_each_agents_own_finding_details -->

### Claude Code finding titles and numbering
Tests: [test_overview.py](../tests/overview_lists_findings_first/test_overview.py), [test_terminal.py](../tests/overview_lists_findings_first/test_terminal.py)

- Markdown or the saved page: numbering continues from one group of findings to the next. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_overview.py::test_claude_finding_groups_keep_numbered_lists_in_markdown_and_html -->
- Terminal or saved report: how many hooks can change or approve a matching tool call. ([#352](https://github.com/chalkbadger/stay-safe/issues/352)) <!-- test_terminal.py::test_command_hook_overviews_count_only_hooks_that_can_decide -->
- A credential helper, file suggestion or status line command: which settings supply each command and when Claude Code can run it. ([#351](https://github.com/chalkbadger/stay-safe/issues/351)) <!-- test_overview.py::test_claude_command_titles_name_the_source_and_trigger -->

### Claude Code: sentence at the top when the Bash sandbox is off
Tests: [test_claude_sandbox_summary.py](../tests/overview_lists_findings_first/test_claude_sandbox_summary.py)

- User settings leave `sandbox.enabled` unset or `false`, no project setting turns it on: the opening says the Bash sandbox is off, that it won't limit which files a command can change, and that I can set `sandbox.enabled` to `true`. ([#588](https://github.com/chalkbadger/stay-safe/issues/588)) <!-- test_claude_sandbox_summary.py::test_count_is_followed_by_the_sandbox_consequence_and_edit -->
- My project turns the sandbox on, gives `sandbox.enabled` an invalid value, can't be read, has a `settings.local.json`, or is my only file and leaves the setting unset: the report, with no sandbox-off sentence. ([#588](https://github.com/chalkbadger/stay-safe/issues/588)) <!-- test_claude_sandbox_summary.py::test_an_override_unknown_or_project_only_omission_does_not_report_sandbox_off -->
- Several files selected with `--config`: the sandbox-off sentence names only the files that set `sandbox.enabled` to `false`. ([#588](https://github.com/chalkbadger/stay-safe/issues/588)) <!-- test_claude_sandbox_summary.py::test_selected_files_identify_only_the_snapshot_with_sandbox_explicitly_off -->

## [see_every_connection_and_setting] I see supported settings and saved approvals from my files, with defaults identified.
Issue: https://github.com/chalkbadger/stay-safe/issues/13
Tests: [tests/see_every_connection_and_setting/](../tests/see_every_connection_and_setting/)

### Codex settings listed from each config file
Tests: [test_config.py](../tests/see_every_connection_and_setting/test_config.py), [test_saved_scan_example.py](../tests/see_every_connection_and_setting/test_saved_scan_example.py)

- Notification command set: `notify` in the catalog with the command withheld. <!-- test_config.py::test_known_configuration_has_exact_named_catalog_and_risks -->
- Notification command set: a finding that `notify` can start a program. <!-- test_config.py::test_known_configuration_has_exact_named_catalog_and_risks -->
- Two files with different approval policies: each policy under its own file's label. <!-- test_config.py::test_files_remain_independent_and_identity_preserves_dotted_name -->
- MCP server name with a period: the whole name quoted in its JSON entry ID. <!-- test_config.py::test_files_remain_independent_and_identity_preserves_dotted_name -->
- The saved-scan example: the tool-description flag for `team.api` beside its `approve` policy. ([#203](https://github.com/chalkbadger/stay-safe/issues/203)) <!-- test_saved_scan_example.py::test_published_example_pairs_the_flag_with_the_selected_snapshot -->

### Codex with no config file or approval left unset
Tests: [test_defaults.py](../tests/see_every_connection_and_setting/test_defaults.py), [test_plain_gaps.py](../tests/see_every_connection_and_setting/test_plain_gaps.py)

- No default Codex config file: the report opens by saying it checked the defaults. ([#369](https://github.com/chalkbadger/stay-safe/issues/369)) <!-- test_defaults.py::test_absent_config_opens_with_the_defaults_even_when_saved_approvals_are_read -->
- No default Codex config file: which defaults were checked, for command environments and ChatGPT Apps. <!-- test_defaults.py::test_both_formats_report_cited_defaults_and_retained_gaps -->
- No default Codex config file: my approval policy and sandbox mode marked as unknown. <!-- test_defaults.py::test_both_formats_report_cited_defaults_and_retained_gaps -->
- Plain run with no Codex config: I can leave approval and sandbox unset, or choose `read-only` to stop workspace writes. ([#330](https://github.com/chalkbadger/stay-safe/issues/330)) <!-- test_plain_gaps.py::test_absent_settings_say_there_is_no_config_file_when_none_was_found -->
- `approval_policy` left out of my file: advice to keep the inherited policy, then what `on-request` would stop asking about. ([#330](https://github.com/chalkbadger/stay-safe/issues/330)) <!-- test_plain_gaps.py::test_an_omitted_approval_policy_offers_inheritance_before_the_on_request_edit -->

### Codex ChatGPT Apps: which apps are on and which approval applies
Tests: [test_config.py](../tests/see_every_connection_and_setting/test_config.py), [test_chatgpt_apps.py](../tests/see_every_connection_and_setting/test_chatgpt_apps.py), [test_reserved_apps_server.py](../tests/see_every_connection_and_setting/test_reserved_apps_server.py), [test_named_app_validation.py](../tests/see_every_connection_and_setting/test_named_app_validation.py)

- `features.apps = false` with `features.connectors` unset: my named apps marked off. ([#116](https://github.com/chalkbadger/stay-safe/issues/116)) <!-- test_config.py::test_named_apps_respect_the_apps_switch_in_each_file -->
- Apps off in one of two files: the app warnings from the file where Apps are on. ([#116](https://github.com/chalkbadger/stay-safe/issues/116)) <!-- test_config.py::test_named_apps_respect_the_apps_switch_in_each_file -->
- Apps turned off in `apps._default`: apps my file doesn't name marked off. ([#139](https://github.com/chalkbadger/stay-safe/issues/139)) <!-- test_chatgpt_apps.py::test_chatgpt_apps_connection_says_whether_apps_not_named_can_change_data -->
- Unnamed apps left on: whether their destructive tools come from `apps._default` or the Codex default. ([#139](https://github.com/chalkbadger/stay-safe/issues/139)) <!-- test_chatgpt_apps.py::test_chatgpt_apps_connection_says_whether_apps_not_named_can_change_data -->
- `mcp_servers.codex_apps` disabled: the ChatGPT Apps connection and its apps marked off in that file. ([#322](https://github.com/chalkbadger/stay-safe/issues/322)) <!-- test_reserved_apps_server.py::test_disabled_reserved_name_turns_off_only_its_own_files_apps -->
- Approval set on the reserved server and on an app: the app's policy governs app calls. ([#322](https://github.com/chalkbadger/stay-safe/issues/322)) <!-- test_reserved_apps_server.py::test_reserved_server_approval_comes_from_apps_instead_of_its_tool_settings -->
- Tool filters on `mcp_servers.codex_apps`: a note that Codex sessions ignore that server's filters. ([#322](https://github.com/chalkbadger/stay-safe/issues/322)) <!-- test_reserved_apps_server.py::test_sessions_ignore_tool_filters_only_on_the_reserved_server -->
- `codex_apps` disabled, full access, approval `never`: a tool approval warning only when another MCP server is on. ([#322](https://github.com/chalkbadger/stay-safe/issues/322)) <!-- test_reserved_apps_server.py::test_disabled_reserved_name_does_not_supply_a_full_access_tool_connection -->
- App or tool approval set to `auto`, `prompt`, `writes` or `approve`: that mode beside the app or tool. ([#184](https://github.com/chalkbadger/stay-safe/issues/184)) <!-- test_named_app_validation.py::test_app_and_tool_accept_each_codex_approval_mode -->

### Saved Codex approvals and other files in the rules folder
Tests: [test_saved_rules.py](../tests/see_every_connection_and_setting/test_saved_rules.py), [test_other_rules_files.py](../tests/see_every_connection_and_setting/test_other_rules_files.py)

- Rules file with several saved approvals: one entry per approval, identified by its line number. <!-- test_saved_rules.py::test_saved_lines_keep_line_numbers_part_counts_and_broad_labels -->
- Folder ending in `.rules` beside my saved approval: the approval, with no extra-file warning. ([#176](https://github.com/chalkbadger/stay-safe/issues/176)) <!-- test_other_rules_files.py::test_rules_named_directory_adds_no_gap_and_the_saved_approval_stays_visible -->
- File named `.rules` beside my saved approval: the approval, with no extra-file warning. ([#176](https://github.com/chalkbadger/stay-safe/issues/176)) <!-- test_other_rules_files.py::test_only_a_rules_extension_adds_a_gap -->
- `team.rules` beside my saved approval: the approval and an extra-file warning. ([#176](https://github.com/chalkbadger/stay-safe/issues/176)) <!-- test_other_rules_files.py::test_only_a_rules_extension_adds_a_gap -->
- Symbolic link or named pipe beside my saved approval: the same report as without it. ([#176](https://github.com/chalkbadger/stay-safe/issues/176)) <!-- test_other_rules_files.py::test_symlinks_and_pipes_add_no_rules_gap_and_preserve_the_approval -->
- Neighboring entry whose type can't be checked: a warning about it, beside my approval. ([#176](https://github.com/chalkbadger/stay-safe/issues/176)) <!-- test_other_rules_files.py::test_an_uninspectable_sibling_reports_an_incomplete_check_and_preserves_the_approval -->

### Which Claude Code settings files were read
Tests: [test_claude_settings.py](../tests/see_every_connection_and_setting/test_claude_settings.py), [test_claude_programs.py](../tests/see_every_connection_and_setting/test_claude_programs.py)

- Selected file with a JSON syntax error: the line where the parser stopped. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_unreadable_files_give_a_gap_and_no_entries -->
- Selected file is a symbolic link: the settings couldn't be read. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_unreadable_files_give_a_gap_and_no_entries -->
- Selected file doesn't exist: stay-safe couldn't find it. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_unreadable_files_give_a_gap_and_no_entries -->
- Valid JSON with invalid settings: the file's label still in the read summary. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_read_summary_counts_parsed_files_even_when_all_fields_are_invalid -->
- User settings plus `.claude/settings.json` in my project: each file counted once. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_programs.py::test_discovery_reads_the_project_file_in_the_current_folder_once -->
- Project `.claude` folder can't be opened: its settings marked as not checked. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_programs.py::test_unreadable_project_folder_is_a_named_gap -->

### The Claude Code permission mode in my settings
Tests: [test_claude_settings.py](../tests/see_every_connection_and_setting/test_claude_settings.py)

- Supported mode set: the mode I set. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_each_permission_mode_is_listed_and_only_bypass_runs_without_asking -->
- Mode set to `auto`: a note that the classifier's decisions weren't assessed. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_each_permission_mode_is_listed_and_only_bypass_runs_without_asking -->
- Mode left out: why the starting mode can't be known. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_absent_and_invalid_modes_are_gaps_not_guesses -->
- Invalid mode: its value withheld. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_absent_and_invalid_modes_are_gaps_not_guesses -->
- `plan` only in my shared project settings, plain run: that mode, with no missing-mode warning. ([#273](https://github.com/chalkbadger/stay-safe/issues/273)) <!-- test_claude_settings.py::test_project_mode_resolves_the_missing_mode_only_during_discovery -->
- Mode left unset: how to set it. ([#273](https://github.com/chalkbadger/stay-safe/issues/273)) <!-- test_claude_settings.py::test_missing_mode_advice_offers_an_edit_when_no_mode_is_set -->
- Plain run with no user settings file and no project mode: why the starting mode is unknown, and that I can create the user file if I want one. ([#273](https://github.com/chalkbadger/stay-safe/issues/273)) <!-- test_claude_settings.py::test_absent_discovered_user_file_gets_optional_creation_advice -->
- Shared project mode plus a project-local settings file: the configured mode and a warning that the unread file could override it. ([#273](https://github.com/chalkbadger/stay-safe/issues/273)) <!-- test_claude_settings.py::test_discovery_flags_the_uninspected_project_local_file_above_the_read_mode -->

### Claude Code allow, ask and deny rules and the sandbox switch
Tests: [test_claude_settings.py](../tests/see_every_connection_and_setting/test_claude_settings.py)

- Bash or WebFetch allow rules: each rule by number with its tool name, without the full rule text. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_allow_rules_for_shell_commands_and_web_fetches -->
- Bash allow rule with `:*` before the end, such as `Bash(git:* push)`: no program name, and a note that Claude Code reads that `:*` as text. ([#459](https://github.com/chalkbadger/stay-safe/issues/459)) <!-- test_claude_settings.py::test_a_bash_rule_names_its_program_only_when_the_rule_can_match_that_program -->
- Bash allow rule starting with a program and a space or a final `:*`, such as `Bash(git push *)` or `Bash(git:*)`: that program named. ([#459](https://github.com/chalkbadger/stay-safe/issues/459)) <!-- test_claude_settings.py::test_a_bash_rule_names_its_program_only_when_the_rule_can_match_that_program -->
- Sandbox turned off: `sandbox.enabled` listed as `false`. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_allow_rules_for_shell_commands_and_web_fetches -->
- Ask or deny rules and settings stay-safe doesn't read: listed under "Not checked" without their values. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_ask_and_deny_rules_and_uncovered_settings_are_gaps -->
- Permission list or sandbox setting with the wrong type of value: the field that couldn't be checked. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_malformed_permission_lists_and_sandbox_fields_name_the_field -->
- Non-text value in the allow list: its rule number, and the findings for the valid rules. ([#274](https://github.com/chalkbadger/stay-safe/issues/274)) <!-- test_claude_settings.py::test_allow_list_reports_non_text_positions_and_keeps_valid_rules -->
- `Read`, `Write` or `Edit` allowed: those tools named as examples under "Not checked". ([#419](https://github.com/chalkbadger/stay-safe/issues/419)) <!-- test_claude_settings.py::test_file_tool_allowances_are_named_under_not_checked -->
- Several malformed rules in the allow list: their positions in order and one repair step per file. ([#274](https://github.com/chalkbadger/stay-safe/issues/274)) <!-- test_claude_settings.py::test_malformed_allow_rules_have_ordered_positions_and_one_repair_per_file -->
- Only an ask rule: a note that its matches weren't checked. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_settings.py::test_ask_only_rules_name_the_unchecked_list_without_a_finding -->

### Claude Code helper commands listed with the command withheld
Tests: [test_claude_api_key_helper.py](../tests/see_every_connection_and_setting/test_claude_api_key_helper.py), [test_claude_cloud_helpers.py](../tests/see_every_connection_and_setting/test_claude_cloud_helpers.py), [test_claude_file_suggestion.py](../tests/see_every_connection_and_setting/test_claude_file_suggestion.py), [test_claude_process_wrapper.py](../tests/see_every_connection_and_setting/test_claude_process_wrapper.py), [test_claude_ssh_host_commands.py](../tests/see_every_connection_and_setting/test_claude_ssh_host_commands.py), [test_claude_status_line.py](../tests/see_every_connection_and_setting/test_claude_status_line.py)

- `apiKeyHelper` set: listed in the catalog with the command withheld. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_api_key_helper.py::test_api_key_helper_is_listed_with_its_command_withheld -->
- `apiKeyHelper` blank or not text: why it was flagged. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_api_key_helper.py::test_malformed_api_key_helper_names_the_setting -->
- AWS, GCP or telemetry helper command set: listed in the catalog with the command withheld. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_cloud_helpers.py::test_each_helper_is_listed_with_its_command_withheld -->
- AWS, GCP or telemetry helper blank or not text: which setting needs attention and how to fix it. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_cloud_helpers.py::test_invalid_helper_value_names_the_setting -->
- `fileSuggestion` set: listed in the catalog with the command withheld. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_file_suggestion.py::test_file_suggestion_is_listed_with_its_command_withheld -->
- Invalid `fileSuggestion` command: which setting needs attention. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_file_suggestion.py::test_malformed_file_suggestion_names_the_setting -->
- `processWrapper` in my user settings: the launcher listed with the command withheld. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_process_wrapper.py::test_process_wrapper_is_listed_with_its_command_withheld -->
- `processWrapper` in my project settings: a note that Claude Code ignores it there. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_process_wrapper.py::test_process_wrapper_is_listed_with_its_command_withheld -->
- `processWrapper` blank or not text: why it needs attention. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_process_wrapper.py::test_malformed_process_wrapper_names_the_setting -->
- `sshHostCommands` in my user settings: listed with the command withheld. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_ssh_host_commands.py::test_ssh_host_commands_is_listed_with_its_command_withheld -->
- `sshHostCommands` in my project settings: a note that Claude Desktop ignores it there. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_ssh_host_commands.py::test_ssh_host_commands_is_listed_with_its_command_withheld -->
- `sshHostCommands` connection missing a required field: the connection number and the field to fix. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_ssh_host_commands.py::test_malformed_ssh_host_commands_names_the_setting -->
- Two SSH connections with the same ID: both connection numbers in the warnings. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_ssh_host_commands.py::test_invalid_and_duplicate_connection_fields_are_reported_by_position -->
- SSH connection with an invalid ID or display name: its connection number and the field to fix. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_ssh_host_commands.py::test_invalid_and_duplicate_connection_fields_are_reported_by_position -->
- `statusLine` set: listed in the catalog with the command withheld. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_status_line.py::test_status_line_is_listed_with_its_command_withheld -->
- Invalid `statusLine` command: which setting needs attention. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_status_line.py::test_malformed_status_line_names_the_setting -->

### Keep local Claude Code settings out of commits
Tests: [test_git_status.py](../tests/see_every_connection_and_setting/test_git_status.py)

- Local settings staged, then ignored: Git still tracks the file, and the advice keeps my copy. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_ignore_before_staging_and_ignore_after_staging -->
- Ignore rule added before staging: Git ignores the file and no change is needed. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_ignore_before_staging_and_ignore_after_staging -->
- Global ignore rule overridden in my repository: the result of the rule Git applies. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_global_repository_and_nearer_rules_follow_git -->
- Different copies in the starting folder and the repository root: the Git status of each copy. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_separate_starting_folder_and_repository_root -->
- Local settings staged in a linked worktree: only the linked copy is tracked. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_linked_and_main_checkouts_have_separate_indexes -->
- Unreadable index or ignore file: the local Git check that answers the open question. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_unknown_index_and_ignore_information_give_read_only_checks -->
- Suggested ignore edit made after a nearer rule allowed the file: Git ignores my copy. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_recommended_rule_wins_over_an_existing_nearer_negation -->
- Git's ignore file set to the local settings themselves: a local Git check, with my settings unopened and unchanged. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_ordinary_reports_leave_settings_unopened_and_the_repository_unchanged -->
- `**/.claude/settings.local.json` ignored: the rule covers both root and nested copies. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_leading_globstar_covers_root_and_nested_files_until_a_nearer_rule_wins -->
- Ignore file kept only in the index with the skip-worktree flag: a Git check for the ignore rule. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_absent_skip_worktree_ignore_file_leaves_the_ignore_result_unknown -->
- Invalid Git configuration: a note that stay-safe couldn't check how Git handles my file. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_malformed_unrelated_git_setting_withholds_both_assurances_until_repaired -->
- Git setting value stay-safe can't interpret: a note that my Git configuration needs checking. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_worktree_config_and_invalid_core_options_do_not_promise_the_wrong_git_status -->
- Suggested Git checks: they run without starting my configured filesystem monitor. ([#80](https://github.com/chalkbadger/stay-safe/issues/80)) <!-- test_git_status.py::test_printed_status_checks_run_with_the_configured_filesystem_monitor_disabled -->

## [each_risk_shows_its_cause] Each warning identifies the setting and evidence behind it.
Issue: https://github.com/chalkbadger/stay-safe/issues/13
Tests: [tests/each_risk_shows_its_cause/](../tests/each_risk_shows_its_cause/)

### Codex warnings and the settings behind them
Tests: [test_report.py](../tests/each_risk_shows_its_cause/test_report.py), [test_json_fields.py](../tests/each_risk_shows_its_cause/test_json_fields.py), [test_single_attribution.py](../tests/each_risk_shows_its_cause/test_single_attribution.py)

- Sample Codex config: each warning tied to its setting and reported incidents, in Markdown and JSON. <!-- test_report.py::test_cli_risks_have_expected_entries_incidents_and_status_in_both_formats -->
- Incident list missing a cited incident: the finding stays, and a gap says the citations are incomplete. <!-- test_report.py::test_cli_reports_missing_incident_citation_and_preserves_safe_data -->
- `--format json`: `credential_warning` on a saved approval that may hold a credential, `whole_command_note` on one that stores a whole shell command, and `scope_note` on the environment finding when `shell_environment_policy` has fields stay-safe doesn't read, each repeating a sentence of that finding's explanation. ([#694](https://github.com/chalkbadger/stay-safe/issues/694)) <!-- test_json_fields.py::test_each_optional_codex_field_appears_in_json_on_the_finding_it_is_for -->
- `approve` and `destructive_enabled = true` in `apps._default`: each risk once, on `apps._default`, for apps my file doesn't name. ([#139](https://github.com/chalkbadger/stay-safe/issues/139)) <!-- test_single_attribution.py::test_app_template_approval_applies_to_unnamed_apps_and_inherited_risks_to_enabled_named_apps -->

### Claude Code permission warnings and the rules that compete with them
Tests: [test_claude_risks.py](../tests/each_risk_shows_its_cause/test_claude_risks.py)

- `bypassPermissions`, or an allow rule for every shell command or web fetch: each warning tied to its setting and incidents. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_risks.py::test_each_claude_code_warning_names_its_rule_setting_and_incidents -->
- `bypassPermissions`: which Claude Code versions and files limit the setting, in JSON and Markdown. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_risks.py::test_bypass_finding_explains_file_scope_and_version_in_json_and_markdown -->
- Ask rules in a file that has an allowance: the ask rules noted beside the allowance in the overview, details and JSON. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_risks.py::test_competing_permission_rules_are_visible_on_each_affected_finding -->
- Plain run where another settings file has a competing rule: that file named beside the allowance it could affect. ([#272](https://github.com/chalkbadger/stay-safe/issues/272)) <!-- test_claude_risks.py::test_discovered_allowance_names_competing_rules_in_the_other_file -->
- Valid and malformed entries in an ask or deny list: a note that the valid rule could override the allowance. ([#272](https://github.com/chalkbadger/stay-safe/issues/272)) <!-- test_claude_risks.py::test_malformed_ask_and_deny_entries_keep_valid_competitors_visible -->

### Claude Code credential helper warnings
Tests: [test_claude_api_key_helper_risk.py](../tests/each_risk_shows_its_cause/test_claude_api_key_helper_risk.py), [test_claude_cloud_helpers_risk.py](../tests/each_risk_shows_its_cause/test_claude_cloud_helpers_risk.py)

- `apiKeyHelper` in the project file: why I might remove it from that file, with the command withheld. ([#351](https://github.com/chalkbadger/stay-safe/issues/351)) <!-- test_claude_api_key_helper_risk.py::test_api_key_helper_finding_names_its_file_and_withholds_the_command -->
- `apiKeyHelper` in both user and project files: both in the catalog and one finding, for the project file. Project setting removed: the user file's finding. Both selected with `--config`: a finding for each. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_api_key_helper_risk.py::test_discovery_reports_the_project_helper_and_falls_back_to_the_user_helper -->
- `apiKeyHelper` blank or the wrong type: how to fix or remove the setting. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_api_key_helper_risk.py::test_malformed_helper_explains_how_to_fix_it -->
- AWS, GCP or telemetry helper in my project: which file sets it and when Claude Code can run it, with the command withheld. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_cloud_helpers_risk.py::test_each_project_helper_names_its_file_and_withholds_the_command -->
- Same helper in both discovered files: the user setting marked overridden and a finding for the project setting. Files selected with `--config` keep separate findings. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_cloud_helpers_risk.py::test_project_helper_overrides_user_helper_only_during_discovery -->

### Claude Code `fileSuggestion` and `statusLine` warnings
Tests: [test_claude_file_suggestion_risk.py](../tests/each_risk_shows_its_cause/test_claude_file_suggestion_risk.py), [test_claude_status_line_risk.py](../tests/each_risk_shows_its_cause/test_claude_status_line_risk.py)

- `fileSuggestion` in my project: why I might remove it and which file to edit. ([#351](https://github.com/chalkbadger/stay-safe/issues/351)) <!-- test_claude_file_suggestion_risk.py::test_file_suggestion_finding_names_its_file_and_withholds_the_command -->
- `fileSuggestion` in both discovered files: both settings and one finding, for the project file. Project setting removed: the user finding. Either finding explains workspace trust. Both selected with `--config`: a finding for each. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_file_suggestion_risk.py::test_precedence_fallback_trust_and_independent_files -->
- `disableAllHooks` set to `true` in my project: which file set it and where a higher-priority setting could still let my `fileSuggestion` command run. Set to `false`: the finding again. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_file_suggestion_risk.py::test_a_project_disable_all_hooks_turns_off_a_user_file_suggestion -->
- `statusLine` in my project: why I might remove it and which file to edit. ([#351](https://github.com/chalkbadger/stay-safe/issues/351)) <!-- test_claude_status_line_risk.py::test_status_line_finding_names_its_file_and_withholds_the_command -->
- `statusLine` in both discovered files: both settings and one finding, for the project file. Project setting removed: the user finding. Either finding explains workspace trust. Both selected with `--config`: a finding for each. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_status_line_risk.py::test_precedence_fallback_trust_and_independent_files -->
- `disableAllHooks` set to `true` in my project: which file set it and where a higher-priority setting could still let my `statusLine` command run. Set to `false`: the finding again. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_status_line_risk.py::test_a_project_disable_all_hooks_turns_off_a_user_status_line -->

### Claude Code `processWrapper` and `sshHostCommands` warnings
Tests: [test_claude_process_wrapper_risk.py](../tests/each_risk_shows_its_cause/test_claude_process_wrapper_risk.py), [test_claude_ssh_host_commands_risk.py](../tests/each_risk_shows_its_cause/test_claude_ssh_host_commands_risk.py)

- `processWrapper` in both my user and project files: when the user command can run and why the project setting is ignored. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_process_wrapper_risk.py::test_process_wrapper_finding_names_its_file_and_withholds_the_command -->
- `sshHostCommands` in both my user and project files: when the user command can run and why the project setting is ignored. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_ssh_host_commands_risk.py::test_ssh_host_commands_finding_names_its_file_and_withholds_the_command -->
- SSH command ID already listed in `sshConfigs` in the same file: which connection needs a unique ID. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_ssh_host_commands_risk.py::test_ssh_command_id_already_used_in_ssh_configs_names_the_connection -->
- One SSH connection with a command and another needing repair: which connection to fix and where to check it appears. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_ssh_host_commands_risk.py::test_selected_file_reports_a_configured_command_beside_an_invalid_connection -->
- Hooks turned off in my user settings: which setting can block my SSH connection commands. Hooks back on: the finding again. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_ssh_host_commands_risk.py::test_user_hook_switch_changes_the_ssh_command_finding -->

## [findings_say_what_to_do] Each finding explains what is wrong and what I can do.
Issue: https://github.com/chalkbadger/stay-safe/issues/12
Tests: [tests/findings_say_what_to_do/](../tests/findings_say_what_to_do/)

### Advice on Codex sandbox and approval findings
Tests: [test_what_to_do.py](../tests/findings_say_what_to_do/test_what_to_do.py)

- Any Codex finding: what to do, the setting to change, and a stricter option where Codex has one. <!-- test_what_to_do.py::test_each_finding_gives_lower_friction_then_stricter_option_then_how_to_change_it -->
- Any `approval_policy`, in one file or two: one note before the findings saying the report doesn't test which calls Codex allows. ([#30](https://github.com/chalkbadger/stay-safe/issues/30)) <!-- test_what_to_do.py::test_shared_note_keeps_approval_outcomes_unassessed_for_each_policy -->

### Advice on saved Codex approvals
Tests: [test_keep_or_change.py](../tests/findings_say_what_to_do/test_keep_or_change.py), [test_plain_findings.py](../tests/findings_say_what_to_do/test_plain_findings.py)

- Two overlapping saved approvals, one removed: the other's finding stays and says another rule can still allow the command. ([#10](https://github.com/chalkbadger/stay-safe/issues/10)) <!-- test_keep_or_change.py::test_removing_one_of_two_overlapping_saved_approvals_leaves_the_other_finding -->
- A rules file with a line stay-safe can't check: each saved approval's finding says to look for a rules error when Codex starts. ([#159](https://github.com/chalkbadger/stay-safe/issues/159)) <!-- test_plain_findings.py::test_unchecked_rules_put_the_startup_check_beside_each_saved_approval -->
- The startup check appears only when one file holds both a saved approval and a line stay-safe can't check. ([#159](https://github.com/chalkbadger/stay-safe/issues/159)) <!-- test_plain_findings.py::test_startup_check_needs_both_an_approval_and_unchecked_lines_in_its_file -->

### Advice on Codex App approval settings
Tests: [test_connected_tool_approval.py](../tests/findings_say_what_to_do/test_connected_tool_approval.py), [test_what_to_do.py](../tests/findings_say_what_to_do/test_what_to_do.py)

- A named app that inherits its approval mode: the finding names `[apps._default]` as its source. ([#374](https://github.com/chalkbadger/stay-safe/issues/374)) <!-- test_connected_tool_approval.py::test_inherited_app_approval_names_the_template_until_the_app_sets_its_own_mode -->
- Settings in `apps._default`: a finding whose advice says it covers apps my file doesn't name. ([#139](https://github.com/chalkbadger/stay-safe/issues/139)) <!-- test_what_to_do.py::test_app_template_findings_cover_apps_the_file_does_not_name -->

### Advice on Claude Code allow rules
Tests: [test_claude_advice.py](../tests/findings_say_what_to_do/test_claude_advice.py), [test_keep_or_change.py](../tests/findings_say_what_to_do/test_keep_or_change.py)

- Each Claude Code finding: what to do, the setting to change and where, and how to check it. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_advice.py::test_each_claude_code_finding_says_what_to_change_where_and_how_to_check -->
- One Bash or WebFetch allow rule removed: each remaining finding says other rules can still allow the action. ([#10](https://github.com/chalkbadger/stay-safe/issues/10)) <!-- test_keep_or_change.py::test_claude_allow_edits_withdraw_only_the_chosen_bash_or_fetch_allowance -->
- A `:*` before the end of a Bash rule, such as `Bash(git:* push)`: Claude Code reads it as text, the advice shows how to write a wildcard, and the rest of the rule is withheld. ([#459](https://github.com/chalkbadger/stay-safe/issues/459)) <!-- test_claude_advice.py::test_a_bash_rule_with_a_colon_wildcard_before_the_end_says_claude_code_reads_it_as_text -->
- `WebFetch` or `WebFetch(domain:*)`: advice to remove the rule, and for `domain:*` the Claude Code versions that honor a domain wildcard. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_advice.py::test_all_domain_rule_gets_broad_advice_and_distinct_evidence -->

### Advice on Claude Code helper commands
Tests: [test_claude_advice.py](../tests/findings_say_what_to_do/test_claude_advice.py), [test_keep_or_change.py](../tests/findings_say_what_to_do/test_keep_or_change.py)

- `apiKeyHelper`, `fileSuggestion` or `statusLine`: the advice names the setting to remove from `~/.claude/settings.json` or from the file I selected with `--config`. ([#351](https://github.com/chalkbadger/stay-safe/issues/351)) <!-- test_claude_advice.py::test_command_edits_name_the_user_file_or_selected_snapshot -->
- Two `sshHostCommands` connections, one removed: the other connection's command is still a finding. ([#10](https://github.com/chalkbadger/stay-safe/issues/10)) <!-- test_keep_or_change.py::test_removing_one_ssh_connection_keeps_the_other_connection_command -->

## [understand_inspection_limits] I can tell what the report establishes and what needs further checking.
Issue: https://github.com/chalkbadger/stay-safe/issues/97
Tests: [tests/understand_inspection_limits/](../tests/understand_inspection_limits/)

### What a report says it covers
Tests: [test_scope.py](../tests/understand_inspection_limits/test_scope.py)

- `--rules` with a cleared file: the introduction names it and says it has no saved approvals. ([#119](https://github.com/chalkbadger/stay-safe/issues/119)) <!-- test_scope.py::test_selected_rules_file_is_named_when_it_has_no_saved_approvals -->
- The report's scope link: a full scope that says live connections, authentication and effective permissions aren't tested, and holds every scope line of the report. <!-- test_scope.py::test_the_full_scope_holds_every_scope_line -->
- Claude Code permissions: discovery checks user and project settings together, and each `--config` file is checked on its own. ([#272](https://github.com/chalkbadger/stay-safe/issues/272)) <!-- test_scope.py::test_permission_scope_distinguishes_discovery_from_explicit_files -->

### Exit status and the last stderr line
Tests: [test_status.py](../tests/understand_inspection_limits/test_status.py)

- Only settings stay-safe supports: exit status 0 and nothing on stderr. ([#350](https://github.com/chalkbadger/stay-safe/issues/350)) <!-- test_status.py::test_complete_reports_get_no_closing_line -->
- A setting stay-safe can't check: exit status 2 and a last stderr line with the count of things not checked and where in the report to read them. ([#350](https://github.com/chalkbadger/stay-safe/issues/350)) <!-- test_status.py::test_reports_with_gaps_exit_2_and_say_how_many_things_were_not_checked -->
- A Codex file with only config problems: the last stderr line counts config problems, not things not checked, in Markdown, JSON and SARIF. When the file has both, the line counts each. ([#350](https://github.com/chalkbadger/stay-safe/issues/350)) <!-- test_status.py::test_reports_with_gaps_exit_2_and_say_how_many_things_were_not_checked -->
- Codex and Claude Code reports that each have gaps: one last stderr line with the total of both, naming both reports' Not checked headings. ([#350](https://github.com/chalkbadger/stay-safe/issues/350)) <!-- test_status.py::test_one_closing_line_counts_the_unchecked_things_of_every_report_in_the_run -->
- Claude Code settings stay-safe can't check: the last stderr line points to the "Claude Code not checked" heading. ([#350](https://github.com/chalkbadger/stay-safe/issues/350)) <!-- test_status.py::test_claude_code_closing_line_names_the_claude_code_not_checked_heading -->
- An invalid argument: no report and exit status 1. ([#350](https://github.com/chalkbadger/stay-safe/issues/350)) <!-- test_status.py::test_invalid_arguments_print_no_report_and_exit_1 -->

### Selected files stay-safe can't read
Tests: [test_selected_config_failures.py](../tests/understand_inspection_limits/test_selected_config_failures.py)

- An unreadable Codex config file: stay-safe can't tell whether Codex passes environment variables to commands. ([#369](https://github.com/chalkbadger/stay-safe/issues/369)) <!-- test_selected_config_failures.py::test_denied_config_read_leaves_inheritance_unknown_for_that_file -->
- An unreadable Codex config file: how to run the private check in the Codex session I want to inspect. ([#369](https://github.com/chalkbadger/stay-safe/issues/369)) <!-- test_selected_config_failures.py::test_denied_config_read_leaves_inheritance_unknown_for_that_file -->
- An unreadable file beside a readable one: the failure, and the readable file's findings. ([#16](https://github.com/chalkbadger/stay-safe/issues/16)) <!-- test_selected_config_failures.py::test_each_failure_has_a_distinct_private_safe_reason_and_action_in_both_formats -->
- A Claude Code settings file that is missing, has a JSON syntax error or holds a list: why it was skipped and what to check. ([#361](https://github.com/chalkbadger/stay-safe/issues/361)) <!-- test_selected_config_failures.py::test_skipped_claude_file_shows_its_reason_and_fix_without_exposing_private_input -->
- A JSON syntax error moved in my Claude Code settings file: the new line number, without the file's contents or the raw error. ([#361](https://github.com/chalkbadger/stay-safe/issues/361)) <!-- test_selected_config_failures.py::test_skipped_claude_file_shows_its_reason_and_fix_without_exposing_private_input -->
- A readable Claude Code settings file beside a skipped one: its finding under its own label. ([#361](https://github.com/chalkbadger/stay-safe/issues/361)) <!-- test_selected_config_failures.py::test_skipped_claude_file_and_readable_finding_keep_their_labels_in_either_order -->

### Claude Code spending limits
Tests: [test_spend_limits.py](../tests/understand_inspection_limits/test_spend_limits.py)

- Any Claude Code scan, a cloud scan included: one item under "What the Claude Code report can't see" and in the JSON `scope` list saying no setting read limits spending, linking where each way of paying sets a limit, and saying stay-safe doesn't read `claude -p` flags. ([#445](https://github.com/chalkbadger/stay-safe/issues/445)) <!-- test_spend_limits.py::test_every_claude_code_report_says_its_settings_cannot_limit_spending -->
- Any Claude Code report: nothing about whether my account has a spend limit. ([#445](https://github.com/chalkbadger/stay-safe/issues/445)) <!-- test_spend_limits.py::test_the_report_does_not_say_whether_a_limit_is_set -->

### What a Codex check rules out
Tests: [test_ruled_out.py](../tests/understand_inspection_limits/test_ruled_out.py)

- `approval_policy = "on-request"` with a `read-only` or `workspace-write` sandbox: "Ruled out" says Codex asks before a command runs outside the sandbox. ([#312](https://github.com/chalkbadger/stay-safe/issues/312)) <!-- test_ruled_out.py::test_on_request_with_a_restricted_sandbox_rules_out_commands_without_prompts -->
- `approval_policy = "never"` or `sandbox_mode = "danger-full-access"` instead: the `commands_without_prompts` finding and no statement that Codex asks. ([#312](https://github.com/chalkbadger/stay-safe/issues/312)) <!-- test_ruled_out.py::test_on_request_with_a_restricted_sandbox_rules_out_commands_without_prompts -->
- `sandbox_mode` set to `read-only` or `workspace-write`: "Ruled out" says the sandbox limits what commands can write. ([#312](https://github.com/chalkbadger/stay-safe/issues/312)) <!-- test_ruled_out.py::test_a_restricted_sandbox_rules_out_unrestricted_filesystem -->
- `sandbox_mode = "danger-full-access"`: the `unrestricted_filesystem` finding and no statement that the sandbox limits writes. ([#312](https://github.com/chalkbadger/stay-safe/issues/312)) <!-- test_ruled_out.py::test_a_restricted_sandbox_rules_out_unrestricted_filesystem -->
- An enabled MCP server with `default_tools_approval_mode = "prompt"` under `approval_policy = "on-request"`: "Ruled out" says the server's tools ask before each call. ([#312](https://github.com/chalkbadger/stay-safe/issues/312)) <!-- test_ruled_out.py::test_a_prompting_mcp_server_rules_out_automatic_tools -->
- That server, or one of its tools, set to `approve`: the `automatic_tools` finding and no statement that its tools ask. ([#312](https://github.com/chalkbadger/stay-safe/issues/312)) <!-- test_ruled_out.py::test_a_prompting_mcp_server_rules_out_automatic_tools -->
- That server set to `auto` or turned off, or `approval_policy = "never"`: no statement that its tools ask. ([#312](https://github.com/chalkbadger/stay-safe/issues/312)) <!-- test_ruled_out.py::test_a_prompting_mcp_server_rules_out_automatic_tools -->
- Anything under "Not checked" for the file, such as an invalid setting, a hook, a `permissions` or `profiles` table, a profile selector, extra writable folders or a `features` field stay-safe doesn't read: that gap and no ruled-out statement for the file. ([#312](https://github.com/chalkbadger/stay-safe/issues/312)) <!-- test_ruled_out.py::test_any_gap_in_a_file_blocks_every_statement_for_it -->
- A `hooks.json` in the Codex folder stay-safe reads: that gap and no ruled-out statement for that folder's `config.toml`. ([#312](https://github.com/chalkbadger/stay-safe/issues/312)) <!-- test_ruled_out.py::test_a_hooks_json_found_beside_the_config_blocks_its_statements -->
- Gaps only about stay-safe itself, such as its revision or one of its own files: the ruled-out statements stay. ([#312](https://github.com/chalkbadger/stay-safe/issues/312)) <!-- test_ruled_out.py::test_gaps_about_stay_safe_itself_leave_the_statements -->
- Markdown, plain text or JSON: the same ruled-out statements, with the server's address withheld. ([#312](https://github.com/chalkbadger/stay-safe/issues/312)) <!-- test_ruled_out.py::test_markdown_plain_and_json_give_the_same_statements_without_withheld_values -->
- A file no rule matches: "That doesn't mean your setup is safe" and the full-scope link stay beside the ruled-out statements. ([#312](https://github.com/chalkbadger/stay-safe/issues/312)) <!-- test_ruled_out.py::test_a_clean_report_keeps_its_caution_and_scope -->

### Codex skills and `environments.toml` left for me to review
Tests: [test_skills_and_environments.py](../tests/understand_inspection_limits/test_skills_and_environments.py)

- Skills and `environments.toml` in my Codex folder: both under "Not checked", contents withheld. ([#142](https://github.com/chalkbadger/stay-safe/issues/142)) <!-- test_skills_and_environments.py::test_skills_and_environments_toml_each_give_their_own_gap -->
- A short path and a longer link to the same skill in my Codex skills folder: the skills under "Not checked". ([#142](https://github.com/chalkbadger/stay-safe/issues/142)) <!-- test_skills_and_environments.py::test_a_skill_in_the_skills_folder_gives_the_gap_and_exits_2 -->
- A skill under `~/.agents/skills`: that folder under "Not checked", also when I move my Codex home or keep skills in `$CODEX_HOME/skills` too. ([#319](https://github.com/chalkbadger/stay-safe/issues/319)) <!-- test_skills_and_environments.py::test_user_skills_name_the_folder_to_review_with_either_codex_home -->
- `CODEX_HOME` set to `~/.agents`: one review location for my skills. ([#319](https://github.com/chalkbadger/stay-safe/issues/319)) <!-- test_skills_and_environments.py::test_one_review_location_when_codex_home_is_the_agents_folder -->
- One skills folder reached both as my Codex skills folder and as `~/.agents/skills`, through `..`, a link or different letter case: one review location for my skills. ([#319](https://github.com/chalkbadger/stay-safe/issues/319)) <!-- test_skills_and_environments.py::test_one_review_location_when_both_skills_paths_reach_the_same_folder -->
- A user skills folder stay-safe can't list: the folder it couldn't check. ([#319](https://github.com/chalkbadger/stay-safe/issues/319)) <!-- test_skills_and_environments.py::test_unlistable_user_skills_folder_names_the_folder_it_could_not_check -->
- A skill in my Codex skills folder and an unlistable folder under `~/.agents/skills`: both the skills gap and the folder it couldn't check. ([#319](https://github.com/chalkbadger/stay-safe/issues/319)) <!-- test_skills_and_environments.py::test_a_found_skill_and_an_unlistable_user_skills_folder_each_give_their_gap -->
- An empty `HOME` or a home folder stay-safe can't look up: `~/.agents/skills` wasn't checked, and how to fix that. ([#319](https://github.com/chalkbadger/stay-safe/issues/319)) <!-- test_skills_and_environments.py::test_unknown_home_folder_names_the_user_skills_folder_it_could_not_check -->
- My only user skill in a hidden folder under `~/.agents/skills`: no warning about skills. ([#319](https://github.com/chalkbadger/stay-safe/issues/319)) <!-- test_skills_and_environments.py::test_user_skill_discovery_observes_the_existing_search_boundaries -->
- A link to a hidden user skill from a folder stay-safe searches: `~/.agents/skills` under "Not checked". ([#319](https://github.com/chalkbadger/stay-safe/issues/319)) <!-- test_skills_and_environments.py::test_user_skill_discovery_observes_the_existing_search_boundaries -->
- `environments.toml` that is a folder in my Codex home: stay-safe couldn't check it because it isn't a regular file. ([#142](https://github.com/chalkbadger/stay-safe/issues/142)) <!-- test_skills_and_environments.py::test_environments_toml_that_is_not_a_file_gives_its_own_gap -->
- My Codex skills folder linked to a folder I can't open: stay-safe couldn't check my skills. ([#142](https://github.com/chalkbadger/stay-safe/issues/142)) <!-- test_skills_and_environments.py::test_permission_error_on_a_linked_skills_folder_reports_failure -->

### Codex cached web search with full access
Tests: [test_web_search.py](../tests/understand_inspection_limits/test_web_search.py)

- `web_search = "cached"` with full access: why Codex can use live search, and how to turn the search tool off. ([#321](https://github.com/chalkbadger/stay-safe/issues/321)) <!-- test_web_search.py::test_full_access_explains_when_cached_search_can_go_live -->
- Cached search in a restricted sandbox, or another search mode with full access: the configured mode, with no live-search gap. ([#321](https://github.com/chalkbadger/stay-safe/issues/321)) <!-- test_web_search.py::test_other_search_and_sandbox_modes_keep_the_configured_preference -->
- Cached search in one file and full access in another: the search mode in its own file, with no full-access note. ([#321](https://github.com/chalkbadger/stay-safe/issues/321)) <!-- test_web_search.py::test_cached_search_and_full_access_in_separate_files_stay_independent -->

### Codex App settings left for me to check
Tests: [test_account_links.py](../tests/understand_inspection_limits/test_account_links.py), [test_apps_server_launch.py](../tests/understand_inspection_limits/test_apps_server_launch.py), [test_status.py](../tests/understand_inspection_limits/test_status.py)

- An enabled named App with no account map or an empty one: the same tool findings. A populated or malformed map: a gap that withholds account identifiers. ([#175](https://github.com/chalkbadger/stay-safe/issues/175)) <!-- test_account_links.py::test_only_an_empty_account_map_clears_the_account_gap -->
- A `command` on the reserved `codex_apps` server: no program finding, and launches outside a session listed under "Not checked". ([#322](https://github.com/chalkbadger/stay-safe/issues/322)) <!-- test_apps_server_launch.py::test_reserved_command_has_a_gap_only_for_launches_outside_a_session -->
- A header helper on the reserved `codex_apps` server: the setting to review before checking server status without an active session. ([#322](https://github.com/chalkbadger/stay-safe/issues/322)) <!-- test_apps_server_launch.py::test_reserved_http_header_helper_is_named_for_review_without_disclosing_it -->
- An AI reviewer on an App tool: "Not checked" names the setting and says a policy can require human review. ([#231](https://github.com/chalkbadger/stay-safe/issues/231)) <!-- test_status.py::test_app_tool_ai_reviewer_is_named_and_explains_policy_limits -->
- Automatic review of an app's tool calls: that reviewer under "Not checked". `user` or no reviewer stays clean. <!-- test_status.py::test_app_auto_reviewer_is_named_as_unchecked -->
- Automatic review on `apps._default` and a named App, then only the App's reviewer removed: the default reviewer stays under "Not checked", the run still exits 2, and the advice says the App can still inherit automatic review from `apps._default`. <!-- test_status.py::test_removing_an_app_reviewer_can_leave_the_default_reviewer_in_place -->

### How much of a Codex file the report interpreted
Tests: [test_counts.py](../tests/understand_inspection_limits/test_counts.py)

- Three supported settings plus `[features]`, `[plugins."a@b"]` and `[tui]` tables: 4 interpreted, 2 not checked and 0 not recognized, of 6 top-level settings. ([#313](https://github.com/chalkbadger/stay-safe/issues/313)) <!-- test_counts.py::test_counts_add_up_to_the_top_level_settings_in_the_file -->
- `model` added to that file: the interpreted count rises by one, the others stay the same. ([#313](https://github.com/chalkbadger/stay-safe/issues/313)) <!-- test_counts.py::test_one_more_supported_setting_raises_only_the_interpreted_count -->
- An unknown table added to that file: only the not-recognized count rises by one. ([#313](https://github.com/chalkbadger/stay-safe/issues/313)) <!-- test_counts.py::test_one_unknown_table_raises_only_the_not_recognized_count -->
- An empty file: zero counts and no claim that the report covers the whole file. ([#313](https://github.com/chalkbadger/stay-safe/issues/313)) <!-- test_counts.py::test_an_empty_file_reports_zero_counts_without_claiming_full_coverage -->
- Two selected files: each file's counts under its own label. ([#313](https://github.com/chalkbadger/stay-safe/issues/313)) <!-- test_counts.py::test_each_selected_file_gets_its_own_counts -->
- A server table with a setting that stops Codex loading the file, named by no Not checked item: counted as interpreted. ([#313](https://github.com/chalkbadger/stay-safe/issues/313)) <!-- test_counts.py::test_a_table_codex_cannot_load_counts_as_interpreted_when_no_not_checked_item_names_it -->
- A top-level setting a Not checked item names, such as `projects`, `profile`, `profiles`, `permissions`, `windows`, `otel`, `hooks` or `mcp_servers`: counted as not checked, not as interpreted or not recognized. ([#313](https://github.com/chalkbadger/stay-safe/issues/313)) <!-- test_counts.py::test_each_setting_a_not_checked_item_names_counts_as_not_checked -->
- `[windows]` named by the Windows read-limit item: `windows` counted as not checked, with any other `windows` field listed there too. Without that item: `windows` counted as not recognized. ([#313](https://github.com/chalkbadger/stay-safe/issues/313)) <!-- test_counts.py::test_windows_counts_as_not_checked_only_when_the_windows_read_limit_item_names_it -->
- Markdown, plain or JSON output: the same counts, given as numbers in JSON. ([#313](https://github.com/chalkbadger/stay-safe/issues/313)) <!-- test_counts.py::test_markdown_plain_and_json_show_the_same_counts -->
- An unknown top-level setting with a private name and value: counted without its name or value in Markdown, plain or JSON output. ([#313](https://github.com/chalkbadger/stay-safe/issues/313)) <!-- test_counts.py::test_counting_an_unknown_setting_withholds_its_name_and_value -->

## [follow_rule_evidence] I can follow a finding to its rule's evidence and challenges.
Issue: https://github.com/chalkbadger/stay-safe/issues/100
Tests: [tests/follow_rule_evidence/](../tests/follow_rule_evidence/)

### Rule links in each finding
Tests: [test_index.py](../tests/follow_rule_evidence/test_index.py)

- Markdown, HTML or plain text report: each finding's rule linked at the report revision, or plain text when that revision is unknown, and no link to the rule code. ([#604](https://github.com/chalkbadger/stay-safe/issues/604)) <!-- test_index.py::test_readable_rule_links_follow_revision_and_unknown_stays_plain -->
- The saved-approval finding and its rule index entry: links to incidents I26 and I30. ([#133](https://github.com/chalkbadger/stay-safe/issues/133)) <!-- test_index.py::test_saved_approval_links_to_both_incident_entries_in_the_report_and_index -->

### The rule index in `docs/rules.md`
Tests: [test_index.py](../tests/follow_rule_evidence/test_index.py)

- Each rule's section: setting rows and incident references that match the rule, local links that resolve, and GitHub search and challenge form URLs. <!-- test_index.py::test_index_matches_rules_incidents_and_resolvable_links -->
- The challenge form: the `challenge` label the index searches for, and a required finding field the index fills with the rule ID. <!-- test_index.py::test_index_matches_rules_incidents_and_resolvable_links -->
- `network_access` and `commands_without_prompts`: a note on what their citations support, linking the incidents, rules and sources it names. ([#144](https://github.com/chalkbadger/stay-safe/issues/144)) <!-- test_index.py::test_index_matches_rules_incidents_and_resolvable_links -->

## [see_where_commands_reach_credentials] I see where commands can reach my credentials, without the report showing them.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_where_commands_reach_credentials/](../tests/see_where_commands_reach_credentials/)

### Showing the credential names a Codex command received with `--check-env`
Tests: [test_environment.py](../tests/see_where_commands_reach_credentials/test_environment.py)

- `Show matching names` chosen: each recognized name with its service and what to do, without its value being read. ([#58](https://github.com/chalkbadger/stay-safe/issues/58)) <!-- test_environment.py::test_only_names_are_compared_and_each_match_names_the_service -->
- Any other answer: no names or values, and the notice about who sees them comes before the choice. ([#58](https://github.com/chalkbadger/stay-safe/issues/58)) <!-- test_environment.py::test_names_are_withheld_until_the_recipient_notice_and_exact_choice -->
- Two commands with different variables: each shows only the names it received. ([#58](https://github.com/chalkbadger/stay-safe/issues/58)) <!-- test_environment.py::test_two_processes_report_only_the_names_each_received -->
- Only unlisted names: a note that credentials stored under other names would go undetected. ([#58](https://github.com/chalkbadger/stay-safe/issues/58)) <!-- test_environment.py::test_unlisted_names_give_the_limit_of_a_zero_match -->
- Input or output redirected, or `--check-env` combined with a report option: an error that points to `--check-env`. ([#58](https://github.com/chalkbadger/stay-safe/issues/58)) <!-- test_environment.py::test_redirected_streams_and_report_options_cannot_reveal_names -->
- Input or output redirected, or `--check-env` combined with a report option: no report, exit 1. ([#58](https://github.com/chalkbadger/stay-safe/issues/58)) <!-- test_environment.py::test_redirected_streams_and_report_options_cannot_reveal_names -->
- Names revealed, then a report printed, saved, or exported as JSON or SARIF: no variable names or values in any of them. ([#58](https://github.com/chalkbadger/stay-safe/issues/58)) <!-- test_environment.py::test_revealing_then_saving_and_exporting_keeps_the_inventory_private -->

### Codex environment variables passed to commands
Tests: [test_codex_environment_risks.py](../tests/see_where_commands_reach_credentials/test_codex_environment_risks.py), [test_what_to_do.py](../tests/see_where_commands_reach_credentials/test_what_to_do.py)

- No policy, or `inherit = "all"` in my file: the warning says whether Codex's default or my file passes variables to commands. ([#369](https://github.com/chalkbadger/stay-safe/issues/369)) <!-- test_codex_environment_risks.py::test_each_file_names_the_source_of_inheritance_in_the_overview_and_finding -->
- Any such warning: the example of private code a command receiving `GITHUB_TOKEN` can read. ([#369](https://github.com/chalkbadger/stay-safe/issues/369)) <!-- test_codex_environment_risks.py::test_each_file_names_the_source_of_inheritance_in_the_overview_and_finding -->
- The warning's last step: rerun with only `--check-env` in the Codex session I want to check. ([#58](https://github.com/chalkbadger/stay-safe/issues/58)) <!-- test_what_to_do.py::test_environment_warning_offers_the_private_check_in_the_selected_session -->
- The manual command in the usage guide: variable names only, even when a value spans several lines. ([#58](https://github.com/chalkbadger/stay-safe/issues/58)) <!-- test_what_to_do.py::test_environment_check_lists_variable_names_without_values -->
- Policy fields stay-safe doesn't read: the starting `inherit` and name-filter settings, a note that the final environment is unchecked, and no private names or values. ([#244](https://github.com/chalkbadger/stay-safe/issues/244)) <!-- test_codex_environment_risks.py::test_extra_fields_preserve_the_starting_policy_and_leave_the_final_environment_unknown -->

### Codex server headers to review before sharing settings
Tests: [test_headers.py](../tests/see_where_commands_reach_credentials/test_headers.py)

- Default run with `http_headers` set: `--check-header-credentials` offered under Not checked. ([#358](https://github.com/chalkbadger/stay-safe/issues/358)) <!-- test_headers.py::test_default_warning_offers_the_local_check -->
- `Authorization` bearer token: how to move it to `bearer_token_env_var`, and how to revoke it if I already shared it. ([#358](https://github.com/chalkbadger/stay-safe/issues/358)) <!-- test_headers.py::test_bearer_finding_explains_moving_and_replacing_the_token -->
- `Accept` set to anything but `application/json`, or another header: which entry to check before sharing. ([#358](https://github.com/chalkbadger/stay-safe/issues/358)) <!-- test_headers.py::test_only_the_known_accept_value_clears_review -->
- `Authorization` header: a token finding only for a complete bearer value. ([#358](https://github.com/chalkbadger/stay-safe/issues/358)) <!-- test_headers.py::test_only_authorization_with_a_complete_bearer_value_is_a_finding -->
- Bearer tokens under two spellings of `Authorization`: every entry to remove. ([#358](https://github.com/chalkbadger/stay-safe/issues/358)) <!-- test_headers.py::test_case_variant_bearers_identify_every_entry_to_remove -->
- Two files with mixed headers: each result at its entry and file, beside my other findings and gaps. ([#358](https://github.com/chalkbadger/stay-safe/issues/358)) <!-- test_headers.py::test_mixed_tables_keep_positions_snapshots_and_other_results -->
- Token on a disabled server, or bearer value in a command server's `env`: no bearer finding, and the usual note about inline `env` values. ([#358](https://github.com/chalkbadger/stay-safe/issues/358)) <!-- test_headers.py::test_opt_in_keeps_disabled_servers_and_stdio_outside_the_header_check -->

### Saved Codex approvals that may contain credentials
Tests: [test_saved_credentials.py](../tests/see_where_commands_reach_credentials/test_saved_credentials.py)

- Literal credential beside variable references and an unchecked line: the warning only on the literal's line. ([#79](https://github.com/chalkbadger/stay-safe/issues/79)) <!-- test_saved_credentials.py::test_only_rules_with_a_literal_credential_are_flagged_on_their_own_lines -->
- `mysql -p<password>` or `curl -u user:<password>`: the warning only on the line with a literal password. ([#79](https://github.com/chalkbadger/stay-safe/issues/79)) <!-- test_saved_credentials.py::test_mysql_and_curl_password_options_require_a_literal_in_the_right_command -->
- Flagged approval in a complete or incomplete rules file: its line and possible credential first, then what can override the approval. ([#79](https://github.com/chalkbadger/stay-safe/issues/79)) <!-- test_saved_credentials.py::test_credential_headline_comes_first_and_keeps_qualifications_in_each_report -->
- Rules file selected with `--rules` or found by stay-safe: the flagged lines in every format, without their command or value. ([#79](https://github.com/chalkbadger/stay-safe/issues/79)) <!-- test_saved_credentials.py::test_reports_identify_the_matching_line_without_disclosing_its_command_or_value -->
- Similar options, assignments and headers such as `--password-file`, `TOKENIZER=` or `X-Authorization`: the approvals with no credential warning. ([#79](https://github.com/chalkbadger/stay-safe/issues/79)) <!-- test_saved_credentials.py::test_nearby_words_are_not_treated_as_literal_credentials -->
- A `grep` or `git grep` pattern, or a `curl` user agent, that is an option name such as `--password` or `-u`: no warning for that line. ([#79](https://github.com/chalkbadger/stay-safe/issues/79)) <!-- test_saved_credentials.py::test_an_option_name_given_as_another_options_value_is_not_a_password -->
- Password changed to a variable reference: the ordinary approval, with no warning and no claim that the file is secret-free. ([#79](https://github.com/chalkbadger/stay-safe/issues/79)) <!-- test_saved_credentials.py::test_unrecognized_values_leave_the_ordinary_saved_approval_visible -->

### Saved Codex approvals that store a whole shell command
Tests: [test_saved_credentials.py](../tests/see_where_commands_reach_credentials/test_saved_credentials.py)

- `["/bin/bash", "-lc", "<command>"]` in a complete or incomplete rules file: a note that any token or password in it is in the file in plain text, and a step to delete the line and rotate the secret; `["git", "status"]` gets neither, and the command's words stay out of every report. ([#79](https://github.com/chalkbadger/stay-safe/issues/79)) <!-- test_saved_credentials.py::test_a_saved_whole_shell_command_says_secrets_in_it_are_in_the_file_and_how_to_remove_them -->
- Exactly `bash`, `sh` or `zsh` (any path), then `-c` or `-lc`, then one command string: the whole-command note; other shells, flags or word counts get none, and one holding a recognized credential gets only the credential warning. ([#79](https://github.com/chalkbadger/stay-safe/issues/79)) <!-- test_saved_credentials.py::test_only_a_shell_with_c_or_lc_and_one_command_string_counts_as_a_whole_shell_command -->
- Command string empty or only spaces, such as `["bash", "-c", ""]`: the ordinary approval, with no whole-command note or step to delete and rotate, in Markdown or JSON. ([#79](https://github.com/chalkbadger/stay-safe/issues/79)) <!-- test_saved_credentials.py::test_an_empty_or_spaces_only_command_string_gets_no_whole_command_note -->

### Credentials Claude Code's `env` setting passes to every command
Tests: [test_env_credentials.py](../tests/see_where_commands_reach_credentials/test_env_credentials.py)

- `env` sets `ANTHROPIC_API_KEY`, `DATABASE_URL` or both: in all five formats, every command Claude runs and every program it starts gets them, with advice to remove them from `env` or set `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` to `1`; every format except SARIF cites I36 and I23, and no format shows the values. ([#726](https://github.com/chalkbadger/stay-safe/issues/726)) <!-- test_env_credentials.py::test_credential_names_in_env_warn_in_all_five_formats_without_their_values -->
- Only recognized names in `env`: the finding, and `env` off the Not checked list. ([#726](https://github.com/chalkbadger/stay-safe/issues/726)) <!-- test_env_credentials.py::test_only_recognized_names_give_the_finding_and_take_env_off_not_checked -->
- Only `DISABLE_AUTO_COMPACT`: no finding, and `env` under Not checked. An unrecognized name beside a recognized one keeps `env` under Not checked and appears in no format. ([#726](https://github.com/chalkbadger/stay-safe/issues/726)) <!-- test_env_credentials.py::test_unrecognized_names_give_no_finding_keep_env_not_checked_and_stay_private -->
- Key moved out of `env`, then scanned again: the warning is gone. ([#726](https://github.com/chalkbadger/stay-safe/issues/726)) <!-- test_env_credentials.py::test_my_story_moving_the_key_out_clears_the_warning -->
- `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` set to `"1"`: the finding says the scrub is on, removes credentials it recognizes by name or value, and leaves GitHub tokens and proxy settings in place. ([#726](https://github.com/chalkbadger/stay-safe/issues/726)) <!-- test_env_credentials.py::test_scrub_on_says_what_it_removes_and_leaves -->
- `GH_TOKEN` or `GITHUB_TOKEN`: the finding says commands get it with the scrub on or off, and offers the scrub only when `env` also holds a name it can remove. ([#726](https://github.com/chalkbadger/stay-safe/issues/726)) <!-- test_env_credentials.py::test_github_tokens_reach_commands_with_the_scrub_on_or_off -->
- Scrub on: `ANTHROPIC_API_KEY` left out of the finding, and no finding when it is the only name; `OPENAI_API_KEY` stays, removed only when the scrub recognizes it. ([#726](https://github.com/chalkbadger/stay-safe/issues/726)) <!-- test_env_credentials.py::test_with_the_scrub_on_anthropic_api_key_is_left_out -->

### Possible credentials in Claude Code Bash approvals
Tests: [test_approvals.py](../tests/see_where_commands_reach_credentials/test_approvals.py)

- Literal password, bearer value, or token or secret assignment replaced with a variable reference: the approval stays, and its credential warning clears. ([#430](https://github.com/chalkbadger/stay-safe/issues/430)) <!-- test_approvals.py::test_each_literal_warns_and_its_variable_reference_leaves_the_approval_visible -->
- A port number or another argument outside the literal check: only the ordinary approval finding. ([#430](https://github.com/chalkbadger/stay-safe/issues/430)) <!-- test_approvals.py::test_similar_commands_without_a_stored_credential_keep_only_their_approval -->
- Credential in an approval ending in `:*`: the same warning as one ending in ` *`, also when a deny rule blocks Bash. ([#430](https://github.com/chalkbadger/stay-safe/issues/430)) <!-- test_approvals.py::test_a_trailing_colon_wildcard_warns_like_a_space_wildcard -->
- Report on a `:*` approval holding a credential: no stored value, and no suggestion to have an agent show the rule. ([#430](https://github.com/chalkbadger/stay-safe/issues/430)) <!-- test_approvals.py::test_every_format_keeps_a_colon_wildcard_value_out_and_never_asks_an_agent_to_show_the_rule -->
- Terminal, Markdown, JSON, SARIF or the saved page: the flagged approval identified by position, without its command or value. ([#430](https://github.com/chalkbadger/stay-safe/issues/430)) <!-- test_approvals.py::test_each_output_locates_the_rule_and_keeps_its_private_contents_out -->
- Approval moved in a file that also has an ask or deny rule: the warning follows it to its new position. ([#430](https://github.com/chalkbadger/stay-safe/issues/430)) <!-- test_approvals.py::test_warning_tracks_its_original_list_position_even_with_competing_rules -->
- Project with a local settings file: its Bash credential warning only after I select that file. ([#430](https://github.com/chalkbadger/stay-safe/issues/430)) <!-- test_approvals.py::test_discovery_warns_for_files_read_and_selecting_the_local_file_checks_its_approvals -->

### Claude Code commands that can read or change files outside the sandbox
Tests: [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py)

- Sandbox off: in Markdown, JSON and SARIF, commands can read my credential files, a path the shell builds (such as the glob in `cat .en?`) or a program that opens files itself can get past my `Read` deny rules, and the sandbox applies those rules to the files commands open. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_each_selected_file_supplies_its_own_credential_read_evidence -->
- Auto mode with the sandbox off: commands can read `~/.ssh`, `~/.aws` and `.env` files, and the fix names `sandbox.enabled`, `sandbox.filesystem.denyRead`, `sandbox.allowUnsandboxedCommands` and `sandbox.failIfUnavailable`. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_auto_mode_with_the_sandbox_off_says_commands_can_read_credentials_and_names_the_fix -->
- Sandbox off, or a command retried outside it: in Markdown, JSON and SARIF, those commands can also delete or change any file my account can, including my home directory, and the finding cites I34, I35, I55 and I57 beside I59. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_commands_outside_the_sandbox_can_delete_or_change_files_anywhere_my_account_can -->
- User mode `default`, a project `bypassPermissions` mode, or a deny rule for `Bash` or `Bash(*)`: no finding. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_a_user_mode_a_project_bypass_or_a_whole_bash_deny_gives_no_finding -->
- Sandbox on with `sandbox.allowUnsandboxedCommands` set to `false`, in my file or the project's: no credential-read finding. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_only_a_sandbox_that_is_on_with_the_retry_off_clears_the_finding -->
- My `false` for `sandbox.allowUnsandboxedCommands` against the project's `true`: the finding stays, and Check says my `false` holds from Claude Code 2.1.285. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_a_project_retry_that_older_versions_let_win_keeps_the_finding_for_those_versions -->
- A selected file's `Read` deny rule: withheld in Markdown, JSON and SARIF. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_each_selected_file_supplies_its_own_credential_read_evidence -->
- `Read` deny rules in my user settings: withheld in Markdown, JSON and SARIF. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_no_output_format_shows_configured_rule_text -->
- The `unsandboxed_reads` docs: they say the rule covers writes, list those incidents, and link the Claude Code docs on where the sandbox limits writes. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_the_rule_docs_list_the_delete_incidents_and_pin_where_the_sandbox_limits_writes -->

### Which Claude Code permission modes get the credential-read finding
Tests: [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py)

- No mode set: the finding says my sessions start in auto mode, and Not checked says that applies from Claude Code 2.1.283. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_no_mode_set_gives_the_finding_conditioned_on_the_built_in_auto_default -->
- Project mode `auto`, or no user settings file: the built-in auto mode finding; for the project's `auto`, Check says Claude Code ignores it in `.claude/settings.json`. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_a_project_auto_or_a_missing_user_file_gives_the_built_in_mode_finding -->
- No user mode, project mode `plan`, `default`, `acceptEdits` or `dontAsk`: the finding says VS Code sessions start in auto mode and terminal sessions start in the project's mode. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_another_project_mode_without_a_user_mode_names_vs_code_sessions -->
- `bypassPermissions` mode: the finding beside the bypass finding; a full sandbox leaves only the bypass finding. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_bypass_mode_gets_the_finding_beside_the_bypass_finding -->
- Two selected files, one `auto` and one `bypassPermissions`: each keeps its own findings. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_selected_explicit_modes_keep_their_findings -->
- Built-in auto mode relied on: Not checked says once which sessions start in auto mode from Claude Code 2.1.283. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_the_starting_mode_is_stated_once_where_the_finding_relies_on_the_built_in_auto_mode -->
- No user settings file, or one without a mode: 3 findings, 1 thing not checked, exit 2. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_restating_the_starting_mode_keeps_counts_and_exit_status -->

### Selected Claude Code settings files without a permission mode
Tests: [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py)

- Sandbox off or retries outside it allowed: how Bash commands could read my credential files in auto mode, and which sandbox settings to change. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_a_selected_file_without_a_mode_explains_its_credential_read_risk -->
- Same file: under Check, which sessions can start in auto mode. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_a_selected_file_without_a_mode_explains_its_credential_read_risk -->
- Same file: a Not checked note that the starting mode can't be established from it, and exit 2. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_a_selected_file_without_a_mode_explains_its_credential_read_risk -->
- Markdown, JSON or SARIF: the finding describes the risk in auto mode. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_each_selected_file_supplies_its_own_credential_read_evidence -->
- Two files selected: the credential-read finding names the file that warrants it. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_each_selected_file_supplies_its_own_credential_read_evidence -->

### Claude Code settings that leave the mode or sandbox uncertain
Tests: [test_claude_unsandboxed_reads.py](../tests/see_where_commands_reach_credentials/test_claude_unsandboxed_reads.py)

- Selected file with a missing, invalid or unchecked setting that could change the mode or the sandbox, including `disableAutoMode`: what couldn't be checked, and no credential-read finding. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_selected_files_keep_their_safeguards -->
- Invalid sandbox or mode value, an unparseable settings file, or a `.claude/settings.local.json` in my project: no credential-read finding. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_an_uncertain_sandbox_gives_no_finding -->
- `disableAutoMode` set to `disable`: no auto mode findings, and Not checked says sessions start in default mode instead; with `bypassPermissions` the credential-read finding stays. ([#621](https://github.com/chalkbadger/stay-safe/issues/621)) <!-- test_claude_unsandboxed_reads.py::test_disable_auto_mode_leaves_auto_findings_unchecked_but_keeps_the_bypass_finding -->

### Changing Codex helper programs and header tokens
Tests: [test_keep_or_change.py](../tests/see_where_commands_reach_credentials/test_keep_or_change.py)

- Server disabled when my notification starts the same program: the notification's finding remains. ([#10](https://github.com/chalkbadger/stay-safe/issues/10)) <!-- test_keep_or_change.py::test_disabling_the_server_leaves_a_notification_that_starts_the_same_program -->
- Server with `environment_id` set: which machine to identify before checking the program. ([#10](https://github.com/chalkbadger/stay-safe/issues/10)) <!-- test_keep_or_change.py::test_a_server_in_an_unknown_environment_directs_the_check_to_its_actual_host -->
- Server with `http_headers_helper`: removing it keeps the server enabled, and the server may stop authenticating. ([#10](https://github.com/chalkbadger/stay-safe/issues/10)) <!-- test_keep_or_change.py::test_http_header_helper_advice_distinguishes_authentication_from_disabling_tools -->
- Server or notification program path: whether it points inside the Codex app bundle, without the path or a guess at the program's purpose. ([#10](https://github.com/chalkbadger/stay-safe/issues/10)) <!-- test_keep_or_change.py::test_helper_location_does_not_identify_its_purpose_or_publisher -->
- One of two helpers turned off: which capability I give up, and which helper keeps its findings. ([#10](https://github.com/chalkbadger/stay-safe/issues/10)) <!-- test_keep_or_change.py::test_removing_the_notification_or_disabling_the_server_affects_only_that_helper -->
- Bearer token moved out of my settings file: a note that moving it doesn't revoke it or erase earlier copies. ([#10](https://github.com/chalkbadger/stay-safe/issues/10)) <!-- test_keep_or_change.py::test_moving_a_bearer_token_protects_future_copies_without_revoking_it -->

### Codex credential commands left unchecked
Tests: [test_status.py](../tests/see_where_commands_reach_credentials/test_status.py)

- AWS `credential_export` or `auth_refresh` commands: each under Not checked, whether or not the provider is selected. ([#118](https://github.com/chalkbadger/stay-safe/issues/118)) <!-- test_status.py::test_aws_credentials_name_each_unchecked_command -->
- Gateway `credential_export` command or `otel.headers_helper`: each under Not checked. ([#129](https://github.com/chalkbadger/stay-safe/issues/129)) <!-- test_status.py::test_gateway_and_otel_helpers_name_unchecked_commands -->

## [see_what_claude_code_does_without_asking] I see what Claude Code can do without asking me, including in auto mode.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_what_claude_code_does_without_asking/](../tests/see_what_claude_code_does_without_asking/)

### MCP tools Claude Code can use without asking me
Tests: [test_mcp_allow_rules.py](../tests/see_what_claude_code_does_without_asking/test_mcp_allow_rules.py)

- `mcp__<server>__*` or `mcp__<server>` in `permissions.allow`: Claude Code can use every tool on that server without asking, citing I7, I8 and I15, with advice to move tools that can write or delete data to `permissions.ask`. ([#727](https://github.com/chalkbadger/stay-safe/issues/727)) <!-- test_mcp_allow_rules.py::test_whole_server_rules_say_every_tool_on_the_server -->
- `mcp__<server>__<tool>`: a finding naming that one tool and its server. ([#727](https://github.com/chalkbadger/stay-safe/issues/727)) <!-- test_mcp_allow_rules.py::test_a_single_tool_rule_names_its_tool -->
- A server name containing `__`: `mcp__<server>__*` gets the same finding, and a deny rule that Claude Code applies to that server, such as `mcp__reports`, is named beside it. ([#727](https://github.com/chalkbadger/stay-safe/issues/727)) <!-- test_mcp_allow_rules.py::test_a_server_name_containing_double_underscores_is_read_in_the_wildcard_form -->
- A deny or ask rule for the same server or tool in the same file: that rule named beside the allowance, with whether it blocks or asks before all of the allowed tools or some of them. ([#727](https://github.com/chalkbadger/stay-safe/issues/727)) <!-- test_mcp_allow_rules.py::test_a_same_file_deny_or_ask_rule_is_named_beside_the_allowance -->
- Deny and ask rules for another server, including one whose name starts the allowed server's name (`mcp__git` beside `mcp__github`), for another tool or in another selected file: not named. ([#727](https://github.com/chalkbadger/stay-safe/issues/727)) <!-- test_mcp_allow_rules.py::test_rules_for_another_server_tool_or_file_are_not_named -->
- An MCP deny or ask rule in another form, such as `mcp__*`, in the same file: stay-safe says it didn't check whether that rule matches. ([#727](https://github.com/chalkbadger/stay-safe/issues/727)) <!-- test_mcp_allow_rules.py::test_a_deny_or_ask_rule_stay_safe_cannot_read_is_named_as_unchecked -->
- A withheld server or tool name beside a deny or ask rule: the finding names that rule only by its position. ([#727](https://github.com/chalkbadger/stay-safe/issues/727)) <!-- test_mcp_allow_rules.py::test_a_withheld_allowance_withholds_the_competing_rule_text_too -->
- A server or tool name that fails the rule for `.mcp.json` server names: the finding withholds that name in JSON, Markdown, plain text and SARIF. ([#727](https://github.com/chalkbadger/stay-safe/issues/727)) <!-- test_mcp_allow_rules.py::test_a_name_outside_the_shareable_rule_is_withheld -->
- Only these MCP rules in the allow list: no "outside reader coverage" gap. Other tools and other `mcp__` forms, such as `mcp__*` or a partial wildcard, still produce it. ([#727](https://github.com/chalkbadger/stay-safe/issues/727)) <!-- test_mcp_allow_rules.py::test_the_coverage_gap_goes_only_when_every_allow_rule_is_read -->
- Summary: these findings sit under a heading that names connected tools. ([#727](https://github.com/chalkbadger/stay-safe/issues/727)) <!-- test_mcp_allow_rules.py::test_the_summary_heading_says_connected_tools -->
- Whole-server rules narrowed to single read-only tools: only single-tool findings, each naming its tool. ([#727](https://github.com/chalkbadger/stay-safe/issues/727)) <!-- test_mcp_allow_rules.py::test_my_story_narrowing_to_read_only_tools_lists_each_tool -->

### Claude Code deny rules that block a whole tool
Tests: [test_claude_deny.py](../tests/see_what_claude_code_does_without_asking/test_claude_deny.py)

- `Bash` or `Bash(*)` denied in a file that allows Bash commands: the file blocks Claude Code from using Bash. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_whole_tool_bash_deny_leads_the_allowance_finding_with_the_block -->
- `Bash` or `Bash(*)` denied in a file that allows Bash commands: I can remove the allow rule without lifting the block. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_whole_tool_bash_deny_leads_the_allowance_finding_with_the_block -->
- Allow rule removed, `Bash` deny rule kept: the file still blocks Claude Code from using Bash. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_removing_the_allowance_keeps_the_block_without_a_gap -->
- Allow rule removed, `Bash` deny rule kept: nothing under Not checked. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_removing_the_allowance_keeps_the_block_without_a_gap -->
- A Bash ask rule beside a `Bash` deny rule: the finding says the file blocks Bash, not that it could ask for approval. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_same_file_ask_does_not_offer_approval_for_blocked_bash -->
- Bash blocked, an allow rule with a non-final `:*`: I still see how to correct the literal pattern. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_whole_bash_deny_keeps_the_literal_colon_explanation_and_pattern_edit -->
- Bash blocked, a Bash allow rule that may contain a credential: the credential warning stays on that rule. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_possible_credential_stays_named_when_bash_is_blocked -->
- Bash allowed in my project file and denied in my user file: the user rule that blocks it, and that it is the rule to keep. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_user_bash_deny_blocks_a_project_allowance -->
- `WebFetch` or another tool denied, every Bash command allowed: the Bash finding with no deny note. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_deny_rule_for_another_tool_leaves_the_bash_allowance_unchanged -->
- `WebFetch` both denied and allowed in one file: the file blocks Claude Code from using WebFetch. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_deny_rule_for_another_tool_leaves_the_bash_allowance_unchanged -->
- WebFetch denied, its domain wildcard allowed: I still see that from v2.1.186 the wildcard adds every host to the sandbox network allowlist. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_tool_wide_webfetch_deny_preserves_the_wildcard_sandbox_warning -->
- `Bash` denied in one discovered file, every WebFetch domain allowed in the other: I still see that the wildcard adds every host to the sandbox network allowlist. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_bash_deny_in_the_other_file_leaves_a_webfetch_allowance_unchanged -->

### Claude Code deny rules that cover only some commands or addresses
Tests: [test_claude_deny.py](../tests/see_what_claude_code_does_without_asking/test_claude_deny.py)

- Some Bash commands denied beside a broad Bash allowance: which deny rule limits that allowance. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_scoped_bash_deny_names_its_position_and_what_the_allowance_still_covers -->
- The same narrow Bash or WebFetch rule in both allow and deny: the advice names the deny rule to check before I rely on the allowance. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_scoped_deny_advice_leaves_narrow_allowance_overlap_unchecked -->
- The same scoped rule in both allow and deny: its matches were not checked. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_scoped_rules_do_not_promise_that_other_calls_are_allowed -->
- Bash denied with empty or space-padded wildcard parentheses: the deny rule's scope could not be determined. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_empty_or_padded_bash_denies_leave_command_coverage_unchecked -->
- WebFetch denied with an unsupported specifier: stay-safe could not check that rule. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_only_recognized_webfetch_deny_specifiers_are_called_blocks -->

### A Claude Code Bash deny rule beside sandbox auto-approval
Tests: [test_claude_deny.py](../tests/see_what_claude_code_does_without_asking/test_claude_deny.py)

- Bash denied and allowed in a file that requests sandbox auto-approval: the same edit to keep the block in Markdown and JSON. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_whole_bash_deny_takes_precedence_over_sandbox_approval_advice -->
- Bypass or auto mode in a file that denies all of Bash: the mode advice says the deny rule keeps Bash blocked. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_changing_permission_mode_leaves_the_same_file_whole_bash_deny_in_place -->
- My project file's rule 2 denies `Bash` or `Bash(*)`, my user file selects bypass mode with sandbox auto-approval: the mode advice names rule 2 in `.claude/settings.json` and doesn't say sandboxed Bash commands can still run without a prompt. My user file's Bash allowance keeps its own finding. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_project_bash_deny_blocks_the_mode_advice_and_leaves_the_user_allowance -->
- Only some Bash commands or another tool denied in the other file: the sandbox auto-approval warning stays. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_without_a_project_whole_bash_deny_the_sandbox_warning_stays -->
- An invalid `sandbox` setting in one discovered file, a whole-tool Bash deny in the other: which field to correct, and that the deny rule keeps Bash blocked if it applies. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_an_invalid_sandbox_keeps_the_other_files_bash_deny_visible -->
- Bash denied in the file whose `sandbox` or `sandbox.enabled` value is invalid: the result stays uncertain, even when the other file's value is also invalid. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_deny_in_the_file_with_the_invalid_sandbox_leaves_the_result_uncertain -->
- Two files selected separately: a Bash deny in one leaves the other's mode-change advice unchanged. ([#387](https://github.com/chalkbadger/stay-safe/issues/387)) <!-- test_claude_deny.py::test_a_whole_bash_deny_in_one_selected_snapshot_does_not_change_another_mode_finding -->

### Whether Claude Code in auto mode could push or open pull requests
Tests: [test_pushes.py](../tests/see_what_claude_code_does_without_asking/test_pushes.py)

- A selected file in auto mode with no rule covering `git push` or `gh pr create`: all five output formats say Claude can push, including to the default branch, and open pull requests without asking. Every format except SARIF also shows the `Bash(git push *)` and `Bash(gh pr create *)` ask rules to add and says they match the command as written; SARIF links the rule's documentation. ([#678](https://github.com/chalkbadger/stay-safe/issues/678)) <!-- test_pushes.py::test_selected_auto_mode_warns_in_all_five_formats -->
- Auto mode in my discovered settings: the push warning beside my other findings. ([#678](https://github.com/chalkbadger/stay-safe/issues/678)) <!-- test_pushes.py::test_discovered_auto_mode_shows_the_push_finding -->
- Built-in auto mode: the same warning. ([#678](https://github.com/chalkbadger/stay-safe/issues/678)) <!-- test_pushes.py::test_built_in_auto_mode_warns -->
- Sandbox on in auto mode: the warning stays. ([#678](https://github.com/chalkbadger/stay-safe/issues/678)) <!-- test_pushes.py::test_the_sandbox_does_not_hide_the_warning -->
- No mode set: the warning's setting is `permissions.defaultMode`, even with the sandbox on, and the credential-read and stop-programs findings still name `sandbox.enabled`. ([#678](https://github.com/chalkbadger/stay-safe/issues/678)) <!-- test_pushes.py::test_a_file_with_no_mode_names_the_mode_and_the_sandbox_findings_keep_the_sandbox -->
- The warning cites I67 and I64. ([#678](https://github.com/chalkbadger/stay-safe/issues/678)) <!-- test_pushes.py::test_discovered_auto_mode_shows_the_push_finding -->
- Ask or deny rules covering all of Bash, or both `git push` (through `git` or `git push`) and `gh pr create` (through `gh`, `gh pr` or `gh pr create`): no warning. ([#678](https://github.com/chalkbadger/stay-safe/issues/678)) <!-- test_pushes.py::test_a_covering_ask_or_deny_rule_clears_the_warning -->
- A rule covering only one of the two commands: the warning names only the other command and its ask rule. ([#678](https://github.com/chalkbadger/stay-safe/issues/678)) <!-- test_pushes.py::test_one_covered_command_leaves_advice_for_the_other -->
- Discovered settings, auto mode in my user file, a covering rule in my project file: no warning. ([#678](https://github.com/chalkbadger/stay-safe/issues/678)) <!-- test_pushes.py::test_discovery_combines_push_rules_across_files -->
- A file that sets `disableAutoMode` or selects another mode: no warning for that file. ([#678](https://github.com/chalkbadger/stay-safe/issues/678)) <!-- test_pushes.py::test_disabled_auto_and_other_modes_give_no_warning -->
- Narrower push and pull request rules, or commands written another way: the warning stays, and my rule arguments stay private. ([#678](https://github.com/chalkbadger/stay-safe/issues/678)) <!-- test_pushes.py::test_narrow_or_rewritten_push_rules_leave_the_warning_and_stay_private -->

### Whether Claude Code in auto mode could stop other programs
Tests: [test_processes.py](../tests/see_what_claude_code_does_without_asking/test_processes.py)

- Auto mode with the sandbox off: how I could lose my desktop session, the reported incident and the two deny rules to add. ([#682](https://github.com/chalkbadger/stay-safe/issues/682)) <!-- test_processes.py::test_auto_mode_warns_about_other_programs_and_shows_both_edits_and_limits -->
- Auto mode warning: why rules that match commands as written can't stop the same action inside a script. ([#682](https://github.com/chalkbadger/stay-safe/issues/682)) <!-- test_processes.py::test_auto_mode_warns_about_other_programs_and_shows_both_edits_and_limits -->
- Mode unset, an ask or deny rule for one of the two commands: the edit for the other command only. ([#682](https://github.com/chalkbadger/stay-safe/issues/682)) <!-- test_processes.py::test_ask_or_deny_leaves_only_the_other_edit -->
- Mode unset, an ask or deny rule for one of the two commands: how my rules match other commands is still not checked. ([#682](https://github.com/chalkbadger/stay-safe/issues/682)) <!-- test_processes.py::test_ask_or_deny_leaves_only_the_other_edit -->
- Ask or deny rules covering both commands or all of Bash: no process warning; the credential-read warning stays unless I deny all of Bash, and the classifier stays unchecked. ([#682](https://github.com/chalkbadger/stay-safe/issues/682)) <!-- test_processes.py::test_both_commands_or_all_bash_covered_leaves_the_read_warning_unless_bash_is_denied -->
- Built-in auto mode, one command covered in my user file and the other in my project file: no warning when discovered, but separate scans of those files each suggest their own missing rule. ([#682](https://github.com/chalkbadger/stay-safe/issues/682)) <!-- test_processes.py::test_discovery_combines_rules_but_separate_snapshots_keep_their_own_advice -->
- Two files selected: a process warning only for the one where auto mode can apply and Bash can run outside the sandbox. ([#682](https://github.com/chalkbadger/stay-safe/issues/682)) <!-- test_processes.py::test_only_auto_with_a_way_outside_the_sandbox_warns_and_disabled_auto_stays_unchecked -->
- A file that sets `disableAutoMode`: `disableAutoMode` under Not checked for that file. ([#682](https://github.com/chalkbadger/stay-safe/issues/682)) <!-- test_processes.py::test_only_auto_with_a_way_outside_the_sandbox_warns_and_disabled_auto_stays_unchecked -->
- One file sets `disableAutoMode`: the other snapshot still gets the credential-read warning. ([#682](https://github.com/chalkbadger/stay-safe/issues/682)) <!-- test_processes.py::test_only_auto_with_a_way_outside_the_sandbox_warns_and_disabled_auto_stays_unchecked -->
- Narrower rules: the warning stays in all five output formats, and my command arguments stay private. ([#682](https://github.com/chalkbadger/stay-safe/issues/682)) <!-- test_processes.py::test_unrelated_and_narrow_rules_stay_private_and_leave_both_edits -->

### Messages from another Claude Code session and my Bash allow rules
Tests: [test_peer_messages.py](../tests/see_what_claude_code_does_without_asking/test_peer_messages.py)

- Auto mode can apply, a narrow Bash allow rule, `crossSessionInbound` `accept` or unset: all five output formats say a message from another of my sessions can start a turn that runs my allow-rule commands without the classifier. Every format except SARIF also suggests `autoMode.classifyAllShell` for Claude Code v2.1.224 or later; SARIF links the rule's documentation. The finding names the rules and also suggests `crossSessionInbound: "refuse"`. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_peer_messages.py::test_accept_or_unset_warns_in_all_five_formats -->
- `refuse`, `hold`, a value Claude Code doesn't recognize, or `autoMode.classifyAllShell: true`: no warning. The report says an unrecognized value holds messages only from Claude Code v2.1.248, and that a selected file's `classifyAllShell: true` counts only when that file is my user settings or passed with `--settings`. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_peer_messages.py::test_refuse_hold_unrecognized_or_classify_all_shell_clears_it -->
- `autoMode.classifyAllShell: true` added to my user settings: the warning goes away. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_peer_messages.py::test_my_story_adding_classify_all_shell_to_user_settings_clears_it -->
- Two files selected: each file's warning counts only that file's allow rules and `crossSessionInbound`. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_peer_messages.py::test_each_selected_file_counts_only_its_own_rules_and_inbound_value -->
- Discovered settings, `hold`, `refuse` or an unrecognized value in my project file: no warning. `autoMode.classifyAllShell: true` there leaves the warning, because Claude Code reads it only from user settings. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_peer_messages.py::test_discovery_reads_inbound_from_every_file_and_classify_all_shell_only_from_user_settings -->
- Narrow Bash allow rules in my project file: they count, and the warning names them by position and file. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_peer_messages.py::test_project_allow_rules_count_and_are_named_by_file -->
- Only `Bash` or `Bash(*)` allow rules, which auto mode drops, or a deny rule for all of Bash: no warning. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_peer_messages.py::test_only_broad_bash_allow_rules_or_a_bash_deny_give_no_warning -->
- Built-in auto mode: the warning. `disableAutoMode` or another mode: no warning. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_peer_messages.py::test_built_in_auto_mode_warns_and_other_modes_or_disabled_auto_do_not -->
- No mode set: the warning's setting is `permissions.defaultMode`. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_peer_messages.py::test_a_file_with_no_mode_names_the_mode -->
- My rule arguments, my other `autoMode` entries and an unrecognized `crossSessionInbound` value stay private. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_peer_messages.py::test_rule_arguments_and_unrecognized_values_stay_private -->

### Messages from another Claude Code session and my PowerShell allow rules
Tests: [test_powershell_rules.py](../tests/see_what_claude_code_does_without_asking/test_powershell_rules.py)

- Auto mode can apply, a narrow rule such as `PowerShell(git push *)`: the warning names the rule and says PowerShell allow rules; `autoMode.classifyAllShell: true` in my user settings or `crossSessionInbound: "refuse"` clears it. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_powershell_rules.py::test_narrow_powershell_rule_warns_and_user_classify_all_shell_or_refuse_clears_it -->
- Narrow Bash and narrow PowerShell allow rules: one warning names them together. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_powershell_rules.py::test_bash_and_powershell_rules_are_named_together -->
- Only `PowerShell` or `PowerShell(*)` allow rules, which auto mode drops: no warning. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_powershell_rules.py::test_only_broad_powershell_rules_give_no_warning -->
- A PowerShell rule whose scope stay-safe can't tell, such as `PowerShell( * )`: the report says so for that rule, and the warning doesn't name it. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_powershell_rules.py::test_powershell_rules_of_unknown_scope_are_named_as_not_checked_and_not_warned_about -->
- A deny rule for all of Bash: the warning for my PowerShell allow rules stays. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_powershell_rules.py::test_a_whole_bash_deny_clears_bash_rules_but_not_powershell_rules -->
- Not checked: stay-safe read my PowerShell allow rules only for this warning, and their arguments stay private. ([#699](https://github.com/chalkbadger/stay-safe/issues/699)) <!-- test_powershell_rules.py::test_not_checked_note_says_powershell_rules_were_read_only_for_the_peer_warning -->

### Claude Code `autoMode` lists, such as an `/auto-mode-setup` draft
Tests: [test_auto_mode_setup.py](../tests/see_what_claude_code_does_without_asking/test_auto_mode_setup.py)

- An accepted `/auto-mode-setup` draft as my user settings or a selected file: my `environment` and `allow` lists without `"$defaults"` replace Claude Code's built-in lists and miss later updates; the Trusted repo and Source control entries, named by position, apply in every project ("In your user settings" when discovered, "If this file is your user settings" when selected); and the push warning shows both ask rules. Adding `"$defaults"`, removing those entries and adding both ask rules clears all of it. ([#656](https://github.com/chalkbadger/stay-safe/issues/656)) <!-- test_auto_mode_setup.py::test_the_setup_draft_in_user_settings_shows_each_item_and_the_fix_clears_them -->
- `environment` with `"$defaults"` and only other slots: no list or trust item, and nothing under Not checked. ([#656](https://github.com/chalkbadger/stay-safe/issues/656)) <!-- test_auto_mode_setup.py::test_defaults_beside_another_slot_gives_no_list_or_trust_item -->
- `soft_deny` or `hard_deny` without `"$defaults"`: the built-in blocks are gone. ([#656](https://github.com/chalkbadger/stay-safe/issues/656)) <!-- test_auto_mode_setup.py::test_deny_lists_without_defaults_say_the_built_in_blocks_are_gone -->
- A file passed with `--config`: each list note starts with "If this file is your user settings or passed with `--settings`". The same lists in my discovered user settings state the effect without it. ([#656](https://github.com/chalkbadger/stay-safe/issues/656)) <!-- test_auto_mode_setup.py::test_list_notes_state_the_effect_for_user_settings_and_qualify_it_for_a_selected_file -->
- Trust entries: only entries that start with the Trusted repo or Source control slot label, in any letter case, each named with its own label. ([#656](https://github.com/chalkbadger/stay-safe/issues/656)) <!-- test_auto_mode_setup.py::test_slot_labels_match_only_at_the_start_of_user_level_environment_entries -->
- An `autoMode` block in my project settings: Claude Code ignores it there, so it has no effect, and nothing else about its lists or entries. ([#656](https://github.com/chalkbadger/stay-safe/issues/656)) <!-- test_auto_mode_setup.py::test_auto_mode_only_in_project_settings_has_no_effect_and_nothing_else -->
- Entry text, paths and repo names stay out of every output format. ([#656](https://github.com/chalkbadger/stay-safe/issues/656)) <!-- test_auto_mode_setup.py::test_entry_text_stays_private_in_every_format -->
- A list that isn't a list, or an `autoMode` key stay-safe doesn't read: under Not checked. ([#656](https://github.com/chalkbadger/stay-safe/issues/656)) <!-- test_auto_mode_setup.py::test_lists_of_the_wrong_shape_and_unread_keys_are_not_checked -->
- `disableAutoMode` set: its Not checked item stays, and no push warning. ([#656](https://github.com/chalkbadger/stay-safe/issues/656)) <!-- test_auto_mode_setup.py::test_disabled_auto_mode_stays_not_checked_and_has_no_push_warning -->

### Claude Code continuing a task after a usage limit (`autoContinueAtUsageLimit`)
Tests: [test_auto_continue.py](../tests/see_what_claude_code_does_without_asking/test_auto_continue.py)

- Left out of my user settings file, unset in the project's `.claude/settings.json`: the setup line under my user settings file, citing I73, in Markdown and JSON. ([#731](https://github.com/chalkbadger/stay-safe/issues/731)) <!-- test_auto_continue.py::test_a_user_file_that_leaves_the_key_out_shows_the_line_when_the_project_does_not_set_it -->
- `true` in my user settings file: the same line, even when the project's `.claude/settings.json` sets the key. ([#731](https://github.com/chalkbadger/stay-safe/issues/731)) <!-- test_auto_continue.py::test_a_user_file_that_sets_true_shows_the_line_even_when_the_project_sets_the_key -->
- `false` in my user settings file: no such line. ([#731](https://github.com/chalkbadger/stay-safe/issues/731)) <!-- test_auto_continue.py::test_a_user_file_that_sets_false_shows_no_line -->
- Left out of my user settings file, set to either value in the project's `.claude/settings.json`: no such line. ([#731](https://github.com/chalkbadger/stay-safe/issues/731)) <!-- test_auto_continue.py::test_a_project_file_that_sets_the_key_turns_the_line_off_when_the_user_file_leaves_it_out -->
- The line never counts as a finding. ([#731](https://github.com/chalkbadger/stay-safe/issues/731)) <!-- test_auto_continue.py::test_the_line_is_never_counted_as_a_finding -->
- A value other than `true` or `false` in my user settings file, or in the project's `.claude/settings.json` while the user file leaves the key out: the key under Not checked and no such line. ([#731](https://github.com/chalkbadger/stay-safe/issues/731)) <!-- test_auto_continue.py::test_a_value_other_than_true_or_false_stays_not_checked_and_shows_no_line -->

### Push instructions in Claude Code instruction files
Tests: [test_push_instructions.py](../tests/see_what_claude_code_does_without_asking/test_push_instructions.py)

- My `AGENTS.md` says not to force-push, no ask or deny rule covers `git push`: all five output formats show a finding that names the file and the kind of instruction and says stay-safe found no setting that enforces it. Every format except SARIF also shows the `Bash(git push *)` ask rule to add and cites I67; the text formats say the instruction is context, not an enforced rule, that the finding applies when Claude Code loads this file, and label it an instruction file rather than a setting. ([#622](https://github.com/chalkbadger/stay-safe/issues/622)) <!-- test_push_instructions.py::test_finding_names_the_file_the_kind_and_the_ask_rule_in_every_format -->
- Scanning my project: the finding beside my other findings with exit status 0; adding `Bash(git push *)` to `permissions.ask` in my user settings removes it. ([#622](https://github.com/chalkbadger/stay-safe/issues/622)) <!-- test_push_instructions.py::test_the_command_reports_it_beside_other_findings -->
- The instruction in `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md` or `.claude/AGENTS.md`: the same finding, one for each file that holds it. ([#622](https://github.com/chalkbadger/stay-safe/issues/622)) <!-- test_push_instructions.py::test_each_project_instruction_file_is_read -->
- An ask or deny rule in my user or project settings covering all of Bash or `git push` (through `git` or `git push`, with a space or `:*`): no finding. ([#622](https://github.com/chalkbadger/stay-safe/issues/622)) <!-- test_push_instructions.py::test_a_covering_ask_or_deny_rule_clears_the_finding -->
- An allow rule, a narrower push rule or a push written another way: the finding stays. ([#622](https://github.com/chalkbadger/stay-safe/issues/622)) <!-- test_push_instructions.py::test_narrow_rules_and_allow_rules_leave_the_finding -->
- Ask rule `Bash(git push*)`, a form stay-safe doesn't recognize: the finding stays and says stay-safe recognized no rule covering `git push`, rather than that none exists. ([#622](https://github.com/chalkbadger/stay-safe/issues/622)) <!-- test_push_instructions.py::test_an_unrecognized_ask_rule_gets_the_qualified_wording -->
- Never, don't, do not, must not, shouldn't or no before a push, or asking before pushing: "not to push", or "not to force-push" for a force push alone. ([#622](https://github.com/chalkbadger/stay-safe/issues/622)) <!-- test_push_instructions.py::test_recognized_wordings_name_the_kind -->
- Text that mentions pushing without telling Claude not to push, including a negation in another clause such as "Never commit secrets, and always push to a branch", or no push instruction: no finding and nothing under Not checked. The scope section names each instruction file read and says its other instructions weren't checked; with no instruction file, it doesn't. ([#622](https://github.com/chalkbadger/stay-safe/issues/622)) <!-- test_push_instructions.py::test_other_text_gives_no_finding_and_the_scope_names_other_instructions -->
- Instruction text and the path to my project stay out of every output format. ([#622](https://github.com/chalkbadger/stay-safe/issues/622)) <!-- test_push_instructions.py::test_report_withholds_instruction_text_and_paths -->
- An instruction file that is a symbolic link, larger than 1 MiB or not UTF-8: named under Not checked, with no finding from it. ([#622](https://github.com/chalkbadger/stay-safe/issues/622)) <!-- test_push_instructions.py::test_unreadable_files_are_named_in_not_checked -->
- My `.claude` folder is a symbolic link: `.claude/CLAUDE.md` named under Not checked with exit status 2, and no finding from it. ([#622](https://github.com/chalkbadger/stay-safe/issues/622)) <!-- test_push_instructions.py::test_a_linked_claude_folder_is_not_followed -->

### What to do: switching Claude Code out of auto or bypass mode
Tests: [test_claude_advice.py](../tests/see_what_claude_code_does_without_asking/test_claude_advice.py)

- Leaving bypass mode in a settings file: whether its sandbox settings can still let eligible Bash commands run without a prompt. ([#271](https://github.com/chalkbadger/stay-safe/issues/271)) <!-- test_claude_advice.py::test_switching_mode_explains_the_sandbox_approval_left_in_each_file -->
- Leaving auto mode: whether eligible sandboxed Bash commands can still run without a prompt. ([#271](https://github.com/chalkbadger/stay-safe/issues/271)) <!-- test_claude_advice.py::test_auto_mode_advice_identifies_bash_auto_approval_that_survives_the_edit -->
- Leaving bypass mode with sandbox auto-approval discovered in another settings file: which setting can still let eligible Bash commands run without a prompt. ([#271](https://github.com/chalkbadger/stay-safe/issues/271)) <!-- test_claude_advice.py::test_discovery_names_the_sandbox_setting_that_survives_a_bypass_mode_edit -->
- Leaving auto or bypass mode: JSON and Markdown both show which sandbox settings were checked and where an override could change the result. ([#271](https://github.com/chalkbadger/stay-safe/issues/271)) <!-- test_claude_advice.py::test_auto_and_bypass_sandbox_advice_use_the_checked_files_in_json_and_markdown -->
- A selected settings file in auto mode: the edit to `default` starts with "If this is your user settings file". ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_advice.py::test_auto_mode_edit_is_conditional_on_user_settings -->
- Bypass requested in a discovered project file: which versions can honor it and where to check what selects the session mode. ([#271](https://github.com/chalkbadger/stay-safe/issues/271)) <!-- test_claude_advice.py::test_project_bypass_advice_checks_the_version_and_applicable_mode_source -->
- Leaving auto or bypass mode when stay-safe can't inspect the shared project settings: check that file before choosing where to change sandbox approval. ([#271](https://github.com/chalkbadger/stay-safe/issues/271)) <!-- test_claude_advice.py::test_an_uninspected_shared_file_changes_where_to_check_sandbox_approval_first -->
- My user settings leaving bypass mode, my project's `sandbox` or `sandbox.enabled` invalid, no other discovered file denying all of Bash: stay-safe can't tell whether eligible sandboxed Bash commands could still run without a prompt, and names the file and setting to correct before I run it again. ([#555](https://github.com/chalkbadger/stay-safe/issues/555)) <!-- test_claude_advice.py::test_an_unreadable_project_sandbox_leaves_the_bash_approval_question_open -->

## [see_what_the_sandbox_stops] I see what my sandbox actually stops.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_what_the_sandbox_stops/](../tests/see_what_the_sandbox_stops/)

### Claude Code commands that run unsandboxed when the sandbox can't start
Tests: [test_sandbox_fallback.py](../tests/see_what_the_sandbox_stops/test_sandbox_fallback.py)

- Sandbox on, `sandbox.failIfUnavailable` not `true`: the finding's edit sets `sandbox.failIfUnavailable` to `true`, and its check names `.claude/settings.local.json`, `--settings` and managed settings as other places that can set it. ([#679](https://github.com/chalkbadger/stay-safe/issues/679)) <!-- test_sandbox_fallback.py::test_the_finding_says_what_to_change_and_where_to_check -->
- Sandbox on, `sandbox.failIfUnavailable` not `true`: all five formats say that where the sandbox can't start, such as native Windows, Claude Code runs my commands unsandboxed. All but SARIF suggest setting it to `true` where every machine using these settings supports the sandbox; SARIF links the rule's documentation. ([#679](https://github.com/chalkbadger/stay-safe/issues/679)) <!-- test_sandbox_fallback.py::test_the_issue_settings_warn_in_all_five_formats -->
- The same settings discovered from the command line: the warning in the Markdown findings, naming native Windows, `sandbox.failIfUnavailable` and I11. ([#679](https://github.com/chalkbadger/stay-safe/issues/679)) <!-- test_sandbox_fallback.py::test_the_finding_shows_in_the_report_from_the_command_line -->
- Any permission mode, or none: the warning. ([#679](https://github.com/chalkbadger/stay-safe/issues/679)) <!-- test_sandbox_fallback.py::test_every_permission_mode_warns -->
- `sandbox.failIfUnavailable` `false` or unset: the warning; `true`: no warning. ([#679](https://github.com/chalkbadger/stay-safe/issues/679)) <!-- test_sandbox_fallback.py::test_false_or_unset_warns_and_true_clears_it -->
- During discovery, a file that could set `failIfUnavailable` wasn't read: no warning, and Not checked names that file. ([#679](https://github.com/chalkbadger/stay-safe/issues/679)) <!-- test_sandbox_fallback.py::test_discovery_gives_no_warning_when_a_file_that_could_set_the_value_was_not_read -->
- Sandbox off or unclear, or `failIfUnavailable` invalid: no warning. ([#679](https://github.com/chalkbadger/stay-safe/issues/679)) <!-- test_sandbox_fallback.py::test_a_sandbox_that_is_off_or_unclear_gives_no_warning -->
- An invalid `failIfUnavailable`: listed under Not checked. ([#679](https://github.com/chalkbadger/stay-safe/issues/679)) <!-- test_sandbox_fallback.py::test_an_invalid_value_is_named_under_not_checked -->
- Several selected files: each file is warned from its own sandbox settings. ([#679](https://github.com/chalkbadger/stay-safe/issues/679)) <!-- test_sandbox_fallback.py::test_each_selected_file_is_its_own_snapshot -->
- During discovery: the warning follows the values my user and project settings leave in effect together, and names the file that turns the sandbox on. ([#679](https://github.com/chalkbadger/stay-safe/issues/679)) <!-- test_sandbox_fallback.py::test_discovery_combines_user_and_project_settings -->
- My setup lists whether Claude Code stops when the sandbox can't start. ([#679](https://github.com/chalkbadger/stay-safe/issues/679)) <!-- test_sandbox_fallback.py::test_the_setup_shows_whether_claude_code_stops_when_the_sandbox_cant_start -->
- The rule's entry and the `sandbox.failIfUnavailable` meanings row: they cite `anthropics/claude-code#117158`, `#117221` and incident I11. ([#679](https://github.com/chalkbadger/stay-safe/issues/679)) <!-- test_sandbox_fallback.py::test_the_rule_cites_the_reports_that_prompted_it -->

### Claude Code Bash auto-approval inside the sandbox
Tests: [test_claude_sandbox_settings.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_settings.py), [test_claude_sandbox_advice.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_advice.py)

- Sandbox on: whether the file sets automatic Bash approval or leaves it to a version-dependent default. ([#274](https://github.com/chalkbadger/stay-safe/issues/274)) <!-- test_claude_sandbox_settings.py::test_sandbox_approval_is_version_dependent_only_when_enabled_and_unset -->
- Broad Bash allowance with sandbox auto-approval on: where to turn off the auto-approval, which could still let eligible sandboxed commands run without asking after I remove the rule. ([#288](https://github.com/chalkbadger/stay-safe/issues/288)) <!-- test_claude_sandbox_advice.py::test_bash_allowance_edit_names_the_remaining_sandbox_approval -->
- Sandbox auto-approval beside a narrower Bash rule: the broad allowance advice keeps the reminder to check for overlapping rules. ([#288](https://github.com/chalkbadger/stay-safe/issues/288)) <!-- test_claude_sandbox_advice.py::test_broad_bash_advice_keeps_the_overlap_reminder_with_sandbox_auto_approval -->
- `sandbox.autoAllowBashIfSandboxed` set to `false`: advice to remove my broad Bash allowance, with no sandbox edit. ([#288](https://github.com/chalkbadger/stay-safe/issues/288)) <!-- test_claude_sandbox_advice.py::test_sandbox_edit_applies_only_to_a_broad_bash_allowance_with_both_options_on -->
- Bash allowance and sandbox settings selected as separate files: the allowance advice is based on its own file only. ([#288](https://github.com/chalkbadger/stay-safe/issues/288)) <!-- test_claude_sandbox_advice.py::test_separately_selected_sandbox_does_not_change_bash_allowance_advice -->

### Claude Code sandbox access to the Docker socket
Tests: [test_sockets.py](../tests/see_what_the_sandbox_stops/test_sockets.py)

- Sandbox on, `sandbox.network.allowUnixSockets` lists a Docker socket: a finding that sandboxed commands can control the Docker daemon and reach my whole machine on macOS, citing I16. When the same file turns the sandbox on, its sandbox line says "on, with exceptions" and names the setting. ([#728](https://github.com/chalkbadger/stay-safe/issues/728)) <!-- test_sockets.py::test_a_docker_socket_entry_gives_the_finding_and_names_the_exception -->
- A socket path, including one under my home folder: left out of every output format. ([#728](https://github.com/chalkbadger/stay-safe/issues/728)) <!-- test_sockets.py::test_socket_paths_stay_out_of_every_format -->
- `sandbox.network.allowAllUnixSockets: true` with the sandbox on: the finding, on that setting. ([#728](https://github.com/chalkbadger/stay-safe/issues/728)) <!-- test_sockets.py::test_every_unix_socket_gives_the_finding -->
- Both settings open the Docker socket: one finding, on `allowAllUnixSockets`. ([#728](https://github.com/chalkbadger/stay-safe/issues/728)) <!-- test_sockets.py::test_both_settings_give_one_finding_on_the_broader_setting -->
- Only other sockets listed, including a name that merely ends in `docker.sock`: no finding, and the sandbox line still names the exception. ([#728](https://github.com/chalkbadger/stay-safe/issues/728)) <!-- test_sockets.py::test_another_socket_gives_no_finding_but_names_the_exception -->
- An empty list or `allowAllUnixSockets: false`: the sandbox line says just "on". ([#728](https://github.com/chalkbadger/stay-safe/issues/728)) <!-- test_sockets.py::test_closed_sockets_leave_the_sandbox_line_plain -->
- Sandbox off, unset or invalid: no socket finding. ([#728](https://github.com/chalkbadger/stay-safe/issues/728)) <!-- test_sockets.py::test_sandbox_off_or_absent_gives_no_finding -->
- Docker socket entry removed: the finding goes away. ([#728](https://github.com/chalkbadger/stay-safe/issues/728)) <!-- test_sockets.py::test_removing_the_entry_clears_the_finding -->
- `sandbox` fields stay-safe doesn't read, such as `excludedCommands`: still under Not checked. ([#728](https://github.com/chalkbadger/stay-safe/issues/728)) <!-- test_sockets.py::test_sandbox_fields_stay_safe_does_not_read_still_give_the_gap -->
- A socket setting with the wrong type: listed under Not checked, with no finding. ([#728](https://github.com/chalkbadger/stay-safe/issues/728)) <!-- test_sockets.py::test_invalid_socket_settings_are_not_checked -->
- During discovery: a socket list in my user or my project file counts with my user file's sandbox, and a later `allowAllUnixSockets: false` or `enabled: false` clears the finding. ([#728](https://github.com/chalkbadger/stay-safe/issues/728)) <!-- test_sockets.py::test_discovery_combines_the_socket_settings_across_files -->
- Settings discovered without `--config`: the finding in the Markdown report. ([#728](https://github.com/chalkbadger/stay-safe/issues/728)) <!-- test_sockets.py::test_the_discovered_finding_reads_in_the_markdown_report -->

### Credential locations in my home folder that the Claude Code sandbox blocks
Tests: [test_claude_sandbox_read_blocks.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_read_blocks.py)

- `denyRead` covers `~/.ssh` alone: `~/.ssh` blocked, `~/.aws` and `.env` files in my home folder not, what to add, and none of my configured paths in Markdown. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_a_deny_for_ssh_alone_is_partial_names_the_rest_and_hides_the_paths -->
- `~/`, or `~/.ssh`, `~/.aws` and `~/**/.env` with any trailing form: all three blocked. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_home_or_each_location_counts_as_covering_all_three -->
- A counted entry ending in `/`: it blocks reads only from Claude Code v2.1.224, and which locations stay readable before that. Without the slash: no version note. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_entries_ending_in_a_slash_name_the_version_that_honors_them -->
- My user and project files each deny one location: both counted. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_lists_merge_across_the_user_and_project_files -->
- Nothing denied, or only absolute paths, `/**/.env` or `~/.aws/credentials`: none of the three blocked, and what to add. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_no_deny_entries_report_none_and_say_what_to_add -->
- An `allowRead` entry inside a blocked location, or `**/.env` in my user settings (which means `~/.claude`): that location isn't counted, and for `allowRead` I see which location it can re-open. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_a_narrower_allow_or_a_user_settings_env_pattern_is_not_counted -->
- An `allowRead` entry stay-safe can't place, such as the docs' `.` beside `~/`: the block is unconfirmed, with the kind of entry, rather than reported as missing. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_an_allow_entry_stay_safe_cant_place_leaves_the_block_unconfirmed -->
- A bare `~` denied: not counted; the block is unconfirmed, and `~/` is named as my home folder. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_a_bare_tilde_is_not_counted_as_the_home_folder -->
- `allowRead` of my whole home folder, `/` or a folder outside these locations: still blocked. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_a_wider_or_unrelated_allow_keeps_the_block -->
- `sandbox.filesystem.disabled` in my user settings: no location blocked. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_with_filesystem_isolation_disabled_nothing_is_covered -->
- `sandbox.filesystem.disabled` only in my project settings: the blocks still count, and a note that it has no effect there. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_a_project_filesystem_disabled_has_no_effect -->
- `permissions.blockReadsOutsideWorkingDirectories` set: not counted, with the reason, and the same result as without it. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_the_outside_reads_block_is_never_counted_and_says_so -->
- A location left unblocked when I have `Read` deny rules or `sandbox.credentials`: a note that stay-safe didn't check whether they block it. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_read_deny_rules_and_credentials_are_named_as_unchecked -->
- Sandbox off, or a settings file not inspected: no read-block line. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_no_line_when_the_sandbox_is_off_or_a_file_could_not_be_read -->
- Several selected files: each file with the sandbox on gets its own line. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_read_blocks.py::test_selected_files_each_get_their_own_line -->

### `.env` files in my project and the Claude Code sandbox
Tests: [test_claude_sandbox_project_env.py](../tests/see_what_the_sandbox_stops/test_claude_sandbox_project_env.py)

- My project's `.claude/settings.json` denies `**/.env` or `./**/.env`, my user settings deny `/`, or `~/**/.env` or `~/` is denied with the project inside my home folder: this project's `.env` files counted as blocked, what to add for the rest, and none of my paths. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_project_env.py::test_a_project_env_deny_counts_this_projects_env_files -->
- An `allowRead` entry that could reach the project (a project-relative path, a path inside the project or a wildcard that could match it): this project's `.env` files not counted, and a note that `allowRead` can re-open them. An absolute path stay-safe can't place: the block is unconfirmed. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_project_env.py::test_an_allow_entry_that_could_reach_the_project_keeps_its_env_files_uncounted -->
- `allowRead` wider than the project or outside it: this project's `.env` files still blocked. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_project_env.py::test_a_wider_or_unrelated_allow_keeps_the_project_block -->
- An `allowRead` entry wider than a `**/.env` or `~/**/.env` deny: those `.env` files blocked, with a note that on macOS before Claude Code v2.1.236 sandboxed commands can still read them. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_project_env.py::test_a_wider_allow_over_a_wildcard_env_deny_names_the_macos_version -->
- Home folder unknown: `~/` entries don't count for this project, and a `~/` `allowRead` entry can re-open its `.env` files. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_project_env.py::test_with_the_home_folder_unknown_home_entries_dont_count_for_the_project -->
- Only my user settings deny `**/.env` (which means `~/.claude`), or `~/**/.env` is denied with the project outside my home folder: this project's `.env` files not counted, and I can add `**/.env` to the project's `.claude/settings.json` to block them. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_project_env.py::test_a_user_settings_env_pattern_does_not_count_for_the_project -->
- No project settings file inspected, or files selected with `--config`: the line names only the home-folder locations. ([#633](https://github.com/chalkbadger/stay-safe/issues/633)) <!-- test_claude_sandbox_project_env.py::test_without_project_settings_the_line_names_only_the_home_folder -->

### Claude Code auto mode and hosts outside the sandbox's allowed domains
Tests: [test_sandbox_hosts.py](../tests/see_what_the_sandbox_stops/test_sandbox_hosts.py)

- Auto mode with the sandbox on: all five formats say the classifier can let a sandboxed command reach hosts outside my allowed domains. All but SARIF name `sandbox.network.strictAllowlist` and link Claude Code's settings reference; SARIF links the rule's documentation. ([#708](https://github.com/chalkbadger/stay-safe/issues/708)) <!-- test_sandbox_hosts.py::test_auto_mode_with_the_sandbox_on_gets_the_note_in_all_five_formats -->
- No mode set, sandbox on: the note, because auto can be the built-in mode. ([#708](https://github.com/chalkbadger/stay-safe/issues/708)) <!-- test_sandbox_hosts.py::test_a_file_with_no_mode_and_the_sandbox_on_gets_the_note -->
- `strictAllowlist: true`, `default` mode or the sandbox off: no note. `false`, `null` or any other value keeps it. ([#708](https://github.com/chalkbadger/stay-safe/issues/708)) <!-- test_sandbox_hosts.py::test_only_strict_allowlist_true_default_mode_or_the_sandbox_off_remove_the_note -->
- A selected file with `strictAllowlist: true`: its setup line says it counts only when this file is my user settings or passed with `--settings`. ([#708](https://github.com/chalkbadger/stay-safe/issues/708)) <!-- test_sandbox_hosts.py::test_a_selected_files_true_says_it_counts_only_as_user_settings_or_settings_flag -->
- `allowedDomains` or another `sandbox.network` field besides `strictAllowlist`: "Not checked: other `sandbox` settings", with the domains left out of the report. ([#708](https://github.com/chalkbadger/stay-safe/issues/708)) <!-- test_sandbox_hosts.py::test_other_sandbox_network_fields_stay_not_checked -->
- During discovery, `strictAllowlist: true` in my project's `.claude/settings.json`: the note stays, because Claude Code reads it only from user settings. ([#708](https://github.com/chalkbadger/stay-safe/issues/708)) <!-- test_sandbox_hosts.py::test_discovery_reads_strict_allowlist_only_from_user_settings -->
- `strictAllowlist: true` added to my user settings: the note goes away. ([#708](https://github.com/chalkbadger/stay-safe/issues/708)) <!-- test_sandbox_hosts.py::test_my_story_adding_strict_allowlist_to_user_settings_drops_the_note -->

### What each Codex sandbox mode allows with approvals set to `never`
Tests: [test_sandbox_overview.py](../tests/see_what_the_sandbox_stops/test_sandbox_overview.py)

- `read-only` with no permission profile: sandboxed commands can't change files. ([#353](https://github.com/chalkbadger/stay-safe/issues/353)) <!-- test_sandbox_overview.py::test_command_overview_explains_what_each_configured_sandbox_allows -->
- `workspace-write` with no permission profile: sandboxed commands can change files in my workspace and other writable folders. ([#353](https://github.com/chalkbadger/stay-safe/issues/353)) <!-- test_sandbox_overview.py::test_command_overview_explains_what_each_configured_sandbox_allows -->
- `danger-full-access` with no permission profile: ordinary commands can run without asking me and can change files my account can write. ([#353](https://github.com/chalkbadger/stay-safe/issues/353)) <!-- test_sandbox_overview.py::test_command_overview_explains_what_each_configured_sandbox_allows -->

### Codex sandbox and approval warnings
Tests: [test_conditions.py](../tests/see_what_the_sandbox_stops/test_conditions.py)

- `danger-full-access`: commands could change Codex's own settings, saved approvals and instructions. ([#229](https://github.com/chalkbadger/stay-safe/issues/229)) <!-- test_conditions.py::test_sandbox_off_explains_changes_to_settings_saved_approvals_and_instructions -->
- `never` with `read-only`, or `on-request` with `danger-full-access`: the matching warnings; `on-request` with `read-only` or `workspace-write`: no warning. <!-- test_conditions.py::test_command_prompt_and_filesystem_rules_have_independent_positive_and_negative_cases -->
- `danger-full-access` with `on-request` or `never`: ordinary commands, or MCP and app tool calls, can run without asking. ([#141](https://github.com/chalkbadger/stay-safe/issues/141)) <!-- test_conditions.py::test_full_access_lets_on_request_commands_and_never_tool_calls_run_without_asking -->

### Codex advice that keeps or tightens the sandbox
Tests: [test_codex_sandbox_advice.py](../tests/see_what_the_sandbox_stops/test_codex_sandbox_advice.py)

- `never` with a supported sandbox mode or none: an edit that keeps or tightens the sandbox, and that `on-request` can ask before running some commands Codex would block while ordinary commands can still run without asking. ([#318](https://github.com/chalkbadger/stay-safe/issues/318)) <!-- test_codex_sandbox_advice.py::test_commands_advice_never_loosens_the_configured_sandbox -->
- Prompts off, no sandbox mode: the missing sandbox advice lists `read-only` first. ([#318](https://github.com/chalkbadger/stay-safe/issues/318)) <!-- test_codex_sandbox_advice.py::test_missing_sandbox_gap_leads_with_read_only_when_prompts_are_off -->
- A permission profile selected in one file: the approval finding and sandbox gap advice can be followed without replacing it. ([#117](https://github.com/chalkbadger/stay-safe/issues/117)) <!-- test_codex_sandbox_advice.py::test_profile_in_either_file_preserves_approval_and_gap_advice -->
- `danger-full-access` with `on-request`: which sandbox setting restricts commands. ([#374](https://github.com/chalkbadger/stay-safe/issues/374)) <!-- test_codex_sandbox_advice.py::test_full_access_command_finding_with_on_request_recommends_a_sandbox -->
- The full-access tool warning: a copyable edit that lets Codex ask for approval. ([#374](https://github.com/chalkbadger/stay-safe/issues/374)) <!-- test_codex_sandbox_advice.py::test_full_access_tool_finding_offers_a_copyable_approval_edit_and_a_separate_sandbox_option -->
- Sandbox advice followed in a file with extra writable folders: both the advice and the new report tell me to review `writable_roots`. ([#141](https://github.com/chalkbadger/stay-safe/issues/141)) <!-- test_codex_sandbox_advice.py::test_following_the_sandbox_advice_with_writable_roots_leaves_them_to_review -->
- A `danger-full-access` file beside one that sets `read-only`: every finding on the first file suggests `read-only`; with `on-request`, it adds that ordinary commands can still run without asking. ([#165](https://github.com/chalkbadger/stay-safe/issues/165)) <!-- test_codex_sandbox_advice.py::test_full_access_advice_matches_the_read_only_edit_when_another_file_sets_read_only -->

### Codex `writable_roots` that list the project's `.codex` folder
Tests: [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py)

- The project's `.codex` listed twice: one finding, tied to `writable_roots`, with the other effects of extra folders still under Not checked. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_direct_grant_warns_once_and_keeps_the_unchecked_effects_visible -->
- Two selected files: a finding only on the file that both selects `workspace-write` and lists the folder. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_mode_and_roots_must_appear_in_the_same_selected_snapshot -->
- The `.codex` entry removed: the finding disappears, and the other listed folders still need review. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_removing_direct_grant_leaves_parent_sibling_lookalike_and_narrower_roots_without_a_warning -->
- Empty, inactive or invalid `writable_roots`, or a permission profile selected: no finding, and Not checked still names what wasn't checked. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_inactive_empty_invalid_and_profile_cases -->
- Extra writable folders: Not checked says they may reach outside the workspace, with their paths withheld. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_extra_folder_gap_explains_outside_access_and_withheld_paths -->
- Settings discovered without `--config`, with `--workspace`: the finding, without opening or listing anything in the project. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_workspace_compares_discovered_settings_without_opening_project_contents -->
- An entry spelled with `~` or `..`: a finding only when the path names the project's `.codex`. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_equivalent_home_and_parent_spellings_identify_only_direct_grants -->
- A `~/` entry when `HOME` isn't an absolute path: Not checked says the home-relative entry needs an absolute `HOME`, and an absolute entry for `.codex` still gives the finding. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_home_relative_root_with_unknown_home_keeps_independent_direct_grants -->

### Choosing the project for the Codex `.codex` check with `--workspace`
Tests: [test_unlisted_settings.py](../tests/see_what_the_sandbox_stops/test_unlisted_settings.py), [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py)

- Extra writable folders without `--workspace`: Not checked says the project's `.codex` folder wasn't checked, with the folder paths withheld. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_unlisted_settings.py::test_active_writable_roots_give_a_gap_and_no_entry_or_risk -->
- No `--workspace`: Not checked names `--workspace`. A symlink or relative path to `.codex` in `writable_roots`: no finding, and the same Not checked items as for an ordinary folder. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_missing_workspace_and_unresolved_aliases_name_the_boundary -->
- `--workspace` given twice: a usage error that withholds both paths. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_repeated_workspace_is_rejected_without_disclosing_either_directory -->
- `--workspace` is a symlink or a file while `writable_roots` lists folders: Not checked names the missing project `.codex` comparison. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_unusable_workspace_names_the_gap_even_with_a_differently_spelled_root -->
- The project's `.codex` listed through a symlinked folder: no write finding, and Not checked names the unresolved path. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_direct_grant_through_a_target_or_workspace_symlink_names_the_unresolved_path -->

### Codex settings folder (`CODEX_HOME`) in `writable_roots`
Tests: [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py)

- My Codex settings folder listed: which entry to remove if commands should leave my settings and saved approvals alone. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_settings_folder_message_names_the_list_entry_and_its_edit -->
- My Codex settings folder listed twice: both positions together in the suggested edit. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_repeated_settings_folder_lists_every_matching_position_together -->
- Only the Codex settings folder removed: Not checked still says why the remaining writable folder needs review. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_removing_only_the_settings_folder_leaves_the_other_folder_unchecked -->
- `--workspace` whose `.codex` is my Codex home: no project finding, and Not checked says why the project check doesn't apply. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_user_codex_home_is_outside_the_project_settings_check -->
- `CODEX_HOME` spelled differently from the project's `.codex`: the project finding only when it's a different folder. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_different_home_spellings_use_directory_identity -->
- The project's `.codex` doesn't exist yet: a finding only when stay-safe can tell it apart from my Codex home. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_missing_settings_directory_preserves_the_existing_parent_identity -->

### Legacy Codex `profile` selectors and the project `.codex` check
Tests: [test_workspace.py](../tests/see_what_the_sandbox_stops/test_workspace.py)

- The project's `config.toml` with legacy profile settings: the direct-grant finding, alongside the inspection gaps. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_project_profile_keys_preserve_the_direct_grant_finding -->
- The same file selected as user and project config, with the same legacy selector: the finding only on the selected project's settings file. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_only_the_selected_workspace_config_ignores_its_legacy_selector -->
- My user settings with a legacy selector: the same inspection gaps before and after an empty project `.codex` folder is removed. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_missing_project_settings_directory_preserves_the_user_selector_gaps -->
- A project config whose file identity can't be checked: Not checked says the direct grant couldn't be assessed, beside its legacy selector. ([#35](https://github.com/chalkbadger/stay-safe/issues/35)) <!-- test_workspace.py::test_unavailable_project_config_identity_names_the_unchecked_grant -->

### Codex read limits on the elevated Windows sandbox
Tests: [test_windows_read_limits.py](../tests/see_what_the_sandbox_stops/test_windows_read_limits.py)

- `[windows] sandbox = "elevated"`, or the older `elevated_windows_sandbox = true` under `[features]` with `[windows] sandbox` unset, and a profile with a `"deny"` (or `"none"`) filesystem entry: one Not checked item saying users report Codex can still read files outside the folders a profile allows, linking `openai/codex#61669` and our reply, marked reported, not verified, with a dummy-file check I can run. The JSON and SARIF reports carry the same links. ([#723](https://github.com/chalkbadger/stay-safe/issues/723)) <!-- test_windows_read_limits.py::test_the_forum_config_says_read_limits_are_reported_not_to_hold_on_the_elevated_windows_sandbox -->
- Neither elevated setting, `[windows] sandbox = "unelevated"` (even beside the older setting), or no `"deny"` or `"none"` filesystem entry in any profile: no such item. A `"deny"` outside `filesystem`, such as a network rule, doesn't count. ([#723](https://github.com/chalkbadger/stay-safe/issues/723)) <!-- test_windows_read_limits.py::test_the_item_needs_the_elevated_windows_sandbox_and_a_deny_entry -->
- When the item appears: the same findings and the same "your permission profiles" item as for that file without the `[windows]` setting. ([#723](https://github.com/chalkbadger/stay-safe/issues/723)) <!-- test_windows_read_limits.py::test_the_forum_config_keeps_its_findings_and_permission_profiles_item -->

## [see_what_my_hooks_can_do] I see what my hooks can do.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_what_my_hooks_can_do/](../tests/see_what_my_hooks_can_do/)

### How the report lists my Claude Code hooks
Tests: [test_claude_programs.py](../tests/see_what_my_hooks_can_do/test_claude_programs.py)

- A command hook on any event in the work loop: listed, with its command withheld. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_programs.py::test_a_command_hook_on_any_event_is_listed_with_its_command_withheld -->
- HTTP and MCP tool hooks: each kind in its own entry by event and position, the HTTP hook as network access with its address withheld, the MCP tool hook with its server and tool withheld. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_programs.py::test_http_and_mcp_hooks_are_labelled_by_kind_and_event -->
- Hooks in the project's Claude Code settings: marked as project settings, with no permission mode listed from that file. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_programs.py::test_project_settings_mark_hooks_and_take_the_mode_from_other_files -->
- `disableAllHooks` set in the same file: my hooks listed as turned off in that file. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_programs.py::test_disable_all_hooks_turns_off_hooks_in_the_same_file -->
- A tool-call `if` condition on a `SessionStart` or `Stop` hook: the hook can't run, because neither event has a tool call to match. ([#363](https://github.com/chalkbadger/stay-safe/issues/363)) <!-- test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps -->
- The same `if` condition on a `PreToolUse` hook: the hook runs only for a matching tool call. ([#363](https://github.com/chalkbadger/stay-safe/issues/363)) <!-- test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps -->
- Arguments in a command hook's `args`: it takes arguments, with their values withheld. ([#363](https://github.com/chalkbadger/stay-safe/issues/363)) <!-- test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps -->
- A misspelled hook event: its hooks skipped, with the misspelled name withheld. ([#363](https://github.com/chalkbadger/stay-safe/issues/363)) <!-- test_claude_programs.py::test_if_filters_and_exec_form_are_noted_and_unknown_events_are_gaps -->
- A malformed hook: named as a gap. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_programs.py::test_malformed_hooks_name_the_field -->

### Claude Code hook findings and how to remove a hook
Tests: [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py), [test_claude_advice.py](../tests/see_what_my_hooks_can_do/test_claude_advice.py), [test_plugin_advice.py](../tests/see_what_my_hooks_can_do/test_plugin_advice.py), [test_keep_or_change.py](../tests/see_what_my_hooks_can_do/test_keep_or_change.py), [test_claude_hosted.py](../tests/see_what_my_hooks_can_do/test_claude_hosted.py)

- A hook in a project's `.claude/settings.json`: a program finding tied to that file, with the command withheld. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_project_only_hook_is_reported_from_the_project_file_with_its_command_withheld -->
- The same hook in my user settings: the finding tied to my user file. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_the_same_hook_in_user_settings_is_tied_to_the_user_file -->
- An HTTP hook in a project: a network finding with advice, its address withheld. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_an_http_hook_is_a_network_finding_with_its_address_withheld -->
- An HTTP hook while `allowedHttpHookUrls` is set: the finding says so, and that its match wasn't checked. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_an_http_hook_names_the_allowlist_it_did_not_check -->
- Advice for a hook finding: the setting to remove and, for a project file, how to see who changed it. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_advice.py::test_program_settings_say_how_to_remove_them_and_where_to_look -->
- An exec-form hook: the Check tells me to look at its `args` as well as its `command`. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_an_exec_form_hook_points_to_its_args -->
- A plugin hook finding: advice on where to set that plugin's `enabledPlugins` entry to `false`. ([#646](https://github.com/chalkbadger/stay-safe/issues/646)) <!-- test_plugin_advice.py::test_plugin_hook_advice_names_the_file_the_edit_and_what_turning_the_plugin_off_costs -->
- A hook whose `type` is a list or an object: a named gap, and the valid hook beside it still reported. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_a_handler_with_a_list_or_object_type_is_a_gap_beside_the_valid_hook -->
- Two command hooks in one file, and I remove one as advised and rerun: the other is still reported, and the removed one is gone from the catalog and the finding. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_removing_one_of_two_command_hooks_keeps_the_other -->
- Two hooks that run the same program, and I remove one: the other is still reported, and the advice says other hooks can still run the same command. ([#10](https://github.com/chalkbadger/stay-safe/issues/10)) <!-- test_keep_or_change.py::test_removing_one_of_two_hooks_keeps_the_other_call_at_the_same_event -->
- The reported hook removed from my cloud checkout: its finding disappears and the finding from my other project settings remains. ([#300](https://github.com/chalkbadger/stay-safe/issues/300)) <!-- test_claude_hosted.py::test_cloud_discovery_identifies_the_project_hook_and_its_removal -->

### What a Claude Code pre-tool hook receives and can decide
Tests: [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py), [test_pretool_command_permission.py](../tests/see_what_my_hooks_can_do/test_pretool_command_permission.py)

- A command hook on `PreToolUse`: the finding says it can block or change a matching tool call, or approve it. ([#562](https://github.com/chalkbadger/stay-safe/issues/562)) <!-- test_claude_program_risks.py::test_a_hook_that_can_approve_tool_calls_says_so_in_the_finding -->
- A pre-tool command hook: what it receives and can do, before I decide whether to remove its entry. ([#586](https://github.com/chalkbadger/stay-safe/issues/586)) <!-- test_pretool_command_permission.py::test_one_reviewing_program_sees_arguments_and_can_stop_change_or_approve_the_call -->
- A lone pre-tool command, with or without launcher arguments: it receives the matching tool's arguments. ([#586](https://github.com/chalkbadger/stay-safe/issues/586)) <!-- test_pretool_command_permission.py::test_a_lone_pretool_command_receives_input_with_or_without_launcher_arguments -->
- Two pre-tool command hooks that can decide calls: which inputs each one receives. ([#586](https://github.com/chalkbadger/stay-safe/issues/586)) <!-- test_pretool_command_permission.py::test_two_eligible_pretool_commands_each_receive_the_inputs_for_their_matching_calls -->
- Pre-tool and permission-request hooks together: their shared permission once, and which hooks can also block the call. ([#586](https://github.com/chalkbadger/stay-safe/issues/586)) <!-- test_pretool_command_permission.py::test_mixed_hook_types_share_one_permission_explanation_and_identify_who_can_block -->
- Startup and pre-tool command hooks together: the permission explained in the finding matches the pre-tool entries by trigger and edit location. ([#586](https://github.com/chalkbadger/stay-safe/issues/586)) <!-- test_claude_program_risks.py::test_command_hooks_match_the_permission_explanation_to_triggers_and_edit_locations -->
- One or two pre-tool hooks in my project's settings: the finding says when Claude Code runs this hook or these hooks. ([#586](https://github.com/chalkbadger/stay-safe/issues/586)) <!-- test_pretool_command_permission.py::test_project_trust_names_the_hook_even_after_mentioning_its_program_and_rules -->
- My project file also has hooks for other events: Claude Code runs every hook in that file, and which hooks receive the tool inputs. ([#586](https://github.com/chalkbadger/stay-safe/issues/586)) <!-- test_pretool_command_permission.py::test_project_trust_covers_every_hook_when_the_file_also_has_hooks_for_other_events -->
- A pre-tool command hook that runs in the background, has an invalid `timeout` or is turned off, or a permission-request hook: no such explanation. ([#586](https://github.com/chalkbadger/stay-safe/issues/586)) <!-- test_pretool_command_permission.py::test_only_matching_foreground_pretool_commands_get_the_permission_explanation -->
- A prompt or agent hook on `PreToolUse` or `PermissionRequest`: one Claude Code report with no program or network finding, no gaps, exit 0, and a catalog entry naming its kind, event and effect. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_prompt_and_agent_hooks_on_decision_events_state_their_effect -->

### Keeping a Claude Code pre-tool hook I rely on
Tests: [test_keep_a_pretool_hook.py](../tests/see_what_my_hooks_can_do/test_keep_a_pretool_hook.py)

- One pre-tool hook in my project's settings: advice to move it where this repository can't change it, then how to remove it, and a note that others need their own copy. <!-- test_keep_a_pretool_hook.py::test_a_project_hook_can_be_kept_and_moved_out_of_the_project -->
- Several pre-tool hooks in my project's settings: one piece of advice to move them together. <!-- test_keep_a_pretool_hook.py::test_several_project_hooks_are_moved_together -->
- Pre-tool hooks beside a permission-request hook in my project: the move advice counts and names only the `PreToolUse` hooks. <!-- test_keep_a_pretool_hook.py::test_beside_a_permission_request_hook_the_advice_counts_and_names_only_pretool_hooks -->
- A permission-request hook alone, in my project or user settings: only the removal advice, with no advice to keep it. <!-- test_keep_a_pretool_hook.py::test_a_permission_request_hook_alone_gets_no_keep_advice -->
- Several pre-tool hooks in my user settings: advice to keep the ones I rely on, with no advice to move them. <!-- test_keep_a_pretool_hook.py::test_several_user_hooks_are_kept_where_they_are -->
- One pre-tool hook in my user settings: advice to keep it, with no advice to move it. <!-- test_keep_a_pretool_hook.py::test_a_user_hook_can_be_kept_without_being_moved -->
- Several pre-tool hooks in files selected with `--config`: shared advice to keep them in my user or managed settings, and the managed-settings limit once. ([#652](https://github.com/chalkbadger/stay-safe/issues/652)) <!-- test_keep_a_pretool_hook.py::test_several_hooks_in_selected_files_share_the_keep_advice_and_one_limit -->
- One pre-tool hook in a file selected with `--config`: advice to keep it in my user or managed settings, then how to remove it. ([#652](https://github.com/chalkbadger/stay-safe/issues/652)) <!-- test_keep_a_pretool_hook.py::test_a_selected_file_says_where_to_keep_the_hook_and_how_to_remove_it -->
- A file selected with `--config` in a hosted session: only how to remove the hook. ([#652](https://github.com/chalkbadger/stay-safe/issues/652)) <!-- test_keep_a_pretool_hook.py::test_a_selected_file_in_a_hosted_session_keeps_only_the_removal_sentence -->
- A project hook in a hosted session: only how to remove it. ([#652](https://github.com/chalkbadger/stay-safe/issues/652)) <!-- test_keep_a_pretool_hook.py::test_a_hosted_session_keeps_only_the_removal_sentence -->
- The hook in my project, my user settings, a selected file or a hosted session: the same finding count, exit status and withheld command in Markdown, JSON and SARIF. ([#652](https://github.com/chalkbadger/stay-safe/issues/652)) <!-- test_keep_a_pretool_hook.py::test_the_placement_changes_no_count_status_or_withheld_command_in_any_format -->
- The same pre-tool hook in my user and project settings: the managed-settings limit stated once in the report. ([#652](https://github.com/chalkbadger/stay-safe/issues/652)) <!-- test_keep_a_pretool_hook.py::test_the_managed_settings_limit_is_stated_once_per_report -->
- A plugin's pre-tool hook beside my own: the managed-settings limit stated once, with my own hook's keep advice. ([#652](https://github.com/chalkbadger/stay-safe/issues/652)) <!-- test_keep_a_pretool_hook.py::test_a_plugin_hook_leaves_the_limit_for_my_own_hook -->

### When a Claude Code pre-tool hook fails or times out
Tests: [test_command_hook_failure.py](../tests/see_what_my_hooks_can_do/test_command_hook_failure.py), [test_hook_exit_code_hidden.py](../tests/see_what_my_hooks_can_do/test_hook_exit_code_hidden.py), [test_claude_hook_timeout.py](../tests/see_what_my_hooks_can_do/test_claude_hook_timeout.py)

- A pre-tool command hook: under that hook, whether the call is blocked or goes ahead, and how to block it. <!-- test_command_hook_failure.py::test_each_command_hook_explains_its_own_failure_policy -->
- A command hook on `PostToolUse` or `PermissionRequest`, in the background, with an invalid `onFailure`, or turned off by `disableAllHooks`: still listed, with no sentence about failing or timing out. ([#587](https://github.com/chalkbadger/stay-safe/issues/587)) <!-- test_command_hook_failure.py::test_only_valid_foreground_pretooluse_hooks_get_failure_advice -->
- A background `PreToolUse` command hook beside a foreground one: both listed, with failure advice only under the foreground hook. ([#587](https://github.com/chalkbadger/stay-safe/issues/587)) <!-- test_command_hook_failure.py::test_a_background_hook_beside_a_foreground_hook_gets_no_failure_advice -->
- A `PreToolUse` command hook with `args` and no `onFailure`: a failure usually continues, without the Windows Git Bash exception. ([#587](https://github.com/chalkbadger/stay-safe/issues/587)) <!-- test_command_hook_failure.py::test_an_exec_form_hook_gets_no_windows_shell_exception -->
- My pre-tool hook command ends in `|| true`, `|| :` or `; exit 0`: under that hook, a crash or an exit meant to block lets the call through, and what to change. <!-- test_hook_exit_code_hidden.py::test_a_command_that_always_exits_zero_says_a_crash_lets_the_call_through_and_what_to_change -->
- A plugin's pre-tool hook command that always succeeds: under that hook, a crash or an exit meant to block lets the call through, and to ask the plugin's author for the change. <!-- test_hook_exit_code_hidden.py::test_a_plugin_hook_that_always_exits_zero_asks_its_author_for_the_change -->
- A hook whose exit status can still reach Claude Code: the usual failure advice. <!-- test_hook_exit_code_hidden.py::test_other_endings_and_shells_keep_the_failure_advice -->
- A command that always succeeds: only its ending shown, and the same overview, finding count and exit status. <!-- test_hook_exit_code_hidden.py::test_the_headline_counts_and_exit_status_stay_and_only_the_ending_of_the_command_is_shown -->
- A pre-tool HTTP hook whose service fails: whether the call is blocked or goes ahead, and, when it goes ahead, how to block it instead. <!-- test_claude_hook_timeout.py::test_a_pretooluse_http_hook_says_what_happens_when_it_fails -->
- Two pre-tool HTTP hooks, one with `"block"` and one with `"continue"`: each entry says what its own failure does. <!-- test_claude_hook_timeout.py::test_each_http_hook_says_what_its_own_failure_does -->
- An HTTP hook that is invalid, turned off, or on `PostToolUse` or `PermissionRequest`: no failure explanation. <!-- test_claude_hook_timeout.py::test_an_invalid_turned_off_or_other_event_http_hook_says_nothing_about_failure -->

### Codex hooks: what they start and what happens when they fail
Tests: [test_hooks.py](../tests/see_what_my_hooks_can_do/test_hooks.py), [test_codex_hook_failure.py](../tests/see_what_my_hooks_can_do/test_codex_hook_failure.py)

- A hook whose only command is its Windows command: it can start a program. ([#143](https://github.com/chalkbadger/stay-safe/issues/143)) <!-- test_hooks.py::test_windows_command_alone_reports_program -->
- A `PreToolUse` command hook with no `onFailure`, or with `"continue"`: the finding says that when the hook fails to start, errors, times out or answers in a form Codex doesn't accept, Codex runs the tool call anyway. ([#707](https://github.com/chalkbadger/stay-safe/issues/707)) <!-- test_codex_hook_failure.py::test_a_pretooluse_hook_without_onfailure_says_a_failed_check_lets_the_call_run -->
- The same finding: a suggestion to set `onFailure = "block"` for Codex 0.173.0 or later. ([#707](https://github.com/chalkbadger/stay-safe/issues/707)) <!-- test_codex_hook_failure.py::test_a_pretooluse_hook_without_onfailure_says_a_failed_check_lets_the_call_run -->
- The same finding: a hook Codex skips, such as an untrusted project hook, doesn't run at all. ([#707](https://github.com/chalkbadger/stay-safe/issues/707)) <!-- test_codex_hook_failure.py::test_a_pretooluse_hook_without_onfailure_says_a_failed_check_lets_the_call_run -->
- `onFailure = "block"` added to that hook: the next scan says a failed check stops the call, and the hook keeps its finding. ([#707](https://github.com/chalkbadger/stay-safe/issues/707)) <!-- test_codex_hook_failure.py::test_my_story_adding_onfailure_block_says_a_failed_check_stops_the_call -->
- Some `PreToolUse` hooks with `onFailure = "block"` and some without, in one group or in separate groups: the ones without let the call run. ([#707](https://github.com/chalkbadger/stay-safe/issues/707)) <!-- test_codex_hook_failure.py::test_hooks_with_and_without_block_say_which_ones_let_the_call_run -->
- A background (`async = true`) command hook beside hooks with `onFailure = "block"`: the background hook can't stop the call, and the report never says a failed check stops it. ([#707](https://github.com/chalkbadger/stay-safe/issues/707)) <!-- test_codex_hook_failure.py::test_a_background_hook_beside_blocking_hooks_never_says_a_failed_check_stops_the_call -->
- An MCP tool hook on `PreToolUse`: the same failure behavior in Your setup. ([#707](https://github.com/chalkbadger/stay-safe/issues/707)) <!-- test_codex_hook_failure.py::test_an_mcp_tool_hook_shows_its_failure_behavior_in_my_setup -->
- A `PreToolUse` hook's `onFailure` other than `"continue"` or `"block"`: listed under Not checked, with no failure text for my `PreToolUse` hooks. ([#707](https://github.com/chalkbadger/stay-safe/issues/707)) <!-- test_codex_hook_failure.py::test_an_unknown_onfailure_value_is_not_checked -->
- Background command hooks on their own, hooks on other events, prompt and agent handlers, empty commands, and MCP tool hooks with an empty `server` or `tool`: no failure text. ([#707](https://github.com/chalkbadger/stay-safe/issues/707)) <!-- test_codex_hook_failure.py::test_hooks_that_cannot_stop_a_call_get_no_failure_text -->

### Claude Code hooks whose output can tell Claude what to install or run
Tests: [test_hook_output.py](../tests/see_what_my_hooks_can_do/test_hook_output.py)

- A command hook on `UserPromptSubmit`, `UserPromptExpansion`, `SessionStart` or `PostModelSwitch`, in my settings or a plugin's cached hooks: the finding says that, on exit code 0, what it prints as plain text is added to Claude's context, so it can tell Claude to install or run something, which Claude may do without asking me, depending on my permission settings. ([#625](https://github.com/chalkbadger/stay-safe/issues/625)) <!-- test_hook_output.py::test_a_command_hook_whose_plain_output_claude_reads_gets_the_sentence_in_settings_and_plugins -->
- A `SessionStart`, a `UserPromptSubmit` and a `PreToolUse` hook in one file: that sentence twice, each naming its hook's event, matcher group and position. ([#625](https://github.com/chalkbadger/stay-safe/issues/625)) <!-- test_hook_output.py::test_each_of_several_such_hooks_is_named_in_its_sentence -->
- A command hook on `PreToolUse`, `PostToolUse`, `Stop`, `Notification` or `PreCompact`; a `SessionStart` hook that runs in the background, has an invalid `timeout` or has an `if` rule; or an HTTP hook on `UserPromptSubmit`: no hook finding has that sentence. ([#625](https://github.com/chalkbadger/stay-safe/issues/625)) <!-- test_hook_output.py::test_a_hook_whose_plain_output_claude_doesnt_add_gets_no_sentence -->
- My project's `SessionStart` hook is plain `true` or `pwd`: its finding leaves that sentence out. ([#625](https://github.com/chalkbadger/stay-safe/issues/625)) <!-- test_hook_output.py::test_a_project_startup_hook_that_stay_safe_reads_as_true_or_pwd_gets_no_sentence -->
- A `SessionStart` hook that would print an install command with a web address: the sentence in the terminal report, Markdown, JSON and SARIF, and none of them shows the command, the address or the program's name. ([#625](https://github.com/chalkbadger/stay-safe/issues/625)) <!-- test_hook_output.py::test_every_format_shows_the_sentence_and_withholds_the_command_and_address -->

### Claude Code hooks that keep Claude, a subagent or a teammate working
Tests: [test_claude_hook_effects.py](../tests/see_what_my_hooks_can_do/test_claude_hook_effects.py)

- A command or HTTP hook on `Stop`, `SubagentStop`, `TeammateIdle`, `TaskCompleted` or `TaskCreated`: the effect the pinned table gives that event. A hook on any other event gets none. ([#292](https://github.com/chalkbadger/stay-safe/issues/292)) <!-- test_claude_hook_effects.py::test_each_event_gets_the_effect_the_pinned_table_gives_it_and_no_other -->
- A `Stop` command hook: a sentence saying it can block stopping and keep Claude working. A `Notification` hook gets none. ([#292](https://github.com/chalkbadger/stay-safe/issues/292)) <!-- test_claude_hook_effects.py::test_a_stop_command_hook_says_it_can_block_stopping_and_a_notification_one_does_not -->
- A `Stop` command hook: an entry saying it can keep Claude working, and where to delete it. ([#292](https://github.com/chalkbadger/stay-safe/issues/292)) <!-- test_claude_hook_effects.py::test_a_stop_command_hook_gets_its_own_entry_with_the_edit -->
- Several command hooks in one `Stop` group: the sentence only on the hooks Claude Code waits for, not on `async` or `asyncRewake` hooks. ([#292](https://github.com/chalkbadger/stay-safe/issues/292)) <!-- test_claude_hook_effects.py::test_each_decision_belongs_to_its_own_stop_handler -->
- A prompt or agent hook: the sentence on `Stop` and `SubagentStop`, and on `TeammateIdle` for an agent hook or a prompt hook with `continueOnBlock` set to `true`. ([#292](https://github.com/chalkbadger/stay-safe/issues/292)) <!-- test_claude_hook_effects.py::test_prompt_and_agent_hooks_get_the_effect_the_docs_give_their_event -->
- Prompt or agent hooks that can keep a teammate working: an entry for each saying so, and where to delete it. ([#292](https://github.com/chalkbadger/stay-safe/issues/292)) <!-- test_claude_hook_effects.py::test_the_teammate_sample_shows_each_hook_that_keeps_the_teammate_working -->
- A `TeammateIdle` agent hook turned off with `disableAllHooks`: listed as turned off, with no entry saying it keeps the teammate working. ([#292](https://github.com/chalkbadger/stay-safe/issues/292)) <!-- test_claude_hook_effects.py::test_a_disabled_teammate_hook_gets_no_entry -->
- A `Stop` command hook with `disableAllHooks` set to `true`: no such sentence. Set to `false`: the sentence. ([#292](https://github.com/chalkbadger/stay-safe/issues/292)) <!-- test_claude_hook_effects.py::test_a_disabled_stop_hook_does_not_say_it_can_block_stopping -->
- A `Stop` prompt hook turned off with `disableAllHooks`: no such sentence. ([#292](https://github.com/chalkbadger/stay-safe/issues/292)) <!-- test_claude_hook_effects.py::test_a_disabled_prompt_hook_on_stop_does_not_say_it_can_block_stopping -->
- A prompt or agent hook on `Stop` with an invalid `timeout`: no such sentence, while a valid hook beside it keeps it. ([#292](https://github.com/chalkbadger/stay-safe/issues/292)) <!-- test_claude_hook_effects.py::test_an_invalid_prompt_or_agent_hook_makes_no_effect_claim -->
- A `Stop` command hook with an invalid `timeout`, `async`, `asyncRewake` or group `matcher`: no such sentence. ([#292](https://github.com/chalkbadger/stay-safe/issues/292)) <!-- test_claude_hook_effects.py::test_a_hook_with_an_invalid_field_makes_no_effect_claim -->
- `async` or `asyncRewake` set to text on one command hook in a group on any of the five events: the sentence only on the valid hook beside it. ([#292](https://github.com/chalkbadger/stay-safe/issues/292)) <!-- test_claude_hook_effects.py::test_a_wait_field_set_to_text_makes_no_effect_claim_on_any_of_the_five_events -->

### Advice for Claude Code startup hooks such as `true` and `pwd`
Tests: [test_startup_hook_choices.py](../tests/see_what_my_hooks_can_do/test_startup_hook_choices.py)

- A `true` and a `pwd` startup hook side by side: each purpose beside its own matcher group and hook number in the overview. ([#565](https://github.com/chalkbadger/stay-safe/issues/565)) <!-- test_startup_hook_choices.py::test_the_overview_pairs_each_startup_purpose_with_its_hook_number -->
- One of two standard startup commands removed: the other command and the WebFetch rule stay in the report. ([#304](https://github.com/chalkbadger/stay-safe/issues/304)) <!-- test_startup_hook_choices.py::test_removing_either_startup_hook_preserves_the_other_and_can_be_undone -->
- How to undo removing a startup hook: `To undo, restore that handler in its original position.` between the instruction to remove only that handler and the instruction to rerun stay-safe. ([#565](https://github.com/chalkbadger/stay-safe/issues/565)) <!-- test_startup_hook_choices.py::test_undo_restores_only_the_removed_handler -->
- One of two directory hooks removed: only that hook stops supplying the directory. ([#304](https://github.com/chalkbadger/stay-safe/issues/304)) <!-- test_startup_hook_choices.py::test_removing_one_of_two_directory_hooks_only_stops_that_hook_from_supplying_the_directory -->
- Only one recognized startup hook: advice for that hook alone. ([#304](https://github.com/chalkbadger/stay-safe/issues/304)) <!-- test_startup_hook_choices.py::test_a_single_startup_hook_is_not_offered_as_a_choice -->
- A standard startup command explained: when the shell on Windows can change its effect. ([#304](https://github.com/chalkbadger/stay-safe/issues/304)) <!-- test_startup_hook_choices.py::test_the_explanation_says_it_may_not_hold_in_powershell -->
- A matcher for a different session trigger: no claim that Claude receives the directory at fresh startup. ([#304](https://github.com/chalkbadger/stay-safe/issues/304)) <!-- test_startup_hook_choices.py::test_only_a_group_that_matches_startup_gets_the_session_start_explanation -->
- An unfamiliar startup command: how to stop that entry if I don't trust it. ([#304](https://github.com/chalkbadger/stay-safe/issues/304)) <!-- test_startup_hook_choices.py::test_an_unrecognized_startup_command_keeps_the_trust_advice_and_its_stricter_option -->
- A startup hook beside a hook that needs its own decision or repair: what removing the startup command would change, still shown. ([#304](https://github.com/chalkbadger/stay-safe/issues/304)) <!-- test_startup_hook_choices.py::test_a_neighbor_requiring_its_own_advice_preserves_the_startup_decision -->
- A project startup hook turned off: no recommendation to remove it. ([#304](https://github.com/chalkbadger/stay-safe/issues/304)) <!-- test_startup_hook_choices.py::test_other_commands_and_disabled_hooks_do_not_get_a_placeholder_or_directory_recommendation -->

### Project startup hooks planted by a known worm
Tests: [test_worm_hooks.py](../tests/see_what_my_hooks_can_do/test_worm_hooks.py)

- My project's `SessionStart` hook runs `node .claude/setup.mjs` and the file matches the known loader: the Markdown and JSON reports name Mini Shai-Hulud (I19), say how to keep project hooks off and list `.claude/setup.mjs` in the scope, without the file's contents. ([#497](https://github.com/chalkbadger/stay-safe/issues/497)) <!-- test_worm_hooks.py::test_a_matching_loader_names_mini_shai_hulud_in_markdown_and_json -->
- `.claude/setup.mjs` with SHA-256 `2be36c46d3f421bbd89bcb94997afb85020a672d82b64114637741411d7fc919`: the report names Mini Shai-Hulud (I19). A file with any other hash gets "didn't recognize". ([#497](https://github.com/chalkbadger/stay-safe/issues/497)) <!-- test_worm_hooks.py::test_a_loader_with_the_published_sha256_is_named_and_another_is_not -->
- My project's `.claude` folder is a symbolic link: "didn't recognize", with the reason that the file is reached through a symbolic link. ([#497](https://github.com/chalkbadger/stay-safe/issues/497)) <!-- test_worm_hooks.py::test_a_linked_claude_folder_is_not_followed_to_the_loader -->
- `.claude/setup.mjs` differs, is missing, can't be read, isn't a regular file, is reached through a symbolic link or is over 1 MiB: "didn't recognize" with the reason, and never a match. ([#497](https://github.com/chalkbadger/stay-safe/issues/497)) <!-- test_worm_hooks.py::test_an_unrecognized_loader_gives_its_reason_and_no_match -->
- The hook runs `node .github/setup.js`: under Known worm commands, a match with the command the AI Hulud worm planted (I69) and a note that stay-safe can't confirm the file. stay-safe doesn't open `.github/setup.js`. ([#497](https://github.com/chalkbadger/stay-safe/issues/497)) <!-- test_worm_hooks.py::test_the_ai_hulud_command_matches_without_opening_its_file -->
- Any matcher, including `*`, `resume` and `startup`: the worm command still counts. ([#497](https://github.com/chalkbadger/stay-safe/issues/497)) <!-- test_worm_hooks.py::test_any_matcher_counts_including_the_published_star -->
- A `setup.mjs` no hook names, a different command or event, a hook with `args`, or the same command in my user settings or in a plugin's hooks: no worm warning or Not checked item. ([#497](https://github.com/chalkbadger/stay-safe/issues/497)) <!-- test_worm_hooks.py::test_no_worm_warning_without_the_exact_project_startup_command -->
- In a hosted session: the warning says the file runs in the cloud workspace and tells me to remove the hook, with no local-machine advice. ([#497](https://github.com/chalkbadger/stay-safe/issues/497)) <!-- test_worm_hooks.py::test_a_hosted_scan_says_the_cloud_workspace_and_gives_removal_advice -->
- The hook turned off by `disableAllHooks`: the warning says so and doesn't say Claude Code runs it. ([#497](https://github.com/chalkbadger/stay-safe/issues/497)) <!-- test_worm_hooks.py::test_a_hook_turned_off_by_disable_all_hooks_is_not_described_as_running -->
- The settings file selected with `--config`: the program finding stays, Not checked says stay-safe couldn't check `.claude/setup.mjs`, and the scan exits with status 2. ([#497](https://github.com/chalkbadger/stay-safe/issues/497)) <!-- test_worm_hooks.py::test_a_selected_file_keeps_the_program_finding_and_says_the_file_was_not_checked -->
- The check starts no process and opens no network connection. ([#497](https://github.com/chalkbadger/stay-safe/issues/497)) <!-- test_worm_hooks.py::test_the_check_starts_nothing_and_opens_no_connection -->

### Claude Code hooks that run in the background or never run
Tests: [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py)

- A `PreToolUse` command hook with `async` or `asyncRewake` set to `true`: one program finding saying it runs in the background and can't block, approve or rewrite the call, with no gaps and exit 0. A synchronous one can block, change or approve a matching tool call. ([#562](https://github.com/chalkbadger/stay-safe/issues/562)) <!-- test_claude_program_risks.py::test_a_background_pre_tool_use_command_cannot_decide -->
- Hook 1 in two groups, and only the second can decide the call: the removal instruction names the second group. ([#352](https://github.com/chalkbadger/stay-safe/issues/352)) <!-- test_claude_program_risks.py::test_repeated_hook_numbers_name_the_group_that_can_decide -->
- `async` on a hook that can run, including one whose `if` rule filters tool calls: it runs in the background. ([#561](https://github.com/chalkbadger/stay-safe/issues/561)) <!-- test_claude_program_risks.py::test_an_eligible_async_hook_is_still_described_as_running_in_the_background -->
- An `if` rule that means the hook never runs: no finding or gap, even when my user settings set `disableAllHooks` to `false`. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_hooks_that_never_run_give_no_finding_or_gap -->
- `async` or `asyncRewake` on a hook that never runs: only the reason it's skipped, with no mention of either field and no claim that it runs in the background. ([#561](https://github.com/chalkbadger/stay-safe/issues/561)) <!-- test_claude_program_risks.py::test_a_skipped_async_hook_is_never_described_as_running_in_the_background -->

### Turning Claude Code hooks off and on with `disableAllHooks`
Tests: [test_claude_program_risks.py](../tests/see_what_my_hooks_can_do/test_claude_program_risks.py)

- Hooks turned off, in the hook's own file or by the project file over my user hook: each hook still listed, the capabilities shown for it introduced once by "if enabled:", and no hook finding. ([#562](https://github.com/chalkbadger/stay-safe/issues/562)) <!-- test_claude_program_risks.py::test_a_disabled_hook_states_its_effects_only_as_what_it_would_do_if_enabled -->
- Hooks on: a synchronous `PreToolUse` command or HTTP hook listed as able to block, change or approve tool calls, matching its finding. ([#562](https://github.com/chalkbadger/stay-safe/issues/562)) <!-- test_claude_program_risks.py::test_a_disabled_hook_states_its_effects_only_as_what_it_would_do_if_enabled -->
- A command hook and `true` in my user settings, `false` in the project: one Claude Code report with one program finding from my user file, no gaps, exit 0 and empty stderr, and my user file's value listed as overridden by the project file. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_a_project_false_reenables_a_user_hook -->
- A command hook in my user settings, `true` in the project: the hook still listed from my user file, marked as turned off by the project file, with no active finding. One gap says `.claude/settings.local.json`, managed settings and `--settings` weren't read and could turn it back on. Exit 2, and stderr has only the closing line `1 thing not checked. See inspection_gaps in the report.` ([#350](https://github.com/chalkbadger/stay-safe/issues/350)) <!-- test_claude_program_risks.py::test_a_project_true_disables_a_user_hook_and_names_unread_overrides -->
- Hooks off in my user settings and back on in the project: setting `true` again in my user file leaves the finding in place, because the project file still wins. Changing the project file removes it. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_turning_hooks_off_in_user_settings_does_not_override_the_project -->
- `"yes"` in the project, `true` and a command hook in my user file: one Claude Code report with the user hook as an active finding from my user file. The only gap is the invalid project value, exit 2. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_an_invalid_project_flag_is_a_gap_and_the_hooks_still_count -->
- `"yes"` in one of my two settings files, a command hook in my user file: that file's invalid-value gap says my hooks are off, naming the project file, only when the project's `true` turned the hook off. ([#226](https://github.com/chalkbadger/stay-safe/issues/226)) <!-- test_claude_program_risks.py::test_an_invalid_user_flag_under_a_project_true_says_the_hooks_are_off -->
- `true` in one file passed with `--config`, a command hook in another: the hook still gives a finding. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_explicit_files_keep_their_own_disable_flag -->
- An MCP tool hook: a gap only while it can run. One that `disableAllHooks` turns off is listed as off. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_program_risks.py::test_an_mcp_tool_hook_is_a_gap_only_while_it_can_run -->

### Hook types each Claude Code event supports
Tests: [test_claude_hook_pairs.py](../tests/see_what_my_hooks_can_do/test_claude_hook_pairs.py)

- Each of the 34 events with each of the five hook types: a skip note, and no finding, gap or file-reading claim, for exactly the pairs the pinned table doesn't support, and the program finding, network finding or MCP gap that applies for each supported pair. <!-- test_claude_hook_pairs.py::test_each_event_and_type_pair_is_checked_against_the_pinned_table -->
- An HTTP hook on `SessionStart`: listed with a note that Claude Code skips it on that event, with no network finding and no gap. ([#262](https://github.com/chalkbadger/stay-safe/issues/262)) <!-- test_claude_hook_pairs.py::test_an_http_hook_on_session_start_keeps_its_place_without_a_network_finding -->
- A supported HTTP hook beside an unsupported one: a network finding for the supported hook only. ([#262](https://github.com/chalkbadger/stay-safe/issues/262)) <!-- test_claude_hook_pairs.py::test_a_supported_http_hook_keeps_its_finding_beside_an_unsupported_one -->
- A command hook on `PreSkillShellCommand`, with or without an `if` filter: listed with its command withheld, a note that the event needs Claude Code v2.1.332 or later, and no undocumented-event gap. ([#262](https://github.com/chalkbadger/stay-safe/issues/262)) <!-- test_claude_hook_pairs.py::test_a_command_hook_on_pre_skill_shell_command_is_recognized_with_its_version_and_filter -->
- A prompt or agent hook on `PreSkillShellCommand` with hooks on: Claude Code can't run it and blocks each injected shell command it matches. <!-- test_claude_hook_pairs.py::test_prompt_and_agent_hooks_on_pre_skill_shell_command_say_they_block_matching_commands -->
- A prompt hook on `PreSkillShellCommand` in my user settings, with `disableAllHooks` set to `true` in the project: the hook listed, without the claim that it blocks commands. <!-- test_claude_hook_pairs.py::test_a_project_setting_that_disables_a_user_skill_hook_drops_the_blocking_effect -->
- A prompt or agent hook on `PreSkillShellCommand` with `disableAllHooks` set to `true` in the same file: the hook keeps its version note, without the claim that it blocks commands. <!-- test_claude_hook_pairs.py::test_a_disabled_prompt_or_agent_skill_hook_keeps_its_version_note_and_drops_the_blocking_effect -->

### Claude Code pre-tool hooks whose `Edit` rule may miss `Write`
Tests: [test_edit_if_rule_may_skip_write.py](../tests/see_what_my_hooks_can_do/test_edit_if_rule_may_skip_write.py)

- A pre-tool command hook in a settings file I select, whose matcher can match `Write` or `NotebookEdit` (missing, empty, `*`, or a `|` list of tool names) and whose `if` rule is for `Edit`: the Markdown, JSON and SARIF reports say Claude Code 2.1.346 was reported to skip such a hook for `Write`, and to check the path in its program. The `if` rule's path stays withheld. ([#667](https://github.com/chalkbadger/stay-safe/issues/667)) <!-- test_edit_if_rule_may_skip_write.py::test_a_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report -->
- A matcher of `Edit` alone or a regular expression, no `if` rule, an `if` rule for another tool, or an event other than `PreToolUse`: no such note. ([#667](https://github.com/chalkbadger/stay-safe/issues/667)) <!-- test_edit_if_rule_may_skip_write.py::test_a_hook_that_cannot_see_write_or_has_no_edit_if_rule_gets_no_write_note -->
- A pre-tool HTTP hook under the same conditions: the same note once in the Markdown, JSON and SARIF reports, telling me to check the path in the service it calls. The `if` rule's path stays withheld. ([#705](https://github.com/chalkbadger/stay-safe/issues/705)) <!-- test_edit_if_rule_may_skip_write.py::test_an_http_guard_hook_whose_edit_if_rule_may_skip_write_says_so_in_every_report -->
- A pre-tool HTTP hook outside those conditions: no such note. ([#705](https://github.com/chalkbadger/stay-safe/issues/705)) <!-- test_edit_if_rule_may_skip_write.py::test_an_http_hook_that_cannot_see_write_or_has_no_edit_if_rule_gets_no_write_note -->
- A pre-tool HTTP hook with an `if` rule: its entry says it runs only for tool calls that match that rule. ([#705](https://github.com/chalkbadger/stay-safe/issues/705)) <!-- test_edit_if_rule_may_skip_write.py::test_an_http_pre_tool_hook_with_an_if_rule_says_in_its_entry_that_it_runs_only_for_matching_calls -->

### Invalid `timeout`, `async`, `asyncRewake` or `onFailure` on a Claude Code hook
Tests: [test_claude_hook_fields.py](../tests/see_what_my_hooks_can_do/test_claude_hook_fields.py)

- An invalid `timeout`, `async`, `asyncRewake` or `onFailure` on a `PreToolUse` command hook: one gap naming the field, the event, the group and the hook position, and the program finding stays. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_each_malformed_field_gives_one_gap_naming_the_field_event_group_and_hook -->
- An invalid `onFailure` on a command, HTTP or MCP tool hook: one gap, and the program or network finding stays. `"block"` gives no gap. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_each_documented_hook_type_gives_a_gap_for_a_malformed_failure_setting -->
- An invalid `onFailure` on a `PostToolUse` MCP tool hook: a gap naming that hook. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_a_malformed_failure_setting_on_an_mcp_tool_hook_is_named -->
- Two hooks with an invalid `async`: the Markdown report names hooks 1 and 2 under Not checked and says how to repair the field. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_markdown_tells_the_reader_which_hooks_to_repair -->
- A `timeout` of 0 or less: the advice to set it to a number of seconds above 0, or remove it. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_a_timeout_of_zero_or_less_says_to_set_a_number_above_zero -->
- `onFailure` set to `null`, `"Block"` or `"CONTINUE"`: one gap saying it isn't `"continue"` or `"block"`. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_a_failure_setting_of_null_or_in_another_case_is_invalid -->
- An invalid value: how to repair that field, in its gap and in the hook's entry. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_each_field_gap_and_hook_entry_give_the_repair_for_that_field -->
- Two invalid fields on one hook: a gap for each. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_one_hook_with_two_invalid_fields_gets_a_gap_for_each -->
- Two hooks, one with an invalid field: one entry per hook, with its edit and where to make it. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_the_two_hook_sample_gives_each_hook_its_own_entry -->
- Two hooks with an invalid `async` beside a valid one: one gap for both, no approval claim on them, and the valid hook keeps its claim. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_two_malformed_hooks_share_one_gap_and_the_valid_sibling_keeps_its_claim -->
- Any invalid field on a `PreToolUse` command or HTTP hook: no claim that it can approve tool calls. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_every_malformed_field_drops_the_approval_claim_on_command_and_http_hooks -->
- An invalid `async` on a `PreToolUse` command hook: the program finding stays and says Claude Code skipped such a hook in our test, without the approval claim. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_a_malformed_async_hook_keeps_its_finding_and_drops_the_decision_claim -->
- `async` or `asyncRewake` on an HTTP hook, or `onFailure` on a prompt hook: no gap, because those hook types don't use the field. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_fields_a_hook_type_does_not_document_are_not_checked_on_it -->
- Valid values for these fields on command, HTTP and MCP tool hooks: no gap. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_valid_field_values_give_no_gap -->
- An invalid `timeout` on an MCP tool or prompt hook: stay-safe can't tell whether Claude Code runs it. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_an_untested_hook_type_gets_no_claim_about_the_live_run -->
- A hook with an invalid `async` turned off with `disableAllHooks`: the gap stays, with no note about running. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_a_disabled_hook_with_a_malformed_async_keeps_its_gap_and_drops_the_skip_note -->

### A Claude Code hook group's `matcher` that isn't text
Tests: [test_claude_hook_fields.py](../tests/see_what_my_hooks_can_do/test_claude_hook_fields.py)

- A group's `matcher` that isn't text: one gap naming the group, each of its hooks marked invalid without the approval claim, and a valid group beside it keeps its claim. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_a_malformed_matcher_marks_each_child_invalid_and_drops_its_approval_claim -->
- A `matcher` that isn't text on `PreToolUse`, `Notification`, `SessionStart` or `Elicitation`: a repair naming what that event matches, such as `"Bash"` for tool calls. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_a_malformed_matcher_repair_fits_the_event -->
- A `matcher` that isn't text on each of the 34 events: the repair the pinned table gives that event, with one example value or the advice to remove `matcher`. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_every_event_gets_the_matcher_advice_the_pinned_table_gives_it -->
- A `matcher` that isn't text on `Stop`, `UserPromptSubmit` or `CwdChanged`: one gap, and the advice to remove `matcher` because Claude Code documents none for that event. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_an_event_without_matcher_support_says_claude_code_documents_none -->

### Invalid optional fields on a Claude Code hook
Tests: [test_claude_hook_fields.py](../tests/see_what_my_hooks_can_do/test_claude_hook_fields.py), [test_skipped_hook_fields.py](../tests/see_what_my_hooks_can_do/test_skipped_hook_fields.py)

- An invalid `once`, `statusMessage`, `shell`, `headers`, `allowedEnvVars`, `input` or `model`: a Not checked item naming the hook, the value to use, and that Claude Code skipped such a hook in our test. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_claude_hook_fields.py::test_each_optional_field_gap_says_what_to_use_and_that_our_run_skipped_such_a_hook -->
- An invalid optional field on each hook type that uses it: one gap naming the hook and the repair. The note says Claude Code skipped such a hook only for field and type pairs our test covered, and otherwise that stay-safe can't tell whether it runs. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_skipped_hook_fields.py::test_each_invalid_field_names_its_hook_and_limits_skip_evidence_to_observed_types -->
- Two invalid fields on one hook: which one has a recorded skip and which has an unknown outcome. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_skipped_hook_fields.py::test_one_hook_keeps_observed_and_unobserved_field_outcomes_separate -->
- The field repaired: the same findings and gaps as when I leave it out. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_skipped_hook_fields.py::test_repair_clears_only_the_field_gap_and_other_hook_types_ignore_the_field -->
- An HTTP hook's header value or variable name of the wrong type: which field to repair. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_skipped_hook_fields.py::test_container_fields_check_members_and_allow_empty_containers -->
- An invalid hook beside a valid one: which hook to repair, and what the valid hook can do. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_skipped_hook_fields.py::test_invalid_hook_is_configured_only_and_valid_sibling_keeps_its_effect_and_edit -->
- I remove the hook named in the decision warning: only the invalid hook beside it is left to repair in that finding. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_skipped_hook_fields.py::test_removing_only_the_decision_hook_leaves_the_invalid_shell_to_fix -->
- An HTTP hook with invalid `headers` or an MCP tool hook with invalid `input`: its address or server described as configured, with no claim that the hook sends or calls anything. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_skipped_hook_fields.py::test_http_finding_and_mcp_gap_do_not_say_the_invalid_hook_sends_or_calls -->
- A hook with an invalid field turned off by `disableAllHooks`: its repair, with no claim about running it. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_skipped_hook_fields.py::test_disabled_hook_keeps_its_repair_without_a_runtime_note -->
- A field warning exported to SARIF: whether the affected hook was skipped in our test. ([#263](https://github.com/chalkbadger/stay-safe/issues/263)) <!-- test_skipped_hook_fields.py::test_sarif_gap_distinguishes_a_recorded_prompt_skip_from_an_unverified_agent -->

### Claude Code hook fields stay-safe ignores
Tests: [test_claude_hook_field_table.py](../tests/see_what_my_hooks_can_do/test_claude_hook_field_table.py)

- The fields stay-safe knows for each hook type: the same as the pinned reference tables, including `continueOnBlock` for prompt hooks only. ([#297](https://github.com/chalkbadger/stay-safe/issues/297)) <!-- test_claude_hook_field_table.py::test_each_hook_type_has_the_fields_the_pinned_tables_document_and_no_others -->
- A field the reference documents only for other hook types, other than `args`: the same hook findings and inspection gaps as without it. ([#297](https://github.com/chalkbadger/stay-safe/issues/297)) <!-- test_claude_hook_field_table.py::test_a_field_documented_only_for_other_hook_types_leaves_the_report_unchanged -->
- A field name the reference doesn't list: the same hook findings and inspection gaps as without it. ([#297](https://github.com/chalkbadger/stay-safe/issues/297)) <!-- test_claude_hook_field_table.py::test_a_field_name_the_reference_does_not_list_leaves_the_report_unchanged -->

## [see_what_plugins_and_mcp_servers_add] I see what my plugins and MCP servers add.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_what_plugins_and_mcp_servers_add/](../tests/see_what_plugins_and_mcp_servers_add/)

### Claude Code plugins my settings turn on
Tests: [test_enabled_plugins.py](../tests/see_what_plugins_and_mcp_servers_add/test_enabled_plugins.py), [test_plugin_text.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_text.py)

- Plugin on in my user settings: one catalog entry marked `on`. ([#541](https://github.com/chalkbadger/stay-safe/issues/541)) <!-- test_enabled_plugins.py::test_a_turned_on_plugin_is_an_entry_with_one_gap_and_its_id_stays_out_of_every_format -->
- Plugin turned off: one entry, no gap. ([#541](https://github.com/chalkbadger/stay-safe/issues/541)) <!-- test_enabled_plugins.py::test_a_turned_off_plugin_is_an_entry_with_no_gap -->
- Same plugin in my project and user settings: the project value decides either way, and the user entry is marked overridden. ([#541](https://github.com/chalkbadger/stay-safe/issues/541)) <!-- test_enabled_plugins.py::test_the_project_file_decides_whichever_way_it_points -->
- A plugin set in only one of the two files: each file's own value. ([#541](https://github.com/chalkbadger/stay-safe/issues/541)) <!-- test_enabled_plugins.py::test_a_file_that_does_not_mention_a_plugin_leaves_the_other_files_value -->
- Two files chosen with `--config`: each file's plugin value on its own, no override. ([#541](https://github.com/chalkbadger/stay-safe/issues/541)) <!-- test_enabled_plugins.py::test_explicit_files_are_independent_snapshots -->
- No `enabledPlugins`: no plugin entry and no plugin gap. ([#541](https://github.com/chalkbadger/stay-safe/issues/541)) <!-- test_enabled_plugins.py::test_no_enabled_plugins_setting_adds_no_entry_and_no_gap -->
- Several plugins on in one settings file: one gap telling me where to check for overrides. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_text.py::test_enabled_plugins_share_one_scope_gap_for_the_settings_file -->
- Plugin value other than `true` or `false`: a gap naming its position and how to fix it, and the value isn't treated as the default. ([#541](https://github.com/chalkbadger/stay-safe/issues/541)) <!-- test_enabled_plugins.py::test_a_value_that_is_not_true_or_false_names_the_entry_and_is_never_the_default -->
- `enabledPlugins` that isn't an object: one gap naming the field. ([#541](https://github.com/chalkbadger/stay-safe/issues/541)) <!-- test_enabled_plugins.py::test_enabled_plugins_that_is_not_an_object_is_one_gap -->
- `enabledPlugins` set: it isn't listed among the settings stay-safe didn't evaluate. ([#541](https://github.com/chalkbadger/stay-safe/issues/541)) <!-- test_enabled_plugins.py::test_enabled_plugins_is_no_longer_listed_as_outside_reader_coverage -->

### Which Claude Code plugin names the report shows
Tests: [test_plugin_names.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_names.py)

- ID with one `@` and only letters, digits, `.`, `_` and `-`, up to 100 characters: the ID in the terminal report and the JSON catalog. ([#546](https://github.com/chalkbadger/stay-safe/issues/546)) <!-- test_plugin_names.py::test_a_safe_plugin_id_is_shown_in_the_terminal_and_json -->
- Any other ID: "a plugin whose name stay-safe withholds" and none of the ID in the terminal report, JSON or SARIF. ([#546](https://github.com/chalkbadger/stay-safe/issues/546)) <!-- test_plugin_names.py::test_each_unsafe_plugin_id_is_withheld_in_every_format -->
- A safe ID beside an unsafe one: only the safe ID, in every format. ([#546](https://github.com/chalkbadger/stay-safe/issues/546)) <!-- test_plugin_names.py::test_the_marker_in_a_plugin_id_stays_out_even_beside_a_valid_one -->
- Saved page: a safe ID shown, no part of an unsafe one. ([#546](https://github.com/chalkbadger/stay-safe/issues/546)) <!-- test_plugin_names.py::test_the_saved_page_shows_a_safe_id_and_withholds_an_unsafe_one -->
- Plugin value other than `true` or `false`: its position and no part of its ID. ([#546](https://github.com/chalkbadger/stay-safe/issues/546)) <!-- test_plugin_names.py::test_an_invalid_value_still_names_only_the_position -->
- Claude Code report: a reminder to review plugin and marketplace names before I share it. ([#546](https://github.com/chalkbadger/stay-safe/issues/546)) <!-- test_plugin_names.py::test_the_sharing_reminder_covers_plugin_and_marketplace_names_in_markdown_and_json -->

### Hooks in a Claude Code plugin
Tests: [test_plugin_hooks.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_hooks.py), [test_plugin_folders.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_folders.py)

- Same hooks in a plugin as in my user settings: the same entries, and findings with the same rule, setting and evidence. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_hooks.py::test_each_hook_kind_gives_the_same_entries_and_findings_as_in_user_settings -->
- Command hook: a finding naming the cached hooks file, with the command withheld. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_hooks.py::test_a_plugin_command_hook_is_a_finding_that_names_the_cached_file_and_withholds_the_command -->
- Hooks file with a command, a matcher, a web address and prompts: the cached hooks file named in the terminal report, Markdown, JSON, SARIF and the saved page, with none of those values, the install folder or my home folder (which holds my user name). ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_hooks.py::test_no_hook_value_install_folder_or_home_folder_reaches_any_format_or_the_saved_page -->
- No hooks file: no finding and no gap. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_hooks.py::test_a_missing_hooks_file_gives_no_finding_and_no_gap -->
- Hooks file invalid, too large or without a `hooks` key: one gap saying so. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_hooks.py::test_each_unusable_hooks_file_gives_one_gap -->
- Invalid hook event: the same gap as for that event in my settings. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_hooks.py::test_an_invalid_event_gives_the_same_gap_as_in_settings -->
- Invalid hook event: the Markdown gap names the plugin's hooks file. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_hooks.py::test_a_plugin_hooks_gap_names_the_plugin_in_markdown -->
- My settings limit HTTP hook addresses: the plugin's HTTP hook finding says the address match wasn't checked, as for a settings hook. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_hooks.py::test_the_http_address_limit_applies_to_plugin_hooks -->
- Manifest declares hooks, or the hooks file has `modules`: a gap for what stay-safe didn't read. A manifest `hooks` value of exactly `./hooks/hooks.json` names the file already read and gives no gap. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_hooks.py::test_manifest_hooks_and_modules_each_give_one_gap -->
- Hooks file or folder is a symbolic link: one gap, nothing read through the link. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_hooks.py::test_a_symlinked_hooks_file_or_folder_is_not_read -->
- Manifest file or folder is a symbolic link: one gap, nothing read through the link. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_hooks.py::test_a_symlinked_manifest_file_or_folder_is_not_read -->
- `hooks` or `.claude-plugin` is a regular file or a named pipe: one gap, nothing read from it, and the scan finishes. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_folders.py::test_a_regular_file_or_named_pipe_in_place_of_the_hooks_or_manifest_folder_gives_one_gap -->
- Withheld plugin ID: the hook finding, gaps and setup label say "a plugin whose name stay-safe withholds" and never show the ID. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_hooks.py::test_a_withheld_plugin_id_stays_out_of_hook_text -->

### Turning Claude Code plugin hooks on and off
Tests: [test_plugin_switch.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_switch.py), [test_plugin_trust.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_trust.py)

- `disableAllHooks` `true` in my user file, `false` in my project file: the plugin hook's finding returns. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_switch.py::test_disable_all_hooks_decides_whether_plugin_hooks_are_active -->
- Plugin on in my user file, `false` in my project file: none of its hooks. `false` in my user file, `true` in my project file: its hook finding, in JSON and Markdown. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_switch.py::test_the_plugin_switch_in_the_project_file_decides_whether_hooks_are_read -->
- `disableAllHooks` set to something other than `true` or `false`: a gap naming `disableAllHooks` in that file, and the plugin's hook finding still shown. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_switch.py::test_an_invalid_disable_all_hooks_is_named_and_leaves_plugin_hooks_active -->
- `disableAllHooks` turns off a plugin's JavaScript modules: where to check for overrides. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_switch.py::test_disable_all_hooks_turns_off_a_hooks_module -->
- Plugin on in my project's `.claude/settings.json`: Claude Code can run its hooks in a `claude -p` run without asking me to trust the folder. On only in my user file: no such sentence, even when my project file exists. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_trust.py::test_only_a_plugin_the_project_file_turns_on_gets_the_trust_sentence -->

### MCP servers in a Claude Code plugin
Tests: [test_plugin_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_mcp_servers.py)

- Server in the plugin's cached `.mcp.json` that starts a program: a finding naming the plugin and the server, with the command withheld, and advice to turn the plugin off in the file that turns it on. ([#468](https://github.com/chalkbadger/stay-safe/issues/468)) <!-- test_plugin_mcp_servers.py::test_a_server_that_starts_a_program_is_a_finding_that_names_the_plugin_and_withholds_the_command -->
- Server whose command is a program-list word such as `node`: the finding names that program. ([#468](https://github.com/chalkbadger/stay-safe/issues/468)) <!-- test_plugin_mcp_servers.py::test_a_program_list_word_is_named -->
- Server that connects to an address: listed with the address withheld, no finding. ([#468](https://github.com/chalkbadger/stay-safe/issues/468)) <!-- test_plugin_mcp_servers.py::test_a_server_that_connects_to_an_address_is_listed_with_no_finding -->
- `.mcp.json` without the `mcpServers` wrapper: the same result. ([#468](https://github.com/chalkbadger/stay-safe/issues/468)) <!-- test_plugin_mcp_servers.py::test_a_file_without_the_mcp_servers_wrapper_gives_the_same_result -->
- `disableAllHooks` `true`: the server's finding still shown. ([#468](https://github.com/chalkbadger/stay-safe/issues/468)) <!-- test_plugin_mcp_servers.py::test_disable_all_hooks_leaves_the_finding -->
- Plugin installed but turned off: none of its servers. ([#468](https://github.com/chalkbadger/stay-safe/issues/468)) <!-- test_plugin_mcp_servers.py::test_a_plugin_that_is_installed_but_turned_off_shows_no_servers -->
- Manifest with an `mcpServers` or `channels` key: one gap for that plugin. ([#468](https://github.com/chalkbadger/stay-safe/issues/468)) <!-- test_plugin_mcp_servers.py::test_a_manifest_mcp_servers_or_channels_key_gives_one_gap -->
- `.mcp.json` is a symbolic link: one gap, nothing read through the link. ([#468](https://github.com/chalkbadger/stay-safe/issues/468)) <!-- test_plugin_mcp_servers.py::test_a_symlinked_mcp_json_is_not_read -->
- `.mcp.json` too large, invalid, or without an object of servers: one gap and no servers listed. ([#468](https://github.com/chalkbadger/stay-safe/issues/468)) <!-- test_plugin_mcp_servers.py::test_an_unusable_mcp_json_gives_one_gap -->
- Malformed server, or one that sets `headersHelper`: one gap naming the server and the plugin's cached file. ([#468](https://github.com/chalkbadger/stay-safe/issues/468)) <!-- test_plugin_mcp_servers.py::test_a_malformed_server_or_a_headers_helper_gives_one_gap_naming_the_server -->
- Withheld plugin ID: the server finding and setup lines show neither the ID nor the server names. ([#468](https://github.com/chalkbadger/stay-safe/issues/468)) <!-- test_plugin_mcp_servers.py::test_a_withheld_plugin_id_hides_the_id_and_the_server_names -->

### Monitors a Claude Code plugin starts
Tests: [test_plugin_monitors.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_monitors.py)

- Monitor in the plugin's cached `monitors/monitors.json`: a finding naming the plugin and the file, with the command withheld, saying the monitor starts at session start and runs outside the sandbox. ([#469](https://github.com/chalkbadger/stay-safe/issues/469)) <!-- test_plugin_monitors.py::test_a_monitor_is_a_finding_that_names_the_plugin_and_file_and_withholds_the_command -->
- Monitor whose `when` names a skill: it starts the first time that skill runs. ([#469](https://github.com/chalkbadger/stay-safe/issues/469)) <!-- test_plugin_monitors.py::test_a_monitor_that_waits_for_a_skill_says_which_skill_starts_it -->
- Plugin installed but turned off: none of its monitors. ([#469](https://github.com/chalkbadger/stay-safe/issues/469)) <!-- test_plugin_monitors.py::test_a_plugin_that_is_installed_but_turned_off_shows_no_monitors -->
- Manifest with `experimental.monitors`: one gap and none of the `monitors.json` entries. ([#469](https://github.com/chalkbadger/stay-safe/issues/469)) <!-- test_plugin_monitors.py::test_a_manifest_monitors_key_gives_one_gap_and_no_monitors_json_entries -->
- Manifest stay-safe can't read: a gap and none of the `monitors.json` entries. ([#469](https://github.com/chalkbadger/stay-safe/issues/469)) <!-- test_plugin_monitors.py::test_an_unreadable_manifest_gives_one_gap_and_no_monitors_json_entries -->
- `monitors.json` or its folder is a symbolic link: one gap, nothing read through the link. ([#469](https://github.com/chalkbadger/stay-safe/issues/469)) <!-- test_plugin_monitors.py::test_a_symlinked_monitors_file_or_folder_is_not_read -->
- `monitors.json` too large, invalid, or not a list: one gap and no monitors. ([#469](https://github.com/chalkbadger/stay-safe/issues/469)) <!-- test_plugin_monitors.py::test_an_unusable_monitors_file_gives_one_gap -->
- Entry without `name` or `command`, or with a `when` other than `always` or `on-skill-invoke:` followed by a skill name: one gap, and the valid entries still reported. ([#469](https://github.com/chalkbadger/stay-safe/issues/469)) <!-- test_plugin_monitors.py::test_an_entry_without_a_name_or_command_gives_one_gap_and_the_others_stay -->
- Withheld plugin ID: the ID, the monitor name and the skill name never shown. ([#469](https://github.com/chalkbadger/stay-safe/issues/469)) <!-- test_plugin_monitors.py::test_a_withheld_plugin_id_hides_the_monitor_and_skill_names -->
- Monitor or skill name that fails the rule for server names: never shown. ([#469](https://github.com/chalkbadger/stay-safe/issues/469)) <!-- test_plugin_monitors.py::test_a_name_outside_the_shareable_rule_is_withheld -->

### Names a Claude Code plugin's `bin/` adds to PATH
Tests: [test_plugin_programs.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_programs.py)

- Two files in `bin/`: one entry naming the plugin and both names, no finding. ([#470](https://github.com/chalkbadger/stay-safe/issues/470)) <!-- test_plugin_programs.py::test_two_programs_are_one_entry_naming_the_plugin_and_both_programs_with_no_finding -->
- No `bin/` folder, or an empty one: no entry and no gap. ([#470](https://github.com/chalkbadger/stay-safe/issues/470)) <!-- test_plugin_programs.py::test_a_missing_or_empty_bin_folder_lists_nothing_and_gives_no_gap -->
- Plugin installed but turned off: none of its names. ([#470](https://github.com/chalkbadger/stay-safe/issues/470)) <!-- test_plugin_programs.py::test_a_plugin_that_is_installed_but_turned_off_lists_no_programs -->
- Name unsafe to show or longer than 100 characters: counted as withheld, never shown. ([#470](https://github.com/chalkbadger/stay-safe/issues/470)) <!-- test_plugin_programs.py::test_a_name_that_is_not_safe_to_show_is_counted_as_withheld -->
- Withheld plugin ID: how many names `bin/` holds, and none of the names. ([#470](https://github.com/chalkbadger/stay-safe/issues/470)) <!-- test_plugin_programs.py::test_a_withheld_plugin_id_hides_the_names_and_counts_them -->
- `bin` is a symbolic link or a regular file: one gap, nothing listed through it. ([#470](https://github.com/chalkbadger/stay-safe/issues/470)) <!-- test_plugin_programs.py::test_a_symlinked_or_regular_file_bin_gives_one_gap_and_lists_nothing_through_it -->
- `bin` that stay-safe can't list: one gap. ([#470](https://github.com/chalkbadger/stay-safe/issues/470)) <!-- test_plugin_programs.py::test_a_bin_folder_stay_safe_cannot_list_gives_one_gap -->

### Claude Code MCP servers in my project's `.mcp.json`
Tests: [test_project_mcp_servers.py](../tests/see_what_plugins_and_mcp_servers_add/test_project_mcp_servers.py)

- A stdio server and an HTTP server: both listed, with the program named and the address, arguments and secrets withheld in every format and the saved page. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_a_stdio_and_an_http_server_are_listed_and_their_values_stay_out_of_every_format -->
- Command that isn't exactly a program-list word such as `npx`: "command withheld" instead of the program. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_only_an_exact_program_list_word_is_named -->
- Server name outside the shareable rule: shown as "MCP server 1 (name withheld)". ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_a_server_name_outside_the_shareable_rule_is_withheld -->
- A stdio and an HTTP server, every server approved: the scan starts no process and opens no connection. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_the_scan_starts_no_process_and_opens_no_connection -->
- No approval settings: an interactive session asks before starting each server, and `claude -p` starts them without asking. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_without_approval_settings_an_interactive_session_asks_and_claude_p_does_not -->
- `enableAllProjectMcpServers` in my project settings: the server approved once I trust this folder; in my user settings: approved without that wait. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_enable_all_approves_after_trust_in_project_settings_and_without_it_in_user_settings -->
- `enabledMcpjsonServers` naming one server: only that server approved; the other still asks. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_enabled_mcpjson_servers_approves_only_the_named_server -->
- Server listed in `disabledMcpjsonServers` in my user or project settings: marked rejected and no finding, even when every server is approved. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_a_rejected_server_has_no_finding_even_when_every_server_is_approved -->
- Three servers: once, that `claude -p`, the Agent SDK and cloud sessions start them without asking, and once, which files stay-safe didn't read can approve or reject them. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_shared_sentences_appear_once_in_a_report_with_three_servers -->
- Several servers: the without-asking note opens the first finding shown, and is left out when the only server is rejected. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_the_shared_sentence_opens_the_first_finding_shown_and_skips_rejected_servers -->
- Server that starts a program: how to stop it, in the user settings file Claude Code reads. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_the_advice_names_the_user_file_claude_config_dir_selects -->
- `.mcp.json` unreadable, a malformed server, or a server that sets `headersHelper`: a gap saying what stay-safe skipped, and exit status 2. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_unreadable_files_malformed_servers_and_header_helpers_are_not_checked -->
- Approval setting of the wrong type: a gap naming it, and it approves nothing. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_wrong_type_approval_settings_are_not_checked_and_approve_nothing -->
- `.mcp.json` is a symbolic link: a gap, and none of its servers listed. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_a_symlinked_mcp_json_is_not_followed -->
- Only a readable `.mcp.json` to check: exit status 0 and nothing unchecked. ([#632](https://github.com/chalkbadger/stay-safe/issues/632)) <!-- test_project_mcp_servers.py::test_a_project_whose_only_unchecked_input_was_mcp_json_now_exits_0 -->

### Codex MCP server tool approval
Tests: [test_connected_tool_approval.py](../tests/see_what_plugins_and_mcp_servers_add/test_connected_tool_approval.py)

- Server approval mode that runs tools without asking: when its tools can run without asking, and where to request approval by default. ([#374](https://github.com/chalkbadger/stay-safe/issues/374)) <!-- test_connected_tool_approval.py::test_server_modes_explain_their_distinct_approval_conditions_and_edit -->
- Server switched to request approval: which tool still has its own automatic approval. ([#374](https://github.com/chalkbadger/stay-safe/issues/374)) <!-- test_connected_tool_approval.py::test_requesting_approval_for_the_server_keeps_only_the_tool_override_until_edited -->
- Codex set to skip a requested tool prompt: the two settings responsible, in my report and exports. ([#374](https://github.com/chalkbadger/stay-safe/issues/374)) <!-- test_connected_tool_approval.py::test_global_prompt_exception_names_both_settings_and_clears_when_either_changes -->

### Codex MCP server environments and inline credentials
Tests: [test_mcp_environment.py](../tests/see_what_plugins_and_mcp_servers_add/test_mcp_environment.py), [test_inline_mcp.py](../tests/see_what_plugins_and_mcp_servers_add/test_inline_mcp.py)

- Enabled stdio server in a named environment: the program finding, and a gap saying the environment and machine are unknown. ([#320](https://github.com/chalkbadger/stay-safe/issues/320)) <!-- test_mcp_environment.py::test_named_environment_marks_the_launch_location_unchecked -->
- Several MCP servers: the launch-location gap only for the enabled stdio server whose program uses a named environment. ([#320](https://github.com/chalkbadger/stay-safe/issues/320)) <!-- test_mcp_environment.py::test_only_the_enabled_named_environment_stdio_server_gets_the_location_gap -->
- Values in `env` or variable names in `env_vars`: a warning about the server's configured command either way; a request to check for credentials only for values written in `env`. ([#199](https://github.com/chalkbadger/stay-safe/issues/199)) <!-- test_inline_mcp.py::test_inline_env_and_reference_control_keep_the_program_finding -->
- Same server in two files: each reminder names the file, server and table to check, once per table per file, however many entries it holds. ([#199](https://github.com/chalkbadger/stay-safe/issues/199)) <!-- test_inline_mcp.py::test_each_populated_field_names_its_snapshot_and_server_once -->
- Server disabled, table empty, or variables referred to by name: no credential reminder. The same for a setting Codex rejects for that connection, such as `http_headers` on a stdio server. ([#199](https://github.com/chalkbadger/stay-safe/issues/199)) <!-- test_inline_mcp.py::test_only_enabled_compatible_populated_tables_get_the_credentials_advice -->
- One server with an invalid tool setting: the error explained, and a credentials check asked only for the other server's inline environment variables. ([#199](https://github.com/chalkbadger/stay-safe/issues/199)) <!-- test_inline_mcp.py::test_rejected_tool_settings_keep_their_diagnostic_without_credentials_advice -->
- `env` or `http_headers` of the wrong type: the setting named, with a note that Codex expects a table of strings, and the other server's command warning kept. ([#199](https://github.com/chalkbadger/stay-safe/issues/199)) <!-- test_inline_mcp.py::test_rejected_inline_maps_keep_the_other_servers_finding -->

### Reading `installed_plugins.json` when a Claude Code plugin is on
Tests: [test_install_record.py](../tests/see_what_plugins_and_mcp_servers_add/test_install_record.py)

- Valid `plugins/installed_plugins.json` whose install folder is inside the plugins cache: no new gap and none of its install paths. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_a_valid_record_adds_no_gap_and_keeps_every_private_path_out -->
- Record missing, not valid JSON, or without the expected shape: one gap naming the file and saying the plugins' hooks stay unchecked. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_each_way_the_record_can_fail_gives_exactly_one_gap -->
- Record larger than 1 MiB: one gap saying stay-safe didn't read it. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_a_record_larger_than_one_mebibyte_is_not_read -->
- Record is a folder or a file my user can't read: one gap saying stay-safe couldn't read it. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_an_unreadable_record_and_a_folder_in_its_place_give_one_gap -->
- Record is a symbolic link: one gap, and stay-safe never opens the link or reads its target. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_a_symlinked_record_is_never_opened_and_its_target_is_never_read -->
- Some plugin entries in the record with the wrong shape: one gap counting them, and the plugins with valid records still used. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_a_plugin_with_a_bad_record_is_one_gap_and_the_other_plugins_still_count -->
- A record in a plugin's list with a missing or invalid `scope` or `installPath`: one gap for that entry. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_a_record_with_a_wrong_shape_inside_a_list_is_one_bad_entry -->
- A project record for this folder inside the plugins cache, beside a local record for another folder: no gap. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_a_project_record_with_a_project_path_is_valid -->
- No plugin on, or my project file turns every plugin off: no install record gap, and the record is never opened. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_no_plugin_turned_on_means_the_record_is_never_opened_and_adds_no_gap -->
- Plugin on in a project file: the install record checked. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_a_project_file_that_turns_a_plugin_on_triggers_the_read -->
- `CLAUDE_CONFIG_DIR` set: the record in that folder read and named as `$CLAUDE_CONFIG_DIR`. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_claude_config_dir_chooses_the_folder_and_the_label -->

### Matching a Claude Code plugin install to my project
Tests: [test_project_record.py](../tests/see_what_plugins_and_mcp_servers_add/test_project_record.py)

- Two projects, each with a `project` or `local` install record: the scanned project's own record used. ([#543](https://github.com/chalkbadger/stay-safe/issues/543)) <!-- test_project_record.py::test_scanning_project_b_uses_project_bs_record -->
- Record with scope `user`: used in every project. ([#543](https://github.com/chalkbadger/stay-safe/issues/543)) <!-- test_project_record.py::test_a_user_record_applies_in_every_project -->
- Record path ending in a slash: still matched. ([#543](https://github.com/chalkbadger/stay-safe/issues/543)) <!-- test_project_record.py::test_a_trailing_slash_does_not_stop_a_match -->
- Project opened through a symbolic link: records matched against the real folder path, and no link in a record followed. ([#543](https://github.com/chalkbadger/stay-safe/issues/543)) <!-- test_project_record.py::test_a_symlinked_project_folder_matches_only_the_real_path -->
- No record applies to this project: a gap saying stay-safe found no install for this project. ([#543](https://github.com/chalkbadger/stay-safe/issues/543)) <!-- test_project_record.py::test_only_another_projects_record_gives_a_gap_and_uses_nothing -->
- Plugin the install record doesn't list: a gap saying stay-safe found no install for this project. ([#543](https://github.com/chalkbadger/stay-safe/issues/543)) <!-- test_project_record.py::test_a_plugin_missing_from_the_record_gives_a_gap -->
- Two withheld plugins with no install here: that gap once. ([#543](https://github.com/chalkbadger/stay-safe/issues/543)) <!-- test_project_record.py::test_two_withheld_plugins_without_an_install_give_one_gap -->
- More than one record applies: a gap saying stay-safe can't tell which copy Claude Code loads. ([#543](https://github.com/chalkbadger/stay-safe/issues/543)) <!-- test_project_record.py::test_two_applicable_records_give_a_gap_and_use_neither -->
- Record with a scope stay-safe can't match to a project: one gap describing the scope, and none of that plugin's records used. ([#543](https://github.com/chalkbadger/stay-safe/issues/543)) <!-- test_project_record.py::test_a_record_stay_safe_cannot_place_gives_one_gap_that_names_the_scope -->
- Scan from a folder that no longer exists: no project record matched to it. ([#543](https://github.com/chalkbadger/stay-safe/issues/543)) <!-- test_project_record.py::test_an_unavailable_current_folder_matches_no_project_record -->
- Plugin whose install record entry has the wrong shape: only the gap about that entry. ([#543](https://github.com/chalkbadger/stay-safe/issues/543)) <!-- test_project_record.py::test_a_plugin_with_a_bad_entry_gets_only_the_bad_entry_gap -->
- Scan with an install gap: exit status 2, and no project path or install path in any report format. ([#543](https://github.com/chalkbadger/stay-safe/issues/543)) <!-- test_project_record.py::test_a_scan_with_a_gap_exits_incomplete_and_no_format_shows_a_project_path -->

### Claude Code plugin install folders stay-safe accepts
Tests: [test_cached_copy.py](../tests/see_what_plugins_and_mcp_servers_add/test_cached_copy.py)

- Install folder inside the plugins cache: no gap about it. ([#544](https://github.com/chalkbadger/stay-safe/issues/544)) <!-- test_cached_copy.py::test_a_folder_inside_the_cache_is_accepted -->
- Install folder outside the cache, missing, not a folder, or reached through `..` or a symbolic link: one gap, nothing used from it. ([#544](https://github.com/chalkbadger/stay-safe/issues/544)) <!-- test_cached_copy.py::test_a_folder_outside_the_cache_gives_one_gap_and_is_not_used -->
- Plugins folder or cache folder itself a symbolic link: one gap, nothing used from it. ([#544](https://github.com/chalkbadger/stay-safe/issues/544)) <!-- test_cached_copy.py::test_a_symlinked_cache_folder_is_not_used -->
- Plugin from a marketplace my user or project settings add from a folder or file: one gap saying Claude Code may load it from there, even when the other settings file doesn't mention that marketplace. ([#544](https://github.com/chalkbadger/stay-safe/issues/544)) <!-- test_cached_copy.py::test_a_marketplace_added_from_a_folder_or_file_gives_one_gap -->
- Marketplace added with a source stay-safe doesn't recognise, or in another shape: one gap for that plugin, nothing used from its folder. ([#544](https://github.com/chalkbadger/stay-safe/issues/544)) <!-- test_cached_copy.py::test_an_unrecognised_marketplace_source_gives_one_gap -->
- Plugin ID ending in `@synced`, `@inline` or `@skills-dir`: one gap saying stay-safe didn't read it. ([#544](https://github.com/chalkbadger/stay-safe/issues/544)) <!-- test_cached_copy.py::test_an_id_that_is_not_a_marketplace_install_gives_one_gap -->
- Any report format: no path from inside my plugins folder. ([#544](https://github.com/chalkbadger/stay-safe/issues/544)) <!-- test_cached_copy.py::test_no_format_shows_a_path_from_the_plugins_folder -->

### Which Claude Code plugin files stay-safe opens
Tests: [test_plugin_reads.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_reads.py), [test_plugin_text.py](../tests/see_what_plugins_and_mcp_servers_add/test_plugin_text.py), [test_install_record.py](../tests/see_what_plugins_and_mcp_servers_add/test_install_record.py)

- Setup with plugins: only my settings files, the install record and each plugin's hooks file, manifest, `.mcp.json` and `monitors/monitors.json` opened; names in `bin/` listed without opening any file there; nothing read through a symlinked install folder; no process started. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_reads.py::test_a_plugin_scan_opens_only_the_five_plugin_files_and_starts_no_process -->
- Meanings table and usage guide: the same list of plugin files. ([#545](https://github.com/chalkbadger/stay-safe/issues/545)) <!-- test_plugin_text.py::test_the_meanings_table_and_the_list_of_plugin_files_match -->
- `CLAUDE_CODE_PLUGIN_CACHE_DIR` set: one gap, and nothing under that folder opened. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_a_plugin_cache_folder_gives_one_gap_and_nothing_under_it_is_opened -->
- Settings file chosen with `--config` that turns a plugin on: one gap saying plugin file discovery is skipped in this run. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_explicit_config_files_with_a_plugin_on_give_one_skipped_discovery_gap -->
- Cloud run (`CLAUDE_CODE_REMOTE` set) with a plugin on in my project: one gap saying plugin file discovery is skipped in this run. ([#542](https://github.com/chalkbadger/stay-safe/issues/542)) <!-- test_install_record.py::test_a_cloud_run_with_a_plugin_on_gives_one_skipped_discovery_gap -->

## [see_when_codex_skips_my_settings] I see when Codex won't load my settings.
Issue: https://github.com/chalkbadger/stay-safe/issues/795
Tests: [tests/see_when_codex_skips_my_settings/](../tests/see_when_codex_skips_my_settings/)

### Codex App settings that stop Codex loading the file
Tests: [test_named_app_validation.py](../tests/see_when_codex_skips_my_settings/test_named_app_validation.py), [test_app_template_settings.py](../tests/see_when_codex_skips_my_settings/test_app_template_settings.py)

- `open_world_enabled` or `destructive_enabled` in quotes, on a named app or on `apps._default`: the setting that stops Codex loading the file. ([#173](https://github.com/chalkbadger/stay-safe/issues/173)) <!-- test_named_app_validation.py::test_both_flags_reject_the_file_and_preserve_independent_app_settings -->
- `open_world_enabled = "false"` on an app: the error and the fix both say to remove the quotes. ([#173](https://github.com/chalkbadger/stay-safe/issues/173)) <!-- test_named_app_validation.py::test_markdown_explains_how_to_correct_a_quoted_boolean -->
- `0` or `1` for an app's `default_tools_enabled` or a tool's `enabled`: Codex can't load the file because the setting isn't a boolean. ([#184](https://github.com/chalkbadger/stay-safe/issues/184)) <!-- test_named_app_validation.py::test_app_and_tool_flags_reject_integer_zero_and_one -->
- An invalid `open_world_enabled` on one app: the error names that app, and the other app's tool settings stay listed. ([#173](https://github.com/chalkbadger/stay-safe/issues/173)) <!-- test_named_app_validation.py::test_invalid_open_world_flag_names_the_app_and_preserves_its_sibling -->
- An invalid tool setting on a named App: JSON and Markdown name the field, drop that App's tool findings and keep a valid sibling App's findings. ([#184](https://github.com/chalkbadger/stay-safe/issues/184)) <!-- test_named_app_validation.py::test_app_tool_load_errors_name_the_field_in_both_formats -->
- An invalid approval mode in `apps._default`: the error on `apps._default`. ([#184](https://github.com/chalkbadger/stay-safe/issues/184)) <!-- test_named_app_validation.py::test_invalid_default_mode_is_attributed_to_its_declaration_and_an_independent_app_can_override_it -->
- An invalid `apps._default.destructive_enabled`: the error, and destructive tools marked unknown for apps the file doesn't name. ([#139](https://github.com/chalkbadger/stay-safe/issues/139)) <!-- test_app_template_settings.py::test_invalid_template_leaves_apps_not_named_unknown_and_keeps_its_gap -->

### Other Codex Apps when one App setting is invalid
Tests: [test_named_app_validation.py](../tests/see_when_codex_skips_my_settings/test_named_app_validation.py)

- An invalid tool flag on one app: the approval warning still shows for another app with its own policy. ([#173](https://github.com/chalkbadger/stay-safe/issues/173)) <!-- test_named_app_validation.py::test_both_flags_reject_the_file_and_preserve_independent_app_settings -->
- A named app set to `approve` while `apps._default` has an invalid approval mode: the approval warning still shows for that app. ([#184](https://github.com/chalkbadger/stay-safe/issues/184)) <!-- test_named_app_validation.py::test_invalid_default_mode_is_attributed_to_its_declaration_and_an_independent_app_can_override_it -->
- An invalid tool flag on a disabled app: both the error and the reason the app is off. ([#173](https://github.com/chalkbadger/stay-safe/issues/173)) <!-- test_named_app_validation.py::test_invalid_flag_on_a_disabled_app_keeps_the_off_reason_and_only_the_validation_gap -->
- An invalid approval mode on a tool whose name is withheld: the load error on the app's other tool. ([#184](https://github.com/chalkbadger/stay-safe/issues/184)) <!-- test_named_app_validation.py::test_withheld_invalid_tool_marks_all_public_tools_unloadable_unless_apps_are_off -->
- An invalid tool approval mode when `features.apps = false`: the app's other tool marked off by `features.apps = false`. ([#184](https://github.com/chalkbadger/stay-safe/issues/184)) <!-- test_named_app_validation.py::test_withheld_invalid_tool_marks_all_public_tools_unloadable_unless_apps_are_off -->
- A disabled app's tool named with an email address and an invalid setting: `*` in place of the address in the error. ([#184](https://github.com/chalkbadger/stay-safe/issues/184)) <!-- test_named_app_validation.py::test_disabled_app_reports_a_malformed_setting_when_its_tool_name_is_withheld -->

### Codex rules files with an unclosed bracket or quote
Tests: [test_unbalanced_rules.py](../tests/see_when_codex_skips_my_settings/test_unbalanced_rules.py)

- A selected rules file whose `prefix_rule(` never closes: an item naming the file and line 1 and saying Codex may ignore every rules file, in the Markdown, JSON and SARIF reports. ([#665](https://github.com/chalkbadger/stay-safe/issues/665)) <!-- test_unbalanced_rules.py::test_a_selected_file_with_an_unclosed_rule_names_the_file_and_line_in_every_report -->
- A selected file of valid multiline rules: the existing "some lines" item and no unbalanced item. ([#665](https://github.com/chalkbadger/stay-safe/issues/665)) <!-- test_unbalanced_rules.py::test_a_selected_file_of_valid_multiline_rules_keeps_only_the_some_lines_item -->
- `broken.rules` with an unclosed rule found beside a valid `default.rules`: the item once, naming `broken.rules` and line 1, and gone after I close the rule. ([#665](https://github.com/chalkbadger/stay-safe/issues/665)) <!-- test_unbalanced_rules.py::test_a_broken_file_found_beside_default_rules_is_named_once_and_goes_away_when_fixed -->
- An unclosed rule on line 3 of `default.rules` beside a valid `team.rules`: the item names `default.rules` and line 3. ([#665](https://github.com/chalkbadger/stay-safe/issues/665)) <!-- test_unbalanced_rules.py::test_a_broken_default_rules_is_named_and_its_valid_neighbor_is_not -->
- Two broken rules files beside `default.rules`: one item for each, with its own name and line. ([#665](https://github.com/chalkbadger/stay-safe/issues/665)) <!-- test_unbalanced_rules.py::test_two_broken_neighbors_are_each_named_with_their_own_line -->
- A found broken file whose name could be private, such as `.private-team.rules`: the item with its line but without its name. ([#665](https://github.com/chalkbadger/stay-safe/issues/665)) <!-- test_unbalanced_rules.py::test_a_neighbor_with_a_name_that_cannot_be_shown_is_reported_without_its_name -->
- A selected broken file whose name could be private, such as `.acme-client.rules`: the item with its line but without its name, in the Markdown, JSON and SARIF reports. ([#665](https://github.com/chalkbadger/stay-safe/issues/665)) <!-- test_unbalanced_rules.py::test_a_selected_file_with_a_name_that_cannot_be_shown_is_reported_without_its_name -->
- Three broken files with withheld names beside `default.rules`, all broken on line 1: one item saying `3 rules files whose names were withheld` and line 1, with none of their names. ([#665](https://github.com/chalkbadger/stay-safe/issues/665)) <!-- test_unbalanced_rules.py::test_neighbors_with_withheld_names_broken_on_the_same_line_are_counted_in_one_item -->
- A broken neighboring file that is a link, larger than 1 MiB, not UTF-8 or a named pipe: only the existing other-rules-files item. ([#665](https://github.com/chalkbadger/stay-safe/issues/665)) <!-- test_unbalanced_rules.py::test_a_neighbor_outside_the_file_limits_is_not_checked -->
- Brackets or quotes only inside comments or inside single, double, triple-quoted, raw or escaped strings: no unbalanced item. ([#665](https://github.com/chalkbadger/stay-safe/issues/665)) <!-- test_unbalanced_rules.py::test_brackets_and_quotes_in_comments_and_strings_do_not_count -->
- A bracket that never closes, a closing bracket with no match or the wrong match, or a string that never ends: the line where the problem starts, meaning the outermost open bracket or the opener a closer fails to match, with lines inside multiline strings counted. ([#665](https://github.com/chalkbadger/stay-safe/issues/665)) <!-- test_unbalanced_rules.py::test_the_line_where_an_unbalanced_bracket_or_quote_starts_is_named -->
- The JSON report's scope: other rules files in the Codex folder are checked only for unbalanced brackets and quotes. ([#665](https://github.com/chalkbadger/stay-safe/issues/665)) <!-- test_unbalanced_rules.py::test_the_scope_says_other_rules_files_are_checked_only_for_balance -->

### Codex profile settings that stop Codex loading the file
Tests: [test_profiles.py](../tests/see_when_codex_skips_my_settings/test_profiles.py)

- The old `profile` selector, or a named `[profiles]` table: why the selector stops loading, or when the table conflicts with the profile chosen at startup. ([#21](https://github.com/chalkbadger/stay-safe/issues/21)) <!-- test_profiles.py::test_selector_and_named_tables_report_different_loading_conditions -->
- A project file with the old selector: how Codex treats that setting in project configuration. ([#21](https://github.com/chalkbadger/stay-safe/issues/21)) <!-- test_profiles.py::test_project_file_explains_why_its_selector_can_be_ignored -->
- A separate profile file: the report says it can override my main config, and I can check it with `--config`. ([#21](https://github.com/chalkbadger/stay-safe/issues/21)) <!-- test_profiles.py::test_migrated_profile_can_be_inspected_separately_from_the_main_config -->
- `profile` set and a `profiles` value that isn't a table: both under "Not checked". ([#21](https://github.com/chalkbadger/stay-safe/issues/21)) <!-- test_profiles.py::test_selector_does_not_hide_a_malformed_profiles_value -->
- Two files: each profile message and finding under its own file. ([#21](https://github.com/chalkbadger/stay-safe/issues/21)) <!-- test_profiles.py::test_each_snapshot_keeps_its_own_profile_message_and_settings -->

### Quoted `enabled` values on Codex MCP servers
Tests: [test_server_settings.py](../tests/see_when_codex_skips_my_settings/test_server_settings.py)

- `enabled = "true"`: remove the quotes to turn the server on. ([#347](https://github.com/chalkbadger/stay-safe/issues/347)) <!-- test_server_settings.py::test_quoted_true_shows_the_unquoted_edit_to_turn_the_server_on -->
- `enabled = "false"` changed to `false`: the server listed as off. ([#347](https://github.com/chalkbadger/stay-safe/issues/347)) <!-- test_server_settings.py::test_fixing_server_switches_one_at_a_time_removes_only_the_completed_edits -->
- Quotes removed from one server's `enabled = "false"`: the same edit suggested only for servers that still need it. ([#347](https://github.com/chalkbadger/stay-safe/issues/347)) <!-- test_server_settings.py::test_fixing_server_switches_one_at_a_time_removes_only_the_completed_edits -->
- An `enabled` value the report can't read as on or off: turn the server off with `enabled = false` or on with `enabled = true`. ([#347](https://github.com/chalkbadger/stay-safe/issues/347)) <!-- test_server_settings.py::test_an_unrecognized_switch_value_offers_both_unquoted_choices -->
- A quoted `enabled` value on a server whose name is withheld: the server table number in the suggested edit. ([#347](https://github.com/chalkbadger/stay-safe/issues/347)) <!-- test_server_settings.py::test_server_switch_edits_for_private_names_identify_the_table_without_revealing_the_name -->

### Codex MCP server settings that stop Codex loading the file
Tests: [test_server_settings.py](../tests/see_when_codex_skips_my_settings/test_server_settings.py), [test_status.py](../tests/see_when_codex_skips_my_settings/test_status.py)

- `http_headers` on a server that uses `command`: the instruction to remove `http_headers`, under "Problems in your config file", before the findings. ([#347](https://github.com/chalkbadger/stay-safe/issues/347)) <!-- test_server_settings.py::test_rejected_server_header_opens_with_the_edit_and_counts_once -->
- `http_headers` removed from an enabled server that uses `command`: the finding that the server can start a program. ([#347](https://github.com/chalkbadger/stay-safe/issues/347)) <!-- test_server_settings.py::test_fixing_only_the_header_keeps_the_folder_question_and_reveals_the_program -->
- The rejected `http_headers` removed, `sandbox_mode` still unset: how to check writable folders with `/status`. ([#347](https://github.com/chalkbadger/stay-safe/issues/347)) <!-- test_server_settings.py::test_fixing_only_the_header_keeps_the_folder_question_and_reveals_the_program -->
- Two Codex files with `sandbox_mode` unset: the instruction to fix the file first only for the file with rejected `http_headers`. ([#347](https://github.com/chalkbadger/stay-safe/issues/347)) <!-- test_server_settings.py::test_only_the_file_with_the_rejected_header_gets_the_repair_first_instruction -->
- An HTTP header helper on a stdio server: why Codex rejects the setting and how to fix it. ([#155](https://github.com/chalkbadger/stay-safe/issues/155)) <!-- test_status.py::test_stdio_header_helper_names_the_rejected_setting -->
- Static `http_headers` on a stdio server: the server whose headers stop Codex loading the file. ([#172](https://github.com/chalkbadger/stay-safe/issues/172)) <!-- test_status.py::test_static_http_headers_require_an_http_server -->
- An HTTP authentication setting on a stdio server: the setting that stops Codex loading the file. ([#172](https://github.com/chalkbadger/stay-safe/issues/172)) <!-- test_status.py::test_stdio_rejects_http_authentication_settings_by_presence -->
- A literal `bearer_token` on a stdio or HTTP server: why Codex rejects it. ([#172](https://github.com/chalkbadger/stay-safe/issues/172)) <!-- test_status.py::test_literal_mcp_bearer_token_is_rejected_on_both_transports -->

## [share_without_exposing_secrets] My report withholds commands, addresses, tokens and environment values; names need checking before sharing.
Issue: https://github.com/chalkbadger/stay-safe/issues/1
Tests: [tests/share_without_exposing_secrets/](../tests/share_without_exposing_secrets/)

### Codex values left out of a shared report
Tests: [test_report.py](../tests/share_without_exposing_secrets/test_report.py), [test_apps_server_transport.py](../tests/share_without_exposing_secrets/test_apps_server_transport.py), [test_header_privacy.py](../tests/share_without_exposing_secrets/test_header_privacy.py)

- Codex settings with commands, addresses, tokens, environment and header values: none of them in Markdown, JSON or the saved page. <!-- test_report.py::test_report_excludes_private_values -->
- A server with an `environment_id` and a `command`: the server name shows, while the environment ID and command stay out of every format. ([#320](https://github.com/chalkbadger/stay-safe/issues/320)) <!-- test_report.py::test_named_environment_and_command_are_withheld_in_all_report_formats -->
- A `command` or `url` on the reserved `codex_apps` server: neither value in any format. ([#322](https://github.com/chalkbadger/stay-safe/issues/322)) <!-- test_apps_server_transport.py::test_reserved_server_transport_values_are_withheld_in_each_format -->
- `--check-header-credentials` on a server's `http_headers`: no private header names or values in the terminal, JSON, SARIF or saved page. ([#358](https://github.com/chalkbadger/stay-safe/issues/358)) <!-- test_header_privacy.py::test_checked_header_values_and_private_names_stay_out_of_every_cli_output -->

### Claude Code values left out of a shared report
Tests: [test_claude_report.py](../tests/share_without_exposing_secrets/test_claude_report.py)

- Claude Code settings with commands, domains and environment values: none of them in the terminal, Markdown, JSON or saved page. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_report.py::test_claude_code_report_excludes_private_values -->
- Project hooks of every kind, `allowedHttpHookUrls` and an undocumented event: no commands, URLs, prompts, matchers, `if` rules, `args` or event names in the terminal, Markdown, saved page or JSON, and no internal facts in the JSON. ([#163](https://github.com/chalkbadger/stay-safe/issues/163)) <!-- test_claude_report.py::test_project_program_commands_stay_withheld_in_every_format -->

### Names to check before sharing a report
Tests: [test_report.py](../tests/share_without_exposing_secrets/test_report.py), [test_page.py](../tests/share_without_exposing_secrets/test_page.py), [test_rules_file.py](../tests/share_without_exposing_secrets/test_rules_file.py)

- A server named `acme-merger`: the name as written, with a reminder to check names before sharing. <!-- test_report.py::test_names_are_shown_as_written_and_the_report_says_to_check_them -->
- Names containing HTML or Markdown links: the saved page shows them as text, with no scripts, images or unintended links. <!-- test_page.py::test_names_with_html_characters_are_shown_as_written_not_as_markup -->
- Program names a saved Codex approval can show: exactly the list in the Codex meanings document. <!-- test_rules_file.py::test_shown_program_names_are_the_list_in_the_meanings_document -->

## [export_private_sarif] I can share findings and inspection gaps in SARIF. Configuration names can appear in the export. Private input paths and command details are withheld.
Issue: https://github.com/chalkbadger/stay-safe/issues/204
Tests: [tests/export_private_sarif/](../tests/export_private_sarif/)

### What a SARIF export contains
Tests: [test_sarif.py](../tests/export_private_sarif/test_sarif.py)

- A complete inspection that finds nothing: SARIF 2.1.0 with no results or warnings, exit 0. A missing selected rules file: no results, a warning about the missing file, exit 2. <!-- test_sarif.py::test_complete_and_gaps_only_reports_distinguish_an_empty_result_from_incomplete_inspection -->
- Each finding: its rule ID, explanation and logical entry ID. Known revision: a link to the rule at that revision. Unknown revision: no link. <!-- test_sarif.py::test_each_risk_keeps_its_rule_explanation_and_logical_entry_and_each_gap_is_a_warning -->
- Codex and Claude Code in one export: each agent's run holds only its own findings and unchecked items. <!-- test_sarif.py::test_two_agents_keep_their_own_results_and_notifications -->
- Private input paths, commands, arguments, addresses, and environment and header values: none in the export. <!-- test_sarif.py::test_private_inputs_stay_withheld_throughout_the_document -->
- `--format sarif --save`: only an error that the options can't be combined, no HTML page, exit 1. ([#350](https://github.com/chalkbadger/stay-safe/issues/350)) <!-- test_sarif.py::test_save_rejects_sarif_before_writing_any_report -->

### SARIF file and line locations with `--sarif-repo-locations`
Tests: [test_repo_locations.py](../tests/export_private_sarif/test_repo_locations.py)

- A selected config whose path and contents match the index and HEAD: its repository-relative path and the line of each explicit setting. ([#206](https://github.com/chalkbadger/stay-safe/issues/206)) <!-- test_repo_locations.py::test_only_an_opted_in_tracked_selected_config_shows_its_relative_uri_and_setting_line -->
- A newly staged file or a staged edit: findings with logical IDs only, until I commit. An unrelated staged change: my committed file keeps its verified line. ([#206](https://github.com/chalkbadger/stay-safe/issues/206)) <!-- test_repo_locations.py::test_head_verification_is_per_path_and_rejects_staged_additions_and_edits -->
- Only some findings with verified lines: a count of those without a location, and a warning naming them by rule and logical entry ID. ([#206](https://github.com/chalkbadger/stay-safe/issues/206)) <!-- test_repo_locations.py::test_one_of_two_findings_without_a_line_is_identified_in_the_warning -->
- My file differs from its staged contents: the finding with its logical ID. No finding with a verified line: a warning without a filename. ([#206](https://github.com/chalkbadger/stay-safe/issues/206)) <!-- test_repo_locations.py::test_dirty_content_warns_without_a_path_and_reverting_restores_the_line -->
- A config found automatically, or a selected file outside the checkout or the index: no physical path. ([#206](https://github.com/chalkbadger/stay-safe/issues/206)) <!-- test_repo_locations.py::test_discovery_and_selected_files_outside_the_index_or_checkout_keep_paths_private -->

## [anyone_can_recheck_a_report] I can identify the code that made a report and reproduce it from the same files.
Issue: https://github.com/chalkbadger/stay-safe/issues/4
Tests: [tests/anyone_can_recheck_a_report/](../tests/anyone_can_recheck_a_report/)

### Which code made my report
Tests: [test_revision.py](../tests/anyone_can_recheck_a_report/test_revision.py), [test_release_archive.py](../tests/anyone_can_recheck_a_report/test_release_archive.py)

- A report from a checkout: the source commit, with evidence links fixed to that commit. <!-- test_revision.py::test_reports_show_expected_commit_hashes_and_evidence_in_both_formats -->
- An unzipped release: numbered and separate incident links point to the archived commit in JSON and Markdown. ([#681](https://github.com/chalkbadger/stay-safe/issues/681)) <!-- test_release_archive.py::test_unzipped_archive_links_numbered_and_separate_incidents_in_one_finding -->
- Edited source files: the fingerprints change and the commit stays the same. <!-- test_revision.py::test_local_edits_change_hashes_but_never_claim_a_clean_checkout -->
- No identifiable commit: a gap instead of unverified source links. <!-- test_revision.py::test_unknown_revision_cli_withholds_links_and_preserves_findings -->

### Getting the same report from the same files
Tests: [test_repeatable.py](../tests/anyone_can_recheck_a_report/test_repeatable.py), [test_catalog_snapshot.py](../tests/anyone_can_recheck_a_report/test_catalog_snapshot.py)

- Same code, same files, run again: the same report. <!-- test_repeatable.py::test_report_is_deterministic -->
- A cited incident added or removed while a Codex or Claude Code report runs: the fingerprint, links and gaps all describe one catalog, and the next report shows the change. ([#687](https://github.com/chalkbadger/stay-safe/issues/687)) <!-- test_catalog_snapshot.py::test_a_catalog_change_during_a_report_matches_one_control_and_the_next_report_sees_it -->
- One report: each incident file opened once for both the fingerprint and the links. Any incident edited, cited or not: the next report's fingerprint changes. ([#687](https://github.com/chalkbadger/stay-safe/issues/687)) <!-- test_catalog_snapshot.py::test_one_report_reads_each_catalog_file_once_and_the_next_report_sees_changes -->
- A separate incident file I can't open, in a checkout or an installed wheel: a gap for the unreadable file, the numbered link at the reported commit, and a fingerprint I can recalculate from the files. ([#687](https://github.com/chalkbadger/stay-safe/issues/687)) <!-- test_catalog_snapshot.py::test_a_separate_incident_file_i_cannot_open_gives_a_gap_in_checkout_and_wheel -->
- A cited separate incident file missing, in a checkout or an installed wheel: a citation gap, and the numbered link stays at the reported commit. ([#687](https://github.com/chalkbadger/stay-safe/issues/687)) <!-- test_catalog_snapshot.py::test_checkout_and_installed_wheel_keep_links_gaps_and_an_inventory_digest -->

## [find_feedback] I can report a problem, suggest an idea or challenge a finding without sharing private files.
Issue: https://github.com/chalkbadger/stay-safe/issues/53
Tests: [tests/find_feedback/](../tests/find_feedback/)

### Where I find the feedback link
Tests: [test_feedback.py](../tests/find_feedback/test_feedback.py)

- Readable reports: a feedback link. JSON: no link, still a valid document. <!-- test_feedback.py::test_reports_link_once_and_json_stays_a_document -->
- An argument error: a feedback link, without my private arguments repeated. <!-- test_feedback.py::test_argument_errors_link_once_without_echoing_private_arguments -->

### Feedback forms for problems, ideas and challenges
Tests: [test_forms.py](../tests/find_feedback/test_forms.py)

- Each form: I can give the context without attaching a report. <!-- test_forms.py::test_forms_collect_context_without_requiring_a_report -->
- The challenge form's finding field: how to share a warning that contains a private name. ([#156](https://github.com/chalkbadger/stay-safe/issues/156)) <!-- test_forms.py::test_finding_field_explains_how_to_share_a_warning_with_private_names -->

## [track_codex_releases] I can see which new Codex releases changed the sources or configuration fields behind the report.
Issue: https://github.com/chalkbadger/stay-safe/issues/128
Tests: [tests/track_codex_releases/](../tests/track_codex_releases/)

### What the Codex release checker reports
Tests: [test_drift.py](../tests/track_codex_releases/test_drift.py)

- Several releases compared: for each stable release, only the cited ranges and configuration fields it changed. <!-- test_drift.py::test_each_stable_release_reports_only_changed_citations_and_schema_differences -->
- A schema field's alternatives or array structure changed: that field reported as changed. <!-- test_drift.py::test_schema_branch_and_array_structure_changes_are_reported -->
- A whole-file citation, or a cited range later deleted: its changes still shown. <!-- test_drift.py::test_whole_file_and_deleted_citations_remain_visible -->

### When the Codex release checker fails
Tests: [test_drift.py](../tests/track_codex_releases/test_drift.py)

- Missing or invalid scan inputs: an explicit failure. <!-- test_drift.py::test_missing_refs_files_and_invalid_inputs_fail_instead_of_returning_clean_results -->
- A checker run: a complete scan or a failing exit status, and the saved progress stays where it was. <!-- test_drift.py::test_cli_reports_complete_scan_or_explicit_failure_without_advancing_state -->

## [read_codex_release_review] I can follow a release review to see which changes affect my report and which settings stay-safe leaves unchecked.
Issue: https://github.com/chalkbadger/stay-safe/issues/232
Tests: [tests/read_codex_release_review/](../tests/read_codex_release_review/)

### Reading a Codex release review
Tests: [test_review.py](../tests/read_codex_release_review/test_review.py)

- Each release listed in the scan record: its review, with Codex sources pinned to a commit. <!-- test_review.py::test_each_indexed_release_leads_to_its_review_and_pinned_sources -->
- A reviewed release reached from the scan record: how the report treats each settings group, beside its source. <!-- test_review.py::test_scan_record_links_to_field_dispositions_and_pinned_sources -->
- Each published example, run: the same explanation as the review shows, in Markdown and JSON. <!-- test_review.py::test_published_example_reports_match_the_cli -->
- Settings from the reviewed groups: the documented gaps and exit status. <!-- test_review.py::test_field_groups_give_the_documented_gaps_and_exit_status -->

## [check_open_cases] I can check which open Codex reporting bugs still reproduce.
Issue: https://github.com/chalkbadger/stay-safe/issues/316
Tests: [tests/check_open_cases/](../tests/check_open_cases/)

### Running the open Codex cases
Tests: [test_command.py](../tests/check_open_cases/test_command.py), [test_inputs.py](../tests/check_open_cases/test_inputs.py), [test_verdicts.py](../tests/check_open_cases/test_verdicts.py)

- `--open-cases`: a result for each probe and control, twice in each report format. <!-- test_command.py::test_command_reports_every_probe_and_control_twice_in_each_format -->
- A mistyped corpus option: a usage error naming the unknown argument. <!-- test_command.py::test_unknown_option_names_the_typo_without_running_any_tests -->
- Each scanner input: contains the setting from its issue. <!-- test_inputs.py::test_scanner_receives_the_six_issue_inputs_and_their_one_setting_controls -->
- A case run twice: a fresh home and working directory for each scan. <!-- test_verdicts.py::test_scanner_cannot_inherit_settings_contact_services_or_start_a_child -->
- A scanner that tries to start a program or use the network: stopped. <!-- test_verdicts.py::test_scanner_cannot_inherit_settings_contact_services_or_start_a_child -->
- A pair outside the run inventory: its issue named, and the check fails. <!-- test_verdicts.py::test_pairs_outside_the_required_inventory_are_named_and_fail_the_check -->

### Verdicts on open Codex case probes
Tests: [test_verdicts.py](../tests/check_open_cases/test_verdicts.py)

- A fixed probe for a setting or a rule declaration: its recorded bug no longer reproduces. <!-- test_verdicts.py::test_fix_is_named_only_for_the_issue_specific_result -->
- A probe for a setting gives a different wrong answer: identified separately. <!-- test_verdicts.py::test_fix_is_named_only_for_the_issue_specific_result -->
- A load error that repeats the malformed value: the probe still gives a wrong answer. <!-- test_verdicts.py::test_load_error_with_the_supplied_invalid_value_is_still_wrong -->
- The required Calendar reviewer load error alongside its configured findings: the reviewer bug no longer reproduces. <!-- test_verdicts.py::test_invalid_calendar_reviewer_can_keep_both_calendar_findings -->
- A probe replaced with its clean control: the identical inputs reported as an error. <!-- test_verdicts.py::test_copying_a_clean_control_over_its_probe_fails_the_run -->
- The saved-approval explanation tracked by issue 252 changes: flagged for review in that issue. <!-- test_verdicts.py::test_a_changed_saved_approval_explanation_points_to_252_without_judging_the_wording -->
- The identifiable saved approval's explanation changes alongside another report change: the wording change still flagged. <!-- test_verdicts.py::test_identifiable_approval_wording_changes_are_reported_alongside_other_changes -->

### Verdicts on open Codex case controls
Tests: [test_verdicts.py](../tests/check_open_cases/test_verdicts.py), [test_inputs.py](../tests/check_open_cases/test_inputs.py)

- An extra warning on a clean control: the finding that changed its result named. <!-- test_verdicts.py::test_controls_reject_spurious_and_missing_findings_even_at_exit_zero -->
- The compact rule's control loses its saved-approval finding: the control fails. <!-- test_verdicts.py::test_controls_reject_spurious_and_missing_findings_even_at_exit_zero -->
- The integer `0` in place of a boolean control's value: the input rejected. <!-- test_inputs.py::test_a_numeric_zero_is_rejected_in_either_boolean_control -->

### Open Codex case scans that fail or change
Tests: [test_verdicts.py](../tests/check_open_cases/test_verdicts.py)

- No report: whether the scanner crashed, the input was skipped or the report was unreadable. <!-- test_verdicts.py::test_missing_pair_crash_and_unreadable_report_have_separate_failing_results -->
- A different result on the second scan: which run changed. <!-- test_verdicts.py::test_an_early_failure_on_the_second_scan_survives_all_later_passes -->
- A failing result followed by passing scans: still a failing exit status. <!-- test_verdicts.py::test_an_early_failure_on_the_second_scan_survives_all_later_passes -->

## [independent_incidents] I can add an incident and cite it without renumbering when another incident merges first.
Issue: https://github.com/chalkbadger/stay-safe/issues/681
Tests: [tests/independent_incidents/](../tests/independent_incidents/)

### Adding a separate incident file
Tests: [test_incidents.py](../tests/independent_incidents/test_incidents.py)

- From the numbered catalog: a link to the folder for new incident files. <!-- test_incidents.py::test_catalog_points_to_the_incident_directory -->
- Two additions on the same topic merged in either order: both files pass the catalog check with their original IDs and text. <!-- test_incidents.py::test_parallel_additions_keep_both_ids_and_text_in_either_order -->
- Numbered and separate additions mixed in one change: up to three pass, the fourth is rejected. <!-- test_incidents.py::test_one_limit_covers_numbered_and_separate_entries -->
- An invalid heading, title length or source: the check names the offending incident. <!-- test_incidents.py::test_invalid_separate_entries_fail_the_catalog_check -->
- A placeholder filename or an unrelated file beside a valid addition: the check rejects the change and names the file. <!-- test_incidents.py::test_valid_addition_does_not_hide_a_placeholder_or_unrelated_file -->

### Changing a published incident file
Tests: [test_incidents.py](../tests/independent_incidents/test_incidents.py)

- An extended published description: accepted. <!-- test_incidents.py::test_published_field_accepts_a_body_extension_but_keeps_its_label -->
- A changed published field label: the check rejects the edit and names the incident. <!-- test_incidents.py::test_published_field_accepts_a_body_extension_but_keeps_its_label -->
- Another source added to a published file: accepted. Its title replaced or the file removed: rejected. <!-- test_incidents.py::test_existing_file_accepts_an_extra_source_but_rejects_replacement_and_removal -->

### Separate incident links from a checkout or a wheel
Tests: [test_incidents.py](../tests/independent_incidents/test_incidents.py)

- Codex or Claude Code, from a checkout or a wheel: both kinds of incident link at the reported commit, in Markdown and JSON. <!-- test_incidents.py::test_checkout_and_wheel_link_both_kinds_and_fingerprint_new_evidence -->
- A separate incident edited in either copy: the report fingerprint changes. <!-- test_incidents.py::test_checkout_and_wheel_link_both_kinds_and_fingerprint_new_evidence -->
- The separate incident removed: a citation gap, and the numbered link remains. <!-- test_incidents.py::test_checkout_and_wheel_link_both_kinds_and_fingerprint_new_evidence -->
- Revisions switched and a wheel rebuilt in place: its fingerprint matches the checkout just built. <!-- test_incidents.py::test_rebuilt_wheel_matches_the_current_checkout -->
