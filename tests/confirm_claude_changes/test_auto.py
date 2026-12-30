import json
import os
import sys
from unittest import skipUnless

from tests.fix_support import FixCase


@skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
class AutoMode(FixCase):
    # Why: #1839
    def test_explicit_and_resolved_auto_offer_the_same_six_direct_asks(self):
        binary = self.home / ".local/bin/claude"
        binary.parent.mkdir(parents=True)
        launcher = self.home / ".local/share/claude/versions/2.1.300"
        launcher.parent.mkdir(parents=True)
        launcher.touch()
        launcher.chmod(0o700)
        binary.symlink_to(launcher)
        os.environ["PATH"] = str(binary.parent)
        expected = {"Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)",
                    "Bash(gh release create *)", "Bash(rm *)", "Bash(claude plugin*)"}
        for settings in ({"permissions": {"defaultMode": "auto"}}, {}, {"theme": "dark"}, None):
            with self.subTest(settings=settings):
                if settings is None:
                    self.settings.unlink()
                else:
                    self.settings.write_text(json.dumps(settings))
                self.assertIn("stay_safe fix", self.command(args=[])[1])
                _, text = self.command(*["yes\n"] * 6)
                self.assertEqual(self.scans, 2)
                self.assertEqual(len(self.questions), 6, text)
                for number, question in enumerate(self.questions, 1):
                    self.assertIn(f"{number} of 6", " ".join(question))
                actual = json.loads(self.settings.read_bytes())
                added = actual["permissions"].pop("ask")
                self.assertCountEqual(added, expected)
                self.assertEqual(actual, {"permissions": {}, **(settings or {})})

    # Why: #1839
    def test_unknown_mode_and_covered_auto_asks_are_not_inferred(self):
        self.settings.write_text('{"permissions":{"defaultMode":"unknown"}}')
        text = self.command("yes\n")[1]
        self.assertNotIn("Type yes", text)
        self.assertIn("Not checked:", text)
        self.assertFalse(self.backups())
        self.settings.write_text('{"permissions":{"defaultMode":"auto","ask":["Bash(git *)"],"deny":["Bash(rm *)"]}}')
        text = self.command(*["no\n"] * 4)[1]
        self.assertIn("4 of 4", text)
        self.assertNotIn("Bash(git push *)", text)
        self.assertNotIn("Bash(rm *)", text)
        self.assertFalse(self.backups())
