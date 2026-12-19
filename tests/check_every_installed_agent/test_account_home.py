import io
import json
import os
import pwd
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from stay_safe.cli import main
from tests.support import ConfigCase, agent_home

CODEX = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
CLAUDE = json.dumps({"permissions": {"defaultMode": "bypassPermissions"}})
BOTH = ("--agent", "codex", "--agent", "claude")


class AccountHomeTests(ConfigCase):
    def scan(self, home, *args, **env):
        folder = self.root / "project"
        folder.mkdir(exist_ok=True)
        account = pwd.struct_passwd(("name", "x", os.getuid(), os.getgid(), "", str(home), "/bin/sh"))
        output, previous = io.StringIO(), os.getcwd()
        with patch.dict(os.environ, env, clear=True), patch("pwd.getpwuid", return_value=account), \
                redirect_stdout(output), redirect_stderr(io.StringIO()):
            if "HOME" not in env:
                self.assertEqual(Path.home(), home)
            os.chdir(folder)
            try:
                code = main([*args, "--format", "json"])
            finally:
                os.chdir(previous)
        reports = json.loads(output.getvalue())
        reports = reports.get("reports", [reports])
        return code, [report.get("harness") for report in reports], [
            risk["rule"] for report in reports if report.get("harness") == "Claude Code" for risk in report["risks"]]

    # Why: #560
    def test_an_unset_home_finds_the_claude_settings_in_the_account_home(self):
        home = agent_home(self.root, codex=CODEX, claude=CLAUDE)
        expected = self.scan(home, HOME=str(home))
        self.assertEqual(expected[1:], (["Codex", "Claude Code"],
                                       ["commands_without_prompts", "unsandboxed_reads", "global_instructions_writable"]))
        for args in ((), BOTH):
            with self.subTest(args=args):
                self.assertEqual(self.scan(home, *args), expected)

    # Why: #560
    def test_an_empty_home_does_not_use_the_account_home(self):
        home = agent_home(self.root, codex=CODEX, claude=CLAUDE)
        for args in ((), BOTH):
            with self.subTest(args=args):
                self.assertEqual(self.scan(home, *args, HOME="")[2], [])
