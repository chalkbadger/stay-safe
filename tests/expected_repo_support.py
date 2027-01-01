import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tests.support import REPORT_BUNDLE, fixture_pythonpath, hang_guard

DRIVER = """
import os, runpy, sys
from pathlib import Path
FORBIDDEN = ('socket.', 'subprocess.', 'os.exec', 'os.spawn', 'os.posix_spawn', 'os.system', 'os.fork',
             'os.forkpty', 'os.startfile', 'webbrowser.', 'urllib.Request', 'http.client.')
def audit(event, args):
    if event.startswith(FORBIDDEN):
        os._exit(82)
sys.addaudithook(audit)
system = os.environ.pop('EXPECT_REPO_TEST_SYSTEM')
try:
    import stay_safe.expected_repo as expected_repo
except ImportError:
    pass
else:
    expected_repo.SYSTEM_CONFIG = Path(system)
if os.environ.pop('EXPECT_REPO_TEST_MODULE', '') != '1':
    sys.argv[0] = 'stay-safe'
runpy.run_module('stay_safe', run_name='__main__')
"""

MATCH = "Expected repository: the configured origin matches."
MISMATCH = "Expected repository: the configured origin differs."
UNKNOWN = "Expected repository: not compared."
GAP = "Expected repository: "
RESULTS = (MATCH, MISMATCH, UNKNOWN)
STARTUP_ACTION = "1. Run a program  the project sets a hook at startup. See --full."
HOOK = {"type": "command", "command": "pwd"}
ORIGIN = '[remote "origin"]\n\turl = https://github.com/{}/demo\n\tfetch = +refs/heads/*:refs/remotes/origin/*\n'
CORE = "[core]\n\trepositoryformatversion = 0\n\tbare = false\n"


class ExpectedRepoCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.home = self.root / "home"
        (self.home / ".claude").mkdir(parents=True)
        (self.home / ".claude" / "settings.json").write_text('{"permissions":{"defaultMode":"default"}}', encoding="utf-8")
        self.system = self.root / "system-gitconfig"
        self.north = self.checkout("north")
        self.northh = self.checkout("northh")

    def checkout(self, owner, config=None):
        project = self.root / owner / "demo"
        (project / ".claude").mkdir(parents=True)
        self.hooks(project, [{"hooks": [HOOK]}])
        git = project / ".git"
        (git / "objects").mkdir(parents=True)
        (git / "refs").mkdir()
        (git / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        self.config(project, CORE + ORIGIN.format(owner) if config is None else config)
        return project

    def hooks(self, project, groups):
        settings = {"hooks": {"SessionStart": groups}} if groups is not None else {}
        (project / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")

    def config(self, project, text):
        path = project / ".git" / "config"
        if isinstance(text, bytes):
            path.write_bytes(text)
        else:
            path.write_bytes(text.encode("utf-8"))

    def run_scan(self, *args, cwd=None, env=None):
        environment = {"HOME": str(self.home), "PATH": os.defpath, "PYTHONPATH": fixture_pythonpath(),
                       "PYTHONUTF8": "1", "STAY_SAFE_TEST_BUNDLE": REPORT_BUNDLE,
                       "EXPECT_REPO_TEST_SYSTEM": str(self.system), **(env or {})}
        return subprocess.run([sys.executable, "-B", "-c", DRIVER, *args], cwd=cwd or self.northh, env=environment,
                              capture_output=True, text=True, timeout=hang_guard(30))

    def scan(self, *args, status, cwd=None, env=None):
        result = self.run_scan(*args, cwd=cwd, env=env)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result

    def assert_private(self, text):
        self.assertNotIn(str(self.root), text)
        lowered = text.lower()
        for word in ("north", "/demo", "git@", "ssh://", "gitlab"):
            self.assertNotIn(word, lowered)

    def assert_once(self, text, result):
        self.assertEqual(text.count(result), 1, text)
        for other in RESULTS:
            if other != result:
                self.assertNotIn(other, text)


def finding_block(markdown):
    block = markdown.split("### Claude Code finding 1\n\n", 1)[1]
    return block.split("\n## ", 1)[0].split("\n### ", 1)[0]


def gap_lines(markdown):
    section = markdown.split("## Claude Code not checked\n\n", 1)[1].split("\n## ", 1)[0]
    return [line for line in section.splitlines() if GAP in line]


def not_checked(reason):
    return f"**Not checked:** {GAP}{reason}"
