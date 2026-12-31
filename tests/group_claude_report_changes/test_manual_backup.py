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
        lines = edit("~/.claude/settings.json", ["Bash(rm *)"], "stay-safe")
        copy, = [line for line in lines if "cp -n" in line]
        index = lines.index(copy)
        self.script = "\n".join(lines[index - 1:index + 1])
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

    # Why: #1839, #1872
    def test_existing_copy_succeeds_without_relying_on_cp_skip_status(self):
        self.backup.write_bytes(b"first")
        self.tool("cp", "exit 1")
        result = self.apply()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.backup.read_bytes(), b"first")

    # Why: #1839, #1872
    def test_failed_copy_exposes_the_error(self):
        self.tool("cp", 'echo "failure" >&2; exit 1')
        result = self.apply()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("failure", result.stderr)
        self.assertFalse(self.backup.exists())
        (self.bin / "cp").unlink()
        self.settings.unlink()
        self.assertNotEqual(self.apply().returncode, 0)
        self.assertFalse(self.backup.exists())
