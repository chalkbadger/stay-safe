import json
import os

from tests.expected_repo_support import (HOOK, MATCH, MISMATCH, STARTUP_ACTION, UNKNOWN, ExpectedRepoCase,
                                         finding_block)


class RepositoryResultTests(ExpectedRepoCase):
    def short(self, project, *extra, status):
        return self.scan("--agent", "claude", *extra, cwd=project, status=status).stdout

    # Why: #1913
    def test_the_north_copy_matches_and_the_northh_copy_differs_and_exits_3(self):
        for project, result, status in ((self.north, MATCH, 0), (self.northh, MISMATCH, 3)):
            with self.subTest(project=project.parent.name):
                screen = self.short(project, "--expect-repo", "north/demo", status=status)
                self.assert_once(screen, result)
                self.assertIn(STARTUP_ACTION, screen.splitlines())
                self.assert_private(screen)

    # Why: #1913
    def test_owner_and_name_case_and_a_trailing_git_or_slash_on_origin_still_match(self):
        for url in ("https://GitHub.com/North/Demo", "https://github.com/north/demo.git",
                    "https://github.com/north/demo/", "https://github.com/north/demo.git/"):
            with self.subTest(url=url):
                self.config(self.north, f'[remote "origin"]\n\turl = {url}\n')
                for expected in ("north/demo", "NORTH/Demo"):
                    self.assert_once(self.short(self.north, "--expect-repo", expected, status=0), MATCH)

    # Why: #1913
    def test_the_startup_warning_stays_byte_identical_with_match_mismatch_and_unknown_in_each_mode(self):
        unknown = self.checkout("south")
        (unknown / ".git" / "config.worktree").write_text("", encoding="utf-8")
        cases = ((self.north, MATCH, 0), (self.northh, MISMATCH, 3), (unknown, UNKNOWN, 2))
        for mode, (project, result, status) in ((mode, case) for mode in ("default", "dontAsk", "plan") for case in cases):
            (self.home / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": mode}}),
                                                                 encoding="utf-8")
            with self.subTest(mode=mode, result=result):
                baseline = self.scan("--agent", "claude", "--format", "markdown", cwd=project, status=0).stdout
                report = self.scan("--agent", "claude", "--format", "markdown", "--expect-repo", "north/demo",
                                   cwd=project, status=status).stdout
                self.assert_once(report, result)
                self.assertIn("on `SessionStart` (matcher group 1, hook 1, working directory for Claude", report)
                self.assertEqual(finding_block(report), finding_block(baseline))
                plain = self.short(project, status=0).splitlines()
                screen = self.short(project, "--expect-repo", "north/demo", status=status).splitlines()
                self.assertEqual(plain[plain.index(STARTUP_ACTION) - 2:plain.index(STARTUP_ACTION) + 1],
                                 screen[screen.index(STARTUP_ACTION) - 2:screen.index(STARTUP_ACTION) + 1])

    # Why: #1913
    def test_a_resume_matcher_or_a_removed_hook_keeps_the_repository_result(self):
        for project, result, status in ((self.north, MATCH, 0), (self.northh, MISMATCH, 3)):
            for label, groups in (("resume", [{"matcher": "resume", "hooks": [HOOK]}]), ("removed", None)):
                with self.subTest(project=project.parent.name, hook=label):
                    self.hooks(project, groups)
                    report = self.scan("--agent", "claude", "--format", "markdown", "--expect-repo", "north/demo",
                                       cwd=project, status=status).stdout
                    self.assert_once(report, result)
                    self.assertEqual("SessionStart" in report, label == "resume")
                    self.assert_once(self.short(project, "--expect-repo", "north/demo", status=status), result)

    # Why: #1913
    def test_comparing_runs_no_git_command_or_hook(self):
        tools = self.root / "tools"
        tools.mkdir()
        marker = self.root / "ran"
        script = f"#!/bin/sh\necho \"$0\" >> '{marker}'\n"
        for path in (tools / "git", self.north / ".git" / "hooks" / "post-checkout",
                     self.north / ".git" / "hooks" / "reference-transaction"):
            path.parent.mkdir(exist_ok=True)
            path.write_text(script, encoding="utf-8")
            path.chmod(0o755)
        environment = {"PATH": os.pathsep.join([str(tools), os.defpath])}
        for args in ((), ("--format", "json"), ("--format", "sarif")):
            with self.subTest(args=args):
                output = self.scan("--agent", "claude", *args, "--expect-repo", "north/demo", cwd=self.north,
                                   env=environment, status=0).stdout
                self.assertIn(MATCH if not args else "match", output)
        self.assertFalse(marker.exists())
