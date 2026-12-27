import json

from tests.managed_settings import ManagedSettingsCase


class ManagedBypassStep(ManagedSettingsCase):
    # Why: #1534
    def test_read_and_unavailable_policy_leave_one_administrator_step_and_the_exported_gap(self):
        accepted = {"skipDangerousModePermissionPrompt": True}
        self.write_settings(accepted, "user")
        self.write_managed(accepted)
        step = "Check the bypass settings with your administrator."
        gap = "Managed background bypass: " + step
        for access in ("read", "denied"):
            for fmt in ("markdown", "plain", "html", "json", "sarif"):
                with self.subTest(access=access, fmt=fmt):
                    run = self.scan(fmt, access=access)
                    self.assertEqual(run.returncode, 2, run.stderr)
                    if fmt == "json":
                        self.assertEqual(json.loads(run.stdout)["inspection_gaps"].count(gap), 1)
                    elif fmt == "sarif":
                        invocation, = json.loads(run.stdout)["runs"][0]["invocations"]
                        messages = [item["message"]["text"] for item in invocation["toolExecutionNotifications"]]
                        self.assertEqual(messages.count(gap), 1)
                    else:
                        self.assertIn("Managed background bypass", run.stdout)
                        self.assertEqual(run.stdout.count(step), 1)
                        generic = "Review this part of your setup yourself."
                        self.assertEqual(run.stdout.count(generic), int(access == "denied"))
                        if access == "denied":
                            self.assertIn("The path could not be read.", run.stdout)
