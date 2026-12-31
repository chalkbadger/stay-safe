import errno
import json
import os
import sys
from unittest import skipUnless
from unittest.mock import patch

from tests.fix_support import FixCase


@skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
class Interruptions(FixCase):
    def first_run(self):
        self.write(self.settings, "Bash(python3 *)", "Bash(rm *)")
        original = self.settings.read_bytes()
        self.assertIn("Saved", self.command("yes\n", "no\n")[1])
        self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"], ["Bash(python3 *)"])
        return original

    # Why: #1839
    def test_short_or_interrupted_recovery_write_does_not_block_earlier_undo(self):
        fdopen = os.fdopen
        for failure in ("short", "full", "interrupt"):
            with self.subTest(failure=failure):
                original = self.first_run()
                first = self.settings.read_bytes()
                attempts = []
                def fault(fd, mode, **kwargs):
                    stream = fdopen(fd, mode, **kwargs)
                    if mode == "wb":
                        write = stream.write
                        def partial(data):
                            if not data.startswith(b'{"plan":'):
                                return write(data)
                            attempts.append(write(data[:3]))
                            if failure == "short":
                                return 3
                            if failure == "full":
                                raise OSError(errno.ENOSPC, "disk full")
                            raise KeyboardInterrupt
                        stream.write = partial
                    return stream
                with patch("os.fdopen", fault):
                    status, text = self.command("yes\n")
                self.assertEqual(attempts, [3])
                self.assertEqual(status, 1, text)
                self.assertEqual(self.settings.read_bytes(), first)
                failed = self.backups()[-1]
                code, text = self.command("yes\n", undo=True)
                self.assertEqual(code, 0, text)
                self.assertEqual(self.settings.read_bytes(), original)
                self.assertFalse((failed / "ready").exists())

    # Why: #1839
    def test_stopping_on_either_side_of_publication_keeps_earlier_undo(self):
        from stay_safe import fix_files
        move = fix_files.move
        for published in (False, True):
            with self.subTest(published=published):
                original = self.first_run()
                before = self.settings.read_bytes()
                attempts = []
                def stop(folder, backup, stage, target, absent):
                    if target != "ready":
                        return move(folder, backup, stage, target, absent)
                    attempts.append(absent)
                    self.assertEqual(folder, backup)
                    if published:
                        move(folder, backup, stage, target, absent)
                    raise KeyboardInterrupt
                with patch.object(fix_files, "move", stop):
                    status, text = self.command("yes\n")
                self.assertEqual(attempts, [True])
                self.assertEqual(status, 1, text)
                self.assertEqual(self.settings.read_bytes(), before)
                self.assertEqual((self.backups()[-1] / "ready").exists(), published)
                self.assertIn("Removed", self.command("yes\n", undo=True)[1])
                self.assertEqual(self.settings.read_bytes(), original)

    # Why: #1839
    def test_unverified_installed_record_prevents_undo_of_either_run(self):
        self.first_run()
        self.assertIn("Saved", self.command("yes\n")[1])
        before = self.settings.read_bytes()
        (self.backups()[-1] / "ready").write_bytes(b'{"pl')
        code, text = self.command("yes\n", undo=True)
        self.assertEqual(code, 1)
        self.assertIn("could not be verified", text)
        self.assertNotIn("Removed", text)
        self.assertEqual(self.settings.read_bytes(), before)

    # Why: #1839
    def test_interrupt_after_install_reports_the_completed_fix_and_undo(self):
        from stay_safe import fix_files
        install = fix_files.install
        def stop(*args, **kwargs):
            install(*args, **kwargs)
            raise KeyboardInterrupt
        original = self.settings.read_bytes()
        for undo in (False, True):
            with self.subTest(undo=undo), patch.object(fix_files, "install", stop):
                code, text = self.command("yes\n", undo=undo)
                self.assertEqual(code, 1)
                self.assertNotIn("Stopped. stay-safe did not change your settings.", text)
                self.assertNotIn("left alone", text)
                self.assertIn("removed" if undo else "saved", text.lower())
                self.assertIn("~/.claude/settings.json", text)
                if undo:
                    self.assertEqual(self.settings.read_bytes(), original)
                else:
                    self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"], ["Bash(python3 *)"])
