import json
import os
import shutil
import subprocess
import unittest

from tests.support import ConfigCase, agent_home, closing_line, run_home


@unittest.skipIf(os.name == "nt", "repository local settings use the starting folder on Windows")
class UnreadClaudeSettingsTests(ConfigCase):
    # Why: #618
    def test_the_unread_copy_report_is_the_same_whether_eligible_ignored_or_tracked(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        project = self.root / "project"
        (project / ".claude").mkdir(parents=True)
        local = ".claude/settings.local.json"
        (project / local).write_text("{}", encoding="utf-8")
        git_env = {"HOME": str(home), "PATH": os.pathsep.join((os.path.dirname(shutil.which("git")), os.defpath)),
                   "GIT_CONFIG_NOSYSTEM": "1"}
        subprocess.run(["git", "init", "-q"], cwd=project, env=git_env, capture_output=True, check=True, timeout=10)
        ignore = project / ".gitignore"
        reports = {}
        for state in ("eligible", "tracked", "ignored"):
            if state == "tracked":
                subprocess.run(["git", "add", "--", local],
                               cwd=project, env=git_env, capture_output=True, check=True, timeout=10)
            elif state == "ignored":
                subprocess.run(["git", "rm", "--cached", "--", local],
                               cwd=project, env=git_env, capture_output=True, check=True, timeout=10)
                ignore.write_text(local + "\n", encoding="utf-8")
            structured = run_home(home, "--agent", "claude", "--format", "json", cwd=project,
                                  GIT_CONFIG_NOSYSTEM="1")
            markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=project,
                                  GIT_CONFIG_NOSYSTEM="1")
            for result in (structured, markdown):
                self.assertEqual((result.returncode, result.stderr), (2, closing_line(result.stdout)))
            report = json.loads(structured.stdout)
            self.assertEqual(report["risks"], [])
            reports[state] = report["inspection_gaps"], markdown.stdout, report["scope"]
        for state in ("tracked", "ignored"):
            with self.subTest(state=state):
                self.assertEqual(reports[state][0], reports["eligible"][0])
                self.assertEqual(reports[state][1], reports["eligible"][1])
                self.assertEqual(reports[state][2], reports["eligible"][2])
        gap, = reports["eligible"][0]
        self.assertEqual(gap, ".claude/settings.local.json is present and was not inspected. "
                              "It can override settings in the user and shared project files.")
        markdown = reports["eligible"][1]
        self.assertIn("the starting folder", markdown)
        self.assertIn("can override the user and shared project settings", markdown)
        self.assertEqual(markdown.count("docs/usage.md#check-git-status-for-local-settings"), 1)
        self.assertEqual(sum("docs/usage.md#check-git-status-for-local-settings" in line
                             for line in reports["eligible"][2]), 1)
        self.assertIn("--agent claude --config .claude/settings.local.json", markdown)
