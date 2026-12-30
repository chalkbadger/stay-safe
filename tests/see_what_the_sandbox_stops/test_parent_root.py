import json
import os
from unittest.mock import patch

from stay_safe.report import inspect, render
from tests.support import ConfigCase, ReportRuns, ROOT, closing_line, run_checkout


MODE = 'sandbox_mode="workspace-write"\n'
NOTE = "A configured write root includes the parent of the workspace and can cover neighboring folders."


class ParentRootTests(ConfigCase, ReportRuns):
    def setUp(self):
        super().setUp()
        self.parent = self.root.resolve() / "private-parent"
        self.workspace = self.parent / "project"
        self.workspace.mkdir(parents=True)

    def settings(self, *roots, mode=MODE):
        return self.config(mode + "sandbox_workspace_write.writable_roots=" + json.dumps(list(map(str, roots))))

    # Why: #1009
    def test_existing_ancestor_adds_one_boundary_sentence_without_needing_project_files(self):
        with patch.dict(os.environ, {"HOME": str(self.root.resolve())}):
            for root in (self.parent, self.parent.parent, "~/private-parent", "~"):
                report = inspect([self.settings(root, root)], workspace=str(self.workspace))
                for fmt in ("markdown", "plain", "json", "html", "sarif"):
                    output = render(report, fmt)
                    self.assertEqual(output.count(NOTE), 1)
                    self.assertNotIn("private-parent", output)
        home = self.parent / "user-home"
        home.mkdir()
        (self.workspace / ".codex").mkdir()
        path = self.settings(self.parent, self.workspace / ".codex")
        for args in (("--workspace", str(self.workspace)), (f"--workspace={self.workspace}",)):
            run = self.run_cli(*args, "--config", str(path), "--format", "json", env={"HOME": str(home)})
            self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
            report = json.loads(run.stdout)
            self.assertTrue(self.findings_for_rule(report, "writable_project_settings"))
            self.assertEqual(sum(NOTE in gap for gap in report["inspection_gaps"]), 1)

    # Why: #1009
    def test_ambiguous_inactive_and_nonancestor_roots_keep_the_generic_limit(self):
        alias = self.parent / "alias"
        alias.symlink_to(self.workspace, target_is_directory=True)
        child = self.workspace / "child"
        child.mkdir()
        sibling = self.parent / "proj"
        sibling.mkdir()
        for root in (child, sibling, self.workspace, "/other", "private-parent", str(self.parent) + "/.",
                     str(self.parent) + "/missing/..", str(alias) + "/.."):
            report = inspect([self.settings(root)], workspace=str(self.workspace))
            self.assertNotIn(NOTE, render(report))
            self.assertIn("Only a direct grant", " ".join(report["inspection_gaps"]))
        with patch.dict(os.environ, {"HOME": str(self.workspace) + "/.."}):
            report = inspect([self.settings("~")], workspace=self.workspace)
            self.assertNotIn(NOTE, render(report))
            self.assertIn("Only a direct grant", " ".join(report["inspection_gaps"]))
        for workspace in (alias, self.parent / "missing", str(self.parent) + "/./project"):
            self.assertNotIn(NOTE, render(inspect([self.settings(self.parent)], workspace=str(workspace))))
        for mode in ('sandbox_mode="read-only"\n', MODE + 'profile="unknown"\n', 'default_permissions=":workspace"\n'):
            paths = [self.settings(self.parent, mode=mode), self.config(MODE, "second.toml")]
            self.assertNotIn(NOTE, render(inspect(paths, workspace=str(self.workspace))))

    # Why: #1009
    def test_known_parent_keeps_the_gap_for_an_independent_unresolved_home_root(self):
        with patch.dict(os.environ, {"HOME": "relative-home"}):
            report = inspect([self.settings("~/unknown", self.parent)], workspace=self.workspace)
            gaps = report["inspection_gaps"]
            self.assertEqual(sum(NOTE in gap for gap in gaps), 1)
            self.assertTrue(any("HOME is missing or is not absolute" in gap for gap in gaps))
            self.assertNotIn("private-parent", render(report))

    # Why: #1009
    def test_current_directory_workspace_spellings_keep_the_parent_note(self):
        folder = self.workspace / ".codex"
        folder.mkdir()
        path = self.settings(self.parent).rename(folder / "config.toml")
        for cwd, spelling in ((self.workspace, "."), (self.workspace, "./"), (self.parent, "./project"),
                              (self.parent, "project"), (self.parent, str(self.workspace))):
            with self.subTest(workspace=spelling):
                run = run_checkout(ROOT, "--agent", "codex", "--workspace", spelling, "--config", str(path),
                                   "--format", "json", cwd=cwd, env={"HOME": str(self.root.resolve())})
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                self.assertEqual(sum(NOTE in gap for gap in json.loads(run.stdout)["inspection_gaps"]), 1)
                self.assertNotIn("private-parent", run.stdout)
