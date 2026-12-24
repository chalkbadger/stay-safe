import json

from tests.managed_settings import FILE, ManagedSettingsCase


class ManagedSettingsModeAdviceTests(ManagedSettingsCase):
    # Why: #491, #1345
    def test_a_mode_finding_asks_an_administrator_to_review_and_secure_the_file(self):
        self.write_managed({"policyHelper": "private-managed-command"})
        self.managed.chmod(0o646)
        json_run = self.scan(access="inventory")
        markdown_run = self.scan("markdown", access="inventory")
        for run in (json_run, markdown_run):
            self.assertEqual((run.returncode, run.stderr), (0, ""))
            self.assertNotIn("private-managed-command", run.stdout)
        report = json.loads(json_run.stdout)
        findings = [risk for risk in report["risks"] if FILE in risk.get("title", "")]
        self.assertEqual(len(findings), 1, report["risks"])
        condition = "Depending on ACLs and other access controls, a program running as an ordinary user could have changed the file."
        self.assertIn(condition, findings[0]["explanation"])
        finding_block = markdown_run.stdout.partition("## Claude Code findings")[2].partition("## Claude Code not checked")[0]
        self.assertIn(condition, finding_block)
        advice = findings[0]["advice"]
        self.assertIn("Ask your administrator to check the policy", advice)
        self.assertIn("secure the file's permissions", advice)
        self.assertIn(f"*What to do:* {advice}", markdown_run.stdout)
