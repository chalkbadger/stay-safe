import json
import os
from pathlib import Path
from unittest.mock import patch

from stay_safe.codex import open_input
from tests.codex_hook_support import system_scan
from tests.support import ConfigCase, closing_line, gap_items

CONFIG = 'approval_policy = "on-request"\nsandbox_mode = "read-only"\nshell_environment_policy.inherit = "none"\n'
COMMAND = '{"hooks":{"PreToolUse":[{"hooks":[{"type":"command","command":"private-system-program"}]}]}}'
SYSTEM_GAP = 'System config folder: /etc/codex holds Codex configuration that was not inspected.'
FILE_LABEL = '*File `/etc/codex/hooks.json`*'


class SystemHooksTests(ConfigCase):
    def setUp(self):
        super().setUp()
        home = self.root / '.codex'
        home.mkdir()
        (home / 'config.toml').write_text(CONFIG)
        self.system = self.root / 'system'
        self.system.mkdir()
        self.hooks = self.system / 'hooks.json'

    def scan(self, fmt):
        status, out, err = system_scan(self.system, '--format', fmt, env={'HOME': str(self.root)})
        self.assertEqual(err, closing_line(out) if status == 2 else '')
        self.assertNotIn('private-system-', out + err)
        self.assertNotIn(str(self.system), out + err)
        return status, out

    # Why: #908
    def test_a_system_command_gets_a_program_finding_without_a_per_hook_trust_gap(self):
        self.hooks.write_text(COMMAND)
        for fmt in ('json', 'markdown'):
            with self.subTest(format=fmt):
                status, out = self.scan(fmt)
                if fmt == 'json':
                    report = json.loads(out)
                    self.assertEqual([(risk['rule'], risk['entry']) for risk in report['risks']],
                                     [('codex_ai_approval_reviewer', 'config-1:approvals_reviewer'),
                                      ('legacy_sandbox_credential_reads', 'config-1:sandbox_mode'),
                                      ('configured_program', 'config-2:hooks.PreToolUse')])
                    self.assertEqual(report['inspection_gaps'], [])
                else:
                    self.assertIn('Your `PreToolUse` hooks can start a program', out)
                    self.assertIn('## Not checked (0)', out)
                self.assertEqual(status, 0)

    # Why: #908
    def test_a_home_command_beside_a_system_hook_keeps_its_trust_gap(self):
        self.hooks.write_text(COMMAND)
        (self.root / '.codex' / 'hooks.json').write_text(COMMAND)
        status, out = self.scan('markdown')
        self.assertEqual(status, 2)
        self.assertEqual(gap_items(out), [
            "**Not checked: whether your hooks are trusted and turned on.** stay-safe doesn't read the settings that "
            "decide whether Codex runs your hooks, so it treats each hook command as able to run.\n\n"
            "*What to do:* Check which hooks Codex trusts and has turned on, and remove any you don't use.\n\n"
            "*File `~/.codex/hooks.json`*"])

    # Why: #908
    def test_an_invalid_oversized_or_linked_system_file_gives_a_specific_gap(self):
        invalid = "It isn't a valid JSON object."
        for content, detail in ((b'private-system-invalid', invalid), (b'[]', invalid),
                                (COMMAND.encode().ljust(1048577), "It's larger than 1 MiB"),
                                (None, "Stay-safe couldn't read it.")):
            with self.subTest(detail=detail):
                if content is None:
                    self.hooks.unlink()
                    self.hooks.symlink_to(self.config(COMMAND, 'target.json'))
                else:
                    self.hooks.write_bytes(content)
                status, out = self.scan('markdown')
                self.assertEqual(status, 2)
                gaps = gap_items(out)
                self.assertEqual(len(gaps), 1, gaps)
                self.assertIn(detail, gaps[0])
                self.assertTrue(gaps[0].endswith(FILE_LABEL), gaps[0])
                self.assertNotIn('Your `PreToolUse` hooks can start a program', out)

    # Why: #908
    def test_a_system_hooks_file_denied_at_open_gets_a_file_specific_read_gap(self):
        self.hooks.write_text(COMMAND)

        def denied(path):
            if path == self.hooks:
                raise PermissionError(13, 'private-system-read-error')
            return open_input(path)

        with patch('stay_safe.codex.open_input', side_effect=denied):
            status, out = self.scan('markdown')
        self.assertEqual(status, 2)
        gaps = gap_items(out)
        self.assertEqual(len(gaps), 1, gaps)
        self.assertIn("Stay-safe couldn't read it.", gaps[0])
        self.assertTrue(gaps[0].endswith(FILE_LABEL), gaps[0])
        self.assertNotIn('Your `PreToolUse` hooks can start a program', out)

    # Why: #908, #1363
    def test_a_system_folder_that_cannot_be_searched_gets_the_hooks_read_gap(self):
        self.hooks.write_text(COMMAND)
        path_stat = Path.stat
        path_lstat = Path.lstat
        listdir = os.listdir

        def denied_stat(path, *args, **kwargs):
            if path.parent == self.system:
                raise PermissionError(13, 'private-system-stat-error')
            return path_stat(path, *args, **kwargs)

        def denied_lstat(path):
            if path.parent == self.system:
                raise PermissionError(13, 'private-system-stat-error')
            return path_lstat(path)

        def denied_open(path):
            if path == self.hooks:
                raise PermissionError(13, 'private-system-open-error')
            return open_input(path)

        def denied_listdir(path):
            if path == self.system / 'rules':
                raise PermissionError(13, 'private-system-list-error')
            return listdir(path)

        with patch.object(Path, 'stat', denied_stat), patch.object(Path, 'lstat', denied_lstat), \
                patch('stay_safe.cli.os.listdir', side_effect=denied_listdir), \
                patch('stay_safe.codex.open_input', side_effect=denied_open):
            status, out = self.scan('markdown')
        self.assertEqual(status, 2)
        gaps = gap_items(out)
        self.assertEqual(len(gaps), 3, gaps)
        self.assertIn("**Not checked: Codex's system folder.**", gaps[0])
        self.assertIn("**Not checked: `/etc/codex/requirements.toml`.** stay-safe could not check ownership and permissions.",
                      gaps[1])
        self.assertIn("Stay-safe couldn't read it.", gaps[2])
        self.assertTrue(gaps[2].endswith(FILE_LABEL), gaps[2])
        self.assertNotIn('Your `PreToolUse` hooks can start a program', out)

        status, out = self.scan('markdown')
        self.assertEqual(status, 0)
        self.assertIn('Your `PreToolUse` hooks can start a program', out)
        self.assertIn('## Not checked (0)', out)

    # Why: #908
    def test_other_system_configuration_still_gives_the_folder_gap_beside_invalid_hooks(self):
        for name in ('config.toml', 'managed_config.toml', 'rules/company.rules'):
            path = self.system / name
            path.parent.mkdir(exist_ok=True)
            path.write_text('private-system-setting')
        self.hooks.write_text('private-system-invalid')
        status, out = self.scan('json')
        self.assertEqual(status, 2)
        self.assertCountEqual(json.loads(out)['inspection_gaps'], [
            SYSTEM_GAP, 'config-2: hooks.json is not a valid JSON object. '
            'Fix the JSON syntax locally, then run stay-safe again.'])

    # Why: #908
    def test_empty_system_hooks_add_no_gap_and_suppress_ruled_out_statements(self):
        for fmt in ('json', 'markdown'):
            with self.subTest(format=fmt):
                self.hooks.unlink(missing_ok=True)
                before_status, before = self.scan(fmt)
                self.hooks.write_text('{}')
                status, out = self.scan(fmt)
                if fmt == 'json':
                    self.assertTrue(json.loads(before)['ruled_out'])
                    report = json.loads(out)
                    self.assertEqual((report['inspection_gaps'], report['ruled_out']), ([], []))
                else:
                    self.assertIn('## Ruled out', before)
                    self.assertNotIn('## Ruled out', out)
                    self.assertIn('## Not checked (0)', out)
                self.assertEqual((before_status, status), (0, 0))
