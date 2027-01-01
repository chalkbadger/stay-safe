from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests.support import ROOT

DRIVER = """
import os, runpy, sys
read_only = os.environ.pop('DESTINATION_TEST_READ_ONLY', '') == '1'
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
CHANGES = {'os.rename', 'os.remove', 'os.mkdir', 'os.rmdir', 'os.chmod', 'os.chown', 'os.link', 'os.symlink',
           'os.truncate', 'os.utime', 'os.chflags', 'os.lchmod', 'os.lchown'}
NETWORK = ('socket.', 'subprocess.', 'os.exec', 'os.spawn', 'os.posix_spawn', 'os.system', 'os.fork',
           'os.forkpty', 'os.startfile', 'webbrowser.', 'urllib.Request', 'http.client.')
def audit(event, args):
    if event.startswith(NETWORK):
        os._exit(82)
    if read_only:
        if event == 'open' and len(args) > 2 and (
                isinstance(args[1], str) and any(c in args[1] for c in 'wax+')
                or isinstance(args[2], int) and args[2] & WRITE_FLAGS):
            os._exit(84)
        if event in CHANGES:
            os._exit(84)
sys.addaudithook(audit)
sys.argv[0] = 'stay-safe'
runpy.run_module('stay_safe', run_name='__main__')
"""

GATEWAY = ["Someone else could control what your agent does.",
           "This project can send Claude's requests through another server,",
           "which could change its replies and the commands it runs.",
           "",
           "  .claude/settings.json: ANTHROPIC_BASE_URL",
           "",
           "Don't recognize these? Remove them before you start Claude here."]
SCOPE = ("This compares ANTHROPIC_BASE_URL in this project's .claude/settings.json only.\n"
         "User, local and managed settings, --settings and your shell can also set it.")
NEXT = ["Save or replace your review: stay-safe destination save",
        "Delete your review: stay-safe destination delete"]
ADDED = ["This project now sets a model address. It set none at your saved review."]
CHANGED = ["The project's model destination changed since your saved review."]
SAME = ["This project's model destination is the same as at your saved review.",
        "Only scheme, host and port were compared. The rest of the address can differ."]
SAME_NONE = ["This project sets no model address, as at your saved review."]
REMOVED = ["This project no longer sets a model address. It set one at your saved review."]
NO_REVIEW = "Comparison unavailable: there is no saved review for this project."
STORE_FAILED = "Comparison unavailable: the saved review failed its safety checks."
MISSING = "Comparison unavailable: .claude/settings.json is missing."
UNREADABLE = "Comparison unavailable: .claude/settings.json couldn't be read as a JSON object."
VALUE = "Comparison unavailable: ANTHROPIC_BASE_URL isn't an http(s) address with a host."
OTHER = "Comparison unavailable: .claude/settings.json sets another model address name."
LINKED = "Comparison unavailable: .claude is a link to another folder."
SAVED = ["Saved a private review of this project's model destination. No address is kept.",
         "Compare later: stay-safe destination",
         "Delete it: stay-safe destination delete"]
NOT_SAVED_STORE = "Not saved: the private review folder or file failed its safety checks.\n"
NOT_DELETED_STORE = "Not deleted: the private review folder or file failed its safety checks.\n"
LOCATION = "run this from the project folder."
DELETED = "Deleted the saved review for this project.\n"
NOTHING_TO_DELETE = "There is no saved review for this project.\n"
STORE = ".stay-safe-destinations"


def comparison(result, *, warning=True, names=None):
    lines = [*result, "", SCOPE]
    if warning:
        block = list(GATEWAY)
        if names:
            block[4] = "  .claude/settings.json: " + ", ".join(names)
        lines += ["", *block]
    return "\n".join([*lines, "", *NEXT]) + "\n"


class DestinationCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.home = self.root / "home"
        self.home.mkdir(mode=0o755)
        self.project = self.root / "projects" / "checkout"
        (self.project / ".claude").mkdir(parents=True)
        self.store = self.home / STORE

    def settings(self, value=None, *, raw=None, project=None):
        path = (project or self.project) / ".claude" / "settings.json"
        if raw is not None:
            path.write_text(raw, encoding="utf-8")
        elif value is None:
            path.unlink(missing_ok=True)
        else:
            path.write_text(json.dumps({"env": value} if isinstance(value, dict)
                                       else {"env": {"ANTHROPIC_BASE_URL": value}}), encoding="utf-8")

    def run_command(self, *args, read_only=False, cwd=None, home=None):
        env = {"HOME": str(home or self.home), "PATH": os.defpath, "PYTHONPATH": str(ROOT), "PYTHONUTF8": "1"}
        if read_only:
            env["DESTINATION_TEST_READ_ONLY"] = "1"
        return subprocess.run([sys.executable, "-B", "-c", DRIVER, *args], cwd=cwd or self.project, env=env,
                              capture_output=True, text=True, timeout=30)

    def destination(self, *args, status=0, read_only=None, cwd=None, home=None):
        if read_only is None:
            read_only = not args
        result = self.run_command("destination", *args, read_only=read_only, cwd=cwd, home=home)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result

    def compare(self, status, **kwargs):
        result = self.destination(status=status, **kwargs)
        self.assertEqual(result.stderr, "")
        return result.stdout

    def save(self, **kwargs):
        result = self.destination("save", **kwargs)
        self.assertEqual((result.stdout, result.stderr), ("\n".join(SAVED) + "\n", ""))

    def store_files(self):
        return sorted(os.listdir(self.store)) if self.store.exists() else []

    def inline(self, *args, cwd=None):
        out, err = io.StringIO(), io.StringIO()
        previous = Path.cwd()
        os.chdir(cwd or self.project)
        try:
            with patch.dict(os.environ, {"HOME": str(self.home)}), patch.object(sys, "argv", ["stay-safe"]), \
                    redirect_stdout(out), redirect_stderr(err):
                from stay_safe.cli import main
                status = main(["destination", *args])
        finally:
            os.chdir(previous)
        return status, out.getvalue(), err.getvalue()

    def scan(self, *args, checkout=ROOT):
        env = {"HOME": str(self.home), "PATH": os.defpath, "PYTHONPATH": str(checkout), "PYTHONUTF8": "1"}
        return subprocess.run([sys.executable, "-B", "-c", DRIVER, *args], cwd=self.project, env=env,
                              capture_output=True, text=True, timeout=120)
