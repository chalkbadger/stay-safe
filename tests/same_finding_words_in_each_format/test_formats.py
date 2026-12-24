import json
import re

from tests.support import ConfigCase, run_home, without_rule_links


TITLE = "Claude can stop your programs or end your desktop session."
OPENING = "A cleanup command outside the Bash sandbox can stop programs it didn't start without asking."


class FormatTests(ConfigCase):
    # Why: #1345
    def test_auto_mode_cleanup_has_the_same_title_and_opening_in_each_format(self):
        config = self.config('{"permissions": {"defaultMode": "auto"}}', "settings.json")
        formats = {}
        for name in ("markdown", "json", "sarif"):
            result = run_home(self.root, "--agent", "claude", "--config", str(config), "--format", name)
            self.assertIn(result.returncode, (0, 2), result.stderr)
            formats[name] = result.stdout

        markdown = without_rule_links(formats["markdown"])
        numbered = re.search(rf"(?m)^\d+\. \[{re.escape(TITLE)}\]\(#claude-code-finding-(\d+)\)$", markdown)
        self.assertIsNotNone(numbered, markdown)
        start = f"### Claude Code finding {numbered[1]}\n\n"
        self.assertIn(f"{start}{OPENING}", markdown)
        self.assertIn("*Rule `unsandboxed_processes`", markdown.split(start)[1].split("\n### ", 1)[0])

        finding, = self.findings_for_rule(json.loads(formats["json"]), "unsandboxed_processes")
        sarif_result, = (item for item in json.loads(formats["sarif"])["runs"][0]["results"]
                         if item["ruleId"] == "unsandboxed_processes")
        with self.subTest(format="json"):
            self.assertEqual(finding.get("title"), TITLE)
            self.assertTrue(finding["explanation"].startswith(OPENING), finding)
        with self.subTest(format="sarif"):
            message = sarif_result["message"]["text"]
            self.assertTrue(message.startswith(f"{TITLE} {OPENING}"), message)
