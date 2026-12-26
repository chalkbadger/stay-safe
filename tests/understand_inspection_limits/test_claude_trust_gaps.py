import json
import subprocess
import sys

from tests.support import ROOT, ConfigCase, agent_home, closing_line, run_home, hang_guard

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

    # Why: #923
    def test_the_lookup_budget_keeps_confirmed_absences_and_broad_marks_after_the_limit(self):
        base = self.project.resolve()
        projects = {str(base / f"missing-{number}"): {TRUST: True} for number in range(129)}
        projects[str(self.home.resolve())] = {TRUST: True}
        for marked, expected, limited in (
                (dict(list(projects.items())[:128]), 128, False), (projects, 128, True)):
            with self.subTest(marks=len(marked)):
                self.account.write_text(json.dumps({"projects": marked}), encoding="utf-8")
                run = self.scan()
                report = json.loads(run.stdout)
                count = f"{expected} marked paths are missing on this computer"
                observations = [note for entry in report["catalog"] for note in entry["observations"]]
                self.assertTrue(any(note.startswith(count) for note in observations), observations)
                gaps = report["inspection_gaps"]
                markdown = self.scan("markdown")
                self.assertIn(count, markdown.stdout)
                if limited:
                    self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                    self.assertTrue(any("lookup limit" in gap for gap in gaps), gaps)
                    self.assertIn("lookup limit", markdown.stdout)
                    self.assertIn("your home folder", markdown.stdout)
                    self.assertTrue(any("your home folder" in risk["explanation"] for risk in report["risks"]))
                    self.assertIn("records 130 folders marked as trusted in total", markdown.stdout)
                else:
                    self.assertEqual((run.returncode, run.stderr, gaps), (0, "", []))

    # Why: #923
    def test_invalid_paths_and_failed_metadata_checks_are_not_confirmed_missing(self):
        base = self.project.resolve()
        denied = base / "seed-denied"
        link = base / "seed-link"
        missing = base / "seed-missing"
        invalid = str(base / "seed-invalid") + "\x00"
        ambiguous = str(base / "seed-ambiguous" / ".." / "seed-unchecked")
        target = base / "seed-real-directory"
        target.mkdir()
        (target / "seed-present-child").mkdir()
        linked_parent = base / "seed-linked-directory"
        linked_parent.symlink_to(target, target_is_directory=True)
        mark = {TRUST: True}
        self.account.write_text(json.dumps({"projects": {
            str(denied): mark, str(link): mark, str(missing): mark, invalid: mark, ambiguous: mark,
            str(linked_parent / "seed-present-child"): mark,
            str(linked_parent / "seed-missing-child"): mark,
        }}), encoding="utf-8")
        script = """
import stat
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from stay_safe.cli import main

original = Path.lstat
denied, link = map(Path, sys.argv[1:])
def lstat(path):
    if path == denied:
        raise PermissionError("seed-private-error")
    if path == link:
        return SimpleNamespace(st_mode=stat.S_IFLNK)
    return original(path)

with patch.object(Path, "lstat", lstat):
    sys.exit(main(["--agent", "claude", "--format", "json"]))
"""
        run = subprocess.run([sys.executable, "-B", "-c", script, str(denied), str(link)], cwd=self.project,
                             env={"HOME": str(self.home), "PYTHONPATH": str(ROOT)},
                             text=True, capture_output=True, timeout=hang_guard())
        report = json.loads(run.stdout)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertEqual(run.stderr, closing_line(run.stdout))
        gap, = report["inspection_gaps"]
        self.assertIn("6 marked paths could not be checked", gap)
        self.assertIn("1 marked path is missing on this computer", run.stdout)
        for value in ("seed-denied", "seed-link", "seed-missing", "seed-invalid", "seed-ambiguous", "seed-private-error",
                      "seed-real-directory", "seed-present-child"):
            self.assertNotIn(value, run.stdout + run.stderr)
