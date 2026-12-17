import json

from tests.agent_selection_support import HOOK, LINE, ClaudeHookReportCase
from tests.support import closing_line, agent_home, run_home


class ProjectAgentSelectionTests(ClaudeHookReportCase):
    def test_a_project_hook_is_reported_without_a_claude_home(self):
        home = agent_home(self.root)
        folder = self.root / "repo"
        (folder / ".claude").mkdir(parents=True)
        (folder / ".claude" / "settings.json").write_text(json.dumps(HOOK), encoding="utf-8")
        run, report = self.run_json(home, folder)
        self.assertEqual(self.result(run, report),
                         (0, "", "Claude Code", [("settings-1:hooks", "configured_program")], []))
        self.assertEqual(report["sources_read"], ["settings-1"])
        self.assertEqual(self.catalog(report, "hooks"), {"settings-1": ["command withheld", LINE, "project settings"]})

        claude = json.loads(run_home(home, "--agent", "claude", "--format", "json", cwd=folder).stdout)
        self.assertEqual(claude["inspection_gaps"], ["Claude Code home: ~/.claude was not found; only the project's "
                                                     ".claude/settings.json was inspected."])
        self.assertEqual(len(claude["risks"]), 1)
        self.assertNotIn("seed", json.dumps(claude) + run.stdout)

    def test_without_agent_homes_or_a_project_file_the_codex_fallback_still_runs(self):
        home = agent_home(self.root)
        empty = self.root / "elsewhere"
        empty.mkdir()
        run = run_home(home, "--format", "json", cwd=empty)
        self.assertEqual((run.returncode, run.stderr, json.loads(run.stdout)["harness"]), (2, closing_line(run.stdout), "Codex"))

        (self.root / "with-codex").mkdir()
        home = agent_home(self.root / "with-codex", codex='approval_policy = "untrusted"\n')
        folder = self.root / "repo"
        (folder / ".claude").mkdir(parents=True)
        (folder / ".claude" / "settings.json").write_text(json.dumps(HOOK), encoding="utf-8")
        reports = json.loads(run_home(home, "--format", "json", cwd=folder).stdout)["reports"]
        self.assertEqual([report["harness"] for report in reports], ["Codex", "Claude Code"])

    # Why: #512
    def test_workspace_keeps_the_codex_report_beside_claude_code_settings(self):
        settings = '{"permissions":{"defaultMode":"default"}}'
        folder = self.root / "repo"
        (folder / ".claude").mkdir(parents=True)
        (folder / ".claude" / "settings.json").write_text(settings, encoding="utf-8")
        empty = self.root / "empty"
        empty.mkdir()
        (self.root / "with-claude").mkdir()
        for home, cwd in ((agent_home(self.root), folder),
                          (agent_home(self.root / "with-claude", claude=settings), empty)):
            with self.subTest(cwd=cwd.name):
                run = run_home(home, "--workspace", ".", "--format", "json", cwd=cwd)
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                reports = json.loads(run.stdout).get("reports", [])
                self.assertEqual([report["harness"] for report in reports], ["Codex", "Claude Code"])
                self.assertIn("No default Codex configuration file was found.", json.dumps(reports[0]))
