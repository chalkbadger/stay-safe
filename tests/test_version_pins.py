import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("set_version", ROOT / "scripts" / "set_version.py")
set_version = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(set_version)


class VersionPinTests(unittest.TestCase):
    def project_version(self):
        text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        return set_version.PROJECT.search(text).group(1)

    def test_every_install_command_names_the_project_version(self):
        self.assertEqual(set_version.problems(self.project_version()), [])

    def test_setting_a_version_rewrites_every_pin_and_nothing_else(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder)
            for name in set_version.FILES:
                (copy / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, copy / name)
            with (copy / "docs/usage.md").open("a", encoding="utf-8") as usage:
                usage.write("\nhttps://github.com/example/upstream/blob/v1.0.0/guide.md\n")
            before = {name: (copy / name).read_text(encoding="utf-8") for name in set_version.FILES}
            set_version.write("9.8.7", copy)
            self.assertEqual(set_version.problems("9.8.7", copy), [])
            current = self.project_version()
            for name, text in before.items():
                changed = (copy / name).read_text(encoding="utf-8")
                self.assertEqual(changed.replace("9.8.7", current), text, name)
                self.assertEqual(changed.count("9.8.7"), set_version.EXPECTED[name], name)

    # Why: #1749
    def test_check_and_set_target_the_editable_stay_safe_lock_pin(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder)
            for name in (*set_version.FILES, "scripts/set_version.py"):
                (copy / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, copy / name)
            lock = copy / "uv.lock"
            other = '[[package]]\nname = "other"\nversion = "0.0.1"\nsource = { editable = "other" }\n'
            package = '[[package]]\nname = "stay-safe"\nversion = "0.0.1"\nsource = { editable = "." }\n'
            lock.write_text(other + package, encoding="utf-8")
            current = self.project_version()
            command = [sys.executable, "scripts/set_version.py", current]
            check = subprocess.run([*command, "--check"], cwd=copy, capture_output=True, text=True, timeout=10)
            self.assertEqual(check.returncode, 1)
            self.assertEqual(check.stderr.strip(), f"uv.lock:7: 0.0.1, expected {current}")
            self.assertEqual(lock.read_text(encoding="utf-8"), other + package)
            subprocess.run(command, cwd=copy, check=True, timeout=10)
            self.assertEqual(lock.read_text(encoding="utf-8"), other + package.replace("0.0.1", current))

    def test_a_stale_pin_is_reported_with_its_file_and_line(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder)
            for name in set_version.FILES:
                (copy / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, copy / name)
            readme = copy / "README.md"
            current = self.project_version()
            zip_pin = f"refs/tags/v{current}.zip"
            text = readme.read_text(encoding="utf-8").replace(zip_pin, "refs/tags/v0.0.1.zip", 1)
            readme.write_text(text, encoding="utf-8")
            wrong = set_version.problems(current, copy)
            self.assertEqual(len(wrong), 1)
            self.assertRegex(wrong[0], r"^README\.md:\d+: 0\.0\.1, expected ")

    def test_a_stale_pypi_install_pin_is_reported_with_its_file_and_line(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder)
            for name in set_version.FILES:
                (copy / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, copy / name)
            usage = copy / "docs/usage.md"
            current = self.project_version()
            pin = f"pipx install stay-safe=={current}"
            text = usage.read_text(encoding="utf-8")
            self.assertIn(pin, text)
            usage.write_text(text.replace(pin, "pipx install stay-safe==0.0.1", 1), encoding="utf-8")
            wrong = set_version.problems(current, copy)
            self.assertEqual(len(wrong), 1)
            self.assertRegex(wrong[0], r"^docs/usage\.md:\d+: 0\.0\.1, expected ")


if __name__ == "__main__":
    unittest.main()
