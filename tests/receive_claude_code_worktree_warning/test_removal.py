import json

from tests.claude_plugin_support import handler, run_hook
from tests.support import ConfigCase


class RemovalTests(ConfigCase):
    def test_direct_worktree_removal_asks_without_approving_or_rewriting(self):
        hook = handler(self, "PreToolUse", "Bash", "Bash(git worktree remove *)")
        self.assertEqual(hook["if"], "Bash(git worktree remove *)")
        self.assertEqual(hook["onFailure"], "block")
        self.assertGreater(hook["timeout"], 0)
        for command in (
            "git worktree remove '../private target'",
            "git worktree list & git worktree remove '../private target'",
            "cd /repo && git worktree remove '../private target'",
            "git worktree list || git worktree remove '../private target'",
            "git worktree list; git worktree remove '../private target'",
            "printf '%s' ok |& git worktree remove '../private target'",
            "printf '%s' ok | git worktree remove '../private target'",
            "git worktree list\ngit worktree remove '../private target'",
            """printf '%s' "a && b"; git worktree remove '../private target'""",
        ):
            with self.subTest(command=command):
                payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": "/private/project",
                           "tool_input": {"command": command}}
                run = run_hook(hook, payload, self.root)
                self.assertEqual(run.returncode, 0)
                self.assertEqual(run.stderr, "")
                self.assertTrue(run.stdout, "The hook returned no confirmation")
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
        hook = handler(self, "PreToolUse", "Bash", "Bash(git worktree remove *)")
        for command in (
            "git worktree list",
            "echo $(date)",
            "sh cleanup.sh",
            "echo 'word; git worktree remove ../worktree'",
            'echo "word && git worktree remove ../worktree"',
            r"echo text\; git worktree remove ../worktree",
            "echo $(printf 'ok'; git worktree remove ../worktree)",
            "echo `printf ok; git worktree remove ../worktree`",
            "echo text # ; git worktree remove ../worktree",
            "echo >| git worktree remove ../worktree",
            "echo 'word & git worktree remove ../worktree'",
            r"echo word\& git worktree remove ../worktree",
            "echo 2>& git worktree remove ../worktree",
            "read <& git worktree remove ../worktree",
            "echo &> git worktree remove ../worktree",
            "echo &>> git worktree remove ../worktree",
        ):
            with self.subTest(command=command):
                payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}
                run = run_hook(hook, payload, self.root)
                self.assertEqual((run.returncode, run.stdout, run.stderr), (0, "", ""))
