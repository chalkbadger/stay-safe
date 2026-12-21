import json
import re
import unittest

from tests.support import ROOT


class KnownServerListTests(unittest.TestCase):
    # Why: #1078
    def test_the_published_list_matches_the_catalog_by_package_image_and_host(self):
        catalog = json.loads((ROOT / "stay_safe/mcp_read_only.json").read_text(encoding="utf-8"))
        page = ROOT / "docs/known-mcp-servers.md"
        self.assertTrue(page.is_file(), "Publish the known MCP server list.")
        groups = re.split(r"^## (.+)$", page.read_text(encoding="utf-8"), flags=re.MULTILINE)
        self.assertEqual(groups[1::2], ["Packages", "Images", "Hosted addresses"])
        groups_by_ecosystem = {
            "Packages": {"npm", "pypi"},
            "Images": {"docker"},
            "Hosted addresses": {"remote"},
        }
        for heading, markdown in zip(groups[1::2], groups[2::2]):
            with self.subTest(group=heading):
                rows = [line for line in markdown.splitlines() if line.strip()]
                keys = [f"- `{key}`" for key in catalog if key.partition(":")[0] in groups_by_ecosystem[heading]]
                self.assertCountEqual(rows, keys)
        self.assertEqual(sum(len(group.strip().splitlines()) for group in groups[2::2]), len(catalog))
