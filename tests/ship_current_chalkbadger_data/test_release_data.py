import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts import set_version
from tests.support import ROOT, hang_guard

BUNDLE = "stay_safe/stay-safe-v1.json"
RUN_RELEASE_COMMAND = """
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

from stay_safe import chalkbadger_data

script, data = sys.argv[1:3]
sys.argv = [script, *sys.argv[3:]]
response = {"return_value": Path(data).read_bytes()} if data else {
    "side_effect": chalkbadger_data.DataError("could not download the file"),
}
with patch("socket.socket", side_effect=AssertionError("Unexpected network access")), patch(
        "stay_safe.chalkbadger_data.fetch", **response):
    runpy.run_path(script, run_name="__main__")
"""


def data(published, revision, title):
    return json.dumps({
        "format_version": 1, "published": published, "revision": "sha256:" + revision * 64,
        "tools": {}, "warnings": [], "assays": [],
        "incidents": {"fixture": {"title": title, "url": "https://chalkbadger.com/#questions/fixture"}},
    }, indent=2).encode("utf-8") + b"\n"


class ReleaseDataTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in (*set_version.FILES, "scripts/set_version.py"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, path)
        self.version = set_version.PROJECT.search((self.root / "pyproject.toml").read_text(encoding="utf-8")).group(1)
        self.bundle = self.root / BUNDLE
        self.bundle.parent.mkdir()
        self.original = data("2026-12-21", "a", "Original incident")
        self.bundle.write_bytes(self.original)

    def release_command(self, public, *options):
        download = self.root / "public.json"
        if public is not None:
            download.write_bytes(public)
        return subprocess.run(
            [sys.executable, "-B", "-c", RUN_RELEASE_COMMAND, str(self.root / "scripts/set_version.py"),
             str(download) if public is not None else "", self.version, "--with-data", *options],
            cwd=ROOT, capture_output=True, text=True, timeout=hang_guard(),
        )

    # Why: #1167
    def test_preparation_saves_the_validated_download_in_the_checkout(self):
        public = data("2026-12-22", "b", "Updated incident")
        result = self.release_command(public)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.bundle.read_bytes(), public)
        check = self.release_command(public, "--check")
        self.assertEqual(check.returncode, 0, check.stderr)

    # Why: #1167
    def test_check_rejects_an_older_or_different_same_day_bundle(self):
        for public in (
            data("2026-12-22", "b", "Updated incident"),
            data("2026-12-21", "b", "Updated incident"),
            data("2026-12-21", "a", "Updated incident"),
        ):
            with self.subTest(public=public):
                check = self.release_command(public, "--check")
                self.assertEqual(check.returncode, 1, check.stderr)
                self.assertIn("Bundled chalkbadger data does not match", check.stderr)
                self.assertEqual(self.bundle.read_bytes(), self.original)

    # Why: #1167
    def test_invalid_public_data_leaves_the_bundle_unchanged(self):
        unsupported = self.original.replace(b'"format_version": 1', b'"format_version": 2')
        for options in ((), ("--check",)):
            with self.subTest(options=options):
                result = self.release_command(unsupported, *options)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("unsupported format version", result.stderr)
                self.assertEqual(self.bundle.read_bytes(), self.original)

    # Why: #1167
    def test_unreachable_public_data_leaves_the_bundle_unchanged(self):
        for options in ((), ("--check",)):
            with self.subTest(options=options):
                result = self.release_command(None, *options)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("could not download the file", result.stderr)
                self.assertEqual(self.bundle.read_bytes(), self.original)
