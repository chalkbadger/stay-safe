import ast
from pathlib import Path
import unittest

from stay_safe.rules import RULES


SOURCE = Path(__file__).resolve().parents[1] / "stay_safe" / "rules.py"

# The rules still defined in stay_safe/rules.py, under the claim each one will move to (#1513).
# Delete a rule here in the pull request that moves it.
RULES_TO_MOVE = {
    "1. What my agent does without asking": (
        "auto_mode_pushes", "auto_mode_deletes", "auto_mode_plugin_installs", "accept_edits",
        "commands_without_prompts", "codex_ai_approval_reviewer", "claude_startup_permission_flag",
        "claude_background_bypass", "global_instructions_writable", "unenforced_push_instruction",
        "unenforced_commit_instruction", "unenforced_pr_approval_instruction",
        "unenforced_confirmation_instruction", "unenforced_database_instruction", "unenforced_env_instruction",
        "unenforced_edit_instruction", "unenforced_delete_instruction", "unenforced_network_instruction",
    ),
    "3. What my saved approvals still allow": ("saved_approval", "file_grant"),
    "4. What a skill can do while in use": ("forked_skill_hooks",),
    "6. What the sandbox stops": (
        "unsandboxed_reads", "unsandboxed_processes", "read_tool_env", "auto_mode_sandbox_hosts",
        "sandbox_docker_socket", "sandbox_unix_socket", "sandbox_allowed_domains", "sandbox_shell_prefix",
        "sandbox_excluded_commands", "sandbox_broad_writes", "sandbox_fallback", "unrestricted_filesystem",
        "legacy_sandbox_credential_reads", "profile_credential_reads", "workspace_write_without_prompts",
        "writable_project_settings", "network_access", "selected_file_disclosure", "other_project_reads",
    ),
    "7. What one request can set off": ("auto_mode_peer_messages",),
    "8. What a project can run or tell my agent": (
        "parent_instruction_file", "external_instruction_import", "hidden_instruction_text",
        "unreviewed_program_instruction", "project_checks_off_launch", "model_response_shell",
        "project_auto_memory_directory", "known_worm_hook", "configured_program", "broad_workspace_trust",
    ),
    "9. Which secrets commands can see": (
        "environment_credentials", "environment_inheritance", "inline_bearer_token",
    ),
    "10. What connected tools can do": (
        "approved_mcp_tools", "automatic_tools", "destructive_tools", "self_described_tools",
        "kubernetes_mcp_kubeconfig", "mcp_read_only_warning", "mcp_package_advisory", "startup_connection",
        "computer_use",
    ),
    "No claim yet": (
        "writable_managed_settings", "user_writable_managed_settings", "legacy_windows_managed_settings",
        "model_gateway", "claude_code_release_advisory",
    ),
}


def defined_rules(source):
    return [node.args[0].value for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Rule"]


class RulesToMoveTests(unittest.TestCase):
    # Why: #1513
    def test_list_matches_the_rules_still_in_the_shared_file(self):
        defined = defined_rules(SOURCE.read_text(encoding="utf-8"))
        listed = [rule for rules in RULES_TO_MOVE.values() for rule in rules]
        self.assertEqual(len(listed), len(set(listed)), "A rule is listed under two claims.")
        self.assertEqual(sorted(set(listed) - set(defined)), [],
                         "These rules have left stay_safe/rules.py. Delete them from RULES_TO_MOVE.")
        self.assertEqual(sorted(set(defined) - set(listed)), [],
                         "RULES_TO_MOVE should only shrink. Put a new rule in its claim's module. Before any claim "
                         "has moved, list the rule here under its claim.")

    # Why: #1513
    def test_every_rule_the_report_uses_is_found_in_the_source(self):
        defined = defined_rules(SOURCE.read_text(encoding="utf-8"))
        self.assertLessEqual(set(defined), {rule.id for rule in RULES})
        self.assertEqual(len(defined), len(set(defined)))


if __name__ == "__main__":
    unittest.main()
