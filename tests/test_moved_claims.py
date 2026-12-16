import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLAIMS_ON_2026_12_16 = (
    "runs_without_a_coding_agent",
    "check_every_installed_agent",
    "nothing_in_my_setup_changes",
    "overview_lists_findings_first",
    "see_every_connection_and_setting",
    "each_risk_shows_its_cause",
    "follow_rule_evidence",
    "count_top_level_settings",
    "hooks_that_keep_work_going",
    "check_workspace_settings",
    "check_credential_names",
    "check_header_credentials",
    "keep_local_settings_local",
    "check_saved_credentials",
    "deny_rules_say_what_they_block",
    "see_which_plugins_my_settings_turn_on",
    "name_a_plugin_only_when_its_id_is_safe",
    "find_where_my_plugins_are_installed",
    "use_only_this_projects_plugin_install",
    "read_only_the_cached_plugin_copy",
    "see_the_hooks_a_plugin_adds",
    "unprompted_commands_can_read_credentials",
    "see_which_project_mcp_servers_start",
    "see_the_mcp_servers_a_plugin_adds",
    "see_the_monitors_a_plugin_starts",
    "see_the_programs_a_plugin_adds",
    "auto_mode_can_stop_programs",
    "see_when_a_rules_file_cannot_parse",
    "auto_mode_can_push",
    "peer_messages_can_run_allow_rules",
    "see_what_auto_mode_setup_changed",
    "settings_pass_credentials_to_commands",
    "auto_mode_can_reach_other_hosts",
    "continue_after_usage_limit",
    "see_which_mcp_tools_run_without_asking",
    "sandbox_opens_docker_socket",
    "spot_known_worm_hooks",
    "see_when_the_sandbox_may_not_run",
    "see_when_hook_output_reaches_claude",
    "push_instructions_need_a_rule",
    "see_which_credentials_the_sandbox_blocks",
    "findings_say_what_to_do",
    "understand_inspection_limits",
    "explain_profile_settings",
    "invalid_hook_settings_say_what_to_fix",
    "fix_codex_server_settings",
    "hook_fields_follow_the_docs",
    "find_claude_saved_credentials",
    "share_without_exposing_secrets",
    "export_private_sarif",
    "anyone_can_recheck_a_report",
    "find_feedback",
    "track_codex_releases",
    "read_codex_release_review",
    "check_open_cases",
    "independent_incidents",
)


def claims():
    text = (ROOT / "contracts/claims.md").read_text(encoding="utf-8")
    found, current = {}, None
    for line in text.splitlines():
        if heading := re.fullmatch(r"## \[([^\]]+)\] .*", line):
            current = heading[1]
            found[current] = set()
        elif current and (group := re.fullmatch(r"### (.*)", line)):
            found[current].add(group[1])
    return found


def moved():
    text = (ROOT / "docs/moved-claims.md").read_text(encoding="utf-8")
    return {row[0]: (row[1], row[2]) for row in
            re.findall(r"^\| `([a-z0-9_]+)` \| \[`([a-z0-9_]+)`\]\([^)]*\) \| (.+) \|$", text, re.M)}


class MovedClaimsTests(unittest.TestCase):
    def test_every_claim_from_before_the_merge_is_current_or_listed_as_moved(self):
        current, rows = claims(), moved()
        for claim_id in CLAIMS_ON_2026_12_16:
            with self.subTest(claim_id):
                self.assertTrue(claim_id in current or claim_id in rows, claim_id)
                self.assertFalse(claim_id in current and claim_id in rows, claim_id)

    def test_each_moved_claim_names_a_current_claim_and_its_evidence_group(self):
        current, rows = claims(), moved()
        self.assertTrue(rows)
        for claim_id, (target, group) in rows.items():
            with self.subTest(claim_id):
                self.assertIn(target, current)
                self.assertIn(group, current[target])

    def test_the_readme_links_every_category_of_claims(self):
        text = (ROOT / "contracts/claims.md").read_text(encoding="utf-8")
        contents = text.split("\n## [", 1)[0]
        categories = re.findall(r"^### (.+)$", contents, re.M)
        self.assertTrue(categories)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for category in categories:
            anchor = re.sub(r"[^a-z0-9 _-]", "", category.lower()).replace(" ", "-")
            with self.subTest(category):
                self.assertIn(f"](contracts/claims.md#{anchor})", readme)


if __name__ == "__main__":
    unittest.main()
