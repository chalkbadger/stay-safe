import json

from tests.project_launch_support import formatted_scan
from tests.support import ConfigCase, agent_home, run_home


NOTE = "Stay-safe doesn't check what a script started in auto mode goes on to run."


class AutoScriptGapTests(ConfigCase):
    # Why: #1351
    def test_auto_script_limit_appears_under_not_checked(self):
        home = agent_home(self.root, claude="{}")
        settings = home / ".claude" / "settings.json"
        for mode in ("auto", None, "default", "disabled"):
            permissions = {} if mode is None else {"defaultMode": "auto" if mode == "disabled" else mode}
            if mode == "disabled":
                permissions["disableAutoMode"] = "disable"
            settings.write_text(json.dumps({"permissions": permissions}), encoding="utf-8")
            for output in ("json", "markdown", "sarif"):
                with self.subTest(mode=mode, output=output):
                    run = run_home(home, "--agent", "claude", "--format", output)
                    self.assertIn(run.returncode, (0, 2), run.stderr)
                    report = run.stdout
                    if output == "markdown" and mode in ("auto", None):
                        self.assertIn("Scripts started in auto mode", report.split("## Claude Code not checked", 1)[-1])
                        count = 2 if mode == "auto" else 1
                        noun = "thing" if count == 1 else "things"
                        self.assertRegex(report, rf"(?m)^\d+ findings?, {count} {noun} not checked\.$")
                        self.assertEqual(report.count(NOTE), 1)
                        if mode == "auto":
                            self.assertIn(f"{count} {noun} not checked.", run.stderr)
                    if output == "json":
                        report = json.loads(report).get("auto_mode_script_scope", "")
                    if output == "sarif":
                        report = json.loads(report)["runs"][0].get("properties", {}).get("autoModeScriptScope", "")
                    self.assertEqual(NOTE in report.replace("&#x27;", "'"), mode in ("auto", None))
            for report in formatted_scan(home, "claude", home):
                self.assertEqual(NOTE in report, mode in ("auto", None))
