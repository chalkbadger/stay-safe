import shutil
import subprocess
import sys

from tests.support import ConfigCase, ROOT, hang_guard


class GitCase(ConfigCase):
    def git(self, root, *args):
        return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c",
                                        "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false", *args],
                                       cwd=root, text=True, stderr=subprocess.PIPE, timeout=hang_guard(60)).strip()

    def checkout(self, name="checkout"):
        target = self.root / name
        ignore_common = shutil.ignore_patterns(".git", ".claude", "__pycache__")
        ignore_root = shutil.ignore_patterns("tests", "build", "dist", "*.egg-info")

        def ignore(directory, names):
            ignored = ignore_common(directory, names)
            if directory == str(ROOT):
                ignored.update(ignore_root(directory, names))
            return ignored

        shutil.copytree(ROOT, target, ignore=ignore)
        self.git(target, "init", "-b", "main")
        self.git(target, "add", ".")
        self.git(target, "commit", "-m", "Fixture baseline")
        return target

    def run_cli(self, checkout, config, format_name="json"):
        return subprocess.run([sys.executable, "-B", "-m", "stay_safe", "--config", str(config), "--format", format_name],
                              cwd=checkout, text=True, capture_output=True, timeout=hang_guard())
