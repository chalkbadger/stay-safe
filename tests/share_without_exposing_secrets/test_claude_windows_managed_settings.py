from tests.windows_managed_settings import HKCU, HKLM, KEY, LEGACY_RULE, WindowsManagedSettingsCase


class WindowsManagedPrivacyTests(WindowsManagedSettingsCase):
    # Why: #979, #983
    def test_private_windows_policy_values_stay_out_of_each_format(self):
        self.registry.update(HKLM={"env": {"EXAMPLE": "private-machine-value"}, KEY: True},
                             HKCU={"policyHelper": "private-user-command", KEY: False})
        self.write_policy(self.managed, {"model": "private-file-value", KEY: True})
        self.write_policy(self.drop_ins / "10-policy.json", {"model": "private-drop-in-value", KEY: False})
        self.write_policy(self.legacy, {"model": "private-legacy-value"})
        for fmt in ("markdown", "json", "plain", "html", "sarif"):
            with self.subTest(format=fmt):
                run = self.scan(fmt)
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                self.assertIn(LEGACY_RULE, run.stdout)
                if fmt != "sarif":
                    for path in (HKLM, HKCU, self.managed.name, "10-policy.json"):
                        self.assertIn(path.replace("\\", "\\\\") if fmt == "json" else path, run.stdout)
                self.assertNotIn("private-", run.stdout + run.stderr)
