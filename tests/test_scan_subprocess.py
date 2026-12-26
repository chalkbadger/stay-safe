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
    # Why: #1480
    def test_path_environment_value_matches_string_in_both_scan_modes(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            path = home / "custom codex"
            path.mkdir()
            (path / "config.toml").write_text(
                'approval_policy = "never"\nsandbox_mode = "danger-full-access"\n', encoding="utf-8")
            cases = [
                ("UNUSED_PATH", ("--help",), "Read Codex and Claude Code settings"),
                ("CODEX_HOME", ("--agent", "codex"), "never"),
            ]
            modes = ("1", "0") if hasattr(os, "fork") else ("1",)
            for forced in modes:
                with patch.dict(os.environ, {REAL_SUBPROCESS: forced}):
                    for key, args, expected in cases:
                        with self.subTest(forced=forced, key=key):
                            with patch("tests.support.subprocess.run", wraps=subprocess.run) as launched:
                                control = run_home(home, *args, **{key: str(path)})
                                result = run_home(home, *args, **{key: path})
                            self.assertEqual(launched.call_count, 2 if forced == "1" else 0)
                            self.assertEqual(control.returncode, 0, control.stderr)
                            self.assertIn(expected, control.stdout)
                            self.assertEqual(control.stderr, "")
                            self.assertEqual((result.returncode, result.stdout, result.stderr),
                                             (control.returncode, control.stdout, control.stderr))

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

    # Why: #1446, #1187
    def test_startup_sensitive_scans_start_python(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary)
            checkout = copy_checkout(home / "checkout")
            package = home / "with-package" / "stay_safe"
            package.mkdir(parents=True)
            (package / "__init__.py").touch()
            (package / "__main__.py").touch()
            module_cwd = home / "with-module"
            module_cwd.mkdir()
            (module_cwd / "stay_safe.py").touch()
            cases = [
                ("forced", run_home, home, {}, {REAL_SUBPROCESS: "1"}),
                ("custom imports", run_home, home, {"PYTHONPATH": str(ROOT)}, {}),
                ("Python settings", run_home, home, {"PYTHONIOENCODING": "utf-8"}, {}),
                ("LANG", run_home, home, {"LANG": "C"}, {}),
                ("LC_ALL", run_home, home, {"LC_ALL": "C"}, {}),
                ("LD_LIBRARY_PATH", run_home, home, {"LD_LIBRARY_PATH": ""}, {}),
                ("DYLD_LIBRARY_PATH", run_home, home, {"DYLD_LIBRARY_PATH": ""}, {}),
                ("macOS Python launcher", run_home, home, {"__PYVENV_LAUNCHER__": sys.executable}, {}),
                ("Claude Code startup", run_home, home, {"CLAUDECODE": ""}, {}),
                ("network blocked", run_home, home, {"STAY_SAFE_TEST_NO_NETWORK": "1"}, {}),
                ("signed catalog", run_home, home, {"STAY_SAFE_TEST_SIGNED_CATALOG": "1"}, {}),
                ("other checkout", run_checkout, checkout, {"cwd": home}, {}),
                ("package in cwd", run_home, home, {"cwd": package.parent}, {}),
                ("module in cwd", run_home, home, {"cwd": module_cwd}, {}),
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
