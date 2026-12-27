import json

from stay_safe import claude_report
from stay_safe.report import render
from tests.support import approval_details, finding_items, section
from tests.split_parts_support import BASE, KeepOrChangeCase


class KeepOrChangeTests(KeepOrChangeCase):
    # Why: #10
    def test_removing_one_of_two_overlapping_saved_approvals_leaves_the_other_finding(self):
        broad = 'prefix_rule(pattern=["git"], decision="allow")\n'
        narrow = 'prefix_rule(pattern=["git","status"], decision="allow")\n'
        for rules, count in ((broad+narrow, 2), (narrow, 1), ('', 0)):
            report = self.codex(BASE, rules_path=self.config(rules, 'default.rules'))
            self.assertEqual(len(report['risks']), count + 1)
            if count:
                for block in finding_items(render(report)):
                    if "Rule `saved_approval`" not in block:
                        continue
                    self.assertIn("another rule can still allow", block)
                    self.assertIn("outside the sandbox", block)

    # Why: #10
    def test_claude_allow_edits_withdraw_only_the_chosen_bash_or_fetch_allowance(self):
        rules = ['Bash', 'Bash(git status)', 'WebFetch(domain:*)', 'WebFetch(domain:example.invalid)']
        for allow in (rules, rules[1:], rules[1:2] + rules[3:]):
            config = self.config(json.dumps({'permissions': {'defaultMode':'default', 'allow':allow}}),'settings.json')
            report = claude_report.inspect([config])
            self.assertEqual(len(report['risks']),len(allow))
            blocks = section(render(report), 'Claude Code findings').split('\n\n---\n\n')
            self.assertEqual(len(blocks), len(allow) - int(allow == rules))
            details = [detail for block in blocks for detail in approval_details(block)]
            self.assertEqual(len(details), len(blocks))
            for n in range(1, len(allow) + 1):
                self.assertIn(f"settings-1:permissions.allow.{n}`", render(report))
            for block in details:
                self.assertIn("other rules", block)
                self.assertIn("without asking", block)
                self.assertNotIn("example.invalid", block)

    # Why: #10
    def test_removing_one_ssh_connection_keeps_the_other_connection_command(self):
        connections = [{'id':str(i), 'name':'private-connection', 'command':'private-helper'} for i in (1, 2)]
        for remaining in (connections, connections[1:], []):
            report = claude_report.inspect([self.config(json.dumps(
                {'permissions':{'defaultMode':'default'}, 'sshHostCommands':remaining}), 'settings.json')], scopes=['user'])
            self.assertEqual([r['rule'] for r in report['risks']], ['configured_program'] if remaining else [])
            if remaining:
                block = section(render(report), 'Claude Code findings')
                edit = next(s for s in block.split('\n\n') if s.startswith('*Change it:*'))
                self.assertIn("remove only its entry", edit)
                self.assertIn("only if you want to drop every connection command", edit)
                self.assertNotIn('private-connection', block)
