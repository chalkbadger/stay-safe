import re
import unittest

from tests.support import ROOT


class ReadmeClaimsTests(unittest.TestCase):
    # Why: #1333
    def test_the_readme_links_every_category_of_claims(self):
        text = (ROOT / "contracts/claims.md").read_text(encoding="utf-8")
        contents = text.split("\n## [", 1)[0]
        categories = re.findall(r"^### (.+)$", contents, re.M)
        self.assertTrue(categories)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for category in categories:
            anchor = re.sub(r"[^a-z0-9 _-]", "", category.lower()).replace(" ", "-")
            with self.subTest(category):
                self.assertIn(f"](contracts/claims.md#{anchor})", readme)
