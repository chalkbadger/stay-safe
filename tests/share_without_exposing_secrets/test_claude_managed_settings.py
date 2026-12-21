from plistlib import FMT_BINARY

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

    # Why: #961, #981
    def test_profile_and_drop_in_values_stay_private_in_all_reports(self):
        data = {
            KEY: True,
            "managedSourcesBehavior": "merge",
            "permissions": {
                "allow": ["Bash(echo private-managed-allow)"],
                "ask": ["Bash(echo private-managed-ask)"],
                "deny": ["WebFetch(domain:private-managed-deny.example)"],
            },
            "policyHelper": "private-managed-command",
            "mcpServers": {"private-server-name": {"type": "http", "url": "https://private-managed-url.example"}},
            "sandbox": {"network": {"allowedDomains": ["private-managed-host.example"]}},
            "env": {"EXAMPLE": "private-managed-env"},
        }
        self.write_profile(data, fmt=FMT_BINARY)
        self.write_drop_in("10-policy.json", data)
        self.write_drop_in("20-broken.json", {"sample": "private-parse-value"}).write_text(
            '{"sample": "private-parse-value"', encoding="utf-8")
        for fmt in ("markdown", "json", "plain", "html", "sarif"):
            with self.subTest(format=fmt):
                run = self.scan(fmt, access="inventory")
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("20-broken.json", run.stdout)
                self.assertNotIn("private-", run.stdout + run.stderr)
                if fmt != "sarif":
                    self.assertIn(self.profile.name, run.stdout)
                    self.assertIn("10-policy.json", run.stdout)
