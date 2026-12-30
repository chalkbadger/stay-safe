import json
import os
import re
import shutil
import subprocess
import sys
import unittest
import venv
import zipfile
from pathlib import Path
from unittest.mock import patch

from stay_safe import claude_report
from tests.runs_without_a_coding_agent.test_package import build_wheel
from tests.support import ConfigCase, REPORT, agent_home, closing_line, copy_checkout, fixture_pythonpath, hang_guard, run_home


@unittest.skipIf(os.name == "nt", "repository local settings use the starting folder on Windows")
class UnreadClaudeSettingsTests(ConfigCase):
    # Why: #618
    def test_the_unread_copy_report_is_the_same_whether_eligible_ignored_or_tracked(self):
        home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        project = self.root / "project"
        (project / ".claude").mkdir(parents=True)
        local = ".claude/settings.local.json"
        (project / local).write_text("{}", encoding="utf-8")
        git_env = {"HOME": str(home), "PATH": os.pathsep.join((os.path.dirname(shutil.which("git")), os.defpath)),
                   "GIT_CONFIG_NOSYSTEM": "1"}
        subprocess.run(["git", "init", "-q"], cwd=project, env=git_env, capture_output=True, check=True,
                       timeout=hang_guard())
        ignore = project / ".gitignore"
        reports = {}
        for state in ("eligible", "tracked", "ignored"):
            if state == "tracked":
                subprocess.run(["git", "add", "--", local],
                               cwd=project, env=git_env, capture_output=True, check=True, timeout=hang_guard())
            elif state == "ignored":
                subprocess.run(["git", "rm", "--cached", "--", local],
                               cwd=project, env=git_env, capture_output=True, check=True, timeout=hang_guard())
                ignore.write_text(local + "\n", encoding="utf-8")
            structured = run_home(home, "--agent", "claude", "--format", "json", cwd=project,
                                  GIT_CONFIG_NOSYSTEM="1")
            markdown = run_home(home, "--agent", "claude", "--format", "markdown", cwd=project,
                                GIT_CONFIG_NOSYSTEM="1")
            sarif = run_home(home, "--agent", "claude", "--format", "sarif", cwd=project,
                             GIT_CONFIG_NOSYSTEM="1")
            for result in (structured, markdown, sarif):
                self.assertEqual((result.returncode, result.stderr), (2, closing_line(result.stdout)))
            report = json.loads(structured.stdout)
            self.assertEqual(report["risks"], [])
            reports[state] = report["inspection_gaps"], markdown.stdout, report["scope"], json.loads(sarif.stdout)
        for state in ("tracked", "ignored"):
            with self.subTest(state=state):
                self.assertEqual(reports[state][0], reports["eligible"][0])
                self.assertEqual(reports[state][1], reports["eligible"][1])
                self.assertEqual(reports[state][2], reports["eligible"][2])
                self.assertEqual(reports[state][3], reports["eligible"][3])
        gaps, markdown, scope, sarif = reports["eligible"]
        gap, = gaps
        invocation, = sarif["runs"][0]["invocations"]
        self.assertFalse(invocation["executionSuccessful"])
        notices = invocation["toolExecutionNotifications"]
        with self.subTest(output="shared unread gap"):
            self.assertEqual(gap, "In the starting folder, .claude/settings.local.json is present and was not "
                                  "inspected. It can override settings in the user and shared project files.")
            warning, = [note for note in notices if note["level"] == "warning"]
            self.assertEqual(warning["message"]["text"], gap)
        with self.subTest(output="SARIF help"):
            advice_notes = [note for note in notices if "docs/usage.md#check-git-status-for-local-settings"
                            in note["message"]["text"]]
            self.assertEqual(len(advice_notes), 1)
            advice, = advice_notes
            self.assertEqual(advice["level"], "note")
            self.assertEqual(set(advice), {"level", "message"})
            self.assertNotIn("`", advice["message"]["text"])
            self.assertNotIn("](", advice["message"]["text"])
            self.assertIn("--agent claude --config .claude/settings.local.json", advice["message"]["text"])
        with self.subTest(output="JSON explicit-file command"):
            self.assertEqual(" ".join(scope).count("--agent claude --config .claude/settings.local.json"), 1)
        self.assertIn("the starting folder", markdown)
        self.assertIn("can override the user and shared project settings", markdown)
        self.assertEqual(markdown.count("docs/usage.md#check-git-status-for-local-settings"), 1)
        self.assertEqual(sum("docs/usage.md#check-git-status-for-local-settings" in line
                             for line in scope), 1)
        self.assertIn("--agent claude --config .claude/settings.local.json", markdown)


class SavedApprovalTests(ConfigCase):
    # Why: #1703
    def test_unchecked_approvals_and_command_precede_the_count(self):
        home = agent_home(self.root)
        project = self.root / "project"
        local = project / ".claude/settings.local.json"
        local.parent.mkdir(parents=True)
        local.write_text('{"permissions":{"allow":["Bash(curl:*)"]}}', encoding="utf-8")
        scanner = copy_checkout(self.root / "scanner folder")
        script = """
import sys
from stay_safe.cli import main
from unittest.mock import patch

def guard(event, args):
    if event == "open" and str(args[0]).endswith("settings.local.json"):
        raise AssertionError("opened private settings")

sys.addaudithook(guard)
with patch.object(sys.stdout, "isatty", return_value=True):
    raise SystemExit(main(sys.argv[1:]))
"""
        for case in ("local only", "assessed", "combined"):
            if case == "assessed":
                agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
            if case == "combined":
                agent_home(self.root, codex="")
            for args in (("--full",), ("--format", "markdown"), ("--save",)):
                with self.subTest(case=case, args=args):
                    run = subprocess.run([sys.executable, "-B", "-c", script, *args], cwd=project,
                                         env={"HOME": str(home), "PYTHONPATH": fixture_pythonpath(scanner)},
                                         text=True, capture_output=True, timeout=hang_guard())
                    self.assertEqual(run.returncode, 2, run.stderr)
                    output = (scanner / REPORT).read_text(encoding="utf-8") if args == ("--save",) else run.stdout
                    opening, count, _ = output.partition("thing not checked" if case == "local only" else " finding")
                    self.assertTrue(count)
                    self.assertIn("saved approvals", opening)
                    self.assertIn("starting folder", opening)
                    self.assertIn("didn't check", opening)
                    command = "--agent claude --config .claude/settings.local.json"
                    self.assertIn(command, opening)
                    self.assertEqual(output.count(command), 1)
                    self.assertNotIn("curl", output)

    # Why: #1703
    def test_copying_the_command_reports_the_approval_in_a_separate_scan(self):
        home = agent_home(self.root)
        project = self.root / "project"
        local = project / ".claude/settings.local.json"
        local.parent.mkdir(parents=True)
        self.assertNotIn("saved approvals", run_home(home, "--agent", "claude", cwd=project).stdout)
        local.write_text('{"permissions":{"allow":["Bash(curl:*)"]}}', encoding="utf-8")
        source = run_home(home, cwd=project).stdout
        environment = home / "stay safe's"
        venv.EnvBuilder().create(environment)
        python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        packages = subprocess.check_output([str(python), "-I", "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
                                           text=True, timeout=hang_guard()).strip()
        with zipfile.ZipFile(build_wheel(self, self.root)) as wheel:
            wheel.extractall(packages)
        env = {"HOME": str(home), "PATH": os.pathsep.join((os.path.dirname(sys.executable), os.defpath))}
        shell = ["sh", "-c"]
        if os.name == "nt":
            env["SystemRoot"] = os.environ["SystemRoot"]
            shell = [shutil.which("powershell"), "-NoProfile", "-Command"]
        (project / "stay_safe.py").write_text("raise AssertionError('project import')", encoding="utf-8")
        installed = subprocess.run([str(python), "-I", "-B", "-m", "stay_safe", "--full"], cwd=project, env=env,
                                   capture_output=True, text=True, timeout=hang_guard())
        self.assertEqual(installed.returncode, 2, installed.stderr)
        for kind, output in (("checkout", source), ("installed", installed.stdout)):
            with self.subTest(kind=kind):
                commands = re.findall(r"^`([^`]+ --agent claude --config \.claude/settings\.local\.json)`$", output, re.M)
                self.assertEqual(len(commands), 1)
                command, = commands
                self.assertIn(" -I -B ", command)
                if kind == "installed":
                    self.assertIn(" -m stay_safe ", command)
                    if os.name != "nt":
                        self.assertIn('"$HOME"/', command)
                result = subprocess.run([*shell, command + " --full"], cwd=project, env=env,
                                        capture_output=True, text=True, timeout=hang_guard())
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("`Bash(curl:*)`", result.stdout)
                self.assertNotIn("saved approvals", result.stdout)

    # Why: #1724
    @unittest.skipIf(os.name == "nt", "POSIX home folder")
    def test_a_linked_home_folder_stays_out_of_the_command(self):
        real, link = self.root / "real home", self.root / "linked home"
        real.mkdir()
        link.symlink_to(real, target_is_directory=True)
        for folder, shown in ((real, '"$HOME"/'), (link, '"$HOME"/'), (self.root / "elsewhere", "elsewhere")):
            with self.subTest(folder=folder.name), patch.dict(os.environ, HOME=str(link)), \
                    patch.object(claude_report, "INSTALLED", True), \
                    patch.object(sys, "executable", str(folder.resolve() if folder == real else folder) + "/bin/python"):
                opening = claude_report.local_copy_opening([claude_report.PROJECT_LOCAL_GAP], "--agent claude")
                self.assertIn(shown, opening)
                self.assertNotIn("real home", opening)
                self.assertNotIn("linked home", opening)
        loop = self.root / "loop"
        loop.symlink_to(loop)
        with patch.dict(os.environ, HOME=str(loop)), patch.object(claude_report, "INSTALLED", True):
            self.assertIn("--agent claude", claude_report.local_copy_opening([claude_report.PROJECT_LOCAL_GAP], "--agent claude"))

    # Why: #1703
    def test_powershell_launches_the_quoted_interpreter_and_source_directory(self):
        flags = "--agent claude --config .claude/settings.local.json"
        with patch.object(sys, "platform", "win32"), patch.object(sys, "executable", "C:/Sam's Tools/python.exe"), \
                patch.object(claude_report, "ROOT", Path("C:/Sam's Tools")):
            for installed, target in ((True, "-m stay_safe"), (False, "'C:/Sam''s Tools/stay_safe'")):
                with self.subTest(installed=installed), patch.object(claude_report, "INSTALLED", installed):
                    opening = claude_report.local_copy_opening([claude_report.PROJECT_LOCAL_GAP], flags)
                    self.assertIn(f"`& 'C:/Sam''s Tools/python.exe' -I -B {target} {flags}`", opening.replace("\\", "/"))
