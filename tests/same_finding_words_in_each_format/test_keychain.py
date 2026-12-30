import json

from stay_safe import claude_report
from stay_safe.report import render
from tests.support import ConfigCase


class KeychainFormatTests(ConfigCase):
    # Why: #1591
    def test_keychain_conditions_incident_and_fix_stay_with_the_approval(self):
        for rule in ("Bash(security find-generic-password:*)", "Bash(*)"):
            data = {"permissions": {"allow": ["Bash(npm test)", rule, "WebFetch"]}}
            report = claude_report.inspect([self.config(json.dumps(data), "settings.json")])
            entry = "settings-1:permissions.allow.2"
            for fmt in ("markdown", "plain", "json", "sarif"):
                with self.subTest(rule=rule, fmt=fmt):
                    output = render(report, fmt)
                    if fmt == "json":
                        rows = [r for r in json.loads(output)["risks"] if r["entry"] == entry]
                        row, = rows
                        text = row["explanation"] + " " + row["advice"]
                    elif fmt == "sarif":
                        row, = [r for r in json.loads(output)["runs"][0]["results"]
                                if r["locations"][0]["logicalLocations"][0]["fullyQualifiedName"] == entry]
                        text = row["message"]["text"]
                    else:
                        self.assertEqual(output.count(entry), 1)
                        text, = [block for block in output.split("Claude Code finding ") if entry in block]
                        if rule == "Bash(*)":
                            self.assertTrue(text.startswith("1\n"))
                        self.assertIn("Unsandboxed Bash commands can read your credentials", output)
                    for phrase in ("Claude Code may skip its prompt", "Keychain", "macOS controls",
                                   "credentials-bf682e", "permissions.ask", "Always Allow"):
                        self.assertIn(phrase, text)
