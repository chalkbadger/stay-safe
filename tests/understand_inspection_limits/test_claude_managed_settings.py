import json

from tests.managed_settings import FILE, KEY, SOURCE, ManagedSettingsCase
from tests.support import full_scope


class ManagedInspectionTests(ManagedSettingsCase):
    # Why: #490, #1344
    def test_missing_system_file_has_only_scope_limits(self):
        for folder_exists in (True, False):
            with self.subTest(folder_exists=folder_exists):
                if not folder_exists:
                    self.system.rename(self.system.with_name("absent"))
                json_run = self.scan()
                markdown_run = self.scan("markdown")
                for run in (json_run, markdown_run):
                    self.assertEqual((run.returncode, run.stderr), (0, ""))
                report = json.loads(json_run.stdout)
                self.assertEqual(report["inspection_gaps"], [])
                self.assertIn("docs/report.md#full-scope)", markdown_run.stdout)
                for output in (" ".join(report["scope"]), " ".join(full_scope().split())):
                    for text in ("remote policy", "server-managed cache", "which policy Claude Code applies"):
                        self.assertIn(text, output)

    # Why: #490
    def test_unusable_system_file_and_invalid_value_are_inspection_gaps(self):
        for contents, access, reason in (
            ("{}", "denied", "could not be read"),
            (" " * (1024 * 1024 + 1), "read", "1 MiB"),
            ('{"private-parse-value"', "read", "JSON object"),
            ('{"allowManagedHooksOnly": NaN}', "read", "JSON object"),
            ("[]", "read", "JSON object"),
            ('{"allowManagedHooksOnly":"private-invalid-value"}', "read", f"{KEY} must be true or false"),
            ('{"allowManagedHooksOnly":1}', "read", f"{KEY} must be true or false"),
            ('{"allowManagedHooksOnly":null}', "read", f"{KEY} must be true or false"),
        ):
            with self.subTest(access=access, reason=reason):
                self.managed.write_text(contents, encoding="utf-8")
                self.assert_system_gap(reason, access)

    # Why: #490
    def test_system_settings_links_do_not_supply_policy(self):
        outside = self.root.resolve() / "outside"
        outside.mkdir()
        target = outside / FILE
        target.write_text(json.dumps({KEY: True}), encoding="utf-8")

        self.managed.symlink_to(target)
        self.assert_system_gap("symbolic link")
        self.managed.unlink()

        self.system.rename(self.system.with_name("original"))
        self.system.symlink_to(outside, target_is_directory=True)
        self.assert_system_gap("symbolic link")
        self.system.unlink()

        moved = self.system.parent.with_name("elsewhere")
        replacement = moved / self.system.name
        replacement.mkdir(parents=True)
        (replacement / FILE).write_text(json.dumps({KEY: True}), encoding="utf-8")
        self.system.parent.rename(self.system.parent.with_name("original-parent"))
        self.system.parent.symlink_to(moved, target_is_directory=True)
        self.assert_system_gap("symbolic link")

    def assert_system_gap(self, reason, access="read"):
        for fmt in ("json", "markdown"):
            with self.subTest(format=fmt):
                run = self.scan(fmt, access=access)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("1 thing not checked", run.stderr)
                self.assertNotIn("private-", run.stdout + run.stderr)
                if fmt == "json":
                    report = json.loads(run.stdout)
                    self.assertFalse(any(entry["source"] == SOURCE for entry in report["catalog"]))
                    gaps = report["inspection_gaps"]
                    self.assertEqual(len(gaps), 1, gaps)
                    self.assertIn(FILE, gaps[0])
                    self.assertIn(reason, gaps[0])
                else:
                    gaps = run.stdout.partition("## Claude Code not checked")[2].partition("## Claude Code setup")[0]
                    self.assertIn(FILE, gaps)
                    self.assertIn(reason, gaps)

    # Why: #961
    def test_unusable_ranked_documents_give_gaps_and_qualify_source_selection(self):
        self.write_managed({KEY: True})
        for document, name, valid in (
            (self.profile, self.profile.name, lambda: self.write_profile({KEY: False})),
            (self.drop_ins / "10-policy.json", "10-policy.json", lambda: self.write_drop_in("10-policy.json", {KEY: False})),
        ):
            with self.subTest(document=name):
                valid()
                self.assert_ranked_gap(name, "could not be read", access=f"deny:{name}")
                document.write_bytes(b"private-malformed")
                self.assert_ranked_gap(name, "valid", withheld="private-malformed")
                document.write_bytes(b" " * (1024 * 1024 + 1))
                self.assert_ranked_gap(name, "1 MiB")
                document.unlink()
                target = self.root / "outside.json"
                target.write_text(json.dumps({KEY: True}), encoding="utf-8")
                document.symlink_to(target)
                self.assert_ranked_gap(name, "symbolic link")
                document.unlink()
        self.assert_ranked_gap("managed-settings.d", "could not be read", access="deny:managed-settings.d")
        self.drop_ins.rename(self.drop_ins.with_name("actual-drop-ins"))
        self.drop_ins.write_text("private-directory-value", encoding="utf-8")
        self.assert_ranked_gap("managed-settings.d", "directory", withheld="private-directory-value")
        self.drop_ins.unlink()
        self.drop_ins.symlink_to(self.drop_ins.with_name("actual-drop-ins"), target_is_directory=True)
        self.assert_ranked_gap("managed-settings.d", "symbolic link")
        self.write_profile({KEY: False})
        self.assert_ranked_gap("managed-settings.d", "symbolic link", uncertain=False)
        self.write_profile({KEY: False, "managedSourcesBehavior": "merge"})
        self.assert_ranked_gap("managed-settings.d", "symbolic link", uncertain=True)

    def assert_ranked_gap(self, name, reason, access="read", uncertain=True, withheld=None):
        label = {self.profile.name: "Claude Code managed preferences", "managed-settings.d": "Managed drop-in folder"}.get(
            name, "Managed drop-in 1 (name withheld)")
        for fmt in ("json", "markdown"):
            with self.subTest(format=fmt):
                run = self.scan(fmt, access=access)
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertIn("1 thing not checked", run.stderr)
                self.assertNotIn(name, run.stdout)
                if withheld:
                    self.assertNotIn(withheld, run.stdout + run.stderr)
                self.assertEqual("can't tell which source Claude Code uses" in run.stdout, uncertain)
                if fmt == "json":
                    report = json.loads(run.stdout)
                    self.assertEqual(report["file_inspection"], "incomplete")
                    self.assertEqual(report["managed_policy"]["uncertain"], uncertain)
                    self.assertIn(label, [row["source"] for row in report["sources"] if row["status"] == "skipped"])
                    document, = [record for record in report["managed_policy"]["documents"]
                                 if record["path"] == label]
                    self.assertEqual(document["status"], "unreadable")
                    self.assertNotIn(KEY, document)
                    gap, = report["inspection_gaps"]
                else:
                    gap = run.stdout.partition("## Claude Code not checked")[2].partition("## Claude Code setup")[0]
                    self.assertIn("could not be read", run.stdout.partition("### Local managed policy")[2])
                self.assertIn(label, gap)
                self.assertIn(reason, gap)

    # Why: #961, #1344
    def test_missing_ranked_sources_have_no_gap_and_scope_names_policy_limits(self):
        self.drop_ins.rename(self.drop_ins.with_name("absent"))
        for helper_source in (None, "file", "plist"):
            if helper_source == "file":
                self.write_profile({KEY: False})
                self.write_managed({"policyHelper": "private-policy-helper"})
            elif helper_source == "plist":
                self.write_profile({"policyHelper": "private-policy-helper"})
                self.write_managed({KEY: True})
            chosen_helper = helper_source == "plist"
            for fmt in ("json", "markdown"):
                with self.subTest(helper_source=helper_source, format=fmt):
                    run = self.scan(fmt)
                    self.assertEqual((run.returncode, run.stderr), (0, ""))
                    if fmt == "json":
                        report = json.loads(run.stdout)
                        self.assertEqual(report["inspection_gaps"], [])
                        self.assertEqual("managed_policy" in report, helper_source is not None)
                        if helper_source == "file":
                            self.assertEqual(report["managed_policy"]["skipped_sources"], ["file"])
                        scope = " ".join(report["scope"])
                    else:
                        self.assertEqual("### Local managed policy" in run.stdout, helper_source is not None)
                        if helper_source == "file":
                            self.assertIn("Skipped sources: `file`", run.stdout)
                        scope = run.stdout.partition("## What the Claude Code report can't see")[2]
                        self.assertIn("docs/report.md#full-scope)", scope)
                    details = scope if fmt == "json" else " ".join(full_scope().split())
                    self.assertIn("rank above these local sources", details)
                    self.assertIn("computer-wide", details)
                    self.assertIn("per-user profiles", details)
                    self.assertEqual("helper's output can change the policy" in scope, chosen_helper)
                    if chosen_helper:
                        self.assertIn("doesn't run it", scope)
