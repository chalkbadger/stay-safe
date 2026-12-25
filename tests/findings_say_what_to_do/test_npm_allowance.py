import json
import re

from tests.support import ConfigCase, agent_home, items, run_home, section, with_claude_finding_titles


SCRIPT_RISK = re.compile(r"If this rule allows an npm command that runs a project script, "
                         r"the project chooses (?:the )?code Claude Code can run without asking\.")


class NpmAllowanceTests(ConfigCase):
    def finding(self, home, project, *args, source="settings-1"):
        entry = f"{source}:permissions.allow.1"
        markdown = run_home(home, "--agent", "claude", *args, cwd=project)
        self.assertEqual((markdown.returncode, markdown.stderr), (0, ""))
        block, = [block for block in items(section(with_claude_finding_titles(markdown.stdout), "Claude Code findings"))
                  if f"· setting `{entry}`" in block]

        json_run = run_home(home, "--agent", "claude", *args, "--format", "json", cwd=project)
        self.assertEqual((json_run.returncode, json_run.stderr), (0, ""))
        risk, = [risk for risk in json.loads(json_run.stdout)["risks"]
                 if risk["entry"] == entry]
        self.assertEqual(risk["rule"], "saved_approval")
        self.assertNotIn("seed-private-argument", markdown.stdout + json_run.stdout)
        self.assertNotIn("npm test", markdown.stdout + json_run.stdout)
        return block, risk

    # Why: #786
    def test_discovered_npm_user_allowance_explains_project_scripts_without_showing_arguments(self):
        project = self.root / "project"
        project.mkdir()
        home = agent_home(self.root, claude="{}")
        settings = home / ".claude" / "settings.json"
        for rule in ("Bash(npm test)", "Bash(npm:*)", "Bash(npm --version seed-private-argument)"):
            with self.subTest(rule=rule):
                settings.write_text(json.dumps({"permissions": {"defaultMode": "default", "allow": [rule]}}),
                                    encoding="utf-8")
                block, risk = self.finding(home, project)
                self.assertIn("program: npm", risk["configured_evidence"])
                self.assertRegex(risk["explanation"], SCRIPT_RISK)
                self.assertRegex(block, SCRIPT_RISK)
                self.assertIn("Remove it to withdraw this allowance.", block)
                self.assertIn("rule 1 of `permissions.allow` in `~/.claude/settings.json`", block)

    # Why: #786, #1345
    def test_npm_script_risk_is_absent_outside_discovered_unblocked_user_npm_rules(self):
        settings = {"permissions": {"defaultMode": "default", "allow": ["Bash(npm test)"]}}
        for case in ("another program", "project only", "selected user file", "whole Bash deny"):
            with self.subTest(case=case):
                root = self.root / case
                project = root / "project"
                project.mkdir(parents=True)
                args = ()
                source = "settings-1"
                if case == "project only":
                    home = agent_home(root, claude=json.dumps({"permissions": {"defaultMode": "default"}}))
                    source = "settings-2"
                    (project / ".claude").mkdir()
                    (project / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
                else:
                    permissions = dict(settings["permissions"])
                    if case == "another program":
                        permissions["allow"] = ["Bash(git seed-private-argument)"]
                    if case == "whole Bash deny":
                        permissions["deny"] = ["Bash"]
                    home = agent_home(root, claude=json.dumps({"permissions": permissions}))
                    if case == "selected user file":
                        args = ("--config", str(home / ".claude" / "settings.json"))
                block, risk = self.finding(home, project, *args, source=source)
                self.assertNotIn("project script", block)
                self.assertNotIn("project script", risk["explanation"])
                if case == "whole Bash deny":
                    self.assertIn("A deny rule blocks all Bash commands", block)
                    self.assertIn("A deny rule blocks all Bash commands", risk["title"])
                    self.assertIn("this allow rule has no effect", risk["explanation"])
