import json
import os
import sys
from unittest import skipUnless
from unittest.mock import patch

from tests.fix_support import FixCase


@skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
class Ownership(FixCase):
    # Why: #1839
    def test_undo_refuses_replaced_target_and_changed_backup_plan(self):
        self.assertIn("Saved", self.command("yes\n")[1])
        replacement = self.root / "other"
        replacement.write_bytes(self.settings.read_bytes())
        original = self.root / "original"
        self.settings.rename(original)
        replacement.rename(self.settings)
        before = self.settings.read_bytes()
        self.assertIn("ambiguous", self.command("yes\n", undo=True)[1])
        self.assertEqual(self.settings.read_bytes(), before)
        os.replace(original, self.settings)
        plan = self.backups()[0] / "plan"
        changed = json.loads(plan.read_bytes())
        changed["rules"] = ["Bash(rm *)"]
        plan.write_text(json.dumps(changed))
        self.write(self.settings, "Bash(python3 *)", ask=["Bash(python3 *)", "Bash(rm *)"])
        before = self.settings.read_bytes()
        self.assertEqual(self.command("yes\n", undo=True)[0], 1)
        self.assertEqual(self.settings.read_bytes(), before)

    # Why: #1839
    def test_failed_undo_can_be_retried(self):
        self.assertIn("Saved", self.command("yes\n")[1])
        before = self.settings.read_bytes()
        with patch("stay_safe.fix_files.exchange", side_effect=OSError):
            self.assertEqual(self.command("yes\n", undo=True)[0], 1)
        self.assertEqual(self.settings.read_bytes(), before)
        self.assertIn("Removed", self.command("yes\n", undo=True)[1])
        self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"], [])
