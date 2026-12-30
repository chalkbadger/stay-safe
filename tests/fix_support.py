import io
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

from stay_safe import cli
from tests.support import ConfigCase, agent_home


class FixCase(ConfigCase):
    def setUp(self):
        super().setUp()
        self.root = self.root.resolve()
        self.home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default","allow":["Bash(python3 *)"]}}')
        self.settings = self.home / ".claude/settings.json"
        self.project = self.root / "project"
        self.project.mkdir()
        self.shared = self.project / ".claude/settings.json"
        self.local = self.shared.with_name("settings.local.json")
        self.shared.parent.mkdir()
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.project)
        env = patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home),
                                      "PATH": os.defpath}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def write(self, path, *rules, ask=()):
        mode = {"defaultMode": "default"} if path == self.settings else {}
        path.write_text(json.dumps({"permissions": {**mode, "allow": list(rules), "ask": list(ask)}}))

    def backups(self):
        return sorted(self.settings.parent.glob(".stay-safe-fix-*"))

    def command(self, *answers, undo=False, name="__main__.py", args=None):
        output = io.StringIO()
        terminal = io.StringIO()
        terminal.isatty = output.isatty = lambda: True
        replies = iter(answers)
        self.questions = []
        def answer():
            self.questions.append(output.getvalue().split("Type yes")[-2].splitlines()[-2:])
            reply = next(replies, "")
            return reply() if callable(reply) else reply
        terminal.readline = answer
        options = args if args is not None else ["fix"] + (["--undo"] if undo else [])
        with patch.object(sys, "stdin", terminal), patch.object(sys, "stdout", output), \
                patch.object(sys, "stderr", output), patch.object(sys, "argv", [name, *options]), \
                patch("termios.tcflush"), patch.object(cli, "discover_runs", wraps=cli.discover_runs) as scans:
            try:
                code = cli.main()
            except SystemExit as error:
                code = error.code
        self.scans = scans.call_count
        return code, output.getvalue()
