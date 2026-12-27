import json

from tests.claude_plugin_startup_support import StartupCase


class OfferTests(StartupCase):
    # Why: #1708
    def test_startup_points_to_private_review_without_disclosing_or_writing_the_entry(self):
        project = self.root / ".mcp.json"
        for version, offered in (("0.18.1", True), ("0.18.2", False)):
            project.write_text(json.dumps({"mcpServers": {"books": {
                "command": "uvx", "args": ["zotero-mcp-server==" + version, "private-startup-argument"]
            }}}), encoding="utf-8")
            notice = self.startup(200)
            self.assertEqual("/stay-safe:block" in notice, offered)
            self.assertNotIn("private-startup-argument", notice)
            self.assertNotIn("serverCommand", notice)
            self.assertEqual(json.loads(self.trace.read_text(encoding="utf-8").splitlines()[-1])["writes"], [])
