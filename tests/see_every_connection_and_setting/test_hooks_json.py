from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from unittest.mock import patch

from stay_safe.cli import main
from tests.support import closing_line
from tests.support import CHATGPT_APPS, ConfigCase
from tests.see_every_connection_and_setting.test_defaults import DEFAULTS, GAPS, NOTICE

CONFIG = 'approval_policy="on-request"\nsandbox_mode="read-only"\n'
HOOKS = '{"hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": "private-hook-program"}]}]}}\n'
POLICY = 'config-2: Hook execution policy is outside reader coverage.'
UNREADABLE = 'config-2: Could not read hooks.json. Check that it is a readable file and not a symlink.'


class HooksJsonTests(ConfigCase):
    def home(self, name, config=True):
        home = self.root / name / '.codex'
        home.mkdir(parents=True)
        if config:
            (home / 'config.toml').write_text(CONFIG)
        return home

    def run_report(self, env):
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, env, clear=True), redirect_stdout(out), redirect_stderr(err):
            code = main(['--format', 'json'])
        self.assertEqual(err.getvalue(), closing_line(out.getvalue()) if code == 2 else "")
        return code, out.getvalue()

    # Why: #858
    def test_home_hooks_give_a_policy_gap_or_a_read_error_even_without_config_toml(self):
        for kind in ['regular file', 'symlink to a regular file', 'CODEX_HOME unset', 'CODEX_HOME empty',
                     'no config.toml']:
            with self.subTest(kind=kind):
                name = kind.replace(' ', '-')
                home = self.home(name, config=kind != 'no config.toml')
                if kind == 'symlink to a regular file':
                    target = self.root / f'{name}-target.json'
                    target.write_text(HOOKS)
                    (home / 'hooks.json').symlink_to(target)
                else:
                    (home / 'hooks.json').write_text(HOOKS)
                env = {'HOME': str(home.parent), 'CODEX_HOME': str(home)}
                if kind == 'CODEX_HOME unset':
                    env = {'HOME': str(home.parent)}
                elif kind == 'CODEX_HOME empty':
                    env = {'HOME': str(home.parent), 'CODEX_HOME': ''}
                code, out = self.run_report(env)
                report = json.loads(out)
                linked = kind == 'symlink to a regular file'
                gaps = [UNREADABLE] if linked else [POLICY]
                if kind == 'no config.toml':
                    gaps = GAPS + gaps
                    settings = {e['id']: e['observations'] for e in report['catalog']}
                    self.assertEqual(settings['config-1:config'], [NOTICE])
                    self.assertEqual(settings['config-1:shell_environment_policy'], DEFAULTS)
                    self.assertEqual(settings['config-1:features.apps'], CHATGPT_APPS)
                self.assertEqual((code, report['file_inspection'], report['inspection_gaps']),
                                 (2, 'incomplete', gaps))
                self.assertEqual([r['entry'] for r in report['risks'] if r['rule'] == 'configured_program'],
                                 [] if linked else ['config-2:hooks.PreToolUse'])
                self.assertNotIn('private-hook-program', out)

    # Why: #858
    def test_the_same_event_in_both_files_has_two_distinct_sources(self):
        home = self.home('both')
        (home / 'config.toml').write_text(CONFIG + '[[hooks.PreToolUse]]\n'
                                          'hooks=[{type="command", command="private-toml", onFailure="block"}]\n')
        (home / 'hooks.json').write_text(HOOKS)
        code, out = self.run_report({'HOME': str(home.parent)})
        report = json.loads(out)
        self.assertEqual(code, 2)
        self.assertEqual(report['inspection_gaps'], ['config-1: Hook execution policy is outside reader coverage.', POLICY])
        self.assertEqual([(e['id'], e['observations']) for e in report['catalog'] if e['name'] == 'hooks.PreToolUse'],
                         [('config-1:hooks.PreToolUse', ['contents withheld', 'on failure: the tool call stops']),
                          ('config-2:hooks.PreToolUse', ['contents withheld', 'on failure: the tool call runs'])])
        self.assertCountEqual([r['entry'] for r in report['risks'] if r['rule'] == 'configured_program'],
                              ['config-1:hooks.PreToolUse', 'config-2:hooks.PreToolUse'])
        self.assertNotIn('private-', out)

    def test_codex_home_without_a_hooks_json_file_gives_no_such_gap(self):
        for kind in ['no hooks.json', 'directory named hooks.json']:
            with self.subTest(kind=kind):
                home = self.home(kind.replace(' ', '-'))
                if kind == 'directory named hooks.json':
                    (home / 'hooks.json').mkdir()
                code, out = self.run_report({'HOME': str(home.parent), 'CODEX_HOME': str(home)})
                report = json.loads(out)
                self.assertEqual((code, report['inspection_gaps']), (0, []))
