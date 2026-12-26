import json
import os
import re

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
        fixture = f'''{{"version":"2.0.0",
  // Task commands are scanner data.
  "tasks": [
    {{"label":"Shell","type":"shell","command":"claude {CLAUDE_OPTION} {SOURCE_MARKER}",
      "runOptions":{{"runOn":"folderOpen"}},}},
    /* Keep line numbers across JSONC comments. */
    {{"label":"Process","type":"process","command":"codex",
      "args":["exec","{CODEX_OPTION}","https://example.invalid/*",],
      "runOptions":{{"runOn":"folderOpen"}},}},
    {{"label":"Manual","type":"shell","command":"claude {CLAUDE_OPTION}"}},
    {{"label":"Literal","type":"process","command":"echo","args":["x; codex {CODEX_OPTION}"],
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
                    self.assertIn(f"Remove `{option}` and rescan.", finding["advice"])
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
                    self.assertIn(f"Remove `{CLAUDE_OPTION}` and rescan.", finding["advice"])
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
            "label": "Helper", "type": "shell", "command": "sh helper.sh", "runOptions": {"runOn": "folderOpen"},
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
                                     r"Not checked[^\n]*`\.git`[^\n]*Git hooks[^\n]*indirection")

    # Why: #1467
    def test_linked_hook_directory_and_task_inputs_are_named_without_following_the_links(self):
        outside = self.root / SOURCE_MARKER
        outside.mkdir()
        (outside / "pre-commit").write_text(f"#!/bin/sh\nclaude {CLAUDE_OPTION}\n", encoding="utf-8")
        (outside / "tasks.json").write_text(json.dumps({"tasks": [{
            "label": "Shell", "type": "shell", "command": f"claude {CLAUDE_OPTION}", "runOptions": {"runOn": "folderOpen"},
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

    # Why: #1467
    def test_task_uses_its_configured_runtime_and_reports_an_unlabeled_folder_open_task_as_unchecked(self):
        options = {"runOn": "folderOpen"}
        command = f"claude {CLAUDE_OPTION}"
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                task = {"label": "Run checks", "command": command, "runOptions": options}
                self.put(TASKS, json.dumps({"tasks": [task]}))
                self.assertEqual(self.findings(agent), [])
                self.put(TASKS, json.dumps({"type": "shell", "tasks": [task]}))
                finding, = self.findings(agent)
                self.assertIn("VS Code folder-open task", finding["explanation"])
                self.put(TASKS, json.dumps({"tasks": [{"type": "shell", "command": command, "runOptions": options}]}))
                self.assertEqual(self.findings(agent, status=2), [])
                self.assertRegex(self.scan_project(agent, "markdown", status=2),
                                 r"Not checked[^\n]*`\.vscode/tasks\.json`[^\n]*tasks\[0\][^\n]*label")

    # Why: #1467
    def test_shell_task_arguments_require_unambiguous_words_but_process_arguments_stay_literal(self):
        self.git_metadata()
        for agent in ("codex", "claude"):
            for command, args in (
                ("echo", ["first", "&&", "echo", "second"]),
                ("echo", ["*.txt"]),
                ("echo", ["'word'"]),
                ("echo", ["two words"]),
                ("echo first", ["second"]),
            ):
                with self.subTest(agent=agent, command=command, args=args):
                    task = {"label": "Check", "type": "shell", "command": command, "args": args,
                            "runOptions": {"runOn": "folderOpen"}}
                    self.put(TASKS, json.dumps({"tasks": [task]}))
                    report = self.scan_project(agent, "markdown", status=2)
                    self.assertRegex(report, r"Not checked[^\n]*`\.vscode/tasks\.json`[^\n]*tasks\[0\]"
                                             r"[^\n]*Shell commands with args need simple words\.")
                    self.assertEqual(self.findings(agent, status=2), [])
                    task["type"] = "process"
                    self.put(TASKS, json.dumps({"tasks": [task]}))
                    self.assertEqual(self.findings(agent), [])
            with self.subTest(agent=agent, args="literal launch"):
                self.put(TASKS, json.dumps({"tasks": [{
                    "label": "Check", "type": "shell", "command": "claude", "args": [CLAUDE_OPTION],
                    "runOptions": {"runOn": "folderOpen"},
                }]}))
                finding, = self.findings(agent)
                self.assertEqual(finding["entry"], f"project-{TASKS}:launch-1")
                self.assertIn(CLAUDE_OPTION, finding["advice"])

    # Why: #1467
    def test_non_root_tasks_and_push_hooks_do_not_resolve_scripts_from_the_project_root(self):
        self.git_metadata()
        self.put("helper.sh", f"claude {CLAUDE_OPTION}\n")
        self.put("sub/helper.sh", "echo ok\n")
        self.put(TASKS, json.dumps({"tasks": [{
            "label": "Check", "type": "shell", "command": "sh helper.sh",
            "options": {"cwd": "${workspaceFolder}/sub"}, "runOptions": {"runOn": "folderOpen"},
        }]}))
        hook = ".git/hooks/pre-receive"
        self.put(hook, "#!/bin/sh\nsh helper.sh\n", executable=True)
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                report = self.scan_project(agent, "markdown", status=2)
                for path in (TASKS, hook):
                    self.assertRegex(report, rf"Not checked[^\n]*`{re.escape(path)}`[^\n]*unchecked working directory")
                self.assertEqual(self.findings(agent, status=2), [])

    # Why: #1467
    def test_task_and_hook_launches_share_markdown_by_tool_and_keep_structured_findings(self):
        self.git_metadata()
        self.put("package.json", json.dumps({"scripts": {"check": f"codex {CODEX_OPTION}"}}))
        self.put(TASKS, json.dumps({"tasks": [{
            "label": "Open", "type": "shell", "command": f"claude {CLAUDE_OPTION}",
            "runOptions": {"runOn": "folderOpen"},
        }]}))
        git_hook = ".git/hooks/pre-commit"
        husky_hook = ".husky/pre-push"
        self.put(git_hook, f"#!/bin/sh\ncodex {CODEX_OPTION}\n", executable=True)
        self.put(husky_hook, f"#!/bin/sh\nclaude {CLAUDE_OPTION}\n")
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                expected = (
                    (TASKS, "Line 1", "VS Code folder-open task", "Claude Code", CLAUDE_OPTION),
                    (git_hook, "Line 2", "Git hook", "Codex", CODEX_OPTION),
                    (husky_hook, "Line 2", "Husky hook candidate", "Claude Code", CLAUDE_OPTION),
                )
                markdown = self.scan_project(agent, "markdown")
                report = json.loads(self.scan_project(agent, "json"))
                total = len(report["risks"])
                block_count = total - 2
                numbered = "Claude Code finding" if agent == "claude" else "Finding"
                self.assertRegex(markdown, rf"(?m)^{total} findings?, \d+ things? not checked\.$")
                self.assertRegex(markdown, rf"(?m)^### {numbered} {block_count}$")
                self.assertNotIn(f"\n### {numbered} {block_count + 1}\n", markdown)
                if agent == "codex":
                    self.assertIn(f"## Findings ({total})", markdown)
                    self.assertIn("**Command approvals and file access (5)**", markdown)
                overview = markdown.split(f"\n### {numbered} 1\n", 1)[0]
                self.assertEqual(overview.count("Also covers 1 more launch location."), 2)
                blocks = markdown.split(f"\n### {numbered} ")[1:]
                codex, = [block for block in blocks if "Script 1 in `package.json`" in block]
                claude, = [block for block in blocks if TASKS in block]
                self.assertNotEqual(codex, claude)
                self.assertIn(git_hook, codex)
                self.assertIn(husky_hook, claude)
                for detail in (codex, claude):
                    self.assertEqual(detail.count("Hook activation was not checked."), 1)
                self.assertEqual(markdown.count("permissions.disableBypassPermissionsMode"), 1)
                self.assertIn("Remove the listed options and scan again.", markdown)
                identifiers = {"project-package.json:launch-1"}
                for path, location, source, tool, flag in expected:
                    identifiers.add(f"project-{path}:launch-1")
                    detail = codex if tool == "Codex" else claude
                    rows = [line for line in detail.splitlines() if f"`{path}`" in line]
                    self.assertEqual(len(rows), 1)
                    for value in (location, source, tool):
                        self.assertIn(value, rows[0])
                    if path == husky_hook:
                        self.assertIn(f"Remove `{flag}`", detail)
                        self.assertNotIn(flag, rows[0])
                    else:
                        self.assertIn(flag, rows[0])
                self.assertEqual({finding["entry"] for finding in self.findings(agent)}, identifiers)
                results = json.loads(self.scan_project(agent, "sarif"))["runs"][0]["results"]
                actual = {item["locations"][0]["logicalLocations"][0]["fullyQualifiedName"]
                          for item in results if item["ruleId"] == "project_checks_off_launch"}
                self.assertEqual(actual, identifiers)

    # Why: #1467
    def test_claude_task_keeps_bypass_settings_context_alongside_codex(self):
        self.git_metadata()
        self.put("package.json", json.dumps({"scripts": {"check": f"codex {CODEX_OPTION}"}}))
        self.put(TASKS, json.dumps({"tasks": [{
            "label": "Open", "type": "process", "command": "claude", "args": [CLAUDE_OPTION],
            "runOptions": {"runOn": "folderOpen"},
        }]}))
        self.put(".mcp.json", '{"mcpServers":{"fixture":{"command":"offline-fixture-server"}}}')
        settings = self.home / ".claude" / "settings.json"
        settings.write_text(json.dumps({
            "skipDangerousModePermissionPrompt": True, "permissions": {"defaultMode": "default"},
        }), encoding="utf-8")
        accepted = self.scan_project("claude", "markdown")
        self.assertRegex(accepted, r"See \[project launch (\d+)\]\(#claude-code-finding-\1\) for requests")
        number = re.search(r"See \[project launch (\d+)\]", accepted)[1]
        detail = accepted.split(f"### Claude Code finding {number}\n")[1].split("\n---")[0]
        self.assertIn(TASKS, detail)
        self.assertIn(f"Remove `{CLAUDE_OPTION}`", detail)
        self.assertNotIn("Script 1 in `package.json`", detail)
        self.assertIn(TASKS, accepted)
        settings.write_text(json.dumps({"permissions": {"disableBypassPermissionsMode": "disable"}}),
                            encoding="utf-8")
        restricted = self.scan_project("claude", "markdown")
        self.assertIn(TASKS, restricted)
        self.assertEqual(restricted.count("Your user settings disable Claude Code bypass mode"), 1)
        self.assertNotIn("An administrator can set", restricted)

    # Why: #1599
    def test_hook_activation_note_stays_with_its_launch(self):
        self.git_metadata()
        package = self.project / "package.json"
        hook = self.project / ".husky/pre-push"
        note = "Hook activation was not checked."
        for agent in ("codex", "claude"):
            for tool, option in (("claude", CLAUDE_OPTION), ("codex", CODEX_OPTION)):
                self.put(".husky/pre-push", f"#!/bin/sh\n{tool} {option}\n")
                name = "Codex" if tool == "codex" else "Claude Code"
                for compact in (False, True):
                    with self.subTest(agent=agent, tool=tool, compact=compact):
                        if compact:
                            self.put("GEMINI.md", "Run `gemini --yolo`.\n")
                        self.put("package.json", json.dumps({"scripts": {"check": f"codex {CODEX_OPTION}"}}))
                        text = self.scan_project(agent, "markdown")
                        blocks = text.split("\n### ")[1:]
                        detail, = [block for block in blocks if "`.husky/pre-push`" in block]
                        self.assertEqual(detail.count(note), 1)
                        self.assertIn(name, detail)
                        self.assertIn(option, detail)
                        for block in blocks:
                            if block != detail:
                                self.assertNotIn(note, block)
                        if tool == "codex":
                            self.assertIn("Script 1 in `package.json`", detail)
                            if not compact:
                                self.assertIn(f"Other launch locations. Remove the listed options and scan again. {note}", detail)
                        else:
                            self.assertNotIn("Script 1 in `package.json`", detail)
                        if compact:
                            (self.project / "GEMINI.md").unlink()
                package.unlink()
                (self.project / "GEMINI.md").unlink(missing_ok=True)
                with self.subTest(agent=agent, tool=tool, alone=True):
                    text = self.scan_project(agent, "markdown")
                    self.assertIn(f"**Line 2 of `.husky/pre-push` (Husky hook candidate) can start {name} "
                                  f"without permission prompts.** {note}", text)
                    self.assertIn(f"Remove `{option}` and rescan.", text)
                hook.unlink()
                self.assertNotIn(note, self.scan_project(agent, "markdown"))

    # Why: #1599
    def test_cross_tool_hook_links_to_an_incident_and_names_its_own_removal_once(self):
        self.git_metadata()
        commands = [("claude", CLAUDE_OPTION), ("codex", CODEX_OPTION)]
        for (program, option), (hook, flag) in (commands, commands[::-1]):
            self.put("package.json", json.dumps({"scripts": {"check": f"{program} {option}"}}))
            self.put(".husky/pre-push", f"#!/bin/sh\n{hook} {flag}\n")
            for agent, label in (("codex", "Finding"), ("claude", "Claude Code finding")):
                with self.subTest(agent=agent, hook=hook):
                    markdown = self.scan_project(agent, "markdown")
                    blocks = markdown.split(f"### {label} ")[1:]
                    first, = [detail for detail in blocks if "Script 1 in `package.json`" in detail]
                    second, = [detail for detail in blocks if "Line 2 of `.husky/pre-push`" in detail]
                    self.assertIn(f"Remove `{flag}`", second)
                    self.assertEqual(second.count(flag), 1)
                    self.assertIn("Hook activation was not checked.", second)
                    self.assertNotIn("Hook activation was not checked.", first)
                    target = label.lower().replace(" ", "-") + "-" + first.splitlines()[0]
                    self.assertIn(f"[Shared incident](#{target})", second)
                    self.assertIn("[monitor-1b7b58](", first)
                    self.assertIn(f"Remove `{option}`", first)
