from tests.managed_settings import ManagedSettingsCase


class ManagedChecks(ManagedSettingsCase):
    # Why: #1534
    def test_peer_and_network_checks_name_the_unchecked_fields_after_reading_policy(self):
        self.write_settings({"permissions": {"defaultMode": "auto", "allow": ["Bash(npm test)"]}}, "user")
        self.write_managed({"sandbox": {"enabled": True}})
        for fmt in ("markdown", "plain", "html"):
            with self.subTest(fmt=fmt):
                text = self.scan(fmt).stdout.replace("`", "").replace("<code>", "").replace("</code>", "")
                self.assertIn(self.system_path(self.managed), text)
                self.assertNotIn("can't see them", text)
                for fields in ("crossSessionInbound and autoMode.classifyAllShell",
                               "strictAllowlist and allowManagedDomainsOnly"):
                    self.assertIn("Unchecked in managed policy and --settings: " + fields, text)

    # Why: #1534
    def test_auto_mode_limits_override_check_to_unchecked_sources_after_reading_a_drop_in(self):
        self.write_settings({"permissions": {"defaultMode": "auto"}, "sandbox": {"enabled": True}}, "user")
        path = self.write_drop_in("20-policy.json", {"allowManagedHooksOnly": True})
        for fmt in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(fmt=fmt):
                text = self.scan(fmt).stdout
                self.assertNotIn("and managed settings for overrides", text)
                self.assertIn("Check .claude/settings.local.json, --settings and unchecked policy for overrides.", text)
                if fmt == "markdown":
                    self.assertIn(self.system_path(path), text)
