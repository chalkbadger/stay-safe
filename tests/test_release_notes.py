from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import report_size, set_version
from stay_safe import chalkbadger_data
from tests.support import hang_guard


class ReleaseNoteTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.notes = self.root / "release-notes" / "unreleased.md"
        self.notes.parent.mkdir()
        self.notes.write_text("# Unreleased\n\n- Existing entry.\n", encoding="utf-8")
        for args in (["init", "--quiet", "--template="], ["add", "."], ["commit", "-qm", "base"]):
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org", *args],
                           cwd=self.root, check=True, timeout=hang_guard())
        (self.root / "cc-test.json").touch()

    def compare(self, changed=None, status=None):
        run = subprocess.run

        def simulate(command, **kwargs):
            if command[0] != sys.executable:
                return run(command, **kwargs)
            output = command[-1] if "--format" in command else report_size.SCREEN
            head = kwargs["cwd"] == self.root
            text = "After" if head and changed == output else "Before"
            if output in ("json", "sarif"):
                text = '{"risks": [], "inspection_gaps": [], "label": "' + text + '"}'
            return subprocess.CompletedProcess(command, 2 if head and output == status else 1, text)

        argv = ["report_size.py", "--base", "HEAD", "--fail-on-repeat-increase", "--require-release-note"]
        with patch.object(report_size, "ROOT", self.root), patch.object(report_size, "FIXTURES", self.root), \
                patch.object(subprocess, "run", simulate), patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()) as table, redirect_stderr(StringIO()) as errors:
            try:
                report_size.main()
            except SystemExit as failure:
                print(failure, file=errors)
                self.assertNotEqual(failure.code, 0)
                self.assertIn("release-notes/unreleased.md", errors.getvalue())
                self.assertIn("| cc-test.json |", table.getvalue())
                return False, table.getvalue()
            return True, table.getvalue()

    # Why: #1632
    def test_changed_format_needs_a_new_nonempty_bullet(self):
        self.notes.write_text("# Changed\n-   \n- Existing entry.  \n- Existing entry.\n", encoding="utf-8")
        for name in report_size.OUTPUTS:
            with self.subTest(format=name):
                self.assertFalse(self.compare(changed=name)[0])
        self.notes.write_text("- Existing entry.\n- New entry.\n", encoding="utf-8")
        self.assertTrue(self.compare(changed="markdown")[0])

    # Why: #1632
    def test_status_alone_needs_a_note_and_names_the_format_and_both_codes(self):
        for name in report_size.OUTPUTS:
            with self.subTest(format=name):
                passed, table = self.compare(status=name)
                self.assertFalse(passed)
                codes = dict.fromkeys(report_size.OUTPUTS, "1")
                codes[name] = "1 to 2"
                expected = ", ".join(f"{fmt} exit status {code}" for fmt, code in codes.items())
                self.assertIn(f"- cc-test.json: {expected}", table.splitlines())
        self.notes.write_text("- Changed status.\n", encoding="utf-8")
        self.assertTrue(self.compare(status="json")[0])

    # Why: #1632
    def test_matching_reports_show_exit_status_without_needing_a_note(self):
        passed, table = self.compare()
        self.assertTrue(passed)
        self.assertIn("cc-test.json: markdown exit status 1", table)

    # Why: #1632
    def test_preparation_moves_entries_once_and_keeps_the_version_draft(self):
        version = self.notes.with_name("v9.8.7.md")
        version.write_text("# Draft\n", encoding="utf-8")
        with patch.object(set_version, "ROOT", self.root), patch.object(set_version, "write"), \
                patch.object(set_version, "problems", return_value=[]):
            self.assertEqual(set_version.main(["9.8.7", "--check"]), 0)
            self.assertEqual(version.read_text(encoding="utf-8"), "# Draft\n")
            for _ in range(2):
                self.assertEqual(set_version.main(["9.8.7"]), 0)
                self.assertEqual(version.read_text(encoding="utf-8"), "# Draft\n\n- Existing entry.\n")
                self.assertEqual(self.notes.read_text(encoding="utf-8"), "# Unreleased\n")

    # Why: #1632
    def test_preparation_with_data_moves_notes_only_after_success(self):
        (self.root / "stay_safe").mkdir()
        draft = self.notes.with_name("v9.8.7.md")
        with patch.object(set_version, "ROOT", self.root), patch.object(set_version, "write"), \
                patch.object(set_version, "problems", return_value=[]), \
                patch.object(chalkbadger_data, "fetch", return_value=b"fixture") as fetch, \
                patch.object(chalkbadger_data, "parse", return_value=({"revision": "a"}, "today", [])), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            fetch.side_effect = chalkbadger_data.DataError("Download failed")
            self.assertEqual(set_version.main(["9.8.7", "--with-data"]), 1)
            self.assertFalse(draft.exists())
            self.assertEqual(self.notes.read_text(encoding="utf-8"), "# Unreleased\n\n- Existing entry.\n")
            fetch.side_effect = None
            self.assertEqual(set_version.main(["9.8.7", "--with-data"]), 0)
            self.assertEqual(draft.read_text(encoding="utf-8"), "# stay-safe 9.8.7\n\n- Existing entry.\n")
            self.assertEqual(self.notes.read_text(encoding="utf-8"), "# Unreleased\n")
