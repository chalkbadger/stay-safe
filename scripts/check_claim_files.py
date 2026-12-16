"""Keep new claims out of contracts/claims.md, one claim per separate file (#791).

Parallel PRs that append to one shared spot in claims.md conflict with each other.
Each new claim goes in contracts/<claim_id>.md instead.
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SHARED = "claims.md"
CLAIM = re.compile(r"^## \[([^\]]*)\]", re.M)
# The claims claims.md held when separate files began. Remove an ID here when its
# claim is removed; never add one.
SHARED_CLAIMS = frozenset({
    "anyone_can_recheck_a_report",
    "auto_mode_can_push",
    "auto_mode_can_reach_other_hosts",
    "auto_mode_can_stop_programs",
    "check_credential_names",
    "check_every_installed_agent",
    "check_header_credentials",
    "check_open_cases",
    "check_saved_credentials",
    "check_workspace_settings",
    "continue_after_usage_limit",
    "count_top_level_settings",
    "deny_rules_say_what_they_block",
    "each_risk_shows_its_cause",
    "explain_profile_settings",
    "export_private_sarif",
    "find_claude_saved_credentials",
    "find_feedback",
    "find_where_my_plugins_are_installed",
    "findings_say_what_to_do",
    "fix_codex_server_settings",
    "follow_rule_evidence",
    "hook_fields_follow_the_docs",
    "hooks_that_keep_work_going",
    "independent_incidents",
    "invalid_hook_settings_say_what_to_fix",
    "keep_local_settings_local",
    "name_a_plugin_only_when_its_id_is_safe",
    "nothing_in_my_setup_changes",
    "overview_lists_findings_first",
    "peer_messages_can_run_allow_rules",
    "read_codex_release_review",
    "read_only_the_cached_plugin_copy",
    "runs_without_a_coding_agent",
    "see_every_connection_and_setting",
    "see_the_hooks_a_plugin_adds",
    "see_the_mcp_servers_a_plugin_adds",
    "see_the_monitors_a_plugin_starts",
    "see_the_programs_a_plugin_adds",
    "see_what_auto_mode_setup_changed",
    "see_when_a_rules_file_cannot_parse",
    "see_which_mcp_tools_run_without_asking",
    "see_which_plugins_my_settings_turn_on",
    "see_which_project_mcp_servers_start",
    "settings_pass_credentials_to_commands",
    "share_without_exposing_secrets",
    "track_codex_releases",
    "understand_inspection_limits",
    "unprompted_commands_can_read_credentials",
    "use_only_this_projects_plugin_install",
})


def problems(contracts):
    found = []
    for path in sorted(Path(contracts).glob("*.md")):
        ids = CLAIM.findall(path.read_text(encoding="utf-8"))
        if path.name == SHARED:
            found += [f"contracts/{SHARED}: put the new claim [{claim}] in contracts/{claim}.md"
                      for claim in ids if claim not in SHARED_CLAIMS]
        elif ids != [path.stem]:
            found.append(f"contracts/{path.name}: hold exactly one claim, [{path.stem}]; found "
                         + (", ".join(f"[{claim}]" for claim in ids) or "none"))
    return found


def main():
    found = problems(ROOT / "contracts")
    for problem in found:
        print(problem, file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
