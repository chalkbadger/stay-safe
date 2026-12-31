import ast
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tests.support import FEEDBACK, ROOT, hang_guard

SAMPLE = ROOT / "tests" / "runs_without_a_coding_agent" / "sample.toml"
OLD_PYTHON = """import collections, json, runpy, sys
way, version = sys.argv.pop(1), sys.argv.pop(1)
sys.version = version + " (default, simulated) [Clang 13.0.0]"
sys.version_info = collections.namedtuple("version_info", "major minor micro releaselevel serial")(
    *map(int, version.split(".")), "final", 0)
try:
    if way == "module":
        runpy.run_module("stay_safe", run_name="__main__", alter_sys=True)
    else:
        runpy.run_path("stay_safe", run_name="__main__")
    status = 0
except SystemExit as stop:
    status = stop.code
print(json.dumps(sorted(name for name in sys.modules if name == "tomllib" or name.startswith("stay_safe."))))
sys.exit(status)
"""
TOO_OLD = "stay-safe needs Python 3.9 or newer; this is Python 3.8.20. "
FAKE = "#!/bin/sh\necho started > \"$(dirname \"$0\")/started-$(basename \"$0\")\"\n"


def run(*args, env=None):
    return subprocess.run([sys.executable, "-B", *args], cwd=ROOT, env=env or {}, text=True, capture_output=True,
                          timeout=hang_guard(20))


def old_python(way, path, version="3.8.20"):
    return run("-c", OLD_PYTHON, way, version, "--config", str(SAMPLE), env={"PATH": path})


def commands(folder, executable, plain=()):
    folder = Path(folder)
    for name in executable:
        (folder / name).write_text(FAKE, encoding="utf-8")
        (folder / name).chmod(0o755)
    for name in plain:
        (folder / name).write_text(FAKE, encoding="utf-8")
        (folder / name).chmod(0o644)
    return str(folder)


class PythonEntryTests(unittest.TestCase):
    def test_running_the_folder_without_m_gives_the_same_report_and_exit_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            for args in (["--full", "--config", str(SAMPLE)], ["--config", str(SAMPLE), "--format", "json"],
                         ["--full", "--config", str(Path(tmp) / "missing.toml")], ["--unknown"], ["--help"]):
                with self.subTest(args=args):
                    module = run("-m", "stay_safe", *args)
                    folder = run("stay_safe", *args)
                    self.assertEqual((folder.returncode, folder.stdout, folder.stderr),
                                     (module.returncode, module.stdout, module.stderr))
        sample = run("stay_safe", "--full", "--config", str(SAMPLE))
        self.assertEqual((sample.returncode, sample.stderr), (0, ""))
        self.assertIn("/blob/", sample.stdout)

    # Why: #350
    def test_too_old_python_names_the_newest_python_on_the_path_and_exits_1(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second, \
                tempfile.TemporaryDirectory() as third:
            (Path(third) / "python3.13").mkdir()
            path = (commands(first, ["python3", "python3.10", "python3.11"], plain=["python3.13"]) + ":" + third
                    + ":" + commands(second, ["python3.12", "python3.11"]))
            for way in ("module", "folder"):
                with self.subTest(way=way):
                    result = old_python(way, path)
                    self.assertEqual((result.returncode, result.stderr, result.stdout),
                                     (1, TOO_OLD + "Rerun your original command using python3.12 as the interpreter.\n" + FEEDBACK, "[]\n"))
            for name in ("python3.9", "python3.10"):
                with tempfile.TemporaryDirectory() as only:
                    commands(only, [name])
                    result = old_python("folder", only)
                    self.assertEqual((result.returncode, result.stderr, result.stdout),
                                     (1, TOO_OLD + f"Rerun your original command using {name} as the interpreter.\n"
                                      + FEEDBACK, "[]\n"))
                    self.assertFalse((Path(only) / ("started-" + name)).exists())
            commands(second, ["python3.13"])
            result = old_python("module", path)
            self.assertEqual((result.returncode, result.stderr), (1, TOO_OLD + "Rerun your original command using python3.13 as the interpreter.\n" + FEEDBACK))
            self.assertEqual(sorted(p.name for p in [*Path(first).iterdir(), *Path(second).iterdir()]
                                    if p.name.startswith("started-")), [])

    # Why: #350
    def test_too_old_python_without_a_recognized_command_links_setup_and_exits_1(self):
        install = "Select or install a supported Python: https://github.com/chalkbadger/stay-safe/blob/main/docs/usage.md#python-setup\n" + FEEDBACK
        with tempfile.TemporaryDirectory() as folder:
            path = commands(folder, ["python3", "python3.8", "python3.14", "python3.15"]) + ":/" + "a" * 5000
            for way in ("module", "folder"):
                with self.subTest(way=way):
                    result = old_python(way, path)
                    self.assertEqual((result.returncode, result.stderr, result.stdout), (1, TOO_OLD + install, "[]\n"))
                with self.subTest(way=way, version="3.7.17"):
                    result = old_python(way, path, "3.7.17")
                    self.assertEqual((result.returncode, result.stderr, result.stdout),
                                     (1, "stay-safe needs Python 3.9 or newer; this is Python 3.7.17. " + install,
                                      "[]\n"))

    def test_version_check_precedes_scanner_imports_and_parses_as_python_3_8(self):
        with tempfile.TemporaryDirectory() as folder:
            for way in ("module", "folder"):
                with self.subTest(way=way):
                    result = old_python(way, folder)
                    self.assertEqual((result.returncode, result.stdout), (1, "[]\n"))
        for name in ("__init__.py", "__main__.py"):
            with self.subTest(name=name):
                tree = ast.parse((ROOT / "stay_safe" / name).read_text(encoding="utf-8"), filename=name,
                                 feature_version=(3, 8))
                newer = [type(node).__name__ for node in ast.walk(tree)
                         if isinstance(node, (ast.JoinedStr, ast.AnnAssign))
                         or isinstance(node, ast.arg) and node.annotation is not None
                         or isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.returns is not None]
                self.assertEqual(newer, [])
