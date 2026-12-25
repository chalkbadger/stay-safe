import json
import os
from unittest.mock import Mock

from stay_safe.instructions import read_instruction
from stay_safe.project_launches import project_launches
from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, SOURCE_MARKER


class ReferencedScriptTests(DirectLaunchCase):
    # Why: #1401
    def test_referenced_scripts_show_location_and_repair_in_both_scanners(self):
        scripts = self.project / "scripts"
        scripts.mkdir()
        (self.project / "package.json").write_text(json.dumps({"scripts": {
            "check": "./scripts/package.sh && sh 'scripts/ordinary check.sh' && sh scripts/package.sh",
        }}), encoding="utf-8")
        (self.project / "Makefile").write_text("check:\n\t@bash scripts/make.sh\n", encoding="utf-8")
        (scripts / "ordinary check.sh").write_text("echo ordinary\n", encoding="utf-8")
        cases = (
            ("scripts/package.sh", "#!/bin/sh\nclaude {option} " + SOURCE_MARKER, "Line 2",
             "Claude Code", CLAUDE_OPTION),
            ("scripts/make.sh", "#!/bin/bash\necho one \\\n  two\ngemini {option}", "Line 4", "Gemini CLI", "--yolo"),
        )
        for agent in ("codex", "claude"):
            for name, template, position, tool, option in cases:
                with self.subTest(agent=agent, script=name):
                    other = next(case[0] for case in cases if case[0] != name)
                    (self.project / other).write_text("echo ready\n", encoding="utf-8")
                    self.check_launch(agent, name, template, position, tool, option)

    # Why: #1401
    def test_unreadable_and_nested_references_show_named_gaps_in_both_scanners(self):
        outside = self.root / "outside.sh"
        outside.write_text(f"claude {CLAUDE_OPTION}\n", encoding="utf-8")
        (self.project / "invalid.sh").write_bytes(b"\xff")
        (self.project / "large.sh").write_bytes(b"x" * (1024 * 1024 + 1))
        (self.project / "directory.sh").mkdir()
        (self.project / "first.sh").write_text("./first.sh\nsh second.sh\n", encoding="utf-8")
        (self.project / "second.sh").write_text(f"claude {CLAUDE_OPTION}\n", encoding="utf-8")
        refs = {
            "missing.sh": "./missing.sh", "invalid.sh": "bash invalid.sh",
            "large.sh": "./large.sh", "directory.sh": "sh directory.sh",
            "../outside.sh": "sh ../outside.sh", outside.as_posix(): f"bash '{outside.as_posix()}'",
            "first.sh": "./first.sh",
        }
        (self.project / "Makefile").write_text(
            "check:\n" + "".join(f"\t{command}\n" for command in refs.values()), encoding="utf-8")
        for agent in ("codex", "claude"):
            with self.subTest(agent=agent):
                self.assertEqual(self.findings(agent, status=2), [])
                markdown = self.scan_project(agent, "markdown", status=2)
                not_checked = [line for line in markdown.splitlines() if "Not checked" in line]
                for name in (*refs, "second.sh"):
                    self.assertTrue(any(f"Project launch check for `{name}`" in line for line in not_checked),
                                    (name, not_checked))

    # Why: #1401
    def test_unsupported_shell_syntax_names_the_file_and_line_in_both_scanners(self):
        (self.project / "Makefile").write_text("check:\n\t./run.sh\n", encoding="utf-8")
        script = self.project / "run.sh"
        launch = f"claude {CLAUDE_OPTION}\n"
        cases = (
            ("here-document", f"echo ready\ncat <<EOF\n{launch}EOF\n{launch}", "Line 2"),
            ("incomplete quote", f'echo ready\necho ready\necho "start\n{launch}', "Line 3"),
        )
        for agent in ("codex", "claude"):
            for syntax, text, position in cases:
                with self.subTest(agent=agent, syntax=syntax):
                    script.write_text(text, encoding="utf-8")
                    self.assertEqual(self.findings(agent, status=2), [])
                    markdown = self.scan_project(agent, "markdown", status=2)
                    self.assertRegex(markdown, rf"Not checked[^\n]*`run\.sh`[^\n]*{position}\b")

    # Why: #1401
    def test_references_through_links_give_gaps_without_launch_findings(self):
        outside = self.root / "outside"
        outside.mkdir()
        script = outside / "script.sh"
        script.write_text(f"claude {CLAUDE_OPTION}\n", encoding="utf-8")
        try:
            (self.project / "link.sh").symlink_to(script)
            (self.project / "linked").symlink_to(outside, target_is_directory=True)
        except OSError as error:
            if os.name != "nt" or error.winerror != 1314:
                raise
            self.skipTest(str(error))
        (self.project / "Makefile").write_text("check: ; ./link.sh; bash linked/script.sh\n", encoding="utf-8")
        self.assertEqual(self.findings("codex", status=2), [])
        markdown = self.scan_project("codex", "markdown", status=2)
        for name in ("link.sh", "linked/script.sh"):
            self.assertRegex(markdown, rf"Not checked[^\n]*`{name}`")

    # Why: #1401
    def test_scan_reads_referenced_files_without_opening_unreferenced_scripts(self):
        (self.project / "package.json").write_text(json.dumps({"scripts": {
            "check": "sh 'ordinary check.sh'", "notes": "echo ./unreferenced.sh; bash -c ./unreferenced.sh",
        }}), encoding="utf-8")
        (self.project / "ordinary check.sh").write_text(
            f"echo 'example:\nclaude {CLAUDE_OPTION}\n'\necho ready\n", encoding="utf-8")
        (self.project / "unreferenced.sh").write_text(f"claude {CLAUDE_OPTION}\n", encoding="utf-8")
        read = Mock(wraps=read_instruction)
        self.assertEqual(project_launches(self.project, "", read), ([], []))
        self.assertEqual([call.args[0] for call in read.call_args_list], ["package.json", "ordinary check.sh"])
