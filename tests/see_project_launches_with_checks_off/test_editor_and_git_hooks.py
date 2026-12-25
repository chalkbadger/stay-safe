import json
import os

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, SOURCE_MARKER


TASKS = ".vscode/tasks.json"
CODEX_OPTION = "--dangerously-bypass-approvals-and-sandbox"


class EditorAndGitHookTests(DirectLaunchCase):
    def put(self, name, content, *, executable=False):
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        if executable:
            path.chmod(0o755)
        return path

    def git_metadata(self, config=""):
        self.put(".git/HEAD", "ref: refs/heads/main\n")
        self.put(".git/config", config)

    # Why: #1467
    def test_folder_open_shell_and_process_tasks_show_the_launch_and_clear_after_edits(self):
        self.git_metadata()
        subfolder = self.project / "subfolder"
        subfolder.mkdir()
        fixture = f'''{{
  // Task commands are scanner data.
  "tasks": [
    {{"type":"shell","command":"claude {CLAUDE_OPTION} {SOURCE_MARKER}",
      "runOptions":{{"runOn":"folderOpen"}},}},
    /* Keep line numbers across JSONC comments. */
    {{"type":"process","command":"codex",
      "args":["exec","{CODEX_OPTION}","https://example.invalid/*",],
      "runOptions":{{"runOn":"folderOpen"}},}},
    {{"type":"shell","command":"claude {CLAUDE_OPTION}"}},
    {{"type":"process","command":"echo","args":["x; codex {CODEX_OPTION}"],
      "runOptions":{{"runOn":"folderOpen"}}}},
  ],
}}
'''
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                self.put(TASKS, fixture)
                findings = self.findings(agent)
                self.assertCountEqual([item["entry"] for item in findings],
                                      [f"project-{TASKS}:launch-1", f"project-{TASKS}:launch-2"])
                self.assertCountEqual([item["entry"] for item in self.findings(agent, cwd=subfolder)],
                                      [f"project-../{TASKS}:launch-1", f"project-../{TASKS}:launch-2"])
                markdown = self.scan_project(agent, "markdown")
                for finding, line, tool, option in zip(findings, (4, 7), ("Claude Code", "Codex"),
                                                       (CLAUDE_OPTION, CODEX_OPTION)):
                    self.assertIn(f"Line {line} of `{TASKS}`", finding["explanation"])
                    self.assertIn("VS Code folder-open task", finding["explanation"])
                    self.assertIn(tool, finding["explanation"])
                    self.assertIn(f"Remove `{option}` from this launch and scan again.", finding["advice"])
                    self.assertIn(f"Line {line} of `{TASKS}`", markdown)
                after = fixture.replace(CLAUDE_OPTION, "")
                self.put(TASKS, after)
                remaining, = self.findings(agent)
                self.assertIn(f"Line 7 of `{TASKS}`", remaining["explanation"])
                self.put(TASKS, after.replace('"folderOpen"', '"default"'))
                self.assertEqual(self.findings(agent), [])

    # Why: #1467
    def test_local_hook_path_overrides_default_and_husky_candidates_keep_their_qualification(self):
        self.git_metadata()
        default = ".git/hooks/pre-commit"
        local = "local hooks/pre-commit"
        husky = ".husky/pre-push"
        contents = f"#!/bin/sh\nclaude {CLAUDE_OPTION} {SOURCE_MARKER}\n"
        self.put(".git/hooks/pre-push.sample", contents, executable=True)
        self.put(".git/hooks/unknown", contents, executable=True)
        self.put(".husky/_/pre-push", contents, executable=True)
        if os.name != "nt":
            self.put(".git/hooks/pre-push", contents)
        self.put(default, contents, executable=True)
        self.put(local, contents, executable=True)
        self.put(husky, contents)
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                self.git_metadata()
                self.put(local, contents, executable=True)
                self.put(husky, contents)
                self.assertCountEqual([item["entry"] for item in self.findings(agent)],
                                      [f"project-{default}:launch-1", f"project-{husky}:launch-1"])
                self.git_metadata('[CoRe]\n hooksPath = "local hooks" # local choice\n')
                findings = self.findings(agent)
                self.assertCountEqual([item["entry"] for item in findings],
                                      [f"project-{local}:launch-1", f"project-{husky}:launch-1"])
                for finding, name, label in zip(findings, (local, husky), ("Git hook", "Husky hook candidate")):
                    self.assertIn(f"Line 2 of `{name}`", finding["explanation"])
                    self.assertIn(label, finding["explanation"])
                    self.assertIn(f"Remove `{CLAUDE_OPTION}` from this launch and scan again.", finding["advice"])
                self.assertIn("activation was not checked", findings[1]["explanation"])
                markdown = self.scan_project(agent, "markdown")
                self.assertIn("Husky hook candidate", markdown)
                self.assertIn("activation was not checked", markdown)
                self.put(local, contents.replace(CLAUDE_OPTION, ""), executable=True)
                remaining, = self.findings(agent)
                self.assertEqual(remaining["entry"], f"project-{husky}:launch-1")
                self.put(husky, contents.replace(CLAUDE_OPTION, ""))
                self.assertEqual(self.findings(agent), [])

    # Why: #1467
    def test_task_and_hook_follow_one_local_shell_reference_and_group_shared_locations(self):
        self.git_metadata()
        self.put(TASKS, json.dumps({"tasks": [{
            "type": "shell", "command": "sh helper.sh", "runOptions": {"runOn": "folderOpen"},
        }]}))
        self.put(".git/hooks/pre-commit", "#!/bin/sh\nsh ./helper.sh\n", executable=True)
        self.put("helper.sh", f"#!/bin/sh\nclaude {CLAUDE_OPTION}\nsh second.sh\n")
        self.put("second.sh", f"claude {CLAUDE_OPTION}\n")
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                finding, = self.findings(agent, status=2)
                self.assertEqual(finding["entry"], "project-helper.sh:launch-1")
                for label in ("Line 2 of `helper.sh`", TASKS, ".git/hooks/pre-commit"):
                    self.assertIn(label, finding["explanation"])
                report = self.scan_project(agent, "markdown", status=2)
                self.assertRegex(report, r"Not checked[^\n]*`second\.sh`[^\n]*`helper\.sh`")

    # Why: #1467
    def test_identified_unreadable_or_unsupported_inputs_give_scoped_gaps(self):
        self.git_metadata()
        self.put(".git/hooks/pre-commit", b"\xff", executable=True)
        self.put(TASKS, b"\xff")
        self.put(".husky/pre-push", b"\xff")
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                self.git_metadata()
                self.put(TASKS, b"\xff")
                report = self.scan_project(agent, "markdown", status=2)
                for label in (TASKS, ".git/hooks/pre-commit", ".husky/pre-push"):
                    self.assertRegex(report, rf"Not checked[^\n]*`{label}`")
                self.put(TASKS, json.dumps({"tasks": [
                    {"type": "npm", "script": SOURCE_MARKER, "runOptions": {"runOn": "folderOpen"}},
                ]}))
                self.git_metadata(f"[core]\n hooksPath = ../{SOURCE_MARKER}\n")
                report = self.scan_project(agent, "markdown", status=2)
                self.assertRegex(report, r"Not checked[^\n]*`\.vscode/tasks\.json`[^\n]*tasks\[0\]")
                self.assertRegex(report, r"Not checked[^\n]*`\.git/config`[^\n]*core\.hooksPath")
                self.assertNotRegex(report, r"Not checked[^\n]*`\.git/hooks/pre-commit`")
                self.git_metadata(b"\xff")
                report = self.scan_project(agent, "markdown", status=2)
                self.assertRegex(report, r"Not checked[^\n]*`\.git/config`")

    # Why: #1467
    def test_includes_and_worktree_pointers_leave_hook_selection_unchecked(self):
        contents = f"#!/bin/sh\nclaude {CLAUDE_OPTION}\n"
        self.put(".git/hooks/pre-commit", contents, executable=True)
        self.put("extras.config", "[core]\n hooksPath = extra\n")
        self.put("extra/pre-commit", contents, executable=True)
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                self.git_metadata("[include]\n path = ../extras.config\n")
                self.assertEqual(self.findings(agent, status=2), [])
                self.assertRegex(self.scan_project(agent, "markdown", status=2),
                                 r"Not checked[^\n]*`\.git/config`[^\n]*include")
        original = self.project / ".git"
        original.rename(self.project / "metadata")
        for target in ("metadata", "missing-metadata"):
            self.put(".git", f"gitdir: {target}\n")
            for agent in ("codex", "claude"):
                with self.subTest(agent=agent, target=target):
                    self.assertEqual(self.findings(agent, status=2), [])
                    self.assertRegex(self.scan_project(agent, "markdown", status=2),
                                     r"Not checked[^\n]*`\.git`[^\n]*indirection")

    # Why: #1467
    def test_linked_hook_directory_and_task_inputs_are_named_without_following_the_links(self):
        outside = self.root / SOURCE_MARKER
        outside.mkdir()
        (outside / "pre-commit").write_text(f"#!/bin/sh\nclaude {CLAUDE_OPTION}\n", encoding="utf-8")
        (outside / "tasks.json").write_text(json.dumps({"tasks": [{
            "type": "shell", "command": f"claude {CLAUDE_OPTION}", "runOptions": {"runOn": "folderOpen"},
        }]}), encoding="utf-8")
        self.git_metadata("[core]\n hooksPath = linked-hooks\n")
        (self.project / ".vscode").mkdir()
        try:
            (self.project / "linked-hooks").symlink_to(outside, target_is_directory=True)
            (self.project / TASKS).symlink_to(outside / "tasks.json")
        except OSError as error:
            if os.name != "nt" or error.winerror != 1314:
                raise
            self.skipTest(str(error))
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                self.assertEqual(self.findings(agent, status=2), [])
                report = self.scan_project(agent, "markdown", status=2)
                self.assertRegex(report, r"Not checked[^\n]*`linked-hooks`")
                self.assertRegex(report, r"Not checked[^\n]*`\.vscode/tasks\.json`")
