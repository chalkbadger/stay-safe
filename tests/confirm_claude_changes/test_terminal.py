import json
import os
import subprocess
import sys
from unittest import skipUnless

from tests.fix_support import FixCase
from tests.support import fixture_pythonpath, hang_guard


class Terminal(FixCase):
    # Why: #1857, #1859
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_quiet_short_report_after_fix_omits_zero_other_findings(self):
        status, ending = self.command("yes\n")
        self.assertEqual(status, 0)
        self.assertIn("Now:    0 of those 1", ending)
        status, short = self.command(args=[])
        self.assertEqual(status, 0)
        self.assertIn("We didn't find anything risky", short)
        self.assertNotIn("Also found:", short)
        self.assertIn("0 findings, 0 things not checked.", self.command(args=["--full"])[1])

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
                for key, value in (("CLAUDECODE", "1"), ("CLAUDE_CODE_REMOTE", "true")):
                    os.environ[key] = value
                    status, text = self.command("yes\n", undo=bool(extra), name="stay-safe")
                    self.assertEqual(status, 1)
                    self.assertIn("private terminal", text)
                    self.assertNotIn("Type yes", text)
                    del os.environ[key]
        self.assertEqual(self.settings.read_bytes(), before)
        self.assertFalse(self.backups())

    # Why: #1839
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_all_questions_and_mixed_answers_include_hidden_and_local_rules(self):
        self.write(self.settings, "Bash(env python3 *)", "Bash(sudo systemctl status *)", "Bash(git *)", "Edit")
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
            self.assertIn("~/.claude/settings.json", question)
            self.assertNotIn(str(self.home), text)
            self.assertIn("permissions.ask", question)
            shown, = [rule for rule in rules if rule in question]
            rules.remove(shown)
            if index in (1, 3):
                approved.append(shown)
        self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"], approved)
        self.assertEqual((self.shared.read_bytes(), self.local.read_bytes()), unchanged)
        self.assertEqual(self.scans, 2)
        self.assertIn("Still open, change by hand: Edit files", text.split("Saved")[-1])
        self.assertNotIn("other finding:", text)
        self.assertIn("To change this by hand", text)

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
            self.settings.write_text('{"permissions":{"defaultMode":"default"}}')
            self.write(path, "Bash(python3 *)", "Bash(rm *)", ask=["Bash(other *)"])
            code, text = self.command("yes\n", "no\n")
            self.assertIn("Saved", text)
            self.assertEqual(self.scans, 2)
            self.assertEqual(code, 2)
            after = text.split("Saved")[-1]
            self.assertIn("Delete files", after)
            self.assertNotIn("Run any code", after)
            self.assertIn("Not checked:", after)

    # Why: #1839
    @skipUnless(sys.platform in ("linux", "darwin"), "terminal descriptors")
    def test_each_redirect_and_unsupported_options_refuse_without_a_backup(self):
        import pty
        before = self.settings.read_bytes()
        master, slave = pty.openpty()
        try:
            for extra in ([], ["--undo"]):
                for stdin, stdout in ((slave, subprocess.PIPE), (subprocess.DEVNULL, slave)):
                    result = subprocess.run([sys.executable, "-B", "-m", "stay_safe", "fix", *extra],
                                            env={**os.environ, "PYTHONPATH": fixture_pythonpath()},
                                            stdin=stdin, stdout=stdout, stderr=subprocess.PIPE, timeout=hang_guard())
                    self.assertEqual(result.returncode, 1)
        finally:
            os.close(master)
            os.close(slave)
        for args in (["--yes"], ["--config", str(self.shared)], ["--undo", "--yes"]):
            self.assertEqual(self.command("yes\n", args=["fix", *args])[0], 1)
        self.assertEqual(self.settings.read_bytes(), before)
        self.assertFalse(self.backups())

    # Why: #1839
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_managed_only_and_unresolved_sources_keep_manual_guidance(self):
        from unittest.mock import patch
        from stay_safe import claude
        before = self.settings.read_bytes()
        policy = claude.ManagedDocument("file", self.root / "managed-settings.json",
                                        {"allowManagedPermissionRulesOnly": True})
        with patch.dict(claude.MANAGED_SETTINGS_DIRS, {sys.platform: self.root}), patch.object(
                claude, "read_managed_documents", return_value=[policy]):
            text = self.command("yes\n")[1]
            self.assertIn("1 other finding: python3 -m stay_safe --full", text)
            self.assertNotIn("To change this by hand", text)
            self.assertNotIn("Type yes", text)
            self.assertNotIn("stay_safe fix", self.command(args=[])[1])
        self.assertEqual(self.settings.read_bytes(), before)
        self.settings.write_text("{}")
        self.local.write_text('{"permissions":{},"permissions":{"allow":["Bash(rm *)"]}}')
        text = self.command("yes\n")[1]
        self.assertIn("Not checked:", text)
        self.assertIn("change this by hand", text)
        self.assertNotIn("Type yes", text)
        self.assertEqual(self.settings.read_bytes(), b"{}")
        self.assertFalse(self.backups())

    # Why: #1839
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_exact_wrapper_and_delete_save_clear_actions_but_keep_the_scanner_gap(self):
        rules = ["Bash(env python3 *)", "Bash(rm -rf *)"]
        self.write(self.settings, *rules, ask=["Bash(other *)"])
        before = self.command(args=[])[1]
        for action in ("Run any code", "Delete files"):
            self.assertIn(action, before)
        status, result = self.command("yes\n", "yes\n")
        self.assertEqual(self.scans, 2)
        self.assertEqual(status, 2)
        self.assertEqual(json.loads(self.settings.read_bytes())["permissions"],
                         {"defaultMode": "default", "allow": rules, "ask": ["Bash(other *)", *rules]})
        after = result.split("Saved")[-1]
        self.assertIn("Not checked:", after)
        for action in ("Run any code", "Delete files"):
            self.assertNotIn(action, after)
        status, separate = self.command(args=[])
        self.assertEqual(status, 2)
        gap, = (line for line in separate.splitlines() if line.startswith("Not checked:"))
        self.assertIn(gap, after)
        self.assertIn("Now:    0 of those 2", after)
        self.assertNotIn("Also found", after)

    # Why: #1871
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_private_counts_and_unread_copy_at_rescan(self):
        self.write(self.local, "Bash(git push *)", "Bash(violetbox hiddenarg)")
        for args, expected in (([], 2), (["--include-private"], 0)):
            code, text = self.command(args=args)
            self.assertEqual(code, expected)
            self.assertEqual("Publish" in text, bool(args))
            self.assertNotIn("violetbox", text)
        code, text = self.command("yes\n", "yes\n")
        self.assertIn("Before: 2 risky things", text)
        self.assertIn("Now:    0 of those 2", text)
        self.assertNotIn("violetbox", text)
        self.assertNotIn("hiddenarg", text)
        for args, expected in (([], 2), (["--include-private"], 0)):
            code, text = self.command(args=args)
            self.assertEqual(code, expected)
            self.assertNotIn("Publish", text)
        self.local.write_text('{"violetbox":')
        code, text = self.command()
        self.assertEqual(code, 2)
        self.assertIn("settings.local.json", text)
        self.assertNotIn("violetbox", text)

    # Why: #1871
    @skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
    def test_fix_rescan_keeps_private_mode_and_names_the_remaining_file_gap(self):
        self.write(self.settings, "Bash(git push *)")
        self.local.write_text('{"permissions":{"defaultMode":"acceptEdits","allow":["Read(/srv/violet/**)"]}}')
        for edited in (False, True):
            plain_code, plain = self.command(args=[])
            code, included = self.command(args=["--include-private"])
            self.assertEqual((plain_code, code), (2, 2))
            self.assertNotIn("Edit files", plain)
            self.assertIn("Edit files", included)
            self.assertEqual("git push" in included, not edited)
            self.assertNotIn("violet", included)
            if not edited:
                status, output = self.command("yes\n")
                self.assertEqual(status, 2)
                self.assertIn("Now:    0 of those 1", output)
                self.assertIn("Still open, change by hand: Edit files", output)
                self.assertIn(".claude/settings.local.json: Rule 1", output)
                self.assertNotRegex(output, "settings-2:|violet")
