from tests.startup_config import CHROME, IDE, REMOTE, StartupConfigCase


class ClaudeStartupConfigPrivacyTests(StartupConfigCase):
    # Why: #483
    def test_startup_reports_withhold_account_fields_paths_hosts_and_malformed_values(self):
        self.write_config({
            CHROME: True,
            IDE: {"host": "private-ide.example"},
            REMOTE: False,
            "oauthAccount": {"emailAddress": "private-user@example.com", "accessToken": "private-token"},
            "projects": {"/private-checkout": {"mcpServers": {}}},
            "workflowSizeGuideline": "private-workflow",
        })
        for fmt in ("markdown", "json", "sarif"):
            with self.subTest(fmt=fmt):
                run = self.scan(fmt)
                self.assertEqual(run.returncode, 2)
                self.assertIn(CHROME, run.stdout)
                self.assertIn(IDE, run.stdout)
                for private in ("private-ide.example", "private-user@example.com", "private-token", "oauthAccount",
                                "/private-checkout", "workflowSizeGuideline", "private-workflow"):
                    self.assertNotIn(private, run.stdout + run.stderr)
