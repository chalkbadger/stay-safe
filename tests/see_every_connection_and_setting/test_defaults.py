from tests.support import without_rule_links, hang_guard
"""Default values are independently expected from the pinned Codex conversion:
https://github.com/openai/codex/blob/3d86e43b075adeba2193ec5c22ac92f55afd82e6/codex-rs/config/src/shell_environment_policy.rs#L133-L169
Selection and absence behavior are specified in stay-safe issue #7; notice wording in issue #42.
"""

import io
import json
import os
from pathlib import Path
import subprocess
from contextlib import redirect_stdout
from unittest.mock import patch

from stay_safe.cli import main
from tests.support import closing_line
from tests.support import CHATGPT_APPS, REVIEWER_UNSET, ConfigCase, ROOT, items, section, gap_items, run_home
from tests.see_every_connection_and_setting.test_plain_gaps import gap_text


NOTICE = 'No default Codex configuration file was found. Assessed defaults: command environment and ChatGPT Apps.'
DEFAULTS = ['inherit: all (default)', 'ignore_default_excludes: true (default)']
GAPS = [
    'config-1: approval_policy is absent; the reader does not infer its effective value.',
    'config-1: sandbox_mode is absent; the reader does not infer its effective value.',
]
READ_GAP = 'config-1: Input is missing, unreadable, a symlink, or invalid UTF-8 TOML; raw errors were withheld.'
BASE = 'approval_policy="on-request"\nsandbox_mode="read-only"\n'
ALLOW = 'prefix_rule(pattern=["curl"], decision="allow")\n'


class DefaultConfigTests(ConfigCase):
    def report(self, args=(), home=None):
        output = io.StringIO()
        with patch.dict(os.environ, {'HOME': str(self.root), 'CODEX_HOME': str(home or self.root)}, clear=True), redirect_stdout(output):
            status = main([*args, '--format', 'json'])
        return status, json.loads(output.getvalue())

    def cli(self, *args, home=None):
        return run_home(self.root, *args, CODEX_HOME=str(home or self.root))

    # Why: #1345, #1381, #1615
    def test_both_formats_report_cited_defaults_and_retained_gaps(self):
        self.require_no_system_folder()
        expected_entry = {'id': 'config-1:shell_environment_policy', 'source': 'config-1',
                          'name': 'shell_environment_policy', 'kind': 'permission', 'observations': DEFAULTS}
        revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True,
                                           timeout=hang_guard()).strip()
        prefix = f'https://github.com/chalkbadger/stay-safe/blob/{revision}/'
        for format_name in ('markdown', 'json'):
            with self.subTest(format=format_name):
                run = self.cli('--format', format_name)
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                self.assertNotIn('Input is missing', run.stdout)
                if format_name == 'json':
                    self.assertIn(NOTICE, run.stdout)
                    self.assertIn('effective permissions are not tested', run.stdout)
                    report = json.loads(run.stdout)
                    self.assertEqual(report['file_inspection'], 'incomplete')
                    self.assertCountEqual(report['inspection_gaps'], GAPS)
                    self.assertEqual(report['catalog'], [
                        {'id': 'config-1:approvals_reviewer', 'source': 'config-1', 'name': 'approvals_reviewer',
                         'kind': 'permission', 'observations': REVIEWER_UNSET},
                        {'id': 'config-1:config', 'source': 'config-1', 'name': 'config',
                         'kind': 'configuration file', 'observations': [NOTICE]},
                        {'id': 'config-1:features.apps', 'source': 'config-1', 'name': 'features.apps',
                         'kind': 'MCP server', 'observations': CHATGPT_APPS},
                        expected_entry,
                        {'id': 'rules-1:rules', 'source': 'rules-1', 'name': 'rules',
                         'kind': 'rules file', 'observations': ['absent']},
                    ])
                    explanation = report['risks'][0]['explanation']
                    self.assertRegex(explanation, r"\A(?:For example, a|A) command that receives `GITHUB_TOKEN` "
                                                  r"can read code from private repositories "
                                                  r"the token has permission to read\.\Z")
                    self.assertEqual(report['risks'], [{
                        'rule': 'environment_inheritance', 'entry': expected_entry['id'],
                        'title': 'By default, Codex passes environment variables to the commands it runs.',
                        'explanation': explanation,
                        'incidents': ['I23'], 'configured_evidence': DEFAULTS,
                        'rule_source': prefix + 'stay_safe/rules.py', 'interpretation_source': prefix + 'harnesses/codex.md',
                    }])
                    self.assertEqual(report['incident_links'], {
                        'I23': prefix + 'incidents.md#i23-production-tables-dropped-by-a-dev-only-migration-command'})
                    self.assertEqual((report['provenance']['source_revision'], report['provenance']['source_status']),
                                     (revision, 'checkout commit'))
                else:
                    self.assertEqual(run.stdout.splitlines()[2], '1 finding, 2 things not checked.')
                    self.assertIn('*Rule `environment_inheritance` · setting `config-1:shell_environment_policy` = '
                                  + '`' + '; '.join(DEFAULTS) + '`*\n', without_rule_links(run.stdout))
                    self.assertIn('(reported, not verified)', run.stdout)
                    self.assertCountEqual(gap_items(run.stdout), [gap_text(gap, absent=True, file='$CODEX_HOME/config.toml') for gap in GAPS])
                    self.assertIn('\n- Config file: none found, so stay-safe assessed Codex\'s documented defaults (the '
                                  'environment of commands and the ChatGPT Apps connection)\n', section(run.stdout, 'Your setup') + '\n')
                    self.assertIn("only when Codex is signed in with ChatGPT (stay-safe doesn't check sign-in)", run.stdout)
                    self.assertIn("\n- Whether connections work or what Codex allows at runtime. "
                                  "Stay-safe reads your settings from files and doesn't start Codex.", run.stdout)
                    for path in ('harnesses/codex.md', 'incidents.md#i23-'):
                        self.assertIn(prefix + path, run.stdout)

    # Why: #369
    def test_absent_config_opens_with_the_defaults_even_when_saved_approvals_are_read(self):
        self.require_no_system_folder()
        rules = self.root / "rules"
        rules.mkdir()
        title = "By default, Codex passes environment variables to the commands it runs."
        for with_rules in (False, True):
            with self.subTest(with_rules=with_rules):
                if with_rules:
                    (rules / "default.rules").write_text(ALLOW)
                run = self.cli("--agent", "codex", "--format", "markdown")
                self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
                self.assertEqual(run.stdout.split("\n\n")[4], "No Codex config file found. Stay-safe checked the defaults.")
                overview = run.stdout.split("\n## Findings (", 1)[0]
                self.assertIn("[Inherited environment variables](#finding-", overview)
                self.assertIn(f"**{title}** For example, a command that receives `GITHUB_TOKEN`", section(run.stdout, "Findings"))
                self.assertNotIn("could not read any configuration files", overview)
                if with_rules:
                    self.assertIn("$CODEX_HOME/rules/default.rules", overview)

    def test_missing_home_dot_codex_with_unset_codex_home_uses_defaults(self):
        output = io.StringIO()
        with patch.dict(os.environ, {}, clear=True), patch.object(Path, 'home', return_value=self.root), redirect_stdout(output):
            self.assertEqual(main(['--format', 'json']), 2)
        report = json.loads(output.getvalue())
        self.assertIn(NOTICE, output.getvalue())
        self.assertCountEqual(report['inspection_gaps'], GAPS)
        self.assertEqual([r['rule'] for r in report['risks']], ['environment_inheritance'])

    def test_readable_default_file_keeps_its_policy_and_has_no_absence_notice(self):
        for content, expected in [('', DEFAULTS), (BASE + '[shell_environment_policy]\ninherit="none"',
                                                  ['inherit: none (explicit)', 'ignore_default_excludes: true (default)'])]:
            with self.subTest(content=content):
                self.config(content)
                status, report = self.report()
                self.assertEqual(status, 2 if not content else 0)
                self.assertNotIn(NOTICE, json.dumps(report))
                policy, = [e for e in report['catalog'] if e['name'] == 'shell_environment_policy']
                self.assertEqual(policy['observations'], expected)
                self.assertEqual([r['rule'] for r in report['risks']], ['environment_inheritance'] if not content else ['legacy_sandbox_credential_reads'])

    def test_rejected_defaults_never_gain_default_observations(self):
        cases = [('malformed', b'model="private-secret', READ_GAP),
                 ('invalid-utf8', b'\xff', READ_GAP),
                 ('oversize', b' ' * (1024 * 1024 + 1), 'config-1: Input exceeds the 1 MiB size limit.'),
                 ('directory', None, READ_GAP),
                 ('symlink', None, READ_GAP), ('dangling', None, READ_GAP)]
        for name, data, gap in cases:
            with self.subTest(input=name):
                home = self.root / name
                home.mkdir()
                path = home / 'config.toml'
                if data is not None:
                    path.write_bytes(data)
                elif name == 'directory':
                    path.mkdir()
                else:
                    target = home / 'target.toml'
                    if name == 'symlink':
                        target.write_text('')
                    path.symlink_to(target)
                status, report = self.report(home=home)
                self.assertEqual((status, report['inspection_gaps']), (2, [gap]))
                self.assertEqual([e for e in report['catalog'] if e['source'] == 'config-1'], [])
                self.assertEqual(report['risks'], [])
                self.assertNotIn(NOTICE, json.dumps(report))

    def test_permission_failure_is_a_gap_without_defaults(self):
        path = self.config('')
        original_open = os.open
        def denied(file, *args, **kwargs):
            if file == path:
                raise PermissionError('private-error')
            return original_open(file, *args, **kwargs)
        with patch('stay_safe.codex.os.open', side_effect=denied):
            status, report = self.report()
        denied_gap = "config-1: Default config file could not be read. Check its permissions and that it is a readable regular file."
        self.assertEqual((status, report['inspection_gaps'], report['risks']), (2, [denied_gap], []))
        self.assertNotIn(NOTICE, json.dumps(report))
        self.assertNotIn('private-error', json.dumps(report))

    def test_fifo_is_rejected_without_blocking(self):
        self.require_no_system_folder()
        os.mkfifo(self.root / 'config.toml')
        run = self.cli('--format', 'json')
        self.assertEqual((run.returncode, run.stderr), (2, closing_line(run.stdout)))
        report = json.loads(run.stdout)
        self.assertEqual(report['inspection_gaps'], ['config-1: Input is not a regular file.'])
        self.assertEqual(report['risks'], [])
        self.assertNotIn(NOTICE, run.stdout)

    def test_explicit_selection_never_assesses_the_absent_default(self):
        missing = self.root / 'config.toml'
        clean = self.config(BASE + '[shell_environment_policy]\ninherit="none"', 'clean.toml')
        for args, source in [(['--config', str(missing)], 'config-1'),
                             (['--config', str(clean), '--config', str(missing)], 'config-2'),
                             (['--config', str(missing), '--config', str(clean)], 'config-1')]:
            with self.subTest(args=args):
                status, report = self.report(args)
                self.assertEqual((status, report['inspection_gaps']),
                                 (2, [source + ': ' + 'Selected config file is missing. Check the path supplied to --config.']))
                self.assertEqual([risk["rule"] for risk in report["risks"]],
                                 ["legacy_sandbox_credential_reads"] if len(args) > 2 else [])
                self.assertNotIn(NOTICE, json.dumps(report))
                if len(args) > 2:
                    self.assertEqual({e['source'] for e in report['catalog']}, {'config-1' if source == 'config-2' else 'config-2'})
        rules = self.root / 'selected.rules'
        rules.write_text(ALLOW)
        status, report = self.report(['--rules', str(rules)])
        self.assertEqual((status, report['inspection_gaps']), (0, []))
        self.assertEqual([r['rule'] for r in report['risks']], ['saved_approval'])
        self.assertEqual({e['source'] for e in report['catalog']}, {'rules-1'})

    def test_default_rules_findings_and_gaps_survive_config_absence(self):
        (self.root / 'rules').mkdir()
        (self.root / 'rules' / 'default.rules').write_text(ALLOW + 'unsupported-rule\n')
        status, report = self.report()
        self.assertEqual(status, 2)
        self.assertEqual({(r['rule'], r['entry']) for r in report['risks']}, {
            ('environment_inheritance', 'config-1:shell_environment_policy'),
            ('saved_approval', 'rules-1:prefix_rule.1'),
        })
        self.assertCountEqual(report['inspection_gaps'], GAPS + [
            'rules-1: Rules contain lines that are not inspected.',
        ])
