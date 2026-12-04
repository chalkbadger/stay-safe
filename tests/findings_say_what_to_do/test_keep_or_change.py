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

    def test_helper_location_does_not_identify_its_purpose_or_publisher(self):
        for path, inside in ((BUNDLE, True), ('/private/other-program', False),
                             ('/Applications/Codex.app-copy/Contents/private-program', False),
                             ('/Applications/Codex.app/Contents/../../private-program', False)):
            with self.subTest(path=path):
                report = self.codex(BASE + SERVER.format(path))
                program = next(block for block in finding_items(render(report)) if 'configured_program' in block)
                self.assertEqual("configured path points inside the Codex app bundle" in program, inside)
                self.assertIn("which feature uses", program)
                self.assertIn("without running", program)
                notify = self.codex('notify=[' + json.dumps(path) + ']\n' + BASE)
                note, = finding_items(render(notify))
                self.assertEqual("configured path points inside the Codex app bundle" in note, inside)
                self.assertNotIn("JavaScript", program)
                for fmt in ('markdown', 'plain', 'html', 'json', 'sarif'):
                    output = render(report, fmt)
                    if fmt in ('markdown', 'plain', 'html'):
                        self.assertEqual("configured path points inside the Codex app bundle" in output, inside)
                        self.assertIn("without running", output)
                    for private in (path, 'private-program', 'private-argument', 'other-program'):
                        self.assertNotIn(private, output)

    def test_removing_the_notification_or_disabling_the_server_affects_only_that_helper(self):
        for notify, server, expected in (
                (NOTIFY, '', {'notify', 'mcp_servers.node_repl'}),
                ('', '', {'mcp_servers.node_repl'}),
                (NOTIFY, 'enabled=false\n', {'notify'}),
                ('', 'enabled=false\n', set())):
            report = self.codex(notify + BASE + SERVER.format(BUNDLE) + server)
            actual = [(r['rule'], r['entry'].split(':')[1]) for r in report['risks']]
            self.assertCountEqual(actual, [(rule, key) for key in expected for rule in (
                ('configured_program', 'self_described_tools') if key.startswith('mcp') else ('configured_program',))])
            blocks = finding_items(render(report)) if actual else []
            for key, phrases in [('notify', ('messages', 'last reply', 'Removing `notify` stops that handoff', 'alert or automation')),
                                 ('mcp_servers.node_repl', ('tools from this server', 'through this server entry', 'makes those tools unavailable'))]:
                if key in expected:
                    block = next(b for b in blocks if 'configured_program' in b and ('config-1:' + key + '`') in b)
                    for phrase in phrases:
                        self.assertIn(phrase, block)

    def test_removing_one_of_two_overlapping_saved_approvals_leaves_the_other_finding(self):
        broad = 'prefix_rule(pattern=["git"], decision="allow")\n'
        narrow = 'prefix_rule(pattern=["git","status"], decision="allow")\n'
        for rules, count in ((broad+narrow, 2), (narrow, 1), ('', 0)):
            report = self.codex(BASE, rules_path=self.config(rules, 'default.rules'))
            self.assertEqual(len(report['risks']), count)
            if count:
                for block in finding_items(render(report)):
                    self.assertIn("another rule can still allow", block)
                    self.assertIn("outside the sandbox", block)

    def test_moving_a_bearer_token_protects_future_copies_without_revoking_it(self):
        table = BASE + '[mcp_servers.docs]\nurl="https://example.invalid"\ndefault_tools_approval_mode="prompt"\n'
        for field, found in [('http_headers={Authorization="Bearer private-token"}', True),
                             ('bearer_token_env_var="EXAMPLE_TOKEN"', False)]:
            report = self.codex(table+field, check_header_credentials=True)
            self.assertEqual([r['rule'] for r in report['risks']], ['inline_bearer_token'] if found else [])
            if found:
                block, = finding_items(render(report))
                for phrase in ('Future copies', 'does not revoke', 'earlier copies'):
                    self.assertIn(phrase, block)
                self.assertNotIn('private-token', render(report))

    def test_claude_allow_edits_withdraw_only_the_chosen_bash_or_fetch_allowance(self):
        rules = ['Bash', 'Bash(git status)', 'WebFetch(domain:*)', 'WebFetch(domain:example.invalid)']
        for allow in (rules, rules[1:], rules[1:2] + rules[3:]):
            config = self.config(json.dumps({'permissions': {'defaultMode':'default', 'allow':allow}}),'settings.json')
            report = claude_report.inspect([config])
            self.assertEqual(len(report['risks']),len(allow))
            blocks = section(render(report), 'Claude Code findings').split('\n\n---\n\n')
            for block in blocks:
                self.assertIn("other rules", block)
                self.assertIn("without asking", block)
                self.assertNotIn("example.invalid", block)

    def test_http_header_helper_advice_distinguishes_authentication_from_disabling_tools(self):
        server = BASE + '[mcp_servers.docs]\nurl="https://example.invalid"\ndefault_tools_approval_mode="prompt"\n'
        before = self.codex(server + 'http_headers_helper="private-helper"\n')
        after = self.codex(server)
        self.assertEqual([r['rule'] for r in before['risks']], ['configured_program'])
        self.assertEqual(after['risks'], [])
        block, = finding_items(render(before))
        for phrase in ('supplies HTTP headers', 'server stays enabled', 'may stop authenticating',
                       'remove `http_headers_helper` from `[mcp_servers.docs]`'):
            self.assertIn(phrase, block)
        self.assertNotIn('private-helper', block)


    def test_disabling_the_server_leaves_a_notification_that_starts_the_same_program(self):
        shared = '/private/shared-program'
        cfg = 'notify=[' + json.dumps(shared) + ']\n' + BASE + SERVER.format(shared)
        before = self.codex(cfg)
        server = next(block for block in finding_items(render(before)) if 'configured_program' in block
                      and 'config-1:mcp_servers.node_repl' in block)
        self.assertIn("through this server entry", server)
        after = self.codex(cfg + 'enabled=false\n')
        self.assertEqual([(r['rule'], r['entry']) for r in after['risks']], [('configured_program', 'config-1:notify')])
        notice, = finding_items(render(after))
        self.assertIn("last reply", notice)
        self.assertNotIn(shared, notice)

    def test_a_server_in_an_unknown_environment_directs_the_check_to_its_actual_host(self):
        for location in ('', 'environment_id="private-remote"\n'):
            risk = self.codex(BASE + SERVER.format(BUNDLE) + location)
            block = next(b for b in finding_items(render(risk)) if 'configured_program' in b)
            if location:
                self.assertIn("which machine", block)
                self.assertIn("on that machine", block)
                self.assertNotIn("your local agent", block)
                self.assertNotIn("path points inside the Codex app bundle", block)
                self.assertNotIn("private-remote", render(risk))
            else:
                self.assertIn("configured path points inside the Codex app bundle", block)
                self.assertIn("your local agent", block)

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
