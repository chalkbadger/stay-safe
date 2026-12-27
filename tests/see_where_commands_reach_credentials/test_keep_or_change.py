import json

from stay_safe.report import render
from tests.support import finding_items as report_findings
from tests.split_parts_support import BASE, BUNDLE, KeepOrChangeCase, NOTIFY, SERVER


def finding_items(markdown):
    return [item for item in report_findings(markdown) if "Rule `legacy_sandbox_credential_reads`" not in item]


class KeepOrChangeTests(KeepOrChangeCase):
    # Why: #10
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

    # Why: #10
    def test_removing_the_notification_or_disabling_the_server_affects_only_that_helper(self):
        for notify, server, expected in (
                (NOTIFY, '', {'notify', 'mcp_servers.node_repl'}),
                ('', '', {'mcp_servers.node_repl'}),
                (NOTIFY, 'enabled=false\n', {'notify'}),
                ('', 'enabled=false\n', set())):
            report = self.codex(notify + BASE + SERVER.format(BUNDLE) + server)
            actual = [(r['rule'], r['entry'].split(':')[1]) for r in report['risks'] if r['rule'] != 'legacy_sandbox_credential_reads']
            self.assertCountEqual(actual, [(rule, key) for key in expected for rule in (
                ('configured_program', 'self_described_tools') if key.startswith('mcp') else ('configured_program',))])
            blocks = finding_items(render(report)) if actual else []
            for key, phrases in [('notify', ('messages', 'last reply', 'Removing `notify` stops that handoff', 'alert or automation')),
                                 ('mcp_servers.node_repl', ('tools from this server', 'through this server entry', 'makes those tools unavailable'))]:
                if key in expected:
                    block = next(b for b in blocks if 'configured_program' in b and ('config-1:' + key + '`') in b)
                    for phrase in phrases:
                        self.assertIn(phrase, block)

    # Why: #10
    def test_moving_a_bearer_token_protects_future_copies_without_revoking_it(self):
        table = BASE + '[mcp_servers.docs]\nurl="https://example.invalid"\ndefault_tools_approval_mode="prompt"\n'
        for field, found in [('http_headers={Authorization="Bearer private-token"}', True),
                             ('bearer_token_env_var="EXAMPLE_TOKEN"', False)]:
            report = self.codex(table+field, check_header_credentials=True)
            self.assertEqual([r['rule'] for r in report['risks'] if r['rule'] != 'legacy_sandbox_credential_reads'], ['inline_bearer_token'] if found else [])
            if found:
                block, = finding_items(render(report))
                for phrase in ('Future copies', 'does not revoke', 'earlier copies'):
                    self.assertIn(phrase, block)
                self.assertNotIn('private-token', render(report))

    # Why: #10
    def test_http_header_helper_advice_distinguishes_authentication_from_disabling_tools(self):
        server = BASE + '[mcp_servers.docs]\nurl="https://example.invalid"\ndefault_tools_approval_mode="prompt"\n'
        before = self.codex(server + 'http_headers_helper="private-helper"\n')
        after = self.codex(server)
        self.assertEqual([r['rule'] for r in before['risks']], ['configured_program', 'legacy_sandbox_credential_reads'])
        self.assertEqual([r['rule'] for r in after['risks']], ['legacy_sandbox_credential_reads'])
        block, = finding_items(render(before))
        for phrase in ('supplies HTTP headers', 'server stays enabled', 'may stop authenticating',
                       'remove `http_headers_helper` from `[mcp_servers.docs]`'):
            self.assertIn(phrase, block)
        self.assertNotIn('private-helper', block)


    # Why: #10
    def test_disabling_the_server_leaves_a_notification_that_starts_the_same_program(self):
        shared = '/private/shared-program'
        cfg = 'notify=[' + json.dumps(shared) + ']\n' + BASE + SERVER.format(shared)
        before = self.codex(cfg)
        server = next(block for block in finding_items(render(before)) if 'configured_program' in block
                      and 'config-1:mcp_servers.node_repl' in block)
        self.assertIn("through this server entry", server)
        after = self.codex(cfg + 'enabled=false\n')
        self.assertEqual([(r['rule'], r['entry']) for r in after['risks']], [('configured_program', 'config-1:notify'),
                          ('legacy_sandbox_credential_reads', 'config-1:sandbox_mode')])
        notice, = finding_items(render(after))
        self.assertIn("last reply", notice)
        self.assertNotIn(shared, notice)

    # Why: #10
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

    # Why: #1645
    def test_header_helper_requests_host_variables_and_both_keys_are_removed_together(self):
        helper = json.dumps(str(self.root / "private-helper"))
        server = BASE + '["mcp_servers"."docs.api"]\nurl="https://private.invalid"\ndefault_tools_approval_mode="prompt"\n'
        for extra in ('', '"http_headers_helper_env_vars"=[]', '"http_headers_helper_env_vars"=["PRIVATE_NAME"]'):
            request = "PRIVATE_NAME" in extra
            report = self.codex(server + f'http_headers_helper={helper}\n' + extra)
            for fmt in ('markdown', 'plain', 'json', 'sarif', 'html'):
                with self.subTest(extra=extra, fmt=fmt):
                    text = render(report, fmt).replace('`', '')
                    if fmt == "html":
                        text = text.replace("<code>", "").replace("</code>", "")
                    for private in ('private-helper', 'private.invalid', 'PRIVATE_NAME'):
                        self.assertNotIn(private, text)
                    self.assertEqual("requests extra host variables" in text, request)
                    self.assertEqual("remove http_headers_helper and http_headers_helper_env_vars" in text.lower(), request)
                    if request:
                        self.assertNotRegex(text.lower(), r"remove http_headers_helper (?:from|to)")
                    self.assertFalse(report["inspection_gaps"])
        self.assertEqual([r["rule"] for r in self.codex(server)["risks"]], ["legacy_sandbox_credential_reads"])
