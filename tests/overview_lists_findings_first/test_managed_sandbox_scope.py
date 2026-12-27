from tests.managed_settings import ManagedSettingsCase


class ManagedSandboxScope(ManagedSettingsCase):
    # Why: #1534
    def test_user_switch_is_file_scoped_beside_the_managed_sandbox_summary_in_both_directions(self):
        for enabled in (True, False):
            self.write_settings({"permissions": {"defaultMode": "auto"}, "sandbox": {"enabled": enabled}}, "user")
            self.write_managed({"sandbox": {"enabled": not enabled}})
            path = self.system_path(self.managed)
            for fmt in ("markdown", "plain", "html"):
                with self.subTest(enabled=enabled, fmt=fmt):
                    text = self.scan(fmt).stdout.replace("`", "").replace("<code>", "").replace("</code>", "")
                    opening, setup = text.split("Claude Code setup", 1)
                    self.assertIn(f"Managed policy in {path} leaves the Bash sandbox off" if enabled else
                                  f"Bash sandbox is on in {path}", opening)
                    self.assertIn("Sandbox in this file: " + ("on" if enabled else "off"), setup)
                    if not enabled:
                        self.assertIn("managed policy turns the Bash sandbox on", opening)
