import json
import os
import sys
from unittest import skipUnless

from tests.fix_support import FixCase


@skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
class AutoMode(FixCase):
    def launcher(self, version):
        binary = self.home / ".local/bin/claude"
        binary.parent.mkdir(parents=True, exist_ok=True)
        binary.unlink(missing_ok=True)
        launcher = self.home / ".local/share/claude/versions" / version
        launcher.parent.mkdir(parents=True, exist_ok=True)
        launcher.touch()
        launcher.chmod(0o700)
        binary.symlink_to(launcher)
        os.environ["PATH"] = str(binary.parent)

    # Why: #1839
    def test_explicit_and_resolved_auto_offer_the_same_six_direct_asks(self):
        self.launcher("2.1.300")
        expected = {"Bash(git push *)", "Bash(gh pr create *)", "Bash(gh pr merge *)",
                    "Bash(gh release create *)", "Bash(rm *)", "Bash(claude plugin*)"}
        for settings in ({"permissions": {"defaultMode": "auto"}}, {}, {"theme": "dark"}, None):
            with self.subTest(settings=settings):
                if settings is None:
                    self.settings.unlink()
                else:
                    self.settings.write_text(json.dumps(settings))
                self.assertIn("stay_safe fix", self.command(args=[])[1])
                _, text = self.command(*["yes\n"] * 3)
                self.assertEqual(self.scans, 2)
                self.assertEqual(len(self.questions), 3, text)
                for number, question in enumerate(self.questions, 1):
                    title = ("share code", "delete files", "install plugins")[number - 1]
                    self.assertIn(f"{number} of 3. Your agent can {title}", " ".join(question))
                    self.assertEqual(" ".join(question).count("Bash("), 4 if number == 1 else 1)
                actual = json.loads(self.settings.read_bytes())
                added = actual["permissions"].pop("ask")
                self.assertCountEqual(added, expected)
                self.assertEqual(actual, {"permissions": {}, **(settings or {})})

    # Why: #1839
    def test_unknown_mode_and_covered_auto_asks_are_not_inferred(self):
        self.settings.write_text("{}")
        for version in ("2.1.227", "2.1.256"):
            self.launcher(version)
            self.assertNotIn("stay_safe fix", self.command(args=[])[1])
            text = self.command("yes\n")[1]
            self.assertNotIn("Type yes", text)
            if version == "2.1.256":
                self.assertIn("can't tell which mode", text)
        self.launcher("2.1.300")
        self.settings.write_text('{"permissions":{"defaultMode":"unknown"}}')
        text = self.command("yes\n")[1]
        self.assertNotIn("Type yes", text)
        self.assertIn("Not checked:", text)
        self.assertFalse(self.backups())
        self.settings.write_text('{"permissions":{"defaultMode":"auto","ask":["Bash(git *)"],"deny":["Bash(rm *)"]}}')
        text = self.command(*["no\n"] * 4)[1]
        self.assertIn("2 of 2", text)
        self.assertEqual(text.count("Bash("), 4)
        self.assertNotIn("Bash(git push *)", text)
        self.assertNotIn("Bash(rm *)", text)
        self.assertFalse(self.backups())
