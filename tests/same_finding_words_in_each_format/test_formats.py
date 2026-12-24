import json
import re

from tests.support import ROOT, ConfigCase, run_home, without_rule_links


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

    # Why: #1345
    def test_codex_inherited_environment_has_the_same_title_and_opening_in_each_format(self):
        title = "By default, Codex passes environment variables to the commands it runs."
        opening = ("For example, a command that receives `GITHUB_TOKEN` can read code from private repositories "
                   "the token has permission to read.")
        config = self.config('sandbox_mode = "read-only"\napproval_policy = "on-request"\n[features]\napps = false\n',
                             "config.toml")
        formats = {}
        for name in ("markdown", "json", "sarif"):
            result = run_home(self.root, "--agent", "codex", "--config", str(config), "--format", name)
            self.assertIn(result.returncode, (0, 2), result.stderr)
            formats[name] = result.stdout

        self.assertIn(f"**{title}** {opening}", formats["markdown"])
        finding, = self.findings_for_rule(json.loads(formats["json"]), "environment_inheritance")
        result, = (item for item in json.loads(formats["sarif"])["runs"][0]["results"]
                   if item["ruleId"] == "environment_inheritance")
        with self.subTest(format="json"):
            self.assertEqual(finding.get("title"), title)
            self.assertTrue(finding["explanation"].startswith(opening), finding)
            self.assertIn("apart from a few Codex launch variables", finding["explanation"])
        with self.subTest(format="sarif"):
            message = result["message"]["text"]
            self.assertTrue(message.startswith(f"{title} {opening}"), message)
            self.assertIn("apart from a few Codex launch variables", message)


    # Why: #1345
    def test_two_pretool_hooks_keep_their_title_opening_and_positions_in_exports(self):
        config = ROOT / "tests" / "report_size_fixtures" / "cc-pretool-hooks.json"
        title = "Two hooks can block or change a matching tool call, or approve it without asking you."
        opening = "Before the tool runs, each matching hook receives its name and arguments."
        outputs = {}
        for name in ("markdown", "json", "sarif"):
            result = run_home(self.root, "--agent", "claude", "--config", str(config), "--format", name)
            self.assertIn(result.returncode, (0, 2), result.stderr)
            outputs[name] = result.stdout

        self.assertIn(f"2. [{title}](#claude-code-finding-2)", outputs["markdown"])
        self.assertIn(f"### Claude Code finding 2\n\n{opening}", outputs["markdown"])
        risk, = self.findings_for_rule(json.loads(outputs["json"]), "configured_program")
        result, = (item for item in json.loads(outputs["sarif"])["runs"][0]["results"]
                   if item["ruleId"] == "configured_program")
        message = result["message"]["text"]
        with self.subTest(format="json"):
            self.assertEqual(risk.get("title"), title)
            self.assertTrue(risk["explanation"].startswith(opening), risk)
            self.assertNotIn(title, risk["explanation"])
            self.assertNotIn("can also block or change a matching tool call", risk["explanation"])
        with self.subTest(format="sarif"):
            self.assertTrue(message.startswith(f"{title} {opening}"), message)
        for text in (risk["explanation"], message):
            self.assertIn("`PreToolUse` (matcher group 1, hook 2)", text)
            self.assertIn("`PreToolUse` (matcher group 1, hook 3)", text)
