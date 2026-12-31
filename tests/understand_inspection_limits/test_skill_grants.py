from tests.skill_command_support import SkillCase
from tests.support import run_home


class SkillGrants(SkillCase):
    # Why: #466
    def test_unknown_grant_or_unreadable_skill_prevents_a_clean_scan(self):
        self.configure(defaultMode="default")
        for value in ("{Bash: private-value}", "Bash(private-value", "\n  - [private-value]", "Bash( )",
                      "WebFetch PowerShell(node *)", None):
            with self.subTest(value=value):
                self.skill.write_bytes(f"---\nallowed-tools: {value}\n---\n".encode() if value else b"\xff")
                result = run_home(self.home, "--agent", "claude", cwd=self.project)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("Not checked", result.stdout)
                self.assertIn("SKILL.md", result.stdout)
                self.assertNotIn("We didn't find anything risky", result.stdout)
                for raw in self.reports().values():
                    self.assertIn("SKILL.md", raw)
                    self.assertNotIn("private-value", raw)
