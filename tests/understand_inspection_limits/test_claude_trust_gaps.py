import json
import subprocess

from tests.support import ConfigCase, agent_home, closing_line, run_home

TRUST = "hasTrustDialogAccepted"
TOTAL = "`~/.claude.json` records 1 folder marked as trusted in total."


class ClaudeTrustGapTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.require_no_system_folder()
        self.home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        self.project = self.root / "workspace"
        self.project.mkdir()
        self.account = self.home / ".claude.json"

    def scan(self, format_name="json"):
        return run_home(self.home, "--agent", "claude", "--format", format_name, cwd=self.project)

    def trust_observations(self, report):
        return [note for entry in report["catalog"] if entry["kind"] == "workspace trust"
                for note in entry["observations"]]

    # Why: #481
    def test_invalid_trust_values_leave_the_report_incomplete_without_counting_as_marks(self):
        project = str(self.project.resolve())
        other = str((self.root / "other").resolve())
        marked = str((self.root / "marked").resolve())
        for key, values in ((project, ("true", 1, None, [], {"seed-raw-value": True})), (other, ("false",))):
            for value in values:
                with self.subTest(key=key, value=value):
                    self.account.write_text(json.dumps({"projects": {marked: {TRUST: True}, key: {TRUST: value}}}),
                                            encoding="utf-8")
                    run = self.scan()
                    report = json.loads(run.stdout)
                    self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                    self.assertEqual(report["file_inspection"], "incomplete")
                    gap, = report["inspection_gaps"]
                    for text in (TRUST, "~/.claude.json", "Boolean"):
                        self.assertIn(text, gap)
                    expected = [TOTAL]
                    if key == other:
                        expected.insert(0, "`~/.claude.json` records no trust mark for this project.")
                    self.assertEqual(self.trust_observations(report), expected)
                    if value == "true":
                        markdown = self.scan("markdown").stdout
                        self.assertIn(TOTAL, markdown)
                        self.assertIn("Not checked: workspace trust", markdown)
                        self.assertNotIn("records no trust mark for this project", markdown)

    # Why: #481
    def test_an_unresolved_project_key_keeps_the_git_gap_and_reports_only_the_total(self):
        subprocess.run(["git", "init", "-q", str(self.project)], check=True)
        (self.project / ".git" / "HEAD").unlink()
        self.account.write_text(json.dumps({"projects": {str(self.project.resolve()): {TRUST: True}}}),
                                encoding="utf-8")
        run = self.scan()
        report = json.loads(run.stdout)
        gaps = [gap for gap in report["inspection_gaps"] if gap.startswith("local-mcp: ")]
        self.assertEqual(len(gaps), 1, gaps)
        gap = gaps[0]
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        self.assertIn("git metadata", gap)
        self.assertIn("trust mark", gap)
        self.assertEqual(self.trust_observations(report), [TOTAL])

    # Why: #481
    def test_a_malformed_projects_map_explains_why_the_mark_and_total_are_unavailable(self):
        self.account.write_text('{"projects":[1]}', encoding="utf-8")
        for unresolved in (False, True):
            with self.subTest(unresolved=unresolved):
                if unresolved:
                    subprocess.run(["git", "init", "-q", str(self.project)], check=True)
                    (self.project / ".git" / "HEAD").unlink()
                run = self.scan()
                report = json.loads(run.stdout)
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                gaps = [gap for gap in report["inspection_gaps"] if gap.startswith("local-mcp: ")]
                self.assertEqual(len(gaps), 1, gaps)
                for words in ("this project's trust mark", "couldn't count trust marks"):
                    self.assertIn(words, gaps[0])
                    self.assertIn(words, self.scan("markdown").stdout)
                self.assertEqual(self.trust_observations(report), [])

    # Why: #481
    def test_a_malformed_current_entry_explains_the_missing_mark_and_keeps_the_total(self):
        other = str((self.root / "other").resolve())
        projects = {str(self.project.resolve()): "invalid entry", other: {TRUST: True}}
        self.account.write_text(json.dumps({"projects": projects}), encoding="utf-8")
        run = self.scan()
        report = json.loads(run.stdout)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        gap, = report["inspection_gaps"]
        self.assertIn("couldn't check this project's trust mark", gap)
        self.assertNotIn("couldn't count trust marks", gap)
        self.assertEqual(self.trust_observations(report), [TOTAL])

    # Why: #481
    def test_a_missing_or_unreadable_account_file_gives_no_trust_result(self):
        for content in (None, '{"projects":'):
            with self.subTest(content=content):
                if content is not None:
                    self.account.write_text(content, encoding="utf-8")
                run = self.scan()
                report = json.loads(run.stdout)
                self.assertEqual(self.trust_observations(report), [])
                if content is None:
                    self.assertEqual((run.returncode, run.stderr, report["inspection_gaps"]), (0, "", []))
                else:
                    self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                    gap, = report["inspection_gaps"]
                    self.assertIn("~/.claude.json", gap)
                    self.assertIn("trust marks", gap)
