import re

from . import Claim, Rule


SOURCE = "stay_safe/claims/secrets.py"


CREDENTIAL_SERVICES = {
    "ANTHROPIC_API_KEY": "Anthropic",
    "ANTHROPIC_AUTH_TOKEN": "Anthropic",
    "GH_TOKEN": "GitHub",
    "GITHUB_TOKEN": "GitHub",
    "OPENAI_API_KEY": "OpenAI",
    "GEMINI_API_KEY": "Gemini API",
    "GOOGLE_API_KEY": "Gemini API",
    "AWS_SECRET_ACCESS_KEY": "AWS",
}
ENV_CREDENTIALS = {*CREDENTIAL_SERVICES, "DATABASE_URL"}


CREDENTIALS = Rule("environment_credentials",
                   "Claude Code settings store a credential in plain text under env.",
                   ("I36", "I23"), source=SOURCE)
INHERITANCE = Rule("environment_inheritance",
                   "The selected configuration starts shell command environments from the parent process environment, "
                   "apart from a few Codex launch variables. "
                   "Inherited credentials could be misused, even with automatic name filtering enabled.",
                   ("I23",), source=SOURCE)
BEARER_TOKEN = Rule("inline_bearer_token",
                    "Sharing this file would share the configured bearer token. Anyone who gets a working token can use "
                    "the access it grants.",
                    ("I7",), source=SOURCE)


STORED_BY_CLAUDE = Claim(
    what_we_claim="Claude can expose {names} by reading this settings file, where `env` stores {them} in plain text.",
    what_we_look_for="A name in ENV_CREDENTIALS, in any letter case, under `env` in a Claude Code settings file. "
                     "Only names are read, so a placeholder value also counts.",
    why_we_believe_it="The name is in the file. Incident I30 and anthropics/claude-code#120385 describe agents exposing "
                      "credentials by reading local files.",
    when_false_or_uncertain="The subprocess scrub doesn't change this claim, because the file still holds the value. "
                            "Names outside ENV_CREDENTIALS give no finding. claude.py checks a few of them for other "
                            "reasons, such as gateway addresses, and the rest give a Not checked item.",
    tests=("see_where_commands_reach_credentials/test_env_credentials.py::test_env_storage_warning_and_advice_in_shareable_reports",
           "see_where_commands_reach_credentials/test_env_credentials.py::test_my_story_moving_the_key_out_clears_the_warning",
           "see_where_commands_reach_credentials/test_env_credentials.py::test_credential_names_in_another_case_warn_by_the_name_as_written",
           "see_where_commands_reach_credentials/test_env_credentials.py::test_only_recognized_names_give_the_finding_and_take_env_off_not_checked",
           "see_where_commands_reach_credentials/test_env_credentials.py::test_other_names_get_their_own_env_item_that_names_none_of_them"))


PASSED_TO_SUBPROCESSES_BY_CLAUDE = Claim(
    what_we_claim="Every command Claude runs, and every program it starts, gets {names} from `env`, so Claude can use or "
                  "print {them} without asking.",
    what_we_look_for="The same names, and whether the same `env` sets ENV_SCRUB to exactly \"1\". "
                     "reaches_programs answers for each name. The `psql` decision in claude_decisions.py and the "
                     "project-script note in claude_report.py use the same answer.",
    why_we_believe_it="Documented by Claude Code, linked from the `env` row of harnesses/claude-code.md: [env setting] says "
                      "programs get these variables, and [Scrub table] lists what the scrub removes (SCRUB_REMOVES) and "
                      "leaves (SCRUB_KEEPS). Incident I36 describes an agent using a paid key from its environment.",
    when_false_or_uncertain="False for a name in SCRUB_REMOVES when the scrub is on. Uncertain for any other name outside "
                            "SCRUB_KEEPS when the scrub is on, including a listed name in another letter case. "
                            "Conditional when Claude Code may not load the file. The docs say a project file's `env` "
                            "applies after you trust the folder, or in a `-p` run; the finding doesn't say so. "
                            "Other settings files, managed settings and the shell can also set variables, and this claim "
                            "covers one file.",
    tests=("see_where_commands_reach_credentials/test_env_credentials.py::test_scrubbed_keys_are_not_reported_as_reaching_commands",
           "see_where_commands_reach_credentials/test_env_credentials.py::test_scrub_on_says_what_it_removes_and_leaves",
           "see_where_commands_reach_credentials/test_env_credentials.py::test_github_tokens_reach_commands_with_the_scrub_on_or_off",
           "see_where_commands_reach_credentials/test_env_credentials.py::test_with_the_scrub_on_anthropic_api_key_is_removed_from_subprocesses",
           "see_where_commands_reach_credentials/test_env_credentials.py::test_with_the_scrub_on_aws_secret_access_key_is_removed_from_subprocesses",
           "see_where_commands_reach_credentials/test_env_credentials.py::test_with_the_scrub_on_gemini_names_are_removed_only_when_recognized",
           "see_where_commands_reach_credentials/test_env_credentials.py::test_scrub_removes_anthropic_auth_token_only_when_recognized",
           "see_where_commands_reach_credentials/test_env_credentials.py::test_the_scrub_classifies_names_and_its_switch_by_exact_spelling",
           "see_where_commands_reach_credentials/test_env_credentials.py::test_env_storage_warning_survives_when_command_inheritance_is_uncertain",
           "see_where_commands_reach_credentials/test_database_client.py::test_scrub_leaves_storage_visible_without_claiming_inheritance",
           "see_where_commands_reach_credentials/test_database_client.py::test_a_project_override_changes_which_address_commands_could_receive",
           "see_model_shell_calls/test_sources.py::test_configured_key_context_names_environment_access_once_without_values",
           "see_model_shell_calls/test_sources.py::test_credential_note_requires_a_finding_and_unscrubbed_model_key"))


ENV_SCRUB = "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB"
SCRUB_KEEPS = {"GH_TOKEN", "GITHUB_TOKEN"}
SCRUB_REMOVES = {"ANTHROPIC_API_KEY", "AWS_SECRET_ACCESS_KEY"}


def reaches_programs(name, scrub):
    if not scrub or name in SCRUB_KEEPS:
        return True
    return False if name in SCRUB_REMOVES else None


def claude_credentials(env):
    return sorted(name for name in env if name.upper() in ENV_CREDENTIALS), env.get(ENV_SCRUB) == "1"


def claude_message(names, scrub, may_not_load):
    def listed(names):
        *first, last = [f"`{name}`" for name in names]
        return f"{', '.join(first)} and {last}" if first else last

    def pronoun(names):
        return "it" if len(names) == 1 else "them"

    stored = STORED_BY_CLAUDE.what_we_claim.format(names=listed(names), them=pronoun(names))
    kept, removed, uncertain = ([name for name in names if reaches_programs(name, scrub) is answer]
                                for answer in (True, False, None))
    passed = ""
    if scrub:
        passed = (f"`{ENV_SCRUB}` is on in this `env`. It removes credentials it recognizes by name or by the "
                  "shape of their value from Bash commands, hooks and stdio MCP servers, and leaves GitHub tokens "
                  "and proxy settings in place.")
        if removed:
            passed += f" It removes {listed(removed)} from those subprocesses."
        if kept:
            passed += f" It leaves {listed(kept)} in place, so commands still get {pronoun(kept)}."
        if uncertain:
            passed += f" It removes {listed(uncertain)} only when it recognizes {pronoun(uncertain)}."
    elif kept:
        passed = PASSED_TO_SUBPROCESSES_BY_CLAUDE.what_we_claim.format(names=listed(kept), them=pronoun(kept))
    if passed and may_not_load:
        passed = f"If Claude Code loads this file, {passed[0].lower()}{passed[1:]}"
    supply = "it" if len(names) == 1 else "each credential"
    return (f"{stored} {passed}".rstrip(),
            f"Remove {listed(names)} from `env`. Supply {supply} only to the program that needs it.")


def claude_change(path):
    return (f"*Change it:* Edit `env` in {path}. Keep the entries you still need.",
            f"*Check:* Look at the names under `env` in {path}. Other settings files, managed settings and your "
            "shell can also set variables; this finding covers only this file.")


INHERITED_BY_CODEX_COMMANDS = Claim(
    what_we_claim="By default, Codex passes environment variables to the commands it runs.",
    what_we_look_for="`shell_environment_policy.inherit` in a Codex config file. \"all\" gives the finding, and so does "
                     "leaving it out, except in a project file, where the effective value is unknown.",
    why_we_believe_it="Read in Codex's source code, linked from the `shell_environment_policy` rows of harnesses/codex.md: "
                      "[shell-environment-input] for the default and [shell-environment] for each value. "
                      "Incident I23 describes an agent using a database URL it could read.",
    when_false_or_uncertain="False for \"core\" and \"none\". An invalid `inherit` or `ignore_default_excludes` gives a "
                            "Not checked item and no finding, even beside `inherit = \"all\"`. The other policy fields "
                            "can add or filter variables, so they give a Not checked item. The report doesn't look at which variables exist; `--check-env` does. "
                            "A Codex helper can keep an earlier environment until it restarts.",
    tests=("see_where_commands_reach_credentials/test_codex_environment_risks.py::test_absent_empty_partial_and_explicit_policies_identify_each_setting",
           "see_where_commands_reach_credentials/test_codex_environment_risks.py::test_only_full_inheritance_matches_regardless_of_name_filtering",
           "see_where_commands_reach_credentials/test_codex_environment_risks.py::test_invalid_fields_are_gaps_without_fabricated_defaults",
           "see_where_commands_reach_credentials/test_codex_environment_risks.py::test_extra_fields_preserve_the_starting_policy_and_leave_the_final_environment_unknown",
           "see_where_commands_reach_credentials/test_codex_environment_risks.py::test_set_can_pass_values_even_with_core_but_filters_remain_unchecked",
           "see_where_commands_reach_credentials/test_codex_environment_risks.py::test_daemon_restart_stays_in_the_inheritance_check",
           "see_where_commands_reach_credentials/test_codex_project_inheritance.py::test_selected_project_warns_about_its_server_and_only_explicit_all_inheritance"))


DEFAULT_INHERIT = "all"


def codex_commands_inherit(inherit):
    return inherit == "all"


INHERITED_BY_SETTING = "Your config tells Codex to pass environment variables to the commands it runs."
ENVIRONMENT_CHECK = ("To see which common API key or token names a command receives, rerun your stay-safe command with "
                     "only `--check-env` in the Codex session you want to check. A run in another terminal checks only "
                     "that command.")
ENV_SCOPE = "Other fields in this policy can change which variables reach commands. Stay-safe doesn't read those fields."
ENV_SET = ('Commands Codex runs can receive the values under [shell_environment_policy.set], '
           'even with inherit = "core".')
ENV_FILTER = "Keep logins out of it. The include_only filter can remove values."
ENV_GAP = ("stay-safe doesn't read the other fields under [shell_environment_policy], so it can't tell "
           "which variables commands receive.")


HELD_IN_CODEX_HEADERS = Claim(
    what_we_claim="Sharing this file would also share the {tokens} configured for `{server}`.",
    what_we_look_for="With `--check-header-credentials`, an `Authorization` entry with a value matching BEARER in "
                     "`http_headers` of an HTTP server that is turned on.",
    why_we_believe_it="The token is in the file. Codex's source code, linked as [mcp-inline-fields] in harnesses/codex.md, "
                      "takes header values literally. Incident I7 describes an agent using an API token it found.",
    when_false_or_uncertain="Without the option, the headers give a Not checked item. `Accept: application/json` needs no "
                            "review; any other header is listed because stay-safe can't tell whether it holds a credential. "
                            "The Codex reader's `mcp` method decides which servers get the check. It skips one that is "
                            "turned off or runs a command, and some with invalid settings. Moving a token doesn't revoke it or erase earlier copies.",
    tests=("see_where_commands_reach_credentials/test_headers.py::test_default_warning_offers_the_local_check",
           "see_where_commands_reach_credentials/test_headers.py::test_only_authorization_with_a_complete_bearer_value_is_a_finding",
           "see_where_commands_reach_credentials/test_headers.py::test_only_the_known_accept_value_clears_review",
           "see_where_commands_reach_credentials/test_headers.py::test_opt_in_keeps_disabled_servers_and_stdio_outside_the_header_check",
           "see_where_commands_reach_credentials/test_headers.py::test_case_variant_bearers_identify_every_entry_to_remove",
           "see_where_commands_reach_credentials/test_keep_or_change.py::test_moving_a_bearer_token_protects_future_copies_without_revoking_it"))


BEARER = re.compile(r"Bearer +[a-zA-Z0-9._~+/-]+=*", re.ASCII | re.IGNORECASE)
HEADER_CHECK_HINT = "Run the same command with --check-header-credentials to check these entries on your computer."
INLINE_HTTP_HEADERS = "{label}.http_headers contains inline values. " + HEADER_CHECK_HINT
HEADER_REVIEW = "Before sharing this file, check entry {position} under {label}."
HEADER_REASON = "If the service gave you that value as a password or API key, someone with the file could use it."
HEADER_ACTION = ("Move that credential to an environment variable and use env_http_headers to point the same header "
                 "to that variable. If it only sets a preference, such as language or response format, leave it as it is.")
UNKNOWN_HEADER = " ".join((HEADER_REVIEW, HEADER_REASON, HEADER_ACTION))


def sort_headers(headers):
    bearer, unknown = [], []
    for position, (key, value) in enumerate(headers.items(), 1):
        if key.lower() == "authorization" and BEARER.fullmatch(value):
            bearer.append(position)
        elif key.lower() != "accept" or value != "application/json":
            unknown.append(position)
    return bearer, unknown


def bearer_finding(table, server, entries):
    tokens = "bearer token" if len(entries) == 1 else "bearer tokens"
    remove = f"Remove the `Authorization` entry ({entries[0]})"
    move = "Put the token text after `Bearer `"
    revoke = "Revoke the old token with the service and use a replacement."
    if len(entries) > 1:
        remove = f"Remove all the listed bearer entries ({', '.join(entries)})"
        move = "Choose the token you intend to use and put its text after `Bearer `"
        revoke = "Revoke each exposed token with the service and use a replacement."
    return (HELD_IN_CODEX_HEADERS.what_we_claim.format(tokens=tokens, server=server),
            "Anyone who gets a working token can use the access it grants.",
            "An agent found an API token and used its access to delete production data.",
            f"*What to do:* {move} in an environment variable such as `EXAMPLE_TOKEN`. "
            f'{remove} and set `bearer_token_env_var = "EXAMPLE_TOKEN"` under `[{table}]`. '
            "Future copies of this file will contain only the variable name for bearer authentication.\n\n"
            f"**Already shared it?** Moving this value does not revoke the token or erase earlier copies. {revoke}")


FINDINGS = {
    CREDENTIALS.id: {
        "how": "A user reported that Claude ran about 192 paid image calls with a Gemini key it found in its "
               "commands' environment, without asking. A user reported that an agent that could read a production "
               "database URL dropped all 22 production tables with a migration command."},
    INHERITANCE.id: {
        "headline": INHERITED_BY_CODEX_COMMANDS.what_we_claim,
        "why": "For example, a command that receives `GITHUB_TOKEN` can read code from private repositories "
               "the token has permission to read.",
        "how": "A user reported that an agent that could read a production database URL dropped all 22 production "
               "tables with a migration command."},
}
ADVICE = {
    (INHERITANCE.id, "shell_environment_policy", 1): {
        "what": "Keep inherited variables when commands need them, for example to authenticate. Set `inherit = \"core\"` "
                "(commands get only core variables, such as `HOME` and `PATH`, plus any you "
                "list under `set`). Stricter: `inherit = \"none\"` (no inherited variables).",
        "where": "under `[shell_environment_policy]` (inside its `{{ }}` if it's on one line)",
        "ask": "Edit {file} to set `inherit = \"core\"` under `[shell_environment_policy]`",
        "check": ENVIRONMENT_CHECK + " Codex can keep a helper running after you close it. After you remove a token or "
                 "change this setting, run `codex app-server daemon restart`."},
}
GAPS = {
    ENV_GAP: (
        "**Not checked: other fields under `[shell_environment_policy]`.** " + ENV_SCOPE,
        "Review the other fields under `[shell_environment_policy]`, including any filters or added variables."),
    INLINE_HTTP_HEADERS: (
        "**Not checked: inline values in `{label}.http_headers`.** stay-safe did not check these entries for credentials.",
        HEADER_CHECK_HINT.replace("--check-header-credentials", "`--check-header-credentials`")),
    UNKNOWN_HEADER: (
        "**" + HEADER_REVIEW.replace("{label}", "`{label}`") + "** " + HEADER_REASON,
        HEADER_ACTION.replace("env_http_headers", "`env_http_headers`")),
}
FIRST_SCREEN = {INHERITANCE.id: ("Read tokens your terminal passes to commands", 'set inherit = "core"')}
OVERVIEW_LABELS = {INHERITANCE.id: "Inherited environment variables"}
CHANGE_LABELS = {INHERITANCE.id: "Limit inherited environment variables"}
