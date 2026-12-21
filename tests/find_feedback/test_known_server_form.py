import json
import unittest

from tests.support import ROOT


class KnownServerFormTests(unittest.TestCase):
    # Why: #1078
    def test_the_request_form_asks_for_public_server_details_and_documentation(self):
        path = ROOT / ".github/ISSUE_TEMPLATE/add-mcp-server.yml"
        self.assertTrue(path.is_file(), "Publish the request form for known MCP servers.")
        form = json.loads(path.read_text(encoding="utf-8"))
        self.assertTrue(form["name"].strip())
        self.assertTrue(form["description"].strip())
        fields = [field for field in form["body"] if field["type"] != "markdown"]
        self.assertEqual([field["id"] for field in fields], ["server", "source"])
        for field in fields:
            self.assertEqual(field["type"], "input")
            self.assertIs(field["validations"]["required"], True)
        self.assertEqual(fields[0]["attributes"]["label"], "Vendor-documented public package, image or host")
        self.assertEqual(fields[1]["attributes"]["label"], "Link to the vendor's public documentation")
        guidance = " ".join(field["attributes"]["value"] for field in form["body"] if field["type"] == "markdown")
        self.assertIn("Do not paste private registry names, internal hosts or tokens.", guidance)
