from tests.windows_managed_settings import HKCU_RULE, KEY, LEGACY_RULE, WindowsManagedSettingsCase


class WindowsManagedAdviceTests(WindowsManagedSettingsCase):
    # Why: #979
    def test_windows_policy_findings_give_administrator_advice(self):
        self.registry["HKCU"] = {KEY: True}
        self.write_policy(self.legacy, {})
        markdown, report = self.reports()
        risks = {risk["rule"]: risk for risk in report["risks"]}
        for rule, advice in (
            (HKCU_RULE, "Ask your administrator to review the policy or deploy an administrator-managed policy."),
            (LEGACY_RULE, "Ask your administrator to remove the file and update Claude Code."),
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, risks)
                risk = risks[rule]
                self.assertIn(advice, risk["advice"])
                self.assertIn(advice, markdown)
                note = "Its presence alone does not show who chose the policy."
                self.assertIn(note, risk["explanation"])
                self.assertIn(note, markdown)
