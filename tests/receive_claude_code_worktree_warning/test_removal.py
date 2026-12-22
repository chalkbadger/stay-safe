import json

from tests.claude_plugin_support import handler, run_hook
from tests.support import ConfigCase


class RemovalTests(ConfigCase):
    def test_direct_worktree_removal_asks_without_approving_or_rewriting(self):
        hook = handler(self, "PreToolUse", "Bash")
        # https://code.claude.com/docs/en/hooks.md#bash-if-matching
        self.assertEqual(hook["if"], "Bash(git worktree remove *)")
        self.assertEqual(hook["onFailure"], "block")
        self.assertGreater(hook["timeout"], 0)
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": "/private/project",
                   "tool_input": {"command": "git worktree remove '../private target'"}}
        run = run_hook(hook, payload, self.root)
        self.assertEqual(run.returncode, 0)
        self.assertEqual(run.stderr, "")
        output = json.loads(run.stdout)
        self.assertEqual(set(output), {"hookSpecificOutput"})
        decision = output["hookSpecificOutput"]
        self.assertEqual(set(decision), {"hookEventName", "permissionDecision", "permissionDecisionReason"})
        self.assertEqual(decision["hookEventName"], "PreToolUse")
        self.assertEqual(decision["permissionDecision"], "ask")
        self.assertIn("ignored files", decision["permissionDecisionReason"])
        self.assertIn("https://github.com/chalkbadger/stay-safe/blob/main/incidents/worktree-cb7c90.md",
                      decision["permissionDecisionReason"])
        self.assertNotIn("private", run.stdout)

    def test_listing_and_nondirect_input_get_no_added_decision(self):
        hook = handler(self, "PreToolUse", "Bash")
        for command in ("git worktree list", "echo $(date)", "sh cleanup.sh"):
            with self.subTest(command=command):
                payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}
                run = run_hook(hook, payload, self.root)
                self.assertEqual((run.returncode, run.stdout, run.stderr), (0, "", ""))
