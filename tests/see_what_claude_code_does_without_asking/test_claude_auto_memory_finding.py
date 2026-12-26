import json
import os
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch

from stay_safe.cli import discover_runs
from stay_safe.report import render
from tests.startup_config import StartupConfigCase
from tests.support import chdir, fixture_pythonpath, hang_guard


RULE = "project_auto_memory_directory"
DIRECTORY = "autoMemoryDirectory"
BLOCK = "blockReadsOutsideWorkingDirectories"
SOURCE = ".claude/settings.json"
LOCAL_SOURCE = ".claude/settings.local.json"
NO_MEMORY = "Claude Code loads no auto memory from that folder and saves none to it"


class ClaudeAutoMemoryFindingTests(StartupConfigCase):
    def memory_finding(self, result):
        self.assertEqual([risk["rule"] for risk in result["risks"]].count(RULE), 1)
        return next(risk for risk in result["risks"] if risk["rule"] == RULE)

    # Why: #488
    def test_project_memory_finding_names_the_source_and_the_place_in_each_format(self):
        self.write_settings({DIRECTORY: "~/.claude/projects/private-other-project-488/memory"}, "project")
        with chdir(self.project), patch.dict(os.environ, {"HOME": str(self.home)}, clear=True):
            (report, files), = discover_runs(SimpleNamespace(workspace=None), ["claude"])
        self.assertEqual(report["inspection_gaps"], [])
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                rendered = render(report, output, files)
                for phrase in (RULE, SOURCE, "another project's memory folder"):
                    self.assertIn(phrase, rendered)
                self.assertNotIn("private-other-project-488", rendered)
                self.assertNotIn(str(self.home), rendered)
        risk = self.memory_finding(report)
        self.assertIn("trust", risk["explanation"])
        self.assertIn("load", risk["explanation"])
        self.assertIn("save", risk["explanation"])
        self.assertIn(f"Remove `{DIRECTORY}`", risk["advice"])
        self.assertIn(f"permissions.{BLOCK}", risk["advice"])

    # Why: #488
    def test_project_memory_block_changes_the_finding_with_a_true_boolean(self):
        for scope in ("user", "project", "local"):
            for value in (True, False, "true"):
                with self.subTest(scope=scope, value=value):
                    directory = {DIRECTORY: str(self.project / "private-project-memory-488")}
                    block = {"permissions": {"defaultMode": "default", BLOCK: value}}
                    self.write_settings(block if scope == "user" else self.user, "user")
                    self.write_settings({**directory, **(block if scope == "project" else {})}, "project")
                    args = ()
                    if scope == "local":
                        self.write_settings({**directory, **block}, "local")
                        args = ("--config", str(self.project / LOCAL_SOURCE))
                    risk = self.memory_finding(json.loads(self.scan("json", *args).stdout))
                    self.assertEqual(NO_MEMORY in risk["explanation"], value is True)
                    self.assertIn("this project", risk["explanation"])
                    self.assertNotIn("private-project-memory-488", risk["explanation"])
                    self.assertNotIn("fallback", risk["explanation"].lower())

    # Why: #488
    def test_project_false_cannot_lift_a_user_read_block(self):
        hint = "While that block applies"
        for user, project, blocked in ((True, False, True), (False, True, True), (False, False, False)):
            with self.subTest(user=user, project=project):
                self.write_settings({"permissions": {"defaultMode": "default", BLOCK: user}}, "user")
                self.write_settings({DIRECTORY: "~/Downloads/private-memory-488",
                                     "permissions": {BLOCK: project}}, "project")
                explanation = self.memory_finding(json.loads(self.scan().stdout))["explanation"]
                self.assertEqual(hint in explanation, blocked)
                self.assertEqual(NO_MEMORY in explanation, blocked)
                self.assertIn("at a folder in `~/Downloads`", explanation)
                self.assertNotIn("private-memory-488", explanation)

    # Why: #488
    def test_only_the_selected_local_file_in_this_project_gets_a_finding(self):
        self.write_settings({DIRECTORY: "~/Downloads/private-local-memory-488"}, "local")
        local = self.project / LOCAL_SOURCE
        skipped = self.scan()
        self.assertEqual(skipped.returncode, 2)
        self.assertNotIn(DIRECTORY, skipped.stdout)
        self.assertIn("was not inspected", skipped.stdout)
        for path, expected in ((local, True), (self.home / LOCAL_SOURCE, False)):
            with self.subTest(path=path):
                if not expected:
                    path.write_text(local.read_text(encoding="utf-8"), encoding="utf-8")
                report = json.loads(self.scan("json", "--config", str(path)).stdout)
                findings = [risk for risk in report["risks"] if risk["rule"] == RULE]
                self.assertEqual(bool(findings), expected)
                if expected:
                    self.assertIn(LOCAL_SOURCE, findings[0]["explanation"])
                    self.assertIn("~/Downloads", findings[0]["explanation"])
                self.assertNotIn("private-local-memory-488", json.dumps(report))

    # Why: #488
    def test_directory_locations_use_public_place_names(self):
        for directory, place in (
            (str(self.project / "private-child-488"), "this project"),
            (str(self.project.parent), "a folder above this project"),
            ("~/", "`~`"),
            (str(self.project.anchor), "`/`"),
            (str(self.project.parent / "private-sibling-488"), "a folder outside this project"),
        ):
            with self.subTest(directory=directory):
                self.write_settings({DIRECTORY: directory}, "project")
                risk = self.memory_finding(json.loads(self.scan().stdout))
                self.assertIn(place, risk["explanation"])

    # Why: #1073
    def test_a_symlinked_claude_home_still_names_another_projects_memory_folder(self):
        claude_home = self.home / ".claude"
        target = self.home / "claude-dotfiles"
        claude_home.rename(target)
        claude_home.symlink_to(target, target_is_directory=True)
        self.write_settings({DIRECTORY: "~/.claude/projects/other/memory"}, "project")

        report = json.loads(self.scan().stdout)
        risk = self.memory_finding(report)
        self.assertIn("points Claude Code auto memory at another project's memory folder.", risk["explanation"])

    # Why: #1073
    def test_selected_local_settings_reached_through_a_symlink_get_a_finding(self):
        alias = self.root / "linked-work"
        alias.symlink_to(self.project, target_is_directory=True)
        self.project = alias
        self.write_settings({DIRECTORY: str(alias / "memory")}, "local")

        report = json.loads(self.scan("json", "--config", str(alias / LOCAL_SOURCE)).stdout)
        risk = self.memory_finding(report)
        self.assertIn(f"`{LOCAL_SOURCE}` points Claude Code auto memory at a folder in this project.",
                      risk["explanation"])

    # Why: #488
    def test_selected_memory_settings_do_not_open_the_memory_or_account_files(self):
        self.write_settings({DIRECTORY: "~/private-memory-488"}, "project")
        script = """
import os
import sys
from stay_safe.cli import main

def guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        name = os.fsdecode(args[0])
        if any(part in name for part in ("private-memory-488", "MEMORY.md", ".claude.json", ".credentials.json")):
            raise AssertionError("opened a memory, account or credential file")
    if event.startswith(("socket.", "subprocess.")):
        raise AssertionError(event)

sys.addaudithook(guard)
raise SystemExit(main(["--agent", "claude", "--format", "json", "--config", ".claude/settings.json"]))
"""
        run = subprocess.run([sys.executable, "-B", "-c", script], cwd=self.project,
                             env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath()},
                             text=True, capture_output=True, timeout=hang_guard())
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertIn(SOURCE, self.memory_finding(json.loads(run.stdout))["explanation"])
