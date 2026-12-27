import json
import re
import subprocess
import sys

from tests.project_launch_support import CLAUDE_OPTION, DirectLaunchCase, RULE, SOURCE_MARKER, formatted_scan
from tests.support import fixture_pythonpath, hang_guard, run_home


SETTINGS = ".gemini/settings.json"
HOOK = "hooks.SessionStart[0].hooks[0]"
OPTION = "--yolo"


class GeminiProjectTests(DirectLaunchCase):
    def write_hooks(self, *commands):
        path = self.project / SETTINGS
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
            {"type": "command", "name": SOURCE_MARKER, "command": command} for command in commands
        ]}]}}), encoding="utf-8")

    # Why: #1547
    def test_gemini_condition_stays_with_its_script_beside_claude_launches(self):
        self.write_hooks('sh "$GEMINI_PROJECT_DIR/g.sh"')
        (self.project / "g.sh").write_text("gemini --yolo\n", encoding="utf-8")
        (self.project / "Makefile").write_text(f"check:\n\tclaude {CLAUDE_OPTION}\n", encoding="utf-8")
        combined = run_home(self.home, "--format", "markdown", cwd=self.project)
        self.assertEqual(combined.returncode, 0, combined.stderr)
        self.assertNotIn(SOURCE_MARKER, combined.stdout)
        _, codex, claude = re.split(r"(?m)^# (?:Codex|Claude Code) configuration diagnostic$", combined.stdout)
        for agent, report in (("claude", self.scan_project("claude", "markdown")),
                              ("codex", self.scan_project("codex", "markdown")),
                              ("combined Codex", codex), ("combined Claude Code", claude)):
            with self.subTest(agent=agent):
                condition = "Gemini runs enabled, trusted hooks on matching events."
                self.assertEqual(report.count(condition), 1)
                detail, = [part for part in report.split("\n### ") if condition in part]
                self.assertIn(f"Referenced from `{HOOK}` in `{SETTINGS}`", detail)
                self.assertIn("Line 1 of `g.sh`", detail)
                self.assertIn("Line 2 of `Makefile`", report)
                self.assertIn(CLAUDE_OPTION, report)

    # Why: #1470
    def test_gemini_project_hook_and_instruction_have_distinct_locations_and_repairs(self):
        document = self.project / "GEMINI.md"
        locations = (f"`{HOOK}` in `{SETTINGS}`", "Line 2 of `GEMINI.md`")
        for agent in ("claude", "codex"):
            with self.subTest(agent=agent):
                self.write_hooks(f"gemini {OPTION} {SOURCE_MARKER}")
                document.write_text(f"# Project\nRun `gemini {OPTION} {SOURCE_MARKER}`.\n", encoding="utf-8")
                self.assertEqual(len(self.findings(agent)), 2)
                for output in ("json", "markdown", "sarif"):
                    report = self.scan_project(agent, output)
                    for location in locations:
                        self.assertIn(location, report)
                    self.assertIn("Gemini CLI", report)
                    if output == "markdown":
                        self.assertEqual(report.count("Remove each listed option from its launch and scan again."), 1)
                        self.assertEqual(report.count("This source can start an agent without permission prompts."), 1)
                        self.assertEqual(report.count("Gemini runs enabled, trusted hooks on matching events."), 1)
                        _, html = formatted_scan(self.home, agent, self.project)
                        label = "Finding" if agent == "codex" else "Claude Code finding"
                        anchor = label.lower().replace(" ", "-")
                        targets = set()
                        for location in locations:
                            number, = re.findall(rf"(?m)^(\d+)\. \[{re.escape(location)}\]\(#{anchor}-\1\)$", report)
                            targets.add(number)
                            body = report.split(f"### {label} {number}\n\n")[1].split("\n---")[0]
                            self.assertTrue(body.startswith("**Project launch without permission prompts**"))
                            line, = [line for line in body.splitlines() if location in line]
                            self.assertIn(f"Gemini CLI (`{OPTION}`)", line)
                            self.assertEqual(html.count(f'id="{anchor}-{number}"'), 1)
                            self.assertIn(f'href="#{anchor}-{number}"', html)
                        self.assertEqual(len(targets), 2)
                    else:
                        self.assertIn(f"Remove `{OPTION}`", report)
                    self.assertIn("project hook", report)
                self.write_hooks(f"gemini {SOURCE_MARKER}")
                finding, = self.findings(agent)
                self.assertIn(locations[1], finding["explanation"])
                document.write_text(f"A mention of `gemini {OPTION}`.\n", encoding="utf-8")
                self.assertEqual(self.findings(agent), [])

    # Why: #1470
    def test_gemini_launch_report_keeps_the_claude_bypass_restriction(self):
        self.write_hooks(f"gemini {OPTION}", f"claude {CLAUDE_OPTION}")
        settings = self.home / ".claude" / "settings.json"
        settings.write_text('{"permissions":{"disableBypassPermissionsMode":"disable"}}', encoding="utf-8")
        report = self.scan_project("claude", "markdown")
        self.assertIn("Your user settings disable Claude Code bypass mode", report)
        self.assertIn("when those settings apply", report)
        self.assertIn(f"Claude Code (`{CLAUDE_OPTION}`)", report)
        self.assertIn(f"Gemini CLI (`{OPTION}`)", report)

    # Why: #1470
    def test_gemini_launch_report_keeps_grouped_task_and_hook_locations(self):
        self.write_hooks(f"gemini {OPTION}")
        task = self.project / ".vscode" / "tasks.json"
        task.parent.mkdir()
        task.write_text(json.dumps({"tasks": [{
            "label": "Open", "type": "shell", "command": f"gemini {OPTION}",
            "runOptions": {"runOn": "folderOpen"},
        }]}), encoding="utf-8")
        hook = self.project / ".husky" / "pre-push"
        hook.parent.mkdir()
        hook.write_text(f"#!/bin/sh\nclaude {CLAUDE_OPTION}\n", encoding="utf-8")
        for agent in ("claude", "codex"):
            with self.subTest(agent=agent):
                report = self.scan_project(agent, "markdown")
                for location in (SETTINGS, ".vscode/tasks.json", ".husky/pre-push"):
                    self.assertEqual(report.split("### ", 1)[1].count(f"`{location}`"), 1)
                self.assertEqual(report.count("Hook activation was not checked."), 1)
                self.assertEqual(len(self.findings(agent)), 3)

    # Why: #1470
    def test_gemini_hook_references_show_one_shell_location_and_its_triggers(self):
        script = self.project / "check.sh"
        self.write_hooks("bash ./check.sh", "sh ./check.sh")
        (self.project / "package.json").write_text('{"scripts":{"check":"sh ./check.sh"}}', encoding="utf-8")
        for agent in ("claude", "codex"):
            with self.subTest(agent=agent):
                script.write_text(f"# Inert fixture\ngemini {OPTION} {SOURCE_MARKER}\n", encoding="utf-8")
                findings = self.findings(agent)
                self.assertEqual(len(findings), 1)
                markdown = self.scan_project(agent, "markdown")
                self.assertIn("Line 2 of `check.sh`", markdown)
                self.assertIn(f"`{HOOK}` in `{SETTINGS}`", markdown)
                self.assertIn(f"`hooks.SessionStart[0].hooks[1]` in `{SETTINGS}`", markdown)
                self.assertIn("Script 1 in `package.json`", markdown)
                self.assertEqual(markdown.count("Remove each listed option from its launch and scan again."), 1)
                self.assertEqual(markdown.count("Gemini runs enabled, trusted hooks on matching events."), 1)
                line, = [line for line in markdown.splitlines() if line.startswith("Line 2 of `check.sh`")]
                self.assertIn(f"Gemini CLI (`{OPTION}`)", line)
                self.assertIn(f"`{HOOK}` in `{SETTINGS}`", line)
                script.write_text(f"gemini {SOURCE_MARKER}\n", encoding="utf-8")
                self.assertEqual(self.findings(agent), [])

    # Why: #1470
    def test_gemini_unreadable_input_is_named_under_not_checked(self):
        for agent in ("claude", "codex"):
            for name in (SETTINGS, "GEMINI.md", "local.sh"):
                with self.subTest(agent=agent, file=name):
                    self.write_hooks("sh local.sh" if name == "local.sh" else "echo ordinary")
                    path = self.project / name
                    path.write_bytes(b"\xff")
                    try:
                        markdown = self.scan_project(agent, "markdown", status=2)
                        self.assertRegex(markdown, rf"Not checked[^\n]*`{name.replace('.', '[.]')}`")
                        report = json.loads(self.scan_project(agent, "json", status=2))
                        self.assertTrue(any(name in gap for gap in report["inspection_gaps"]))
                    finally:
                        path.unlink()

    # Why: #1470
    def test_gemini_project_scan_does_not_treat_other_inputs_as_hooks_or_instructions(self):
        nested = self.project / "nested"
        nested.mkdir()
        (nested / "GEMINI.md").write_text(f"Run `gemini {OPTION}`.\n", encoding="utf-8")
        self.write_hooks(f"echo 'gemini {OPTION}'")
        (self.home / ".gemini").mkdir()
        (self.home / SETTINGS).write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
            {"type": "command", "command": f"gemini {OPTION}"}
        ]}]}}), encoding="utf-8")
        for agent in ("claude", "codex"):
            with self.subTest(agent=agent):
                self.assertEqual(self.findings(agent), [])

    # Why: #1470
    def test_gemini_reference_uses_project_directory_without_exposing_external_path(self):
        outside = self.root / f"{SOURCE_MARKER}.sh"
        outside.write_text(f"gemini {OPTION}\n", encoding="utf-8")
        script = self.project / ".gemini/check.sh"
        self.write_hooks("cd .gemini && sh other.sh", "sh .gemini/check.sh",
                         'bash "$GEMINI_PROJECT_DIR/.gemini/check.sh"', f"sh '{outside.as_posix()}'")
        (self.project / "other.sh").write_text(f"gemini {OPTION}\n", encoding="utf-8")
        script.write_text(f"gemini {OPTION}\nsh '../{outside.name}'\n", encoding="utf-8")
        for agent in ("claude", "codex"):
            with self.subTest(agent=agent):
                finding, = self.findings(agent, status=2)
                self.assertIn("Line 1 of `.gemini/check.sh`", finding["explanation"])
                markdown = self.scan_project(agent, "markdown", status=2)
                launch_line, = [line for line in markdown.splitlines() if line.startswith("Line 1 of `.gemini/check.sh`")]
                self.assertIn(f"`hooks.SessionStart[0].hooks[1]` in `{SETTINGS}`", launch_line)
                self.assertIn(f"`hooks.SessionStart[0].hooks[2]` in `{SETTINGS}`", launch_line)
                self.assertIn("Shell reference is outside the project or withheld", markdown)
                self.assertIn("Shell reference needs a known hook working folder", markdown)
                self.assertNotIn("other.sh", markdown)
                self.assertIn("Line 2 of `.gemini/check.sh` starts another shell script.", markdown)

    # Why: #1518
    def test_gemini_project_directory_spellings_show_the_referenced_launch(self):
        (self.project / "check.sh").write_text(f"# Inert fixture\ngemini {OPTION}\n", encoding="utf-8")
        forms = ("${name}/check.sh", "${{{name}}}/check.sh", '"${name}/check.sh"',
                 '"${{{name}}}"/check.sh', '"${name}"/check.sh', '"${{{name}}}/check.sh"')
        for agent in ("claude", "codex"):
            for name in ("GEMINI_PROJECT_DIR", "CLAUDE_PROJECT_DIR"):
                for index, form in enumerate(forms):
                    with self.subTest(agent=agent, variable=name, form=form):
                        reference = form.format(name=name)
                        self.write_hooks(f"bash -- {reference}" if index % 2 else reference)
                        findings = self.findings(agent)
                        self.assertEqual(len(findings), 1, "The referenced script should give a launch finding")
                        self.assertIn("Line 2 of `check.sh`", findings[0]["explanation"])
                        self.assertIn(f"`{HOOK}` in `{SETTINGS}`", findings[0]["explanation"])

    # Why: #1518
    def test_gemini_non_sh_hook_operands_stay_outside_the_script_check(self):
        hooks = self.project / ".gemini/hooks"
        hooks.mkdir(parents=True)
        for name in ("check.js", "check"):
            (hooks / name).write_text(f"gemini {OPTION}\n", encoding="utf-8")
        commands = ("$GEMINI_PROJECT_DIR/.gemini/hooks/check.js", 'bash "$GEMINI_PROJECT_DIR/.gemini/hooks/check"',
                    "./.gemini/hooks/check.js", "bash ./.gemini/hooks/check")
        for agent in ("claude", "codex"):
            for command in commands:
                with self.subTest(agent=agent, command=command):
                    self.write_hooks(command)
                    self.assertEqual(self.findings(agent), [])

    # Why: #1518
    def test_gemini_other_variables_do_not_point_to_the_project_script(self):
        (self.project / "check.sh").write_text(f"# Inert fixture\ngemini {OPTION}\n", encoding="utf-8")
        for agent in ("claude", "codex"):
            for command in ('"$HOME/check.sh"', "${TMPDIR}/check.sh"):
                with self.subTest(agent=agent, command=command):
                    self.write_hooks(command)
                    self.assertEqual(self.findings(agent), [])

    # Why: #1518
    def test_gemini_rejected_project_directory_references_name_the_hooks_without_opening_outside_files(self):
        outside = self.root / f"{SOURCE_MARKER}.sh"
        outside.write_text(f"gemini {OPTION}\n", encoding="utf-8")
        self.write_hooks(f'bash "${{CLAUDE_PROJECT_DIR}}/../{outside.name}"',
                         '"$GEMINI_PROJECT_DIR/check-$variant.sh"')
        guard = """
import os
import sys
from stay_safe.cli import main

def guard(event, args):
    if event == "open" and not isinstance(args[0], int) and os.path.basename(os.fsdecode(args[0])) == sys.argv[1]:
        raise AssertionError("The scanner attempted to open the outside fixture")

sys.addaudithook(guard)
sys.exit(main(sys.argv[2:]))
"""
        for agent in ("claude", "codex"):
            with self.subTest(agent=agent):
                result = subprocess.run(
                    [sys.executable, "-B", "-c", guard, outside.name, "--agent", agent, "--format", "json"],
                    cwd=self.project, env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath()},
                    capture_output=True, text=True, timeout=hang_guard(),
                )
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertNotIn(SOURCE_MARKER, result.stdout)
                report = json.loads(result.stdout)
                self.assertFalse(any(risk["rule"] == RULE for risk in report["risks"]))
                self.assertEqual([gap for gap in report["inspection_gaps"] if SETTINGS in gap], [
                    f"Project launch check for `{SETTINGS}`: {hook}: Shell reference is outside the project or withheld."
                    for hook in (HOOK, "hooks.SessionStart[0].hooks[1]")
                ])

    # Why: #1470
    def test_gemini_shell_reference_budget_reports_unchecked_hooks(self):
        self.write_hooks(*(f"sh script-{index}.sh" for index in range(33)))
        for index in range(33):
            command = f"gemini {OPTION}" if index in (31, 32) else "echo ready"
            (self.project / f"script-{index}.sh").write_text(command + "\n", encoding="utf-8")
        for agent in ("claude", "codex"):
            with self.subTest(agent=agent):
                finding, = self.findings(agent, status=2)
                self.assertIn("Line 1 of `script-31.sh`", finding["explanation"])
                markdown = self.scan_project(agent, "markdown", status=2)
                self.assertRegex(markdown, r"Not checked[^\n]*[.]gemini/settings[.]json[^\n]*32 shell references")
                self.assertNotIn("script-32.sh", markdown)
