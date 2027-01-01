import sys
from unittest import skipUnless

from tests.fix_support import FixCase


@skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
class Handoff(FixCase):
    # Why: #1839, #1973
    def test_short_terminal_replaces_only_eligible_block_with_matching_command(self):
        for name, expected in (("stay-safe", "stay-safe fix"), ("__main__.py", "python3 -m stay_safe fix")):
            text = self.command(name=name, args=[])[1]
            self.assertIn(expected, text)
            self.assertNotIn("```json", text)
            for args in (["--full"], ["--format", "json"], ["--format", "sarif"],
                         ["--agent", "claude", "--config", str(self.settings)]):
                self.assertNotIn(expected, self.command(name=name, args=args)[1])
        self.write(self.settings, "Bash", "Bash(sudo *)")
        self.assertIn("stay_safe fix", self.command(args=[])[1])
        self.write(self.settings, "Bash", "Bash(sudo systemctl status *)")
        text = self.command(args=[])[1]
        self.assertNotIn("stay_safe fix", text)
        self.assertIn("```json", text)

    # Why: #1839
    def test_unsafe_target_gets_no_command(self):
        import os
        from unittest.mock import patch
        self.write(self.shared, "Bash(rm *)")
        for target in (".claude", str(self.shared.parent)):
            with patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": target}):
                self.assertNotIn("stay_safe fix", self.command(args=[])[1])
        self.settings.write_text('{"a":1,"a":2}')
        self.assertNotIn("stay_safe fix", self.command(args=[])[1])

    # Why: #1839
    def test_terminal_ends_with_the_two_aligned_commands(self):
        for name, command in (("stay-safe", "stay-safe"), ("__main__.py", "python3 -m stay_safe")):
            text = self.command(name=name, args=[])[1]
            self.assertEqual(text.splitlines()[-2:], [f"Fix these:    {command} fix", f"See it all:   {command} --full"])
            self.assertNotIn("Review shell approvals", text)
            self.assertNotIn("Other findings:", text)
