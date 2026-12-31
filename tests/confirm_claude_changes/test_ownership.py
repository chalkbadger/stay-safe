import json
import os
import sys
from unittest import skipUnless
from unittest.mock import patch

from tests.fix_support import FixCase


@skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
class Ownership(FixCase):
    # Why: #1839
    def test_undo_accepts_rename_save_and_keeps_later_edits(self):
        self.write(self.settings, "Bash(rm *)", "Bash(python3 *)", ask=["Bash(rm *)"])
        self.assertIn("Saved", self.command("yes\n")[1])
        data = json.loads(self.settings.read_bytes())
        data["theme"] = "dark"
        data["permissions"]["ask"].append("Read")
        replacement = self.root / "other"
        replacement.write_text(json.dumps(data))
        os.replace(replacement, self.settings)
        before = self.settings.read_bytes()
        self.command("no\n", undo=True)
        self.assertEqual(self.settings.read_bytes(), before)
        code, text = self.command("yes\n", undo=True)
        self.assertEqual(code, 0, text)
        self.assertIn("Removed", text)
        data["permissions"]["ask"].remove("Bash(python3 *)")
        self.assertEqual(json.loads(self.settings.read_bytes()), data)
        self.assertIn("No identifiable", self.command("yes\n", undo=True)[1])

    # Why: #1839
    def test_undo_skips_other_targets_and_rejects_changed_backup_plan(self):
        self.assertIn("Saved", self.command("yes\n")[1])
        custom = self.root / "custom"
        custom.mkdir()
        other = custom / "settings.json"
        before = self.settings.read_bytes()
        other.write_bytes(before)
        with patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(custom)}):
            self.assertIn("No identifiable", self.command("yes\n", undo=True)[1])
            self.assertEqual(other.read_bytes(), before)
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
        self.assertNotIn("ask", json.loads(self.settings.read_bytes())["permissions"])
