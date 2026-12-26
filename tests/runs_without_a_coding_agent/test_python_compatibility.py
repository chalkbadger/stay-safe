import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tests.support import ROOT, hang_guard


class PythonCompatibilityTests(unittest.TestCase):
    # Why: #339
    def test_supported_python_reports_valid_and_malformed_codex_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            home = root / "home"
            home.mkdir()
            config = root / "config.toml"
            sample = (ROOT / "tests/runs_without_a_coding_agent/sample.toml").read_text(encoding="utf-8")
            toml_1_1_status = 0 if sys.version_info >= (3, 15) else 2
            cases = [(sample, 0), ('approval_policy = [', 2), (sample.replace("never", r"\x6eever"), toml_1_1_status)]
            for value, status in cases:
                with self.subTest(value=value):
                    config.write_text(value, encoding="utf-8")
                    args = ["-I", "-B", "-S", str(ROOT / "stay_safe"), "--config", str(config), "--format", "json"]
                    env = {"HOME": str(home), "PATH": os.defpath}
                    run = subprocess.run([sys.executable, *args], cwd=root, env=env, capture_output=True,
                                         timeout=hang_guard(20))
                    self.assertEqual(run.returncode, status, run.stderr)
                    self.assertTrue(run.stdout, run.stderr)
                    report = json.loads(run.stdout)
                    self.assertEqual(report["file_inspection"], "complete for supported fields" if status == 0 else "incomplete")
                    if status == 0:
                        policy, = [item for item in report["catalog"] if item["name"] == "approval_policy"]
                        self.assertEqual(policy["observations"], ["never"])
                    else:
                        self.assertIn("not valid TOML", " ".join(report["inspection_gaps"]))
                    self.assertEqual(list(home.iterdir()), [])
                    reference = os.environ.get("STAY_SAFE_REFERENCE_PYTHON")
                    if reference:
                        control = subprocess.run([reference, *args], cwd=root, env=env, capture_output=True,
                                                 timeout=hang_guard(20))
                        self.assertEqual((run.stdout, run.returncode), (control.stdout, control.returncode))
