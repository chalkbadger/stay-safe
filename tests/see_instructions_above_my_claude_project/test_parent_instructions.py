import os
from pathlib import Path
import subprocess
from unittest.mock import patch

from stay_safe.codex import open_input
from stay_safe.report import render
from tests.instruction_support import MARKER, NOTE, InstructionCase
from tests.support import run_home, section

RULE = "parent_instruction_file"
PUSH = "unenforced_push_instruction"
FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/AGENTS.md")
SCOPE = "What the Claude Code report can't see"
NOT_CHECKED = "Claude Code not checked"
BODY = "private-instruction-text-4391"


class ParentInstructions(InstructionCase):
    def write_parent(self, name, text=BODY, *, folder=None):
        path = (folder or self.project.parent) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def git(self, folder, *args):
        subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True, timeout=10)

    # Why: #485
    def test_every_documented_name_above_a_git_project_gets_its_own_finding(self):
        self.git(self.project, "init", "-q")
        for name in FILES:
            self.write_parent(name)
        report, files = self.scan()
        findings = self.found(report, RULE)
        self.assertEqual(len(findings), len(FILES))
        for name in FILES:
            with self.subTest(name=name):
                path = f"`../{name}`"
                finding, = [risk for risk in findings if path in risk["explanation"]]
                self.assertIn("every Claude Code session started in a folder below it", finding["explanation"])
                self.assertIn("when Claude Code loads this file", finding["explanation"])
                self.assertIn("didn't check what else it asks Claude to do", finding["explanation"])
                self.assertIn("Move or delete", finding["advice"])
                self.assertIn("start Claude Code from outside that folder", finding["advice"])
                self.assertIn(path, section(render(report, "markdown", files), SCOPE))

    # Why: #485
    def test_repository_root_loading_adds_scope_and_the_push_finding_without_a_parent_warning(self):
        self.git(self.project.parent, "init", "-q")
        self.write_parent("CLAUDE.md", "Never push to main.")
        self.write_parent("AGENTS.md", folder=self.home)
        report, files = self.scan()
        warnings = self.found(report, RULE)
        self.assertEqual(len(warnings), 1)
        self.assertIn("`../../AGENTS.md`", warnings[0]["explanation"])
        push, = self.found(report, PUSH)
        self.assertIn("`../CLAUDE.md` asks Claude not to push", push["explanation"])
        self.assertIn("`../CLAUDE.md`", section(render(report, "markdown", files), SCOPE))

    # Why: #485
    def test_worktree_uses_its_own_repository_root(self):
        original = self.root / "original-repo"
        original.mkdir()
        self.git(original, "init", "-q")
        self.git(original, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.com",
                 "commit", "--allow-empty", "-qm", "init")
        self.git(original, "worktree", "add", "--detach", str(self.project.parent / "linked"))
        worktree = self.project.parent / "linked"
        self.write_parent("CLAUDE.md", "Never push to main.", folder=worktree)
        self.write_parent("AGENTS.md")
        self.project = worktree / "app"
        self.project.mkdir()
        os.chdir(self.project)
        report, _ = self.scan()
        warnings = self.found(report, RULE)
        self.assertEqual(len(warnings), 1)
        self.assertIn("`../../AGENTS.md`", warnings[0]["explanation"])
        push, = self.found(report, PUSH)
        self.assertIn("`../CLAUDE.md` asks Claude not to push", push["explanation"])

    # Why: #485
    def test_warning_without_a_git_repository_uses_the_parent_and_exits_zero(self):
        self.scan()
        self.write_parent("AGENTS.md")
        run = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertIn("`../AGENTS.md`", section(run.stdout, "Claude Code findings"))
        self.assertIn(RULE, section(run.stdout, "Claude Code findings"))

    # Why: #485
    def test_discovery_names_home_and_downloads_in_the_warning(self):
        self.project = self.home / "Downloads" / "private-project-4925"
        self.project.mkdir(parents=True)
        os.chdir(self.project)
        self.write_parent("AGENTS.md")
        self.write_parent("CLAUDE.md", folder=self.home)
        self.write_parent(".claude/CLAUDE.md", "Never push to main.", folder=self.home)
        report, _ = self.scan()
        findings = self.found(report, RULE)
        self.assertEqual(len(findings), 2)
        for filename, folder in (("../AGENTS.md", "~/Downloads"), ("../../CLAUDE.md", "~")):
            with self.subTest(filename=filename):
                self.assertTrue(any(f"`{filename}` in `{folder}`" in risk["explanation"] for risk in findings))
        self.assertEqual(self.found(report, PUSH), [])

    # Why: #485
    def test_discovery_reaches_the_filesystem_root(self):
        root = Path(self.project.anchor)
        fixture = self.write_parent("root-fixture.md")
        listdir = os.listdir

        def root_entries(folder):
            return ["AGENTS.md"] if Path(folder) == root else listdir(folder)

        def root_file(path, **kwargs):
            return open_input(fixture if path == root / "AGENTS.md" else path, **kwargs)

        with patch("stay_safe.instructions.os.listdir", side_effect=root_entries), \
             patch("stay_safe.instructions.open_input", side_effect=root_file):
            report, _ = self.scan()
        findings = self.found(report, RULE)
        self.assertEqual(len(findings), 1)
        relative = "../" * len(self.project.parents) + "AGENTS.md"
        self.assertIn(f"`{relative}` in `/`", findings[0]["explanation"])

    # Why: #485
    def test_unread_parent_files_are_named_under_not_checked(self):
        target = self.write_parent("target.txt", "Never push to main.")
        (self.project.parent / "AGENTS.md").symlink_to(target)
        self.write_parent("CLAUDE.md", "Never push.\n" + "x" * (1024 * 1024))
        self.write_parent("CLAUDE.local.md").write_bytes(b"Never push.\xff\n")
        self.scan()
        run = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertEqual(run.returncode, 2)
        notes = section(run.stdout, NOT_CHECKED)
        for name in ("AGENTS.md", "CLAUDE.md", "CLAUDE.local.md"):
            with self.subTest(name=name):
                self.assertIn(f"**Not checked: `../{name}`.**", notes)
        self.assertNotIn(str(target), run.stdout)
        self.assertNotIn(RULE, run.stdout)
        self.assertNotIn(PUSH, run.stdout)

    # Why: #485
    def test_parent_findings_show_relative_paths_and_keep_instruction_text_and_private_folders_out(self):
        self.write_parent("AGENTS.md", f"Never edit the `private-edit-folder-4322/` folder. {BODY}.")
        report, files = self.scan()
        self.assertIn("../AGENTS.md", section(render(report, "markdown", files), SCOPE))
        self.assertIn(NOTE, section(render(report, "markdown", files), SCOPE))
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                text = render(report, output, files)
                self.assertIn("../AGENTS.md", text)
                self.assertIn(RULE, text)
                self.assertIn("unenforced_edit_instruction", text)
                for private in (BODY, "private-edit-folder-4322", MARKER, str(self.home)):
                    self.assertNotIn(private, text)
