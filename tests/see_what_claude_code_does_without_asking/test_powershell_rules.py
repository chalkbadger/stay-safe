import json

from stay_safe.claude_report import inspect
from stay_safe.report import render
from tests.support import ConfigCase, agent_home, run_home

CLASSIFY_SHELL_DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/313b2687eebb76281612782b9e90b11ac41dfc56/"
                       "docs/auto-mode-config.md#L289-L293")
DROPPED_DOCS = ("https://github.com/pleaseai/claude-code-docs/blob/313b2687eebb76281612782b9e90b11ac41dfc56/"
                "docs/permission-modes.md#L621-L632")
RULE = "auto_mode_peer_messages"
CLASSIFY = {"autoMode": {"classifyAllShell": True}}
PUSH = {"permissions": {"defaultMode": "auto", "allow": ["PowerShell(git push *)"]}}
ACCEPT = {"crossSessionInbound": "accept"}
NOTE = "settings-1: permissions.allow contains PowerShell rules; they were read only for the peer-message warning."
ONLY_POWERSHELL = "commands matching your PowerShell allow rules"
UNCERTAIN = "settings-1: Could not determine the PowerShell pattern's scope in rule {} of permissions.allow."
READ_GAP = "settings-1: Rule 2 in permissions.allow was not checked (Read)."


class PowerShellRules(ConfigCase):
    def selected(self, *settings):
        return inspect([self.config(json.dumps(data), f"settings-{i}.json") for i, data in enumerate(settings)])

    def peers(self, report):
        return [risk for risk in report["risks"] if risk["rule"] == RULE]

    def discovered(self, user):
        home = agent_home(self.root, claude=json.dumps(user))
        run = run_home(home, "--agent", "claude", "--format", "json", cwd=self.root)
        return self.peers(json.loads(run.stdout))

    def assert_warning(self, risk, rules="rule 1 of"):
        self.assertIn("another of your Claude Code sessions", risk["explanation"])
        for words in (rules, "`autoMode.classifyAllShell`", '`"refuse"`'):
            self.assertIn(words, risk["advice"])

    def auto(self, allow, **permissions):
        return self.selected({"permissions": {"defaultMode": "auto", "allow": allow, **permissions}})

    # Why: #699
    def test_narrow_powershell_rule_warns_user_classify_all_shell_classifies_it_and_refuse_clears_it(self):
        report = self.selected({**PUSH, **ACCEPT})
        risk, = self.peers(report)
        self.assert_warning(risk)
        self.assertIn(ONLY_POWERSHELL, risk["explanation"])
        self.assertIn("rule 1 of `permissions.allow` in this file", risk["advice"])
        for output in ("markdown", "plain", "html", "json"):
            with self.subTest(output=output):
                self.assertIn(ONLY_POWERSHELL, render(report, output))
        risk, = self.discovered({**PUSH, **ACCEPT})
        self.assertIn(ONLY_POWERSHELL, risk["explanation"])
        self.root = self.root / "after"
        self.root.mkdir()
        classified, = self.discovered({**PUSH, **ACCEPT, **CLASSIFY})
        self.assertEqual(classified["title"],
                         "Messages from other Claude sessions can start PowerShell commands that the classifier checks.")
        self.assertEqual(classified["decision"], "Another AI decides.")
        self.assertEqual(self.peers(self.selected({**PUSH, "crossSessionInbound": "refuse"})), [])

    # Why: #699
    def test_bash_and_powershell_rules_are_named_together(self):
        risk, = self.peers(self.auto(["Bash(ls)", "Read", "PowerShell(Get-ChildItem)"]))
        self.assert_warning(risk, rules="rules 1 and 3 of `permissions.allow` in this file")
        self.assertIn("Bash and PowerShell allow rules", risk["explanation"])

    # Why: #699
    def test_only_broad_powershell_rules_give_no_warning(self):
        for allow in (["PowerShell"], ["PowerShell(*)"], ["PowerShell(*)", "PowerShell", "Bash(*)"]):
            with self.subTest(allow=allow):
                self.assertEqual(self.peers(self.auto(allow)), [])
        risk, = self.peers(self.auto(["PowerShell(*)", "PowerShell(Get-ChildItem)"]))
        self.assert_warning(risk, rules="rule 2 of")
        self.assertNotIn("rule 1", risk["advice"])

    # Why: #699
    def test_powershell_rules_of_unknown_scope_are_named_as_not_checked_and_not_warned_about(self):
        report = self.auto(["PowerShell( * )", "PowerShell()"])
        self.assertEqual(self.peers(report), [])
        self.assertCountEqual([gap for gap in report["inspection_gaps"] if "PowerShell" in gap],
                              [NOTE, UNCERTAIN.format(1), UNCERTAIN.format(2)])
        self.assertIn("Could not determine the PowerShell pattern's scope in rule 2 of permissions.allow.",
                      render(report, "markdown"))
        risk, = self.peers(self.auto(["PowerShell()", "PowerShell(Get-ChildItem)"]))
        self.assert_warning(risk, rules="rule 2 of")
        self.assertNotIn("rule 1", risk["advice"])

    # Why: #699
    def test_a_whole_bash_deny_clears_bash_rules_but_not_powershell_rules(self):
        for deny in (["Bash"], ["Bash(*)"]):
            with self.subTest(deny=deny):
                risk, = self.peers(self.auto(["PowerShell(git push *)"], deny=deny))
                self.assert_warning(risk, rules="rule 1 of")
                risk, = self.peers(self.auto(["Bash(git push:*)", "PowerShell(git push *)"], deny=deny))
                self.assert_warning(risk, rules="rule 2 of")
                self.assertNotIn("rule 1", risk["advice"])
                self.assertIn(ONLY_POWERSHELL, risk["explanation"])

    # Why: #699, #1502
    def test_not_checked_note_says_powershell_rules_were_read_only_for_the_peer_warning(self):
        for allow, gaps in ((["PowerShell(private-marker *)"], [NOTE]),
                            (["PowerShell"], [NOTE]),
                            (["PowerShell(private-marker *)", "Read"], [NOTE, READ_GAP])):
            with self.subTest(allow=allow):
                report = self.selected({"permissions": {"defaultMode": "default", "allow": allow}})
                self.assertEqual(report["risks"], [])
                self.assertCountEqual(report["inspection_gaps"], gaps)
                markdown = render(report, "markdown")
                self.assertIn("**Not checked: PowerShell allow rules, except for messages from your other sessions.** "
                              "stay-safe read `PowerShell` allow rules only to check whether a message from another of "
                              "your sessions can run them without the auto-mode classifier. It didn't check what else "
                              "they allow.\n\n*What to do:* Review the `PowerShell` rules in `permissions.allow` "
                              "yourself.", markdown)
                for output in ("markdown", "plain", "html", "json", "sarif"):
                    with self.subTest(output=output):
                        self.assertNotIn("private-marker", render(report, output))
