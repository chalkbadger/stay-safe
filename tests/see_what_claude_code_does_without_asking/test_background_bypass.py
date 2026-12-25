import json
import re

from tests.managed_settings import ManagedSettingsCase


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
    def test_a_bypass_disable_in_any_inspected_scope_clears_the_warning(self):
        for disabled in ("user", "project", "managed"):
            with self.subTest(disabled=disabled):
                self.write_settings({**ACCEPTED, **(DISABLE if disabled == "user" else {})}, "user")
                self.write_settings(DISABLE if disabled == "project" else {}, "project")
                self.write_managed({**ACCEPTED, **(DISABLE if disabled == "managed" else {})})
                self.assertEqual(self.background(), [])

    # Why: #1435
    def test_each_advised_edit_clears_the_warning_when_several_sources_save_acceptance(self):
        drop_in = self.write_drop_in("acceptance.json", ACCEPTED)
        paths = {USER_SETTINGS: self.home / ".claude" / "settings.json",
                 self.system_path(self.managed): self.managed,
                 self.system_path(drop_in): drop_in}
        for remedy in ("remove", "false", "disable"):
            with self.subTest(remedy=remedy):
                self.write_settings(ACCEPTED, "user")
                self.write_managed(ACCEPTED)
                self.write_drop_in("acceptance.json", ACCEPTED)
                advice = self.warning(*paths)
                acceptance_edit, disable_edit = advice.split(". To turn off bypass mode, ")
                setting, false, *locations = re.findall(r"`([^`]+)`", acceptance_edit)
                self.assertEqual((setting, false), (ACCEPT, "false"))
                self.assertCountEqual(locations, paths)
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
                            self.assertTrue(acceptance_edit.startswith("Remove "))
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
