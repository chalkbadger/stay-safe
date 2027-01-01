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

    # Why: #1975
    def test_mcp_labels_point_to_full_until_the_last_auto_setting_clears(self):
        server = ('approval_policy = "on-request"\n' + STORY + '[mcp_servers.jotter]\n'
                  'command = "python3"\nargs = ["~/jotter-mcp/server.py"]\n')
        prompt = 'default_tools_approval_mode = "prompt"\n'
        tool = '[mcp_servers.jotter.tools.delete_note]\napproval_mode = "auto"\n'
        for suffix, shown, count in (("", True, 1), (prompt, False, 1), (prompt + tool, True, 1),
                                     (tool, True, 1), (prompt + tool.replace("auto", "prompt"), False, 1),
                                     ('default_tools_approval_mode = "writes"', False, 2)):
            self.config(server + suffix, self.user)
            for args in ((), ("--include-private",), ("--config", str(self.user))):
                with self.subTest(suffix=suffix, args=args):
                    text = self.scan(*args)
                    self.assertIn(f"Also found: {count} more.", text)
                    self.assertIn(ACTION, text)
                    self.assertNotIn("daemon restart", text)
                    self.assertNotIn("approval_mode", text)
                    self.assertEqual(text.splitlines().count("Codex may use tools without asking if their server calls them safe. See --full."), int(shown))

    # Why: #1975
    def test_shared_mcp_row_keeps_the_two_agent_actions_and_remaining_counts(self):
        rules = ["Bash(python3 *)", "Bash(git push *)", "Bash(rm *)"]
        (self.home / ".claude").mkdir()
        self.config(json.dumps({"permissions": {"defaultMode": "default", "allow": rules}}),
                    self.home / ".claude/settings.json")
        servers = STORY + '[mcp_servers."team.notes"]\ncommand="notes"\n[mcp_servers.archive]\ncommand="archive"\n'
        args = "--agent", "codex", "--agent", "claude"
        self.config(servers + 'default_tools_approval_mode="prompt"\n', self.user)
        single = self.scan(*args)
        self.config(servers, self.user)
        text = self.scan(*args)
        self.assertEqual(text, single)
        self.assertEqual(text.count('Codex may use tools without asking if their server calls them safe. See --full.'), 1)
        for part in ("1. Claude: Run any code", "2. Claude: Publish code", "3. Claude: Delete files",
                     "1 more like these. 2 other findings.", "Back up once", "Undo:", "--full"):
            self.assertIn(part, text)

    # Why: #1975
    def test_mcp_labels_as_the_only_finding_keep_the_incomplete_notice(self):
        self.config('approval_policy = "on-request"\n' + STORY + '[mcp_servers.jotter]\n'
                    'url = "https://notes.example.invalid/mcp"\n[shell_environment_policy]\ninherit = "core"\n', self.user)
        text = self.scan()
        self.assertIn("Some checks are incomplete.", text)
        self.assertIn("Not checked: 1.", text)
        self.assertIn("Codex may use tools without asking if their server calls them safe. See --full.", text)
        self.assertNotIn("Also found", text)
        self.assertNotIn("didn't find anything risky", text)
