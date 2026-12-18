import json
import os
from unittest.mock import patch

from stay_safe.codex import open_input
from tests.codex_hook_support import system_scan
from tests.see_every_connection_and_setting.test_defaults import DEFAULTS, NOTICE
from tests.support import CHATGPT_APPS, ConfigCase, closing_line, finding_items

CONFIG = 'approval_policy="on-request"\nsandbox_mode="read-only"\n'
PRIVATE = 'private-system-value'
GAP = 'System config folder: /etc/codex holds Codex configuration that was not inspected.'
FILES = ['config.toml', 'managed_config.toml', 'requirements.toml', 'rules/company.rules']


class SystemFolderTests(ConfigCase):
    def setUp(self):
        super().setUp()
        self.codex_home = self.root / 'home' / '.codex'
        self.codex_home.mkdir(parents=True)
        (self.codex_home / 'config.toml').write_text(CONFIG)

    def system(self, name, files=()):
        folder = self.root / name
        for file in files:
            (folder / file).parent.mkdir(parents=True, exist_ok=True)
            (folder / file).write_text(PRIVATE)
        return folder

    def scan(self, folder, *args, env=None):
        env = {'HOME': str(self.root), 'CODEX_HOME': str(self.codex_home)} if env is None else env
        code, out, err = system_scan(folder, *args, env=env)
        self.assertEqual(err, closing_line(out) if code == 2 else "")
        self.assertNotIn(PRIVATE, out + err)
        return code, out

    def run_report(self, folder, args=(), env=None):
        code, out = self.scan(folder, '--format', 'json', *args, env=env)
        return code, json.loads(out)['inspection_gaps']

    # Why: #908
    def test_system_and_home_hooks_have_distinct_sources_when_both_config_files_are_missing(self):
        (self.codex_home / 'config.toml').unlink()
        folder = self.system('system', ['hooks.json'])
        for path in [folder / 'hooks.json', self.codex_home / 'hooks.json']:
            path.write_text(json.dumps({'hooks': {'PreToolUse': [{'hooks': [
                {'type': 'command', 'command': PRIVATE}
            ]}]}}))
        code, out = self.scan(folder, '--format', 'markdown', env={'HOME': str(self.codex_home.parent)})
        self.assertEqual(code, 2)
        findings = [item for item in finding_items(out) if 'Your `PreToolUse` hooks can start a program' in item]
        self.assertEqual(len(findings), 2, out)
        for source, label in [('config-2', '~/.codex/hooks.json'), ('config-3', '/etc/codex/hooks.json')]:
            self.assertEqual(sum(f'setting `{source}:hooks.PreToolUse`' in item for item in findings), 1)
            self.assertIn(f'**Config file `{label}`** (`{source}`)', out)

    # Why: #908
    def test_defaults_are_still_identified_with_a_system_hooks_file_and_no_home_config(self):
        (self.codex_home / 'config.toml').unlink()
        folder = self.system('system', ['hooks.json'])
        (folder / 'hooks.json').write_text('{}')
        _, out = self.scan(folder, '--format', 'json')
        settings = {entry['id']: entry['observations'] for entry in json.loads(out)['catalog']}
        self.assertEqual(settings['config-1:config'], [NOTICE])
        self.assertEqual(settings['config-1:shell_environment_policy'], DEFAULTS)
        self.assertEqual(settings['config-1:features.apps'], CHATGPT_APPS)

    def test_each_codex_file_in_the_system_folder_gives_the_gap_and_exits_2(self):
        for file in FILES:
            with self.subTest(file=file):
                self.assertEqual(self.run_report(self.system(file.replace('/', '-'), [file])), (2, [GAP]))
        home = {'HOME': str(self.codex_home.parent)}
        for kind, env in [('CODEX_HOME unset', home), ('CODEX_HOME empty', {**home, 'CODEX_HOME': ''})]:
            with self.subTest(kind=kind):
                self.assertEqual(self.run_report(self.system(kind, ['config.toml']), env=env), (2, [GAP]))
        with self.subTest(file='rule beside unrelated file'):
            self.assertEqual(self.run_report(self.system('mixed', ['rules/company.rules', 'rules/README'])), (2, [GAP]))
        with self.subTest(file='all of them'):
            self.assertEqual(self.run_report(self.system('all', FILES)), (2, [GAP]))

    def test_system_folder_without_codex_files_gives_no_gap(self):
        cases = [('missing', []), ('empty', []), ('non-file hooks.json', []), ('other names', ['README', 'config.toml.bak', 'rules/default.rules.bak'])]
        for kind, files in cases:
            with self.subTest(kind=kind):
                folder = self.system(kind, files)
                if kind == 'empty':
                    folder.mkdir()
                if kind == 'non-file hooks.json':
                    (folder / 'hooks.json').mkdir(parents=True)
                self.assertEqual(self.run_report(folder), (0, []))

    def test_unlistable_rules_folder_gives_the_gap_and_exits_2(self):
        folder = self.system('rules-file', ['rules'])
        self.assertEqual(self.run_report(folder), (2, [GAP]))
        folder = self.system('rules-denied')
        (folder / 'rules').mkdir(parents=True)
        listdir = os.listdir

        def denied(path):
            if path == folder / 'rules':
                raise PermissionError(13, 'Permission denied')
            return listdir(path)
        with patch('stay_safe.cli.os.listdir', side_effect=denied):
            self.assertEqual(self.run_report(folder), (2, [GAP]))

    # Why: #908
    def test_runs_with_file_arguments_keep_their_selected_scope(self):
        config = self.config(CONFIG)
        rules = self.config('prefix_rule(pattern=["git", "status"], decision="allow")\n', 'default.rules')
        folder = self.system('all', [*FILES, 'hooks.json'])
        for args in [['--config', str(config)], ['--rules', str(rules)], ['--config', str(config), '--rules', str(rules)]]:
            with self.subTest(args=args[0::2]):
                with patch('stay_safe.codex.open_input', wraps=open_input) as opened:
                    self.assertEqual(self.scan(folder, '--format', 'json', *args),
                                     self.scan(self.root / 'missing', '--format', 'json', *args))
                self.assertNotIn(folder / 'hooks.json', [call.args[0] for call in opened.call_args_list])
