import json
import os
from pathlib import Path

from tests.destination_support import DestinationCase

MARKERS = ("marker-user", "marker-secret", "marker-host", "marker-path", "marker-query", "marker-fragment",
           "marker-checkout", "8443")


def address(host="marker-host.example.test"):
    return (f"https://marker-user:marker-secret@{host}:8443/marker-path"
            "?marker-query=marker-secret#marker-fragment")


class PrivacyTests(DestinationCase):
    def setUp(self):
        super().setUp()
        self.project = self.root / "marker-checkout" / "marker-host.example.test"
        (self.project / ".claude").mkdir(parents=True)

    def assert_private(self, result):
        shared = result.stdout + result.stderr
        for marker in (*MARKERS, str(self.root), str(self.home)):
            self.assertNotIn(marker, shared)
        for name in self.store_files():
            self.assertNotIn(Path(name).stem, shared)
            self.assertNotIn(Path(name).stem[:12], shared)
        return result

    def stored_text(self):
        return "".join((self.store / name).read_text(encoding="utf-8") for name in self.store_files())

    # Why: #1911
    def test_address_parts_checkout_path_and_store_identifiers_stay_out_of_every_result(self):
        steps = [
            ("compare", None, 2),
            ("save", None, 0),
            ("compare", address(), 3),
            ("save", address(), 0),
            ("compare", address("MARKER-HOST.example.test").replace("marker-path", "other"), 0),
            ("compare", address("marker-host2.example.test"), 3),
            ("compare", "ftp://marker-user@marker-host.example.test:8443/marker-path", 2),
            ("compare", {"OTHER": "marker-secret"}, 3),
            ("compare", None, 2),
            ("delete", None, 0),
            ("compare", address(), 2),
            ("delete", None, 0),
        ]
        statuses = []
        for command, value, status in steps:
            with self.subTest(command=command, value=value):
                self.settings(value)
                args = () if command == "compare" else (command,)
                result = self.assert_private(self.destination(*args, status=status))
                statuses.append(result.returncode)
                text = self.stored_text()
                for marker in (*MARKERS, "example", "https", str(self.project)):
                    self.assertNotIn(marker, text)
        self.assertEqual(statuses, [status for _, _, status in steps])
        os.mkdir(self.store / "denied", 0o700)
        self.settings(address())
        self.save()
        record = json.loads(self.stored_text())
        self.assertEqual(sorted(record), ["format", "origin", "salt", "settings"])
        self.assertNotIn("marker", json.dumps(record))
        os.chmod(self.store, 0o755)
        for args, status in (((), 2), (("save",), 1), (("delete",), 1)):
            with self.subTest(refused=args):
                self.assert_private(self.destination(*args, status=status))
