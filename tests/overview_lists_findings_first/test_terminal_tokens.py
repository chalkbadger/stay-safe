import json
import os
import subprocess
import sys
import uuid

from tests.support import ConfigCase, ROOT, agent_home, copy_checkout, fixture_pythonpath, hang_guard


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
        checkout = copy_checkout(self.root / "copy") if "--save" in args else ROOT
        result = subprocess.run(
            [sys.executable, "-B", "-m", "stay_safe", *args], cwd=self.project,
            env={"HOME": str(self.home), "USERPROFILE": str(self.home), "PATH": os.defpath,
                 "PYTHONPATH": fixture_pythonpath(checkout), "STAY_SAFE_TEST_NO_NETWORK": "1", name: value},
            capture_output=True, text=True, timeout=hang_guard())
        report = (checkout / "stay-safe-report.html").read_text(encoding="utf-8") if "--save" in args else result.stdout
        if any(part in report + result.stdout + result.stderr for part in (name, value)):
            self.fail("Scan environment leaked into report")
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertTrue(result.stdout)
        if "--format" not in args and "--full" not in args:
            lines = (result.stdout + result.stderr).splitlines()
            self.assertLessEqual(len(lines), 24)
            self.assertLessEqual(max(map(len, lines)), 80)
        return report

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

    # Why: #1948
    def test_combined_screen_counts_tokens_after_existing_actions(self):
        server = {"mcpServers": {"forge": {"type": "http", "url": "https://api.githubcopilot.com/mcp/"}}}
        self.config(json.dumps(server), self.home / ".claude.json")
        for rules in (["mcp__forge__get_file_contents"], ["Bash(python3 *)", "Bash(git push *)", "Bash(rm *)"]):
            data = {"permissions": {"defaultMode": "default", "allow": rules}}
            path = self.home / ".claude/settings.json"
            path.parent.mkdir(exist_ok=True)
            self.config(json.dumps(data), path)
            for args in ((), ("--include-private",)):
                text = self.scan("--agent", "codex", "--agent", "claude", *args)
                self.assertNotIn("Also found", text)
                if len(rules) == 1:
                    self.assertIn("1. Claude: Read a GitHub repository file", text)
                    self.assertIn(f"2. Codex: {ACTION}  {HINT}", text)
                else:
                    self.assertIn("1. Claude: Run any code", text)
                    self.assertIn("2. Claude: Publish code", text)
                    self.assertIn("3. Claude: Delete files", text)
                    self.assertIn("1 more like these.", text)
                    self.assertNotIn(ACTION, text)
                    self.assertIn("Inherited environment variables", self.scan("--agent", "codex", "--agent", "claude", *args, "--full"))

    # Why: #1948
    def test_selected_project_needs_explicit_all_and_invalid_policy_keeps_gap(self):
        path = self.project / ".codex/config.toml"
        path.parent.mkdir()
        args = "--workspace", str(self.project), "--config", str(path)
        for policy, expected in (("", False), ('shell_environment_policy.inherit="all"', True),
                                 ('shell_environment_policy={inherit="invalid"}', False)):
            self.config(STORY + policy, path)
            text = self.scan(*args)
            self.assertEqual(ACTION in text, expected)
            self.assertIn("Not checked:", text)
            if "invalid" in policy:
                self.assertIn("Not checked: whether commands get your environment variables", self.scan(*args, "--full"))

    # Why: #1948
    def test_filtered_and_default_snapshots_share_one_action_but_keep_both_sources(self):
        filtered = STORY + 'approval_policy="on-request"\nsandbox_mode="read-only"\nshell_environment_policy.ignore_default_excludes=false'
        self.assertIn(ACTION, self.scan("--config", str(self.config(filtered)), status=0))
        first = self.config(STORY, "one.toml")
        second = self.config(STORY + 'shell_environment_policy={inherit="all", ignore_default_excludes=false, set={}}',
                             "two.toml")
        args = "--config", str(first), "--config", str(second)
        self.assertIn(ACTION, self.scan("--agent", "codex", "--config", str(second)))
        text = self.scan(*args)
        self.assertEqual(text.count(ACTION), 1)
        self.assertNotIn("Also found", text)
        self.assertIn("Not checked: 5.", text)
        for options in (("--full",), ("--format", "markdown"), ("--full", "--save"),
                        ("--format", "json"), ("--format", "sarif")):
            detail = self.scan(*args, *options)
            self.assertIn("environment_inheritance", detail)
            for number in (1, 2):
                self.assertIn(f"config-{number}:shell_environment_policy", detail)
            if options == ("--full",):
                self.assertIn('[shell_environment_policy]', detail)
                self.assertIn('inherit = "core"', detail)
                self.assertIn("ignore_default_excludes: false (explicit)", detail)
                self.assertIn("final environment not checked", detail)
