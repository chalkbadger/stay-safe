import json
import os
import re
import subprocess
import sys
import uuid

from tests.support import ConfigCase, agent_home, fixture_pythonpath, hang_guard


STORY = 'approvals_reviewer = "user"\n'
ACTION = 'Read tokens your terminal passes to commands'
HINT = 'set inherit = "core"'


class TerminalTokens(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, codex=STORY)
        self.user = self.home / ".codex/config.toml"
        self.project = self.root / "project"
        self.project.mkdir()

    def scan(self, *args, status=2):
        name, value = "TOKEN_" + uuid.uuid4().hex, uuid.uuid4().hex
        result = subprocess.run(
            [sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.project,
            env={"HOME": str(self.home), "USERPROFILE": str(self.home), "PATH": os.defpath,
                 "PYTHONPATH": fixture_pythonpath(), "STAY_SAFE_TEST_NO_NETWORK": "1", name: value},
            capture_output=True, text=True, timeout=hang_guard())
        if any(part in result.stdout + result.stderr for part in (name, value)):
            self.fail("Scan environment leaked into report")
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertTrue(result.stdout)
        if "--format" not in args and "--full" not in args:
            lines = (result.stdout + result.stderr).splitlines()
            self.assertLessEqual(len(lines), 24)
            self.assertLessEqual(max(map(len, lines)), 80)
        return result.stdout

    # Why: #1948
    def test_terminal_names_tokens_until_i_restrict_inheritance(self):
        for policy in ("", 'inherit = "core"', 'inherit = "none"'):
            self.config(STORY + ("[shell_environment_policy]\n" + policy if policy else ""), self.user)
            for args in ((), ("--include-private",)):
                with self.subTest(policy=policy, args=args):
                    text = self.scan(*args)
                    self.assertIn("Not checked: 2.", text)
                    self.assertNotIn("Also found", text)
                    if policy:
                        self.assertNotIn(ACTION, text)
                    else:
                        self.assertIn(f"1. {ACTION}  {HINT}", text)
                        self.assertNotIn("didn't find anything risky", text)
