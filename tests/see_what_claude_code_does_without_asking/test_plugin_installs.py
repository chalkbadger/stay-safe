import json
from html import unescape

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, section

RULE = "auto_mode_plugin_installs"
ASK = "Bash(claude plugin *)"
INCIDENT = "plugins-f66245"
TITLE = "Claude can install plugins and add plugin marketplaces if the classifier approves."


class PluginInstalls(ConfigCase):
    def report(self, mode="auto", **rules):
        settings = {"permissions": {"defaultMode": mode, **rules}}
        return inspect([self.config(json.dumps(settings), "settings.json")])

    # Why: #1276
    def test_auto_mode_shows_the_plugin_decision_and_ask_rule_in_each_format(self):
        report = self.report()
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                shown = render(report, output)
                if output == "json":
                    warning = self.assert_finding(json.loads(shown), RULE, "settings-1:permissions.defaultMode")
                    self.assertEqual(warning["incidents"], [INCIDENT])
                    shown = warning["explanation"] + " " + warning["advice"]
                elif output == "sarif":
                    run, = json.loads(shown)["runs"]
                    warning, = [warning for warning in run["results"] if warning["ruleId"] == RULE]
                    self.assertEqual(warning["properties"]["incidents"], [INCIDENT])
                    shown = warning["message"]["text"]
                else:
                    self.assertIn(RULE, shown)
                    self.assertIn(INCIDENT, shown)
                    shown = unescape(shown)
                    if output == "markdown":
                        overview = section(shown, "What Claude can do without asking you")
                        self.assertIn(f"[{TITLE}](#claude-code-finding-", overview)
                        self.assertIn("*Change it:* Edit `permissions.ask` in `<settings-1>`.", shown)
                    self.assertEqual(shown.count("Bash rules match the command as written"), 1)
                for phrase in (TITLE, "hooks, MCP servers and skills", "later sessions", ASK, "permissions.ask",
                               "Bash rules match the command as written", "~/.claude/settings.json",
                               "plugin files", "script", "won't trigger the prompt"):
                    self.assertIn(phrase, shown)

    # Why: #1276
    def test_covering_ask_and_deny_rules_clear_the_plugin_finding(self):
        for key in ("ask", "deny"):
            for rule in ("Bash", "Bash(*)", "Bash(claude *)", "Bash(claude:*)",
                         ASK, "Bash(claude plugin:*)", "Bash(claude plugin*)"):
                with self.subTest(key=key, rule=rule):
                    report = self.report(**{key: [rule]})
                    self.assertNotIn(RULE, [warning["rule"] for warning in report["risks"]])

    # Why: #1276
    def test_a_narrow_ask_or_covering_allow_rule_leaves_the_plugin_finding(self):
        for rules in ({"ask": ["Bash(claude plugin install *)"]}, {"allow": [ASK]}):
            with self.subTest(rules=rules):
                self.assert_finding(self.report(**rules), RULE, "settings-1:permissions.defaultMode")

    # Why: #1276
    def test_default_mode_does_not_warn_about_plugin_installs(self):
        self.assertNotIn(RULE, [warning["rule"] for warning in self.report("default")["risks"]])
