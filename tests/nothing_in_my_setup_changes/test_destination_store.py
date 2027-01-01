import os

from tests.destination_support import DestinationCase
from tests.support import tree_state

RUNS = (("--agent", "claude"), (), ("--agent", "claude", "--full"), ("--agent", "claude", "--format", "json"),
        ("--agent", "claude", "--format", "sarif"), ("--include-private",))


class DestinationStoreTests(DestinationCase):
    # Why: #1911
    def test_an_ordinary_scan_creates_no_saved_review_and_leaves_an_existing_one_unchanged(self):
        self.settings("https://gw-one.example.test")
        for saved in (False, True):
            if saved:
                self.save()
            before = tree_state(self.root)
            for args in RUNS:
                with self.subTest(saved=saved, args=args):
                    result = self.scan(*args)
                    self.assertIn(result.returncode, (0, 2, 3), result.stderr)
                    self.assertIn("ANTHROPIC_BASE_URL", result.stdout)
                    self.assertEqual(tree_state(self.root), before)
            self.assertEqual(self.store.exists(), saved)
            self.assertEqual(sorted(os.listdir(self.home)), [".stay-safe-destinations"] if saved else [])
