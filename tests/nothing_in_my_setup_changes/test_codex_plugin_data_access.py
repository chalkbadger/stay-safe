import json

from tests.codex_plugin_startup_support import CodexStartupCase


class CodexPluginDataAccessTests(CodexStartupCase):
    def test_startup_fetches_only_the_public_file_and_leaves_setup_unchanged(self):
        def inventory():
            return {path.relative_to(self.root): path.read_bytes() for path in self.root.rglob("*")
                    if path.is_file() and path != self.trace}

        self.pin("1.19.0")
        before = inventory()
        self.startup(200)
        self.assertEqual(before, inventory())
        self.assertEqual(json.loads(self.trace.read_text(encoding="utf-8").splitlines()[-1]), {
            "requests": [["chalkbadger.com", "GET", "/data/stay-safe-v1.json.signed", None, {}]], "writes": [],
        })
