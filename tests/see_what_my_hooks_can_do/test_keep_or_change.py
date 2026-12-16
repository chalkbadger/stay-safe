import json

from stay_safe import claude_report
from stay_safe.report import inspect, render
from tests.support import ConfigCase, finding_items, section


BASE = 'approval_policy="on-request"\nsandbox_mode="read-only"\n[features]\napps=false\n[shell_environment_policy]\ninherit="core"\n'
SERVER = '[mcp_servers.node_repl]\ncommand="{}"\nargs=["private-argument"]\n'
BUNDLE = '/Applications/Codex.app/Contents/Resources/private-program'
NOTIFY = 'notify=["/private/notification-helper"]\n'


class KeepOrChangeTests(ConfigCase):
    def codex(self, text, **options):
        return inspect([self.config(text)], **options)

    def test_removing_one_of_two_hooks_keeps_the_other_call_at_the_same_event(self):
        cmd = {'type':'command', 'command':'/private/shared-program'}
        for count in (2, 1, 0):
            hooks = {'SessionStart':[{'hooks':[cmd]*count}]} if count else {}
            report = claude_report.inspect([self.config(json.dumps(
                {'permissions':{'defaultMode':'default'}, 'hooks':hooks}), 'settings.json')])
            self.assertEqual([r['rule'] for r in report['risks']], ['configured_program'] if count else [])
            if count:
                block = section(render(report), 'Claude Code findings')
                self.assertIn("Other hooks can still run the same command", block)
                self.assertNotIn('/private/shared-program', block)
