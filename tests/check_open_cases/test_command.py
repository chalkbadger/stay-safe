import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
ISSUES = (182, 183, 186, 251, 252, 301)
FORMATS = ('markdown', 'json', 'sarif')


class OpenCaseCommandTests(unittest.TestCase):
    def test_command_reports_every_probe_and_control_twice_in_each_format(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copyfile(ROOT / 'check_tests.py', root / 'check_tests.py')
            (root / 'tests').mkdir()
            (root / 'tests' / 'test_ordinary.py').write_text('import unittest\nclass Ordinary(unittest.TestCase):\n'
                                                            '    def test_ordinary(self): pass\n')
            (root / 'stay_safe').symlink_to(ROOT / 'stay_safe', target_is_directory=True)
            (root / 'scripts').symlink_to(ROOT / 'scripts', target_is_directory=True)
            result = subprocess.run([sys.executable, 'check_tests.py', '--open-cases'], cwd=root,
                                    capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        expected = [
            f'#{issue} {side} {fmt} run {n}: {verdict}'
            for issue in ISSUES for side, verdict in (('probe', 'known wrong answer'), ('control', 'expected answer'))
            for fmt in FORMATS for n in (1, 2)
        ]
        self.assertCountEqual(result.stdout.splitlines(), expected)
