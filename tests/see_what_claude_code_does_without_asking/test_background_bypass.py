import json
import re

from tests.managed_settings import ManagedSettingsCase
from tests.windows_managed_settings import WindowsManagedSettingsCase


RULE = "claude_background_bypass"
ACCEPT = "skipDangerousModePermissionPrompt"
ACCEPTED = {ACCEPT: True}
DISABLE = {"permissions": {"disableBypassPermissionsMode": "disable"}}
USER_SETTINGS = "~/.claude/settings.json"
GAP = "Managed background bypass: Check the bypass settings with your administrator."


class BackgroundBypassTests(ManagedSettingsCase):
    def background(self, *args):
        run = self.scan("json", *args)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        report = json.loads(run.stdout)
        self.assertNotIn(GAP, report["inspection_gaps"])
        return self.findings_for_rule(report, RULE)

    def warning(self):
        findings = self.background()
        self.assertEqual(len(findings), 1, findings)
        warning, = findings
        self.assertIn("background session", (warning["title"] + warning["explanation"]).lower())
        self.assertIn("skip the usual permission prompts", warning["explanation"])
        markdown = self.scan("markdown")
        self.assertIn(markdown.returncode, (0, 2), markdown.stderr)
        self.assertIn(warning["explanation"], markdown.stdout)
        self.assertIn(warning["advice"], markdown.stdout)
        self.assertIn(f"`{USER_SETTINGS}`", warning["advice"])
        return warning["advice"]

    # Why: #1435
    def test_saved_user_acceptance_warns_in_manual_mode_with_absent_or_unrelated_managed_settings(self):
        self.write_settings(ACCEPTED, "user")
        self.warning()
        self.write_managed({"permissions": {"allow": []}})
        self.write_profile({"cleanupPeriodDays": 7})
        self.warning()

    # Why: #1435
    def test_without_user_acceptance_or_with_user_disable_there_is_no_warning(self):
        for settings in ({}, {ACCEPT: False}, {ACCEPT: "true"}, {**ACCEPTED, **DISABLE}):
            with self.subTest(settings=settings):
                self.write_settings(settings, "user")
                self.write_settings(ACCEPTED, "project")
                self.assertEqual(self.background(), [])

    # Why: #1435
    def test_a_user_file_that_may_not_load_leaves_only_the_file_warning(self):
        settings = {**ACCEPTED, "sandbox": {"network": {"httpProxyPort": None}}}
        self.write_settings(settings, "user")
        result = self.scan("json")
        self.assertEqual(result.returncode, 2, result.stderr)
        report = json.loads(result.stdout)
        self.assert_no_finding(report, RULE)
        self.assertTrue(any("Remove sandbox.network.httpProxyPort" in gap for gap in report["inspection_gaps"]))
        settings["sandbox"]["network"]["httpProxyPort"] = 8080
        self.write_settings(settings, "user")
        self.warning()

    # Why: #1435
    def test_project_disables_leave_the_background_warning_visible(self):
        self.write_settings(ACCEPTED, "user")
        for scope in ("project", "local"):
            with self.subTest(scope=scope):
                self.write_settings(DISABLE if scope == "project" else {}, "project")
                self.write_settings(DISABLE if scope == "local" else {}, "local")
                self.warning()

    def assert_managed_gap(self, *, access="read", withheld=None):
        structured = self.scan("json", access=access)
        markdown = self.scan("markdown", access=access)
        self.assertEqual(structured.returncode, 2, structured.stderr)
        self.assertEqual(markdown.returncode, 2, markdown.stderr)
        report = json.loads(structured.stdout)
        self.assert_no_finding(report, RULE)
        self.assertEqual(report["inspection_gaps"].count(GAP), 1)
        self.assertIn("Managed background bypass", markdown.stdout)
        self.assertIn("Check the bypass settings with your administrator.", markdown.stdout)
        if withheld is not None:
            for run in (structured, markdown):
                self.assertNotIn(withheld, run.stdout + run.stderr)

    # Why: #1435
    def test_managed_bypass_keys_give_one_gap_with_or_without_user_acceptance(self):
        for user in ({}, ACCEPTED):
            self.write_settings(user, "user")
            for managed in (ACCEPTED, {ACCEPT: False}, DISABLE):
                with self.subTest(user=user, managed=managed):
                    self.write_managed(managed)
                    self.assert_managed_gap()
        self.write_managed({})
        self.write_profile({"cleanupPeriodDays": 7})
        self.write_drop_in("policy.json", {**ACCEPTED, **DISABLE})
        self.assert_managed_gap()

    # Why: #1435
    def test_managed_gap_withholds_invalid_acceptance(self):
        value = "private-test-value"
        self.write_managed({ACCEPT: value})
        self.assert_managed_gap(withheld=value)

    # Why: #1435
    def test_unreadable_managed_settings_leave_a_gap_with_saved_user_acceptance(self):
        self.write_settings(ACCEPTED, "user")
        self.write_managed({})
        self.assert_managed_gap(access="denied")

    # Why: #1435
    def test_each_advised_edit_clears_the_warning_by_changing_only_the_user_file(self):
        path = self.home / ".claude" / "settings.json"
        self.write_managed({"permissions": {"allow": []}})
        for remedy in ("remove", "false", "disable"):
            with self.subTest(remedy=remedy):
                self.write_settings(ACCEPTED, "user")
                original = json.loads(path.read_text(encoding="utf-8"))
                advice = self.warning()
                acceptance_edit, disable_edit = advice.split(". To turn off bypass mode, ")
                if remedy == "disable":
                    setting, value, location = re.findall(r"`([^`]+)`", disable_edit)
                    self.assertEqual((setting, value, location),
                                     ("permissions.disableBypassPermissionsMode", '"disable"', USER_SETTINGS))
                    group, key = setting.split(".")
                    original[group][key] = json.loads(value)
                else:
                    setting, false, location = re.findall(r"`([^`]+)`", acceptance_edit)
                    self.assertEqual((setting, false, location), (ACCEPT, "false", USER_SETTINGS))
                    if remedy == "remove":
                        self.assertTrue(acceptance_edit.startswith("Remove "))
                        original.pop(setting)
                    else:
                        original[setting] = json.loads(false)
                path.write_text(json.dumps(original), encoding="utf-8")
                self.assertEqual(self.background(), [])

    # Why: #1435
    def test_explicit_snapshots_do_not_infer_user_or_managed_scope(self):
        self.write_settings(ACCEPTED, "user")
        self.write_managed(ACCEPTED)
        user = self.home / ".claude" / "settings.json"
        disable = self.config(json.dumps(DISABLE), "disable.json")
        self.assertEqual(self.background("--config", str(user), "--config", str(disable)), [])
        self.assertEqual(self.background("--config", str(self.managed)), [])


class WindowsBackgroundBypassTests(WindowsManagedSettingsCase):
    # Why: #1435
    def test_registry_acceptance_leaves_managed_background_bypass_unchecked(self):
        self.registry["HKLM"] = ACCEPTED
        markdown, report = self.reports(status=2)
        self.assert_no_finding(report, RULE)
        self.assertEqual(report["inspection_gaps"].count(GAP), 1)
        self.assertIn("Managed background bypass", markdown)
