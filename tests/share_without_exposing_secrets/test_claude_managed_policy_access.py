from tests.managed_settings import MCP_FILE, MODE_RULE, ManagedSettingsCase


class ManagedPolicyAccessPrivacyTests(ManagedSettingsCase):
    # Why: #978
    def test_managed_access_findings_withhold_account_group_link_and_policy_details_in_each_format(self):
        self.write_managed({"env": {"NAME": "private-managed-policy-value"}})
        group_writable = self.write_drop_in("10-group.json", {"policyHelper": "private-managed-policy-helper"})
        group_writable.chmod(0o664)
        mcp = self.system / MCP_FILE
        mcp.write_text('{"mcpServers":{"private-managed-mcp-name":{"url":"https://private-managed-mcp.example"}}}',
                       encoding="utf-8")
        mcp.chmod(0o646)
        linked = self.drop_ins / "20-linked.json"
        linked.symlink_to(self.root / "private-link-target.json")
        ownership = {self.managed: (45678, 0), group_writable: (0, 45679)}
        for fmt in ("markdown", "json", "plain", "html", "sarif"):
            with self.subTest(format=fmt):
                run = self.scan(fmt, access="inventory", ownership=ownership)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("1 thing not checked", run.stderr)
                self.assertGreaterEqual(run.stdout.count(MODE_RULE), 4)
                self.assertNotIn(linked.name, run.stdout)
                self.assertIn("Managed drop-in 2 (name withheld)", run.stdout)
                for path in (self.managed, group_writable, mcp):
                    self.assertIn(path.name, run.stdout)
                self.assertNotIn("private-", run.stdout + run.stderr)
