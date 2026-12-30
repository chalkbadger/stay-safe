import json

from tests.managed_settings import ManagedSettingsCase

ENABLED = "sandbox.enabled"
FALLBACK = "sandbox.failIfUnavailable"
RETRY = "sandbox.allowUnsandboxedCommands"
BYPASS = "permissions.disableBypassPermissionsMode"
SHELL_READS = "unsandboxed_reads"
LOCK = {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False}


class ManagedSandboxTests(ManagedSettingsCase):
    def assert_setting(self, report, markdown, field, value, path):
        entries = [row for row in report["catalog"]
                   if row["name"] == field and row.get("configured_in") == path]
        self.assertEqual(len(entries), 1, (field, path, entries))
        entry, = entries
        self.assertEqual(entry["observations"][0], value)
        lines = [line for line in markdown.splitlines() if f"`{field}`" in line and f"`{path}`" in line]
        self.assertTrue(any(f"`{value}`" in line for line in lines), (field, path, lines))

    # Why: #1459
    def test_managed_sandbox_recipe_supersedes_user_values_in_both_reports(self):
        path = self.system_path(self.managed)
        for scenario in ("user-only", "managed-only", "conflict"):
            with self.subTest(scenario=scenario):
                self.write_settings({"permissions": {"defaultMode": "auto"}}, "user")
                if scenario != "managed-only":
                    enabled = scenario == "user-only"
                    self.write_settings({"permissions": {"defaultMode": "auto"},
                                         "sandbox": {"enabled": enabled, "failIfUnavailable": enabled,
                                                     "allowUnsandboxedCommands": not enabled,
                                                     "autoAllowBashIfSandboxed": False}}, "user")
                if scenario != "user-only":
                    self.write_managed({"sandbox": {**LOCK, "credentials": {"files": [
                        {"path": "~/.ssh", "mode": "deny"}, {"path": "/private-fixture-credential", "mode": "deny"}]}},
                        "permissions": {"disableBypassPermissionsMode": "disable"}})
                raw = self.scan()
                report = json.loads(raw.stdout)
                md = self.scan("markdown").stdout
                with self.subTest(surface="findings"):
                    self.assertFalse(any(risk["rule"] == SHELL_READS for risk in report["risks"]))
                    self.assertFalse(any(edit["setting"] == "sandbox" for edit in report["grouped_changes"]["edits"]))
                    self.assertNotIn("The Bash sandbox is off", md)
                    self.assertNotIn("Set `sandbox.enabled` and `sandbox.failIfUnavailable`", md)
                if scenario != "user-only":
                    with self.subTest(surface="setup"):
                        for name, value in ((ENABLED, "true"), (FALLBACK, "true"), (RETRY, "false"), (BYPASS, "disable")):
                            self.assert_setting(report, md, name, value, path)
                        self.assertIn("`sandbox.credentials.files` blocks sandboxed commands from reading `~/.ssh`", md)
                        self.assert_setting(report, md, "sandbox.credentials.files", "entries withheld", path)
                        for output in (md, raw.stdout):
                            self.assertNotIn("/private-fixture-credential", output)
                else:
                    self.assertIn("- Sandbox: on", md)

    # Why: #1459
    def test_competing_managed_sources_preserve_siblings_and_name_the_winning_documents(self):
        self.write_managed({"sandbox": {**LOCK, "failIfUnavailable": False}})
        drop_in = self.write_drop_in("20-stop.json", {"sandbox": {"failIfUnavailable": True}})
        self.write_profile({"sandbox": {"enabled": False}})
        path = self.system_path(self.profile)
        report = json.loads(self.scan().stdout)
        md = self.scan("markdown").stdout
        self.assert_setting(report, md, ENABLED, "false", path)
        self.assertNotIn(FALLBACK, [entry["name"] for entry in report["catalog"]])

        self.write_profile({"managedSourcesBehavior": "merge", "sandbox": {"enabled": False}})
        report = json.loads(self.scan().stdout)
        md = self.scan("markdown").stdout
        self.assert_setting(report, md, ENABLED, "false", path)
        self.assert_setting(report, md, FALLBACK, "true", self.system_path(drop_in))
        self.assert_setting(report, md, RETRY, "false", self.system_path(self.managed))

    # Why: #1459
    def test_unread_contributing_policy_keeps_selection_uncertain(self):
        self.write_managed({"sandbox": LOCK})
        self.write_drop_in("20-unread.json", {"sandbox": {"enabled": False}})
        raw = self.scan(access="deny:20-unread.json")
        md = self.scan("markdown", access="deny:20-unread.json")
        report = json.loads(raw.stdout)
        self.assertEqual((raw.returncode, md.returncode), (2, 2))
        self.assertTrue(report["managed_policy"]["uncertain"])
        self.assertTrue(any("20-unread.json" in gap for gap in report["inspection_gaps"]))
        self.assertIn("20-unread.json", md.stdout)
        self.assertFalse(any(entry["name"] == ENABLED and entry["observations"] == ["true"]
                             for entry in report["catalog"]))

    # Why: #1459
    def test_managed_retry_advice_targets_the_policy_and_clears_after_the_edit(self):
        self.write_settings({"permissions": {"defaultMode": "auto"},
                             "sandbox": {"enabled": False, "autoAllowBashIfSandboxed": False}}, "user")
        self.write_managed({"sandbox": {**LOCK, "allowUnsandboxedCommands": True}})
        path = self.system_path(self.managed)
        action = f"Ask your administrator to set `{RETRY}` to `false` in `{path}`."
        report = json.loads(self.scan().stdout)
        finding = self.assert_finding(report, SHELL_READS, "settings-1:permissions.defaultMode")
        self.assertEqual(finding["advice"], action)
        markdown = self.scan("markdown").stdout
        self.assertEqual(markdown.count(action), 1)
        self.assertNotIn("Set `sandbox.enabled` and `sandbox.failIfUnavailable`", markdown)
        self.write_managed({"sandbox": LOCK})
        self.assertFalse(self.findings_for_rule(json.loads(self.scan().stdout), SHELL_READS))
        self.assertNotIn(action, self.scan("markdown").stdout)

    # Why: #1459
    def test_managed_sandbox_off_advice_targets_the_policy_and_clears_after_the_edit(self):
        path = self.system_path(self.managed)
        summary = f"Managed policy in `{path}` leaves the Bash sandbox off as configured."
        action = f"Ask your administrator to set `{ENABLED}` to `true` in `{path}`."
        for mode in ("auto", "default"):
            with self.subTest(mode=mode):
                self.write_settings({"permissions": {"defaultMode": mode},
                                     "sandbox": {**LOCK, "autoAllowBashIfSandboxed": False}}, "user")
                self.write_managed({"sandbox": {"enabled": False}})
                report = json.loads(self.scan().stdout)
                markdown = self.scan("markdown").stdout
                self.assert_setting(report, markdown, ENABLED, "false", path)
                self.assertIn(summary, markdown)
                if mode == "auto":
                    self.assert_finding(report, SHELL_READS, "settings-1:permissions.defaultMode", advice=action)
                    self.assertEqual(markdown.count(action), 1)
                else:
                    self.assertFalse(self.findings_for_rule(report, SHELL_READS))
                    self.assertIn(f"{summary} Ask your administrator to set `{ENABLED}` to `true`.", markdown)
                self.assertFalse(any(edit["setting"] == "sandbox" for edit in report["grouped_changes"]["edits"]))
                self.assertNotIn("or ask Claude Code", markdown)
                self.assertNotIn(f"Edit `{path}`", markdown)
                self.assertNotIn("Set `sandbox.enabled` and `sandbox.failIfUnavailable`", markdown)

                self.write_managed({"sandbox": {"enabled": True}})
                after = json.loads(self.scan().stdout)
                after_md = self.scan("markdown").stdout
                self.assert_setting(after, after_md, ENABLED, "true", path)
                self.assertFalse(self.findings_for_rule(after, SHELL_READS))
                self.assertNotIn(summary, after_md)
                self.assertNotIn(f"Ask your administrator to set `{ENABLED}`", after_md)

    # Why: #290
    def test_managed_switch_takes_precedence_over_conflicting_user_and_project_values(self):
        self.write_settings({"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": False}}, "user")
        self.write_settings({"sandbox": {"enabled": False}}, "project")
        self.write_managed({"sandbox": LOCK})
        data = json.loads(self.scan().stdout)
        md = self.scan("markdown").stdout
        self.assert_setting(data, md, ENABLED, "true", self.system_path(self.managed))
        self.assertNotIn("This file supplies `sandbox.enabled`", md)
        self.assertNotIn("leaves the Bash sandbox off", md)

    # Why: #280
    def test_a_managed_mode_prevents_the_project_plan_conclusion(self):
        self.write_settings({"permissions": {"defaultMode": "bypassPermissions"}}, "user")
        self.write_settings({"permissions": {"defaultMode": "plan"}}, "project")
        self.write_managed({"permissions": {"defaultMode": "default"}})
        data = json.loads(self.scan().stdout)
        self.assertTrue(data["managed_policy"]["chosen_sources"])
        self.assertNotIn("this project supplies `plan`", json.dumps(data))

    # Why: #1487
    def test_a_managed_bypass_lock_keeps_the_user_only_note_out(self):
        lock = {"permissions": {"disableBypassPermissionsMode": "disable"}}
        self.write_settings(lock, "user")
        self.write_settings({"permissions": {"defaultMode": "bypassPermissions"}}, "project")
        self.write_managed(lock)
        data = json.loads(self.scan().stdout)
        self.assertTrue(self.findings_for_rule(data, "commands_without_prompts"))
        self.assertNotIn("only when Claude Code loads your user settings", json.dumps(data))
