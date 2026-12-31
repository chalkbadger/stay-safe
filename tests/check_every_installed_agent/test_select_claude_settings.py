import re
import shlex
import subprocess
import sys

from tests.support import ConfigCase, ROOT, agent_home, run_home, hang_guard


class ClaudeSettingsCommandTests(ConfigCase):
    # Why: #356
    def test_report_command_finds_the_selected_files_credential_helper(self):
        home = agent_home(self.root)
        advice = run_home(home, "--agent", "claude", cwd=self.root)
        commands = re.findall(r"^`?(python3 -m stay_safe [^`\n]+)`?$", advice.stdout, re.MULTILINE)
        self.assertTrue(commands, advice.stdout)
        (self.root / "settings.json").write_text('{"apiKeyHelper":"example-helper","permissions":{"defaultMode":"default"}}', encoding="utf-8")
        for command in commands:
            result = subprocess.run([sys.executable, *shlex.split(command)[1:], "--full"], cwd=self.root, text=True, capture_output=True,
                                    timeout=hang_guard(), env={"HOME": str(home), "PYTHONPATH": str(ROOT)})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Claude Code can run the command in `apiKeyHelper`", result.stdout)

    # Why: #356
    def test_help_explains_agent_selection_and_independent_files(self):
        result = run_home(agent_home(self.root), "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        help_text = " ".join(result.stdout.split())
        self.assertIn("--config reads Codex settings by default. For Claude Code settings, add --agent claude.", help_text)
        self.assertIn("repeat for more files", help_text)
        self.assertIn("independently", help_text)
