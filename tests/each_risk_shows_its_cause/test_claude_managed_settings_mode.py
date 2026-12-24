import json
import sys

from tests.support import with_claude_finding_titles
from tests.managed_settings import FILE, KEY, SOURCE, SYSTEM_FOLDERS, ManagedSettingsCase


class ManagedSettingsModeTests(ManagedSettingsCase):
    # Why: #491, #1345
    def test_other_write_warns_on_readable_policy_without_hiding_the_switch(self):
        path = f"/{SYSTEM_FOLDERS[sys.platform]}/{FILE}"
        self.write_settings({"permissions": {"defaultMode": "bypassPermissions"}}, "user")
        for mode, policy in ((0o664, {KEY: True}), (0o646, {KEY: True}), (0o646, {})):
            with self.subTest(mode=oct(mode), policy=policy):
                self.write_managed(policy)
                self.managed.chmod(mode)
                json_run = self.scan(access="inventory")
                markdown_run = self.scan("markdown", access="inventory")
                for run in (json_run, markdown_run):
                    self.assertEqual((run.returncode, run.stderr), (0, ""))

                report = json.loads(json_run.stdout)
                self.assertEqual(report["inspection_gaps"], [])
                self.assertEqual(report["file_inspection"], "complete for supported fields")
                switches = [entry["observations"][0] for entry in report["catalog"]
                            if entry["source"] == SOURCE and entry["name"] == KEY]
                self.assertEqual(switches, ["true"] if KEY in policy else [])
                self.assertEqual(f"`{KEY}` = `true`" in markdown_run.stdout, KEY in policy)

                findings = [f"{risk['title']} {risk['explanation']}" for risk in report["risks"] if path in risk.get("title", "")]
                summary, _, markdown_findings = with_claude_finding_titles(markdown_run.stdout).partition("## Claude Code findings")
                markdown_findings = markdown_findings.partition("## Claude Code not checked")[0]
                if mode == 0o646:
                    self.assertEqual(len(findings), 1, report["risks"])
                    self.assertIn("**Command permissions and file access**", summary)
                    for output in (findings[0], markdown_findings):
                        self.assertIn(path, output)
                        self.assertIn("other-write bit", output)
                        self.assertIn("a program running as an ordinary user could have changed", output)
                else:
                    self.assertEqual(findings, [])
                    self.assertIn("**Shell commands and permission mode**", summary)
                    self.assertNotIn("other-write bit", markdown_findings)

    # Why: #491, #1345
    def test_an_invalid_switch_keeps_its_gap_and_the_mode_finding(self):
        self.write_managed({KEY: "yes"})
        self.managed.chmod(0o646)
        run = self.scan()
        self.assertEqual(run.returncode, 2)
        self.assertIn("1 thing not checked", run.stderr)
        report = json.loads(run.stdout)
        self.assertTrue(any(FILE in gap and f"{KEY} must be true or false" in gap for gap in report["inspection_gaps"]))
        self.assertEqual(sum(FILE in risk.get("title", "") and "other-write bit" in risk.get("title", "")
                             for risk in report["risks"]), 1)

    # Why: #491, #1345
    def test_an_unusable_policy_object_gets_a_gap_without_a_mode_finding(self):
        self.managed.write_text("[]", encoding="utf-8")
        self.managed.chmod(0o646)
        run = self.scan()
        self.assertEqual(run.returncode, 2)
        self.assertIn("1 thing not checked", run.stderr)
        report = json.loads(run.stdout)
        self.assertTrue(any(FILE in gap and "valid JSON object" in gap for gap in report["inspection_gaps"]))
        self.assertFalse(any(FILE in risk.get("title", "") for risk in report["risks"]))
