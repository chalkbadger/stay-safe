import os

from tests.destination_support import ADDED, CHANGED, REMOVED, SAME, SAME_NONE, DestinationCase, comparison


class TransitionTests(DestinationCase):
    def assert_compares(self, status, expected, repeats=2):
        stored = {name: (self.store / name).read_bytes() for name in self.store_files()}
        for _ in range(repeats):
            self.assertEqual(self.compare(status), expected)
            self.assertEqual({name: (self.store / name).read_bytes() for name in self.store_files()}, stored)

    # Why: #1911
    def test_saved_review_reports_added_changed_same_and_removed_without_accepting_the_current_destination(self):
        self.save()
        self.assert_compares(0, comparison(SAME_NONE, warning=False))
        self.settings("https://gw-one.example.test")
        self.assert_compares(3, comparison(ADDED))
        self.save()
        self.settings("https://gw-two.example.test")
        self.assert_compares(3, comparison(CHANGED))
        self.save()
        self.assert_compares(0, comparison(SAME))
        self.settings({"OTHER_SETTING": "1"})
        self.assert_compares(3, comparison(REMOVED, warning=False))
        self.assertEqual(len(self.store_files()), 1)
        self.assertEqual(os.stat(self.store / self.store_files()[0]).st_nlink, 1)
