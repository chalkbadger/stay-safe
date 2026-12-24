import json
import os
import shutil
import subprocess
import sys
import unittest

from tests.support import ConfigCase, closing_line, REPORT, agent_home, copy_checkout, run_home, fixture_pythonpath


GIT_PATH = os.pathsep.join((os.path.dirname(shutil.which("git")), os.defpath))


@unittest.skipIf(os.name == "nt", "repository local settings use the starting folder on Windows")
class LocalSettingsTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.home = agent_home(self.root, claude='{"permissions":{"defaultMode":"default"}}')
        self.repo = self.home / "private-checkout-name"
        self.sub = self.repo / "private-subfolder"
        self.sub.mkdir(parents=True)

    def git(self, root, *args):
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", *args],
                       cwd=root, env={"HOME": str(self.home), "PATH": GIT_PATH, "GIT_CONFIG_NOSYSTEM": "1",
                            **{name: os.environ[name] for name in ("GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0")}},
                       capture_output=True, check=True, timeout=10)

    def local(self, root):
        folder = root / ".claude"
        folder.mkdir(exist_ok=True)
        (folder / "settings.local.json").write_text('{"permissions":{"allow":["Bash(private-content)"]}}')

    def check(self, root, *roles, args=("--agent", "claude")):
        run = run_home(self.home, *args, "--format", "json", cwd=root)
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)) if roles else (0, ""))
        result = json.loads(run.stdout)
        self.assertEqual(result["risks"], [])
        gaps = result["inspection_gaps"]
        self.assertEqual(len(gaps), len(roles), gaps)
        for role in roles:
            self.assertTrue(any(role in gap and "settings.local.json" in gap for gap in gaps), gaps)
        return gaps

    # Why: #331
    def test_subfolder_discovery_names_both_root_and_starting_copies(self):
        self.git(self.repo, "init", "-q")
        self.local(self.repo)
        self.check(self.sub, "repository root", args=())
        self.local(self.sub)
        self.check(self.sub, "repository root", "is present and was not inspected")
        self.check(self.repo, "was not inspected")

    # Why: #909
    def test_opt_in_does_not_open_copies_at_the_root_or_in_the_main_checkout(self):
        self.git(self.repo, "init", "-q")
        self.git(self.repo, "commit", "--allow-empty", "-qm", "fixture")
        wt = self.home / "private-linked-tree"
        self.git(self.repo, "worktree", "add", "--detach", str(wt))
        self.local(self.repo)
        script = """
import os
import sys
from stay_safe.cli import main

def guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        if os.path.basename(os.fsdecode(args[0])) == "settings.local.json":
            raise AssertionError("opened another checkout's local settings")

sys.addaudithook(guard)
raise SystemExit(main(sys.argv[1:]))
"""
        for folder, role in ((self.sub, "repository root"), (wt, "main checkout")):
            with self.subTest(role=role):
                run = subprocess.run([sys.executable, "-B", "-c", script, "--check-local-hooks", "--format", "json"],
                                     cwd=folder, env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath()},
                                     capture_output=True, text=True, timeout=10)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertEqual(run.stderr, closing_line(run.stdout))
                gap, = json.loads(run.stdout)["inspection_gaps"]
                self.assertIn(f"at the {role} was not inspected", gap)
                self.assertNotIn(str(self.repo), run.stdout)

    # Why: #909
    def test_an_unchecked_root_copy_still_qualifies_the_hook_failure_advice(self):
        self.git(self.repo, "init", "-q")
        self.local(self.repo)
        self.local(self.sub)
        folder = self.sub / ".claude"
        (folder / "settings.local.json").write_text('{"disableAllHooks": false}', encoding="utf-8")
        (folder / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [{"hooks": [
            {"type": "command", "command": "./check.sh", "onFailure": "block"}]}]}}), encoding="utf-8")
        run = run_home(self.home, "--check-local-hooks", "--agent", "claude", cwd=self.sub)
        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("does not turn these hooks off", run.stdout)
        self.assertIn("as long as hooks stay on", run.stdout)
        self.assertIn("Other locations for `.claude/settings.local.json` remain unchecked", run.stdout)
        self.assertIn("at the repository root", run.stdout)
        self.assertNotIn("which stay-safe didn't read", run.stdout)

    # Why: #331
    def test_worktree_discovery_reports_the_unread_main_checkout_file_privately(self):
        self.git(self.repo, "init", "-q")
        self.git(self.repo, "commit", "--allow-empty", "-qm", "fixture")
        wt = self.home / "private-linked-tree"
        self.git(self.repo, "worktree", "add", "--detach", str(wt))
        self.local(self.repo)
        self.check(wt, "main checkout")
        checkout = copy_checkout(self.root / "scanner")
        script = """
import os
import sys
from stay_safe.cli import main
from unittest.mock import patch

def guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)) and os.path.basename(os.fsdecode(args[0])) == "settings.local.json":
        raise AssertionError("opened local settings")

sys.addaudithook(guard)
with patch.object(sys.stdout, "isatty", return_value=True):
    raise SystemExit(main(sys.argv[1:]))
"""
        for args in (("--format", "json"), ("--format", "sarif"), ("--format", "markdown"), (), ("--save",)):
            with self.subTest(args=args):
                run = subprocess.run([sys.executable, "-B", "-c", script, "--agent", "claude", *args],
                                     cwd=wt, env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath(checkout)},
                                     capture_output=True, text=True, timeout=10)
                self.assertEqual(run.returncode, 2, run.stderr)
                output = (checkout / REPORT).read_text() if args == ("--save",) else run.stdout
                self.assertIn("main checkout", output)
                for private in (str(self.home), self.repo.name, wt.name, "private-content"):
                    self.assertNotIn(private, output + run.stderr)
        (wt / ".git").unlink()
        self.check(wt)

    # Why: #331
    def test_uncertain_location_keeps_the_starting_copy_visible(self):
        (self.repo / ".git").write_text("gitdir: missing\n")
        self.check(self.sub, "could not")
        self.local(self.sub)
        self.check(self.sub, "could not", "was not inspected")

    # Why: #602, #1282
    def test_unread_root_or_unknown_location_withholds_sandbox_and_mode_messages(self):
        (self.home / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        self.git(self.repo, "init", "-q")
        local = self.repo / ".claude" / "settings.local.json"
        git_marker = self.repo / ".git"
        sandbox = "`sandbox.enabled` and `sandbox.failIfUnavailable` to `true`"
        mode = "If you want to choose a mode in this file, set `permissions.defaultMode`"
        for case, gap in (
            ("working repo without a local copy", ""),
            ("unread repository root copy", "`.claude/settings.local.json` at the repository root were not inspected"),
            ("unknown location", "the location of `.claude/settings.local.json`.** The repository metadata or "
             "settings folder could not be checked."),
        ):
            if case == "unread repository root copy":
                self.local(self.repo)
            elif case == "unknown location":
                local.unlink()
                git_marker.rename(self.root / "fixture-git")
                git_marker.write_text("gitdir: missing\n", encoding="utf-8")
            with self.subTest(case=case):
                status = 2 if gap else 0
                markdown = run_home(self.home, "--agent", "claude", "--format", "markdown", cwd=self.sub)
                self.assertEqual(markdown.returncode, status, markdown.stderr)
                self.assertNotIn("leave the Bash sandbox off", markdown.stdout)
                if gap:
                    self.assertIn(gap, markdown.stdout)
                json_run = run_home(self.home, "--agent", "claude", "--format", "json", cwd=self.sub)
                self.assertEqual(json_run.returncode, status, json_run.stderr)
                note, = [entry for entry in json.loads(json_run.stdout)["catalog"]
                         if entry["name"] == "permission_mode_omitted"]
                for output_format, message, report in (
                    ("markdown", sandbox, markdown.stdout),
                    ("markdown", mode, markdown.stdout),
                    ("json", mode, " ".join(note["observations"])),
                ):
                    with self.subTest(message=message, output_format=output_format):
                        self.assertEqual(message in report, not gap, message)

    # Why: #331
    def test_an_unresolved_git_marker_alone_keeps_the_default_codex_report(self):
        (self.repo / ".git").write_text("gitdir: missing\n")
        empty_home = self.root / "empty-home"
        empty_home.mkdir()
        run = run_home(empty_home, "--format", "json", cwd=self.sub)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(json.loads(run.stdout)["harness"], "Codex")

    # Why: #331
    def test_outside_git_and_home_root_ignore_a_parent_copy(self):
        self.local(self.repo)
        self.check(self.sub)
        self.git(self.home, "init", "-q")
        self.local(self.home)
        self.check(self.sub)
