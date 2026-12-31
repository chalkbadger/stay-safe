import os
import re
import shlex
import shutil
import subprocess
import sys
import unittest

from tests.support import ROOT, ConfigCase, closing_line, agent_home, tree_state, fixture_pythonpath, hang_guard


GIT_PATH = os.pathsep.join((os.path.dirname(shutil.which("git")), os.defpath))
LOCAL = ".claude/settings.local.json"


@unittest.skipIf(os.name == "nt", "repository discovery uses the starting folder on Windows")
class LocalSettingsReadOnlyTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        self.repo = self.home / "private-repository"
        self.repo.mkdir()
        self.git(self.repo, "init", "-q")
        self.local(self.repo)

    def local(self, folder):
        (folder / ".claude").mkdir()
        (folder / LOCAL).write_text("PRIVATE-CONTENTS\n")

    def git(self, folder, *args, check=True):
        return subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid", *args],
                              cwd=folder, env={"HOME": str(self.home), "PATH": GIT_PATH, "GIT_CONFIG_NOSYSTEM": "1"},
                              capture_output=True, check=check, timeout=hang_guard()).returncode

    # Why: #618
    def test_ordinary_reports_leave_settings_unopened_and_the_repository_unchanged(self):
        excludes = self.home / ".gitignore_global"
        excludes.write_text("fixture-only-pattern\n")
        (self.repo / "CLAUDE.md").write_text("@.claude/settings.local.json\n")
        (self.repo / ".gitignore").write_text("fixture-only-pattern\n")
        (self.repo / ".git/info/exclude").write_text("fixture-only-pattern\n")
        script = """
import os
import sys
from stay_safe.cli import main
def guard(event, args):
    if event in ("subprocess.Popen", "os.system", "os.exec", "os.posix_spawn"):
        raise AssertionError("ran a program")
    if event == "open" and isinstance(args[0], (str, bytes)):
        filename = os.path.basename(os.fsdecode(args[0]))
        if filename in ("settings.local.json", ".gitignore_global", ".gitignore", "exclude"):
            raise AssertionError(f"opened a file outside discovery: {filename}")
sys.addaudithook(guard)
raise SystemExit(main(sys.argv[1:]))
"""
        for configured_ignore in (excludes, self.repo / LOCAL):
            self.git(self.repo, "config", "core.excludesFile", str(configured_ignore))
            before = tree_state(self.repo, excludes)
            for kind in ("markdown", "json", "sarif"):
                with self.subTest(configured_ignore=configured_ignore.name, kind=kind):
                    result = subprocess.run([sys.executable, "-B", "-c", script, "--agent", "claude", "--format", kind],
                                            cwd=self.repo, env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath(),
                                                                "GIT_CONFIG_NOSYSTEM": "1"}, capture_output=True,
                                            text=True, timeout=hang_guard())
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertEqual(result.stderr, closing_line(result.stdout))
                    self.assertIn(LOCAL, result.stdout)
                    self.assertNotIn(str(self.home), result.stdout)
                    self.assertNotIn("PRIVATE-CONTENTS", result.stdout)
            self.assertEqual(tree_state(self.repo, excludes), before)

    # Why: #618
    def test_usage_status_checks_run_with_the_configured_filesystem_monitor_disabled(self):
        self.git(self.repo, "config", "core.fsmonitor", "PRIVATE-nonexistent-monitor")
        (self.repo / ".gitignore").write_text(LOCAL + "\n")
        usage = (ROOT / "docs" / "usage.md").read_text(encoding="utf-8")
        commands = [shlex.split(line) for line in re.findall(r"^git .*settings\.local\.json$", usage, re.MULTILINE)]
        self.assertEqual(commands, [
            ["git", "-c", "core.fsmonitor=false", "ls-files", "--error-unmatch", "--", LOCAL],
            ["git", "-c", "core.fsmonitor=false", "check-ignore", "-q", "--", LOCAL],
        ])
        before = tree_state(self.repo)
        for command, code in zip(commands, (1, 0)):
            result = subprocess.run(command, cwd=self.repo, env={"HOME": str(self.home), "PATH": GIT_PATH,
                                                                  "GIT_CONFIG_NOSYSTEM": "1"}, capture_output=True,
                                    text=True, timeout=hang_guard())
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertNotIn("PRIVATE-", result.stderr)
        self.assertEqual(tree_state(self.repo), before)
