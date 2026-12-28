import json

from tests.managed_settings import ManagedSettingsCase
from tests.support import section

LOCK = "allowManagedPermissionRulesOnly"


class ManagedPermissionTests(ManagedSettingsCase):
    # Why: #981
    def test_permission_lock_marks_the_catalog_and_findings_from_chosen_sources(self):
        self.write_settings({"permissions": {"defaultMode": "default", "allow": ["Bash"], "deny": ["WebFetch"]}},
                            "user")
        self.write_settings({"permissions": {"allow": ["Bash"]}}, "project")
        self.write_managed({LOCK: True})
        self.assert_permission_mark("file")
        self.write_drop_in("10-switch.json", {LOCK: False})
        self.assert_permission_mark(None)
        self.write_drop_in("10-switch.json", {LOCK: True})
        self.write_profile({"cleanupPeriodDays": 7})
        self.assert_permission_mark(None)
        self.write_profile({"managedSourcesBehavior": "merge", LOCK: False})
        self.assert_permission_mark("file + drop-ins")
        self.write_profile({LOCK: True})
        self.assert_permission_mark("plist")
        self.profile.unlink()
        self.managed.unlink()
        (self.drop_ins / "10-switch.json").unlink()
        self.assert_permission_mark(None)

    # Why: #981
    def test_quoted_permission_locks_are_read_and_invalid_values_leave_a_gap(self):
        self.write_settings({"permissions": {"defaultMode": "default", "allow": ["Bash"]}}, "user")
        for value, marked, invalid in (("true", True, False), ("false", False, False),
                                       ("private-invalid-lock", False, True), (1, False, True), (None, False, False)):
            with self.subTest(value=value):
                self.write_managed({LOCK: value, "permissions": {"deny": ["Bash(echo sample)"]}})
                run, markdown = self.scan(), self.scan("markdown")
                self.assertEqual((run.returncode, markdown.returncode), (2, 2) if invalid else (0, 0))
                report = json.loads(run.stdout)
                entry = next(entry for entry in report["catalog"] if entry["id"] == "settings-1:permissions.allow.1")
                mark = f"Blocked by `{LOCK}` in managed settings (`file`), if this policy applies."
                self.assertEqual(entry.get("state_note"), mark if marked else None)
                self.assertEqual(mark in markdown.stdout, marked)
                gap = f"{LOCK} must be true or false."
                self.assertEqual(any(item.endswith(gap) for item in report["inspection_gaps"]), invalid)
                self.assertEqual(gap in markdown.stdout, invalid)
                self.assertNotIn("private-invalid-lock", run.stdout + run.stderr + markdown.stdout + markdown.stderr)

    # Why: #981
    def test_unreadable_managed_lists_and_entries_leave_gaps_without_values(self):
        self.write_managed({"permissions": {"ask": "Bash(echo private-list)",
                                            "deny": ["Bash(echo private-deny)", {"private-entry": 7}, "WebFetch"]}})
        run, markdown = self.scan(), self.scan("markdown")
        self.assertEqual((run.returncode, markdown.returncode), (2, 2))
        report = json.loads(run.stdout)
        for gap in ("permissions.ask must be a list of rule strings.", "Rule 2 in permissions.deny must be written as text."):
            self.assertTrue(any(item.endswith(gap) for item in report["inspection_gaps"]))
        gaps = section(markdown.stdout, "Claude Code not checked")
        self.assertIn("permissions.ask must be a list of rule strings.", gaps)
        self.assertIn("**Not checked: invalid rules in `permissions.deny`.**\n\n- Rule 2 must be written as text.", gaps)
        self.assertEqual(report["managed_policy"]["permission_rules"], [
            {"source": "file", "ask": [], "deny": [{"number": 1, "tool": "Bash"}, {"number": 3, "tool": "WebFetch"}]},
        ])
        self.assertNotIn("private-", run.stdout + run.stderr + markdown.stdout + markdown.stderr)
        self.write_managed({"permissions": {"deny": ["Bash(echo sample)", "WebFetch"]}})
        control = self.scan()
        self.assertEqual(control.returncode, 0)
        self.assertEqual(json.loads(control.stdout)["managed_policy"]["permission_rules"][0]["deny"],
                         [{"number": 1, "tool": "Bash"}, {"number": 2, "tool": "WebFetch"}])

    def assert_permission_mark(self, source):
        run, markdown = self.scan(), self.scan("markdown")
        for result in (run, markdown):
            self.assertEqual((result.returncode, result.stderr), (0, ""))
        mark = f"Blocked by `{LOCK}` in managed settings (`{source}`), if this policy applies." if source else None
        report = json.loads(run.stdout)
        entries = {entry["id"]: entry for entry in report["catalog"]}
        findings = {risk["entry"]: risk for risk in report["risks"] if risk["rule"] == "saved_approval"}
        for entry_id in ("settings-1:permissions.allow.1", "settings-2:permissions.allow.1"):
            self.assertEqual(entries[entry_id].get("state_note"), mark)
            self.assertEqual(findings[entry_id].get("state_note"), mark)
        self.assertEqual(entries["settings-1:permissions.deny.1"].get("state_note"), mark)
        self.assertNotIn("state_note", entries["settings-1:permissions.defaultMode"])
        details = section(markdown.stdout, "Claude Code findings")
        setup = section(markdown.stdout, "Claude Code setup")
        if mark:
            self.assertEqual(details.count(f"**{mark}**"), 2)
            self.assertEqual(setup.count(f"  - {mark}"), 3)
        else:
            self.assertNotIn(f"Blocked by `{LOCK}`", markdown.stdout)

    # Why: #981
    def test_managed_ask_and_deny_list_the_chosen_sources_rules_by_number_and_tool(self):
        self.write_managed({"permissions": {"ask": ["Bash(echo private-ask)"], "deny": ["Bash(rm private-deny)"]}})
        self.write_drop_in("20-rules.json", {
            "permissions": {"deny": ["Bash(rm private-deny)", "WebFetch(domain:private.example)"]},
        })
        profile = {"permissions": {"ask": ["Edit(private-edit)"], "deny": ["Read(private-read)"]}}
        self.write_profile(profile)
        plist = {"source": "plist", "ask": [{"number": 1, "tool": "Edit"}], "deny": [{"number": 1, "tool": "Read"}]}
        file = {"source": "file + drop-ins", "ask": [{"number": 1, "tool": "Bash"}],
                "deny": [{"number": 1, "tool": "Bash"}, {"number": 2, "tool": "WebFetch"}]}
        for merge, expected in ((False, [plist]), (True, [plist, file])):
            with self.subTest(merge=merge):
                if merge:
                    self.write_profile({**profile, "managedSourcesBehavior": "merge"})
                run, markdown = self.scan(), self.scan("markdown")
                for result in (run, markdown):
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertNotIn("private-read", result.stdout)
                self.assertEqual(json.loads(run.stdout)["inspection_gaps"],
                                 ["managed-policy-1: Rule 1 in permissions.deny was not checked."])
                self.assertEqual(json.loads(run.stdout)["managed_policy"].get("permission_rules"), expected)
                managed = section(markdown.stdout, "Claude Code setup").partition("### Local managed policy")[2]
                self.assertIn("- `plist` ask rule 1: `Edit`", managed)
                self.assertIn("- `plist` deny rule 1: `Read`", managed)
                if merge:
                    self.assertIn("- `file + drop-ins` ask rule 1: `Bash`", managed)
                    self.assertIn("- `file + drop-ins` deny rule 1: `Bash`", managed)
                    self.assertIn("- `file + drop-ins` deny rule 2: `WebFetch`", managed)
                else:
                    self.assertNotIn("`file + drop-ins` ask rule", managed)
                    self.assertNotIn("`file + drop-ins` deny rule", managed)
