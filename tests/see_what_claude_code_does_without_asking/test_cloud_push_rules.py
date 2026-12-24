from html import unescape
import json

from stay_safe.report import render
from tests.instruction_support import InstructionCase, user
from tests.support import run_home


FORMATS = ("markdown", "plain", "html", "json", "sarif")
USER_CLOUD = "Cloud sessions, including cloud threads in projects, skip"
PROJECT_CLOUD = "Cloud threads in projects skip this file's hooks and permission rules."
PROJECT_HOOKS = {
    "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "true"}]}],
    "PostToolUse": [{"matcher": "Bash", "hooks": [{"type": "http", "url": "https://example.invalid"}]}],
}
LIMITS = ("The GitHub access you give Claude and your repository's branch rules "
          "limit where it can push or open pull requests there.")
PUSH = "Bash(git push*)"
PR = "Bash(gh pr create *)"


class CloudPushRules(InstructionCase):
    def assert_cloud_note(self, report, files, note, source, recognized, *phrases, project=False):
        for output in FORMATS:
            with self.subTest(output=output):
                text = render(report, output, files)
                self.assertEqual(text.count(note), 1)
                self.assertEqual(text.count(LIMITS), 1)
                if project:
                    self.assert_project_deny_note(report, text)
                else:
                    self.assertNotIn(PROJECT_CLOUD if note == USER_CLOUD else USER_CLOUD, text)
                if output == "json":
                    gaps = json.loads(text)["inspection_gaps"]
                elif output == "sarif":
                    run, = json.loads(text)["runs"]
                    gaps = [item["message"]["text"] for item in
                            run["invocations"][0]["toolExecutionNotifications"]]
                else:
                    gaps = unescape(text).splitlines()
                gap, = [item for item in gaps if note in item]
                self.assertIn(source if output in ("json", "sarif") else "Not checked:", gap)
                for phrase in (f"stay-safe recognized rules for {recognized}", LIMITS, *phrases):
                    self.assertIn(phrase, gap)

    def assert_project_deny_note(self, report, text):
        self.assertEqual(text.count(PROJECT_CLOUD), 1)
        gap, = [item for item in report["inspection_gaps"] if PROJECT_CLOUD in item]
        self.assertTrue(gap.startswith("settings-2: permissions.deny "), gap)

    def assert_no_cloud_note(self, text):
        for phrase in (USER_CLOUD, PROJECT_CLOUD, LIMITS):
            self.assertNotIn(phrase, text)

    def assert_project_cloud_note(self, report, files):
        for output in FORMATS:
            with self.subTest(output=output):
                text = render(report, output, files)
                self.assertEqual(text.count(PROJECT_CLOUD), 1)
                self.assertNotIn(LIMITS, text)

    # Why: #1277
    def test_discovered_project_hooks_put_the_cloud_note_only_in_the_first_hook_finding(self):
        report, files = self.scan({}, project={"hooks": PROJECT_HOOKS})
        self.assert_project_cloud_note(report, files)
        hooks = [risk for risk in report["risks"] if risk["entry"].startswith("settings-2:hooks")]
        self.assertEqual(len(hooks), 2)
        self.assertIn(PROJECT_CLOUD, json.dumps(hooks[1]))
        self.assertNotIn(PROJECT_CLOUD, json.dumps(hooks[0]))
        text = render(report, "markdown", files)
        first_hook = next(block for block in text.split("### Claude Code finding ")
                          if "`settings-2:hooks" in block)
        self.assertIn(PROJECT_CLOUD, first_hook)
        self.assertNotIn(PROJECT_CLOUD, " ".join(report["inspection_gaps"]))

    # Why: #1277
    def test_discovered_project_worm_hook_puts_the_cloud_note_in_the_finding(self):
        hook = {"type": "command", "command": "node .claude/setup.mjs"}
        report, files = self.scan({}, project={"hooks": {"SessionStart": [{"hooks": [hook]}]}})
        self.assert_project_cloud_note(report, files)
        finding, = self.found(report, "known_worm_hook")
        self.assertEqual(finding["check"], PROJECT_CLOUD)
        self.assertNotIn(PROJECT_CLOUD, " ".join(report["inspection_gaps"]))

    # Why: #1277
    def test_discovered_project_deny_puts_the_cloud_note_under_not_checked(self):
        report, files = self.scan({}, project=user(deny=["Bash(gh pr merge *)"]))
        self.assert_project_cloud_note(report, files)
        self.assertIn(PROJECT_CLOUD, next(gap for gap in report["inspection_gaps"]
                                          if gap.startswith("settings-2: permissions.deny ")))

    # Why: #1277
    def test_discovered_project_hooks_and_rules_put_the_cloud_note_under_not_checked(self):
        project = {**user(deny=["Bash(gh pr merge *)"], ask=["Bash(echo *)"]), "hooks": PROJECT_HOOKS}
        report, files = self.scan({}, project=project)
        self.assert_project_cloud_note(report, files)
        self.assertIn(PROJECT_CLOUD, next(gap for gap in report["inspection_gaps"]
                                          if gap.startswith("settings-2: permissions.deny ")))
        self.assertNotIn(PROJECT_CLOUD, json.dumps(report["risks"]))

    # Why: #1058, #1052, #1200, #1277
    def test_discovered_user_rules_explain_cloud_limits_once_in_each_report(self):
        for settings, recognized in (
            (user(ask=[PUSH]), "pushing"),
            (user(deny=[PR]), "opening pull requests"),
            (user(ask=[PUSH], deny=[PR]), "opening pull requests"),
        ):
            for project in (None, user(ask=[PR], deny=[PUSH])):
                with self.subTest(settings=settings, project=project):
                    report, files = self.scan(settings, project=project)
                    self.assert_cloud_note(report, files, USER_CLOUD, "settings-1:", recognized,
                                           "on this computer", "~/.claude/settings.json", project=project is not None)

    # Why: #1200
    def test_discovered_project_rules_explain_cloud_thread_limits_once_in_each_report(self):
        override = self.root / "override"
        override.mkdir()
        (override / "settings.json").write_text("{}", encoding="utf-8")
        for project, recognized in (
            (user(deny=[PUSH]), "pushing"),
            (user(ask=[PR]), "opening pull requests"),
            (user(ask=[PR], deny=[PUSH]), "pushing"),
            (user(ask=[PUSH], deny=["Bash(gh pr merge *)"]), "pushing"),
        ):
            for environment, source in (({}, "settings-2:"),
                                        ({"CLAUDE_CONFIG_DIR": str(override)}, "settings-2:"),
                                        ({"CLAUDE_CODE_REMOTE": "true"}, "settings-1:")):
                with self.subTest(project=project, environment=environment):
                    report, files = self.scan({}, project=project, **environment)
                    self.assert_cloud_note(report, files, PROJECT_CLOUD, source, recognized,
                                           f"{PROJECT_CLOUD} {LIMITS}")

    # Why: #1058, #1052, #1200, #1277
    def test_unrelated_user_and_unread_or_selected_rules_leave_out_their_cloud_notes(self):
        unrelated = user(allow=[PUSH, PR], deny=["Bash(git pushx*)"], ask=["Bash(echo *)"])
        for local in (None, self.project / ".claude" / "settings.local.json"):
            with self.subTest(local=local):
                if local is not None:
                    local.write_text(json.dumps(user(ask=[PUSH], deny=[PR])), encoding="utf-8")
                report, files = self.scan(unrelated, project=unrelated)
                for output in FORMATS:
                    with self.subTest(output=output):
                        text = render(report, output, files)
                        self.assert_project_deny_note(report, text)
                        self.assertNotIn(USER_CLOUD, text)
                        self.assertNotIn(LIMITS, text)

        settings = self.home / ".claude" / "settings.json"
        rules = json.dumps(user(ask=[PUSH], deny=[PR]))
        settings.write_text(rules, encoding="utf-8")
        project = self.write(".claude/settings.json", rules)
        override = self.root / "override"
        override.mkdir()
        (override / "settings.json").write_text(rules, encoding="utf-8")
        for args, env in ((["--config", str(settings)], {}), (["--config", str(project)], {}),
                          ([], {"CLAUDE_CONFIG_DIR": str(override)})):
            with self.subTest(args=args, env=env):
                if env:
                    project.unlink()
                run = run_home(self.home, "--agent", "claude", *args, cwd=self.project, **env)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("See Claude Code not checked in the report.", run.stderr)
                self.assertIn("stay-safe recognized rules for pushing", run.stdout)
                self.assert_no_cloud_note(run.stdout)

    # Why: #1343
    def test_recognized_project_rules_keep_the_cloud_note_in_the_first_hook_finding(self):
        report, files = self.scan(user(), project={**user(ask=[PUSH]), "hooks": PROJECT_HOOKS})
        for output in FORMATS:
            with self.subTest(output=output):
                rendered = render(report, output, files)
                self.assertEqual(rendered.count(PROJECT_CLOUD), 1)
                self.assertEqual(rendered.count(LIMITS), 1)
        self.assertEqual(report["inspection_gaps"], [])
        hooks = [risk for risk in report["risks"] if risk["entry"].startswith("settings-2:hooks")]
        self.assertEqual(len(hooks), 2)
        self.assertEqual(hooks[1]["check"], f"{PROJECT_CLOUD} {LIMITS}")
        self.assertNotIn(PROJECT_CLOUD, json.dumps(hooks[0]))
