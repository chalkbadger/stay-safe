from tests.skill_command_support import SkillCase


class SkillPrivacy(SkillCase):
    # Why: #1592
    def test_skill_warning_withholds_command_and_private_name(self):
        self.configure(allow=["Bash(printf private-argument)"])
        folder = self.skill.parent.rename(self.skill.parent.with_name("sk-private-name"))
        (folder / "SKILL.md").write_text("!`printf private-argument`", encoding="utf-8")
        for key, output in self.reports().items():
            with self.subTest(report=key):
                for marker in ("private-argument", "sk-private-name", "private-project"):
                    self.assertNotIn(marker, output)
                self.assertIn("name withheld", output)
                self.assertIn("SKILL.md:1", output)
