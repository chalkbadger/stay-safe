import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests.support import ROOT, copy_checkout, run_checkout, run_home


REAL_SUBPROCESS = "STAY_SAFE_TEST_REAL_SUBPROCESS"


class ScanSubprocessTests(unittest.TestCase):
    # Why: #1446
    def test_standard_scans_reuse_imports_unless_forced_to_start_python(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            forced = os.environ.get(REAL_SUBPROCESS) == "1"
            with patch("tests.support.subprocess.run", wraps=subprocess.run) as launched:
                home_result = run_home(home, "--help")
                checkout_result = run_checkout(ROOT, "--help", cwd=home)
            scans = [call for call in launched.call_args_list if "stay_safe" in call.args[0]]
            self.assertEqual(len(scans), 2 if forced or not hasattr(os, "fork") else 0)
            self.assertEqual(home_result.returncode, 0, home_result.stderr)
            self.assertEqual(home_result.stderr, "")
            self.assertIn("Read Codex and Claude Code settings", home_result.stdout)
            self.assertEqual((checkout_result.returncode, checkout_result.stdout, checkout_result.stderr),
                             (home_result.returncode, home_result.stdout, home_result.stderr))

    # Why: #1446
    def test_startup_sensitive_scans_start_python(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            checkout = copy_checkout(home / "checkout")
            cases = [
                ("forced", run_home, home, {}, {REAL_SUBPROCESS: "1"}),
                ("custom imports", run_home, home, {"PYTHONPATH": str(ROOT)}, {}),
                ("Python settings", run_home, home, {"PYTHONIOENCODING": "utf-8"}, {}),
                ("network blocked", run_home, home, {"STAY_SAFE_TEST_NO_NETWORK": "1"}, {}),
                ("other checkout", run_checkout, checkout, {"cwd": home}, {}),
            ]
            if hasattr(os, "getuid"):
                cases.append(("other user", run_checkout, ROOT, {"cwd": home, "user": os.getuid()}, {}))
            for name, scan, source, options, environment in cases:
                with self.subTest(name=name), patch.dict(os.environ, environment):
                    with patch("tests.support.subprocess.run", wraps=subprocess.run) as launched:
                        result = scan(source, "--help", **options)
                    scans = [call for call in launched.call_args_list if "stay_safe" in call.args[0]]
                    self.assertEqual(len(scans), 1)
                    self.assertEqual(result.args[0], sys.executable)
                    self.assertEqual(result.returncode, 0, result.stderr)
