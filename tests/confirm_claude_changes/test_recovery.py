import errno
import json
import os
import sys
from unittest import skipUnless
from unittest.mock import patch

from tests.fix_support import FixCase


@skipUnless(sys.platform in ("linux", "darwin"), "atomic exchange")
class Recovery(FixCase):
    # Why: #1839
    def test_private_original_or_absence_is_read_back_before_install(self):
        original = self.settings.read_bytes()
        os_open = os.open
        reads = []
        def track(path, flags, *args, **kwargs):
            if str(path) == "backup.tmp" and not flags & os.O_CREAT:
                reads.append((str(path), self.settings.read_bytes() if self.settings.exists() else None))
            return os_open(path, flags, *args, **kwargs)
        with patch("os.open", track):
            for before in (original, None):
                if before is None:
                    self.settings.unlink()
                    self.write(self.shared, "Bash(rm *)")
                previous = self.backups()
                code, text = self.command("yes\n")
                self.assertIn("Saved", text)
                self.assertIn(code, (0, 2))
                folder, = set(self.backups()) - set(previous)
                label = "claude-settings-backup.json" if before else "claude-settings-backup.absent"
                self.assertIn(("backup.tmp", before), reads)
                self.assertEqual((self.home / label).read_bytes(), before or b"")
                self.assertEqual(folder.stat().st_mode & 0o777, 0o700)
                self.assertEqual((self.home / label).stat().st_mode & 0o777, 0o600)
                self.assertIn("~/" + label, text)
        self.assertEqual((self.home / "claude-settings-backup.json").read_bytes(), original)

    # Why: #1839
    def test_failed_backup_readback_and_full_disk_stop_before_install(self):
        original = self.settings.read_bytes()
        os_open = os.open
        for fail in ("backup.tmp", "replacement"):
            attempts = []
            def fault(path, flags, *args, **kwargs):
                if str(path) == fail and not flags & os.O_CREAT:
                    attempts.append(path)
                    raise OSError(errno.ENOSPC, "full")
                return os_open(path, flags, *args, **kwargs)
            with patch("os.open", fault):
                code, text = self.command("yes\n")
            self.assertTrue(attempts)
            if fail == "backup.tmp":
                self.assertFalse((self.home / "claude-settings-backup.json").exists())
            self.assertEqual(code, 1)
            self.assertIn("Stopped", text)
            self.assertNotIn("Saved", text)
            self.assertEqual(self.settings.read_bytes(), original)

    # Why: #1839
    def test_undo_keeps_later_edits_and_unrelated_number_spelling(self):
        before = b'{"number":1.23456789123456789123,"permissions":{"defaultMode":"default","ask":["Read"],"allow":["Bash(rm -rf *)"]}}'
        self.settings.write_bytes(before)
        self.assertIn("Saved", self.command("yes\n")[1])
        edited = self.settings.read_bytes().replace(b'"Read"', b'"Write", "Read"').replace(b'{', b'{"later":true,', 1)
        self.settings.write_bytes(edited)
        code, text = self.command("yes\n", undo=True)
        self.assertEqual(code, 0, text)
        self.assertIn("Removed", text)
        self.assertIn(b"1.23456789123456789123", self.settings.read_bytes())
        self.assertEqual(json.loads(self.settings.read_bytes()), {**json.loads(before), "later": True,
                         "permissions": {"defaultMode": "default", "ask": ["Write", "Read"], "allow": ["Bash(rm -rf *)"]}})
        self.assertEqual((self.home / "claude-settings-backup.json").read_bytes(), before)
        self.settings.write_bytes(edited)
        self.command("yes\n", undo=True)
        self.assertEqual(self.settings.read_bytes(), edited)

    # Why: #1839
    def test_missing_and_duplicate_additions_are_left_alone(self):
        self.write(self.settings, "Bash(python3 *)", "Bash(rm *)", "Bash(git push *)")
        self.assertIn("Saved", self.command(*["yes\n"] * 3)[1])
        self.write(self.settings, "Bash(rm *)", ask=["Bash(rm *)", "Bash(rm *)", "Read", "Bash(git push *)"])
        _, text = self.command("yes\n", undo=True)
        self.assertIn("missing", text)
        self.assertIn("ambiguous", text)
        self.assertEqual(json.loads(self.settings.read_bytes())["permissions"]["ask"], ["Bash(rm *)", "Bash(rm *)", "Read"])

    # Why: #1839
    def test_both_paths_reject_unsafe_files_and_changes_during_confirmation(self):
        self.assertIn("Saved", self.command("yes\n")[1])
        good = self.settings.read_bytes()
        self.write(self.shared, "Bash(rm *)")
        owned = self.root / "owned"
        self.settings.rename(owned)
        for undo in (False, True):
            for bad in (b'{"nested":{"a":1,"a":2}}', b'{', b'{"permissions":{"ask":{}}}', b'{"x":NaN}', b'[]', b'\xff'):
                self.settings.write_bytes(bad)
                self.assertEqual(self.command("yes\n", undo=undo)[0], 1)
                self.assertEqual(self.settings.read_bytes(), bad)
            for kind in ("symlink", "hardlink", "unreadable"):
                self.settings.unlink()
                other = self.root / "other"
                other.write_bytes(good)
                if kind == "symlink":
                    self.settings.symlink_to(other)
                elif kind == "hardlink":
                    os.link(other, self.settings)
                else:
                    self.settings.write_bytes(good)
                    self.settings.chmod(0)
                self.assertEqual(self.command("yes\n", undo=undo)[0], 1)
                self.assertEqual(other.read_bytes(), good)
                if kind == "unreadable":
                    self.settings.chmod(0o600)
                self.assertEqual(self.settings.read_bytes(), good)
            if undo:
                os.replace(owned, self.settings)
            def edit():
                self.settings.write_bytes(b'{"later":1}')
                return "yes\n"
            self.assertEqual(self.command(edit, undo=undo)[0], 1)
            self.assertEqual(self.settings.read_bytes(), b'{"later":1}')

    # Why: #1839
    def test_interruption_after_exchange_recovers_the_complete_change(self):
        from stay_safe import fix_files
        exchange = fix_files.exchange
        def interrupt(*args):
            exchange(*args)
            raise KeyboardInterrupt
        for undo in (False, True):
            with patch.object(fix_files, "exchange", interrupt):
                code, text = self.command("yes\n", undo=undo)
            self.assertEqual(code, 1)
            self.assertIn("Stopped", text)
            self.assertEqual(json.loads(self.settings.read_bytes())["permissions"],
                             {"defaultMode": "default", "allow": ["Bash(python3 *)"], **({} if undo else {"ask": ["Bash(python3 *)"]})})
        self.assertIn("No identifiable", self.command("yes\n", undo=True)[1])

    # Why: #1839
    def test_full_disk_and_concurrent_replacement_keep_the_other_writers_bytes(self):
        from stay_safe import fix_files
        exchange = fix_files.exchange
        for undo in (False, True):
            for fault in ("full", "race"):
                if undo:
                    self.write(self.settings, "Bash(python3 *)")
                    self.assertIn("Saved", self.command("yes\n")[1])
                before = self.settings.read_bytes()
                later = b'{"concurrent":true}'
                exchanged = []
                def change(*args):
                    if exchanged:
                        return exchange(*args)
                    exchanged.append(True)
                    if fault == "full":
                        raise OSError(errno.ENOSPC, "full")
                    replacement = self.root / "another"
                    replacement.write_bytes(later)
                    os.replace(replacement, self.settings)
                    exchange(*args)
                with patch.object(fix_files, "exchange", change):
                    code, text = self.command("yes\n", undo=undo)
                self.assertTrue(exchanged)
                self.assertEqual(code, 1, text)
                self.assertIn("Stopped", text)
                self.assertEqual(self.settings.read_bytes(), before if fault == "full" else later)

    # Why: #1839
    def test_custom_target_and_linked_ancestor_are_distinguished(self):
        custom = self.root / "custom"
        custom.mkdir()
        os.environ["CLAUDE_CONFIG_DIR"] = str(custom)
        self.write(self.shared, "Bash(git push *)")
        self.assertIn("Saved", self.command("yes\n")[1])
        target = custom / "settings.json"
        before = target.read_bytes()
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        os.environ["CLAUDE_CONFIG_DIR"] = str(alias / "custom")
        for undo in (False, True):
            self.assertEqual(self.command("yes\n", undo=undo)[0], 1)
            self.assertEqual(target.read_bytes(), before)

    # Why: #1839
    def test_partial_backup_write_never_publishes_a_truncated_restore_file(self):
        original = self.settings.read_bytes()
        backup = self.home / "claude-settings-backup.json"
        fdopen = os.fdopen
        for earlier in (False, True):
            if earlier:
                backup.write_bytes(b"first backup")
            for error in (OSError(errno.ENOSPC, "full"), KeyboardInterrupt()):
                writes = []
                def fault(fd, mode, **kwargs):
                    stream = fdopen(fd, mode, **kwargs)
                    if mode == "wb":
                        def short(data):
                            writes.append(os.write(fd, data[:7]))
                            raise error
                        stream.write = short
                    return stream
                with patch("os.fdopen", fault):
                    code, text = self.command("yes\n")
                self.assertEqual(writes, [7])
                self.assertEqual(code, 1)
                self.assertNotIn("Saved", text)
                self.assertEqual(self.settings.read_bytes(), original)
                self.assertEqual(list(self.home.glob("claude-settings-backup*.json")), [backup] if earlier else [])
                if earlier:
                    self.assertEqual(backup.read_bytes(), b"first backup")
                self.assertFalse([file for folder in self.backups() for file in folder.iterdir()])

    # Why: #1839
    def test_refusals_name_the_problem_target_and_manual_path(self):
        self.assertIn("Saved", self.command("yes\n")[1])
        prior = self.settings.read_bytes()
        for undo in (False, True):
            for phrase in ("link", "invalid JSON", "read-only"):
                self.settings.unlink()
                if phrase == "link":
                    other = self.root / "linked"
                    other.write_bytes(prior)
                    self.settings.symlink_to(other)
                elif phrase == "invalid JSON":
                    self.settings.write_text('{"x":1,"x":2}')
                else:
                    self.settings.write_bytes(prior)
                    self.settings.chmod(0o444)
                before = self.settings.read_bytes()
                code, text = self.command("yes\n", undo=undo)
                self.assertEqual(code, 1)
                self.assertEqual(self.settings.read_bytes(), before)
                for message in ("Stopped. stay-safe did not change your settings.", "~/.claude/settings.json", phrase, "by hand", "--full"):
                    self.assertIn(message, text)
                self.assertNotIn(str(self.home), text)

    # Why: #1839
    def test_changed_last_answer_invalidates_the_whole_batch(self):
        self.write(self.settings, "Bash(python3 *)", "Bash(rm *)")
        def change():
            self.settings.write_text('{"theme":"dark"}')
            return "yes\n"
        code, text = self.command("yes\n", change)
        self.assertEqual(code, 1)
        self.assertIn("changed during", text)
        self.assertIn("Stopped. stay-safe did not change your settings.", text)
        self.assertIn("~/.claude/settings.json", text)
        self.assertIn("--full", text)
        self.assertNotIn("Saved", text)
        self.assertEqual(self.settings.read_bytes(), b'{"theme":"dark"}')
        self.assertFalse(self.backups())

    # Why: #1839
    def test_add_and_undo_preserve_layout_and_preexisting_empty_ask(self):
        for ask in ({}, {"ask": []}, {"ask": ["Read", "Write"]}):
            for indent in (2, 4):
                data = {"permissions": {"allow": ["Bash(rm *)"], "defaultMode": "default", **ask}, "theme": "dark"}
                before = (json.dumps(data, indent=indent) + "\n").encode()
                self.settings.write_bytes(before)
                self.assertIn("Saved", self.command("yes\n")[1])
                data["permissions"]["ask"] = ask.get("ask", []) + ["Bash(rm *)"]
                self.assertEqual(self.settings.read_bytes(), (json.dumps(data, indent=indent) + "\n").encode())
                self.assertIn("Removed", self.command("yes\n", undo=True)[1])
                self.assertEqual(self.settings.read_bytes(), before)
