import errno
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from stay_safe.cli import codex_home, main
from tests.agent_selection_support import CodexHomeCase
from tests.support import ROOT, hang_guard


class CodexHomeSelectionTests(CodexHomeCase):
    def assert_default_codex_report(self, override):
        (self.home / '.codex' / 'config.toml').write_text(
            'approval_policy="never"\nsandbox_mode="read-only"\nshell_environment_policy.inherit="none"\n')
        with patch.dict(os.environ, {'HOME': str(self.home), **override}, clear=True):
            with redirect_stdout(io.StringIO()) as output:
                status = main(['--agent', 'codex', '--format', 'json'])
            report = json.loads(output.getvalue())
            self.assertEqual((status, report['inspection_gaps']), (0, []))
            self.assertIn('commands_without_prompts', [risk['rule'] for risk in report['risks']])
            approvals = [risk['configured_evidence'] for risk in report['risks'] if risk['rule'] == 'saved_approval']
            self.assertEqual(approvals, [['program: git', 'tokens: 2']])
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(['--agent', 'codex', '--format', 'markdown']), 0)
            self.assertIn('**Config file `~/.codex/config.toml`**', output.getvalue())
            self.assertIn('**Rules file `~/.codex/rules/default.rules`**', output.getvalue())

    # Why: #411
    @unittest.skipUnless(os.supports_bytes_environ, 'Unix byte-valued environment')
    def test_non_unicode_override_reads_and_labels_the_default_codex_files(self):
        missing = os.fsdecode(os.fsencode(self.root) + b'/missing-\xff')
        for override in ({}, {'CODEX_HOME': missing}):
            with self.subTest(override=override):
                self.assert_default_codex_report(override)

    # Why: #411
    @unittest.skipUnless(os.supports_bytes_environ, 'Unix byte-valued environment')
    def test_existing_non_unicode_folder_reads_and_labels_the_default_codex_files(self):
        existing = Path(os.fsdecode(os.fsencode(self.root) + b'/present-\xff'))
        try:
            existing.mkdir()
        except OSError as error:
            if error.errno == errno.EILSEQ:
                self.skipTest(f'Cannot create the invalid UTF-8 folder: {error}')
            raise
        shutil.copytree(self.work, existing, dirs_exist_ok=True)
        self.assert_default_codex_report({'CODEX_HOME': str(existing)})

    @unittest.skipUnless(os.supports_bytes_environ, 'Unix byte-valued environment')
    def test_non_unicode_override_selects_default_home_even_if_directory_lookup_succeeds(self):
        override = os.fsdecode(os.fsencode(self.root) + b'/present-\xff')
        with patch.dict(os.environ, {'HOME': str(self.home), 'CODEX_HOME': override}, clear=True), \
                patch.object(Path, 'is_dir', return_value=True):
            self.assertEqual(codex_home(), (self.home / '.codex', None))

    # Why: #174
    @unittest.skipUnless(os.supports_bytes_environ, 'Unix byte-valued environment')
    def test_non_unicode_override_does_not_select_codex_in_a_claude_only_home(self):
        home = self.root / 'claude-only'
        (home / '.claude').mkdir(parents=True)
        (home / '.claude' / 'settings.json').write_text('{"permissions":{"defaultMode":"default"}}')
        invalid = os.fsdecode(os.fsencode(self.root) + b'/missing-\xff')
        with patch.dict(os.environ, {'HOME': str(home), 'CODEX_HOME': invalid}, clear=True), \
                redirect_stdout(io.StringIO()) as output:
            status = main(['--format', 'json'])
        report = json.loads(output.getvalue())
        self.assertEqual(status, 0)
        self.assertEqual(report['harness'], 'Claude Code')

    # Why: #174
    @unittest.skipUnless(os.supports_bytes_environ, 'Unix byte-valued environment')
    def test_valid_utf8_override_keeps_its_original_filesystem_path(self):
        override = Path(os.fsdecode(os.fsencode(self.root) + b'/home-\xc3\xa9'))
        override.mkdir()
        (override / 'config.toml').write_text('approval_policy="never"\n')
        run = subprocess.run(
            [sys.executable, '-B', '-m', 'stay_safe', '--agent', 'codex', '--format', 'json'], cwd=ROOT,
            env={'LC_ALL': 'C', 'PYTHONCOERCECLOCALE': '0', 'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'utf-8',
                 'HOME': str(self.home), 'CODEX_HOME': str(override)},
            capture_output=True, encoding='utf-8', timeout=hang_guard())
        self.assertIn('commands_without_prompts', [risk['rule'] for risk in json.loads(run.stdout)['risks']])

    # Why: #174
    def test_windows_home_lookup_accepts_paired_surrogates_and_ignores_unpaired_ones(self):
        override = self.root / 'home-\U00010437'
        override.mkdir()
        default = self.home / '.codex'
        for suffix, selected in (('\ud801', default), ('\udc37', default),
                                 ('\ud801\udc37', override), ('\U00010437', override)):
            with self.subTest(suffix=ascii(suffix)), patch.object(sys, 'platform', 'win32'), \
                    patch.object(os, 'supports_bytes_environ', False), patch.object(Path, 'home', return_value=self.home), \
                    patch.object(os, 'environ', {'CODEX_HOME': str(self.root / ('home-' + suffix))}):
                self.assertEqual(codex_home(), (selected, None))
