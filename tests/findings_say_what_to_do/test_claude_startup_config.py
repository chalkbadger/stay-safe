import json

from tests.startup_config import CHROME, KEYS, StartupConfigCase


class ClaudeStartupConfigAdviceTests(StartupConfigCase):
    # Why: #483
    def test_startup_findings_explain_how_to_turn_off_each_default(self):
        self.write_config(dict.fromkeys(KEYS, True))
        findings = self.findings(json.loads(self.scan().stdout))
        shown = self.scan("markdown").stdout
        for key in KEYS:
            with self.subTest(key=key):
                self.assertIn(key, findings)
                advice = findings[key]["advice"]
                self.assertIn(f'"{key}": false', advice)
                self.assertIn("~/.claude.json", advice)
                self.assertIn(f"*What to do:* {advice}", shown)
                if key == CHROME:
                    self.assertIn("--no-chrome", advice)
