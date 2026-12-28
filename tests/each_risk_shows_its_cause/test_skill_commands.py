import json

from tests.skill_command_support import SkillCase
from tests.support import run_home


class SkillCommands(SkillCase):
    # Why: #1592
    def test_quoted_command_names_the_skill_line_and_approval_once(self):
        self.configure(allow=["Bash(git status)", "Bash(printf:*)", "Bash(printf *)", "Bash(curl *)"])
        self.skill.write_text("---\nname: demo\n---\n" + "`` !`printf fixture` ``\n" * 30, encoding="utf-8")
        matched = self.reports()
        self.skill.write_text("Ordinary text.", encoding="utf-8")
        clean = self.reports()
        self.skill.write_text("!`echo fixture`", encoding="utf-8")
        unmatched = self.reports()
        for key, output in matched.items():
            with self.subTest(report=key):
                self.assertEqual(len(unmatched[key]), len(clean[key]))
                self.assertNotIn("skill-656c8c", unmatched[key])
                self.assertLessEqual(len(output) - len(clean[key]), 700)
                for phrase in (".claude/skills/demo/SKILL.md:4", "~/.claude/settings.json", "Bash allow rule 2",
                               "29 more", "without asking", "when the skill loads", "Remove or reword", "skill-656c8c"):
                    self.assertIn(phrase, output)
                self.assertEqual(output.count("Remove or reword"), 1)
                if key[1] != "sarif":
                    self.assertIn("incidents/skill-656c8c.md", output)

    # Why: #1592
    def test_examples_and_bash_patterns_in_a_personal_skill(self):
        config = self.root / "private-config"
        skill = config / "skills" / "personal" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        settings = self.project / ".claude" / "settings.json"
        for rule, text, line in (("printf fixture", "> !`printf fixture`", 1),
                                 ("printf *ure", "<!-- !`printf fixture` -->", 1),
                                 ("printf *", "```md\n!`printf fixture`\n```", 2),
                                 ("*", "!`printf fixture`", 1)):
            with self.subTest(rule=rule):
                settings.write_text(json.dumps({"permissions": {"allow": [f"Bash({rule})"]}}), encoding="utf-8")
                skill.write_text(text, encoding="utf-8")
                output = self.reports(CLAUDE_CONFIG_DIR=str(config))[1, "markdown"]
                self.assertIn(f"$CLAUDE_CONFIG_DIR/skills/personal/SKILL.md:{line}", output)
                self.assertIn(".claude/settings.json", output)
                self.assertIn("Bash allow rule 1", output)

    # Why: #1592
    def test_competing_rules_and_selected_settings(self):
        self.configure(allow=["Bash(printf *)"])
        self.skill.write_text("!`printf fixture`", encoding="utf-8")
        settings = self.project / ".claude" / "settings.json"
        for key, rule, expected in (("ask", "Bash(printf fixture)", False), ("deny", "Bash(printf:*)", False),
                                    ("ask", "Bash", False), ("deny", "Bash(*xture)", False),
                                    ("ask", "Bash(printf other)", True)):
            settings.write_text(json.dumps({"permissions": {key: [rule]}}), encoding="utf-8")
            self.assertEqual("skill-656c8c" in self.reports()[1, "json"], expected, rule)
        run = run_home(self.home, "--agent", "claude", "--config", str(self.settings), cwd=self.project)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("permissions.allow", run.stdout)
        self.assertNotIn("skill-656c8c", run.stdout)
