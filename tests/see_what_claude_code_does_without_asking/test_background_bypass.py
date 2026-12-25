import json
import re

from tests.managed_settings import ManagedSettingsCase
from tests.windows_managed_settings import HKLM, WindowsManagedSettingsCase


RULE = "claude_background_bypass"
ACCEPT = "skipDangerousModePermissionPrompt"
ACCEPTED = {ACCEPT: True}
DISABLE = {"permissions": {"disableBypassPermissionsMode": "disable"}}
USER_SETTINGS = "~/.claude/settings.json"


class BackgroundBypassTests(ManagedSettingsCase):
    def background(self, *args):
        run = self.scan("json", *args)
        self.assertIn(run.returncode, (0, 2), run.stderr)
        return self.findings_for_rule(json.loads(run.stdout), RULE)

    def warning(self, *locations):
        findings = self.background()
        self.assertEqual(len(findings), 1, findings)
        warning, = findings
        self.assertIn("background session", (warning["title"] + warning["explanation"]).lower())
        self.assertIn("skip the usual permission prompts", warning["explanation"])
        markdown = self.scan("markdown")
        self.assertIn(markdown.returncode, (0, 2), markdown.stderr)
        self.assertIn(warning["explanation"], markdown.stdout)
        self.assertIn(warning["advice"], markdown.stdout)
        for location in locations:
            self.assertIn(f"`{location}`", warning["advice"])
        return warning["advice"]

    # Why: #1435
    def test_only_saved_user_or_managed_acceptance_warns_even_in_manual_mode(self):
        for user, project, managed, location in (
            (ACCEPTED, {}, {}, USER_SETTINGS),
            ({}, {}, ACCEPTED, self.system_path(self.managed)),
            ({}, {}, {}, None),
            ({ACCEPT: False}, {}, {ACCEPT: False}, None),
            ({ACCEPT: "true"}, {}, {ACCEPT: "true"}, None),
            ({}, ACCEPTED, {}, None),
        ):
            with self.subTest(user=user, project=project, managed=managed):
                self.write_settings(user, "user")
                self.write_settings(project, "project")
                self.write_managed(managed)
                if location:
                    self.warning(location)
                else:
                    self.assertEqual(self.background(), [])

    # Why: #1435
    def test_a_user_or_selected_managed_disable_clears_the_warning(self):
        for disabled in ("user", "managed", "drop-in"):
            with self.subTest(disabled=disabled):
                self.write_settings({**ACCEPTED, **(DISABLE if disabled == "user" else {})}, "user")
                self.write_managed({**ACCEPTED, **(DISABLE if disabled == "managed" else {})})
                self.write_drop_in("policy.json", DISABLE if disabled == "drop-in" else {})
                self.assertEqual(self.background(), [])

    # Why: #1435
    def test_project_disables_leave_the_background_warning_visible(self):
        for scope in ("project", "local"):
            for user, managed, location in ((ACCEPTED, {}, USER_SETTINGS),
                                            ({}, ACCEPTED, self.system_path(self.managed))):
                with self.subTest(scope=scope, location=location):
                    self.write_settings(user, "user")
                    self.write_settings(DISABLE if scope == "project" else {}, "project")
                    self.write_settings(DISABLE if scope == "local" else {}, "local")
                    self.write_managed(managed)
                    self.warning(location)

    # Why: #1435
    def test_a_managed_disable_overridden_by_policy_precedence_leaves_the_warning_visible(self):
        self.write_settings(ACCEPTED, "user")
        self.write_managed(DISABLE)
        self.write_profile({"cleanupPeriodDays": 7})
        self.warning(USER_SETTINGS)
        self.write_profile({"managedSourcesBehavior": "merge", "cleanupPeriodDays": 7})
        self.assertEqual(self.background(), [])
        self.profile.unlink()

    # Why: #1435
    def test_managed_drop_ins_merge_the_disable_by_nested_key(self):
        self.write_settings(ACCEPTED, "user")
        self.write_managed(DISABLE)
        self.write_drop_in("10-unrelated.json", {"permissions": {"allow": []}})
        self.assertEqual(self.background(), [])
        self.write_drop_in("20-unchecked-value.json", {"permissions": {"disableBypassPermissionsMode": None}})
        self.warning(USER_SETTINGS)

    # Why: #1435
    def test_invalid_managed_acceptance_has_a_gap_that_withholds_the_value(self):
        value = "private-test-value"
        self.write_managed({ACCEPT: value})
        gap = f"{self.system_path(self.managed)}: {ACCEPT} must be true or false."
        for fmt in ("json", "markdown"):
            with self.subTest(format=fmt):
                run = self.scan(fmt)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertNotIn(value, run.stdout + run.stderr)
                if fmt == "json":
                    report = json.loads(run.stdout)
                    self.assertIn(gap, report["inspection_gaps"])
                    self.assert_no_finding(report, RULE)
                else:
                    self.assertIn(self.system_path(self.managed), run.stdout)
                    self.assertIn(f"{ACCEPT} must be true or false", run.stdout.replace("`", ""))

    # Why: #1435
    def test_profile_acceptance_names_the_configuration_profile_for_the_administrator(self):
        self.write_profile(ACCEPTED)
        location = self.system_path(self.profile)
        advice = self.warning(location)
        self.assertIn(f"Ask your administrator to remove `{ACCEPT}` or set it to `false` in the "
                      f"macOS configuration profile `{location}`.", advice)
        self.write_profile({ACCEPT: False})
        self.assertEqual(self.background(), [])

    # Why: #1435
    def test_managed_acceptance_uses_the_selected_profile_or_merge_value(self):
        self.write_managed(ACCEPTED)
        file = self.system_path(self.managed)
        for profile, location in (
            ({"cleanupPeriodDays": 7}, None),
            ({ACCEPT: False}, None),
            ({"managedSourcesBehavior": "merge", ACCEPT: False}, None),
            ({"managedSourcesBehavior": "merge", "cleanupPeriodDays": 7}, file),
        ):
            with self.subTest(profile=profile):
                self.write_profile(profile)
                if location:
                    advice = self.warning(location)
                    self.assertNotIn(self.system_path(self.profile), advice)
                else:
                    self.assertEqual(self.background(), [])

    # Why: #1435
    def test_effective_drop_in_acceptance_overrides_the_file_without_overriding_user_acceptance(self):
        self.write_managed(ACCEPTED)
        drop_in = self.write_drop_in("acceptance.json", {ACCEPT: False})
        self.assertEqual(self.background(), [])
        self.write_settings(ACCEPTED, "user")
        advice = self.warning(USER_SETTINGS)
        self.assertNotIn(self.system_path(self.managed), advice)
        self.assertNotIn(self.system_path(drop_in), advice)

    # Why: #1435
    def test_removing_profile_acceptance_would_reveal_the_file_acceptance(self):
        self.write_managed(ACCEPTED)
        self.write_profile(ACCEPTED)
        location = self.system_path(self.profile)
        advice = self.warning(location)
        self.assertNotIn(self.system_path(self.managed), advice)
        step = advice.split(". To turn off bypass mode, ")[0]
        self.assertTrue(step.startswith("Ask your administrator to set "), step)
        setting, value, path = re.findall(r"`([^`]+)`", step)
        self.assertEqual((setting, value, path), (ACCEPT, "false", location))
        self.write_profile({setting: json.loads(value)})
        self.assertEqual(self.background(), [])

    # Why: #1435
    def test_each_advised_edit_clears_the_warning_when_user_and_managed_acceptance_apply(self):
        drop_in = self.write_drop_in("acceptance.json", {})
        paths = {USER_SETTINGS: self.home / ".claude" / "settings.json",
                 self.system_path(self.managed): self.managed,
                 self.system_path(drop_in): drop_in}
        for remedy, fallback in (("remove", False), ("false", False), ("disable", False),
                                 ("false", True), ("disable", True)):
            with self.subTest(remedy=remedy, fallback=fallback):
                self.write_settings(ACCEPTED, "user")
                self.write_managed(ACCEPTED)
                self.write_drop_in("acceptance.json", ACCEPTED if fallback else {})
                effective = self.system_path(drop_in if fallback else self.managed)
                shadowed = self.system_path(self.managed if fallback else drop_in)
                advice = self.warning(USER_SETTINGS, effective)
                self.assertNotIn(shadowed, advice)
                acceptance_edit, disable_edit = advice.split(". To turn off bypass mode, ")
                setting, false, *locations = re.findall(r"`([^`]+)`", acceptance_edit)
                self.assertEqual((setting, false), (ACCEPT, "false"))
                self.assertCountEqual(locations, [USER_SETTINGS, effective])
                self.assertEqual(acceptance_edit.startswith("Remove "), not fallback)
                if remedy == "disable":
                    setting, value, location = re.findall(r"`([^`]+)`", disable_edit)
                    self.assertEqual((setting, value), ("permissions.disableBypassPermissionsMode", '"disable"'))
                    path = paths[location]
                    data = json.loads(path.read_text(encoding="utf-8"))
                    group, key = setting.split(".")
                    data.setdefault(group, {})[key] = json.loads(value)
                    path.write_text(json.dumps(data), encoding="utf-8")
                else:
                    for location in locations:
                        path = paths[location]
                        data = json.loads(path.read_text(encoding="utf-8"))
                        if remedy == "remove":
                            data.pop(setting)
                        else:
                            data[setting] = json.loads(false)
                        path.write_text(json.dumps(data), encoding="utf-8")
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
    def test_registry_acceptance_names_the_policy_for_the_administrator(self):
        self.registry["HKLM"] = ACCEPTED
        markdown, report = self.reports()
        finding, = self.findings_for_rule(report, RULE)
        self.assertIn(f"Ask your administrator to remove `{ACCEPT}` or set it to `false` in the "
                      f"Windows registry policy `{HKLM}`.", finding["advice"])
        self.assertIn(finding["advice"], markdown)
        self.registry["HKLM"] = {ACCEPT: False}
        _, report = self.reports()
        self.assert_no_finding(report, RULE)
