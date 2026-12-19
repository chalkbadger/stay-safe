from tests.windows_managed_settings import HKCU, HKCU_RULE, KEY, LEGACY_RULE, WindowsManagedSettingsCase


class WindowsManagedRiskTests(WindowsManagedSettingsCase):
    # Why: #979
    def test_hkcu_warns_only_when_it_supplies_local_policy(self):
        self.registry["HKCU"] = {KEY: True}
        self.assert_hkcu_warning(True)
        self.registry["HKLM"] = {"managedSourcesBehavior": "merge", KEY: False}
        self.assert_hkcu_warning(False)
        del self.registry["HKLM"]
        self.write_policy(self.managed, {KEY: False})
        self.assert_hkcu_warning(False)
        self.managed.unlink()
        drop_in = self.drop_ins / "10-policy.json"
        self.write_policy(drop_in, {KEY: False})
        self.assert_hkcu_warning(False)
        drop_in.unlink()
        self.assert_hkcu_warning(True)
        self.registry["HKLM"] = {"model": None}
        self.assert_hkcu_warning(True)
        self.registry["HKLM"]["permissions"] = {"deny": ["Bash"]}
        self.assert_hkcu_warning(False)
        for control in ({"managedSourcesBehavior": "merge"}, {"wslInheritsWindowsSettings": True}):
            with self.subTest(control=control):
                self.registry["HKCU"] = control
                self.assert_hkcu_warning(False)
                self.registry.update(HKCU={KEY: True}, HKLM=control)
                self.assert_hkcu_warning(True)

    def assert_hkcu_warning(self, expected):
        markdown, report = self.reports()
        risks = [risk for risk in report["risks"] if risk["rule"] == HKCU_RULE]
        self.assertEqual(bool(risks), expected)
        self.assertEqual(HKCU_RULE in markdown, expected)
        if expected:
            risk, = risks
            for text in (markdown, risk["explanation"]):
                self.assertIn(HKCU, text)
                self.assertIn("any program running as you could have written", text)
                self.assertIn("Remote settings take precedence when delivered", text)
            self.assertIn("chosen local policy", risk["configured_evidence"])

    # Why: #979
    def test_legacy_file_warns_by_presence_and_stays_unread(self):
        markdown, report = self.reports()
        self.assertNotIn(LEGACY_RULE, markdown)
        self.assertNotIn(LEGACY_RULE, {risk["rule"] for risk in report["risks"]})
        self.legacy.parent.mkdir(parents=True)
        self.legacy.write_text("private-legacy-malformed", encoding="utf-8")
        markdown, report = self.reports()
        risks = {risk["rule"]: risk for risk in report["risks"]}
        self.assertIn(LEGACY_RULE, risks)
        risk = risks[LEGACY_RULE]
        for text in (markdown, risk["explanation"]):
            self.assertIn(str(self.legacy), text)
            self.assertIn("before 2.1.75 loaded it", text)
            self.assertIn("2.1.75 and later ignore it", text)
        self.assertIn("file present", risk["configured_evidence"])
        self.assertNotIn("managed_policy", report)
