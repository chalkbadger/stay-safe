from tests.windows_managed_settings import HKCU, HKLM, KEY, WindowsManagedSettingsCase


class WindowsManagedInventoryTests(WindowsManagedSettingsCase):
    # Why: #979, #983
    def test_windows_policy_shows_documents_and_selected_sources(self):
        first = self.drop_ins / "10-first.json"
        last = self.drop_ins / "20-last.json"
        self.registry.update(HKLM={KEY: False}, HKCU={KEY: True})
        for path, value in ((self.managed, True), (last, True), (first, False),
                            (self.drop_ins / ".hidden.json", False), (self.drop_ins / "ignore.txt", False)):
            self.write_policy(path, {KEY: value})
        files = [(str(self.managed), "file", True), (str(first), "drop-ins", False), (str(last), "drop-ins", True)]
        self.assert_inventory([(HKLM, "HKLM", False), *files, (HKCU, "HKCU", True)],
                              ["HKLM"], ["file + drop-ins", "HKCU"])
        del self.registry["HKLM"]
        self.assert_inventory([*files, (HKCU, "HKCU", True)], ["file + drop-ins"], ["HKCU"])
        for path in (self.managed, first, last):
            path.unlink()
        self.assert_inventory([(HKCU, "HKCU", True)], ["HKCU"], [])

    def assert_inventory(self, documents, chosen, skipped):
        markdown, report = self.reports()
        policy = report.get("managed_policy", {})
        self.assertEqual(policy.get("documents"), [
            {"path": path, "source": source, "status": "read", KEY: value}
            for path, source, value in documents
        ])
        self.assertEqual(policy["chosen_sources"], chosen)
        self.assertEqual(policy["skipped_sources"], skipped)
        self.assertFalse(policy["uncertain"])
        self.assertIn("Chosen sources: " + ", ".join(f"`{label}`" for label in chosen), markdown)
        self.assertIn("Skipped sources: " + (", ".join(f"`{label}`" for label in skipped) or "none"), markdown)
        last = -1
        for path, source, value in documents:
            line = f"`{path}` (`{source}`): read. `{KEY}` = `{str(value).lower()}`"
            self.assertIn(line, markdown)
            index = markdown.index(line)
            self.assertGreater(index, last)
            last = index
