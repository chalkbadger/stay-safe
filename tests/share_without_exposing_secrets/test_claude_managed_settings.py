from tests.managed_settings import KEY, ManagedSettingsCase


class ManagedPrivacyTests(ManagedSettingsCase):
    # Why: #489, #490
    def test_system_policy_values_stay_private_and_scan_leaves_the_file_and_cache_alone(self):
        self.write_managed({
            KEY: True,
            "policyHelper": "private-managed-command",
            "mcpServers": {"private-server-name": {"type": "http", "url": "https://private-managed-url.example"}},
            "sandbox": {"network": {"allowedDomains": ["private-managed-host.example"]}},
            "env": {"EXAMPLE": "private-managed-env"},
        })
        before = self.managed.read_bytes()
        for fmt in ("markdown", "json", "sarif"):
            with self.subTest(format=fmt):
                run = self.scan(fmt, access="inventory")
                self.assertEqual((run.returncode, run.stderr), (0, ""))
                self.assertNotIn("private-", run.stdout + run.stderr)
                if fmt != "sarif":
                    self.assertIn(KEY, run.stdout)
        self.assertEqual(self.managed.read_bytes(), before)
