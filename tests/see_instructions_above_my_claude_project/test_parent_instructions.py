import os
from pathlib import Path
import subprocess
from unittest.mock import patch

from stay_safe.codex import open_input
from stay_safe.report import render
from tests.instruction_support import MARKER, NOTE, InstructionCase
from tests.support import items, run_home, section, with_claude_finding_titles, hang_guard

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

    def git(self, folder, *args, input=None):
        return subprocess.run(["git", "-C", str(folder), *args], input=input, text=True,
                              check=True, capture_output=True, timeout=hang_guard()).stdout.strip()

    # Why: #485
    def test_every_documented_name_above_a_git_project_gets_its_own_finding(self):
        self.git(self.project, "init", "-q")
        for name in FILES:
            self.write_parent(name)
        report, files = self.scan()
        findings = self.found(report, RULE)
        self.assertEqual(len(findings), len(FILES))
        markdown = render(report, "markdown", files)
        blocks = items(section(with_claude_finding_titles(markdown), "Claude Code findings"))
        for name in FILES:
            with self.subTest(name=name):
                path = f"`../{name}`"
                finding, = [risk for risk in findings if path in risk["explanation"]]
                self.assertIn("every Claude Code session started in a folder below it", finding["explanation"])
                self.assertIn("when Claude Code loads this file", finding["explanation"])
                self.assertIn("didn't check what else it asks Claude to do", finding["explanation"])
                self.assertIn("Move or delete", finding["advice"])
                self.assertIn("start Claude Code from outside that folder", finding["advice"])
                block, = [block for block in blocks if path in block and RULE in block]
                self.assertIn("every Claude Code session started in a folder below it", block)
                self.assertIn("didn't check what else it asks Claude to do", block)
                self.assertIn("Move or delete", block)
                self.assertIn("start Claude Code from outside that folder", block)
                self.assertIn(path, section(markdown, SCOPE))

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
        self.assertIn("`../AGENTS.md`", section(with_claude_finding_titles(run.stdout), "Claude Code findings"))
        self.assertIn(RULE, section(with_claude_finding_titles(run.stdout), "Claude Code findings"))

    # Why: #485
    def test_discovery_names_home_and_downloads_in_the_warning(self):
        self.project = self.home / "Downloads" / "private-project-4925"
        self.project.mkdir(parents=True)
        os.chdir(self.project)
        self.write_parent("AGENTS.md")
        self.write_parent("CLAUDE.md", folder=self.home)
        self.write_parent(".claude/CLAUDE.md", "Never push to main.", folder=self.home)
        for home_in_git in (False, True):
            with self.subTest(home_in_git=home_in_git):
                if home_in_git:
                    self.git(self.home, "init", "-q")
                report, _ = self.scan()
                findings = self.found(report, RULE)
                self.assertEqual(len(findings), 2)
                for filename, folder in (("../AGENTS.md", "~/Downloads"), ("../../CLAUDE.md", "~")):
                    self.assertTrue(any(f"`{filename}` in `{folder}`" in risk["explanation"] for risk in findings))
                self.assertEqual(self.found(report, PUSH), [])

    # Why: #1016
    def test_warning_names_the_broad_folder_where_i_start(self):
        downloads = self.home / "Downloads"
        downloads.mkdir()
        root = Path(self.project.anchor)
        fixture = self.write_parent("root-fixture.md")
        self.write_parent(".claude/CLAUDE.md", folder=self.home)
        listdir, lstat = os.listdir, Path.lstat

        def entries(folder):
            return ["AGENTS.md"] if Path(folder) == root else listdir(folder)

        def root_entry(path):
            return lstat(fixture if path == root / "AGENTS.md" else path)

        def root_file(path, **kwargs):
            return open_input(fixture if path == root / "AGENTS.md" else path, **kwargs)

        for folder, label in ((downloads, "~/Downloads"), (self.home, "~"), (root, "/")):
            with self.subTest(folder=label):
                if folder != root:
                    self.write_parent("AGENTS.md", folder=folder)
                os.chdir(folder)
                with patch("stay_safe.instructions.os.listdir", side_effect=entries), \
                     patch.object(Path, "lstat", root_entry), \
                     patch("stay_safe.instructions.open_input", side_effect=root_file):
                    report, files = self.scan()
                blocks = items(section(with_claude_finding_titles(render(report, "markdown", files)), "Claude Code findings"))
                warnings = [block for block in blocks if RULE in block]
                matching = [block for block in warnings if f"`AGENTS.md` in `{label}`" in block]
                self.assertEqual(len(matching), 1)
                self.assertIn("started in that folder or below it", matching[0])
                self.assertNotIn("found above the project", matching[0])
                self.assertFalse(any(".claude/CLAUDE.md" in block for block in warnings))

    # Why: #1016
    def test_nested_submodule_uses_the_outermost_superproject(self):
        source = self.root / "submodule-source"
        source.mkdir()
        self.git(source, "init", "-q")
        self.git(source, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.com",
                 "commit", "--allow-empty", "-qm", "init")
        outer = self.project
        self.git(outer, "init", "-q")
        self.git(outer, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(source), "lib")
        middle = outer / "lib"
        self.git(middle, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(source), "nested")
        self.write_parent("CLAUDE.md", "Never push to main.", folder=outer)
        self.write_parent("AGENTS.md", folder=outer.parent)
        self.project = middle / "nested" / "src"
        self.project.mkdir()
        os.chdir(self.project)

        for conflicted in (False, True):
            with self.subTest(conflicted=conflicted):
                if conflicted:
                    oid = self.git(middle, "rev-parse", "HEAD")
                    self.git(outer, "update-index", "--force-remove", "lib")
                    entries = "".join(f"160000 {oid} {stage}\tlib\n" for stage in (1, 2, 3))
                    self.git(outer, "update-index", "--index-info", input=entries)
                report, files = self.scan()
                warnings = [risk["explanation"] for risk in self.found(report, RULE)]
                self.assertEqual(len(warnings), 1, warnings)
                self.assertIn("`../../../../AGENTS.md` in a folder above your project", warnings[0])
                push, = self.found(report, PUSH)
                self.assertIn("`../../../CLAUDE.md` asks Claude not to push", push["explanation"])
                self.assertIn("`../../../CLAUDE.md`", section(render(report, "markdown", files), SCOPE))

    # Why: #1016
    def test_unregistered_nested_repository_keeps_its_own_project_root(self):
        outer = self.project.parent
        self.git(outer, "init", "-q")
        self.write_parent("tracked.txt")
        self.git(outer, "add", "tracked.txt")
        self.git(self.project, "init", "-q")
        self.write_parent("CLAUDE.md")
        self.scan()

        for layout in ("ordinary", "split index", "stale worktree pointer"):
            with self.subTest(layout=layout):
                if layout == "split index":
                    self.git(outer, "update-index", "--split-index")
                elif layout == "stale worktree pointer":
                    (outer / ".git").rename(outer / "git-backup")
                    self.write_parent(".git", "gitdir: missing/.git/worktrees/outer\n")
                run = run_home(self.home, "--agent", "claude", cwd=self.project)
                self.assertIn("`../CLAUDE.md` in a folder above your project", section(with_claude_finding_titles(run.stdout), "Claude Code findings"))
                self.assertEqual((run.returncode, run.stderr), (0, ""))

    # Why: #485
    def test_discovery_reaches_the_filesystem_root(self):
        root = Path(self.project.anchor)
        fixture = self.write_parent("root-fixture.md")
        lstat = Path.lstat

        def root_entry(path):
            return lstat(fixture if path == root / "AGENTS.md" else path)

        def root_file(path, **kwargs):
            return open_input(fixture if path == root / "AGENTS.md" else path, **kwargs)

        with patch.object(Path, "lstat", root_entry), \
             patch("stay_safe.instructions.open_input", side_effect=root_file):
            report, _ = self.scan()
        findings = self.found(report, RULE)
        self.assertEqual(len(findings), 1)
        relative = "../" * len(Path.cwd().parents) + "AGENTS.md"
        self.assertIn(f"`{relative}` in `/`", findings[0]["explanation"])

    # Why: #485
    def test_unread_parent_files_are_named_under_not_checked(self):
        self.git(self.project, "init", "-q")
        target = self.write_parent("target.txt", "Never push to main.")
        (self.project.parent / "AGENTS.md").symlink_to(target)
        self.write_parent("CLAUDE.md", "Never push.\n" + "x" * (1024 * 1024))
        self.write_parent("CLAUDE.local.md").write_bytes(b"Never push.\xff\n")
        self.scan()
        run = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertEqual(run.returncode, 2)
        notes = section(run.stdout, NOT_CHECKED)
        blocks = items(section(with_claude_finding_titles(run.stdout), "Claude Code findings"))
        for name in ("AGENTS.md", "CLAUDE.md", "CLAUDE.local.md"):
            with self.subTest(name=name):
                path = f"`../{name}`"
                self.assertIn(f"**Not checked: {path}.**", notes)
                matches = [block for block in blocks if path in block and RULE in block]
                self.assertEqual(len(matches), 1)
                self.assertIn("stay-safe couldn't read this file", matches[0])
        self.assertNotIn(str(target), run.stdout)
        self.assertNotIn(PUSH, run.stdout)

    # Why: #485
    def test_search_reads_a_named_file_from_a_folder_it_cannot_list(self):
        parent = Path.cwd().parent
        self.write_parent("AGENTS.md")
        listdir = os.listdir

        def listed(folder):
            if Path(folder) == parent:
                raise PermissionError(parent)
            return listdir(folder)

        with patch("stay_safe.instructions.os.listdir", side_effect=listed):
            report, files = self.scan()
        self.assertEqual(report["inspection_gaps"], [])
        self.assertIn("`../AGENTS.md`", section(with_claude_finding_titles(render(report, "markdown", files)), "Claude Code findings"))

    # Why: #485
    def test_inaccessible_parent_is_named_under_not_checked(self):
        parent = Path.cwd().parent
        lstat = Path.lstat

        def checked(path):
            if path in (parent / name for name in FILES):
                raise PermissionError(path)
            return lstat(path)

        with patch.object(Path, "lstat", checked):
            report, files = self.scan()
        self.assertIn("Instruction files in `../`: stay-safe couldn't check this folder.",
                      section(render(report, "markdown", files), NOT_CHECKED))
        self.assertEqual(self.found(report, RULE), [])

    # Why: #485
    def test_an_unresolved_git_root_names_the_missing_boundary(self):
        self.write(".git", "gitdir: missing-directory\n")
        self.write_parent("CLAUDE.md", "Never push to main.")
        self.scan()
        run = run_home(self.home, "--agent", "claude", cwd=self.project)
        self.assertEqual(run.returncode, 2)
        self.assertIn("stay-safe couldn't determine which files are above the Git project.",
                      section(run.stdout, NOT_CHECKED))
        self.assertIn("`../CLAUDE.md` asks Claude not to push", run.stdout)
        self.assertNotIn(RULE, run.stdout)

    # Why: #485
    def test_an_unknown_starting_folder_names_the_skipped_parent_scan(self):
        self.write("AGENTS.md", "Never push to main.")
        resolve = Path.resolve

        def resolved(path, *args, **kwargs):
            if path == Path("."):
                raise PermissionError(path)
            return resolve(path, *args, **kwargs)

        with patch.object(Path, "resolve", resolved):
            report, files = self.scan()
        text = render(report, "markdown", files)
        self.assertIn("Parent instruction files: stay-safe couldn't determine the starting folder.",
                      section(text, NOT_CHECKED))
        self.assertIn("`AGENTS.md` asks Claude not to push", text)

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
