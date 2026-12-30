import json
import re
from html import unescape

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, section

RULE = "auto_mode_plugin_installs"
ASK = "Bash(claude plugin*)"
SINGULAR = "Bash(claude plugin *)"
PLURAL = "Bash(claude plugins *)"
INCIDENT = "plugins-f66245"
TITLE = "Claude can install plugins and add plugin marketplaces if the classifier approves."
ENTRY = "settings-1:permissions.defaultMode"
DETAIL_HEADINGS = {
    "markdown": r"(?m)^### Claude Code finding (\d+)$",
    "plain": r"(?m)^Claude Code finding (\d+)$",
    "html": r'<h3 id="claude-code-finding-(\d+)">Claude Code finding \d+</h3>',
}
BASH_NOTE = "Bash rules match the command as written"


class PluginInstalls(ConfigCase):
    def report(self, mode="auto", *, sandbox=None, **rules):
        settings = {"permissions": {"defaultMode": mode, **rules}}
        if sandbox is not None:
            settings["sandbox"] = sandbox
        return inspect([self.config(json.dumps(settings), "settings.json")])

    # Why: #1276, #1346, #1345, #1367
    def test_auto_mode_shows_the_plugin_decision_and_ask_rule_in_each_format(self):
        report = self.report()
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                shown = render(report, output)
                if output == "json":
                    warning = self.assert_finding(json.loads(shown), RULE, ENTRY)
                    self.assertEqual(warning["incidents"], [INCIDENT])
                    shown = f"{warning['title']} {warning['explanation']} {warning['advice']}"
                elif output == "sarif":
                    run, = json.loads(shown)["runs"]
                    warning, = [warning for warning in run["results"] if warning["ruleId"] == RULE]
                    self.assertEqual(warning["properties"]["incidents"], [INCIDENT])
                    shown = warning["message"]["text"]
                else:
                    opening, *findings = re.split(DETAIL_HEADINGS[output], shown)
                    (number, detail), = [(number, detail) for number, detail in zip(findings[::2], findings[1::2])
                                         if RULE in detail]
                    self.assertIn(INCIDENT, detail)
                    self.assertIn(ENTRY, detail)
                    self.assertEqual(shown.count(BASH_NOTE), 1)
                    change, = [line for line in opening.splitlines() if BASH_NOTE in line]
                    self.assertIn("the ask rules below", change)
                    self.assertEqual(opening.count(ASK), 1)
                    if output == "markdown":
                        overview = section(opening, "What Claude can do without asking you")
                        self.assertIn(f"[Install plugins](#claude-code-finding-{number})", overview)
                        self.assertIn(f"[{number}](#claude-code-finding-{number})", change)
                    elif output == "html":
                        self.assertIn(f'<a href="#claude-code-finding-{number}">Install plugins</a>', opening)
                        self.assertIn(f'<a href="#claude-code-finding-{number}">{number}</a>', change)
                    else:
                        self.assertIn(f"{number}. Install plugins", opening)
                        self.assertRegex(change, rf"Covers findings? [^.]*\b{number}\b")
                        self.assertIn("What to change step 2", detail)
                    detail = unescape(re.sub(r"</?\w+[^>]*>", "", detail)) if output == "html" else detail
                    detail = detail.replace("`", "").replace("*Change it:*", "Change it:").replace("*Check:*", "Check:")
                    self.assertIn(TITLE, detail)
                    self.assertEqual(shown.count(TITLE), 1)
                    self.assertNotIn("Change it:", detail)
                    self.assertNotIn("Check:", detail)
                    self.assertIn("What to change step 2", detail)
                    self.assertIn("permissions.ask", change)
                    self.assertNotIn(ASK, detail)
                    shown = detail
                if output in ("json", "sarif"):
                    self.assertIn(TITLE, shown)
                    self.assertIn(BASH_NOTE, shown)
                    self.assertIn(ASK, shown)
                    self.assertIn("permissions.ask", shown)
                for phrase in ("hooks, MCP servers and skills", "later sessions",
                               "~/.claude/settings.json", "plugin files", "script", "won't trigger the prompt"):
                    self.assertIn(phrase, shown)

    # Why: #1276, #1367
    def test_covering_ask_and_deny_rules_clear_the_plugin_finding(self):
        for rules in (
            *({key: [rule]} for key in ("ask", "deny")
              for rule in ("Bash", "Bash(*)", "Bash(claude *)", "Bash(claude:*)", ASK)),
            {"ask": [SINGULAR, PLURAL]},
            {"deny": [SINGULAR, PLURAL]},
            {"ask": [PLURAL], "deny": [SINGULAR]},
        ):
            with self.subTest(rules=rules):
                self.assertNotIn(RULE, [warning["rule"] for warning in self.report(**rules)["risks"]])

    # Why: #1276, #1298, #1367
    def test_a_narrow_ask_or_covering_allow_rule_leaves_the_plugin_finding(self):
        for rules in (
            {"ask": ["Bash(claude plugin install *)"]},
            {"ask": ["Bash(claude plugin install *)", "Bash(claude plugin marketplace *)"]},
            {"allow": [ASK]},
            *({key: [rule]} for key in ("ask", "deny")
              for rule in (SINGULAR, "Bash(claude plugin:*)", PLURAL)),
            {"ask": [SINGULAR], "allow": [PLURAL]},
        ):
            with self.subTest(rules=rules):
                finding = self.assert_finding(self.report(**rules), RULE, ENTRY)
                self.assertIn(ASK, finding["advice"])

    # Why: #1276
    def test_default_mode_does_not_warn_about_plugin_installs(self):
        self.assertNotIn(RULE, [warning["rule"] for warning in self.report("default")["risks"]])

    # Why: #1276
    def test_auto_mode_plugin_finding_clears_when_unsandboxed_retries_are_off(self):
        sandbox = {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False}
        report = self.report(sandbox=sandbox)
        self.assertNotIn(RULE, [warning["rule"] for warning in report["risks"]])
        self.assert_finding(self.report(sandbox={**sandbox, "allowUnsandboxedCommands": True}), RULE, ENTRY)
