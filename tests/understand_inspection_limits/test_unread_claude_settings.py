import json
import os
import shutil
import subprocess
import unittest

from tests.support import ConfigCase, agent_home, closing_line, run_home, hang_guard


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
        subprocess.run(["git", "init", "-q"], cwd=project, env=git_env, capture_output=True, check=True,
                       timeout=hang_guard())
        ignore = project / ".gitignore"
        reports = {}
        for state in ("eligible", "tracked", "ignored"):
            if state == "tracked":
                subprocess.run(["git", "add", "--", local],
                               cwd=project, env=git_env, capture_output=True, check=True, timeout=hang_guard())
            elif state == "ignored":
                subprocess.run(["git", "rm", "--cached", "--", local],
                               cwd=project, env=git_env, capture_output=True, check=True, timeout=hang_guard())
                ignore.write_text(local + "\n", encoding="utf-8")
            structured = run_home(home, "--agent", "claude", "--format", "json", cwd=project,
                                  GIT_CONFIG_NOSYSTEM="1")
            markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=project,
                                GIT_CONFIG_NOSYSTEM="1")
            sarif = run_home(home, "--agent", "claude", "--format", "sarif", cwd=project,
                             GIT_CONFIG_NOSYSTEM="1")
            for result in (structured, markdown, sarif):
                self.assertEqual((result.returncode, result.stderr), (2, closing_line(result.stdout)))
            report = json.loads(structured.stdout)
            self.assertEqual(report["risks"], [])
            reports[state] = report["inspection_gaps"], markdown.stdout, report["scope"], json.loads(sarif.stdout)
        for state in ("tracked", "ignored"):
            with self.subTest(state=state):
                self.assertEqual(reports[state][0], reports["eligible"][0])
                self.assertEqual(reports[state][1], reports["eligible"][1])
                self.assertEqual(reports[state][2], reports["eligible"][2])
                self.assertEqual(reports[state][3], reports["eligible"][3])
        gaps, markdown, scope, sarif = reports["eligible"]
        gap, = gaps
        invocation, = sarif["runs"][0]["invocations"]
        self.assertFalse(invocation["executionSuccessful"])
        notices = invocation["toolExecutionNotifications"]
        with self.subTest(output="shared unread gap"):
            self.assertEqual(gap, "In the starting folder, .claude/settings.local.json is present and was not "
                                  "inspected. It can override settings in the user and shared project files.")
            warning, = [note for note in notices if note["level"] == "warning"]
            self.assertEqual(warning["message"]["text"], gap)
        with self.subTest(output="SARIF help"):
            advice_notes = [note for note in notices if "docs/usage.md#check-git-status-for-local-settings"
                            in note["message"]["text"]]
            self.assertEqual(len(advice_notes), 1)
            advice, = advice_notes
            self.assertEqual(advice["level"], "note")
            self.assertEqual(set(advice), {"level", "message"})
            self.assertNotIn("`", advice["message"]["text"])
            self.assertNotIn("](", advice["message"]["text"])
            self.assertIn("--agent claude --config .claude/settings.local.json", advice["message"]["text"])
        with self.subTest(output="JSON explicit-file command"):
            self.assertEqual(" ".join(scope).count("--agent claude --config .claude/settings.local.json"), 1)
        self.assertIn("the starting folder", markdown)
        self.assertIn("can override the user and shared project settings", markdown)
        self.assertEqual(markdown.count("docs/usage.md#check-git-status-for-local-settings"), 1)
        self.assertEqual(sum("docs/usage.md#check-git-status-for-local-settings" in line
                             for line in scope), 1)
        self.assertIn("--agent claude --config .claude/settings.local.json", markdown)
