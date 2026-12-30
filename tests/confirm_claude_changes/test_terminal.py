import json
import os
import subprocess
import sys
from unittest import skipUnless

from tests.fix_support import FixCase
from tests.support import fixture_pythonpath, hang_guard


class Terminal(FixCase):
    # Why: #1839
    def test_non_terminal_and_agent_sessions_refuse_fix_and_undo(self):
        before = self.settings.read_bytes()
        for extra in ([], ["--undo"]):
            result = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "fix", *extra],
                                    env={**os.environ, "PYTHONPATH": fixture_pythonpath()}, input="yes\n",
                                    capture_output=True, text=True, timeout=hang_guard())
            self.assertEqual(result.returncode, 1)
            self.assertIn("private terminal", result.stdout)
            if os.name == "posix":
                os.environ["CLAUDECODE"] = "1"
                self.assertIn("private terminal", self.command("yes\n", undo=bool(extra), name="stay-safe")[1])
                del os.environ["CLAUDECODE"]
        self.assertEqual(self.settings.read_bytes(), before)
        self.assertFalse(self.backups())

    # Why: #1839
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_all_questions_and_mixed_answers_include_hidden_and_local_rules(self):
        self.write(self.settings, "Bash(env python3 *)", "Bash(sudo *)", "Bash(git *)", "Edit")
        self.write(self.shared, "Bash(rm -rf *)")
        self.write(self.local, "Bash(gh pr merge *)")
        unchanged = self.shared.read_bytes(), self.local.read_bytes()
        code, text = self.command("yes\n", "no\n", "yes\n", " YES \n")
        self.assertIn("1 of 4", text)
        self.assertIn(code, (0, 2))
        rules = ["Bash(env python3 *)", "Bash(git push *)", "Bash(rm -rf *)", "Bash(gh pr merge *)"]
        self.assertEqual(len(self.questions), 4, text)
        approved = []
        for index, lines in enumerate(self.questions, 1):
            question = " ".join(lines)
            self.assertIn(f"{index} of 4", question)
            self.assertIn(str(self.settings), question)
            self.assertIn("permissions.ask", question)
            shown, = [rule for rule in rules if rule in question]
            rules.remove(shown)
            if index in (1, 3):
                approved.append(shown)
        self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"], approved)
        self.assertEqual((self.shared.read_bytes(), self.local.read_bytes()), unchanged)
        self.assertEqual(self.scans, 2)
        self.assertIn("change this by hand", text)
        self.assertIn("Edit files", text.split("Saved")[-1])

    # Why: #1839
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_declines_eof_and_existing_coverage_create_nothing(self):
        self.write(self.settings, "Bash(git push *)", "Bash(rm *)", "Bash(python3 *)", ask=["Bash(git *)"])
        before = self.settings.read_bytes()
        for answers in (("no\n", "yes \n"), ("", "yes\n")):
            _, text = self.command(*answers)
            self.assertIn("1 of 2", text)
            self.assertEqual(len(self.questions), 1 if not answers[0] else 2)
            self.assertNotIn("Bash(git push *)", text)
            self.assertEqual(self.settings.read_bytes(), before)
            self.assertFalse(self.backups())

    # Why: #1839
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_user_and_project_rescan_show_remaining_delete_and_gap(self):
        for path in (self.settings, self.shared):
            self.settings.write_text("{}")
            self.write(path, "Bash(python3 *)", "Bash(rm *)")
            code, text = self.command("yes\n", "no\n")
            self.assertIn("Saved", text)
            self.assertEqual(self.scans, 2)
            self.assertEqual(code, 2)
            after = text.split("Saved")[-1]
            self.assertIn("Delete files", after)
            self.assertNotIn("Run any code", after)
            self.assertIn("Not checked:", after)
