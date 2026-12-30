import sys
from unittest import skipUnless

from tests.fix_support import FixCase


@skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
class Handoff(FixCase):
    # Why: #1839
    def test_short_terminal_replaces_only_eligible_block_with_matching_command(self):
        for name, expected in (("stay-safe", "stay-safe fix"), ("__main__.py", "python3 -m stay_safe fix")):
            text = self.command(name=name, args=[])[1]
            self.assertIn(expected, text)
            self.assertNotIn("```json", text)
            for args in (["--full"], ["--format", "json"], ["--format", "sarif"],
                         ["--agent", "claude", "--config", str(self.settings)]):
                self.assertNotIn(expected, self.command(name=name, args=args)[1])
        self.write(self.settings, "Bash", "Bash(sudo *)")
        text = self.command(args=[])[1]
        self.assertNotIn("stay_safe fix", text)
        self.assertIn("```json", text)
