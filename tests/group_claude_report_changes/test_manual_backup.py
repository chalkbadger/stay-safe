import os
import subprocess
from unittest import skipUnless

from stay_safe.short_report import edit
from tests.fix_support import FixCase
from tests.support import hang_guard


@skipUnless(os.name == "posix", "POSIX backup command")
class ManualBackup(FixCase):
    def setUp(self):
        super().setUp()
        self.backup = self.home / "claude-settings-backup.json"
        self.script, = [line for line in edit("~/.claude/settings.json", ["Bash(rm *)"], "stay-safe") if "cp -n" in line]
        self.bin = self.root / "bin"
        self.bin.mkdir()

    def apply(self):
        return subprocess.run(["/bin/sh", "-ec", self.script], cwd=self.project, text=True,
                              env={"HOME": str(self.home), "PATH": str(self.bin) + os.pathsep + os.defpath},
                              capture_output=True, timeout=hang_guard())

    def tool(self, name, body):
        path = self.bin / name
        path.write_text("#!/bin/sh\n" + body + "\n")
        path.chmod(0o700)

    # Why: #1839
    def test_existing_copy_succeeds_without_relying_on_cp_skip_status(self):
        self.backup.write_bytes(b"first")
        self.tool("cp", "exit 1")
        result = self.apply()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.backup.read_bytes(), b"first")

    # Why: #1839
    def test_failed_copy_or_publication_never_creates_a_restore_file(self):
        for name in ("cp", "ln"):
            self.tool(name, 'echo "failure" >&2; exit 1')
            result = self.apply()
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("failure", result.stderr)
            self.assertFalse(self.backup.exists())
            (self.bin / name).unlink()
        self.settings.unlink()
        self.assertNotEqual(self.apply().returncode, 0)
        self.assertFalse(self.backup.exists())

    # Why: #1839
    def test_concurrent_creator_wins_and_links_are_refused(self):
        self.tool("cp", 'echo first > "$HOME/claude-settings-backup.json"; exec /bin/cp "$@"')
        self.apply()
        self.assertEqual(self.backup.read_bytes(), b"first\n")
        (self.bin / "cp").unlink()
        self.backup.unlink()
        original = self.settings.read_bytes()
        self.backup.symlink_to(self.settings)
        self.assertNotEqual(self.apply().returncode, 0)
        self.assertEqual(self.settings.read_bytes(), original)
        self.backup.unlink()
        os.link(self.settings, self.backup)
        self.assertNotEqual(self.apply().returncode, 0)
        self.backup.unlink()
        self.settings.rename(self.root / "source")
        self.settings.symlink_to(self.root / "source")
        self.assertNotEqual(self.apply().returncode, 0)
        self.assertFalse(self.backup.exists())
