import html
import json
import subprocess
import sys

from tests.managed_settings import ManagedSettingsCase
from tests.startup_config import StartupConfigCase
from tests.support import fixture_pythonpath, hang_guard


FORMATS = ("markdown", "json", "sarif")
GUARD = """
import os
import sys

def guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        if os.path.basename(os.fsdecode(args[0])).lower() == ".npmrc":
            sys.exit("attempted to open .npmrc")

sys.addaudithook(guard)
from stay_safe.cli import main
sys.exit(main(sys.argv[1:]))
"""


def check_wait(case, run, expected=True, gaps=0):
    case.assertEqual(run.returncode, 2 if gaps else 0)
    if gaps:
        case.assertTrue(run.stderr.startswith(f"{gaps} thing{'s' if gaps > 1 else ''} not checked."), run.stderr)
    else:
        case.assertEqual(run.stderr, "")
    if not expected:
        case.assertNotIn("min-release-age", run.stdout)
        return
    views = [run.stdout]
    if run.stdout.lstrip().startswith("{") and "runs" in (report := json.loads(run.stdout)):
        messages = [result["message"] for scan in report["runs"] for result in scan["results"]]
        views = [" ".join(message["text"] for message in messages),
                 " ".join(html.unescape(message.get("markdown", message["text"])) for message in messages)]
    for view in views:
        for phrase in ("npm config set min-release-age 7", "npm config get min-release-age",
                       "npm 11.10.0 or newer", "seven-day wait", "A project's `.npmrc` or one install can override the wait."):
            case.assertEqual(view.count(phrase), 1, phrase)
        case.assertLess(view.index("Approve only needed scripts and packages"), view.index("min-release-age"))


class NpmWaitTests(StartupConfigCase):
    # Why: #1830
    def test_broad_installs_show_one_week_wait_after_approval_repair(self):
        for rules in (["Bash(npm install:*)"], ["Bash(npm i *)"], ["Bash(npm:*)"], ["Bash"],
                      ["Bash(npm install *)", "Bash(npm i:*)", "Bash(pip install *)", "Bash(git status)"],
                      ["Bash", "Bash(*)", "Bash(npm *)"]):
            self.write_settings({"permissions": {"defaultMode": "default", "allow": rules}}, "user")
            for fmt in FORMATS:
                with self.subTest(rules=rules, fmt=fmt):
                    run = self.scan(fmt)
                    check_wait(self, run)
                    if fmt == "json":
                        finding, = [risk for risk in json.loads(run.stdout)["risks"]
                                    if "min-release-age" in risk.get("advice", "")]
                        self.assertIn("installing arbitrary packages", finding["explanation"])

    # Why: #1830
    def test_no_wait_without_unblocked_arbitrary_npm_arguments(self):
        for rule, blocks, gaps in (
            ("Bash(npm install)", {}, 0), ("Bash(npm i)", {}, 0), ("Bash(npm install lodash)", {}, 0),
            ("Bash(pnpm add *)", {}, 0), ("Bash(npm install *)", {"ask": ["Bash(npm install:*)"]}, 0),
            ("Bash(npm i:*)", {"deny": ["Bash(npm *)"]}, 0),
            ("Bash", {"ask": ["Bash(npm i *)"], "deny": ["Bash(npm install *)"]}, 2),
        ):
            self.write_settings({"permissions": {"defaultMode": "default", "allow": [rule], **blocks}}, "user")
            for fmt in FORMATS:
                with self.subTest(rule=rule, fmt=fmt):
                    check_wait(self, self.scan(fmt), False, gaps)

    # Why: #1830
    def test_project_and_selected_approvals_respect_each_snapshots_blocks(self):
        user = self.home / ".claude/settings.json"
        project = self.project / ".claude/settings.json"
        allow = {"allow": ["Bash(npm install *)"]}
        self.write_settings({"permissions": allow}, "project")
        for blocked in (False, True):
            permissions = {"ask": ["Bash(npm *)"]} if blocked else allow
            self.write_settings({"permissions": {"defaultMode": "default", **permissions}}, "user")
            for fmt in FORMATS:
                with self.subTest(blocked=blocked, fmt=fmt):
                    check_wait(self, self.scan(fmt), not blocked)
                    check_wait(self, self.scan(fmt, "--config", str(user), "--config", str(project)))
        self.write_settings({}, "project")
        self.write_settings(self.user, "user")
        self.write_settings({"permissions": allow}, "local")
        local = self.scan()
        check_wait(self, local, False, 1)
        self.assertIn("settings.local.json", json.loads(local.stdout)["inspection_gaps"][0])

    # Why: #1830
    def test_project_install_advice_leaves_npm_login_unread_and_unreported(self):
        self.write_settings({"permissions": {"allow": ["Bash(npm i:*)"]}}, "project")
        for folder in (self.home, self.project):
            (folder / ".npmrc").write_text("//registry.example/:_authToken=private-dummy-login", encoding="utf-8")
        for fmt in FORMATS:
            with self.subTest(fmt=fmt):
                run = subprocess.run([sys.executable, "-B", "-c", GUARD, "--agent", "claude", "--format", fmt],
                                     cwd=self.project, env={"HOME": str(self.home), "PYTHONPATH": fixture_pythonpath(),
                                                            "STAY_SAFE_TEST_NO_NETWORK": "1"},
                                     text=True, capture_output=True, timeout=hang_guard())
                self.assertNotIn("private-dummy-login", run.stdout + run.stderr)
                check_wait(self, run)


class ManagedNpmWaitTests(ManagedSettingsCase):
    # Why: #1830
    def test_resolved_managed_install_shows_wait_and_administrator_repair(self):
        self.write_managed({"permissions": {"allow": ["Bash(npm install *)"]}})
        for fmt in FORMATS:
            with self.subTest(fmt=fmt):
                run = self.scan(fmt)
                check_wait(self, run)
                self.assertIn("Ask your administrator", run.stdout)
