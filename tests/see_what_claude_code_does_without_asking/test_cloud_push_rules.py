from html import unescape
import json

from stay_safe.report import render
from tests.instruction_support import InstructionCase, user
from tests.support import run_home


FORMATS = ("markdown", "plain", "html", "json", "sarif")
CLOUD = "Cloud sessions, including cloud threads in projects, skip"
PUSH = "Bash(git push*)"
PR = "Bash(gh pr create *)"


class CloudPushRules(InstructionCase):
    # Why: #1058, #1052
    def test_discovered_user_rules_explain_cloud_limits_once_in_each_report(self):
        for settings, recognized in (
            (user(ask=[PUSH]), "pushing"),
            (user(deny=[PR]), "opening pull requests"),
            (user(ask=[PUSH], deny=[PR]), "opening pull requests"),
        ):
            with self.subTest(settings=settings):
                report, files = self.scan(settings, project=user(ask=[PR], deny=[PUSH]))
                for output in FORMATS:
                    with self.subTest(output=output):
                        text = render(report, output, files)
                        self.assertEqual(text.count(CLOUD), 1)
                        if output == "json":
                            gaps = json.loads(text)["inspection_gaps"]
                        elif output == "sarif":
                            run, = json.loads(text)["runs"]
                            gaps = [note["message"]["text"] for note in
                                    run["invocations"][0]["toolExecutionNotifications"]]
                        else:
                            gaps = unescape(text).splitlines()
                        gap, = [item for item in gaps if CLOUD in item]
                        for phrase in (f"stay-safe recognized rules for {recognized}", "on this computer",
                                       "~/.claude/settings.json", "GitHub access you give Claude",
                                       "repository's branch rules", "limit what it can push"):
                            self.assertIn(phrase, gap)

    # Why: #1058, #1052
    def test_rules_outside_discovered_user_settings_leave_out_the_cloud_note(self):
        for settings, project in (
            (user(), user(deny=[PUSH], ask=[PR])),
            (user(allow=[PUSH, PR], deny=["Bash(git pushx*)"], ask=["Bash(echo *)"]), None),
        ):
            with self.subTest(settings=settings, project=project):
                report, files = self.scan(settings, project=project)
                for output in FORMATS:
                    self.assertNotIn(CLOUD, render(report, output, files))

        settings = self.home / ".claude" / "settings.json"
        rules = json.dumps(user(ask=[PUSH], deny=[PR]))
        settings.write_text(rules, encoding="utf-8")
        override = self.root / "override"
        override.mkdir()
        (override / "settings.json").write_text(rules, encoding="utf-8")
        for args, env in ((["--config", str(settings)], {}), ([], {"CLAUDE_CONFIG_DIR": str(override)})):
            with self.subTest(args=args, env=env):
                run = run_home(self.home, "--agent", "claude", *args, cwd=self.project, **env)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("See Claude Code not checked in the report.", run.stderr)
                self.assertIn("stay-safe recognized rules for pushing", run.stdout)
                self.assertNotIn(CLOUD, run.stdout)
