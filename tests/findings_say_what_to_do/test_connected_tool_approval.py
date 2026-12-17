import json
import re

from stay_safe.report import inspect, render
from tests.support import ConfigCase, finding_items


ORDINARY = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n'
SERVER = '[mcp_servers.git]\nurl = "https://example.invalid"\n'
TOOL = '[mcp_servers.git.tools.list_issues]\n'
RULES = {"automatic_tools", "self_described_tools"}


class ConnectedToolApprovalTests(ConfigCase):
    def messages(self, text):
        report = inspect([self.config(text)])
        self.assertEqual(report["inspection_gaps"], [])
        human = {}
        for item in finding_items(render(report)):
            match = re.search(r'\*Rule `(\w+)` · setting `config-1:([^`]+)`', item)
            if match and match[1] in RULES:
                human[match[2]] = item.split("*Rule", 1)[0]
        risks = json.loads(render(report, "json"))["risks"]
        alerts = json.loads(render(report, "sarif"))["runs"][0]["results"]
        return {
            "Markdown": human,
            "JSON": {r["entry"].split(":", 1)[1]: r["explanation"] for r in risks if r["rule"] in RULES},
            "SARIF": {r["locations"][0]["logicalLocations"][0]["fullyQualifiedName"].split(":", 1)[1]:
                      r["message"]["text"] for r in alerts if r["ruleId"] in RULES},
        }

    # Why: #374
    def test_inherited_app_approval_names_the_template_until_the_app_sets_its_own_mode(self):
        inherited = ORDINARY + '[apps._default]\ndefault_tools_approval_mode = "writes"\n[apps.mail]\n'
        for local in ("", 'default_tools_approval_mode = "writes"\n'):
            for output, messages in self.messages(inherited + local).items():
                with self.subTest(local=local, output=output):
                    message = messages["apps.mail"].replace("`", "")
                    self.assertIn('default_tools_approval_mode = "writes"', message)
                    self.assertEqual("[apps._default]" in message, not local)
                    self.assertIn('default_tools_approval_mode = "prompt" under [apps.mail]', message)
