import json

from tests.project_launch_support import formatted_scan
from tests.support import ConfigCase, agent_home, run_home


SCRIPT_NOTE = "A matched command can start another program, including an agent with its checks off, without a separate Claude Code prompt."


class ScriptAllowanceTests(ConfigCase):
    # Why: #1351
    def test_literal_runner_rules_explain_what_the_allowed_command_can_start(self):
        rules = ["Bash(npm test)", "Bash(npm run verify-private *)", "Bash(python3 private-file.py)",
                 "Bash(make verify-private)", "Bash(python:*)", "Bash(node:*)", "Bash(sh:*)", "Bash(bash:*)",
                 "Bash(npm --version)", "Bash(python30 private-file.py)"]
        home = agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}))
        for output in ("json", "markdown", "sarif"):
            with self.subTest(output=output):
                run = run_home(home, "--agent", "claude", "--format", output)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                for private in ("verify-private", "private-file.py"):
                    self.assertNotIn(private, run.stdout)
                if output == "json":
                    risks = {item["entry"]: item for item in json.loads(run.stdout)["risks"]
                             if item["rule"] == "saved_approval"}
                    for position in range(1, 11):
                        explanation = risks[f"settings-1:permissions.allow.{position}"]["explanation"]
                        self.assertEqual(SCRIPT_NOTE in explanation, position <= 8, explanation)
                else:
                    self.assertEqual(run.stdout.count(SCRIPT_NOTE), 8)
        for report in formatted_scan(home, "claude", home):
            self.assertEqual(report.count(SCRIPT_NOTE), 8)

    # Why: #1465
    def test_npm_install_consequence_and_rule_repair_without_a_launch(self):
        home = agent_home(self.root, claude="{}")
        for allow in (["Bash(npm install)"], []):
            permissions = {"defaultMode": "default", "allow": allow}
            (home / ".claude/settings.json").write_text(json.dumps({"permissions": permissions}), encoding="utf-8")
            for output in ("markdown", "json"):
                with self.subTest(output=output, allow=allow):
                    run = run_home(home, "--agent", "claude", "--format", output)
                    self.assertEqual((run.returncode, run.stderr), (0, ""))
                    self.assertEqual(run.stdout.count(SCRIPT_NOTE), len(allow))
                    self.assertEqual("saved_approval" in run.stdout, bool(allow))
                    self.assertNotIn("project_checks_off_launch", run.stdout)
                    if allow and output == "markdown":
                        self.assertIn("Remove it to withdraw this allowance.", run.stdout)
                        self.assertIn("rule 1 of `permissions.allow` in `~/.claude/settings.json`", run.stdout)
