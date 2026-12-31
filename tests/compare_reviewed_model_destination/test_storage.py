import errno
import os
import stat
import sys
from unittest.mock import patch

from tests.destination_support import (CHANGED, DELETED, LOCATION, NO_REVIEW, NOT_DELETED_STORE, NOT_SAVED_STORE,
                                       NOTHING_TO_DELETE, SAME, SAVED, STORE_FAILED, DestinationCase, comparison)
from tests.support import tree_state


class StorageTests(DestinationCase):
    def saved_file(self):
        names = self.store_files()
        self.assertEqual(len(names), 1)
        return self.store / names[0]

    def assert_refused(self):
        before = tree_state(self.root)
        save = self.destination("save", status=1)
        self.assertEqual((save.stdout, save.stderr), ("", NOT_SAVED_STORE))
        self.assertEqual(self.compare(2), comparison([STORE_FAILED]))
        delete = self.destination("delete", status=1)
        self.assertEqual((delete.stdout, delete.stderr), ("", NOT_DELETED_STORE))
        self.assertEqual(tree_state(self.root), before)

    # Why: #1911
    def test_saved_review_is_one_private_file_in_a_private_folder_in_my_home(self):
        self.settings("https://gw-one.example.test")
        self.save()
        folder = os.lstat(self.store)
        self.assertTrue(stat.S_ISDIR(folder.st_mode))
        self.assertEqual((stat.S_IMODE(folder.st_mode), folder.st_uid), (0o700, os.getuid()))
        saved = os.lstat(self.saved_file())
        self.assertTrue(stat.S_ISREG(saved.st_mode))
        self.assertEqual((stat.S_IMODE(saved.st_mode), saved.st_uid, saved.st_nlink), (0o600, os.getuid(), 1))
        self.assertEqual(sorted(os.listdir(self.project)), [".claude"])
        self.assertEqual(sorted(os.listdir(self.project / ".claude")), ["settings.json"])

    # Why: #1911
    def test_symlinked_folder_or_file_multiple_links_and_shared_folders_are_refused(self):
        self.settings("https://gw-one.example.test")
        self.save()
        saved = self.saved_file()
        with self.subTest(case="symlinked file"):
            copy = self.home / "copy"
            os.rename(saved, copy)
            saved.symlink_to(copy)
            self.assert_refused()
            saved.unlink()
            os.rename(copy, saved)
        with self.subTest(case="multiply linked file"):
            os.link(saved, self.store / "second-link")
            self.assert_refused()
            os.unlink(self.store / "second-link")
        for mode in (0o770, 0o707, 0o750):
            with self.subTest(case=f"folder mode {mode:o}"):
                os.chmod(self.store, mode)
                self.assert_refused()
                os.chmod(self.store, 0o700)
        with self.subTest(case="symlinked folder"):
            real = self.home / "real-store"
            os.rename(self.store, real)
            self.store.symlink_to(real)
            self.assert_refused()
            self.store.unlink()
            os.rename(real, self.store)
        with self.subTest(case="file shared with the group"):
            os.chmod(saved, 0o640)
            self.assert_refused()
            os.chmod(saved, 0o600)
        self.assertEqual(self.compare(0), comparison(SAME))

    # Why: #1911
    def test_a_folder_that_contains_my_home_or_lies_inside_the_store_is_refused(self):
        self.settings("https://gw-one.example.test")
        self.save()
        inside = self.store / "inside"
        os.mkdir(inside, 0o700)
        for folder in (self.home, self.root, inside):
            with self.subTest(folder=folder):
                (folder / ".claude").mkdir(exist_ok=True)
                before = tree_state(self.root)
                save = self.destination("save", status=1, cwd=folder)
                self.assertEqual((save.stdout, save.stderr), ("", f"Not saved: {LOCATION}\n"))
                self.assertEqual(self.compare(2, cwd=folder),
                                 comparison([f"Comparison unavailable: {LOCATION}"], warning=False))
                delete = self.destination("delete", status=1, cwd=folder)
                self.assertEqual((delete.stdout, delete.stderr), ("", f"Not deleted: {LOCATION}\n"))
                self.assertEqual(tree_state(self.root), before)

    # Why: #1911
    def test_replacing_a_review_swaps_in_a_new_file_and_leaves_no_partial_copy(self):
        self.settings("https://gw-one.example.test")
        self.save()
        saved = self.saved_file()
        before = saved.read_bytes()
        handle = os.open(saved, os.O_RDONLY)
        self.addCleanup(os.close, handle)
        old = os.fstat(handle)
        self.settings("https://gw-two.example.test")
        self.save()
        self.assertEqual(self.store_files(), [saved.name])
        new = os.lstat(saved)
        self.assertNotEqual(new.st_ino, old.st_ino)
        self.assertEqual((stat.S_IMODE(new.st_mode), new.st_nlink), (0o600, 1))
        self.assertEqual(os.pread(handle, 4096, 0), before)
        self.assertNotEqual(saved.read_bytes(), before)
        self.assertEqual(self.compare(0), comparison(SAME))

    # Why: #1911
    def test_a_failed_staging_write_leaves_only_the_earlier_review(self):
        self.settings("https://gw-one.example.test")
        self.save()
        saved = self.saved_file()
        before = saved.read_bytes()
        self.settings("https://gw-two.example.test")
        with patch("stay_safe.fix_files.os.fsync", side_effect=OSError(errno.ENOSPC, "fixture")):
            self.assertEqual(self.inline("save"), (1, "", NOT_SAVED_STORE))
        self.assertEqual(self.store_files(), [saved.name])
        self.assertEqual(saved.read_bytes(), before)
        self.assertEqual(self.inline("save")[0], 0)
        self.assertEqual(self.store_files(), [saved.name])
        self.assertEqual(self.compare(0), comparison(SAME))

    # Why: #1911
    def test_a_failed_folder_sync_after_the_change_reports_what_happened(self):
        real = os.fsync

        def folder_fails(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError(errno.EIO, "fixture")
            return real(fd)

        self.settings("https://gw-one.example.test")
        self.save()
        self.settings("https://gw-two.example.test")
        self.assertEqual(self.compare(3), comparison(CHANGED))
        with patch("stay_safe.destination.os.fsync", side_effect=folder_fails):
            self.assertEqual(self.inline("save"), (0, "\n".join(SAVED) + "\n", ""))
        self.assertEqual(self.compare(0), comparison(SAME))
        with patch("stay_safe.destination.os.fsync", side_effect=folder_fails):
            self.assertEqual(self.inline("delete"), (0, DELETED, ""))
        self.assertEqual(self.store_files(), [])
        self.assertEqual(self.compare(2), comparison([NO_REVIEW]))

    # Why: #1911
    def test_a_home_setting_that_cannot_be_resolved_gets_the_fixed_refusals(self):
        self.settings("https://gw-one.example.test")
        loop = self.root / "home-loop"
        loop.symlink_to(loop)
        compare = self.destination(status=2, home=loop)
        self.assertEqual((compare.stdout, compare.stderr), (comparison([STORE_FAILED]), ""))
        save = self.destination("save", status=1, home=loop)
        self.assertEqual((save.stdout, save.stderr), ("", NOT_SAVED_STORE))
        delete = self.destination("delete", status=1, home=loop)
        self.assertEqual((delete.stdout, delete.stderr), ("", NOT_DELETED_STORE))
        self.assertFalse(self.store.exists())

    # Why: #1911
    def test_delete_removes_only_this_checkouts_review(self):
        other = self.root / "projects" / "other"
        (other / ".claude").mkdir(parents=True)
        self.settings("https://gw-one.example.test")
        self.settings("https://gw-one.example.test", project=other)
        self.save()
        self.save(cwd=other)
        (self.store / "notes").write_text("kept\n", encoding="utf-8")
        before = {name: (self.store / name).read_bytes() for name in self.store_files()}
        delete = self.destination("delete")
        self.assertEqual((delete.stdout, delete.stderr), (DELETED, ""))
        after = {name: (self.store / name).read_bytes() for name in self.store_files()}
        self.assertEqual(len(after), 2)
        self.assertEqual(after, {name: data for name, data in before.items() if name in after})
        self.assertEqual(self.compare(0, cwd=other), comparison(SAME))
        again = self.destination("delete")
        self.assertEqual((again.stdout, again.stderr), (NOTHING_TO_DELETE, ""))
        self.assertEqual(sorted(os.listdir(self.project / ".claude")), ["settings.json"])

    # Why: #1911
    def test_other_platforms_and_extra_arguments_are_refused_without_writing(self):
        usage = "Use destination, destination save or destination delete, without other options or paths.\n"
        for args in (["save", "now"], ["--full"], ["list"], ["delete", "--yes"], ["save", "."]):
            with self.subTest(args=args):
                result = self.destination(*args, status=1, read_only=True)
                self.assertEqual((result.stdout, result.stderr), ("", usage))
        for args in ([], ["save"], ["delete"]):
            with self.subTest(platform="win32", args=args), patch.object(sys, "platform", "win32"):
                self.assertEqual(self.inline(*args), (1, "Saved destination reviews need Linux or macOS.\n", ""))
        self.assertFalse(self.store.exists())
