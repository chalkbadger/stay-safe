from . import Claim, Rule


SOURCE = "stay_safe/claims/saved_approvals.py"


SAVED_APPROVAL = Rule("saved_approval",
                      "A saved rule declares matching commands allowed outside the sandbox without prompting.",
                      ("I26", "I30"), source=SOURCE)
FILE_GRANT = Rule("file_grant", "Configured file rules cover credential locations.", ("I30",),
                  "Remove or narrow the listed rules in `permissions.allow` and scan again.", SOURCE)


RUNS_WITHOUT_ASKING_IN_CLAUDE = Claim(
    what_we_claim="Matching Bash commands can skip prompts when {allowance} applies.",
    what_we_look_for="Each `Bash` or unrestricted `PowerShell` rule in `permissions.allow`. approval_title words it by how "
                     "much it covers. For the first screen, approval_effects in claude_web.py sorts a rule into actions "
                     "such as publishing or deleting, and approval_actions in short_report.py names them.",
    why_we_believe_it="Documented by Claude Code, linked from the `permissions.allow` rows of harnesses/claude-code.md: an "
                      "allow rule lets matching commands run without a prompt. Incident I30 describes a broad Railway "
                      "approval that let a command print secrets.",
    when_false_or_uncertain="False while a deny rule blocks all Bash commands, or when stay-safe recognizes an ask rule that "
                            "covers the approval, which covered_approvals in claude_asks.py decides. Other ask and deny "
                            "rules are mentioned without comparing their matches; overrides in claude.py collects them. "
                            "Auto mode drops some interpreter approvals, and restores them outside it. Uncertain when a "
                            "pattern's scope is unclear (UNCERTAIN_BASH), or when Claude Code may not load the file.",
    tests=("overview_lists_findings_first/test_saved_approvals.py::test_each_file_links_to_one_group_with_all_rule_positions_and_separate_credentials",
           "overview_lists_findings_first/test_saved_approvals.py::test_many_bash_approvals_share_scope_and_advice_but_keep_their_edits",
           "overview_lists_findings_first/test_saved_approvals.py::test_exports_keep_the_entry_for_each_approval_after_rendering_a_group",
           "see_what_claude_code_does_without_asking/test_claude_deny.py::test_a_whole_tool_bash_deny_leads_the_allowance_finding_with_the_block",
           "see_what_claude_code_does_without_asking/test_claude_deny.py::test_a_user_bash_deny_blocks_a_project_allowance",
           "see_what_claude_code_does_without_asking/test_claude_deny.py::test_scoped_deny_advice_leaves_narrow_allowance_overlap_unchecked",
           "see_what_claude_code_does_without_asking/test_claude_deny.py::test_empty_or_padded_bash_denies_leave_command_coverage_unchecked",
           "each_risk_shows_its_cause/test_claude_risks.py::test_git_allow_warnings_distinguish_prefixes_and_clear_on_rescan"))


EVERY_COMMAND = "broad: every command"
UNCERTAIN_BASH = "Bash pattern scope unchecked"
COLON_TEXT = "colon: read as text"
COLON_EDIT = "If you meant a wildcard, replace that `:*` with a space and `*`, for example `Bash(git push *)`."


HEADLINES = {
    UNCERTAIN_BASH: "This file has a Bash allow rule whose scope stay-safe could not determine.",
    EVERY_COMMAND: "This file has an allow rule for every Bash command.",
    None: "This file has an allow rule for matching Bash commands.",
    COLON_TEXT: "This file has an allow rule for matching Bash commands. Claude Code reads a `:*` that isn't at the end "
                "of a rule as text, so this rule doesn't match the program its first word names.",
}
MORE_THAN_YOU_REMEMBER = ("An allow rule can cover more than the command you remember. A rule for a program you use to "
                          "download a file can cover uploads too. Sandbox restrictions still apply when the command runs "
                          "sandboxed.")
WHAT_TO_DO = {
    UNCERTAIN_BASH:
        "Check the pattern in this allow rule before relying on it. If only certain commands should run "
        "without a prompt, name those commands in the rule.",
    EVERY_COMMAND:
        "Keep this rule only if you want every Bash command eligible to run without asking. Remove this rule "
        "and allow only the commands you run often, for example `Bash(npm run test *)`. Check your other rules "
        "for overlapping allowances.",
    None:
        "Keep this shortcut for commands you want Claude Code to run without asking. Remove it to withdraw "
        "this allowance. Your other rules can still allow matching commands.",
    COLON_TEXT:
        COLON_EDIT + " Remove the rule if you don't need it. Your other rules can still allow matching commands.",
}
DENY_WINS = "Claude Code checks deny rules before allow rules, so this allow rule has no effect while "


def approval_title(kind, program, *, narrow_git, blocked, partly_denied):
    if blocked:
        pattern = f" (starts with `{program}`)" if program else ""
        if narrow_git:
            pattern = " (a narrower set of `git` commands)"
        return "A deny rule blocks all Bash commands, including {allowance}" + pattern + "."
    if kind == UNCERTAIN_BASH:
        return "Bash {allowance} can skip prompts, but stay-safe couldn't determine its scope."
    if kind == EVERY_COMMAND:
        return ("Bash can skip prompts under {allowance} for commands your deny rules leave uncovered." if partly_denied
                else "Any Bash command can run without asking when {allowance} applies.")
    if narrow_git:
        return ("Bash {allowance} covers a narrower set of `git` commands and can skip prompts for its literal pattern."
                if kind == COLON_TEXT else
                "Bash can skip prompts for a narrower set of `git` commands when {allowance} applies.")
    if program:
        return (f"Bash {{allowance}} names `{program}` and can skip prompts for its literal pattern." if kind == COLON_TEXT
                else f"Bash can skip prompts when a command starts with `{program}` and {{allowance}} applies.")
    return RUNS_WITHOUT_ASKING_IN_CLAUDE.what_we_claim


def blocked_here(number):
    return f"{DENY_WINS}rule {number} of `permissions.deny` in this file stays."


def blocked_in(number, file, opening):
    return " ".join(filter(None, (f"The Bash deny is rule {number} in `permissions.deny` in `{file}`.", opening,
                                  DENY_WINS + "that deny rule stays.")))


def overlap_advice(positions):
    rules = "rule" if positions.isdigit() else "rules"
    return (f"Before relying on this allowance, check whether its pattern overlaps {rules} {positions} in "
            "`permissions.deny`. A matching deny takes precedence. Remove this allowance if you don't need it.")


RUNS_OUTSIDE_THE_CODEX_SANDBOX = Claim(
    what_we_claim="A saved approval on line {line} of your rules file says matching commands may run outside the sandbox "
                  "without asking you.",
    what_we_look_for="A `prefix_rule` with a plain list of words that allows a command, or leaves out its decision, in the "
                     "Codex rules file. rule_candidates in codex_rules.py decides which rules it can read.",
    why_we_believe_it="Read in Codex's documentation and source code, linked under Saved approval records in "
                      "harnesses/codex.md. Incident I26 describes a saved `curl` approval that still applied in another "
                      "workspace after a restart.",
    when_false_or_uncertain="Another rule that asks first or forbids the command can override it, and stay-safe doesn't "
                            "check whether one does. When the file holds such a rule, or one stay-safe can't read, the "
                            "finding says the approval may not apply. If Codex can't parse the file, it may drop every "
                            "saved approval.",
    tests=("see_every_connection_and_setting/test_saved_rules.py::test_saved_lines_keep_line_numbers_part_counts_and_broad_labels",
           "see_every_connection_and_setting/test_saved_rules.py::test_default_and_explicit_allow_give_the_same_approval_in_every_format",
           "see_every_connection_and_setting/test_saved_rules.py::test_scope_calls_listed_entries_candidates_with_unchecked_context_and_effect",
           "see_every_connection_and_setting/test_saved_rules.py::test_broken_input_keeps_other_approvals_without_echoing_it",
           "findings_say_what_to_do/test_plain_findings.py::test_unchecked_rules_put_the_startup_check_beside_each_saved_approval"))


CODEX_FINDING = {
    "headline": RUNS_OUTSIDE_THE_CODEX_SANDBOX.what_we_claim,
    "why": "It covers every command that starts with its saved words. A rule that asks first or forbids the "
           "command can override it, and stay-safe doesn't check whether one does.",
    "how": "A Codex user reported that a saved approval for `curl` let later `curl` commands run without asking, "
           "even after restarting in another workspace. A Claude Code user reported that a broad Railway "
           "approval let a command print secrets into the transcript while commands to release a new version "
           "stayed blocked."}
CODEX_ADVICE = {
    "what": "Keep this shortcut if you want matching commands to skip a prompt outside the sandbox. "
            "To narrow it, add words to its `pattern`, for example `[\"git\", \"status\"]` instead of `[\"git\"]`. "
            "Deleting line {line} removes this approval; another rule can still allow the same command.",
    "where": "on line {line}, add the next words of the command you meant to the `pattern` list",
    "ask": "Edit {file} to replace line {line} with a rule that allows only <the command you meant>",
    "check": "Open {where} and read line {line}: its `pattern` lists the words a command must start with."}
CODEX_RULES_ERROR = ("\n\n*What to check:* Look for a rules error when you start Codex. "
                     "If you see one, Codex didn't use any of your saved approvals.")


def codex_may_not_apply(program):
    command = f" for a `{program}` command" if program else ""
    return ("The approval on line {line} may not apply.",
            f"Stay-safe found a saved approval{command}, but couldn't check every rule in this file. "
            "If this approval applies, matching commands may run outside the sandbox without asking you.")


HOLDS_A_LOGIN = Claim(
    what_we_claim="The saved approval on line {line} may contain a credential.",
    what_we_look_for="A token, password or login header typed into a saved approval. approval_credential in claude.py "
                     "checks Claude Code rules. has_saved_credential in codex_rules.py checks Codex rules, and "
                     "stores_whole_shell_command there adds a note to an approval that keeps a whole command.",
    why_we_believe_it="The text is in the file. A Codex approval can store a whole shell command, token included, as "
                      "reported in the DEV post linked from issue #690.",
    when_false_or_uncertain="A reference such as `$TOKEN` gives no warning. A placeholder such as REPLACE_ME gives none in "
                            "Claude Code rules, and can give one in Codex rules. Claude Code rules say \"contains\" only "
                            "for a known token shape, and \"may contain\" for anything else. The value itself never "
                            "appears in a report.",
    tests=("see_where_commands_reach_credentials/test_approvals.py::test_each_literal_warns_and_its_variable_reference_leaves_the_approval_visible",
           "see_where_commands_reach_credentials/test_approvals.py::test_login_shapes_distinguish_known_tokens_from_guesses_and_references",
           "see_where_commands_reach_credentials/test_approvals.py::test_each_output_locates_the_rule_and_keeps_its_private_contents_out",
           "see_where_commands_reach_credentials/test_saved_credentials.py::test_only_rules_with_a_literal_credential_are_flagged_on_their_own_lines",
           "see_where_commands_reach_credentials/test_saved_credentials.py::test_a_saved_whole_shell_command_says_secrets_in_it_are_in_the_file_and_how_to_remove_them",
           "see_where_commands_reach_credentials/test_saved_credentials.py::test_credential_headline_comes_first_and_keeps_qualifications_in_each_report"))


WHOLE_COMMAND = ("This approval stores a whole shell command, so any token or password typed in it is in this file "
                 "in plain text.")


def codex_login(line, unchecked):
    headline = HOLDS_A_LOGIN.what_we_claim.format(line=line)
    detail = "Stay-safe couldn't check every rule in this file. " if unchecked else ""
    return headline, (f"{headline} {detail}If this approval applies, commands starting with its saved words may run "
                      "outside the sandbox without asking you. A rule that asks first or forbids the command can "
                      "override it.")


def codex_login_step(line):
    return (f"*What to do:* Review line {line} locally before sharing the rules file. If it contains a "
            "credential, delete that saved approval. If the file was shared, replace the credential with "
            "its provider. Another saved approval can still allow the same command.")


OPENS_CREDENTIAL_FILES = Claim(
    what_we_claim="`{entry}` — {tool} covers {locations}.",
    what_we_look_for="A `Read`, `Edit` or bare `Write` rule in `permissions.allow` that covers a place in "
                     "CREDENTIAL_PATHS, or a whole home folder. credential_paths in claude.py matches the rule.",
    why_we_believe_it="Documented by Claude Code, linked from the `Read`, `Edit` and `Write` row of "
                      "harnesses/claude-code.md. Incident I30 shows the harm, when an agent printed a live key with `cat`.",
    when_false_or_uncertain="False when an ask or deny rule covers the same place, which file_grants in claude.py decides. "
                            "A Read deny blocks Write only from the Claude Code version the finding names. A file rule "
                            "stay-safe can't match gives a Not checked item. In managed settings, only `Read` rules for the "
                            "SSH and AWS places in CREDENTIAL_PATHS, or a whole home folder, are checked, and the rest are "
                            "left out. The combined warning can replace a finding "
                            "that starts with a bare Write, so file_grants puts Write last.",
    tests=("see_what_claude_code_does_without_asking/test_interpreter_sharing.py::test_credential_file_approvals_stay_visible_in_any_order_beside_a_command_approval",
           "see_where_commands_reach_credentials/test_file_allows.py::test_supported_paths_keep_only_tool_and_location_in_the_catalog",
           "see_where_commands_reach_credentials/test_file_allows.py::test_managed_ssh_and_aws_reads_are_reported_and_sent_to_the_administrator",
           "see_where_commands_reach_credentials/test_file_allows.py::test_numbered_grants_share_one_fix_and_withhold_paths",
           "see_where_commands_reach_credentials/test_file_allows.py::test_whole_home_reads_name_only_the_unblocked_credentials",
           "see_where_commands_reach_credentials/test_file_allows.py::test_a_matching_block_removes_only_its_own_grant_from_the_catalog",
           "see_where_commands_reach_credentials/test_file_allows.py::test_unknown_write_version_keeps_the_grant_and_names_the_read_deny",
           "see_where_commands_reach_credentials/test_file_allows.py::test_unresolved_file_rules_keep_their_positions"))


CREDENTIAL_LOCATIONS = {
    "~/.ssh/**": "SSH",
    "~/.aws/**": "AWS",
    "//**/.env": "project .env",
}
CREDENTIAL_PATHS = {
    **CREDENTIAL_LOCATIONS,
    ".env": "project .env",
    "./.env": "project .env",
    "~/.ssh/id_rsa": "SSH",
    "~/.ssh/id_ed25519": "SSH",
    "~/.aws/credentials": "AWS",
}
WHOLE_HOME = "SSH and AWS in a home folder"
MANAGED_FILE_ADVICE = "Ask your administrator to remove or narrow the listed rules."


def file_coverage(entry, tool, locations, write_version):
    line = OPENS_CREDENTIAL_FILES.what_we_claim.format(entry=entry, tool=tool, locations=locations)
    return f"{line} A matching Read deny also blocks Write from Claude Code v{write_version}." if write_version else line


WORK_TOGETHER = Claim(
    what_we_claim="A hijacked agent could reach other people through your account.",
    what_we_look_for="Approvals that give instructions from outside a way to act through your account. One unrestricted "
                     "interpreter can be enough. sharing in claude_web.py finds the routes, and promote there picks the "
                     "warning.",
    why_we_believe_it="Explained under Approvals that work together in harnesses/claude-code.md. Incidents I15 and I21 "
                      "describe instructions in issues steering an agent toward private data and secrets.",
    when_false_or_uncertain="False when ask or deny rules block every route; blocking one can leave another. When no "
                            "route found reaches other people, promote can say HIJACK_HURTS_YOU, show what couldn't be "
                            "checked, or give no warning. Auto mode drops some interpreter "
                            "approvals until you leave it. GitHub branch protection and required reviews aren't visible to "
                            "stay-safe.",
    tests=("see_what_claude_code_does_without_asking/test_sharing_steps.py::test_matching_rules_break_only_the_covered_steps",
           "see_what_claude_code_does_without_asking/test_sharing_steps.py::test_github_writes_join_the_path_once_and_respect_blocks",
           "see_what_claude_code_does_without_asking/test_interpreter_sharing.py::test_open_command_runners_warn_and_respect_covered_prefixes",
           "see_what_claude_code_does_without_asking/test_interpreter_sharing.py::test_auto_keeps_code_warnings_unless_the_drop_is_documented",
           "see_what_claude_code_does_without_asking/test_interpreter_sharing.py::test_a_file_approval_before_or_after_a_command_approval_gives_a_full_report"))


HIJACK_HURTS_YOU = "A hijacked agent could hurt you."
