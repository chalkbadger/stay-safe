from tests.windows_managed_settings import HKCU, HKCU_RULE, HKLM, KEY, WindowsManagedSettingsCase
from tests.support import full_scope


class WindowsManagedLimitsTests(WindowsManagedSettingsCase):
    # Why: #979, #983, #1344
    def test_missing_and_unreadable_registry_values_have_different_status(self):
        markdown, report = self.reports()
        self.assertEqual(report["inspection_gaps"], [])
        self.assertNotIn("managed_policy", report)
        scope = " ".join(report["scope"])
        with self.subTest(scope=True):
            self.assertIn("docs/report.md#full-scope)", markdown)
            for text in (" ".join(full_scope().split()), scope):
                self.assertIn("Windows file and registry ACLs", text)
                self.assertIn("remote settings rank above", text)
                self.assertIn("The local documents alone can't establish which policy Claude Code applies or whether a hook ran.", text)

        for hive, path in (("HKLM", HKLM), ("HKCU", HKCU)):
            with self.subTest(hive=hive):
                self.registry = {hive: "unreadable"}
                if hive == "HKLM":
                    self.registry["HKCU"] = {KEY: True}
                markdown, report = self.reports(status=2)
                gap, = report["inspection_gaps"]
                label = f"{hive} managed settings"
                self.assertNotIn(path, markdown)
                self.assertIn(label, gap)
                self.assertIn("could not be read", gap)
                self.assertNotIn("private-registry-error", markdown + gap)
                self.assertIn(f"`{label}` (`{hive}`): could not be read", markdown)
                policy = report["managed_policy"]
                entry, = (document for document in policy["documents"] if document["source"] == hive)
                self.assertEqual(entry, {"path": label, "source": hive, "status": "unreadable"})
                self.assertTrue(policy["uncertain"])
                self.assertEqual(policy["chosen_sources"], [])
                self.assertIn("can't tell which source Claude Code uses", markdown)

    # Why: #979, #983
    def test_unreadable_program_files_policy_leaves_hkcu_unselected(self):
        self.registry["HKCU"] = {KEY: True}
        policy = {KEY: False}
        drop_in = self.drop_ins / "10-policy.json"
        self.write_policy(drop_in, policy)
        self.assert_unreadable_policy(self.drop_ins, "drop-ins", "The path could not be read.", deny_drop_ins=True)
        drop_in.unlink()
        self.drop_ins.rmdir()
        target = self.root / "elsewhere" / "10-policy.json"
        self.write_policy(target, policy)
        self.managed.symlink_to(target)
        self.assert_unreadable_policy(self.managed, "file", "The file is a symbolic link")
        self.managed.unlink()
        self.drop_ins.symlink_to(target.parent, target_is_directory=True)
        self.assert_unreadable_policy(self.drop_ins, "drop-ins", "A folder in its path is a symbolic link")
        self.drop_ins.unlink()
        markdown, report = self.reports()
        self.assertEqual(report["managed_policy"]["chosen_sources"], ["HKCU"])
        self.assertIn(HKCU_RULE, markdown)

    def assert_unreadable_policy(self, path, source, reason, **options):
        markdown, report = self.reports(status=2, **options)
        gap, = report["inspection_gaps"]
        self.assertNotIn(str(path), markdown)
        label = "Managed drop-in folder" if source == "drop-ins" else "managed-settings.json"
        self.assertIn(label, [row["source"] for row in report["sources"] if row["status"] == "skipped"])
        self.assertIn(f"{label}: {reason}", gap)
        self.assertIn(f"{label}: {reason}", markdown)
        self.assertIn(f"`{label}` (`{source}`): could not be read", markdown)
        policy = report["managed_policy"]
        self.assertTrue(policy["uncertain"])
        self.assertEqual(policy["chosen_sources"], [])
        self.assertIn({"path": label, "source": source, "status": "unreadable"}, policy["documents"])
        self.assertNotIn(HKCU_RULE, markdown)
        self.assertNotIn(HKCU_RULE, {risk["rule"] for risk in report["risks"]})
