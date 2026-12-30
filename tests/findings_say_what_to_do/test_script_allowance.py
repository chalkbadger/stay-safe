import json

from tests.project_launch_support import formatted_scan
from tests.support import ConfigCase, agent_home, run_home


SCRIPT_NOTE = "A matched command can run other programs without a new Claude Code prompt, even agents without permission prompts."


class ScriptAllowanceTests(ConfigCase):
    # Why: #1351
    def test_literal_runner_rules_explain_what_the_allowed_command_can_start(self):
        rules = ["Bash(npm test)", "Bash(npm run verify-private *)", "Bash(python3 private-file.py)",
                 "Bash(make verify-private)", "Bash(python private-file.py)", "Bash(node private-file.js)",
                 "Bash(sh private-file.sh)", "Bash(bash private-file.sh)",
                 "Bash(npm --version)", "Bash(python30 private-file.py)"]
        home = agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}))
        for output in ("json", "markdown", "sarif"):
            with self.subTest(output=output):
                run = run_home(home, "--agent", "claude", "--format", output)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                for private in ("verify-private", "private-file"):
                    self.assertNotIn(private, run.stdout)
                if output == "json":
                    risks = {item["entry"]: item for item in json.loads(run.stdout)["risks"]
                             if item["rule"] == "saved_approval"}
                    for position in range(1, 11):
                        explanation = risks[f"settings-1:permissions.allow.{position}"]["explanation"]
                        self.assertEqual(SCRIPT_NOTE in explanation, position <= 8, explanation)
                else:
                    self.assertEqual(run.stdout.count(SCRIPT_NOTE), 1 if output == "markdown" else 8)
        for report in formatted_scan(home, "claude", home):
            self.assertEqual(report.count(SCRIPT_NOTE), 8)

    # Why: #1761
    def test_grouped_interpreters_keep_the_script_warning_and_each_location(self):
        rules = ["Bash(python:*)", "Bash(node:*)", "Bash(sh:*)", "Bash(bash:*)"]
        home = agent_home(self.root, claude=json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}))
        for output in ("json", "markdown", "sarif"):
            run = run_home(home, "--agent", "claude", "--format", output)
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            self.assertEqual(run.stdout.count(SCRIPT_NOTE), 1)
            if output == "json":
                risk, = json.loads(run.stdout)["risks"]
                self.assertEqual(risk["entry"], "settings-1:permissions.allow.1")
                self.assertIn(rules[0], risk["explanation"])
                for position, rule in enumerate(rules[1:], 2):
                    self.assertIn(f"`{rule}` at `settings-1:permissions.allow.{position}`", risk["explanation"])
        for report in formatted_scan(home, "claude", home):
            self.assertEqual(report.count(SCRIPT_NOTE), 1)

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

    # Why: #1560
    def test_project_runner_consequence_follows_remaining_unblocked_approvals(self):
        home = agent_home(self.root, claude="{}")
        project = self.root / "project"
        settings = project / ".claude/settings.json"
        settings.parent.mkdir(parents=True)
        rules = ["Bash(npm test)", "Bash(make verify)", "Bash(npm install)"]
        other = ["Bash(git status)"]
        for allow, deny, copies in (
            (other + rules[:2], [], 1), (other + rules, [], 1), (other + rules[2:], [], 1), (other, [], 0),
            (rules, [], 1), (rules[1:], [], 1), (rules[2:], [], 1), ([], [], 0), (rules, ["Bash"], 0),
        ):
            permissions = {"defaultMode": "default", "allow": allow, "deny": deny}
            settings.write_text(json.dumps({"permissions": permissions}), encoding="utf-8")
            with self.subTest(allow=allow, deny=deny):
                run = run_home(home, "--agent", "claude", "--format", "markdown", cwd=project)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                self.assertEqual(run.stdout.count(SCRIPT_NOTE), copies)
                self.assertEqual("A deny rule blocks" in run.stdout, bool(deny))
                self.assertEqual(run.stdout.count("· setting `settings-2:permissions.allow."), len(allow))
                if not deny:
                    self.assertEqual(run.stdout.count("Remove it to withdraw this allowance."), 1 if allow else 0)
                    for index in range(1, len(allow) + 1):
                        self.assertIn(f"*Change it:* rule {index} of `permissions.allow` in `.claude/settings.json`",
                                      run.stdout)
