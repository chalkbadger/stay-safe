from tests.windows_managed_settings import HKCU, HKLM, KEY, WindowsManagedSettingsCase


class WindowsManagedLimitsTests(WindowsManagedSettingsCase):
    # Why: #979, #983
    def test_missing_and_unreadable_registry_values_have_different_status(self):
        markdown, report = self.reports()
        self.assertEqual(report["inspection_gaps"], [])
        self.assertNotIn("managed_policy", report)
        scope = " ".join(report["scope"])
        with self.subTest(scope=True):
            for text in (markdown, scope):
                self.assertIn("Windows file and registry ACLs", text)
                self.assertIn("remote settings rank above", text)

        for hive, path in (("HKLM", HKLM), ("HKCU", HKCU)):
            with self.subTest(hive=hive):
                self.registry = {hive: "unreadable"}
                if hive == "HKLM":
                    self.registry["HKCU"] = {KEY: True}
                markdown, report = self.reports(status=2)
                gap, = report["inspection_gaps"]
                self.assertIn(path, gap)
                self.assertIn("could not be read", gap)
                self.assertNotIn("private-registry-error", markdown + gap)
                self.assertIn(f"`{path}` (`{hive}`): could not be read", markdown)
                policy = report["managed_policy"]
                entry, = (document for document in policy["documents"] if document["source"] == hive)
                self.assertEqual(entry, {"path": path, "source": hive, "status": "unreadable"})
                self.assertTrue(policy["uncertain"])
                self.assertEqual(policy["chosen_sources"], [])
                self.assertIn("can't tell which source Claude Code uses", markdown)
