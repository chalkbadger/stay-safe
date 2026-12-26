import json

from tests.claude_plugin_startup_support import StartupCase


class ClaudePluginDataAccessTests(StartupCase):
    def test_startup_fetches_public_data_without_writing_to_the_project_or_home(self):
        def inventory():
            return {path.relative_to(self.root): path.read_bytes() for path in self.root.rglob("*")
                    if path.is_file() and path != self.trace}

        before = inventory()
        self.startup(200)
        self.assertEqual(before, inventory())
        self.assertEqual(json.loads(self.trace.read_text(encoding="utf-8").splitlines()[-1]), {
            "requests": [["chalkbadger.com", "GET", "/data/stay-safe-v1.json.signed", None, {}]], "writes": [],
        })
