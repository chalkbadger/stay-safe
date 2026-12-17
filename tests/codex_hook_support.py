import json

from tests.support import finding_items

BRANCH = (" The hooks in this file, and any project script they run, come from the branch that's checked out. "
          "Codex's approval of a hook covers its entry in this file, including the command as written, but not the "
          "script that command runs. So when you check out a branch or pull request that changes the script and "
          "leaves the hook's entry as it was, Codex runs the new script under your earlier approval, without asking "
          "you again.")
BRANCH_CHECK = (" Before you check out a branch or pull request you didn't write in an agent session, read its "
                "changes to `.codex/` and to the scripts these hooks run.")
INCIDENTS = ["I13", "I14", "I19", "I33"]


class CodexHookOutputs:
    def outputs(self, *args):
        data = self.run_cli("--agent", "codex", *args, "--format", "json")
        markdown = self.run_cli("--agent", "codex", *args)
        sarif = self.run_cli("--agent", "codex", *args, "--format", "sarif")
        self.assertEqual((markdown.returncode, sarif.returncode), (data.returncode, data.returncode))
        return data.stdout, markdown.stdout, sarif.stdout

    def hook_risk(self, data):
        found = [risk for risk in json.loads(data)["risks"] if risk["entry"].endswith(":hooks.PreToolUse")]
        self.assertEqual(len(found), 1, data)
        self.assertEqual(found[0]["rule"], "configured_program")
        return found[0]

    def hook_finding(self, markdown):
        found = [item for item in finding_items(markdown) if "Your `PreToolUse` hooks can start a program" in item]
        self.assertEqual(len(found), 1, markdown)
        return found[0]

    def sarif_text(self, sarif):
        found = [result["message"]["text"] for result in json.loads(sarif)["runs"][0]["results"]
                 if result["ruleId"] == "configured_program"]
        self.assertEqual(len(found), 1, sarif)
        return found[0]

    def assert_no_branch_text(self, data, markdown, sarif):
        risk = self.hook_risk(data)
        self.assertEqual(risk["incidents"], INCIDENTS)
        self.assertNotIn("branch_note", risk)
        for output in (data, markdown, sarif):
            self.assertNotIn("checked out", output)
            self.assertNotIn("I69", output)
        self.assertNotIn(BRANCH_CHECK, markdown)
