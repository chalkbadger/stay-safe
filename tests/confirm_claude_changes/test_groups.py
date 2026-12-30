import json
import sys
from unittest import skipUnless
from unittest.mock import patch

from tests.fix_support import FixCase
from tests.support import ROOT


@skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
class RiskGroups(FixCase):
    def sample(self):
        source = ROOT / "tests/overview_lists_findings_first/sample"
        for name, path in (("user", self.settings), ("project", self.shared),
                           ("local", self.local), ("mcp", self.project / ".mcp.json")):
            path.write_bytes((source / (name + ".json")).read_bytes())

    # Why: #1839
    def test_sample_names_three_groups_and_the_newly_visible_web_approval(self):
        self.sample()
        self.settings.chmod(0o644)
        before = self.settings.read_bytes()
        code, text = self.command("yes\n", "yes\n", "yes\n", name="stay-safe")
        self.assertIn("These changes apply in all your projects.", text)
        self.assertIn("Only you will be able to read the settings file afterward.", text)
        self.assertNotIn(str(self.home), text)
        self.assertEqual(len(self.questions), 3, text)
        groups = [("run any code", ["Bash(python3 *)", "Bash(npm *)"]),
                  ("publish and merge code", ["Bash(git push *)", "Bash(gh pr merge *)"]),
                  ("delete files", ["Bash(rm *)"])]
        for i, (title, rules) in enumerate(groups, 1):
            question = " ".join(self.questions[i - 1])
            self.assertIn(f"{i} of 3. Your agent can {title} without asking you.", question)
            self.assertIn("Change: ask me before", question)
            self.assertIn(" and ".join(rules), question)
            self.assertIn("~/.claude/settings.json", question)
            self.assertIn("Make this change?", question)
        self.assertIn("Change: ask me before python3 and npm commands", text)
        self.assertIn("Backed up your settings. Made 3 changes. Checking again...", text)
        self.assertIn("Before: 3 risky things without asking", text)
        self.assertIn("Now:    0 of those 3", text)
        self.assertIn("Still open, change by hand: fetch any web page (you approved it)", text)
        self.assertNotIn("Also found", text)
        self.assertIn("Undo:   stay-safe fix --undo", text)
        self.assertEqual(self.scans, 2)
        self.assertEqual(code, 2)
        self.assertIn("Not checked:", text)
        self.assertEqual((self.home / "claude-settings-backup.json").read_bytes(), before)
        self.assertEqual(list(self.settings.parent.iterdir()), [self.settings])
        self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"], sum([g[1] for g in groups], []))

    # Why: #1839
    def test_mixed_groups_and_rerun_keep_the_first_backup_and_existing_ask(self):
        self.sample()
        self.settings.chmod(0o600)
        data = json.loads(self.settings.read_bytes())
        data["permissions"]["ask"] = ["Bash(npm *)"]
        self.settings.write_text(json.dumps(data))
        before = self.settings.read_bytes()
        _, text = self.command("no\n", "yes\n", "no\n")
        self.assertNotIn("Only you", text)
        self.assertNotIn("Bash(npm *)", text)
        self.assertIn("Now:    2 of those 3", text)
        self.assertIn("Run any code", text.split("Now:")[-1])
        self.assertIn("Delete files", text.split("Now:")[-1])
        self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"],
                         ["Bash(npm *)", "Bash(git push *)", "Bash(gh pr merge *)"])
        self.command("yes\n", "yes\n")
        self.assertEqual((self.home / "claude-settings-backup.json").read_bytes(), before)
        self.assertEqual(len(self.backups()), 2)
        self.assertNotIn("Type yes", self.command("yes\n")[1])
        self.assertEqual(len(self.backups()), 2)
        _, undo = self.command("yes\n", undo=True)
        self.assertNotIn(str(self.home), undo)
        self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"],
                         ["Bash(npm *)", "Bash(git push *)", "Bash(gh pr merge *)"])

        self.assertIn("Removed", self.command("yes\n", undo=True)[1])
        self.assertEqual(json.loads(self.settings.read_bytes()), data)
        self.assertIn("No identifiable", self.command("yes\n", undo=True)[1])
        self.assertEqual(json.loads(self.settings.read_bytes()), data)

    # Why: #1839
    def test_existing_backup_and_interruption_before_write_keep_both_files(self):
        self.sample()
        backup = self.home / "claude-settings-backup.json"
        backup.write_bytes(b"keep me")
        before = self.settings.read_bytes()
        def interrupt(*args):
            self.assertEqual(backup.read_bytes(), b"keep me")
            copies = list(self.home.glob("claude-settings-backup-*.json"))
            self.assertEqual(len(copies), 1)
            saved, = copies
            self.assertEqual(saved.read_bytes(), before)
            self.assertEqual(saved.stat().st_mode & 0o777, 0o600)
            raise KeyboardInterrupt
        with patch("stay_safe.fix_files.exchange", side_effect=interrupt) as attempt:
            code, text = self.command("yes\n", "yes\n", "yes\n")
        attempt.assert_called_once()
        self.assertEqual(code, 1)
        self.assertIn("Stopped", text)
        self.assertEqual(self.settings.read_bytes(), before)
        self.assertEqual(backup.read_bytes(), b"keep me")
        self.assertIn("No identifiable", self.command("yes\n", undo=True)[1])

    # Why: #1839
    def test_read_only_and_non_object_permissions_stop_both_paths(self):
        self.sample()
        self.command("yes\n", "yes\n", "yes\n")
        for bad, mode in ((self.settings.read_bytes(), 0o444), (b'{"permissions":[]}', 0o600),
                          (b'{/*comment*/}', 0o600), (b'{"permissions":{},"permissions":{}}', 0o600)):
            self.settings.chmod(0o600)
            self.settings.write_bytes(bad)
            self.settings.chmod(mode)
            for undo in (False, True):
                code, text = self.command("yes\n", undo=undo)
                self.assertEqual(code, 1, text)
                self.assertEqual(self.settings.read_bytes(), bad)
                self.assertEqual(self.settings.stat().st_mode & 0o777, mode)

    # Why: #1839
    def test_one_declined_group_can_split_into_two_remaining_action_names(self):
        self.sample()
        _, text = self.command("yes\n", "no\n", "yes\n")
        self.assertIn("Now:    1 of those 3", text)
        after = text.split("Now:")[-1]
        self.assertIn("Publish code", after)
        self.assertIn("Merge code", after)
        self.assertIn("fetch any web page", after)
        self.assertEqual(self.scans, 2)
